# School and lecturer review

**Student:** Nin Ponharoth  
**Course:** Data Engineering, Year 3, Term 1  
**Lecturer:** Dina Chanthan

## Open the submission documents

These documents can be reviewed from the repository without starting Docker or a database.

1. [Academic project summary (PDF)](../reports/Student_Stress_Project_Summary_Nin_Ponharoth.pdf).
2. [Executed presentation notebook](../notebooks/Student_Stress_Platform_Presentation.ipynb).
3. [Research findings (PDF)](../reports/phase7/Student%20stress%20findings.pdf).
4. [Analysis workbook](../reports/phase7/Stress%20analysis.xlsx).
5. [Dataset profiling audit](../reports/phase1/Survey%20audit.xlsx) and [harmonization audit](../reports/phase2/Phase%202%20audit.xlsx).
6. [Architecture alignment review](lecturer-guideline-review.md), [operational ERD](../database/ERD.md), and [recorded execution evidence](../docker/evidence/README.md).

If GitHub cannot preview a PDF or notebook, download the file and open it locally. Download XLSX workbooks in Excel or a compatible spreadsheet application. The notebook contains saved outputs; executing it requires the configured data and runtime.

The two audit workbooks were reconstructed from the existing profiling and harmonization CSVs, with their source filenames listed on the Guide sheets. Their historical cohort decisions remain unchanged.

## View the running application

The README's localhost addresses refer to the computer running the services. They are not publicly hosted school-access URLs. A GitHub repository provides source files and review artifacts; it does not make this Streamlit/Airflow stack a live shared application.

For an in-person demonstration on the configured laptop, use the container dashboard at localhost:8502 and Airflow at localhost:8081. Their live availability must be checked when presenting.

## Reproduce the full platform

Follow the [Docker deployment guide](../docker/README.md). A new clone also needs the exact private raw releases listed in the manifest. The raw folder, local environment, credentials and databases are intentionally excluded from Git.

The current manifest validates 48 raw files, including the student's original project materials and source documentation. Do not claim that a clone alone reproduces the full pipeline. Arrange access to the approved raw package separately when reproduction is part of the assessment, preserving permissions and source licenses.

## Repository access check

Submission repository: [imrothhh/student-stress-warehouse](https://github.com/imrothhh/student-stress-warehouse).

The publication process checks the uploaded default branch and compares all tracked files with a clean clone. Public repositories are tested without GitHub credentials. A private repository still requires the lecturer to be granted access; this process does not change an existing repository's visibility.

The [automated submission check](https://github.com/imrothhh/student-stress-warehouse/actions/workflows/submission-check.yml) verifies document targets, reviewed analysis hashes, saved notebook charts and report containers. It runs without private raw survey files. Historical review reports record the state before the initial Git publication.

The presentation notebook and PDF/XLSX links above are relative repository links. Use GitHub's download option if the browser preview is unavailable.
