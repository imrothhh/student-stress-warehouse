# Student Academic Stress Data Warehouse and Analytics Platform

**Data Engineering course project**  
Cambodia Academy of Digital Technology (CADT)

| Submission details | |
| --- | --- |
| Student | Nin Ponharoth |
| Course | Data Engineering |
| Academic level | Year 3, Term 1 (Y3 T1) |
| Lecturer | Dina Chanthan |
| Project focus | Data integration, data quality, ETL, warehousing, orchestration, and descriptive analytics |
| Implemented scope | Phases 1-8 |

## School and lecturer review

Start with the [school review guide](docs/school-review.md), [academic summary PDF](reports/Student_Stress_Project_Summary_Nin_Ponharoth.pdf), and [executed presentation notebook](notebooks/Student_Stress_Platform_Presentation.ipynb). These can be reviewed without starting the platform.

The localhost links below require services running on the reviewer's computer or an in-person demonstration on the configured laptop. Full reproduction also requires the private raw release package described in the Docker guide.

**Repository:** [imrothhh/student-stress-warehouse](https://github.com/imrothhh/student-stress-warehouse)  
[Automated submission checks](https://github.com/imrothhh/student-stress-warehouse/actions/workflows/submission-check.yml)

## Overview

This project extends the earlier **Student Stress Analyst** coursework into a data engineering platform. It acquires and profiles student stress surveys, records eligibility and questionnaire provenance in PostgreSQL, publishes verified analytical tables to ClickHouse, and presents reviewed aggregates through Streamlit.

The platform covers **4,247 eligible survey submissions** from four survey panels. Each panel retains its original stress measurement, questionnaire wording, and denominator. Descriptive statistics and association tests help investigate academic pressure, competition, workload, coping, sleep, and academic groups.

## Objectives

- Preserve survey provenance, release versions, and native measurement scales.
- Apply explicit undergraduate inclusion rules and document uncertainty in cohort evidence.
- Build a relational operational database and a dimensional analytical warehouse.
- Implement repeatable imports, incremental batch loading, and source-to-destination reconciliation.
- Schedule the pipeline with Apache Airflow and demonstrate failure handling and recovery.
- Communicate survey findings through SQL, statistical reports, a presentation notebook, and an aggregate dashboard.

## System architecture

```mermaid
flowchart LR
    Raw["Pinned CSV and XLSX releases"] --> Validation["Schema and data-quality validation"]
    Validation --> PG["PostgreSQL operational database"]
    PG --> ETL["Python and Pandas ETL"]
    ETL --> CH["ClickHouse analytical warehouse"]
    CH --> SQL["SQL aggregates and statistical analysis"]
    SQL --> Reports["Notebook, PDF and Excel"]
    SQL --> Dashboard["Streamlit dashboard"]
    Airflow["Apache Airflow"] --> Validation
    Airflow --> ETL
    Airflow --> Checks["Independent reconciliation"]
    Checks --> CH
```

PostgreSQL stores release metadata, questionnaire definitions, eligibility decisions, anonymous participation keys, import batches, and native answers. ClickHouse stores release and question dimensions together with submission, answer, and import facts. These tables have different grains, documented in the schema guides.

A PostgreSQL advisory lock coordinates ETL writers. The ETL validates a candidate warehouse before publishing its version marker. The dashboard checks the analysis hashes and active warehouse version before displaying results.

[Operational ERD](database/ERD.md) | [Warehouse design](warehouse/README.md) | [ETL implementation](etl/README.md)

## Technology and deployment

| Component | Implemented role | Verified environment |
| --- | --- | --- |
| PostgreSQL 16 | Operational database, constraints, lineage, and import ledger | Ubuntu 24.04 under WSL 2 |
| ClickHouse Local 26.12.6.9 | Persistent analytical warehouse | WSL 2, with project storage on drive D |
| Python and Pandas | Extraction, validation, transformation, and loading | Dedicated WSL project environment |
| Apache Airflow 3.4.1 | Scheduled validation, ETL, retries, and reconciliation | LocalExecutor under WSL 2 |
| SQL, NumPy and SciPy | Descriptive statistics and association analyses | Windows Python |
| Streamlit 1.69.0 and Altair | Interactive aggregate dashboard | Windows Python |
| Jupyter Notebook | Executed academic presentation | Windows Python kernel |

### Docker Compose status

Docker Compose is implemented in [compose.yaml](compose.yaml), with a pinned [project image](Dockerfile), private environment setup, service health checks, persistent volumes, and startup dependencies. It has been built and exercised using Docker Engine inside Ubuntu 24.04 WSL.

The stack runs PostgreSQL, Airflow and Streamlit, with one-shot database initialization and ETL/report generation. The existing ClickHouse Local executable runs inside the pipeline and Airflow containers, preserving the validated snapshot publication protocol. A continuously running ClickHouse server is not part of this deployment.

The fresh container import reconciled **4,247 submissions and 81,416 answer cells**, passed **27 warehouse checks**, and passed **21 independent report checks**. Historical replay tested failure recovery and a zero-insert retry. The container dashboard passed all 20 survey-page combinations. Airflow's four-task workflow also refreshes and verifies the analytics after warehouse reconciliation.

Open the **[container dashboard](http://localhost:8502)** or **[container Airflow](http://localhost:8081)**. These use separate storage and ports from the native deployment. See the [Docker deployment guide](docker/README.md) for commands, credentials, storage locations, and [verification evidence](docker/evidence/health.json).

Kafka and Debezium remain optional future CDC components. Demonstrations replay actual historical records; they do not create new research responses.

[Lecturer's reference repository](https://github.com/ChanthanDINA/loan-data-warehouse-cdc-hybrid)

## Dataset scope

| Survey panel | Primary rows | Eligible submissions | Degree evidence | Analytical use |
| --- | ---: | ---: | --- | --- |
| Original academic stress survey | 140 | 100 | Explicit undergraduate response | Academic stress, competition, home pressure, setting, and coping |
| University Student Stress | 3,000 | 3,000 | Publisher describes an undergraduate cohort | Workload, sleep, and support context |
| Academic Stress, Sleep Quality and Lifestyle | 300 | 300 | Publisher describes an undergraduate cohort | Current stress and lifestyle associations |
| EduMind | 1,000 | 847 | Explicit undergraduate response | Individual academic stress items |
| University of Anbar | 610 | 0 | Undergraduate stage evidence unresolved | Source audit and graduate exclusions |
| Student Stress Factors | 1,100 | 0 | Degree eligibility unresolved | Source audit |
| **Total** | **6,150** | **4,247** | | |

The operational ledger retains 5,547 records after the approved removal of 603 stage-only entries. Eligible submissions contribute 81,416 in-scope answer cells, including one blank and six refusals. The 6,000 disputed derived score and class cells from the University Student Stress survey remain restricted in PostgreSQL.

The survey samples describe independent releases. Cross-study participant identity and a common stress metric have not been established. All source URLs, contributors, licenses, and file hashes are recorded in the inventory and manifest.

[Dataset inventory](profiling/inventory.csv) | [File manifest](profiling/manifest.csv) | [Question dictionary](harmonization/dictionary.csv) | [Compatibility decisions](harmonization/compatibility.csv)

## Repository structure

The layout follows the lecturer's separation of application, database, ETL, warehouse, documentation, and testing responsibilities.

```text
student-stress-warehouse/
|-- docker/             Container setup, operations guide and verification evidence
|-- app/                Streamlit dashboard, aggregate validation and launcher
|-- database/           PostgreSQL schema, migrations, import and verification
|-- warehouse/          ClickHouse schema, views and snapshot verification
|-- etl/                Batch pipeline, incremental replay and execution reports
|-- orchestration/      Airflow DAGs, task commands, installer and run evidence
|-- analytics/          SQL, statistics, aggregate results and report generators
|-- profiling/          Dataset inventory, checksums and initial quality profiles
|-- harmonization/      Eligibility rules and source-specific question mappings
|-- tests/              Dashboard test suite and recorded results
|-- notebooks/          Executed presentation notebook
|-- docs/               Storage and operational notes
|-- reports/            Generated PDF and Excel deliverables
|-- raw/                Private original releases, excluded from Git
|-- reference/          Local lecturer lab, excluded from Git
|-- .runtime/           Environments, warehouse files and backups, excluded from Git
|-- compose.yaml        Service definitions and persistent volumes
|-- Dockerfile          Pinned Linux project image
|-- .env.example        Credential variable template; real .env stays private
|-- .gitignore
`-- README.md
```

## Review the project

| Deliverable | Location |
| --- | --- |
| Executed presentation notebook | [Student Stress Platform Presentation](notebooks/Student_Stress_Platform_Presentation.ipynb) |
| Four-page research brief | [Findings PDF](reports/phase7/Student%20stress%20findings.pdf) |
| Statistical results and denominators | [Analysis workbook](reports/phase7/Stress%20analysis.xlsx) |
| Data acquisition review | [Profiling report](profiling/Review.md) |
| Integration decisions | [Harmonization report](harmonization/Review.md) |
| Operational database design | [ERD and table grains](database/ERD.md) |
| Current pipeline counts | [Coverage report](etl/reports/coverage.csv) |
| Verified scheduler tests | [Airflow evidence](orchestration/evidence/airflow-runs.json) |
| Dashboard test results | [App test evidence](tests/test-results.json) |

The notebook contains executed code cells, aggregate tables, and three charts. It reuses the implemented project functions and labels recorded execution evidence with its capture time.

## Run with Docker Compose

The pinned raw releases must be available in the private raw folder. On a fresh clone, generate a private environment file with `py -B docker/setup.py`. On this laptop that file already exists; preserve it. From the project root in PowerShell:

```powershell
.\docker\compose.cmd build
.\docker\compose.cmd up -d
.\docker\compose.cmd ps -a
py -B docker/check.py
```

The Windows helper uses the installed Docker Engine inside Ubuntu-24.04 WSL. With Docker Desktop or native Linux, use `docker compose` instead. Bootstrap and pipeline-init should exit successfully, then PostgreSQL, Airflow and Streamlit become healthy. The first image download and startup can take several minutes.

Dashboard: [localhost:8502](http://localhost:8502) ? Airflow: [localhost:8081](http://localhost:8081). The local demonstration account and maintenance commands are documented in the [deployment guide](docker/README.md). Normal `down` preserves volumes.

Project files remain on drive D. Docker images and named volumes use Linux-managed storage in the WSL virtual disk, currently on drive C. The Docker stack imports the reviewed releases independently and leaves the native database and warehouse separate.

## Run on the configured laptop

The configured project root is `D:\student-stress-warehouse`. Open PowerShell in that folder. The runtime environment, raw inputs, and database must be available before running the commands.

### Open the dashboard

```powershell
.\app\start.cmd
```

Open [localhost:8501](http://localhost:8501). Select a survey, then explore academic and social factors, environment and lifestyle, data quality, pipeline history, and source limitations. Study-year filters apply to the selected comparison and show its valid denominator.

### Inspect or run the pipeline

Open [the daily Airflow DAG](http://localhost:8080/dags/student_stress_daily) and trigger a run. The local Airflow service must be running. The daily schedule is **07:00 Asia/Phnom_Penh**, with catchup disabled.

For a manual batch, run the command below while the Airflow DAG is idle.

```powershell
.\etl\run.cmd
.\etl\coverage.cmd
```

### Refresh the statistical outputs

```powershell
.\analytics\run.cmd
```

This recomputes the analysis, regenerates the workbook and PDF, and verifies the results against the original survey files. Reopen the dashboard after a successful refresh. The presentation notebook can then be rerun in VS Code or Jupyter.

### Reproduce the setup elsewhere

A clone contains the code and review artifacts. Raw survey releases and machine-specific runtime directories must be restored separately. Download the stated release versions, preserve their folder structure, and check the manifest before importing.

Follow the component guides in this order.

1. [Acquire and verify the datasets](profiling/Review.md).
2. [Review the approved mappings](harmonization/Review.md).
3. [Install PostgreSQL and import the data](database/README.md#fresh-installation-in-a-separate-wsl-environment).
4. [Install ClickHouse and build the warehouse](warehouse/README.md#build-in-a-fresh-wsl-environment).
5. [Configure the ETL](etl/README.md) and [deploy the Airflow DAGs](orchestration/README.md#deployment-and-local-dependencies).
6. [Run the analysis](analytics/README.md) and [start Streamlit](app/README.md#start-again).

The current launchers assume the documented Windows/WSL account and paths. Review those paths when installing on another machine. Component requirements are recorded in [database/requirements.txt](database/requirements.txt), [analytics/requirements.txt](analytics/requirements.txt), and [app/requirements.txt](app/requirements.txt).

## Testing and execution evidence

| Check | Recorded result |
| --- | --- |
| Warehouse reconciliation | 27 checks passed against PostgreSQL |
| Statistical verification | All 13 statistics reproduced from the original files |
| Independent report verification | 21 checks passed |
| Dashboard | 20 survey-page combinations passed, including menus, filters, empty selections and stale-analysis protection |
| Incremental replay | 190 submissions followed by 4,057 additional submissions; repeated load inserted zero rows |
| Failure recovery | Failed candidate retained the earlier publication; retry completed successfully |
| Airflow | Scheduled production run, manual rerun, permanent rejection and retry recovery exercised |
| Presentation notebook | 12 code cells executed with zero errors and three embedded charts |

These are recorded results for the reviewed release and local environment. Use the following commands to check the current installation.

```powershell
py -B tests/test_app.py
py -B analytics/verify.py
wsl -d Ubuntu-24.04 -u airflow -- ./.runtime/stress-p3/bin/python -B database/verify.py
wsl -d Ubuntu-24.04 -u airflow -- ./.runtime/stress-p3/bin/python -B etl/test_replay.py
```

[Warehouse checks](analytics/results/warehouse_checks.csv) | [Independent checks](analytics/results/independent_checks.csv) | [Incremental replay](etl/reports/incremental.json) | [Analysis parameters and hashes](analytics/results/run.json)

## Methodology and analytical limitations

Each survey retains its native response scale. Eligible comparisons use Spearman rank correlation or Kruskal-Wallis tests, with Holm adjustment across 13 exploratory comparisons. Correlation intervals use paired bootstrap resampling. The methodology records the ordering, simulation counts, and random seed.

The surveys are cross-sectional and self-reported. Results support sample-specific descriptive and associational statements. Recruitment, measurement differences, uncertain participant overlap, and the program mix limit generalization. These data cannot establish causal effects or CADT-wide prevalence.

The project does not calculate a shared clinical stress score. Individual EduMind components retain their wording and direction. The disputed University Student Stress score is excluded from outcome tests. Released subgroup splits apply a minimum count of five to both the selected response and its complement.

[Statistical methodology](analytics/README.md)

## Submission and publication notes

- Keep survey files, database dumps, local credentials, runtime stores, and row-level logs private. The ignore rules exclude the raw, reference, and runtime folders.
- Attribute reused datasets using the named contributors, version, source URL, and license in the inventory. Dataset licenses apply to the source releases.
- Review executed notebook outputs and aggregate reports before publishing or submitting them.
- Submission repository: [imrothhh/student-stress-warehouse](https://github.com/imrothhh/student-stress-warehouse). Private raw inputs, credentials and runtime stores remain excluded.
- Automated submission checks validate report links, saved notebook outputs, exact analysis hashes and Compose configuration; they do not replace the recorded private-data integration tests.

## Remaining work

Optional Kafka/Debezium CDC, a complete fresh-machine reproducibility test outside this configured laptop, and final submission packaging remain to be completed. The container DAG refreshes the statistical outputs automatically; the native deployment retains its manual statistical refresh.

## Acknowledgment

Developed by **Nin Ponharoth** for **Data Engineering, Year 3 Term 1**, under **Dina Chanthan, Lecturer**, at **Cambodia Academy of Digital Technology**.

The lecturer's lab informed the separation of PostgreSQL operational storage, ClickHouse analytics, batch ETL, and optional CDC. The student stress questionnaires and eligibility rules determine the implemented domain model.
