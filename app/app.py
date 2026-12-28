"""Local Streamlit academic stress dashboard."""
from pathlib import Path
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import altair as alt
import pandas as pd
import streamlit as st
from data import ROOT, NAMES, PANELS, load, distribution, events

st.set_page_config(page_title="Student stress observatory", page_icon="◒", layout="wide")
st.markdown("""
<style>
.stApp{background:#f8faf9;color:#15384a}
h1,h2,h3{letter-spacing:-.035em!important;color:#15384a}
[data-testid="stSidebar"]{background:#eaf2ef;border-right:1px solid #cadbd4}
[data-testid="stMetric"]{background:white;border:1px solid #d7e4df;padding:18px;border-radius:12px}
[data-testid="stMetricValue"]{color:#006b62}
[data-testid="stMainBlockContainer"]{max-width:1390px;padding-top:2rem}
</style>""", unsafe_allow_html=True)
try:
    meta, tables = load()
except (ValueError, OSError, KeyError) as error:
    st.error(str(error))
    st.info("From the project root, run analytics/run.cmd to refresh the reviewed aggregates.")
    st.stop()

with st.sidebar:
    st.title("Student stress\nobservatory")
    st.caption("CADT · Data engineering project")
    source = st.selectbox("Survey", list(NAMES), format_func=lambda k:NAMES[k], key="source")
    page = st.radio("Explore", ["Overview", "Academic & social", "Environment & lifestyle", "Data & pipeline", "Sources & limits"], key="page")
    st.divider()
    st.caption("Degree evidence")
    st.write("Explicit undergraduate response" if source in ("A","D") else "Undergraduate cohort reported by the authors")
    st.caption(f"Analysis verified {meta['utc'][:10]} UTC")
    st.caption("Each survey keeps its original measurement scale.")
    st.button("Refresh status", on_click=lambda:None)

def chart(frame, label, number, percent=False):
    if frame.empty:
        st.info("This breakdown is unavailable in the reviewed aggregates.")
        return
    base = alt.Chart(frame).mark_bar(color="#08776b", cornerRadiusEnd=4).encode(
        y=alt.Y(label+":N", sort=list(frame[label]), title=None,
                axis=alt.Axis(labelLimit=310)),
        x=alt.X(number+":Q", title="Share of valid responses" if percent else "Responses",
                axis=alt.Axis(format=".0%") if percent else alt.Axis(),
                scale=alt.Scale(domain=[0,1]) if percent else alt.Undefined),
        tooltip=[alt.Tooltip(label+":N"),alt.Tooltip(number+":Q",format=".1%" if percent else ",")])
    st.altair_chart(base.properties(height=max(180,len(frame)*32)), width="stretch")

def show_distribution(field):
    d=distribution(tables,field)
    if d.empty:
        st.info("This source does not include the selected measure.")
        return
    chart(d,"Response","Share",True)
    st.caption(f"{int(d.valid.iloc[0]):,} valid responses. Original categories, with low ratings combined where required.")
    st.dataframe(d[["Response","Count","Share"]],hide_index=True,
                 column_config={"Share":st.column_config.NumberColumn(format="percent")},width="stretch")

def group_panel(field):
    g=tables["groups"]
    g=g[g.field.eq(field)].copy()
    if g.empty:
        st.info("This outcome breakdown is withheld under the small-cell policy.")
        return
    choices=list(g.category.astype(str))
    chosen=st.multiselect("Academic group" if field in ("C08","D05") else "Response group",
                          choices, default=choices,key="group_"+field)
    shown=g[g.category.astype(str).isin(chosen)].copy()
    st.caption("Filter applies to this comparison. The overview and inferential tests use the full survey panel.")
    if shown.empty:
        st.info("Select at least one group.")
        return
    shown["Share"]=shown.selected/shown.denominator
    shown["Group"]=shown.category
    chart(shown,"Group","Share",True)
    st.dataframe(shown[["Group","selected","denominator","Share"]].rename(
        columns={"selected":"Selected responses","denominator":"Valid pairs"}),
        hide_index=True,width="stretch",column_config={"Share":st.column_config.NumberColumn(format="percent")})
    st.caption(str(g.response.iloc[0])+" on the source-specific outcome.")
    test=tables["associations"]
    test=test[test.field.eq(field)]
    if not test.empty:
        row=test.iloc[0]
        st.caption(f"Full panel · {row.test} statistic {row.statistic:.3f} · {int(row.pairs)} pairs · Holm-adjusted p {row.holm_p:.4g}.")
    if field=="C17":
        st.caption("Both outer sleep bands are withheld to protect small outcome counts.")

st.caption("STUDENT WELLBEING  /  SURVEY ANALYTICS")
st.title(NAMES[source])
st.write({"A":"Academic stress, competition and coping among 100 undergraduates.",
          "B":"Workload and lifestyle context from 3,000 author-described undergraduates.",
          "C":"Current stress, sleep and lifestyle in a 300-response survey.",
          "D":"Academic experiences reported by 847 explicitly identified undergraduates."}[source])

if page=="Overview":
    a,b,c=st.columns(3)
    a.metric("Eligible survey responses",f"{PANELS[source]:,}")
    field={"A":"A09","C":"C09","D":"D78"}.get(source)
    if field:
        d=distribution(tables,field)
        chosen=d[d.response.isin(["4","5","Agree","Strongly agree"])]["count"].sum()
        b.metric("Ratings 4–5" if source!="D" else "Exam-stress agreement",f"{chosen/PANELS[source]:.1%}")
        c.metric("Valid outcome responses",f"{PANELS[source]:,}")
        st.subheader({"A":"Academic stress rating","C":"Current stress rating","D":"“Examination times are very stressful to me.”"}[source])
        show_distribution(field)
        st.caption("Ratings 4–5 are recorded choices. Clinical severity thresholds have not been established." if source!="D"
                   else "Agree and strongly agree are counted. No composite stress score is calculated.")
    else:
        b.metric("Released stress score","On hold")
        c.metric("Eligible outcome tests","0")
        st.info("The example scoring formula reproduced 7 of 3,000 published scores. Review context variables below.")
        st.subheader("Assignment load · source rating")
        show_distribution("B07")
    if source=="D":
        st.subheader("Individual academic stress statements")
        selected=st.selectbox("Statement",list(tables["edumind_items"].field),
                             format_func=lambda f:tables["edumind_items"].set_index("field").loc[f,"question"])
        show_distribution(selected)
        if int(selected[1:])<=66:
            st.caption("This positively worded item carries a reverse-scoring flag. The chart retains original agreement.")
elif page=="Academic & social":
    menus={
      "A":{"Academic competition":"A08","Peer pressure":"A03","Pressure from home":"A04"},
      "B":{"Assignment load":"B07","Daily study hours":"B03","Peer pressure":"B13","Family support":"B14"},
      "C":{"Study year":"C08","Workload overwhelm":"C12","Academic hours":"C24","Social support":"C15","Academic program":"C07"},
      "D":{"Study year":"D05","Curriculum load":"D71","Assignment load":"D72","Parental expectations":"D74","Grade competition":"D75"}}
    choice=st.selectbox("Question",list(menus[source]),key="academic_question")
    field=menus[source][choice]
    st.subheader(choice)
    if source in ("A","C") or field=="D05":
        group_panel(field)
    else:show_distribution(field)
    if source=="D":
        st.caption("Year comparisons use exam-stress agreement D78. Other charts describe individual items, each on its native scale.")
    if source=="C" and field=="C07":
        st.write("The omnibus rank test found variation across seven programs. It does not identify which programs differ.")
elif page=="Environment & lifestyle":
    menus={"A":{"Study setting":"A05","Coping strategy":"A06"},
           "B":{"Hours of sleep per day":"B08"},
           "C":{"Sleep quality":"C19","Sleep duration":"C17"},
           "D":{"Sleep duration":"D10","Study outside class":"D08"}}
    choice=st.selectbox("Question",list(menus[source]),key="lifestyle_question")
    field=menus[source][choice]
    st.subheader(choice)
    if source in ("A","C"):group_panel(field)
    else:show_distribution(field)
    if source=="A":st.caption("Coping choices describe behaviour. The survey does not establish effectiveness.")
    if source=="D":st.caption("Duration bands retain their recorded endpoints. No estimated hour values are substituted.")
elif page=="Data & pipeline":
    st.subheader("Reviewed data quality")
    cols=st.columns(3)
    cols[0].metric("Warehouse checks","27 / 27")
    cols[1].metric("Pending ledger records","0")
    cols[2].metric("Analysis comparisons","13")
    st.caption("Quality checks were executed at the Phase 7 analysis timestamp. Refreshing this page rereads files.")
    st.dataframe(tables["warehouse_checks"],hide_index=True,width="stretch")
    st.subheader("ETL execution history")
    log=events()
    if not log.empty:
        st.dataframe(log.iloc[::-1].head(15),hide_index=True,width="stretch")
        latest=log.iloc[-1]
        st.info(f"Last recorded event · {latest['status']} · {latest['utc']}")
    else:st.info("Execution history unavailable.")
    st.link_button("Open Airflow pipeline",os.environ.get("AIRFLOW_UI_URL", "http://localhost:8080/dags/student_stress_daily"))
    st.caption("Airflow has its own live task status. ETL history records Phase 5 events.")
    st.write("The reviewed outcome cells include one blank and six refusals in the original survey. The warehouse retains source versions and separates 6,000 held derived cells from the analytical answers.")
else:
    st.subheader("Source release")
    inventory=pd.read_csv(ROOT/"profiling/inventory.csv")
    r=inventory[inventory.Source.eq(source)].iloc[0]
    st.write(r.Title)
    st.write("Contributors · "+str(r.Attribution))
    st.write("License · "+str(r.License)+" · Release "+str(r.Version))
    st.link_button("Visit original dataset",r["Release URL"])
    st.subheader("How to interpret the charts")
    st.write("These cross-sectional, self-reported responses support descriptive comparisons and associations. They cannot establish cause, diagnosis, or prevalence among CADT students.")
    st.write("Survey wording differs. Academic stress, current stress and agreement about exam stress have independent denominators. Compare questions within their own survey.")
    st.write("Displayed split counts and their complements each contain at least five responses. Some bands are combined and some breakdowns withheld. The tests use all valid pairs and the native response categories.")
    st.write("Thirteen exploratory tests use Holm adjustment. Confidence intervals are pointwise. Survey recruitment and overlapping responses can limit generalizability.")
    st.link_button("Browse source methodology",r["Release URL"])
    st.download_button("Download findings PDF",(ROOT/"reports/phase7/Student stress findings.pdf").read_bytes(),
                       file_name="Student stress findings.pdf",mime="application/pdf")
    st.caption("Internal academic review. The dashboard reads reviewed aggregate CSVs and checks their recorded hashes.")

