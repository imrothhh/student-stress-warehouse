"""Verified aggregate inputs only. No database credentials or respondent files."""
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "analytics/results"
NAMES = {"A": "Original academic stress", "B": "University stress survey",
         "C": "Sleep and lifestyle", "D": "EduMind"}
PANELS = {"A": 100, "B": 3000, "C": 300, "D": 847}


def load():
    meta = json.loads((RESULTS / "run.json").read_text())
    current = (ROOT / ".runtime/phase5/CURRENT").read_text().strip()
    if current != meta["warehouse"]:
        raise ValueError("The warehouse has advanced. Refresh and verify Phase 7 before displaying results.")
    for folder, key in [(ROOT / "analytics", "inputs"), (RESULTS, "outputs")]:
        for name, digest in meta[key].items():
            path = folder / name
            if not path.resolve().is_relative_to(folder.resolve()):
                raise ValueError("Invalid manifest path.")
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError("A reviewed file changed. Rerun the Phase 7 verification.")
    tables = {name: pd.read_csv(RESULTS / (name + ".csv")) for name in
              ("distributions", "groups", "associations", "edumind_items", "warehouse_checks")}
    d, g = tables["distributions"], tables["groups"]
    if (d["count"] < 5).any() or (g["selected"] < 5).any() or ((g.denominator-g.selected) < 5).any():
        raise ValueError("Small-cell policy failed.")
    if len(tables["warehouse_checks"]) != 27 or not tables["warehouse_checks"].result.eq("pass").all():
        raise ValueError("Warehouse quality gate failed.")
    return meta, tables


def events():
    path = ROOT / "etl/reports/runs.jsonl"
    records = []
    for line in path.read_text(encoding="utf-8-sig").splitlines()[-100:]:
        try:
            record = json.loads(line)
            records.append({k: record.get(k) for k in
                            ("utc", "status", "stage", "mode", "checks", "submissions", "cells")})
        except (ValueError, TypeError):
            continue
    return pd.DataFrame(records)


def distribution(tables, field):
    d = tables["distributions"]
    d = d[d.field.eq(field)].copy()
    if d.empty:
        return d
    if d["valid"].nunique() != 1 or d["count"].sum() != d["valid"].iloc[0]:
        raise ValueError("Invalid denominator.")
    labels = ["1–2", "1", "2", "3", "4", "5"] if field in ("A09", "A08") else []
    if field.startswith("D") and int(field[1:]) >= 62:
        labels = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
    d["Share"] = d["count"] / d["valid"]
    d["Response"] = d.response
    d["Count"] = d["count"]
    if labels:
        d["_order"] = d.response.map({v:i for i,v in enumerate(labels)})
        d = d.sort_values("_order")
    return d

