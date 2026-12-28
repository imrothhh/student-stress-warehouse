-- ClickHouse Local, read-only. The runner consumes aggregate results in memory.
-- The four result sets share a discriminator. No submission key leaves SQL.
SELECT 'item' AS kind,release_id,position,meaning AS label,native_value AS response,
       responses AS n,denominator AS valid
FROM stress_dw.v_native_distribution
WHERE (release_id='A_v2' AND position IN (3,4,5,6,8,9))
   OR (release_id='B_v1' AND position IN (3,7,8,13,14))
   OR (release_id='C_v1' AND position IN (7,8,9,12,15,17,19,24))
   OR (release_id='D_v2' AND (position IN (4,5,8,10) OR position BETWEEN 62 AND 79))
ORDER BY release_id,position,response;

-- One result per source, exposure level and native outcome category.
-- A09 and C09 have different prompts. D78 is an individual agreement item.
WITH pairs AS (
  SELECT x.release_id AS release_id,x.position AS position,
         x.native_value AS category,y.native_value AS rating
  FROM stress_dw.fact_answer AS x
  INNER JOIN stress_dw.fact_answer AS y
    ON x.release_id=y.release_id AND x.submission_id=y.submission_id
  WHERE x.status='valid' AND y.status='valid' AND
    ((x.release_id='A_v2' AND x.position IN (3,4,5,6,8) AND y.position=9)
      OR (x.release_id='C_v1' AND x.position IN (7,8,12,15,17,19,24) AND y.position=9)
      OR (x.release_id='D_v2' AND x.position=5 AND y.position=78))
)
SELECT 'pair' AS kind,release_id,position,category,rating,count() AS n,
       sum(count()) OVER (PARTITION BY release_id,position,category) AS group_n
FROM pairs GROUP BY release_id,position,category,rating
ORDER BY release_id,position,category,rating;

-- Quality checks and native instrument metadata. No held metrics are queried.
SELECT 'quality' AS kind,release_id,position,meaning,unit_or_scale,valid_answers,submissions
FROM stress_dw.v_question_counts
ORDER BY release_id,position;

SELECT 'wording' AS kind,release_id,position,original_heading,instrument_key,
       ifNull(reverse_key,0),isNotNull(reverse_key)
FROM stress_dw.dim_question WHERE ((release_id='A_v2' AND position IN (3,4,5,6,8,9)) OR (release_id='B_v1' AND position IN (3,7,8,13,14)) OR (release_id='C_v1' AND position IN (7,8,9,12,15,17,19,24)) OR (release_id='D_v2' AND (position IN (4,5,8,10) OR position BETWEEN 62 AND 79)))
ORDER BY release_id,position;
