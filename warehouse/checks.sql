-- Nonzero results fail the snapshot. Never display individual answers.
SELECT 'duplicate release', count()-uniqExact(release_id) FROM stress_dw.dim_release
UNION ALL SELECT 'duplicate question',count()-uniqExact(release_id,position) FROM stress_dw.dim_question
UNION ALL SELECT 'duplicate option',count()-uniqExact(release_id,position,label) FROM stress_dw.dim_option
UNION ALL SELECT 'duplicate submission',count()-uniqExact(release_id,submission_id) FROM stress_dw.fact_submission
UNION ALL SELECT 'duplicate answer',count()-uniqExact(release_id,submission_id,position) FROM stress_dw.fact_answer
UNION ALL SELECT 'duplicate batch',count()-uniqExact(release_id,batch_id) FROM stress_dw.fact_import
UNION ALL SELECT 'unknown submission', count() FROM stress_dw.fact_answer LEFT ANTI JOIN stress_dw.fact_submission USING(release_id,submission_id)
UNION ALL SELECT 'unknown question', count() FROM stress_dw.fact_answer LEFT ANTI JOIN stress_dw.dim_question USING(release_id,position)
UNION ALL SELECT 'unknown option question', count() FROM stress_dw.dim_option LEFT ANTI JOIN stress_dw.dim_question USING(release_id,position)
UNION ALL SELECT 'unknown batch', count() FROM stress_dw.fact_submission LEFT ANTI JOIN stress_dw.fact_import USING(release_id,batch_id)
UNION ALL SELECT 'unknown release', count() FROM stress_dw.fact_import LEFT ANTI JOIN stress_dw.dim_release USING(release_id)
UNION ALL SELECT 'restricted fields', count() FROM stress_dw.dim_question
    WHERE (release_id='A_v2' AND position NOT BETWEEN 3 AND 9)
       OR (release_id='B_v1' AND position NOT BETWEEN 1 AND 16)
       OR (release_id='C_v1' AND position NOT BETWEEN 2 AND 31)
       OR (release_id='D_v2' AND NOT (position IN (1,2) OR position BETWEEN 4 AND 11 OR position BETWEEN 62 AND 79))
       OR release_id NOT IN ('A_v2','B_v1','C_v1','D_v2')
UNION ALL SELECT 'nonresponse value',count() FROM stress_dw.fact_answer WHERE (status='valid')!=isNotNull(native_value)
UNION ALL SELECT 'missing academic rank',count() FROM stress_dw.v_native_distribution
    WHERE release_id='D_v2' AND position BETWEEN 62 AND 79 AND (native_rank IS NULL OR native_rank NOT BETWEEN 1 AND 5)
UNION ALL SELECT 'incorrect denominator',count() FROM (
    SELECT release_id,position FROM stress_dw.v_native_distribution
    GROUP BY release_id,position HAVING sum(responses)!=max(denominator)
)
UNION ALL SELECT 'incorrect batch grain',count() FROM stress_dw.fact_import AS b
    LEFT JOIN (SELECT release_id,batch_id,count() AS n FROM stress_dw.fact_submission GROUP BY release_id,batch_id) AS s
    USING(release_id,batch_id) WHERE b.eligible!=coalesce(s.n,0)
UNION ALL SELECT 'incorrect submission width',count() FROM (
    SELECT s.release_id,s.submission_id,countIf(a.position>0) AS width
    FROM stress_dw.fact_submission s LEFT JOIN stress_dw.fact_answer a USING (release_id,submission_id)
    GROUP BY s.release_id,s.submission_id
) AS answers INNER JOIN (SELECT release_id,count() AS expected FROM stress_dw.dim_question GROUP BY release_id) AS items
  ON answers.release_id=items.release_id WHERE width!=expected
UNION ALL SELECT 'release reconciliation',count() FROM stress_dw.v_coverage
    WHERE retained!=submissions+excluded OR outside_ledger!=if(release_id='E_v2',603,0)
       OR cells!=valid_answers+blanks+refusals;
