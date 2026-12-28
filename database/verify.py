"""Verify the committed release against original tokens without displaying any submissions."""

import csv

import psycopg
from load import HANDLED, OUT, approved, classification, connect, status


def check(condition, message):
    if not condition:
        raise ValueError(message)


def compare(db, inputs):
    inventory, tables, fields = inputs
    with db.transaction(), db.cursor() as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        result = cur.execute("SELECT * FROM survey.coverage ORDER BY release_id")
        header = [c.name for c in result.description]
        rows = result.fetchall()
        check(len(rows) == 6, "Expected six releases")
        check(
            cur.execute("SELECT count(*) FROM survey.question").fetchone()[0] == 193,
            "Question count",
        )
        check(
            cur.execute("SELECT count(*) FROM survey.respondent").fetchone()[0] == 4247,
            "Respondent count",
        )
        check(
            cur.execute("SELECT count(*) FROM survey.eligible_answers").fetchone()[0]
            == 81416,
            "Held metrics leaked",
        )
        check(
            cur.execute(
                "SELECT count(native_rank) FROM survey.eligible_answers WHERE instrument_key='academic'"
            ).fetchone()[0]
            == 847 * 18,
            "D ranks",
        )
        check(
            cur.execute(
                "SELECT count(*) FROM survey.eligible_answers WHERE reverse_key"
            ).fetchone()[0]
            == 847 * 5,
            "D direction",
        )
        check(
            cur.execute(
                "SELECT count(*) FROM survey.answer WHERE status='valid' AND raw_value<>btrim(raw_value)"
            ).fetchone()[0]
            == 33,
            "D source whitespace",
        )
        check(
            cur.execute("""
                SELECT count(*) FROM survey.respondent r
                LEFT JOIN survey.survey_response s USING(release_id,respondent_id)
                WHERE s.record_no IS NULL
            """).fetchone()[0]
            == 0,
            "Unreferenced respondent",
        )
        for key, df in tables.items():
            rel = key + "_v" + str(inventory[key]["Version"])
            cols = [
                f[2] for f in fields if f[1] == rel and f[10].split(".")[0] in HANDLED
            ]
            decisions = classification(key, df)
            stored = cur.execute(
                """
                SELECT record_no,decision FROM survey.survey_response
                WHERE release_id=%s ORDER BY record_no
            """,
                (rel,),
            ).fetchall()
            check(
                stored
                == [
                    (i, decision)
                    for i, decision in enumerate(decisions, 1)
                    if decision != "omit"
                ],
                f"{key} record classification",
            )
            cur.execute(
                """
                SELECT record_no,position,status,raw_value FROM survey.answer
                WHERE release_id=%s ORDER BY record_no,position
            """,
                (rel,),
            )
            for no, row in enumerate(df.itertuples(index=False, name=None), 1):
                if decisions.iat[no - 1] != "eligible":
                    continue
                for pos in cols:
                    token = row[pos - 1]
                    check(
                        cur.fetchone() == (no, pos, status(token), token),
                        f"Mismatch in {rel}, field {pos}",
                    )
            check(cur.fetchone() is None, "Unexpected answer in " + rel)
        check(
            [sum(x[i] for x in rows) for i in range(2, 11)]
            == [6150, 5547, 4247, 0, 1300, 87416, 1, 6, 6000],
            "Unexpected load totals",
        )
        check(
            not any(
                cur.execute("""
            SELECT has_table_privilege(current_user,'survey.answer','UPDATE'),
                   has_table_privilege(current_user,'survey.answer','DELETE'),
                   has_table_privilege(current_user,'survey.question','INSERT')
        """).fetchone()
            ),
            "Expected restricted ingestion role",
        )
    return header, rows


def rejection_tests(db):
    # Every attempted write runs in a savepoint. Even a regression rolls back.
    eligible = db.execute(
        "SELECT min(record_no) FROM survey.survey_response WHERE release_id='A_v2' AND decision='eligible'"
    ).fetchone()[0]
    excluded = db.execute(
        "SELECT min(record_no) FROM survey.survey_response WHERE release_id='A_v2' AND decision='excluded'"
    ).fetchone()[0]
    tests = [
        ("duplicate answer", eligible, 9, "valid", "3", "23505"),
        ("outside rating scale", eligible, 9, "valid", "6", "23514"),
        ("timestamp", eligible, 1, "valid", "1", "23514"),
        ("excluded submission", excluded, 9, "valid", "3", "23514"),
        ("status mismatch", eligible, 9, "blank", "3", "23514"),
        ("unknown question", eligible, 100, "valid", "3", "23514"),
    ]
    with db.transaction(force_rollback=True):
        for label, record, pos, flag, value, code in tests:
            try:
                with db.transaction():
                    db.execute(
                        "INSERT INTO survey.answer VALUES ('A_v2',%s,%s,%s,%s)",
                        (record, pos, flag, value),
                    )
            except psycopg.Error as exc:
                check(exc.sqlstate == code, "Unexpected failure in " + label)
            else:
                raise ValueError("Unexpected acceptance: " + label)
    print("Rejected all six prohibited writes. All test changes rolled back.")


if __name__ == "__main__":
    inputs = approved()
    with connect() as db:
        columns, summary = compare(db, inputs)
        rejection_tests(db)
    with (OUT / "coverage.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(summary)
    print(
        "PASS: 6,150 source decisions, 5,547 retained records and 87,416 stored cells matched the pinned files."
    )
    print(
        "PASS: eligibility, refusal, missingness, native ranks, held metrics and write permissions."
    )
