-- Run this once, BEFORE 03_country_filter.sql. The filter needs a country on every conversation.
-- If dim_user already has a row filter, remove it first. The MERGE reads dim_user through the filter,
-- so the conversations of hidden users would get no country:
-- ALTER TABLE `ct-san-yt-vid`.ai_assistant.dim_user DROP ROW FILTER;
-- Later rebuilds get the column from 05_rebuild_gold_tables.sql.
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation
  ADD COLUMN country STRING COMMENT 'Country where the account is registered, copied from dim_user for the row filter';

MERGE INTO `ct-san-yt-vid`.ai_assistant.fct_conversation f
USING `ct-san-yt-vid`.ai_assistant.dim_user u
ON f.user_id = u.user_id
WHEN MATCHED THEN UPDATE SET f.country = u.country;

-- Must return 0
SELECT COUNT(*) AS without_country
FROM `ct-san-yt-vid`.ai_assistant.fct_conversation
WHERE country IS NULL;
