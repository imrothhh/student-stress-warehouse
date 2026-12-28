# PostgreSQL operational data model

Follow one response down the right side and its questionnaire down the left. They meet at **answer**. All nine tables live in the survey schema. The DDL is in [schema.sql](schema.sql).

```mermaid
erDiagram
    source ||--|{ survey_release : publishes
    survey_release ||--|{ instrument : contains
    instrument ||--|{ question : defines
    question ||--o{ response_option : permits
    survey_release ||--o{ import_batch : receives
    survey_release ||--o{ respondent : scopes
    import_batch ||--|{ survey_response : records
    respondent o|--|| survey_response : "eligible only"
    survey_response ||--o{ answer : provides
    question ||--o{ answer : identifies
    response_option o|..o{ answer : "label check when applicable"

    source {
        text source_id PK
        text title
    }
    survey_release {
        text release_id PK
        text source_id FK
        int version
        text sha256 UK
        text evidence
        int input_rows
    }
    instrument {
        text release_id PK,FK
        text instrument_key PK
        text title
    }
    question {
        text release_id PK,FK
        smallint position PK
        text instrument_key FK
        text heading
        text meaning
        text unit_or_scale
        boolean reverse_key
        text disposition
    }
    response_option {
        text release_id PK,FK
        smallint position PK,FK
        text label PK
        smallint native_rank
    }
    import_batch {
        bigint batch_id PK
        text release_id FK
        text mode
        int through_record
        timestamptz imported_at
    }
    respondent {
        text release_id PK,FK
        uuid respondent_id PK
    }
    survey_response {
        text release_id PK,FK
        int record_no PK
        bigint batch_id FK
        uuid respondent_id FK
        text decision
        text degree_evidence
    }
    answer {
        text release_id PK,FK
        int record_no PK,FK
        smallint position PK,FK
        text status
        text raw_value
    }
```

The dotted link shows a conditional check in the answer trigger. Continuous numbers, blanks and refusals can lack a category. The other links use foreign keys. Each eligible response gets its own release-local UUID. The loader creates its UUID in the same transaction as the submission. A pending or excluded submission has no respondent ID. The database permits an unreferenced respondent during insertion, and verification checks for orphans after commit.

## Table grains and keys

| Table | One row represents | Integrity decision |
|---|---|---|
| source | One survey family | Stable Phase 1 letter key. |
| survey_release | One published version of its primary file | Unique source/version and SHA-256. Holds the URL, attribution, date, license, filename, evidence basis and expected size. |
| instrument | One questionnaire or question block in a release | The combination of release and block identifies it. EduMind's 18 stress questions have their own block. |
| question | One original column in a pinned file | The original position is unique within a release. Exact heading, semantic key, native scale, direction, field role and review notes stay together. |
| response_option | One recognized categorical answer to one question | Label is unique per question. Non-null native ranks are unique within a question. Recorded categories for fixed releases are not universal allowed ranges for future surveys. |
| import_batch | One committed import that added records to one release | Identifies the mode, replay boundary and actual ingestion time. Import time is separate from survey time. |
| respondent | One eligible survey participation | PostgreSQL assigns a random UUID. There is no person-level linkage between releases. |
| survey_response | One primary-file record and its decision | Composite key of release and one-based data row excluding header. References a batch and, if eligible, one respondent in the same release. |
| answer | One retained cell for one submission and one field | A composite primary key prevents duplicate answers. Both foreign keys carry release ID, preventing an answer from borrowing another survey's question. |

## Why these relationships matter

A source can publish several versions, and a version can contain several instruments. Question wording and response direction belong to the instrument. Storing those facts once avoids repeating the full prompt in every individual answer. A later survey can add questions without adding a column to every existing response.

The example A09 and C09 both have position 9. A09 means academic stress and C09 means current stress. A query that joins by position alone would mix them. Using release and position together preserves both meanings. The two sources use independent denominators.

The 193 Phase 2 mappings resolve to source-specific question metadata. For example, D62 becomes release D_v2, block academic, position 62. The first five items carry a reverse flag. Their agreement ranks retain their original order. Anbar's frequency labels have separate keys. No instrument total is computed.

The tables separate source evidence, participant scope, event lineage and question metadata. The current files contain no trustworthy shared student identifier. A second survey with the same answers creates a separate submission. A repeated load of the same file position creates no new submission.
