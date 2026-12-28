# Storage and private inputs

The working directory is `D:\student-stress-warehouse`. Keep the release folder names under `raw/` stable so the Phase 1 manifest can verify each input. The original coursework archive and survey files are kept with these releases. The lecturer's source repository lives in `reference/lab/`.

| Path | Contents |
| --- | --- |
| `.runtime/stress-p3` | Project Python environment used by WSL jobs |
| `.runtime/stress-ch` | ClickHouse binary and Phase 4 comparison snapshot |
| `.runtime/phase5` | Warehouse versions and the CURRENT marker for the active snapshot |
| `.runtime/postgres/stress_oltp.dump` | Verified recovery backup for the project database |
| `.runtime/before-migration` | Copy of the project before its drive D migration |
| `etl/reports` | Aggregate pipeline logs and reconciliation evidence |
| `analytics/results` | Verified analysis aggregates tied to a warehouse version consumed by the dashboard |

The live `stress_oltp` database runs in the shared WSL PostgreSQL cluster at `/var/lib/postgresql/16/main`. The backup on D was restored and compared with the operational tables during migration. The WSL Airflow installation reads the deployed project DAG from its local DAG folder. Reinstall it with the [Phase 6 installer](../orchestration/install.sh) after editing the project copy.

Keep raw releases, notebook outputs, backups, runtime data, and row-level logs private. The Windows project folder is restricted to the current Windows user and SYSTEM. Review aggregate documents before distributing them.

The Phase 1 and Phase 2 reports are historical. The 603 Anbar records previously listed as pending were removed from the operational ledger and excluded from replay. The source archive retains the original release. [Amendment](../database/remove_pending.sql)

