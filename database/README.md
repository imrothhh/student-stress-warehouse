# Phase 3 · Student stress operational database

**Drive D update.** Open the [current project guide](../README.md) for Phase 5. The project directory is now on D. This document describes the earlier phase.

The PostgreSQL 16 database **stress_oltp** is installed in Ubuntu-24.04 under WSL 2. The project uses schema **survey** and occupies about 18 MB after the historical load. Open [coverage.cmd](coverage.cmd) from File Explorer for a counts-only check. It uses the existing Linux account through PostgreSQL peer authentication.

[Entity relationship diagram](ERD.md) · [DDL and constraints](schema.sql) · [Historical loader](load.py) · [Aggregate verification results](coverage.csv) · [Source mappings](../harmonization/dictionary.csv)

## Current scope after the approved removal

[Phase 4](../warehouse/README.md) supersedes the pending queue. The one-time [migration](remove_pending.sql) removed 603 stage-only entries from E v2 under a checked transaction. Only the seven explicit graduate exclusions remain for E. All 6,150 primary rows are still verified against the raw files. The ledger retains 5,547. Raw evidence, catalog positions and batch boundaries are preserved. The pending column remains for compatibility and always reads zero under the revised constraint.

## What was loaded

| Release | Decision basis | Received | Eligible | Pending | Excluded | Stored cells |
|---|---|---:|---:|---:|---:|---:|
| A v2 · Original | Degree response | 140 | 100 | 0 | 40 | 700 |
| B v1 · University survey | Publisher | 3,000 | 3,000 | 0 | 0 | 54,000 |
| C v1 · Sleep and lifestyle | Publisher | 300 | 300 | 0 | 0 | 9,000 |
| D v2 · EduMind | Degree response | 1,000 | 847 | 0 | 153 | 23,716 |
| E v2 · Anbar | Graduate exclusions only | 7 | 0 | 0 | 7 | 0 |
| F v1 · Stress factors | Degree unknown | 1,100 | 0 | 0 | 1,100 | 0 |
| **Total** | | **5,547** | **4,247** | **0** | **1,300** | **87,416** |

Each primary file contributes its records once. A and D have 947 explicitly eligible submissions. B and C add 3,300 publisher-described undergraduates. Keep the six releases as independent sources. A dataset release and a survey record identify one participation, with no claim about distinct people across studies.

The eligibility ledger records retained decisions. Only eligible records receive respondent UUIDs and answers. Database rows retain the source degree or stage evidence where available. B and C use a null degree field with publisher evidence. The archived primary files remain the authority for excluded answers, restricted timestamps and local sequence numbers.

**Reconciliation.** The original survey contributes 100 × 7 cells. B contributes 3,000 × 18, C contributes 300 × 30 and D contributes 847 × 28. B's 6,000 supplied score and class cells are held in restricted storage. Removing these gives 81,416 in-scope cells, including one blank and six refusals. This leaves **81,409 substantive answers**. A05 has 99 valid answers, A07 has 94 and A09 has 100. Counting stored cells as participants would overstate participation.

## Inspect from Windows

The existing Windows PostgreSQL 18 server and the WSL PostgreSQL 16 cluster are separate. Commands here select the WSL installation. In PowerShell, open the project root and use the following command.

```powershell
wsl -d Ubuntu-24.04 -u airflow -- psql -X -d stress_oltp -c "SELECT * FROM survey.coverage ORDER BY release_id"
```

If the WSL database is offline after a restart, start that cluster with the following command.

```powershell
wsl -d Ubuntu-24.04 -u root -- pg_ctlcluster 16 main start
```

For an interactive session, use the command below. Enter **\dt survey.*** to see relations and **\q** to exit.

```powershell
wsl -d Ubuntu-24.04 -u airflow -- psql -X -d stress_oltp
```

Use this aggregate query to explain why question denominators vary in your original sample.

```sql
SELECT position, meaning, count(*) AS submissions,
       count(*) FILTER (WHERE status = 'valid') AS valid,
       count(*) FILTER (WHERE status = 'blank') AS missing,
       count(*) FILTER (WHERE status = 'refused') AS refused
FROM survey.eligible_answers
WHERE release_id = 'A_v2' AND position IN (5, 7, 9)
GROUP BY position, meaning ORDER BY position;
```

The existing airflow_demo connection and the Airflow metadata store have their previous settings. This phase uses the separate stress_oltp database. Airflow scheduling belongs to Phase 6.

## Repeat the checks or resume a load

Run these commands in **PowerShell from the project root**. The project environment contains its own Python packages. PostgreSQL recognizes the WSL account over the local socket without a password in a script.

```powershell
wsl -d Ubuntu-24.04 -u airflow -- /mnt/d/student-stress-warehouse/.runtime/stress-p3/bin/python database/load.py
wsl -d Ubuntu-24.04 -u airflow -- /mnt/d/student-stress-warehouse/.runtime/stress-p3/bin/python database/verify.py
wsl -d Ubuntu-24.04 -u postgres -- psql -X -v ON_ERROR_STOP=1 -d stress_oltp -f database/check_access.sql
```

The first command commits all missing records in one transaction. A complete replay reports zero new records. The second compares every cell and cohort decision against the pinned files and writes only aggregate counts to [coverage.csv](coverage.csv). It also exercises six write restrictions in a rolled-back transaction. The third tests read access under the reviewer role. The verification script expects a fully loaded release.

### How the simulated increment works

A historical prefix uses the first N data records of each file in their original order. On a fresh catalog, run the first command below, inspect coverage, run the second command, then run it again. On the installed database the same commands safely skip existing positions.

```powershell
wsl -d Ubuntu-24.04 -u airflow -- /mnt/d/student-stress-warehouse/.runtime/stress-p3/bin/python database/load.py --through 50
wsl -d Ubuntu-24.04 -u airflow -- /mnt/d/student-stress-warehouse/.runtime/stress-p3/bin/python database/load.py
```

| Executed check | Observed result |
|---|---|
| First 50 records in each release | 250 retained submissions in the fresh-install replay after removal |
| Complete the history | 5,297 additional submissions on that fresh install |
| Repeat the full load | Zero new submissions and no additional batch |
| Replay only A through record 50 | Zero new submissions |
| Whole-release verification | Every one of 6,150 classifications and 87,416 native values or statuses matched the inputs. All 4,247 respondent references resolved. |
| Invalid writes | PostgreSQL rejected a duplicate cell, a rating of 6 for A09, a timestamp answer, an answer on an excluded row, a falsely blank answer and an unknown question. |
| Access | The reviewer read release totals. PostgreSQL denied direct access to raw answers and the individual answer view. |

For a single source, pass **--source A** through **--source F**. Prefix replay uses actual historical responses with a replay flag. A record's original position is a stable import key only inside the exact pinned file. Repeated response patterns are retained. The loader never generates fake responses or uses a row number to connect two surveys.

## Operating rules

1. The loader invokes Phase 2 validation, compares the field register, and checks all 48 local raw files against the Phase 1 SHA-256 manifest. The database catalog must also match the approved metadata. Run from the project root with the original raw directory and both earlier phases present.
2. A transaction-level advisory lock serializes imports for the same release. The loader reads existing positions after obtaining the lock. A batch exists only when new positions remain. Answer keys and composite foreign keys protect the source boundary. COPY streams directly into PostgreSQL.
3. A failed import rolls back newly inserted records across the requested sources. An identity sequence can have gaps after rollback. The existing batches establish committed lineage. Failed attempts are reported to the caller. The later ETL phase will add persistent failure and reject logs.
4. The release check compares every retained field's panel, missing, refusal and valid counts against Phase 2 whenever a full source is loaded. The standalone verifier independently checks stored values in a consistent read-only snapshot. A change in a file, response key or cohort rule requires a reviewed release update.
5. Preserve untouched values in answer.raw_value. The restricted eligible_answers view trims surrounding spaces and returns null for a blank or refusal while preserving status. There are 33 eligible program labels with extra whitespace. D's 15,246 academic responses retain their agreement ranks. Its five reverse-keyed items yield 4,235 direction flags. No overall score is produced.
6. The import accepts the six approved snapshots. A truly new survey release requires a new manifest, approved field map, instrument version, eligibility review and catalog migration. Define whether the new version replaces or supplements the prior cohort before admitting new submissions. A true change feed is deferred.

## Access and privacy

The administrator owns the tables. The group **stress_ingest** has restricted insertion rights on batches, respondents, submissions and answers, with read access for reconciliation. The existing **airflow** WSL login belongs to this group and should be treated as a trusted operator. It cannot update or delete answers or insert new catalog questions. **stress_reader** is a group role restricted to **survey.coverage**. It has no password or direct login. A reviewer can receive the aggregate CSV without a database account.

The survey.eligible_answers view is an internal row-level interface. It excludes the disputed supplied metrics, timestamp, local survey number, pending and archived responses. Keep the database, WSL operator account and local raw directory private. The reviewer's quality counts include small missingness counts for reconciliation. Public dashboard subgroup suppression still requires the Phase 2 privacy review.

## Fresh installation in a separate WSL environment

This machine already has the database. The following recipe is for a fresh Ubuntu 24.04 environment with the PostgreSQL 16 main cluster, the Linux and PostgreSQL peer account **airflow**, uv available for that user and the project folder readable from WSL. The PostgreSQL administrator must be able to read the schema. Run from the repository root.

```powershell
wsl -d Ubuntu-24.04 -u airflow -- /home/airflow/.local/bin/uv venv --python /usr/bin/python3 /mnt/d/student-stress-warehouse/.runtime/stress-p3
wsl -d Ubuntu-24.04 -u airflow -- /home/airflow/.local/bin/uv pip install --python /mnt/d/student-stress-warehouse/.runtime/stress-p3/bin/python -r database/requirements.txt
wsl -d Ubuntu-24.04 -u root -- bash database/install.sh
```

Then use the two historical replay commands and both verification commands above. The installer targets the new stress_oltp database on the WSL cluster. It refuses to overwrite an existing database. [Installer](install.sh) · [PostgreSQL schema](schema.sql) · [Input and import script](load.py) · [Verification script](verify.py) · [Role test](check_access.sql)

The schema and initial catalog share one transaction. PostgreSQL database creation happens separately. If initialization stops after database creation, inspect the catalog and roles as the administrator before attempting any repair. An existing database is never dropped by the supplied scripts.

## Phase 4 handoff

See [the implemented ClickHouse snapshot and verification report](../warehouse/README.md).
