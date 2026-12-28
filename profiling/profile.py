"""Read-only inspection of downloaded survey releases. Run from the project root."""
import hashlib
import json
import zipfile
from pathlib import Path

import pandas as pd
import sys
sys.stdout.reconfigure(encoding="utf-8")

out = Path("profiling")
raw = Path("raw")


def locate(pattern):
    matches = list(raw.glob("*/" + pattern))
    assert len(matches) == 1, matches
    return matches[0]


def digest(data):
    return hashlib.sha256(data).hexdigest()


files = {
    "A": next((raw / "original").glob("*.csv")),
    "B": locate("university*.csv"),
    "C": locate("Data_cleaned.csv"),
    "D": locate("EduMind*.csv"),
    "E": locate("Raw*.xlsx"),
    "F": locate("StressLevelDataset.csv"),
}
origin = json.loads(Path("reference/origin-check/metadata.json").read_bytes())
manifest, inventory, fields, counts = [], [], [], []
tables = {}
for key, path in files.items():
    folder = path.parent
    info = origin if key == "A" else json.loads((folder / "metadata.json").read_bytes())
    if "data_licence" in info:
        source = "https://data.mendeley.com/datasets/" + info["id"] + "/" + str(info["version"])
        version = info["version"]
        license_name = info["data_licence"]["short_name"]
        date = info["publish_date"][:10]
        title = info["name"]
        authors = ", ".join(x.get("first_name", "") + " " + x.get("last_name", "") for x in info["contributors"])
    else:
        source = "https://www.kaggle.com/datasets/" + info["ref"]
        version = info["currentVersionNumber"]
        license_name = info["licenseName"]
        date = info["lastUpdated"][:10]
        title = info["title"]
        authors = info.get("creatorName", info["ref"].split("/")[0])
    for f in sorted(folder.iterdir()):
        if f.is_file():
            manifest.append([key, f.as_posix(), f.stat().st_size, digest(f.read_bytes())])
            if f.suffix == ".zip":
                with zipfile.ZipFile(f) as archive:
                    for name in archive.namelist():
                        if not name.endswith("/"):
                            assert archive.read(name) == (folder / Path(name).name).read_bytes()
    listing = folder / "files.json"
    if listing.exists():
        for item in json.loads(listing.read_bytes()):
            assert digest((folder / item["filename"]).read_bytes()) == item["content_details"]["sha256_hash"]
    # Preserve literal responses such as 'None'. Treat whitespace-only answers as missing.
    data = pd.read_csv(path, keep_default_na=False) if path.suffix == ".csv" else pd.read_excel(path, keep_default_na=False)
    tables[key] = data
    missing = data.apply(lambda col: col.astype(str).str.strip().eq(""))
    inventory.append([key, title, authors, source, version, date, license_name, path.as_posix(),
                      len(data), len(data.columns), missing.sum().sum(), data.duplicated().sum()])
    for i, col in enumerate(data):
        observed = data.loc[~missing[col], col]
        numeric = pd.to_numeric(observed, errors="coerce")
        is_number = numeric.notna().all()
        fields.append([key, i+1, col, str(observed.dtype), missing[col].sum(), observed.nunique(),
                       observed.astype(str).str.strip().nunique(), numeric.min() if is_number else None,
                       numeric.max() if is_number else None, observed.astype(str).str.len().max()])
        if observed.nunique() <= 10 and col != "Timestamp":
            for value, n in observed.value_counts().items():
                counts.append([key, i+1, col, str(value), n, len(observed)])

def export(name, rows, headers):
    frame = pd.DataFrame(rows, columns=headers.split("|"))
    frame.to_csv(out / (name + ".csv"), index=False, encoding="utf-8-sig")
    return frame

A,B,C,D,E,F = tables.values()
ug = A[A.iloc[:,1] == "undergraduate"]
example = (.30*B.Exam_Frequency + .25*B.Assignment_Load + .20*B.Anxiety_Level +
           .10*B.Peer_Pressure + .10*B.Screen_Time - .10*B.Sleep_Hours + .05*(10-B.Family_Support))
raw_b = pd.read_csv(locate("raw_google*.csv"), encoding_errors="replace")
encoded = pd.read_excel(locate("Encoded*.xlsx"))
cluster = pd.read_excel(locate("Clus*.xlsx"))
codebook = pd.read_excel(locate("EduMind*Codebook*"))
five = dict(zip(["never","rarely","sometimes","often","always"], range(1,6)))
check_e = E.iloc[:,4:].apply(lambda s:s.str.strip().str.lower().map(five))
checks = [
    ["A","Undergraduate rows",len(ug)],
    ["A","Repeated undergraduate answer patterns after timestamp omitted, excess",ug.iloc[:,1:].duplicated().sum()],
    ["A","Undergraduate ratings 1 to 5 respectively",str(ug.iloc[:,-1].value_counts().sort_index().tolist())],
    ["B","Raw vs release position-wise matching cells after trimming, timestamp omitted",
     sum((raw_b.iloc[:,i+1].astype(str).str.strip()==B.iloc[:,i].astype(str).str.strip()).sum() for i in range(18))],
    ["B","Example score matches within 0.000001",int((example-B.Stress_Score).abs().lt(1e-6).sum())],
    ["B","Label disagreements using observed split at 10 and 20",int((B.Stress_Level!=pd.cut(B.Stress_Score,[-float("inf"),10,20,float("inf")],labels=["Low","Medium","High"])).sum())],
    ["B","Nonpositive scores",(B.Stress_Score<=0).sum()],
    ["C","Duplicate rows excluding question number",C.iloc[:,1:].duplicated().sum()],
    ["C","Current stress ratings 4 or 5",(C.Current_stress_level>=4).sum()],
    ["D","Undergraduate rows",D.iloc[:,2].eq("Undergraduate").sum()],
    ["D","Repeated 18-item profiles, excess",D.iloc[:,61:79].duplicated().sum()],
    ["D","CSV equals workbook after string conversion",D.astype(str).equals(pd.read_excel(locate("EduMind Dataset.xlsx")).astype(str))],
    ["D","Academic item headers match codebook",codebook.iloc[61:79,2].tolist()==D.columns[61:79].tolist()],
    ["E","Stage 1 through 4",E.iloc[:,3].astype(str).str.fullmatch(r"Stage [1-4]").sum()],
    ["E","Raw ordinal mapping equals encoded table",bool((check_e.values==encoded.values).all())],
    ["E","Encoded matrix equals cluster inputs",encoded.equals(cluster.iloc[:,:15])],
    ["E","Repeated encoded profiles, excess",encoded.duplicated().sum()],
    ["F","Repeated predictor profiles, excess",F.iloc[:,:-1].duplicated().sum()]
]
sheets = {
    "Inventory":export("inventory",inventory,"Source|Title|Attribution|Release URL|Version|Release date|License|Local primary file|Rows|Columns|Blank cells|Repeated rows beyond first"),
    "Checks":export("checks",checks,"Source|Check|Observed"),
    "Fields":export("columns",fields,"Source|Position|Original heading|Inferred type|Blank|Distinct|Distinct trimmed|Min numeric|Max numeric|Max characters"),
    "Distributions":export("distributions",counts,"Source|Position|Original heading|Observed response|Count|Valid denominator"),
    "Files":export("manifest",manifest,"Source|Local path|Bytes|SHA-256")
}
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
report_dir = out.parent / ".runtime/exports/phase1"
report_dir.mkdir(parents=True, exist_ok=True)
with pd.ExcelWriter(report_dir/"Survey audit.xlsx", engine="openpyxl") as writer:
    for name, frame in sheets.items():
        frame.to_excel(writer,sheet_name=name,index=False)
        ws=writer.sheets[name]
        ws.freeze_panes="B2"
        ws.auto_filter.ref=ws.dimensions
        ws.sheet_view.showGridLines=False
        for i,col in enumerate(ws.columns,1):
            width=min(72,max(12,max(len(str(cell.value)) for cell in col)+3))
            ws.column_dimensions[get_column_letter(i)].width=width
            for cell in col:
                cell.alignment=Alignment(vertical="center",wrap_text=True)
                if cell.row==1:
                    cell.font=Font(color="FFFFFF",bold=True)
                    cell.fill=PatternFill("solid",fgColor="143C50")
                elif cell.row%2==0:
                    cell.fill=PatternFill("solid",fgColor="EAF5F3")
        for row in ws.rows:
            ws.row_dimensions[row[0].row].height=max(32,16*max(1+len(str(cell.value))//max(8,int(ws.column_dimensions[cell.column_letter].width)-6) for cell in row))
print(sheets["Inventory"].iloc[:,[0,4,6,8,9,10,11]].to_string(index=False))
assert next(row[2] for row in checks if row[0]=="E") == 603
print(sheets["Checks"].Observed.tolist())
