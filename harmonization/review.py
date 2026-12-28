"""Phase 2. Inspect pinned local inputs, test proposed rules and export aggregates only."""
import csv
import hashlib
import re
import sys
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "harmonization"
sys.stdout.reconfigure(encoding="utf-8")


def read_csv(name):
    with (ROOT / "profiling" / name).open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cleaned(text):
    return unicodedata.normalize("NFC", str(text)).strip()


def load_inputs():
    manifest = {r["Local path"]: r["SHA-256"] for r in read_csv("manifest.csv")}
    for name, expected in manifest.items():
        p = ROOT / name
        require(p.resolve().is_relative_to(ROOT / "raw"), "Unsafe manifest path")
        require(hashlib.sha256(p.read_bytes()).hexdigest() == expected, "Release changed: " + name)
    inventory = {r["Source"]: r for r in read_csv("inventory.csv")}
    tables = {}
    for key, r in inventory.items():
        path = ROOT / r["Local primary file"]
        require(r["Local primary file"] in manifest, "Unlisted input")
        reader = pd.read_excel if path.suffix == ".xlsx" else pd.read_csv
        df = reader(path, keep_default_na=False, dtype=str)
        require(df.shape == (int(r["Rows"]), int(r["Columns"])), "Shape changed: " + key)
        expected = [c["Original heading"] for c in read_csv("columns.csv") if c["Source"] == key]
        require(list(df.columns) == expected, "Header or order changed: " + key)
        tables[key] = df
    return inventory, tables, len(manifest)


def document(path):
    with zipfile.ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    return " ".join(" ".join(root.itertext()).split())


def verify_instruments(tables, inventory):
    folder = lambda key: (ROOT / inventory[key]["Local primary file"]).parent
    book = pd.read_excel(next(folder("D").glob("*Codebook*")), keep_default_na=False)
    require(book.shape[0] == 95 and book.iloc[:, 2].is_unique, "Ambiguous codebook")
    keyed = book.set_index(book.columns[2], drop=False)
    rows = keyed.loc[tables["D"].columns].reset_index(drop=True)
    require(rows.iloc[3:5, 0].tolist() == ["department", "year"], "D background mismatch")
    stress = rows.iloc[61:79]
    require(stress.iloc[:, 0].tolist() == [f"AS_{i:02}" for i in range(1,19)], "D AS order")
    require(stress.iloc[:, 8].tolist() == ["Yes"]*5 + ["No"]*13, "D key changed")
    survey = document(next(folder("D").glob("*.docx")))
    require("Strongly disagree Disagree Neutral Agree Strongly agree" in survey, "D anchors")
    for col in stress.iloc[:, 2]:
        item = col.split("[")[-1].rstrip("]").strip()
        if col == stress.iloc[8, 2]:
            require(item == "Teachers have unrealistic expectations of me.", "D AS_09 release")
            item = "Teachers have unrealistic expectations."
        require(" ".join(item.split()) in survey, "D questionnaire mismatch: " + item)
    anchors = ["Never","Rarely","Sometimes","Often","Always"]
    questionnaire = document(next(folder("E").glob("*.docx")))
    for number, label in enumerate(anchors,1):
        require(f"{number} = {label}" in questionnaire, "E anchors")
    encoded = pd.read_excel(next(folder("E").glob("Encoded*")))
    raw_items = tables["E"].iloc[:,4:]
    coded = raw_items.apply(lambda s:s.str.strip().map(dict(zip(anchors,range(1,6)))))
    require((coded.to_numpy() == encoded.to_numpy()).all(), "E ordinal cross-check")
    return rows


# One entry per original column, in the pinned release order. Names are semantic,
# the final question keys also include the survey release.
names = {
"A": "submitted_at academic_stage peer_pressure home_academic_pressure study_environment coping_choice daily_habits academic_competition academic_stress",
"B": "age_years gender study_hours_day attendance_pct private_coaching exam_frequency assignment_load sleep_hours_day exercise_response social_media_hours_day screen_hours_day family_income_band peer_pressure family_support anxiety_rating university_type stress_score stress_class",
"C": "local_number age_years gender residence cgpa financial_stress program study_year current_stress depression_rating anxiety_rating workload_overwhelm counseling_use family_health_history social_support academic_focus sleep_hours_night_band bedtime_band sleep_quality sleep_onset_difficulty devices_before_bed caffeine_at_night daytime_sleepiness academic_hours_day_band activity_week diet_quality substance_use chronic_illness sleep_awareness absence_sleep_or_stress perceived_impact",
"E": "gender age_years marital_status study_stage exam_nerves sleep_onset_study lecture_focus distraction study_irritability exam_mood curriculum_difficulty backlog_helplessness cost_burden financial_concentration loneliness friend_difficulty professor_pressure study_motivation university_insomnia",
"F": "anxiety self_esteem health_history depression headache blood_pressure sleep_quality breathing noise living_conditions safety basic_needs academic_performance study_load teacher_relationship career_concern social_support peer_pressure extracurricular bullying stress_class"
}
academic = "student_confidence career_confidence decision_ease time_sufficiency relaxation_time teacher_criticism failure_fear exam_worry teacher_expectations curriculum_load assignment_load falling_behind parental_expectations grade_competition exam_difficulty exam_time_short exam_stress job_worry".split()

# Observed ranges describe this release. Only documented response limits are validation rules.
notes = {
"A01":"Submission time only. Restrict access and omit from reporting and respondent matching.",
"A02":"Use only the undergraduate label. Do not infer stage from stress or age.",
"A05":"One blank among eligible rows. Use 99 for this variable alone.",
"A06":"Single reported coping choice. No efficacy score.",
"A07":"Combined smoking/drinking question. Refusal is a separate response status.",
"A09":"Self-rated academic stress. A value of 4 or 5 is a response category, not a diagnosis.",
"B04":"Attendance percentage. Keep its source-defined period.",
"B05":"Private coaching. This field does not measure tuition expenditure.",
"B06":"Description uses a rating, export header refers to exams per semester. Hold units.",
"B09":"Released Yes/No conflicts with weekly days in documentation and hours in export heading.",
"B17":"Retain signed values. Seven example formula matches. Block exposure tests against the score.",
"B18":"Released category derived from B17. Preserve the label. Do not infer clinical thresholds.",
"C01":"Local sequence for tracing this release only. No public identifier or cross-study link.",
"C05":"Numeric CGPA. Confirm institutional grading scale before comparisons.",
"C09":"Current stress. Reference period and explicit response anchors unconfirmed.",
"C17":"Preserve duration bands including the open ends. No midpoint substitution.",
"C18":"Keep 11-12 AM verbatim pending confirmation of midnight wording.",
"C23":"Only four labels present. Absence of Sometimes does not encode a zero response.",
"C24":"Academic activities include more than out-of-class study. Preserve bands.",
"C29":"Only Yes and No observed. Review any new spelling on refresh.",
"C30":"Combined reason. A positive response cannot be attributed to either cause alone.",
"C31":"Perceived impact direction. Does not measure a change in grades.",
"D01":"Keep age bands. No individual age or midpoint generated.",
"D03":"Explicit degree is authoritative for eligibility. Age and department do not override it.",
"D04":"Header matches codebook department at row 5 of the variables. Trim surrounding spaces only.",
"D05":"Header matches codebook year at row 4 of the variables. Keep ordinal year.",
"D07":"Income band in BDT. Preserve boundary wording including >150000.",
"D08":"Daily study outside class only.",
"D09":"Entertainment screen time only.",
"D10":"Source bins share endpoints. Preserve recorded membership.",
"D11":"Retain work categories. Confirm time period before converting units.",
"D70":"The survey omits the words of me that appear at the end of the release item. Retain both wordings.",
"D74":"Parental expectations are part of the stress instrument. Avoid item versus total.",
"D75":"Grade competition is part of the stress instrument. Avoid item versus total.",
"E04":"Stage 1 to 4 pending clarification. Exclude master and doctoral responses.",
"F21":"Unverified three-class outcome. Neither severity names nor order established."
}


def specification(key, pos, book):
    field = f"{key}{pos:02}"
    unit = "Source text categories"
    role = "Context"
    reverse = "Not applicable"
    if key == "D":
        row = book.iloc[pos-1]
        name = academic[pos-62] if 62 <= pos <= 79 else str(row.iloc[0]).lower()
        unit = str(row.iloc[5])+" | "+str(row.iloc[6])
        if pos >= 12:
            reverse = str(row.iloc[8])
            role = "Academic stress item" if 62 <= pos <= 79 else "Out of scope"
        if pos == 3:
            role = "Degree evidence"
        if pos == 11:
            unit += " | No is the stored label for None"
    else:
        name = names[key].split()[pos-1]
    if key == "A":
        if pos in (3,4,8,9):
            unit = "Ordinal 1–5. Endpoint wording unresolved"
        role = {1:"Restricted metadata",2:"Degree evidence",9:"Academic stress rating"}.get(pos,role)
    elif key == "B":
        unit = {1:"Years",3:"Hours/day",4:"Percent",6:"Documented 1–10 rating, unit disputed",
                7:"Assignment rating 1–10",8:"Hours/day",9:"Yes/No only",10:"Hours/day",11:"Hours/day",
                13:"Peer rating 1–10",14:"Support rating 1–10",15:"Anxiety rating 1–10",
                17:"Signed derived score",18:"Released Low, Medium, High"}.get(pos,unit)
        if pos in (17,18):
            role = "Derived outcome on hold"
    elif key == "C":
        if pos in (6,9,10,11):
            unit="Ordinal 1–5 | numeric anchors unresolved"
        unit={1:"Local integer",2:"Years",5:"CGPA as provided",8:"Year 1–4",17:"Hours/night bands",
              18:"Bedtime bands",24:"Hours/day bands"}.get(pos,unit)
        role={1:"Restricted metadata",9:"Current stress rating"}.get(pos,role)
    elif key == "E":
        if pos==2:
            unit="Years"
        if pos==4:
            role="Stage evidence"
        if pos>4:
            unit="1 Never | 2 Rarely | 3 Sometimes | 4 Often | 5 Always"
            role="Psychological stress item"
    elif key=="F":
        unit="Integer codes | anchors unverified"
        role="Undocumented class" if pos==21 else "Excluded feature"
    return name,unit,role,reverse


def test_release(data, key):
    if key=="A":
        require(data.iloc[:,0].is_unique, "Review repeated submission times")
    if key=="C":
        require(data.iloc[:,0].is_unique, "Review repeated local identifiers")
    if key=="D":
        require(set(data.iloc[:,4])==set("1234") and data.iloc[:,3].str.strip().nunique()==6,"D program/year")
    if key=="B":
        require(set(data.iloc[:,8])=={"Yes","No"},"Exercise domain changed")
        require((pd.to_numeric(data.iloc[:,16])<=0).sum()==137,"B signed scores changed")


def cohort(key, df):
    if key=="A":
        return "Explicit undergraduate", df.iloc[:,1].eq("undergraduate"), "A02", "29 high school, 11 postgraduate"
    if key=="D":
        return "Explicit undergraduate", df.iloc[:,2].eq("Undergraduate"), "D03", "153 postgraduate"
    if key in ("B","C"):
        return "Publisher-reported undergraduate", pd.Series(True,index=df.index), "Release description only", "Separate source panel"
    if key=="E":
        return "Hold",df.iloc[:,3].str.fullmatch("Stage [1-4]"),"E04","603 pending, 6 master and 1 doctoral excluded"
    return "Excluded",pd.Series(False,index=df.index),"No degree evidence","All 1,100 excluded"


def profile(inventory, tables, book):
    cohorts, dictionary, distributions, checks, panels = [],[],[],[],{}
    for key,df in tables.items():
        test_release(df,key)
        status,mask,evidence,reason=cohort(key,df)
        included=mask if key in "ABCD" else pd.Series(False,index=df.index)
        panel=df.loc[included]
        panels[key]=panel
        pending=int(mask.sum()) if key=="E" else 0
        excluded=len(df)-len(panel)-pending
        release=key+"_v"+str(inventory[key]["Version"])
        cohorts.append([key,inventory[key]["Title"],len(df),status,len(panel),pending,excluded,evidence,reason])
        check_fields={"A":slice(1,None),"B":slice(0,16),"C":slice(1,None),"D":slice(61,79),"E":slice(4,None),"F":slice(0,20)}
        signature=df.iloc[:,check_fields[key]]
        checks.append([key,len(df),int(df.duplicated().sum()),int(signature.duplicated().sum()),
                       int(signature.loc[mask].duplicated().sum()) if mask.any() else None,
                       {"A":"Answers except timestamp","B":"16 inputs","C":"Answers except Q number",
                        "D":"18 academic items","E":"15 frequency items (pending)","F":"20 input fields"}[key]])
        for pos,col in enumerate(df,1):
            field=f"{key}{pos:02}"
            name,unit,role,reverse=specification(key,pos,book)
            raw=df[col]
            clean=raw.map(cleaned)
            blank=clean.eq("")
            refusal=clean.str.casefold().eq("prefer not to say")
            valid=~(blank | refusal)
            eligible=valid & included
            vals=clean[valid]
            numeric=pd.to_numeric(vals, errors="coerce")
            kind="text"
            domain=""
            if numeric.notna().all():
                kind="integer" if (numeric%1==0).all() else "decimal"
                domain=f"{numeric.min()} to {numeric.max()}"
            if vals.nunique()<=12:
                domain=" | ".join(sorted(vals.unique()))
                for val in sorted(vals.unique()):
                    distributions.append([field,val,int(clean.eq(val).sum()),int(eligible.sum() and (eligible & clean.eq(val)).sum()),int(eligible.sum())])
            if field=="A01":
                domain="Restricted"
            if field in {"A03","A04","A08","A09","C06","C09","C10","C11"}:
                require(numeric.between(1,5).all() and kind=="integer",field+" invalid ordinal")
            if field in {"B06","B07","B13","B14","B15"}:
                require(numeric.between(1,10).all(),field+" invalid rating")
            if key=="D" and pos>=12:
                labels={part.split("=",1)[1].replace("’","'") for part in unit.split("| ",1)[1].split(";")}
                require({x.replace("’","'") for x in vals}<=labels,field+" unmapped label")
            target="answer"
            if field in {"A01","C01"}:
                target="provenance"
            elif role in {"Degree evidence","Stage evidence"}:
                target="eligibility"
            elif role=="Derived outcome on hold":
                target="supplied_metric"
            elif key=="F" or role=="Out of scope":
                target="archive"
            elif key=="E":
                target="pending"
            treatment="Retain native value"
            if field=="D04":
                treatment="Trim for display key, preserve source"
            elif role=="Academic stress item":
                treatment="Preserve label and codebook rank. Total on hold"
            elif key=="E" and pos>4:
                treatment="Retain label. Check against encoded copy"
            elif target in ("archive","provenance","pending"):
                treatment="Withhold from analysis"
            elif field=="A07":
                treatment="Preserve refusal as response status"
            elif field=="A05":
                treatment="Retain blank as missing"
            elif field in {"B06","B09","B17","B18"}:
                treatment="Flag documentation conflict"
            note=notes.get(field,"")
            if key=="D" and role=="Out of scope":
                note="Personality or procrastination. Retain in source archive only."
            if key=="F" and not note:
                note="Degree and instrument unverified. No analytical use."
            dictionary.append([field,release,pos,col,name,role,kind,unit,domain,reverse,
                               target+"."+release.lower()+"."+name,treatment,len(panel),int((included&blank).sum()),
                               int((included&refusal).sum()),int(eligible.sum()),int((raw!=clean).sum()),note])
    return cohorts,dictionary,distributions,checks,panels

def verify_results(tables, cohorts, dictionary, checks, panels, pairs):
    require(len(dictionary)==193 and len({r[10] for r in dictionary})==193, "Nonunique field target")
    fields = {r[0]:r for r in dictionary}
    require(len(fields)==193 and all(r[4] and r[7] for r in dictionary),"Incomplete mapping")
    require([r[4:7] for r in cohorts]==[[100,0,40],[3000,0,0],[300,0,0],
                                          [847,0,153],[0,603,7],[0,0,1100]], "Cohort mismatch")
    require(all(sum(r[4:7])==r[2] for r in cohorts), "Unreconciled population")
    require(all(r[12]==sum(r[13:16]) for r in dictionary), "Invalid field denominator")
    require([r[0] for r in dictionary if r[13]]==["A05"] and fields["A05"][15]==99, "A environment")
    require(fields["A07"][14:16]==[6,94] and fields["A09"][15]==100, "A refusal or rating")
    require([r[2] for r in checks]==[0]*6, "Unexpected repeated full row")
    require([r[3] for r in checks]==[8,0,0,20,2,0],"Review repeated patterns")
    require([r[4] for r in checks]==[7,0,0,18,2,None],"Review within-cohort repeats")
    require(fields["D70"][17],"Missing instrument discrepancy")
    require(fields["D04"][16]==41 and panels["D"].iloc[:,3].str.strip().nunique()==6,"D display changes")
    require(fields["D04"][4]=="department" and fields["D05"][4]=="year","D label mapping")
    require(len({r[10] for r in dictionary if r[5]=="Academic stress item"})==18, "Lost items")
    require(sum(r[5]=="Out of scope" for r in dictionary)==66,"D scope")
    permitted={"Equivalent category","Equivalent categories","Equivalent unit","Equivalent labels","Partial",
               "Incompatible outcome","Incompatible construct","Incompatible measure","Incompatible identifier","Blocked association"}
    for row in pairs.itertuples(index=False,name=None):
        require(len(row)==5 and row[2] in permitted and all(row), "Invalid compatibility row")
        require(set(re.findall(r"[A-F]\d{2}",row[1]))<=fields.keys(), "Unknown comparison ID")
    for key, frame in tables.items():
        require(not frame.apply(lambda v:v.str.strip().eq("")).any().any() or key=="A",key+" unexpected blank")
    require(panels["A"].iloc[:,8].value_counts().sort_index().tolist()==[4,8,26,39,23],"A benchmark")
    require((pd.to_numeric(panels["C"].iloc[:,8])>=4).sum()==79,"C benchmark")
    require(tables["A"].iloc[:,1].value_counts().sort_values().tolist()==[11,29,100],"A eligibility")
    require(tables["E"].iloc[:,3].value_counts().sort_values().tolist()==[1,6,73,174,176,180],"E stage mix")
    require(((panels["D"].iloc[:,3].str.strip()!=panels["D"].iloc[:,3]).sum())==33,"D whitespace")
    require(tables["D"].iloc[:,61:79].isin(["Strongly disagree","Disagree","Neutral","Agree","Strongly agree"]).all().all(),"D labels")


def save_workbook(sheets):
    report_dir = ROOT / ".runtime/exports/phase2"
    report_dir.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(report_dir/"Phase 2 audit.xlsx",engine="openpyxl") as writer:
        for name,frame in sheets.items():
            frame.to_excel(writer,index=False,sheet_name=name)
            ws=writer.sheets[name]
            ws.sheet_view.showGridLines=False
            ws.freeze_panes="B2"
            ws.auto_filter.ref=ws.dimensions
            ws.sheet_properties.pageSetUpPr.fitToPage=True
            ws.page_setup.orientation="landscape"
            ws.page_setup.fitToWidth=1
            ws.page_setup.fitToHeight=0
            ws.print_title_rows="1:1"
            for i,column in enumerate(ws.columns,1):
                width=min(58,max(13,max(len(str(c.value or "")) for c in column)+3))
                ws.column_dimensions[get_column_letter(i)].width=width
                for cell in column:
                    cell.alignment=Alignment(wrap_text=True,vertical="center")
                    if cell.row==1:
                        cell.fill=PatternFill("solid",fgColor="143C50")
                        cell.font=Font(color="FFFFFF",bold=True)
                    elif cell.row%2==0:
                        cell.fill=PatternFill("solid",fgColor="E6F4F2")
                    if cell.data_type=="f":
                        cell.data_type="s"
            for row in ws.rows:
                lines=max(1+len(str(cell.value or ""))//max(8,int(ws.column_dimensions[cell.column_letter].width)-8) for cell in row)
                ws.row_dimensions[row[0].row].height=min(370,max(34,18*(lines+1)))


def main():
    inventory,tables,n=load_inputs()
    book=verify_instruments(tables,inventory)
    groups,dictionary,dist,dups,panels=profile(inventory,tables,book)
    pairs=pd.read_csv(OUT/"compatibility.csv",keep_default_na=False)
    verify_results(tables,groups,dictionary,dups,panels,pairs)
    def frame(rows,headers):
        return pd.DataFrame(rows,columns=headers.split("|"))
    guide=[
        ["Purpose","Review source-specific fields and population rules before integration. Outputs contain aggregate counts only."],
        ["Cohorts","Explicit degree evidence in A and D. B and C rely on study descriptions. E is pending. F is excluded."],
        ["Fields","Use Ctrl+F or the Field filter to find the IDs cited in Comparisons. Positions start at 1 in the primary file."],
        ["Proposed logical target","A namespace for review. Each source retains its version and question. Storage hint describes parsing only."],
        ["Reverse flag","Codebook direction only. No rating is reversed in these outputs. The original wording is in the field header."],
        ["Observed domain","Release-wide values after display trimming. Observed limits are not automatically questionnaire limits."],
        ["Responses","Only fields with at most 12 valid response options. Zero valid panel rows for E and F means the source is held or excluded."],
        ["Denominators","Per field, panel rows = blanks + refused + valid. A05 and A07 use different denominators. Do not sum item counts as people."],
        ["Repeated profiles","Counts beyond the first matching pattern. These similarities trigger review. All responses are retained."],
        ["Matches","Comparable categories permit source-specific labels. Partial matches permit thematic discussion. Blocked outcomes or associations require separate handling."],
        ["Source IDs","A Original | B University | C Sleep and lifestyle | D EduMind | E Anbar | F Kaggle factors. Full provenance in Sources."],
        ["Privacy","Internal academic review. Restrict the workbook and withhold small subgroup results from the public dashboard."]
    ]
    sheets={
        "Guide":frame(guide,"Worksheet or term|How to interpret it"),
        "Cohorts":frame(groups,"ID|Source|Input|Evidence panel|Eligible|Pending|Excluded|Basis|Scope note"),
        "Comparisons":pairs,
        "Fields":frame(dictionary,"Field|Release|Position|Exact release header|Meaning key|Role|Storage hint|Instrument or unit|Observed domain or range|Reverse flag|Proposed logical target|Proposed action|Panel rows|Blanks|Refused|Valid|Outer spaces full release|Review note"),
        "Repeated profiles":frame(dups,"ID|Input|Extra full rows|Extra profiles in release|Extra profiles in selected or pending group|Signature"),
        "Responses":frame(dist,"Field|Native response for display|Release count|Valid panel count|Valid panel denominator"),
        "Sources":pd.DataFrame(inventory.values())[['Source','Title','Release URL','Version','License','Local primary file']]
    }
    targets={"Cohorts":"cohorts","Fields":"dictionary","Repeated profiles":"repeats","Responses":"native_counts"}
    for name,stem in targets.items():
        sheets[name].to_csv(OUT/(stem+".csv"),index=False,encoding="utf-8-sig")
    save_workbook(sheets)
    print(f"{n} source files verified. {len(dictionary)} fields. {len(pairs)} compatibility decisions.")
    print(sheets["Cohorts"].iloc[:,[0,2,4,5,6]].to_string(index=False))


if __name__=="__main__":
    main()