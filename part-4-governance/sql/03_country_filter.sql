-- Run 02_country_on_fact_table.sql first. Without it, the second ALTER TABLE fails with
-- UNRESOLVED_COLUMN, because fct_conversation has no country column.
--
-- Free Edition: you can't create account groups there, so this function would hide every row from you.
-- Use the version with email addresses at the end of this file instead.
--
-- Otherwise create the account groups first, and add yourself and the rebuild job to assistant_all_countries.
CREATE OR REPLACE FUNCTION `ct-san-yt-vid`.ai_assistant.country_filter(row_country STRING)
RETURNS BOOLEAN
COMMENT 'Row filter: assistant_all_countries sees every country; each country group sees its own'
RETURN is_account_group_member('assistant_all_countries')
    OR (row_country = 'DE' AND is_account_group_member('assistant_country_de'))
    OR (row_country = 'FR' AND is_account_group_member('assistant_country_fr'));
    -- one line per country you manage

ALTER TABLE `ct-san-yt-vid`.ai_assistant.dim_user
  SET ROW FILTER `ct-san-yt-vid`.ai_assistant.country_filter ON (country);
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation
  SET ROW FILTER `ct-san-yt-vid`.ai_assistant.country_filter ON (country);

-- Free Edition version of the function. Replace both email addresses, then run the two ALTER TABLE statements above.
-- CREATE OR REPLACE FUNCTION `ct-san-yt-vid`.ai_assistant.country_filter(row_country STRING)
-- RETURNS BOOLEAN
-- COMMENT 'Row filter for a workspace without account groups'
-- RETURN session_user() = 'you@example.com'
--     OR (row_country = 'DE' AND session_user() = 'manager.de@example.com');
