"""Check the public academic submission without private raw data or live services."""
from pathlib import Path
import ast
import base64
import csv
import hashlib
import json
import re
import subprocess
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
    )
    tracked = result.stdout.decode("utf-8").split("\0")
    tracked = [name for name in tracked if name]
    assert tracked, "Submission has no tracked files"
    names = set(tracked)
    for name in tracked:
        parts = Path(name).parts
        base = parts[-1]
        assert parts[0] not in {"raw", ".runtime", "reference", ".ruff_cache"}, name
        assert "__pycache__" not in parts, name
        assert not base.endswith((".pyc", ".dump")), name
        assert not (base == ".env" or base.startswith(".env.") and base != ".env.example"), name
        assert name != ".streamlit/secrets.toml", name
        assert (ROOT / name).is_file(), name
        assert (ROOT / name).stat().st_size < 50 * 1024 * 1024, name
    assert ".env.example" in names, "Missing credential template"
    assert ".gitattributes" in names, "Missing byte-preservation rules"
    print(f"PASS: {len(tracked)} tracked files; private paths excluded")

    links = 0
    for name in tracked:
        path = ROOT / name
        if path.suffix == ".py":
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=name)
        if path.suffix.lower() != ".md":
            continue
        for match in re.finditer(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8-sig")):
            url = match.group(1).strip("<>")
            parsed = urlsplit(url)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            target = (path.parent / unquote(parsed.path)).resolve()
            assert target.is_relative_to(ROOT), f"Link outside submission: {name}"
            rel = target.relative_to(ROOT).as_posix()
            assert rel in names or any(n.startswith(rel.rstrip("/") + "/") for n in names), (
                f"Missing or incorrectly cased tracked link: {name} -> {rel}"
            )
            if parsed.fragment and target.suffix.lower() == ".md":
                headings = re.findall(
                    r"^#+ (.+)$", target.read_text(encoding="utf-8-sig"), re.M
                )
                slugs = [
                    re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                    for h in headings
                ]
                assert unquote(parsed.fragment) in slugs, f"Missing heading: {name}"
            links += 1
    print(f"PASS: Python syntax and {links} tracked local document links")

    meta = json.loads((ROOT / "analytics/results/run.json").read_text())
    hashes = 0
    for folder, key in [("analytics", "inputs"), ("analytics/results", "outputs")]:
        for name, expected in meta[key].items():
            actual = hashlib.sha256((ROOT / folder / name).read_bytes()).hexdigest()
            assert actual == expected, f"Changed reviewed analysis file: {folder}/{name}"
            hashes += 1
    print(f"PASS: {hashes} reviewed analysis file hashes")

    notebook = json.loads(
        (ROOT / "notebooks/Student_Stress_Platform_Presentation.ipynb").read_text(
            encoding="utf-8"
        )
    )
    cells = [c for c in notebook["cells"] if c["cell_type"] == "code"]
    assert cells and all(c.get("execution_count") is not None for c in cells)
    images = 0
    for cell in cells:
        for output in cell.get("outputs", []):
            assert output.get("output_type") != "error", "Saved notebook error"
            encoded = output.get("data", {}).get("image/png")
            if encoded:
                data = base64.b64decode("".join(encoded) if isinstance(encoded, list) else encoded)
                assert data.startswith(b"\x89PNG\r\n\x1a\n"), "Invalid saved chart"
                images += 1
    assert images >= 1, "No saved presentation charts"
    print(f"PASS: {len(cells)} executed notebook cells; {images} saved charts")

    reports = [
        "reports/Student_Stress_Project_Summary_Nin_Ponharoth.pdf",
        "reports/phase7/Student stress findings.pdf",
        "reports/phase7/Stress analysis.xlsx",
        "reports/phase1/Survey audit.xlsx",
        "reports/phase2/Phase 2 audit.xlsx",
    ]
    for name in reports:
        assert name in names, f"Missing report: {name}"
        content = (ROOT / name).read_bytes()
        if name.endswith(".pdf"):
            assert content.startswith(b"%PDF-") and b"%%EOF" in content[-1024:], name
        else:
            with zipfile.ZipFile(ROOT / name) as archive:
                assert "xl/workbook.xml" in archive.namelist(), name
                assert archive.testzip() is None, name
    print("PASS: both PDFs and all three XLSX workbooks")

    for file, count in [("warehouse-checks.csv", 27), ("independent-checks.csv", 21)]:
        with (ROOT / "docker/evidence" / file).open(encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == count and all(row["result"] == "pass" for row in rows), file
    with (ROOT / "docker/evidence/coverage.csv").open(encoding="utf-8-sig") as stream:
        coverage = list(csv.DictReader(stream))
    assert sum(int(row["submissions"]) for row in coverage) == 4247
    assert sum(int(row["cells"]) for row in coverage) == 81416
    print("PASS: archived 27 warehouse / 21 report checks and release denominators")
    print("Submission package checks passed. Live ETL and Docker integration require private raw data.")


if __name__ == "__main__":
    main()
