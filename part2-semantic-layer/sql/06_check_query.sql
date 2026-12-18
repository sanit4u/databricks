SELECT
  channel,
  MEASURE(conversations)         AS conversations,
  MEASURE(resolution_rate)       AS resolution_rate,
  MEASURE(cost_per_conversation) AS cost_per_conversation_eur
FROM `ct-san-yt-vid`.ai_assistant.assistant_metrics
GROUP BY ALL
ORDER BY conversations DESC;
