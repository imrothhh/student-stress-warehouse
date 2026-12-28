-- Run once in a fresh project database. The installer wraps this file in a transaction.
CREATE SCHEMA survey;
REVOKE ALL ON SCHEMA survey FROM PUBLIC;
SET LOCAL search_path = survey, pg_catalog;

CREATE TABLE source (
    source_id text PRIMARY KEY CHECK (source_id ~ '^[A-Z]$'),
    title text NOT NULL CHECK (btrim(title) <> '')
);

CREATE TABLE survey_release (
    release_id text PRIMARY KEY,
    source_id text NOT NULL REFERENCES source,
    version integer NOT NULL CHECK (version > 0),
    citation text NOT NULL,
    release_url text NOT NULL CHECK (release_url LIKE 'https://%'),
    license text NOT NULL,
    published date NOT NULL,
    primary_file text NOT NULL,
    sha256 text UNIQUE NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    input_rows integer NOT NULL CHECK (input_rows > 0),
    evidence text NOT NULL CHECK (evidence IN ('individual','publisher','stage_only','unknown')),
    UNIQUE (source_id,version),
    CHECK (release_id = source_id || '_v' || version)
);

CREATE TABLE instrument (
    release_id text REFERENCES survey_release,
    instrument_key text,
    title text NOT NULL,
    PRIMARY KEY (release_id,instrument_key)
);

CREATE TABLE question (
    release_id text,
    position smallint CHECK (position > 0),
    instrument_key text NOT NULL,
    heading text NOT NULL CHECK (btrim(heading) <> ''),
    meaning text NOT NULL,
    role_name text NOT NULL,
    storage_hint text NOT NULL CHECK (storage_hint IN ('text','integer','decimal')),
    unit_or_scale text NOT NULL,
    reverse_key boolean,
    disposition text NOT NULL CHECK (disposition IN
        ('answer','eligibility','provenance','archive','pending','supplied_metric')),
    review_note text NOT NULL,
    PRIMARY KEY (release_id,position),
    UNIQUE (release_id,meaning),
    FOREIGN KEY (release_id,instrument_key) REFERENCES instrument
);

-- One allowed native label per categorical question. Rank is the original
-- questionnaire order, never a reversed or harmonized score.
CREATE TABLE response_option (
    release_id text,
    position smallint,
    label text CHECK (btrim(label) <> ''),
    native_rank smallint CHECK (native_rank > 0),
    PRIMARY KEY (release_id,position,label),
    UNIQUE (release_id,position,native_rank),
    FOREIGN KEY (release_id,position) REFERENCES question
);

CREATE TABLE import_batch (
    batch_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    release_id text NOT NULL REFERENCES survey_release,
    mode text NOT NULL CHECK (mode IN ('historical','prefix_replay')),
    imported_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    through_record integer NOT NULL CHECK (through_record > 0),
    UNIQUE (release_id,batch_id)
);

-- The identifier is local to this particular release and survey submission.
CREATE TABLE respondent (
    release_id text REFERENCES survey_release,
    respondent_id uuid DEFAULT gen_random_uuid(),
    PRIMARY KEY (release_id,respondent_id)
);

CREATE TABLE survey_response (
    release_id text,
    record_no integer CHECK (record_no > 0),
    batch_id bigint NOT NULL,
    decision text NOT NULL CHECK (decision IN ('eligible','excluded')),
    degree_evidence text,
    respondent_id uuid,
    PRIMARY KEY (release_id,record_no),
    UNIQUE (release_id,respondent_id),
    FOREIGN KEY (release_id,batch_id) REFERENCES import_batch(release_id,batch_id),
    FOREIGN KEY (release_id,respondent_id) REFERENCES respondent,
    CHECK ((decision='eligible') = (respondent_id IS NOT NULL))
);

CREATE TABLE answer (
    release_id text,
    record_no integer,
    position smallint,
    status text NOT NULL CHECK (status IN ('valid','blank','refused')),
    raw_value text NOT NULL,
    PRIMARY KEY (release_id,record_no,position),
    FOREIGN KEY (release_id,record_no) REFERENCES survey_response,
    FOREIGN KEY (release_id,position) REFERENCES question,
    CHECK ((status='blank') = (btrim(raw_value)='')),
    CHECK ((status='refused') = (lower(btrim(raw_value))='prefer not to say'))
);
CREATE INDEX answer_question_idx ON answer(release_id,position);
CREATE INDEX response_batch_idx ON survey_response(release_id,batch_id);

CREATE FUNCTION guard_response() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, survey AS $$
DECLARE
    basis text;
    size_limit integer;
    expected text;
BEGIN
    SELECT evidence, least(input_rows,through_record) INTO STRICT basis,size_limit
    FROM survey_release JOIN import_batch USING (release_id)
    WHERE release_id=NEW.release_id AND batch_id=NEW.batch_id;
    IF NEW.record_no > size_limit THEN
        RAISE EXCEPTION 'Record outside the approved release window' USING ERRCODE='23514';
    END IF;
    expected := CASE
        WHEN basis='publisher' AND NEW.degree_evidence IS NULL THEN 'eligible'
        WHEN basis='unknown' AND NEW.degree_evidence IS NULL THEN 'excluded'
        WHEN basis='individual' AND lower(NEW.degree_evidence)='undergraduate' THEN 'eligible'
        WHEN basis='individual' AND lower(NEW.degree_evidence) IN ('postgraduate','post-graduate','high school') THEN 'excluded'
        WHEN basis='stage_only' AND NEW.degree_evidence IN ('Master student','PhD student') THEN 'excluded'
    END;
    IF NEW.decision IS DISTINCT FROM expected THEN
        RAISE EXCEPTION 'Unapproved degree classification' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER eligibility_guard BEFORE INSERT OR UPDATE ON survey_response
FOR EACH ROW EXECUTE FUNCTION guard_response();

CREATE FUNCTION guard_answer() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, survey AS $$
DECLARE
    hint text;
    token text := btrim(NEW.raw_value);
BEGIN
    SELECT q.storage_hint INTO hint FROM question q JOIN survey_response r USING (release_id)
    WHERE q.release_id=NEW.release_id AND q.position=NEW.position AND r.record_no=NEW.record_no
      AND r.decision='eligible' AND q.disposition IN ('answer','supplied_metric');
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Ineligible submission or restricted question' USING ERRCODE='23514';
    END IF;
    IF NEW.status='valid' THEN
        IF (hint='integer' AND token !~ '^-?[0-9]+$')
           OR (hint='decimal' AND token !~ '^-?[0-9]+([.][0-9]+)?$')
           OR (EXISTS (SELECT FROM response_option WHERE release_id=NEW.release_id AND position=NEW.position)
               AND NOT EXISTS (SELECT FROM response_option WHERE release_id=NEW.release_id
                               AND position=NEW.position AND label=token)) THEN
            RAISE EXCEPTION 'Value outside native response domain' USING ERRCODE='23514';
        END IF;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER answer_guard BEFORE INSERT OR UPDATE ON answer
FOR EACH ROW EXECUTE FUNCTION guard_answer();

-- The only grant to the reviewer is this reconciliation view. Aggregate before joining.
CREATE VIEW coverage AS
WITH counts AS (
    SELECT release_id,count(*) AS received,
           count(*) FILTER (WHERE decision='eligible') AS eligible,
           count(*) FILTER (WHERE decision='pending') AS pending,
           count(*) FILTER (WHERE decision='excluded') AS excluded
    FROM survey_response GROUP BY release_id
), totals AS (
    SELECT release_id,count(*) AS cells,
           count(*) FILTER (WHERE status='blank') AS blanks,
           count(*) FILTER (WHERE status='refused') AS refusals,
           count(*) FILTER (WHERE disposition='supplied_metric') AS held_metrics
    FROM answer JOIN question USING (release_id,position) GROUP BY release_id
)
SELECT release_id,evidence,input_rows,coalesce(received,0) AS received,
       coalesce(eligible,0) AS eligible,coalesce(pending,0) AS pending,coalesce(excluded,0) AS excluded,
       coalesce(cells,0) AS cells,coalesce(blanks,0) AS blanks,
       coalesce(refusals,0) AS refusals,coalesce(held_metrics,0) AS held_metrics
FROM survey_release LEFT JOIN counts USING (release_id) LEFT JOIN totals USING (release_id);

-- Only eligible, in-scope cells. JSON and dashboards are outside this operational layer.
CREATE VIEW eligible_answers AS
SELECT a.release_id,r.evidence,a.record_no,q.instrument_key,q.position,q.meaning,
       a.status, CASE WHEN a.status='valid' THEN btrim(a.raw_value) END AS native_value,
       o.native_rank, q.reverse_key
FROM answer a JOIN question q USING (release_id,position)
JOIN survey_release r USING (release_id)
LEFT JOIN response_option o ON o.release_id=a.release_id AND o.position=a.position AND o.label=btrim(a.raw_value)
WHERE q.disposition='answer';

REVOKE ALL ON ALL TABLES IN SCHEMA survey FROM PUBLIC;
GRANT USAGE ON SCHEMA survey TO stress_reader, stress_ingest;
GRANT SELECT ON coverage TO stress_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA survey TO stress_ingest;
GRANT INSERT ON import_batch,respondent,survey_response,answer TO stress_ingest;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA survey TO stress_ingest;

