SELECT
  model_version,
  MEASURE(conversations)   AS conversations,
  MEASURE(resolution_rate) AS resolution_rate,
  MEASURE(p95_latency_ms)  AS p95_latency_ms,
  MEASURE(avg_rating)      AS avg_rating
FROM `ct-san-yt-vid`.ai_assistant.assistant_metrics
WHERE conversation_date BETWEEN :start_date AND :end_date
GROUP BY ALL
ORDER BY model_version;
