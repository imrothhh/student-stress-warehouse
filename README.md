# Student Academic Stress Data Warehouse and Analytics Platform

**Data Engineering | Year 3, Term 1 | CADT**  
**Student:** Nin Ponharoth  
**Lecturer:** Dina Chanthan

An end-to-end data engineering and analytics platform for student academic stress. It validates survey data, stores it in PostgreSQL, builds a ClickHouse warehouse, automates processing with Airflow, and presents insights through Streamlit.

## How it works

```text
Survey files -> PostgreSQL -> Python ETL -> ClickHouse Local -> Streamlit
```

Airflow schedules validation, loading, reconciliation and analysis. Docker Compose manages the services.

| Component | Purpose |
| --- | --- |
| PostgreSQL | Operational survey data, questions and import history |
| Python / Pandas | Validation, cleaning and incremental loading |
| ClickHouse Local | Dimensional analytical warehouse |
| Airflow | Scheduled pipeline, retries and execution logs |
| SQL / SciPy | Descriptive statistics and association analysis |
| Streamlit | Aggregate charts, filters and data-quality indicators |

## Data and analysis

Six source datasets were reviewed. Four contribute **4,247 eligible submissions** and **81,416 analytical answer cells**: original survey (100), University Student Stress (3,000), sleep/lifestyle survey (300), and EduMind (847).

Each survey keeps its own questions and stress scale. The analyses cover workload, peer and family pressure, study environment, coping and sleep. Results describe associations, not causes or clinical diagnoses. No machine learning is used.

[Dataset inventory](profiling/inventory.csv) | [Analysis methodology](analytics/README.md)

## Run with Docker

You need Git, Python 3, Docker Desktop or Docker Engine with Compose, and the pinned survey files in the private raw folder. Raw data and credentials are excluded from Git.

```bash
git clone https://github.com/imrothhh/student-stress-warehouse.git
cd student-stress-warehouse
python docker/setup.py
docker compose up -d --build
```

Run setup once; keep an existing .env.

- **Dashboard:** [localhost:8502](http://localhost:8502)
- **Airflow:** [localhost:8081](http://localhost:8081)

These addresses work on the computer running the services. See the [Docker guide](docker/README.md) for raw-data setup, login details and troubleshooting.

## Explore the project

- [Presentation notebook](notebooks/Student_Stress_Platform_Presentation.ipynb): executed code, tables and charts.
- [Database ERD](database/ERD.md) and [warehouse model](warehouse/README.md).
- [Analytical CSV results](analytics/results/) and [execution evidence](docker/evidence/README.md).
- [Lecturer requirement mapping](docs/lecturer-requirements.md).

Current checks cover **27 warehouse checks**, **19 independent data/statistical checks**, and **20 dashboard-page combinations**. Public submission checks run in [GitHub Actions](https://github.com/imrothhh/student-stress-warehouse/actions).

```bash
python -B tests/check_submission.py
```
