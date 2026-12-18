SELECT
  intent,
  MEASURE(conversations)   AS conversations,
  MEASURE(resolution_rate) AS resolution_rate,
  MEASURE(handoff_rate)    AS handoff_rate
FROM `ct-san-yt-vid`.ai_assistant.assistant_metrics
GROUP BY ALL
ORDER BY resolution_rate;
