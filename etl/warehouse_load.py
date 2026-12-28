"""Insert only missing committed batches into a private warehouse candidate."""

import json
import shutil

from warehouse import snapshot as ch

TABLES = ("fact_submission", "fact_answer", "fact_import")
BATCH_KEY = "SELECT * FROM stress_dw.fact_import"
LIMIT = 10000


def pages(cursor, size=LIMIT):
    while rows := cursor.fetchmany(size):
        yield rows


def append(path, table, rows):
    if table not in ch.QUERIES:
        raise ValueError("Unknown warehouse table")
    stream = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    ch.query(
        path,
        f"INSERT INTO stress_dw.{table} FORMAT JSONCompactEachRow",
        stream.encode(),
    )


def copy_snapshot(source, dest, root=None):
    # DrvFS does not support POSIX chmod on every mount. Keep relative ClickHouse
    # symlinks internal and copy files independently of the active version.
    root = root or source.resolve()
    for entry in source.iterdir():
        target = dest / entry.name
        if entry.is_symlink():
            link = entry.readlink()
            if link.is_absolute() or not entry.resolve().is_relative_to(root):
                raise ValueError("Unexpected warehouse link")
            target.symlink_to(link)
        elif entry.is_dir():
            target.mkdir()
            copy_snapshot(entry, target, root)
        elif entry.is_file():
            shutil.copyfile(entry, target)
        else:
            raise ValueError("Unexpected file in snapshot")


def batch_key(row):
    return row[0], row[1]


def delta(db, active):
    source = {batch_key(row): row for row in db.execute(ch.QUERIES["fact_import"])}
    existing = (
        {} if active is None else {batch_key(r): r for r in ch.query(active, BATCH_KEY)}
    )
    if any(source.get(key) != old for key, old in existing.items()):
        raise ValueError(
            "Previously imported batch changed. Review the release before rebuilding."
        )
    return [source[key] for key in sorted(source.keys() - existing.keys())]


def project(db, stage, active, batches):
    if active is None:
        ch.query(stage, (ch.HERE / "schema.sql").read_text(encoding="utf-8-sig"))
        for table in ("dim_release", "dim_question", "dim_option"):
            append(stage, table, db.execute(ch.QUERIES[table]).fetchall())
    else:
        copy_snapshot(active, stage)
    ids = [x[1] for x in batches]
    counts = {}
    for table in TABLES:
        command = ch.QUERIES[table]
        if table == "fact_answer":
            command += " AND s.batch_id=ANY(%s)"
        else:
            command += (
                " AND batch_id=ANY(%s)"
                if table == "fact_submission"
                else " WHERE batch_id=ANY(%s)"
            )
        counts[table] = 0
        with db.cursor(name="phase5_" + table) as stream:
            stream.execute(command, (ids,))
            for block in pages(stream):
                append(stage, table, block)
                counts[table] += len(block)
    return counts
