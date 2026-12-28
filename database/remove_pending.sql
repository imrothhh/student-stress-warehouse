-- One-time amendment for the approved Anbar stage records. Run as owner.
\set ON_ERROR_STOP on
BEGIN;
SET LOCAL lock_timeout = '10s';
LOCK TABLE survey.survey_response, survey.answer IN SHARE ROW EXCLUSIVE MODE;
DO $$
DECLARE removed integer;
BEGIN
    IF current_database() <> 'stress_oltp'
       OR (SELECT count(*) FROM survey.survey_response WHERE decision='pending') <> 603
       OR (SELECT count(*) FROM survey.survey_response WHERE release_id='E_v2') <> 610
       OR (SELECT count(*) FROM survey.survey_response WHERE release_id='E_v2' AND decision='excluded') <> 7
       OR EXISTS (SELECT FROM survey.answer WHERE release_id='E_v2') THEN
        RAISE EXCEPTION 'Unexpected population. No deletion performed.';
    END IF;
    DELETE FROM survey.survey_response
    WHERE release_id='E_v2' AND decision='pending'
      AND degree_evidence ~ '^Stage [1-4]$' AND respondent_id IS NULL;
    GET DIAGNOSTICS removed = ROW_COUNT;
    IF removed <> 603 THEN
        RAISE EXCEPTION 'Candidate count changed. Rolling back.';
    END IF;
    RAISE NOTICE 'Deleted % pending Anbar ledger entries', removed;
END $$;
ALTER TABLE survey.survey_response DROP CONSTRAINT survey_response_decision_check,
    ADD CONSTRAINT survey_response_decision_check CHECK (decision IN ('eligible','excluded'));
CREATE OR REPLACE FUNCTION guard_response() RETURNS trigger LANGUAGE plpgsql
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
COMMIT;
