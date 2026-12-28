# Phase 4 · Student stress warehouse

**Drive D update.** Open the [current project guide](../README.md) for Phase 5. The project directory is now on D. This document describes the earlier phase.

**Verified in ClickHouse Local 26.12.6.9 on WSL 2.** The warehouse contains 4,247 eligible submissions and 81,416 answer cells. Of those cells, 81,409 are substantive answers, one is blank and six are refusals. Each survey keeps its native questions, response labels and eligibility evidence.

[Check counts on Windows](coverage.cmd) · [Release totals](coverage.csv) · [Verification results](verification.csv) · [DDL](schema.sql) · [Checks](checks.sql) · [Snapshot program](snapshot.py)

## Removal and reconciliation

The approved [PostgreSQL amendment](../database/remove_pending.sql) removed exactly 603 pending ledger records for E v2. These had stage labels 1 through 4 and had no respondent UUIDs or answers. Seven graduate exclusions remain. The original Anbar release has 610 rows. The source archive and the earlier research audit retain that original count. This preserves the evidence needed to reproduce what was removed.

| Release | Original | Retained | Eligible | Excluded | In-scope cells | Valid answers |
|---|---:|---:|---:|---:|---:|---:|
| A · Original | 140 | 140 | 100 | 40 | 700 | 693 |
| B · University stress | 3,000 | 3,000 | 3,000 | 0 | 48,000 | 48,000 |
| C · Sleep and lifestyle | 300 | 300 | 300 | 0 | 9,000 | 9,000 |
| D · EduMind | 1,000 | 1,000 | 847 | 153 | 23,716 | 23,716 |
| E · Anbar | 610 | 7 | 0 | 7 | 0 | 0 |
| F · Stress factors | 1,100 | 1,100 | 0 | 1,100 | 0 | 0 |
| **Total** | **6,150** | **5,547** | **4,247** | **1,300** | **81,416** | **81,409** |

The PostgreSQL loader skips the omitted stage rows while keeping the original positions of the seven excluded records. The database constrains decisions to eligible or excluded. A direct attempt to insert a pending record failed, and a full historical replay committed zero records. A fresh database test of the revised schema loaded 250 records in the first prefix and 5,297 in the remaining history. Both paths finished with the same retained counts and zero pending entries.

B's 3,000 disputed scores and 3,000 corresponding classes stay in restricted PostgreSQL storage. ClickHouse records only their held counts. The PostgreSQL total of 87,416 stored cells minus these 6,000 gives the 81,416 cells verified in ClickHouse. The 947 submissions from A and D have individual evidence of degree status. B and C contribute 3,300 based on publisher descriptions. Keep panels separate throughout reporting.

## Dimensional model

The central distinction is between counting surveys, submissions and answers. One EduMind submission has 28 in-scope cells, including 18 academic stress items. Counting its answer rows as people would inflate the student denominator 28 times.

~~~mermaid
erDiagram
    dim_release ||--o{ dim_question : versions
    dim_question ||--o{ dim_option : permits
    dim_release ||--o{ fact_import : audits
    fact_import ||--o{ fact_submission : supplies
    dim_release ||--o{ fact_submission : scopes
    fact_submission ||--|{ fact_answer : contains
    dim_question ||--o{ fact_answer : identifies
    dim_option o|..o{ fact_answer : "native labels where applicable"
~~~

The diagram expresses logical relationships. MergeTree sorts rows by the declared keys. Uniqueness and relationships are tested before accepting a snapshot. The model keeps all six releases in the catalog so a survey with zero eligible submissions still appears in the reconciliation report.

| Table | Grain and logical key | Verified rows | Main use |
|---|---|---:|---|
| dim_release | One release by release_id | 6 | Publication version and date, citation, URL, license, primary-file checksum, original row count and evidence basis. |
| dim_question | One in-scope question by release_id and original position | 81 | Exact heading, semantic name, instrument block, unit, storage hint, direction and review note. |
| dim_option | One native response category by release_id, position and label | 374 | Look up an instrument's own label or rank. Numeric ranges can exist without a category row. |
| fact_submission | One eligible submission by release_id and submission_id | 4,247 | Count participation within a survey. The random PostgreSQL UUID is scoped to one release. |
| fact_answer | One submission and question by release_id, submission_id and position | 81,416 | Study item-level responses. Retain separate statuses for valid, blank and refused. |
| fact_import | One committed PostgreSQL batch by release_id and batch_id | 12 | Report current retained decisions per batch, the replay boundary, actual import time and number of held cells. |

The installed database has 12 batches because the stage records were removed after the initial import. One earlier batch for E now contributes zero retained records. A fresh replay may create fewer batches. The verifier compares each import against its actual source batch. It never assumes a fixed number of batches.

### Joining and counting

- Join questions to answers on **release_id and position**. A09 measures academic stress, while C09 measures current stress. Their shared position and numeric range do not make those questions interchangeable.
- Join submissions to answers on **release_id and submission_id**. The identifier is pseudonymous and supports associations inside one survey. Keep it private. Participant identity across studies is unknown.
- Join options on **release_id, position and native_value = label**. Use a left join so numeric values and missing statuses survive. The lookup preserves original agreement direction. No EduMind total or harmonized score is calculated.
- To describe one batch, aggregate answers by submission before combining them with import totals. Joining a batch directly to every cell would multiply the import count.
- Import timestamps are operational dates. The released surveys provide no reliable common event date. There is no manufactured date dimension or survey time trend.

## Tested views

| View | Grain | Verification |
|---|---|---|
| stress_dw.v_coverage | One release | All six release totals matched PostgreSQL, including the two empty panels. |
| stress_dw.v_question_counts | One question per release | All 81 item denominators, blank and refusal counts matched. |
| stress_dw.v_native_distribution | One observed valid response per release and item | All 528 native response groups and counts matched PostgreSQL. |

For a presentation, show how the original sample has three different denominators. The study environment has one blank, the daily habits item has six refusals and the stress item is complete.

~~~sql
SELECT position, meaning, submissions, valid_answers, blanks, refusals
FROM stress_dw.v_question_counts
WHERE release_id = 'A_v2' AND position IN (5, 7, 9)
ORDER BY position;
~~~

## Run the local checks

Open **coverage.cmd** from Windows to inspect aggregate counts. For interactive SQL, open PowerShell and run the following command.

~~~powershell
wsl -d Ubuntu-24.04 -u airflow -- /mnt/d/student-stress-warehouse/.runtime/stress-ch/bin/clickhouse local --path /mnt/d/student-stress-warehouse/.runtime/stress-ch/warehouse --max_threads 2
~~~

Exit the session before running the checker. ClickHouse Local takes a lock on the storage directory. Run the following from the project root to compare the installed warehouse to the live Phase 3 database. The project virtual environment supplies psycopg.

~~~powershell
wsl -d Ubuntu-24.04 -u airflow -- /mnt/d/student-stress-warehouse/.runtime/stress-p3/bin/python warehouse/snapshot.py --verify
~~~

The checker reads PostgreSQL in a repeatable-read, read-only transaction. It compares the six table projections row for row, checks for duplicates and broken references, then compares the three views. See [verification.csv](verification.csv) for the observed counts. The verification output files contain aggregates only. Keep them internal because the release quality checks include small counts.

## Build in a fresh WSL environment

Start from a verified [PostgreSQL installation](../database/README.md). The installer checks the pinned ClickHouse package SHA-256 before extraction. Run these commands from the project root in PowerShell.

~~~powershell
wsl -d Ubuntu-24.04 -u airflow -- bash warehouse/install.sh
.\etl\run.cmd
~~~

The ETL stages ClickHouse writes on the Linux filesystem and places the verified result on D. Use the [ETL counts launcher](../etl/coverage.cmd) to inspect the active snapshot. The Phase 4 counts launcher points to the historical comparison snapshot on the installed laptop. [ETL guide](../etl/README.md)

## Laptop scope and handoff

The installed snapshot uses six MergeTree tables with three ordinary views. The fact-answer sort order groups each release and item together. Submission facts sort by release and submission. The snapshot has no extra date partitions or replication overhead. The verification program requests two query threads and a 1 GiB ClickHouse query memory limit. Python and PostgreSQL use separate memory.

This is a point-in-time ClickHouse Local warehouse. It runs on demand. Docker Compose, a networked server, scheduled refreshes, raw CDC streams and dashboard privacy controls still need their own implementation and tests. The WSL user can access the underlying pseudonymous rows. Share the aggregate files for review. Future dashboard access should use a restricted interface with small-group protection.
