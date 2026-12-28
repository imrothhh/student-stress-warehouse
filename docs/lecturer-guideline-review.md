# Student Academic Stress Data Warehouse and Analytics Platform

## Academic project summary and lecturer-reference review

**Student:** Nin Ponharoth  
**Course:** Data Engineering  
**Academic level:** Year 3, Term 1 (Y3 T1)  
**Lecturer:** Dina Chanthan  
**Institution:** Cambodia Academy of Digital Technology (CADT)  
**Review date:** 28 December 2026

## Assessment conclusion

The implementation is substantially aligned with the reference lab's core batch data engineering architecture and the student's approved Phases 1-8 scope. It is an adapted batch platform, not a complete reproduction of the lab's hybrid CDC deployment. This review cannot certify a grade or full lecturer compliance: no separate marking rubric was available.

The reference README describes batch ETL, PostgreSQL/ClickHouse separation, curated dimensions/facts, Docker service management and a separate raw CDC path. Banking-specific business controls are outside this adaptation. [Lecturer reference](https://github.com/ChanthanDINA/loan-data-warehouse-cdc-hybrid#architecture).

## Project summary

This project extends the earlier Student Stress Analyst coursework into a reproducible data engineering and descriptive analytics platform. Published survey releases are preserved, profiled and mapped using source-specific undergraduate eligibility rules. PostgreSQL records operational data and lineage; Python/Pandas ETL publishes reconciled ClickHouse Local snapshots; Apache Airflow orchestrates the workflow; and Streamlit presents aggregated results. Docker Compose packages the batch deployment. No machine learning, newly fabricated responses, shared cross-survey stress score, or cross-study participant linkage is implemented.

**Implemented flow:** pinned raw releases -> validation and approved mappings -> PostgreSQL -> ETL and reconciliation -> ClickHouse Local snapshot -> SQL aggregates -> Streamlit, PDF, Excel and notebook.

The container DAG adds an analytics/report refresh after source validation, warehouse loading and reconciliation. The daily timetable is 07:00 Asia/Phnom_Penh. The native installation retains a separate runtime and its earlier analysis-refresh procedure.

## Dataset scope

| Panel | Primary rows | Eligible submissions | Eligibility evidence |
| --- | ---: | ---: | --- |
| Original academic stress | 140 | 100 | Individual degree response |
| University Student Stress | 3,000 | 3,000 | Publisher-described cohort |
| Stress, Sleep and Lifestyle | 300 | 300 | Publisher-described cohort |
| EduMind | 1,000 | 847 | Individual degree response |
| Anbar psychological stress | 610 | 0 | 603 omitted; 7 graduate exclusions |
| Student Stress Factors | 1,100 | 0 | Degree eligibility unresolved |
| Total | 6,150 | 4,247 | Four separate analytical panels |

The included records are survey submissions, not a verified unique set of people across studies. Of 4,247 eligible submissions, 947 have individual degree evidence and 3,300 rely on publisher cohort descriptions. The operational ledger retains 5,547 decisions; 603 stage-only Anbar entries are outside it, while raw files remain preserved. Of 81,416 analytical answer cells, 81,409 are valid, one is blank and six are refusals. A further 6,000 disputed supplied score/class cells stay restricted in PostgreSQL. Cross-sectional self-reports, recruitment differences, uncertain participant overlap and incompatible instruments prevent causal, clinical or CADT-wide prevalence claims.

## Alignment with the lecturer reference

Statuses describe architectural alignment with the accessible reference README. They are not marks or proof that the lecturer approved the design.

| Area | Assessment | Local implementation / difference |
| --- | --- | --- |
| Repository layout | Aligned | Separate app, database, warehouse, ETL, tests and documentation folders; domain-specific profiling and harmonization added. |
| Operational model | Aligned | Nine normalized PostgreSQL tables with release-scoped keys, constraints, questionnaire metadata and import lineage. |
| Dimensional warehouse | Aligned | Three dimensions and three facts with explicit release, submission, answer and import grains; three analytical views. |
| ETL ownership | Aligned | One batch publication path, advisory locking, private candidates, reconciliation and an atomic CURRENT marker. |
| Incremental loading | Scoped alignment | Missing committed batches are appended and replay is idempotent. This does not propagate arbitrary updates or deletes. |
| Docker Compose | Aligned adaptation | Initialization jobs, PostgreSQL, Airflow and Streamlit have dependencies, health checks, persistent volumes and pinned images. |
| ClickHouse deployment | Adapted | ClickHouse Local runs within pipeline/Airflow containers. There is no networked ClickHouse server service. |
| Analytics interface | Aligned adaptation | Streamlit reads warehouse-derived aggregates. The reference lab uses a banking application and warehouse analytics. |
| Airflow orchestration | Implemented extension | Container DAG: validate sources, load/publish, reconcile, refresh/verify analytics; daily 07:00 Cambodia scheduling. |
| Kafka / Debezium CDC | Not implemented | Optional under this project's Phase 9. The current reference lab includes CDC, with raw events separated from curated facts. |
| Banking resilience / controls | Outside adapted scope | Replication/failover, bank approval flows and the lab's broader encryption controls were not reproduced. |
| Git and CI workflow | Missing locally | No root .git, .github workflow or pyproject.toml was found. Local tests exist; a remote submission was not verified. |
| Rejected-record tracking | Partial | Run failures and validation rejection are logged/tested; there is no persistent per-record rejection/quarantine ledger. |

## Verification

### Fresh read-only checks on 28 December 2026

- All 48 raw manifest files matched their recorded SHA-256 hashes.
- All six primary-file shapes and exact headers matched the inventory; codebook/questionnaire cross-checks passed.
- The six sources contain 6,150 primary records, with eligible panel counts of 100, 3,000, 300 and 847.
- All nine recorded analysis input/output hashes and the native warehouse publication pointer matched.
- Project Python sources parsed successfully. The saved notebook contains 12 executed code cells, zero saved error outputs and three embedded PNG charts.
- The existing analytical findings PDF contains four pages and the workbook contains eight sheets. These are separate from this review summary.

### Recorded execution evidence from 25 December 2026

| Check | Recorded result |
| --- | --- |
| Warehouse reconciliation | 27 checks passed |
| Independent report checks | 21 checks passed |
| Dashboard coverage | 20 survey-page combinations; menus, filters and stale-snapshot guard |
| Airflow production | Scheduled and manual runs; all four tasks successful |
| Recovery drill | Validation attempt 1 failed intentionally; attempt 2 and replay succeeded |
| Incremental replay | 100 + 4,147 submissions; 700 + 80,716 answer cells; zero retry inserts |

[Execution evidence index](../docker/evidence/README.md). The native replay used different historical batch boundaries (190 + 4,057 submissions); this is consistent with the same final denominator, not a disagreement in student counts.

## Selected analytical findings

- Original panel: 62 of 100 eligible submissions selected academic stress ratings 4 or 5. This is a response distribution, not a clinical prevalence estimate.
- Within the original panel, academic stress ranks were positively associated with peer pressure (rho 0.409), academic pressure at home (rho 0.440) and academic competition (rho 0.426). Their Holm-adjusted p-values were below 0.001.
- In the sleep/lifestyle panel (n=300), better-rated sleep quality had a weak negative association with current stress ranks (rho -0.162; Holm-adjusted p=0.04419). This does not establish causation.
- Thirteen exploratory comparisons were reported. The stress measures and denominators remain source-specific; EduMind academic items are displayed separately rather than summed.

The interpretations are sample-specific and associational. Ratings of 4-5 are display categories. No derived stress score is correlated with its own components as an independent finding.

## Submission improvements

### 1. Confirm assessment scope

Obtain the marking rubric before claiming full lecturer compliance. Confirm whether optional CDC and a networked ClickHouse server are required for this submission. The repository is an architectural reference, not an available marking sheet.

### 2. Complete the analytics release gate

Code inspection shows analysis CSVs/run.json are published before workbook, PDF and independent verification finish. The dashboard validates hashes, the warehouse marker, 27 warehouse checks and small-cell rules, but does not require a completion marker for all 21 independent report checks. Add a verified analytics-release marker and a failure test before claiming that the dashboard waits for the complete review stage. This is a code-order finding; a failing-refresh scenario was not reproduced in this review.

### 3. Track rejection reasons

For the Phase 5 rejection-logging requirement, add a restricted rejection ledger or quarantine manifest with source/release, source record key, reason and run ID. Keep private answers out of general execution logs. Current validation deliberately stops invalid pinned releases.

### 4. Prepare version control and CI

Create the intended Git repository, add automated syntax/test/Compose checks and record a reviewed release/commit. Verify the remote URL and publication exclusions before submission. No push was performed during this review.

### 5. Clarify historical documentation

Label Phase 2 eligibility audits and earlier phase guides as historical. Keep the approved removal of 603 Anbar ledger rows distinct from the preserved raw release. Link older manual-run and future-dashboard descriptions to the current Docker deployment.

### 6. Finish reproducibility and storage evidence

Perform a clean-machine deployment and measure peak memory on a 16 GB laptop. The recorded roughly 1.2 GiB observation is idle usage, not a peak benchmark. Source files are on D; Docker images and volumes use the WSL virtual disk currently on C. Document or separately plan relocation if all runtime storage must also reside on D.

## Review boundary

Review date: 28 December 2026. Fresh checks in this review were read-only file, hash, shape, codebook, metadata, syntax and saved-artifact checks. Docker service, warehouse execution, statistical reruns and Airflow runtime tests were not rerun today; their recorded execution evidence is dated 25 December 2026. The lecturer's public README was accessible, but individual reference implementation files could not be retrieved through the browser during this review. Consequently the comparison addresses documented architecture and locally inspected implementation, not line-by-line equivalence with the remote lab. No standalone assessment rubric was found.

## Evidence and references

- [Lecturer's current reference README](https://github.com/ChanthanDINA/loan-data-warehouse-cdc-hybrid#architecture)
- **Operational model and warehouse:** database/ERD.md; database/schema.sql; warehouse/schema.sql; warehouse/README.md
- **Mappings, attribution and scope:** profiling/inventory.csv; profiling/manifest.csv; harmonization/dictionary.csv; harmonization/Review.md
- **Pipeline and orchestration:** etl/run.py; etl/warehouse_load.py; orchestration/dags/student_stress.py; docker/manage.py
- **Dashboard release checks:** app/data.py; analytics/analysis.py; analytics/verify.py
- **Recorded execution evidence:** docker/evidence/coverage.csv; warehouse-checks.csv; independent-checks.csv; airflow-runs.json; recovery-run.json; incremental.json; dashboard-tests.json (all under docker/evidence/)
- **Analytical results:** analytics/results/associations.csv; analytics/results/run.json; reports/phase7/Student stress findings.pdf
- **Deployment:** compose.yaml; Dockerfile; docker/README.md

## Suggested submission statement

> This project adapts the core batch data engineering concepts of the lecturer reference to student academic stress surveys. It implements operational storage, a dimensional ClickHouse Local warehouse, validated and idempotent batch ETL, Airflow orchestration, Docker Compose, and aggregate analytics. Kafka/Debezium CDC is optional future work; the project does not claim to reproduce the full banking lab or establish a common clinical stress measure.
