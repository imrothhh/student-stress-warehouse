# Executed Compose verification

These files record the Docker Engine deployment tested inside Ubuntu-24.04 WSL on 25 December 2026 UTC. They are distinct from the earlier native deployment results.

| Evidence | Verified behavior |
| --- | --- |
| [Integration summary](integration.json) | Fresh counts, repeated import, test totals and local login |
| [Service health and isolation](health.json) | Three healthy services, HTTP endpoints, DAG imports and aggregate-only dashboard |
| [Warehouse reconciliation](warehouse-checks.csv) | All 27 checks passed |
| [Independent report checks](independent-checks.csv) | All 21 checks passed |
| [Source coverage](coverage.csv) | 4,247 eligible submissions and 81,416 analytical answer cells |
| [Dashboard tests](dashboard-tests.json) | All 20 survey-page combinations, menus, filters and stale-snapshot rejection |
| [Daily Airflow runs](airflow-runs.json) | Scheduled and manual runs; all four tasks passed |
| [Airflow recovery](recovery-run.json) | Intentional first validation failure, successful second attempt and historical replay |
| [Incremental replay](incremental.json) | 100 submissions followed by 4,147; failed candidate retained prior version and retry inserted zero |

The source-mismatch command was also exercised and exited with the expected code 42. It altered a temporary copy in memory, never an approved raw file. Memory figures in the summary are an idle observation, not a peak-load benchmark.

Use [the deployment guide](../README.md) to repeat the checks. UTC timestamps and Airflow run identifiers show when the stored evidence was collected.
