-- Run through the project database administrator. All actions are transaction-local.
BEGIN READ ONLY;
SET LOCAL ROLE stress_reader;
SELECT release_id, received, eligible, pending, excluded, cells FROM survey.coverage ORDER BY 1;
DO $$
DECLARE
    object_name text;
BEGIN
    FOR object_name IN
        SELECT table_name FROM information_schema.tables
        WHERE table_schema='survey' AND table_name<>'coverage'
    LOOP
        RAISE EXCEPTION 'Unexpected reviewer object: %', object_name;
    END LOOP;
    BEGIN
        PERFORM 1 FROM survey.answer LIMIT 1;
        RAISE EXCEPTION 'Raw answer access allowed';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'Raw answer access denied as expected';
    END;
    BEGIN
        PERFORM 1 FROM survey.eligible_answers LIMIT 1;
        RAISE EXCEPTION 'Individual answer access allowed';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'Individual answer access denied as expected';
    END;
END $$;
ROLLBACK;
