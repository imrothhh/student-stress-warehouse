# Lecturer requirements and project evidence

The lecturer messages supplied by the student, timestamped 12/6/2026, allow any final-project idea provided it includes data engineering, analytics, or science tasks/processes. They ask students to study the reference lab README, recommend team discussion, and identify Docker Desktop and Git as basic computer tools.

| Stated guidance | Evidence | Assessment |
| --- | --- | --- |
| Open final-project topic | Student Academic Stress Data Warehouse and Analytics Platform | Suitable domain under the stated guidance |
| Data engineering | [Operational schema](../database/schema.sql), [warehouse model](../warehouse/schema.sql), [ETL](../etl/run.py), [Airflow](../orchestration/dags/student_stress.py) | Implemented |
| Analytics and science | [SQL](../analytics/analysis.sql), [statistical analysis](../analytics/analysis.py), [CSV results](../analytics/results/), [dashboard](../app/app.py) | Implemented |
| Learn from the lab | [Reference repository](https://github.com/ChanthanDINA/loan-data-warehouse-cdc-hybrid); operational/warehouse separation, ETL ownership and container management | Adapted architecture |
| Git installed | Git 2.50.1.windows.1; [public project repository](https://github.com/imrothhh/student-stress-warehouse) and submission CI | Verified on this laptop |
| Docker Desktop ready for lab work | [Compose](../compose.yaml) currently uses Docker Engine in Ubuntu-24.04 WSL | Desktop itself is not verified installed in the checked standard locations |
| Team discussion recommended | Project metadata names Nin Ponharoth | No team roles or contributions fabricated |

## Interpretation

The implementation covers data engineering, analytics and descriptive statistical processes. The supplied messages do not explicitly demand a banking domain, machine learning, Kafka/Debezium CDC, replication, a networked ClickHouse server, or an academic PDF report. Their absence is not a failure of a requirement stated in these messages.

Describe the implementation accurately: it uses ClickHouse Local, source-specific measurement scales and historical batch replay. The notebook, analytical CSVs and Streamlit dashboard are the presentation outputs. The root reports folder and academic summary PDF are removed at the student's request.

## Computer readiness

Git is installed. The previously verified deployment uses the WSL Docker Engine and Compose. Docker Desktop is a separate named tool in the lecturer's lab instructions and remains an unverified setup item on this computer. Installing Desktop or switching engines is not performed by this documentation update.

## Verification and limits

[Recorded integration evidence](../docker/evidence/README.md) covers reconciliation, Airflow scheduling, idempotent replay and retry recovery. The original 25 December run included 21 independent checks, two for PDF/XLSX documents. The current default analysis retains 19 data/statistical checks and generates no standalone reports.

This mapping checks the supplied project scope and implementation; it is not a lecturer's grade or approval. Check any additional marking rubric separately.
