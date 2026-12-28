"""Pinned Phase 3 import. Run from the project root with the project Python."""

import argparse
import csv
import hashlib
import os
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harmonization import review

OUT = ROOT / "database"
BASIS = {
    "A": "individual",
    "B": "publisher",
    "C": "publisher",
    "D": "individual",
    "E": "stage_only",
    "F": "unknown",
}
HANDLED = {"answer", "supplied_metric"}


def approved():
    # Recompute the proposed mapping in memory and require the reviewed CSV.
    inventory, tables, _ = review.load_inputs()
    book = review.verify_instruments(tables, inventory)
    groups, fields, _, repeats, panels = review.profile(inventory, tables, book)
    pairs = review.pd.read_csv(ROOT / "harmonization/compatibility.csv", keep_default_na=False)
    review.verify_results(tables, groups, fields, repeats, panels, pairs)
    with (ROOT / "harmonization/dictionary.csv").open(encoding="utf-8-sig") as f:
        stored = list(csv.reader(f))[1:]
    if stored != [[str(x) for x in row] for row in fields]:
        raise ValueError(
            "Phase 2 mapping changed. Review the dictionary before importing."
        )
    return inventory, tables, fields


def section(key, pos):
    if key == "D":
        if pos <= 11:
            return "background", "Background and daily activities"
        if pos <= 61:
            return "ipip", "Big Five personality items"
        if pos <= 79:
            return "academic", "Academic stress, 18 items"
        return "procrastination", "Academic procrastination, 16 items"
    if key == "E" and pos >= 5:
        return "frequency", "Psychological stress, 15 frequency questions"
    return "questionnaire", "Source questionnaire and released fields"


def options(key, pos, responses, scale):
    # Use fixed releases' observed categories for validation. Continuous fields
    # keep their original numeric representation. D ranks come from the codebook.
    if key == "D" and pos >= 12:
        ranks = {}
        for pair in scale.split("| ", 1)[1].split(";"):
            number, label = pair.split("=", 1)
            ranks[label.replace("’", "'")] = int(number)
        return [(label, ranks[label.replace("’", "'")]) for label in responses]
    if key == "E" and pos >= 5:
        return [
            (label, i)
            for i, label in enumerate(
                ["Never", "Rarely", "Sometimes", "Often", "Always"], 1
            )
        ]
    if len(responses) <= 12:
        return [(label, None) for label in responses]
    return []


def catalog(inventory, tables, fields):
    rows = {
        k: []
        for k in (
            "source",
            "survey_release",
            "instrument",
            "question",
            "response_option",
        )
    }
    for key, source in inventory.items():
        release = key + "_v" + str(source["Version"])
        filename = source["Local primary file"]
        digest = hashlib.sha256((ROOT / filename).read_bytes()).hexdigest()
        rows["source"].append((key, source["Title"]))
        rows["survey_release"].append(
            (
                release,
                key,
                int(source["Version"]),
                source["Attribution"],
                source["Release URL"],
                source["License"],
                source["Release date"],
                filename,
                digest,
                len(tables[key]),
                BASIS[key],
            )
        )
        seen = set()
        for field in fields:
            if field[1] != release:
                continue
            pos = field[2]
            code, title = section(key, pos)
            if code not in seen:
                rows["instrument"].append((release, code, title))
                seen.add(code)
            scope = field[10].split(".")[0]
            reverse = {"Yes": True, "No": False, "Not applicable": None}[field[9]]
            rows["question"].append(
                (
                    release,
                    pos,
                    code,
                    field[3],
                    field[4],
                    field[5],
                    field[6],
                    field[7],
                    reverse,
                    scope,
                    field[17],
                )
            )
            if scope in HANDLED or key == "E" and pos >= 5:
                labels = sorted(
                    {review.cleaned(s) for s in tables[key].iloc[:, pos - 1]}
                    - {"", "prefer not to say"}
                )
                for label, rank in options(key, pos, labels, field[7]):
                    rows["response_option"].append((release, pos, label, rank))
    return rows


def emit_catalog(rows):
    # psql COPY text protocol. Escape backslashes and control characters, including
    # literal backslash-dot, so source labels cannot end COPY or become SQL.
    def encode(value):
        if value is None:
            return r"\N"
        return (
            str(value)
            .replace("\\", "\\\\")
            .replace("\t", "\\t")
            .replace("\r", "\\r")
            .replace("\n", "\\n")
        )

    for table, entries in rows.items():
        print(f"COPY survey.{table} FROM STDIN;")
        for row in entries:
            print("\t".join(map(encode, row)))
        print(r"\.")


def status(value):
    if not value.strip():
        return "blank"
    if value.strip().casefold() == "prefer not to say":
        return "refused"
    return "valid"


def classification(key, frame):
    _, selection, _, _ = review.cohort(key, frame)
    if key == "E":
        # Stage-only rows are outside the retained ledger. Preserve source ordinals.
        return selection.map({True: "omit", False: "excluded"})
    return selection.map({True: "eligible", False: "excluded"})


def reconcile(cur, release, limit, expected, fields):
    actual = cur.execute(
        """
        SELECT decision,count(*) FROM survey.survey_response
        WHERE release_id=%s AND record_no<=%s GROUP BY decision
    """,
        (release, limit),
    ).fetchall()
    if dict(actual) != expected[expected != "omit"].value_counts().to_dict():
        raise ValueError(f"Cohort mismatch for {release}")
    stats = cur.execute(
        """
        SELECT position,count(*),count(*) FILTER (WHERE status='blank'),
               count(*) FILTER (WHERE status='refused'),count(*) FILTER (WHERE status='valid')
        FROM survey.answer WHERE release_id=%s AND record_no<=%s GROUP BY position
    """,
        (release, limit),
    ).fetchall()
    counts = {p: tuple(v) for p, *v in stats}
    for field in fields:
        if field[10].split(".")[0] in HANDLED and counts.get(field[2]) != tuple(
            map(int, field[12:16])
        ):
            raise ValueError(f"Denominator mismatch for {field[0]}")


def ingest(cur, release, frame, fields, through):
    key = release.split("_")[0]
    limit = min(len(frame), through) if through else len(frame)
    selected = frame.iloc[:limit]
    decisions = classification(key, selected)
    cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (release,))
    present = {
        x[0]
        for x in cur.execute(
            "SELECT record_no FROM survey.survey_response WHERE release_id=%s AND record_no<=%s",
            (release, limit),
        )
    }
    new = [
        i
        for i in range(1, limit + 1)
        if i not in present and decisions.iat[i - 1] != "omit"
    ]
    evidence_col = next(
        (f[2] - 1 for f in fields if f[10].startswith("eligibility.")), None
    )
    answer_cols = [f[2] for f in fields if f[10].split(".")[0] in HANDLED]
    if new:
        batch = cur.execute(
            """
            INSERT INTO survey.import_batch(release_id,mode,through_record)
            VALUES (%s,%s,%s) RETURNING batch_id
        """,
            (release, "prefix_replay" if through else "historical", limit),
        ).fetchone()[0]
        eligible = [i for i in new if decisions.iat[i - 1] == "eligible"]
        subjects = cur.execute(
            """
            INSERT INTO survey.respondent(release_id)
            SELECT %s FROM generate_series(1,%s) RETURNING respondent_id
        """,
            (release, len(eligible)),
        ).fetchall()
        ids = {i: uid for i, (uid,) in zip(eligible, subjects, strict=True)}
        with cur.copy("COPY survey.survey_response FROM STDIN") as sink:
            for i in new:
                evidence = (
                    selected.iat[i - 1, evidence_col]
                    if evidence_col is not None
                    else None
                )
                sink.write_row(
                    (release, i, batch, decisions.iat[i - 1], evidence, ids.get(i))
                )
        with cur.copy("COPY survey.answer FROM STDIN") as sink:
            for i in eligible:
                row = selected.iloc[i - 1].tolist()
                for pos in answer_cols:
                    token = row[pos - 1]
                    sink.write_row((release, i, pos, status(token), token))
    if limit == len(frame):
        reconcile(cur, release, limit, decisions, fields)
    return len(new)


def load(conn, inputs, through=None, source=None):
    inventory, tables, fields = inputs
    expected = catalog(*inputs)
    inserted = {}
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("SET LOCAL lock_timeout='15s'")
        for name, rows in expected.items():
            # Names are fixed by catalog(). Compare exact content including field wording.
            cur.execute("SET LOCAL DateStyle='ISO, YMD'")
            records = cur.execute(f"SELECT * FROM survey.{name}").fetchall()
            if {tuple(map(str, row)) for row in records} != {
                tuple(map(str, row)) for row in rows
            }:
                raise ValueError(
                    "Database catalog differs from approved release: " + name
                )
        for key, frame in tables.items():
            if source and key != source:
                continue
            release = key + "_v" + str(inventory[key]["Version"])
            inserted[release] = ingest(
                cur, release, frame, [f for f in fields if f[1] == release], through
            )
    return inserted


def connect():
    return psycopg.connect(
        os.environ.get("STRESS_DSN", "dbname=stress_oltp"), autocommit=True
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--catalog",
        action="store_true",
        help="Emit trusted release metadata for the installer",
    )
    parser.add_argument("--source", choices=list(BASIS))
    parser.add_argument(
        "--through",
        type=int,
        help="Replay a historic prefix ending at this 1-based record",
    )
    args = parser.parse_args()
    if args.through is not None and args.through < 1:
        parser.error("through must be positive")
    inputs = approved()
    if args.catalog:
        emit_catalog(catalog(*inputs))
    else:
        with connect() as db:
            print("New records committed", load(db, inputs, args.through, args.source))
