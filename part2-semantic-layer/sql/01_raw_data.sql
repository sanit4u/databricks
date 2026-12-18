CREATE CATALOG IF NOT EXISTS `ct-san-yt-vid`;
CREATE SCHEMA IF NOT EXISTS `ct-san-yt-vid`.ai_assistant;

CREATE OR REPLACE TABLE `ct-san-yt-vid`.ai_assistant.raw_users AS
SELECT
  id                                                                    AS user_id,
  concat('user', id, '@example.com')                                    AS email,
  concat('User ', id)                                                   AS full_name,
  element_at(array('Free', 'Pro', 'Enterprise'), pmod(hash(id, 1), 3) + 1) AS plan,
  element_at(array('DE', 'FR', 'IT', 'ES', 'NL', 'SE', 'PL', 'IN'),
             pmod(hash(id, 2), 8) + 1)                                  AS country,
  date_add(DATE'2024-01-01', pmod(hash(id, 3), 700))                   AS signup_date,
  pmod(hash(id, 4), 50) = 0                                             AS is_internal_user
FROM range(1, 20001) AS t(id);

CREATE OR REPLACE TABLE `ct-san-yt-vid`.ai_assistant.raw_conversations AS
WITH base AS (
  SELECT
    id,
    CAST(pmod(hash(id, 10), 20000) + 1 AS BIGINT) AS user_id,
    timestampadd(SECOND, pmod(hash(id, 11), 365 * 86400), TIMESTAMP'2025-12-01 00:00:00') AS started_at,
    element_at(array('account', 'billing', 'order_status', 'troubleshooting', 'product_info', 'small_talk'),
               pmod(hash(id, 12), 6) + 1) AS intent
  FROM range(1, 200001) AS t(id)
),
scored AS (
  SELECT
    *,
    pmod(hash(id, 18), 100) < CASE intent
                                WHEN 'troubleshooting' THEN 70
                                WHEN 'billing'         THEN 78
                                WHEN 'small_talk'      THEN 95
                                ELSE 88 END AS resolved
  FROM base
)
SELECT
  concat('c-', id)                             AS conversation_id,
  user_id,
  started_at,
  element_at(array('web', 'mobile_app', 'voice'), pmod(hash(id, 22), 3) + 1) AS channel,
  intent,
  concat('Hi, I am user', user_id, '@example.com and I need help with ', intent) AS first_message,
  element_at(array('de', 'en', 'fr', 'it', 'es'), pmod(hash(id, 13), 5) + 1) AS language,
  element_at(array('v3.2', 'v4.0', 'v4.1'), pmod(hash(id, 23), 3) + 1)      AS model_version,
  pmod(hash(id, 14), 8) + 1                    AS turns,
  400 + pmod(hash(id, 15), 2500)               AS input_tokens,
  50 + pmod(hash(id, 16), 600)                 AS output_tokens,
  600 + pmod(hash(id, 17), 2400)               AS latency_ms,
  resolved,
  NOT resolved AND pmod(hash(id, 19), 3) = 0   AS handed_off,
  CASE WHEN pmod(hash(id, 20), 4) = 0 THEN
    CASE WHEN resolved THEN 3 + pmod(hash(id, 21), 3) ELSE 1 + pmod(hash(id, 21), 3) END
  END                                          AS rating
FROM scored;
