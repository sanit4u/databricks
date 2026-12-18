WITH monthly AS (
  SELECT
    conversation_month,
    MEASURE(conversations)         AS conversations,
    MEASURE(cost_per_conversation) AS cost_per_conversation_eur
  FROM `ct-san-yt-vid`.ai_assistant.assistant_metrics
  GROUP BY ALL
)
SELECT
  conversation_month,
  conversations,
  cost_per_conversation_eur,
  cost_per_conversation_eur - LAG(cost_per_conversation_eur) OVER (ORDER BY conversation_month) AS change_vs_prev_month_eur
FROM monthly
ORDER BY conversation_month;
