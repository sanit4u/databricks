-- Business users get the Gold tables and the metric view by name, and nothing on the raw tables.
GRANT USE CATALOG ON CATALOG `ct-san-yt-vid` TO `assistant_analysts`;
GRANT USE SCHEMA ON SCHEMA `ct-san-yt-vid`.ai_assistant TO `assistant_analysts`;
GRANT SELECT ON TABLE `ct-san-yt-vid`.ai_assistant.dim_user TO `assistant_analysts`;
GRANT SELECT ON TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation TO `assistant_analysts`;
GRANT SELECT ON TABLE `ct-san-yt-vid`.ai_assistant.assistant_metrics TO `assistant_analysts`;
