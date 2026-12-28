--resolution rate in November 2026
SELECT MEASURE(resolution_rate) AS resolution_rate
FROM `ct-san-yt-vid`.ai_assistant.assistant_metrics
WHERE conversation_month = DATE'2026-11-01';

--country with the highest cost per conversation
SELECT country, MEASURE(cost_per_conversation) AS cost_per_conversation
FROM `ct-san-yt-vid`.ai_assistant.assistant_metrics
GROUP BY country
ORDER BY cost_per_conversation DESC
LIMIT 1;

--model versions
SELECT model_version,
       MEASURE(resolution_rate)       AS resolution_rate,
       MEASURE(cost_per_conversation) AS cost_per_conversation
FROM `ct-san-yt-vid`.ai_assistant.assistant_metrics
GROUP BY model_version
ORDER BY model_version;

--long voice conversations from Enterprise users, handed off
SELECT COUNT(*) AS handed_off_conversations
FROM `ct-san-yt-vid`.ai_assistant.fct_conversation f
JOIN `ct-san-yt-vid`.ai_assistant.dim_user u ON f.user_id = u.user_id
WHERE f.turns >= 6
  AND f.channel = 'voice'
  AND f.is_handed_off
  AND u.plan = 'Enterprise'
  AND NOT f.is_internal_user;

--CSAT in November 2026, rated conversations only
SELECT MEASURE(avg_rating) AS avg_rating
FROM `ct-san-yt-vid`.ai_assistant.assistant_metrics
WHERE conversation_month = DATE'2026-11-01';
