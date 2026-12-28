-- Apply only to a fresh ClickHouse path. Each snapshot is built from one PostgreSQL snapshot.
CREATE DATABASE stress_dw;

CREATE TABLE stress_dw.dim_release
(
    release_id LowCardinality(String),
    source_id LowCardinality(String),
    title String,
    release_version UInt16,
    published Date,
    release_url String,
    citation String,
    license LowCardinality(String),
    primary_sha256 FixedString(64),
    degree_basis Enum8('individual'=1, 'publisher'=2, 'stage_only'=3, 'unknown'=4),
    original_rows UInt32
) ENGINE = MergeTree ORDER BY release_id;

-- Instrument attributes are repeated here to make the item version explicit at query time.
CREATE TABLE stress_dw.dim_question
(
    release_id LowCardinality(String),
    position UInt16,
    instrument_key LowCardinality(String),
    instrument_title String,
    meaning String,
    original_heading String,
    storage_hint LowCardinality(String),
    unit_or_scale String,
    reverse_key Nullable(UInt8),
    review_note String,
    CONSTRAINT known_direction CHECK reverse_key IS NULL OR reverse_key IN (0,1)
) ENGINE = MergeTree ORDER BY (release_id, position);

CREATE TABLE stress_dw.dim_option
(
    release_id LowCardinality(String),
    position UInt16,
    label String,
    native_rank Nullable(UInt8),
    CONSTRAINT nonempty_label CHECK length(label)>0,
    CONSTRAINT positive_rank CHECK native_rank IS NULL OR native_rank>0
) ENGINE = MergeTree ORDER BY (release_id, position, label);

-- Grain: one eligible source submission, with its release-local random key.
CREATE TABLE stress_dw.fact_submission
(
    release_id LowCardinality(String),
    submission_id UUID,
    batch_id UInt64
) ENGINE = MergeTree ORDER BY (release_id, submission_id);

-- Grain: one in-scope item on one eligible submission, including nonresponse.
CREATE TABLE stress_dw.fact_answer
(
    release_id LowCardinality(String),
    submission_id UUID,
    position UInt16,
    status Enum8('valid'=1, 'blank'=2, 'refused'=3),
    native_value Nullable(String),
    CONSTRAINT value_status CHECK (status='valid') = isNotNull(native_value),
    CONSTRAINT no_blank_value CHECK isNull(native_value) OR length(trimBoth(native_value))>0
) ENGINE = MergeTree ORDER BY (release_id, position, submission_id);

-- Grain: one committed source batch, summarized against the CURRENT retained ledger.
CREATE TABLE stress_dw.fact_import
(
    release_id LowCardinality(String),
    batch_id UInt64,
    imported_utc DateTime64(6,'UTC'),
    mode LowCardinality(String),
    through_record UInt32,
    retained UInt32,
    eligible UInt32,
    excluded UInt32,
    held_cells UInt32,
    CONSTRAINT decisions_reconcile CHECK retained=eligible+excluded,
    CONSTRAINT inside_file CHECK retained<=through_record
) ENGINE = MergeTree ORDER BY (release_id, batch_id);

-- Reconciliation by version. A left join keeps releases with no included answers visible.
CREATE VIEW stress_dw.v_coverage AS
SELECT d.release_id AS release_id, d.degree_basis, d.original_rows, b.retained,
       toInt64(d.original_rows)-toInt64(b.retained) AS outside_ledger,
       s.submissions, b.excluded, a.cells, a.valid_answers, a.blanks, a.refusals, b.held_cells
FROM stress_dw.dim_release AS d
LEFT JOIN (
    SELECT release_id,sum(retained) AS retained,sum(excluded) AS excluded,
           sum(held_cells) AS held_cells FROM stress_dw.fact_import GROUP BY release_id
) AS b ON b.release_id=d.release_id
LEFT JOIN (
    SELECT release_id,count() AS submissions FROM stress_dw.fact_submission GROUP BY release_id
) AS s ON s.release_id=d.release_id
LEFT JOIN (
    SELECT release_id,count() AS cells,countIf(status='valid') AS valid_answers,
           countIf(status='blank') AS blanks,countIf(status='refused') AS refusals
    FROM stress_dw.fact_answer GROUP BY release_id
) AS a ON a.release_id=d.release_id
SETTINGS join_use_nulls=0;

CREATE VIEW stress_dw.v_question_counts AS
SELECT q.release_id,q.position,q.instrument_key,q.meaning,q.unit_or_scale,
       a.submissions,a.valid_answers,a.blanks,a.refusals
FROM stress_dw.dim_question AS q
INNER JOIN (
    SELECT release_id,position,count() AS submissions,countIf(status='valid') AS valid_answers,
           countIf(status='blank') AS blanks,countIf(status='refused') AS refusals
    FROM stress_dw.fact_answer GROUP BY release_id,position
) AS a ON a.release_id=q.release_id AND a.position=q.position;

-- Preserve the native label and original rank. Only categories with valid answers appear.
CREATE VIEW stress_dw.v_native_distribution AS
SELECT x.release_id AS release_id,x.position AS position,q.meaning,x.native_value,o.native_rank,x.responses,
       q.valid_answers AS denominator
FROM (
    SELECT release_id,position,native_value,count() AS responses
    FROM stress_dw.fact_answer WHERE status='valid'
    GROUP BY release_id,position,native_value
) AS x
INNER JOIN stress_dw.v_question_counts AS q ON q.release_id=x.release_id AND q.position=x.position
LEFT JOIN stress_dw.dim_option AS o ON o.release_id=x.release_id AND o.position=x.position
                                  AND o.label=x.native_value;
