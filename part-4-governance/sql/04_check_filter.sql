-- As a member of assistant_country_de only: one row, DE, and no NULL row.
SELECT country, MEASURE(conversations) AS conversations
FROM `ct-san-yt-vid`.ai_assistant.assistant_metrics
GROUP BY country;
