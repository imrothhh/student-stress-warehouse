# Phase 8 · Streamlit analytics dashboard

Open [the local dashboard](http://localhost:8501). The service listens on Windows localhost. The project files are in D:\student-stress-warehouse\app.

[Start the dashboard](start.cmd) · [App](app.py) · [Aggregate validation](data.py) · [Executed tests](../tests/test-results.json)

## Use the dashboard

Select one of the four eligible surveys in the sidebar. Choose Overview, Academic & social, Environment & lifestyle, Data & pipeline, or Sources & limits.

The original survey shows its academic stress index. The sleep survey shows current stress. EduMind shows exam-stress agreement and all 18 separate academic items. The University stress survey shows context distributions while its derived score remains on hold. Each chart keeps its survey wording and valid denominator.

In academic comparisons for C and D, choose Study year and use the Academic group filter. This changes only that comparison and its denominator. The overview and exploratory tests continue to describe the whole eligible panel. Empty selections show instructions. Other topics have response-group filters where approved counts exist. A withheld C07 program breakdown remains withheld.

The source page includes release attribution, license, collection limitations and source methodology. The pipeline page reads aggregate ETL events, with a link to the live Airflow UI. Its warehouse checks describe the Phase 7 verification timestamp. Refresh status rereads the files. It does not run the ETL or recompute statistics.

## Data and privacy controls

The dashboard reads the reviewed Phase 7 aggregate CSVs. It has no database connection or survey respondent interface. Before rendering it checks all recorded analysis input and output hashes, the active warehouse version, all 27 warehouse check results and count rules for released splits. A changed or stale analysis stops the page and requests a Phase 7 refresh.

All released category counts reach five. In comparison tables the selected count and complement each reach five. Low response codes are combined where required. C07 program shares and both outer C17 sleep outcome bands are withheld. Survey-specific percentages are descriptive choices, with no validated clinical cutoff. The analyses assume independent cross-sectional submissions and cannot establish causal effects.

The 4,247 eligible submissions comprise 947 with explicit degree evidence and 3,300 from cohorts described by the authors. No record linkage across studies or common overall stress index is provided. The UI follows the reviewed mappings and exposes aggregate information only. Source and quality documentation is intended for internal academic review.

## Start again

From the project root, double-click app/start.cmd or use PowerShell.

~~~powershell
py -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
~~~

The installed Windows Python environment has Streamlit 1.69.0, Altair 6.4.0 and Pandas 3.0.1. The [requirements file](requirements.txt) pins those versions. PostgreSQL, ClickHouse and Airflow are not needed to serve a previously verified aggregate page. The D drive and reviewed output files must be accessible. Stop a foreground instance with Ctrl+C before restarting on the same port. The hidden instance started during implementation is running on port 8501.

After any new warehouse publication, rerun analytics/run.cmd and verify the resulting reports before refreshing the dashboard. The current Airflow schedule updates the ETL. Phase 7 analysis refresh remains manual. Docker service management is implemented in [the container deployment](../docker/README.md), where the dashboard uses port 8502 and the Airflow DAG refreshes analytics automatically. Public hosting and shared-user authentication remain separate deployment work.

## Verification

The Streamlit AppTest suite exercised all 20 survey-page combinations, every academic and lifestyle menu option, study-year filtering for C and D, empty group selections and the stale-snapshot guard. All checks passed. The running localhost service returned ok from its health endpoint. The test result file records the checks. Browser appearance and screen-reader behavior have not been manually tested.

~~~powershell
py -B tests/test_app.py
~~~

AppTest documentation is available in the [Streamlit testing reference](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest).


The Sources page links to the original datasets and methodology. It does not require a PDF download.
