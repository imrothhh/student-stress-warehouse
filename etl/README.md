# Phase 5 · Batch ETL and reconciliation

**Verified result** · 4,247 eligible submissions, 81,416 answer cells, 81,409 valid answers, one blank and six refusals. The project uses PostgreSQL 16 for ingestion and ClickHouse Local for the analytical copy.

[Run ETL](run.cmd) · [Inspect the published version](coverage.cmd) · [Release coverage](reports/coverage.csv) · [27 individual checks](reports/checks.csv) · [Historical replay test](reports/incremental.json) · [Run log](reports/runs.jsonl)

## Running it on this laptop

Double-click **run.cmd** in this folder. A successful rerun on the current six pinned releases should show unchanged mode, zero new PostgreSQL ledger rows, an empty insertion summary and 27 passed ClickHouse checks. **coverage.cmd** displays the active warehouse totals from D. The Phase 4 shortcut checks the earlier independent snapshot.

For a command-line run, open PowerShell in D:\student-stress-warehouse and run the following commands.

~~~powershell
wsl -d Ubuntu-24.04 -u airflow -- ./.runtime/stress-p3/bin/python -B etl/run.py
wsl -d Ubuntu-24.04 -u airflow -- bash etl/coverage.sh
~~~

The launcher returns exit code 0 for success and 1 for a caught failure. It logs a run ID, stage, UTC time, counts and exception class. The last successful aggregate CSVs describe the latest completed reconciliation. Check the log for later failed attempts. It contains two early build failures caused by Windows filesystem timestamp handling and an intentional altered-input test.

## What the program does

| Stage | Decision and validation |
|---|---|
| Extract | Phase 2 reads the approved primary CSV and XLSX releases. It verifies all 48 manifest hashes as well as shapes, original heading order, codebook and response labels. The 193 mappings must agree with the reviewed dictionary. |
| Classify | The Phase 3 loader applies the degree rules, skips the 603 stage-only Anbar rows, preserves the seven graduate exclusions and assigns anonymous keys only to eligible responses. |
| Clean | Preserve the original PostgreSQL token and the blank or refusal status. Use the source-defined trimmed label, original academic item rank and release-specific key in the analytical projection. Each survey retains its own measure. |
| Load PostgreSQL | A release ID and the original data row number identify an input inside the pinned file. Existing keys are skipped. One transaction commits the new ledger rows, eligible respondents, cells and import batches. Phase 3 verification then checks every retained response against the originals. |
| Determine the increment | Compare committed batch IDs plus their release, timestamp, replay boundary and retained counts with the published import facts. A previously loaded batch whose contents disagree with the source requires review. |
| Stage ClickHouse | [warehouse_load.py](warehouse_load.py) streams new facts through PostgreSQL cursors in pages of up to 10,000 cells. It copies the previous version into a private workspace before appending newly committed batches. A first load also creates the three dimensions. |
| Verify | The candidate and its persisted copy are checked against PostgreSQL. The checker compares all six tables, counts duplicate keys, detects broken links and restricted fields, and verifies six releases, 81 denominators and 528 native distributions. |
| Publish | A verified version receives its own directory on D. The program replaces the small CURRENT marker only after validation. Readers follow that marker. An unchanged run opens and verifies the existing warehouse and inserts nothing. |

[Entry point](run.py) · [Batch extraction and loading](warehouse_load.py) · [Source rules](../harmonization/review.py) · [PostgreSQL loader](../database/load.py) · [ClickHouse verifier](../warehouse/snapshot.py)

## Evidence from the tests

The production PostgreSQL catalog already held all approved releases. The first Phase 5 run populated a new warehouse version from its twelve committed historical batches. The separate replay test used the real six earlier prefix batches as a baseline. It then imported the six subsequent batches in an isolated warehouse with the same publication code.

| Test | Observed outcome |
|---|---|
| Initial publication | 4,247 submissions, 81,416 answer cells and 12 batch records. |
| Historical prefix | 190 eligible submissions and 3,812 cells. |
| Remaining historical batches | 4,057 additional submissions and 77,604 additional cells. |
| Repeat after the increment | Zero additional fact rows. All 27 checks passed. |
| Injected validation failure | The previous publication marker stayed in place. A later attempt successfully published the full history in the test workspace. |
| Altered copy of the original CSV | The manifest check rejected it before loading. The active marker stayed unchanged. |
| Full production replay | Zero additional PostgreSQL records, zero ClickHouse inserts and the same published version. |

The replay uses real historical batches. No student records were generated. Test workspaces are automatically removed after the isolated run. Reproduce the incremental test from the project root with the following command.

~~~powershell
wsl -d Ubuntu-24.04 -u airflow -- ./.runtime/stress-p3/bin/python -B etl/test_replay.py
~~~

## Reliability and scope

**Storage.** The project uses a user-restricted folder on D. Direct ClickHouse MergeTree inserts produced error 481 on the Windows mount. The implementation writes into /dev/shm in WSL, closes ClickHouse, copies the warehouse files and their internal relative links onto D, and verifies the reopened copy. Temporary staged survey data occupies RAM during the run. The published snapshot is persistent on D. ClickHouse Local is intended for a single active process per path. Close a counts session before running another check on the same version.

**Recovery.** A PostgreSQL advisory lock allows one Phase 5 writer at a time. The source import commits before the warehouse update. If a warehouse operation fails, rerun the same command. It checks the ledger and published batches again. If the run failed before publication, the prior CURRENT stays readable. A failure after publication can require rechecking the published version. Reports never include individual raw responses. Failed copies can leave unpublished directories. Keep them private pending review.

**Incremental scope.** This implementation adds newly committed batches from the six approved releases. It checks the whole pinned dataset during validation, so a no-change replay still reads the sources and warehouse. It refuses altered raw files and changes to recorded batches. An independently collected survey, a correction to an existing release or an update in place requires a reviewed manifest and mappings. The test covers historical batch arrival and replay. A live survey feed and database change capture have not been exercised.

**Reading the counts.** The 6,150 original input records reconcile to 603 outside the ledger plus 5,547 retained decisions. The latter contain 4,247 eligible and 1,300 excluded records. The 6,000 disputed score and class cells stay in PostgreSQL. They contribute only aggregate audit counts. E and F have no warehouse answer cells. Preserve publisher evidence separately from individual degree evidence. There is no common clinical stress score.

**Handoff.** The command-line batch is ready for an Airflow task after Phase 6 review. The current run is manual. The previous Phase 4 warehouse remains a comparison snapshot. Future scheduled jobs should call the Phase 5 entry point as the sole writer to the active warehouse.
