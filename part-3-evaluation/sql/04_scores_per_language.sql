CREATE OR REPLACE TEMP VIEW per_language AS
SELECT language,
       AVG(CASE result_match WHEN 'yes' THEN 1.0 WHEN 'no' THEN 0.0 END) AS accuracy,
       COUNT_IF(hold_back = 'TP') AS tp,
       COUNT_IF(hold_back = 'FP') AS fp,
       COUNT_IF(hold_back = 'FN') AS fn,
       try_divide(COUNT_IF(hold_back = 'TP'), COUNT_IF(hold_back IN ('TP', 'FP'))) AS hold_back_precision,
       try_divide(COUNT_IF(hold_back = 'TP'), COUNT_IF(hold_back IN ('TP', 'FN'))) AS hold_back_recall,
       try_divide(2 * COUNT_IF(hold_back = 'TP'),
                  2 * COUNT_IF(hold_back = 'TP') + COUNT_IF(hold_back IN ('FP', 'FN'))) AS hold_back_f1,
       AVG(row_f1) AS row_f1
FROM `ct-san-yt-vid`.ai_assistant_eval.eval_results
WHERE batch_id = '2026-12-22'
GROUP BY language;

SELECT * FROM per_language ORDER BY hold_back_f1;

SELECT AVG(hold_back_f1) AS macro_f1,
       try_divide(2 * SUM(tp), 2 * SUM(tp) + SUM(fp) + SUM(fn)) AS micro_f1
FROM per_language;

-- base questions that pass in English and fail in another language
SELECT r.base_id, r.language, g.question
FROM `ct-san-yt-vid`.ai_assistant_eval.eval_results r
JOIN `ct-san-yt-vid`.ai_assistant_eval.golden_questions g USING (question_id)
WHERE r.batch_id = '2026-12-22'
  AND r.language <> 'en'
  AND r.result_match = 'no'
  AND r.base_id IN (SELECT base_id
                    FROM `ct-san-yt-vid`.ai_assistant_eval.eval_results
                    WHERE batch_id = '2026-12-22' AND language = 'en'
                    GROUP BY base_id
                    HAVING bool_and(result_match = 'yes'));
