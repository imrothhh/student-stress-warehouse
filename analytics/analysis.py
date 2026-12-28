"""Phase 7 aggregate analysis. Run from Windows with py -B analytics/analysis.py."""

import collections
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import scipy
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CURRENT = ROOT / ".runtime/phase5/CURRENT"
PERM = 199999
BOOT = 9999
SEED = 230701
LIKERT = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
RATING = list("12345")
RELEASES = {"A_v2": 100, "B_v1": 3000, "C_v1": 300, "D_v2": 847}
OUTCOME = {"A": "A09", "C": "C09", "D": "D78"}
# Ordered factors use only ordinal information. None means nominal.
EXPOSURES = {
    "A03": ("Peer pressure", RATING),
    "A04": ("Academic pressure at home", RATING),
    "A05": ("Study environment", None),
    "A06": ("Coping choice", None),
    "A08": ("Academic competition", RATING),
    "C07": ("Academic program", None),
    "C08": ("Study year", list("1234")),
    "C12": (
        "Feeling overwhelmed by workload",
        ["Never", "Rarely", "Sometimes", "Often", "Always"],
    ),
    "C15": ("Social support", ["Low", "Moderate", "High"]),
    "C17": ("Sleep duration per night", ["<5 hrs", "5-6 hrs", "7-8 hrs", ">8 hrs"]),
    "C19": ("Sleep quality", ["Poor", "Average", "Good"]),
    "C24": (
        "Academic hours per day",
        ["<1 hrs", "1-2 hrs", "2-3 hrs", "3-4 hrs", ">4 hrs"],
    ),
    "D05": ("Study year", list("1234")),
}


def require(condition, name):
    if not condition:
        raise ValueError("Check failed: " + name)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_warehouse():
    cmd = [
        "wsl.exe",
        "-d",
        "Ubuntu-24.04",
        "-u",
        "airflow",
        "--",
        "./.runtime/stress-p3/bin/python",
        "-B",
        "analytics/extract.py",
    ]
    if os.name != "nt":
        cmd = [sys.executable, "-B", str(HERE / "extract.py")]
    process = subprocess.run(
        cmd, cwd=ROOT, capture_output=True, timeout=300, check=False
    )
    if process.returncode:
        raise RuntimeError(
            "Warehouse gate failed. Check PostgreSQL and ClickHouse Local availability."
        )
    return json.loads(process.stdout)


def rank_corr(tables):
    """Spearman rho using marginal midranks. Accepts one or many count matrices."""
    tables = np.asarray(tables, dtype=float)
    m = tables.sum(axis=-1)
    n = tables.sum(axis=-2)

    def centered(counts):
        return (
            np.cumsum(counts, axis=-1)
            - (counts + counts.sum(axis=-1, keepdims=True)) / 2
        )

    a, b = centered(m), centered(n)
    numerator = (tables * a[..., :, None] * b[..., None, :]).sum(axis=(-1, -2))
    denom = np.sqrt((a * a * m).sum(axis=-1) * (b * b * n).sum(axis=-1))
    with np.errstate(divide="ignore", invalid="ignore"):
        return numerator / denom


def kruskal(tables):
    """Kruskal-Wallis H corrected for ties on the outcome."""
    m = tables.sum(axis=-1)
    n = tables.sum(axis=-2).astype(float)
    rank = np.cumsum(n, axis=-1) - (n + n.sum(axis=-1, keepdims=True)) / 2
    sums = (tables * rank[..., None, :]).sum(axis=-1)
    return (
        (n.sum(axis=-1) - 1) * ((sums**2) / m).sum(axis=-1) / (n * rank**2).sum(axis=-1)
    )


def holm(p):
    order = np.argsort(p)
    seq = np.array(p)[order] * np.arange(len(p), 0, -1)
    adjusted = np.zeros(len(p))
    adjusted[order] = np.minimum(1, np.maximum.accumulate(seq))
    return adjusted.tolist()


def infer(field, tab, ordinal):
    n = int(tab.sum())
    fn = rank_corr if ordinal else kruskal
    observed = fn(tab)
    # The expansion uses category frequencies only. These indexes never identify students.
    x, y = np.repeat(np.array(np.nonzero(tab)), tab[tab > 0], axis=1)
    ref = (
        stats.spearmanr(x, y).statistic
        if ordinal
        else stats.kruskal(*(y[x == i] for i in np.unique(x))).statistic
    )
    require(
        np.isfinite(observed) and abs(observed - ref) < 1e-9,
        field + " independent statistic",
    )
    rng = np.random.default_rng(SEED + ord(field[0]) * 100 + int(field[1:]))
    # Hold both margins fixed. Bound memory independently of the number of draws.
    tail = 0
    for start in range(0, PERM, 2500):
        tables = stats.random_table.rvs(
            tab.sum(1), tab.sum(0), size=min(2500, PERM - start), random_state=rng
        )
        vals = fn(tables)
        tail += int(
            (
                np.abs(vals) >= abs(observed) - 1e-11
                if ordinal
                else vals >= observed - 1e-11
            ).sum()
        )
    p = (1 + tail) / (PERM + 1)
    result = {
        "field": field,
        "outcome": OUTCOME[field[0]],
        "factor": EXPOSURES[field][0],
        "pairs": n,
        "test": "Spearman" if ordinal else "Kruskal-Wallis",
        "statistic": round(float(observed), 7),
        "effect_name": "rho" if ordinal else "rank_eta_squared",
        "effect": round(float(observed if ordinal else observed / (n - 1)), 7),
        "ci_low": None,
        "ci_high": None,
        "permutation_p": p,
    }
    if ordinal:
        draws = rng.multinomial(n, tab.flatten() / n, size=BOOT).reshape(-1, *tab.shape)
        sampled = rank_corr(draws)
        require(np.isfinite(sampled).all(), field + " degenerate bootstrap")
        limits = np.percentile(sampled, [2.5, 97.5])
        result.update(
            ci_low=round(float(limits[0]), 6), ci_high=round(float(limits[1]), 6)
        )
    return result


def item_id(release, pos):
    return f"{release[0]}{pos:02}"


def safe(count, n):
    return n >= 5 and (count == 0 or count >= 5) and (n - count == 0 or n - count >= 5)


def display_groups(field, levels, matrix):
    # Coarsening is display-only. Rank tests use the full native table.
    if field in {"A03", "A04", "A08"}:
        return [("1–2", [0, 1]), ("3", [2]), ("4–5", [3, 4])]
    if field == "C07":
        return []  # Small outcomes and a complementary cell could be recovered by subtraction.
    if field == "C17":
        return [(levels[i], [i]) for i in [1, 2]]
    return [(v, [i]) for i, v in enumerate(levels)]


def analyze(data):
    native = collections.defaultdict(dict)
    paired = collections.defaultdict(dict)
    quality = {}
    wording = {}
    basis = {r[0]: r[1] for r in data["coverage"]}
    require({r[0]: r[5] for r in data["coverage"] if r[5]} == RELEASES, "scope")
    for kind, release, pos, label, value, count, total in data["results"]:
        require(release in RELEASES, "unexpected analytical release")
        field = item_id(release, pos)
        if kind == "item":
            require(value not in native[field], "duplicate native category")
            native[field][value] = int(count)
        elif kind == "pair":
            require(
                field in EXPOSURES and (label, value) not in paired[field],
                "duplicate pair",
            )
            paired[field][label, value] = int(count)
        elif kind == "quality":
            quality[field] = (release, label, int(count), int(total))
        elif kind == "wording":
            wording[field] = (label.strip(), int(count) if total else None)
        else:
            raise ValueError("Invalid result type")
    require(
        len(quality) == 81 and len(native) == 41 and set(paired) == set(EXPOSURES),
        "instrument coverage",
    )
    require(
        set(native) == set(wording) and not set(native).intersection({"B17", "B18"}),
        "scope and score hold",
    )
    for key, counts in native.items():
        require(sum(counts.values()) == quality[key][2], key + " denominator")
    require(
        [quality[k][2] for k in ["A05", "A06", "A09"]] == [99, 100, 100],
        "original denominator",
    )
    require(
        [native["A09"][i] for i in RATING] == [4, 8, 26, 39, 23], "original benchmark"
    )
    require(
        all(quality[k][3] == RELEASES[quality[k][0]] for k in native),
        "release-specific panel sizes",
    )
    require(sum(quality[k][2] for k in quality) == 81409, "valid responses")
    results, grids, profiles, items, integrity = [], [], [], [], []
    for field, (name, order) in EXPOSURES.items():
        labels = order or sorted(native[field])
        outcome = OUTCOME[field[0]]
        outcomes = LIKERT if outcome == "D78" else RATING
        require(
            set(labels) == set(native[field]) and set(outcomes) == set(native[outcome]),
            field + " unexpected category",
        )
        values = paired[field]
        table = np.array([[values.get((x, y), 0) for y in outcomes] for x in labels])
        require(
            table.sum(1).tolist() == [native[field][x] for x in labels],
            field + " exposure margin",
        )
        require(
            table.sum() == sum(values.values()) == quality[field][2], field + " pairing"
        )
        if quality[field][2] == quality[outcome][2]:
            require(
                table.sum(0).tolist() == [native[outcome][y] for y in outcomes],
                field + " outcome margin",
            )
        result = infer(field, table, order is not None)
        results.append(result)
        integrity.append(
            {
                "check": field + " by " + outcome,
                "observed": result["pairs"],
                "expected": quality[field][2],
                "result": "pass",
            }
        )
        groups = display_groups(field, labels, table)
        for option, index in groups:
            group = table[index, :]
            base = int(group.sum())
            chosen = int(group[:, -2:].sum())
            require(
                safe(chosen, base) and chosen >= 5 and base - chosen >= 5,
                field + " unsafe split",
            )
            grids.append(
                {
                    "field": field,
                    "outcome": outcome,
                    "factor": name,
                    "category": option,
                    "selected": chosen,
                    "denominator": base,
                    "pct": round(chosen * 100 / base, 4),
                    "response": "Agree or strongly agree"
                    if field[0] == "D"
                    else "Rating 4 or 5",
                }
            )
    adjusted = holm([r["permutation_p"] for r in results])
    for r, p in zip(results, adjusted, strict=True):
        r["holm_p"] = round(p, 7)
    for key in sorted(native):
        release, meaning, valid, panel = quality[key]
        text, reverse = wording[key]
        counts = native[key].copy()
        if key in ("A08", "A09"):
            counts["1–2"] = counts.pop("1") + counts.pop("2")
        require(
            sum(counts.values()) == valid and min(counts.values()) >= 5,
            key + " small category",
        )
        if key.startswith("D") and int(key[1:]) >= 62:
            require(reverse == int(int(key[1:]) <= 66), key + " direction")
            yes = sum(counts[v] for v in LIKERT[3:])
            require(safe(yes, valid), key + " group release")
            items.append(
                {
                    "field": key,
                    "question": text.split("[")[-1].rstrip("]"),
                    "agreement": yes,
                    "valid": valid,
                    "pct": round(100 * yes / valid, 4),
                    "reverse_flag": reverse,
                }
            )
        for label, n in counts.items():
            profiles.append(
                {
                    "field": key,
                    "release": release,
                    "degree_basis": basis[release],
                    "meaning": meaning,
                    "response": label,
                    "count": n,
                    "valid": valid,
                    "pct": round(n * 100 / valid, 4),
                    "panel": panel,
                }
            )
    require(len(items) == 18 and len(results) == 13, "study design")
    return {
        "associations": results,
        "groups": grids,
        "distributions": profiles,
        "edumind_items": items,
        "pair_checks": integrity,
        "warehouse_checks": [
            {"test": x[0], "count": x[1], "result": x[2]} for x in data["checks"]
        ],
    }


def run():
    os.umask(0o077)
    data = read_warehouse()
    results = analyze(data)
    target = HERE / "results"
    target.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target) as temp:
        stage = Path(temp)
        for name, records in results.items():
            with (stage / (name + ".csv")).open(
                "w", encoding="utf-8-sig", newline=""
            ) as stream:
                w = csv.DictWriter(stream, fieldnames=records[0])
                w.writeheader()
                w.writerows(records)
        meta = {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "warehouse": data["version"],
            "utc": datetime.now(UTC).isoformat(),
            "seed": SEED,
            "permutations": PERM,
            "bootstrap": BOOT,
            "inputs": {
                k: digest(HERE / k)
                for k in ["analysis.sql", "extract.py", "analysis.py"]
            },
            "outputs": {f.name: digest(f) for f in stage.glob("*.csv")},
        }
        (stage / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
        require(CURRENT.read_text().strip() == data["version"], "publication changed")
        for name in sorted(stage.iterdir(), key=lambda p: p.suffix == ".json"):
            name.replace(target / name.name)
    for r in results["associations"]:
        print(
            r["field"],
            r["pairs"],
            r["effect"],
            r["ci_low"],
            r["ci_high"],
            r["permutation_p"],
            r["holm_p"],
        )
    print(
        "Verified:",
        len(results["warehouse_checks"]),
        "warehouse checks,",
        len(results["pair_checks"]),
        "matched pair counts.",
    )


if __name__ == "__main__":
    run()
