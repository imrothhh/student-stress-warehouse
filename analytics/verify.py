"""Independent raw-source, statistical and disclosure checks; optional private export checks."""

import collections
import csv
import sys
from pathlib import Path

import numpy as np
from analysis import EXPOSURES, LIKERT, OUTCOME, ROOT, holm, require
from scipy import stats
from workbook import read, validated

sys.path.insert(0, str(ROOT))
from harmonization import review


def verify(documents=False):
    meta = validated()
    _, frames, files = review.load_inputs()
    source = {
        k: f.loc[review.cohort(k, f)[1]].copy()
        for k, f in frames.items()
        if k in "ABCD"
    }

    def values(item):
        return source[item[0]].iloc[:, int(item[1:]) - 1].str.strip()

    audit = []

    def passed(label, n):
        audit.append((label, n, "pass"))

    passed("Phase 1 files matched", files)
    require([len(v) for v in source.values()] == [100, 3000, 300, 847], "Four panels")
    results = read("associations")
    groups = read("groups")
    require(len(results) == len(EXPOSURES) == 13, "test count")
    for row in results:
        key = row["field"]
        y = values(row["outcome"])
        x = values(key)
        subset = ~x.isin(["", "prefer not to say"]) & ~y.isin(["", "prefer not to say"])
        x, y = x[subset], y[subset]
        require(
            len(y) == int(row["pairs"]) and row["outcome"] == OUTCOME[key[0]],
            key + " pins",
        )
        if key[0] == "D":
            y = y.map(dict(zip(LIKERT, range(1, 6))))
        else:
            y = y.astype(int)
        order = EXPOSURES[key][1]
        if order:
            stat = stats.spearmanr(
                x.map(dict(zip(order, range(len(order))))), y
            ).statistic
        else:
            stat = stats.kruskal(*[y[x == g] for g in x.unique()]).statistic
        require(
            abs(float(row["statistic"]) - stat) < 1e-6, key + " independent source test"
        )
        for r in (r for r in groups if r["field"] == key):
            label = r["category"]
            subset = x.isin(label.split("–")) if label in ("1–2", "4–5") else x == label
            n = int(subset.sum())
            k = int((y[subset] >= 4).sum())
            require(
                n == int(r["denominator"]) and k == int(r["selected"]),
                key + " source share",
            )
            require(
                min(k, n - k) >= 5 and abs(100 * k / n - float(r["pct"])) < 0.00006,
                "unsafe or incorrect share",
            )
        passed("Original release statistic and valid pairs " + key, len(y))
    require(
        not any(
            r["field"] == "C07" or (r["field"] == "C17" and r["category"][0] in "<>")
            for r in groups
        ),
        "complementary suppression",
    )
    passed("Safe group splits verified independently", len(groups))
    # Different implementation of the sequential Holm adjustment, with an unordered fixture.
    p = [float(row["permutation_p"]) for row in results]
    for i, x in enumerate(p):
        adjusted = min(
            1, max((len(p) - j) * v for j, v in enumerate(sorted(p)) if v <= x)
        )
        require(abs(adjusted - float(results[i]["holm_p"])) < 1e-7, "Holm mismatch")
    require(
        np.allclose(holm([0.042, 0.003, 0.026]), [0.052, 0.009, 0.052]), "Holm fixture"
    )
    passed("Multiplicity correction", len(results))
    profiles = read("distributions")
    fields = sorted({r["field"] for r in profiles})
    for field in fields:
        counts = collections.Counter(
            x for x in values(field) if x not in ("", "prefer not to say")
        )
        if field in ("A08", "A09"):
            counts["1–2"] = counts.pop("1") + counts.pop("2")
        published = {
            r["response"]: int(r["count"]) for r in profiles if r["field"] == field
        }
        require(
            counts == published and min(published.values()) >= 5,
            field + " marginal disagreement",
        )
    passed("Independent item distributions", len(fields))
    for item in read("edumind_items"):
        require(
            values(item["field"]).isin(LIKERT[-2:]).sum() == int(item["agreement"]),
            item["field"] + " direction",
        )
    passed("Unreversed agreement counts", 18)
    folder = Path(__file__).parent
    if documents:
        import openpyxl
        from pypdf import PdfReader

        book = openpyxl.load_workbook(folder.parent / ".runtime/exports/phase7/Stress analysis.xlsx", read_only=True)
        require(len(book.sheetnames) == 8, "Sheet count")
        for page in book:
            for cells in page.iter_rows():
                require(
                    all(c.data_type not in ("f", "e") for c in cells),
                    "Spreadsheet formulas/errors",
                )
        require(
            book["Associations"].max_row == 17 and book["Validation"].max_row == 44,
            "Workbook totals",
        )
        book.close()
        passed("Workbook pages", 8)
        pdf = PdfReader(folder.parent / ".runtime/exports/phase7/Student stress findings.pdf")
        require(len(pdf.pages) == 4, "PDF length")
        content = " ".join(page.extract_text() for page in pdf.pages)
        for fact in ["62%", "75.9%", "29.4%", "482 / 847", "454 / 847", "0.044", "199,999"]:
            require(fact in content, "Missing PDF benchmark " + fact)
        passed("PDF pages and numeric benchmarks", 4)
    for p in (folder / "results").glob("*.csv"):
        with p.open(encoding="utf-8-sig") as f:
            cols = next(csv.reader(f))
            require(
                not set(cols)
                & {
                    "submission_id",
                    "respondent_id",
                    "raw_value",
                    "record_no",
                    "timestamp",
                    "name",
                },
                "Restricted export",
            )
    require(
        (ROOT / ".runtime/phase5/CURRENT").read_text().strip() == meta["warehouse"],
        "Current snapshot",
    )
    passed("Release pointer and CSV schemas", 6)
    with (folder / "results" / "independent_checks.csv").open(
        "w", encoding="utf-8", newline=""
    ) as out:
        w = csv.writer(out)
        w.writerow(["test", "count", "result"])
        w.writerows(audit)
    print("PASS", len(audit), "cross-checks against pinned releases and analytical outputs.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--documents", action="store_true", help="Also check explicitly generated private PDF/XLSX exports")
    verify(documents=parser.parse_args().documents)
