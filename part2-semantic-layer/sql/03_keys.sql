ALTER TABLE `ct-san-yt-vid`.ai_assistant.dim_user ALTER COLUMN user_id SET NOT NULL;
ALTER TABLE `ct-san-yt-vid`.ai_assistant.dim_user ADD CONSTRAINT pk_user PRIMARY KEY (user_id);

ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ALTER COLUMN conversation_id SET NOT NULL;
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ADD CONSTRAINT pk_conversation PRIMARY KEY (conversation_id);
ALTER TABLE `ct-san-yt-vid`.ai_assistant.fct_conversation ADD CONSTRAINT fk_conversation_user
  FOREIGN KEY (user_id) REFERENCES `ct-san-yt-vid`.ai_assistant.dim_user;
