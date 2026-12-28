# Docker Compose deployment

This deployment packages the existing batch platform for a local academic demonstration. It uses PostgreSQL, the existing **ClickHouse Local** versioned warehouse, Apache Airflow, and Streamlit. Kafka, Debezium and a continuously running ClickHouse server are outside this deployment.

The ClickHouse executable runs inside the pipeline and Airflow containers. A single writer builds and reconciles a private candidate, then publishes its version. Starting a ClickHouse server against that same directory would bypass this design and must be avoided.

## Services and dependencies

```mermaid
flowchart LR
  Raw["Private, read-only raw surveys"] --> Bootstrap["bootstrap: schema and catalog"]
  PG["postgres: OLTP + separate Airflow metadata database"] --> Bootstrap
  Bootstrap --> Initial["pipeline-init: ETL, analytics, independent verification"]
  Initial --> Airflow["airflow: daily orchestration"]
  Initial --> Dashboard["dashboard: verified aggregates"]
  Airflow --> ETL["validate ? load ? reconcile ? refresh analytics"]
  ETL --> CH["ClickHouse Local versioned volume"]
  ETL --> Results["Verified aggregate results"]
  Results --> Dashboard
  ETL --> Marker["Public version marker only"]
  Marker --> Dashboard
```

| Service | Purpose | Exposure |
| --- | --- | --- |
| postgres | PostgreSQL 16; separate operational and Airflow metadata databases and logins | Internal Compose network only |
| bootstrap | Validate pinned files; initialize dedicated databases, restricted roles and catalog | One-shot job |
| pipeline-init | Idempotent import, warehouse publication, analysis and 19 independent data/statistical checks | One-shot job |
| airflow | Airflow 3.4.1 standalone process supervisor, LocalExecutor and PostgreSQL metadata | localhost:8081 |
| dashboard | Streamlit; no raw survey mount, warehouse rows, or database credentials | localhost:8502 |
| tools | Explicit verification, analysis refresh and replay commands | Optional tools profile |

The project image pins Airflow 3.4.1 / Python 3.12 and ClickHouse 26.12.6.9, with the existing pinned Python requirements in an isolated virtual environment. Standalone document generation is not part of startup or the daily DAG. The application and dataset mappings remain the same.

## First start

Prerequisites: Docker Engine with Compose or Docker Desktop using Linux containers; the pinned private raw files in the repository's `raw/` folder; internet access for the first build; and approximately 15 GB of free container storage. The stack has memory limits and uses one local Airflow executor. Keep other heavy applications closed on a 16 GB laptop.

On the configured Windows laptop, Docker Engine and Compose are installed in Ubuntu-24.04 WSL. Run from `D:\student-stress-warehouse` in PowerShell:

```powershell
py -B docker/setup.py
.\docker\compose.cmd build
.\docker\compose.cmd up -d
.\docker\compose.cmd ps -a
py -B docker/check.py
```

The private `.env` already exists on the configured laptop. The setup command refuses to overwrite it; keep that file. On a new clone, run setup once. Do not publish `.env` or paste resolved `docker compose config` output because it includes credentials. Use `config --quiet` to validate safely.

With Docker Desktop or native Linux, use `docker compose` in place of `.\docker\compose.cmd`. The Windows helper invokes Docker as root in this WSL distribution; it does not require a Windows Docker installation. On Linux, run `python3 docker/setup.py`; the host check uses the native Docker CLI.

Build/start can take several minutes. Bootstrap validates the manifest before database initialization, and the initial pipeline must finish successfully before the dashboard and Airflow start. Inspect `ps -a`: bootstrap and pipeline-init should exit with code zero; the three long-running services should become healthy.

Open:

- [Container dashboard](http://localhost:8502)
- [Container Airflow](http://localhost:8081)
- [Daily DAG](http://localhost:8081/dags/student_stress_daily)

Airflow uses the previously requested local demonstration login, `admin` / `admin`. It is bound to localhost. Change that password before sharing access. The native WSL/Windows services on 8080 and 8501 remain separate. The Compose database is initialized from the pinned surveys, rather than copying the live operational database.

## Daily workflow

A fresh deployment creates the production DAG paused. On the verified laptop it has been unpaused after successful execution. Trigger `student_stress_daily` manually and inspect four tasks:

1. `validate_sources`
2. `load_and_publish`
3. `reconcile_warehouse`
4. `refresh_analytics`

After a successful demonstration, unpause the DAG to enable 07:00 Asia/Phnom_Penh scheduling. The analytics task is enabled for containers through an environment setting; the existing native deployment keeps its original three-task graph. Analytics must pass all independent checks before the run succeeds. A changed warehouse marker causes the dashboard to stop showing stale results while a refresh is needed.

`student_stress_replay` remains a manual, isolated historical replay. Its `recover`, `reject` and `clean` parameters control validation drills; they do not generate survey data. A fresh full-import deployment replays existing committed source-release batches (100 then 4,147 submissions in the verified run). The original native installation can reuse its recorded prefix batches (190 then 4,057 submissions). Both finish with the same 4,247 eligible submissions.

## Verification and maintenance

Run these while the daily DAG is idle. Keep one production writer and avoid simultaneous manual refreshes.

```powershell
# Functional database, warehouse and report verification
.\docker\compose.cmd run --rm tools python docker/manage.py verify

# Replay historical batches and retry/failure behavior without changing production
.\docker\compose.cmd run --rm tools python docker/manage.py replay

# Deliberate validation failure: expected exit code 42
.\docker\compose.cmd run --rm tools python orchestration/tasks.py invalid_copy

# Explicit batch refresh, followed by independent report verification
.\docker\compose.cmd run --rm tools python docker/manage.py refresh

# Host health, dashboard gates, DAG import and isolation checks
py -B docker/check.py

# Aggregate-only job logs; review other service logs privately
.\docker\compose.cmd logs --tail 30 pipeline-init
.\docker\compose.cmd ps -a
```

A repeated historical load must insert zero new submissions and leave the warehouse version unchanged. The complete warehouse must reconcile 4,247 submissions and 81,416 answer cells, with all 27 checks passing. These totals describe the reviewed releases, not newly surveyed participants.

To stop and resume:

```powershell
.\docker\compose.cmd down
.\docker\compose.cmd up -d
```

Normal `down` preserves named volumes. Do not add `--volumes` when preserving your data. After a source-code change, rebuild the image and recreate the services using `up -d --build`; a startup pipeline refreshes the analysis hashes. Approved raw releases and mappings must still pass manifest checks.

## Storage and credentials

Project source, Compose files and raw inputs remain on drive D. Docker stores images and named volumes inside its Linux-managed storage. With the installed WSL Engine this is `/var/lib/docker` and containerd storage in Ubuntu-24.04, whose virtual disk currently resides on drive C. This differs from the native D-drive warehouse. Relocating the WSL virtual disk is a separate storage operation; do not move Docker's internal files through Windows Explorer.

Named volumes persist PostgreSQL data, private ClickHouse snapshots, aggregate results, ETL history, Airflow metadata/logs, and a separate dashboard version marker. The dashboard mounts only aggregates, aggregate ETL history and that marker read-only. Source code is baked into the image; raw files and local credentials are excluded from the image build context.

The database administrator credential is supplied only to bootstrap. Pipeline tasks use an insert-restricted operational login. Airflow metadata has its own database owner. Changing passwords in `.env` does not rotate an existing PostgreSQL role; preserve the initialized credentials unless performing an explicit database rotation.

This is a localhost coursework deployment with SimpleAuthManager and a process supervisor. Public hosting, shared-user authentication, production secrets management and high availability require a separate deployment design.

## References

- [Docker Engine installation on Ubuntu](https://docs.docker.com/engine/install/ubuntu/)
- [Airflow Docker deployment guidance](https://airflow.apache.org/docs/apache-airflow/3.4.1/howto/docker-compose/)
- [Airflow quick start and standalone scope](https://airflow.apache.org/docs/apache-airflow/3.4.1/start.html)
- [Lecturer's reference lab](https://github.com/ChanthanDINA/loan-data-warehouse-cdc-hybrid)

Actual verification results are recorded in [evidence](evidence/) after execution. Prior native deployment evidence remains in its original folders.


## No standalone reports

The stack does not mount a research-report volume or create the root reports directory. Startup and daily analysis run data validation only. The historical 25 December evidence retains 21 checks; two inspected document exports that are no longer required.
