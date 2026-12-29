-- Replaces part two's 02_gold_tables.sql once the row filters are in place.
-- CREATE OR REPLACE keeps row filters and grants. DROP TABLE, which part two used, removes both.
-- Run it as an identity in assistant_all_countries: fct_conversation reads dim_user through its filter.
-- Afterwards run part two's 04_comments.sql again. Skip 03_keys.sql: a replaced table keeps its keys.
CREATE OR REPLACE TABLE `ct-san-yt-vid`.ai_assistant.dim_user AS
SELECT user_id, plan, country, signup_date, is_internal_user
FROM `ct-san-yt-vid`.ai_assistant.raw_users;

CREATE OR REPLACE TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation AS
SELECT
  c.conversation_id,
  c.user_id,
  CAST(c.started_at AS DATE)        AS conversation_date,
  c.channel,
  c.intent,
  c.language,
  c.model_version,
  c.turns,
  c.resolved                        AS is_resolved,
  c.handed_off                      AS is_handed_off,
  c.latency_ms                      AS first_response_latency_ms,
  c.rating                          AS user_rating,
  c.input_tokens + c.output_tokens  AS total_tokens,
  ROUND(c.input_tokens / 1000 * 0.0025 + c.output_tokens / 1000 * 0.01, 5) AS inference_cost_eur,
  u.is_internal_user,
  u.country
FROM `ct-san-yt-vid`.ai_assistant.raw_conversations c
JOIN `ct-san-yt-vid`.ai_assistant.dim_user u ON c.user_id = u.user_id;
