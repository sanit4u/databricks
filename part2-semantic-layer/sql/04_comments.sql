COMMENT ON TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation IS
  'One row per conversation between a user and the AI assistant. Use for conversation counts, resolution, handoffs, cost and latency. Includes internal test users: exclude them with is_internal_user = false unless the user asks about them.';

ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN is_resolved COMMENT
  'True if the assistant completed the user''s request without a handoff. Resolution rate = resolved conversations / all conversations. Not the same as a good user_rating.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN is_handed_off COMMENT
  'True if the conversation was passed to a human support agent.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN inference_cost_eur COMMENT
  'LLM inference cost of the conversation in EUR, from input and output tokens. This is the column for cost. Excludes hosting and staff costs.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN first_response_latency_ms COMMENT
  'Milliseconds until the assistant''s first answer. Report the 95th percentile, not the average.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN user_rating COMMENT
  'Optional rating from 1 to 5 the user gave after the conversation. NULL means not rated; never treat NULL as 0.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN language COMMENT
  'Language the user wrote or spoke in. Not the country: a user in Sweden can write in English.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN channel COMMENT
  'Where the conversation happened: web, mobile_app or voice.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN model_version COMMENT
  'Assistant model version that answered the conversation, for example v4.1.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN turns COMMENT
  'Number of user and assistant messages in the conversation. Count conversations, not turns.';

COMMENT ON TABLE `ct-san-yt-vid`.ai_assistant.dim_user IS
  'User accounts of the assistant. One row per user, without email or name. Join to fct_conversation on user_id.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.dim_user ALTER COLUMN country COMMENT
  'Country where the account is registered, as ISO code (DE, FR, IN ...). Use for questions by country or market.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.dim_user ALTER COLUMN plan COMMENT
  'Subscription plan of the user: Free, Pro or Enterprise.';
ALTER TABLE `ct-san-yt-vid`.ai_assistant.dim_user ALTER COLUMN is_internal_user COMMENT
  'True for employee and QA test accounts. Exclude them from all product KPIs.';
