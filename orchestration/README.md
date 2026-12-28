# Phase 6 · Airflow orchestration

[Daily pipeline](http://localhost:8080/dags/student_stress_daily) · [Manual replay](http://localhost:8080/dags/student_stress_replay) · [Run evidence](evidence/airflow-runs.json) · [ETL history](../etl/reports/runs.jsonl) · [Verified warehouse counts](../etl/reports/coverage.csv)

## Execution evidence

| Run | Result observed in Airflow |
|---|---|
| Scheduled daily interval | All three tasks passed after the local authentication repair. Airflow retained two earlier infrastructure attempts on the validation task. |
| Manual production rerun | All three tasks passed on their first attempts. Zero new records in PostgreSQL, zero new warehouse facts and the same version marker. |
| Manual rejection drill | Expected failure after two hash mismatches. The replay task was marked upstream_failed with zero executions. |
| Manual recovery drill | Automatic retry succeeded on attempt two. The temporary warehouse loaded 190 submissions and 3,812 answers, then added 4,057 submissions and 77,604 answers. The repeated increment inserted zero records. All 27 checks passed. |

The results cover a schedule-triggered local run, a production rerun and two test scenarios. The next calendar occurrence is scheduled. Clock-time punctuality on a sleeping laptop has not been tested.

## Daily workflow

Airflow runs **student_stress_daily at 07:00 Asia/Phnom_Penh**. The timetable closes a daily interval at 07:00 local time, equivalent to midnight UTC. Airflow shows the start of the interval as the logical date. A run may show yesterday's logical date even when it starts today.

~~~mermaid
flowchart LR
  A["Validate inputs"] --> B["Run Phase 5 ETL"] --> C["Reconcile the active warehouse"]
~~~

| Airflow task | Success condition | Failure behaviour |
|---|---|---|
| validate_sources | All pinned inputs, shapes and headings pass. The project Python can execute ClickHouse and access the stress_oltp ledger with zero pending decisions. | Stops before the database load on a changed file or missing dependency. |
| load_and_publish | The [Phase 5 process](../etl/run.py) succeeds with the approved mappings, row-level source checks and versioned publication rules. | Its advisory lock prevents another ETL writer. A retry rechecks already committed batches. |
| reconcile_warehouse | A fresh connection compares PostgreSQL with the published ClickHouse copy. All 27 tests must pass, the publication pointer must stay stable and the six-release CSV must agree. | A mismatch fails the whole DAG, even when the preceding load succeeded. |

The middle task keeps the Phase 5 transaction, writer lock and publication marker in the same process. Airflow tracks orchestration. The PostgreSQL batch IDs and the committed ClickHouse snapshot track data progress. The schedule checks the six reviewed releases each day. A new questionnaire or a changed raw file still needs approval.

Each daily task has one retry after 30 seconds, a 12-minute execution limit and the default all-success dependency. There is one active run per DAG, a 45-minute production limit and no historical catchup. A second trigger waits for its turn. Survey rows stay in the ETL environment. Task XCom return values are disabled. The task launcher forwards only fixed command names and a small environment to the project interpreter.

## Start and monitor

1. Open the existing **Start-Airflow.cmd** from your Windows user folder when the local Airflow service is stopped. Keep the computer awake and WSL running for scheduled executions. Confirm the [scheduler health endpoint](http://localhost:8080/api/v2/monitor/health) is healthy.
2. Sign in to [Airflow](http://localhost:8080) and filter by **phase6**. Both project DAGs are deployed. The daily DAG has a schedule. The replay DAG requires a manual trigger.
3. For a production rerun, select **student_stress_daily → Trigger**. Inspect the task logs in dependency order. A successful unchanged run should show zero new ledger records, no ClickHouse inserts and a passing final verification. Close any interactive ClickHouse Local session holding the project path before running the pipeline.
4. For an error, check the failed task's attempt number and the [aggregate event log](../etl/reports/runs.jsonl). A failure in the first preflight occurs before Phase 5 starts. Inspect the Airflow task log for that case. Resolve the cause, then clear the failed task and its blocked descendants or trigger a new run. Keep the run history for the demonstration.

The UI records task state, logs, durations and attempts. Airflow retries a failed task once. It marks tasks that depend on an exhausted failure as upstream_failed. A real run can fail after an earlier step has committed. Replaying the batch checks the committed ledger and the current publication before inserting more rows.

## Manual failure and replay scenarios

Trigger **student_stress_replay** and choose a scenario from the form. Its validation task uses a separate CSV copy in /dev/shm for the fault injection. A deliberate checksum error exits with code 42. Temporary files are removed when the task finishes. The failure drill retries after 15 seconds. The replay task has a 30-second retry delay and a 12-minute time limit. The manual DAG has a 40-minute run limit.

| Scenario | Expected Airflow result | What to inspect |
|---|---|---|
| reject | Failed | Both validation attempts reject the changed copy. The historical load stays blocked. |
| recover | Success after retry | First validation fails. The retry validates unchanged real inputs and proceeds to replay. |
| clean | Normal validation with no hash fault | The same isolated replay follows a successful check. |

The isolated replay uses PostgreSQL in read-only mode. Its version marker is inside a disposable workspace under .runtime/phase5. It builds from real earlier import batches, deliberately rejects one candidate, checks the previous version, applies later batches, then repeats the load. The test confirms that the production version key stayed the same. Run this demonstration outside the daily processing window to avoid simultaneous laptop load.

## Deployment and local dependencies

[DAG source](dags/student_stress.py) · [Project task commands](tasks.py) · [Installer](install.sh)

The project master copy lives in orchestration on D. Airflow reads one matching file in its configured WSL DAG directory. Other projects' DAGs remain separate. The parser uses Airflow's existing Python environment. The survey tasks run the dedicated interpreter under .runtime/stress-p3 on D, as the airflow Linux user. PostgreSQL peer authentication connects to stress_oltp. The earlier airflow_demo connection is a separate demonstration.

From the project root in PowerShell, reinstall the project DAG after editing its Python source. The installer checks the destination and compares the deployed bytes. Both definitions start paused on a fresh installation. Unpause the production DAG only after reviewing its settings. The installed instance is already enabled.

~~~powershell
wsl -d Ubuntu-24.04 -u airflow -- bash orchestration/install.sh
~~~

If Airflow is paused or the laptop sleeps through several days, catchup is disabled. The next due run checks the complete approved inputs. This local WSL scheduler needs a running computer. Live survey collection, CDC, external alert delivery and a reboot test are outside this phase.

## Troubleshooting the first installation

The first scheduler attempts failed before user task code could run. The Airflow execution API rejected the worker JWT signature. A shared local signing key was configured in the existing owner-only Airflow configuration, and the idle standalone service was restarted. The key stays in WSL. The scheduled interval was then rerun through Airflow. Earlier failed setup runs remain in history. Identify the intentional test runs by their IDs in the [evidence file](evidence/airflow-runs.json).

If a scheduled run has a queued task, an empty attempt log and an API signature error, check whether the scheduler and API share the same Airflow signing configuration. Keep credentials, private survey files and raw task logs out of version control.

## Container deployment

[Docker Compose](../docker/README.md) runs the same DAGs with environment-configured project and Python paths, a separate PostgreSQL metadata database, and Airflow at localhost:8081. Its production DAG adds a fourth task, refresh_analytics, after reconciliation to regenerate and independently verify the analysis and PDF/XLSX. Source validation and the single-writer publication rules remain in place. Container execution evidence is under [docker/evidence](../docker/evidence/). Native execution evidence above describes the original three-task deployment.
