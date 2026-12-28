"""Design the review workbook from approved aggregate files only."""

import csv
import hashlib
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
REPORTS = HERE.parent / ".runtime/exports/phase7"
NAVY = "103249"
TEAL = "006C68"
INK = "122F43"
AQUA = "E5F3F0"
SLATE = "EAF1F5"


def read(stem):
    with (RESULTS / (stem + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def validated():
    meta = json.loads((RESULTS / "run.json").read_text())
    for folder, keys in [(HERE, "inputs"), (RESULTS, "outputs")]:
        for name, digest in meta[keys].items():
            if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
                raise ValueError("Stale output or changed source. Rerun analysis.py.")
    if (HERE.parent / ".runtime/phase5/CURRENT").read_text().strip() != meta[
        "warehouse"
    ]:
        raise ValueError("Warehouse changed. Rerun analysis.py.")
    return meta


def sheet(book, title, heading, note, widths, headers, rows, freeze="B5"):
    page = book.create_sheet(title)
    page.sheet_view.showGridLines = False
    page.sheet_view.zoomScale = 85
    page.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    page.sheet_properties.tabColor = TEAL
    page.page_setup.orientation = "landscape"
    page.page_setup.paperSize = page.PAPERSIZE_A3
    page.page_setup.fitToWidth = 1
    page.page_setup.fitToHeight = 0
    page.print_title_rows = "1:4"
    page.freeze_panes = freeze
    page.sheet_properties.outlinePr.summaryBelow = True
    for j, w in enumerate(widths, 1):
        page.column_dimensions[get_column_letter(j)].width = w
    for i, value, height in [(1, heading, 38), (2, note, 46)]:
        page.merge_cells(start_row=i, start_column=1, end_row=i, end_column=len(widths))
        cell = page.cell(i, 1, value)
        cell.fill = PatternFill("solid", fgColor=NAVY if i == 1 else AQUA)
        cell.font = Font(
            name="Calibri",
            size=17 if i == 1 else 11,
            bold=i == 1,
            color="FFFFFF" if i == 1 else INK,
        )
        cell.alignment = Alignment(
            horizontal="left", vertical="center", wrap_text=True, indent=1
        )
        page.row_dimensions[i].height = height
    page.row_dimensions[3].height = 6
    page.row_dimensions[4].height = 34
    for j, label in enumerate(headers, 1):
        cell = page.cell(4, j, label)
        cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=TEAL)
        cell.alignment = Alignment(
            vertical="center", horizontal="left", wrap_text=True, indent=1
        )
    for i, values in enumerate(rows, 5):
        if len(values) != len(headers):
            raise ValueError(title + " column mismatch")
        height = 29
        for j, value in enumerate(values, 1):
            cell = page.cell(i, j, value)
            if cell.data_type == "f":
                cell.data_type = "s"
            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True,
                indent=1,
                horizontal="right" if isinstance(value, (int, float)) else "left",
            )
            cell.font = Font(
                name="Calibri", size=11, bold=j == 1, color=TEAL if j == 1 else INK
            )
            cell.fill = PatternFill("solid", fgColor=SLATE if i % 2 else "FFFFFF")
            if isinstance(value, str):
                height = max(
                    height, 17 * (1 + len(value) // max(6, widths[j - 1] - 6)) + 7
                )
            elif isinstance(value, int):
                cell.number_format = "#,##0"
            elif isinstance(value, float):
                cell.number_format = (
                    "0.0%"
                    if headers[j - 1] == "Share"
                    else "0.000000"
                    if headers[j - 1].endswith("p")
                    else "0.000"
                )
        page.row_dimensions[i].height = min(height, 135)
    page.auto_filter.ref = f"A4:{get_column_letter(len(widths))}{len(rows) + 4}"
    return page


def make():
    meta = validated()
    book = Workbook()
    book.remove(book.active)
    intro = [
        [
            "A · Original",
            "100 explicit undergraduates",
            "Academic stress index (A09). 62 chose 4 or 5. A05 has 99 valid study environments.",
        ],
        [
            "B · University",
            "3,000 publisher-reported",
            "Workload, sleep and social context. The released score and its class remain on hold.",
        ],
        [
            "C · Sleep and lifestyle",
            "300 publisher-reported",
            "Current stress (C09). 79 chose 4 or 5. The academic and current ratings have different prompts.",
        ],
        [
            "D · EduMind",
            "847 explicit undergraduates",
            "Individual stress items only. D78 measures agreement about stressful exams. D62–D66 retain the original direction.",
        ],
        [
            "E and F",
            "No eligible responses",
            "Stage-only rows were omitted. Unknown degree status excludes F. The coverage sheet carries their audit counts.",
        ],
        [
            "How to read the IDs",
            "Letter + field position",
            "A08 is column 8 in A. Connect these references to the release-specific Phase 2 dictionary.",
        ],
        [
            "Reading a percentage",
            "Selected / valid in the group",
            "4 or 5 describes two recorded response codes. Clinical cutoffs have not been established.",
        ],
        [
            "Interpreting tests",
            "13 exploratory comparisons",
            "Spearman for ordered variables and Kruskal–Wallis for unordered groups. All tests retain the complete ordinal outcome.",
        ],
        [
            "Uncertainty",
            "Intervals and adjusted p",
            "95% paired bootstrap intervals apply to rho individually. Use Holm p for the 13 comparisons. Ask which differences matter substantively.",
        ],
        [
            "Privacy",
            "Internal use",
            "Cells of 1–4 are combined or withheld with complementary suppression. C07 program splits and outer C17 sleep groups are withheld. Never publish row data.",
        ],
        [
            "Reproduction",
            meta["utc"][:10] + " UTC",
            f"ClickHouse snapshot {meta['warehouse']} · {meta['permutations']:,} permutations · {meta['bootstrap']:,} resamples per rho.",
        ],
    ]
    sheet(
        book,
        "Guide",
        "Student academic stress   /   Phase 7 review",
        "These are survey-specific results. Use one outcome and release at a time. All sheets contain aggregate results.",
        [31, 35, 84],
        ["Section", "Scope", "Interpretation"],
        intro,
    )
    rows = []
    for r in read("associations"):
        rows.append(
            [
                r["field"],
                r["outcome"],
                r["factor"],
                int(r["pairs"]),
                r["test"],
                float(r["statistic"]),
                r["effect_name"],
                float(r["effect"]),
                *[
                    float(r[k]) if r[k] else None
                    for k in ("ci_low", "ci_high", "permutation_p", "holm_p")
                ],
            ]
        )
    sheet(
        book,
        "Associations",
        "Association tests   /   full response scales",
        "For ordered exposures read rho and its interval. For unordered categories read H and H / (n – 1), the rank effect size. Blank intervals apply to nominal tests. P values use fixed margins.",
        [11, 13, 34, 12, 21, 14, 23, 14, 14, 14, 16, 16],
        [
            "Field",
            "Outcome",
            "Exposure",
            "Pairs",
            "Method",
            "Statistic",
            "Effect type",
            "Effect",
            "CI low",
            "CI high",
            "Raw p",
            "Holm p",
        ],
        rows,
        "C5",
    )
    rows = [
        [
            r["field"],
            r["outcome"],
            r["factor"],
            r["category"],
            r["response"],
            int(r["selected"]),
            int(r["denominator"]),
            int(r["selected"]) / int(r["denominator"]),
        ]
        for r in read("groups")
    ]
    sheet(
        book,
        "Groups",
        "Group comparisons   /   counts behind each percentage",
        "Each denominator is the number who answered both items in that subgroup. A03, A04 and A08 have grouped display bands. C07 splits and the outer two C17 bands are withheld.",
        [12, 14, 31, 50, 27, 14, 17, 13],
        [
            "Field",
            "Outcome",
            "Factor",
            "Group label",
            "Response counted",
            "Selected",
            "Denominator",
            "Share",
        ],
        rows,
        "C5",
    )
    rows = [
        [
            r["field"],
            r["question"],
            int(r["agreement"]),
            int(r["valid"]),
            int(r["agreement"]) / int(r["valid"]),
            "Yes" if int(r["reverse_flag"]) else "No",
        ]
        for r in read("edumind_items")
    ]
    sheet(
        book,
        "EduMind",
        "EduMind   /   18 individual academic items",
        "Agreement means Agree or Strongly agree with the displayed statement. The direction flag comes from the codebook. No answers have been reversed or summed.",
        [12, 78, 19, 13, 14, 22],
        ["Field", "Original item", "Agreement", "Valid", "Share", "Reverse flag"],
        rows,
    )

    def response_order(r):
        key = r["field"]
        value = r["response"]
        if value == "1?2":
            return key, 1
        if key.startswith("D") and int(key[1:]) >= 62:
            return key, [
                "Strongly disagree",
                "Disagree",
                "Neutral",
                "Agree",
                "Strongly agree",
            ].index(value)
        if value.isdecimal():
            return key, int(value)
        return key, 99

    rows = [
        [
            r["field"],
            r["release"],
            r["degree_basis"],
            r["meaning"].replace("_", " "),
            r["response"],
            int(r["count"]),
            int(r["valid"]),
            int(r["count"]) / int(r["valid"]),
            int(r["panel"]),
        ]
        for r in sorted(read("distributions"), key=response_order)
    ]
    sheet(
        book,
        "Distributions",
        "Response profiles   /   selected native questions",
        "Original labels are kept. A08 and A09 combine codes 1 and 2 to protect a small cell. Within a field, the percentage uses all valid responses. Items from the same survey share respondents.",
        [12, 14, 19, 34, 54, 14, 14, 13, 14],
        [
            "Field",
            "Release",
            "Degree basis",
            "Meaning",
            "Label",
            "Count",
            "Valid",
            "Share",
            "Panel",
        ],
        rows,
    )
    coverage = list(
        csv.reader(
            (HERE.parent / "etl/reports/coverage.csv")
            .read_text(encoding="utf-8-sig")
            .splitlines()
        )
    )
    sheet(
        book,
        "Coverage",
        "Survey eligibility and withheld measures",
        "Outside ledger counts the 603 omitted records. Held cells count the 6,000 disputed derived values in PostgreSQL. Submissions count eligible survey records.",
        [14, 18, 14, 12, 14, 14, 12, 12, 13, 11, 12, 13],
        [c.replace("_", " ").title() for c in coverage[0]],
        [[*r[:2], *map(int, r[2:])] for r in coverage[1:]],
    )
    rows = [
        [r["test"], int(r["count"]), r["result"]] for r in read("warehouse_checks")
    ] + [[r["check"], int(r["observed"]), r["result"]] for r in read("pair_checks")]
    sheet(
        book,
        "Validation",
        "Warehouse verification and pair checks",
        "A zero on a violation check is a pass. A positive comparison count describes the number of matched rows. The final 13 lines show the valid pairs used in each test.",
        [72, 29, 23],
        ["Check", "Observed", "Status"],
        rows,
    )
    with (HERE.parent / "profiling/inventory.csv").open(encoding="utf-8-sig") as stream:
        rows = [
            [r["Source"], r["Title"], r["Version"], r["License"], r["Release URL"]]
            for r in csv.DictReader(stream)
        ]
    source = sheet(
        book,
        "Sources",
        "Release attribution",
        "Follow the original release links to review the authors, methods, citation requirements and instruments. The Phase 1 inventory also records individual contributor credits.",
        [12, 62, 13, 19, 64],
        ["Code", "Study", "Version", "License", "Release URL"],
        rows,
    )
    for j in range(5, source.max_row + 1):
        source.cell(j, 5).hyperlink = source.cell(j, 5).value
    REPORTS.mkdir(parents=True, exist_ok=True)
    out = REPORTS / "Stress analysis.xlsx"
    book.save(out)
    check = load_workbook(out, read_only=True)
    if check["Associations"].max_row != 17 or check["Validation"].max_row != 44:
        raise ValueError("Workbook mismatch")
    print([(s.title, s.max_row - 4) for s in check])
    check.close()


if __name__ == "__main__":
    make()
