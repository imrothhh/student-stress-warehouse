"""Produce a compact vector PDF from the validated Phase 7 tables."""

from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from workbook import REPORTS, read, validated

meta = validated()
W, H = 620, 826
FONTS = Path("C:/Windows/Fonts")
if FONTS.is_dir():
    faces = [("Body", "calibri"), ("Strong", "calibrib"), ("Slant", "calibrii")]
else:
    FONTS = Path("/usr/share/fonts/truetype/liberation")
    faces = [("Body", "LiberationSans-Regular"), ("Strong", "LiberationSans-Bold"), ("Slant", "LiberationSans-Italic")]
for style, file in faces:
    fm.registerFont(TTFont(style, str(FONTS / (file + ".ttf"))))
REPORTS.mkdir(parents=True, exist_ok=True)
pdf = Canvas(
    str(REPORTS / "Student stress findings.pdf"), pagesize=(W, H), pageCompression=1
)
pdf.setTitle("Student academic stress | Phase 7 findings")
pdf.setAuthor("Student Academic Stress Warehouse · CADT project")
navy = "#123549"
muted = "#425D6B"
teal = "#006F69"
gold = "#AC5026"
bg = "#FAFBF9"
pale = "#E1F1EC"
slate = "#EBF0F3"
cream = "#FBEBDF"
white = "#FFFFFF"
tests = {r["field"]: r for r in read("associations")}
allgroups = read("groups")
native = read("distributions")
edu = {r["field"]: r for r in read("edumind_items")}


def box(x, y, w, h, color, r=0):
    pdf.setFillColor(HexColor(color))
    pdf.roundRect(x, H - y - h, w, h, r, stroke=0, fill=1)


def label(x, y, s, size=11, c=navy, font="Body", anchor="left", width=None):
    s = str(s)
    length = fm.stringWidth(s, font, size)
    if width and length > width:
        raise ValueError("Width exceeded: " + s[:36])
    if anchor == "right":
        x -= length
    if anchor == "center":
        x -= length / 2
    if x < 2 or x + length > W - 2 or y > H - 4:
        raise ValueError("Off page: " + s[:40])
    pdf.setFillColor(HexColor(c))
    pdf.setFont(font, size)
    pdf.drawString(x, H - y, s)


def paragraph(x, y, width, content, size=11.3, c=muted, font="Body", leading=15.2):
    line = ""
    for word in content.split():
        if fm.stringWidth((line + " " + word).strip(), font, size) > width and line:
            label(x, y, line, size, c, font, width=width)
            y += leading
            line = ""
        line = (line + " " + word).strip()
    label(x, y, line, size, c, font, width=width)
    return y


def start(num, section, title, sub):
    box(0, 0, W, H, bg)
    box(0, 0, 10, H, teal)
    label(40, 32, "STUDENT ACADEMIC STRESS    /    CADT", 10, teal, "Strong")
    label(580, 32, "PHASE 7     /     " + section.upper(), 10, muted, "Strong", "right")
    box(40, 45, 540, 1, "#C7D4D3")
    label(40, 84, title, 25, navy, "Strong", width=542)
    bottom = paragraph(40, 108, 535, sub, 12)
    assert bottom < 144
    box(40, 774, 540, 1, "#C7D4D3")
    label(
        40,
        796,
        "Data snapshot  "
        + meta["warehouse"][:10]
        + "     /     Separate survey samples     /     Aggregate review",
        9.4,
        muted,
    )
    label(580, 796, f"{num}  /  4", 10, teal, "Strong", "right")


def heading(y, title):
    label(40, y, title, 15.4, navy, "Strong", width=540)


def note(y, h, title, body):
    box(40, y, 540, h, pale, 7)
    label(54, y + 20, title, 12, teal, "Strong")
    last = paragraph(54, y + 37, 509, body, 10.7, navy, leading=14)
    if last > y + h - 5:
        raise ValueError(title + " note overflow")


def bars(y, rows, step=27, name_width=150):
    for i, (text, n, base, accent) in enumerate(rows):
        line = y + i * step
        label(40, line, text, 11, navy, "Body", width=name_width - 5)
        area = 401 - name_width
        box(40 + name_width, line - 9, area, 9, slate, 2)
        box(40 + name_width, line - 9, area * n / base, 9, accent, 2)
        label(517, line, f"{n:,} / {base:,}", 10.5, muted, "Body", "right", width=76)
        label(580, line, f"{n / base:.1%}", 11.5, accent, "Strong", "right", width=60)


def groups(key, labels):
    rows = [r for r in allgroups if r["field"] == key]
    if len(rows) != len(labels):
        raise ValueError(key + " groups")
    return [
        (title, int(r["selected"]), int(r["denominator"]), teal)
        for title, r in zip(labels, rows, strict=True)
    ]


def lookup(key, labels):
    series = {r["response"]: int(r["count"]) for r in native if r["field"] == key}
    return sum(series[str(l)] for l in labels)


def prob(r):
    p = float(r["holm_p"])
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def signed(x):
    return f"{float(x):.2f}".replace("-", "−")


def points(y, rows, lo, hi, step=35):
    left, span = 246, 171

    def xp(x):
        return left + (x - lo) * span / (hi - lo)

    zero = xp(0)
    box(zero, y - 16, 1, step * (len(rows) - 1) + 25, "#8FA1AE")
    for i, key in enumerate(rows):
        r = tests[key]
        color = teal if float(r["holm_p"]) < 0.05 else muted
        line = y + i * step
        label(40, line, r["factor"], 11.4, navy, "Body", width=192)
        l, a, b = map(float, [r["ci_low"], r["effect"], r["ci_high"]])
        assert lo <= l <= a <= b <= hi
        box(xp(l), line - 5, xp(b) - xp(l), 2, color)
        pdf.setFillColor(HexColor(color))
        pdf.circle(xp(a), H - line + 4, 4, fill=1, stroke=0)
        label(
            580,
            line,
            f"{signed(a)}   [{signed(l)}, {signed(b)}]",
            11.2,
            color,
            "Strong",
            "right",
            width=151,
        )
    low = y + step * (len(rows) - 1) + 15
    for v in (lo, 0, hi):
        label(xp(v), low, signed(v), 8.6, muted, "Body", "center")


def finish():
    pdf.showPage()


def original():
    start(
        1,
        "Original survey  /  A",
        "Academic pressure and stress",
        "Of 140 original survey responses, 100 came from undergraduates. They rated their academic stress on a scale from 1 to 5.",
    )
    count = lookup("A09", ["4", "5"])
    assert count == 62
    box(40, 146, 540, 82, navy, 8)
    label(55, 199, f"{count}%", 36, white, "Strong")
    label(
        156,
        173,
        "of undergraduates chose 4 or 5 for academic stress.",
        13.5,
        white,
        "Strong",
    )
    label(156, 194, "39 chose 4 and 23 chose 5. Another 26 chose 3,", 11.5, white)
    label(156, 210, "and 12 chose 1 or 2. The median rating was 4.", 11.5, white)
    heading(258, "Competition ratings and academic stress")
    label(
        40,
        279,
        "Share choosing 4 or 5 for stress, grouped by reported competition",
        11,
        muted,
    )
    a = groups("A08", ["Competition 1–2", "Competition 3", "Competition 4–5"])
    bars(309, a, 28)
    delta = 100 * (a[-1][1] / a[-1][2] - a[0][1] / a[0][2])
    paragraph(
        40,
        391,
        535,
        f"The difference between the first and last groups was {delta:.1f} percentage points. The group that rated competition 1 or 2 had only 17 respondents.",
        11.4,
    )
    heading(449, "Peer pressure and pressure at home also tracked stress")
    label(
        40,
        470,
        "Spearman rank correlation with academic stress and 95% bootstrap interval",
        11,
        muted,
    )
    points(502, ["A04", "A08", "A03"], -0.1, 0.7, 28)
    note(
        597,
        75,
        "The survey cannot tell us which pressure mattered most.",
        "All three correlations were similar. They describe how students answered two questions at a time. The analysis did not separate overlapping pressures or establish which came first.",
    )
    heading(705, "Study environment and coping")
    paragraph(
        40,
        725,
        536,
        "Of 99 students who reported their study environment, 49 chose peaceful. The most common coping choice was to analyze the situation (65 of 100). The full stress distributions showed no clear differences by setting or coping choice after adjustment.",
        11,
        leading=14,
    )
    finish()


def lifestyle():
    start(
        2,
        "Sleep and lifestyle  /  C",
        "Sleep quality and current stress",
        "Among 300 students described as undergraduates by the authors, 79 (26.3%) chose a current stress rating of 4 or 5. This question asks about current stress rather than academic stress.",
    )
    heading(168, "Students who described their sleep as good chose 4 or 5 less often")
    bars(202, groups("C19", ["Poor", "Average", "Good"]), 28, 100)
    paragraph(
        40,
        283,
        532,
        "The poor-sleep group included only 26 students. Its percentage was slightly lower than the average-sleep group’s, so the three groups did not follow a consistent step-by-step pattern.",
        11.3,
    )
    heading(
        339, "Sleep quality showed a weak association. Duration showed little trend."
    )
    label(
        40,
        359,
        "Spearman correlation with the full current stress rating and 95% bootstrap interval",
        10.9,
        muted,
    )
    points(390, ["C19", "C17", "C12", "C24", "C15"], -0.35, 0.35, 27)
    paragraph(
        40,
        536,
        531,
        "The analysis orders sleep quality from poor to good. Its association was small (Holm-adjusted p = "
        + prob(tests["C19"])
        + "). The study measured sleep and stress together, so either could have preceded the other.",
        11.2,
    )
    heading(594, "Hours of sleep and workload")
    paragraph(
        40,
        615,
        533,
        "The 5–6 hour group reported 42 of 159 current stress ratings at 4 or 5 (26.4%). The 7–8 hour group reported 22 of 88 (25.0%). The duration test included all four bands. The display withholds both outer bands to protect small counts.",
        11.1,
    )
    note(
        679,
        76,
        "Feeling overwhelmed and hours spent studying are different questions.",
        "The share choosing stress ratings 4 or 5 ranged from 23.9% to 30.0% across five workload-frequency groups. The rank tests gave little evidence of an ordered trend for either perceived overload or daily academic hours.",
    )
    finish()


def instruments():
    start(
        3,
        "Academic groups  /  C and D",
        "Program, study year and exam stress",
        "EduMind identified 847 undergraduates by degree. They answered 18 statements about academic stress. The bars show agreement with each statement in its original direction.",
    )
    heading(166, "More than half agreed that exams were stressful")
    itemids = ["D78", "D71", "D75", "D72", "D74"]
    labels = [
        "Stress during exams",
        "Excessive curriculum load",
        "Intense grade competition",
        "Too many assignments",
        "Pressure from parents’ expectations",
    ]
    bars(
        199,
        [
            (v, int(edu[k]["agreement"]), int(edu[k]["valid"]), teal)
            for k, v in zip(itemids, labels, strict=True)
        ],
        26,
        198,
    )
    paragraph(
        40,
        329,
        532,
        "These questions describe separate experiences. Agreement with one item contributes to the instrument itself. Comparing that item with a total that included it would inflate the association.",
        11.3,
    )
    heading(389, "Exam stress agreement by study year in EduMind")
    bars(420, groups("D05", ["Year 1", "Year 2", "Year 3", "Year 4"]), 26, 88)
    paragraph(
        40,
        525,
        535,
        "Year 2 had the largest observed share. The full agreement responses showed little evidence of a steady increase or decrease across years (rho = "
        + signed(tests["D05"]["effect"])
        + "). Computer science and IT accounts for 730 of 847 responses (86.2%).",
        11.3,
    )
    heading(598, "In survey C, current stress varied across academic programs")
    paragraph(
        40,
        620,
        530,
        "The seven programs differed in their current stress rankings (H = "
        + str(round(float(tests["C07"]["statistic"]), 2))
        + ", adjusted p < 0.001). The test does not identify which programs differed. Small cells prevent publication of the program breakdown. Study year showed little ordered association in this survey.",
        11.2,
    )
    note(
        685,
        74,
        "Why the 3,000-response survey appears only in background tables",
        "The sample describes study hours, sleep and support. The formula example reproduced only 7 of 3,000 supplied stress scores. We kept the derived score and its class out of these tests to avoid circular findings.",
    )
    finish()


def tests_page():
    start(
        4,
        "Methods  /  evidence",
        "All 13 exploratory comparisons",
        "Each test uses the original response categories. The percentages on earlier pages summarize selected categories for readability. The tests use the full ordinal outcomes.",
    )
    sections = [
        ("A", "A09   /   Self-rated academic stress · original undergraduate survey"),
        ("C", "C09   /   Current stress · sleep and lifestyle survey"),
        ("D", "D78   /   Agreement that exams are stressful · EduMind"),
    ]
    x = [48, 84, 294, 365, 442, 515, 570]
    box(40, 145, 540, 26, navy, 3)
    for i, v in enumerate(
        ["ID", "Exposure", "Pairs", "Test", "Value", "Raw p", "Holm p"]
    ):
        label(x[i], 162, v, 10.1, white, "Strong", "left" if i < 2 else "right")
    y = 174
    for source, heading_text in sections:
        box(40, y, 540, 24, pale)
        label(48, y + 16, heading_text, 10.5, teal, "Strong")
        y += 24
        for r in tests.values():
            if r["field"][0] != source:
                continue
            if int(r["field"][1:]) % 2:
                box(40, y, 540, 23, "#F0F3F5")

            def small(v):
                return "<0.001" if float(v) < 0.001 else f"{float(v):.3f}"

            ordinal = r["test"] == "Spearman"
            fields = [
                r["field"],
                r["factor"],
                r["pairs"],
                "rho" if ordinal else "H",
                f"{float(r['statistic']):.3f}".replace("-", "−"),
                small(r["permutation_p"]),
                small(r["holm_p"]),
            ]
            for i, v in enumerate(fields):
                label(
                    x[i],
                    y + 15.5,
                    v,
                    10.4,
                    teal if i == 6 and float(r["holm_p"]) < 0.05 else navy,
                    "Strong" if i == 6 else "Body",
                    "left" if i < 2 else "right",
                    width=202 if i == 1 else 48,
                )
            y += 23
    heading(y + 27, "How to read the table")
    bottom = paragraph(
        40,
        y + 49,
        536,
        "Rho measures the direction and strength of an ordered association. Kruskal–Wallis H compares ranks across unrelated categories. Study environment and coping each use three groups. Academic program uses seven. The tests account for tied responses.",
        11,
    )
    bottom = paragraph(
        40,
        bottom + 23,
        534,
        "Each p value uses 199,999 random permutations with fixed margins. Holm adjustment covers all 13 comparisons. The intervals use 9,999 paired bootstrap samples per correlation. They describe individual estimates. The adjusted p values govern the full set of tests.",
        11,
    )
    bottom = paragraph(
        40,
        bottom + 23,
        537,
        "The surveys are cross-sectional and self-reported. Independence between submissions is an assumption. Estimates describe these samples and cannot establish cause, clinical thresholds or prevalence at CADT. The workbook includes denominators, licenses and source links.",
        11,
    )
    if bottom > 761:
        raise ValueError("Methods page overflow")
    finish()


if __name__ == "__main__":
    original()
    lifestyle()
    instruments()
    tests_page()
    pdf.save()
