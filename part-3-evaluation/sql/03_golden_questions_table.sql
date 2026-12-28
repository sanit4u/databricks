CREATE SCHEMA IF NOT EXISTS `ct-san-yt-vid`.ai_assistant_eval;

CREATE TABLE `ct-san-yt-vid`.ai_assistant_eval.golden_questions (
  question_id       STRING,  -- Q07-P3
  base_id           STRING,  -- Q07, shared by all phrasings of one question
  question          STRING,
  category          STRING,  -- the row in the coverage grid
  language          STRING,  -- en, de, es or fr
  expected_behavior STRING,  -- answer, clarify or refuse
  expected_sql      STRING,  -- NULL when Genie should not answer with data
  eval_note         STRING,  -- the judge's criteria for clarify and refuse
  source            STRING,  -- stakeholder, monitor or paraphrase
  owner             STRING,  -- who signs off the answer
  added_in          STRING,  -- version of the set, for example v3
  status            STRING,  -- active, needs_review or retired
  retired_in        STRING,  -- version in which it was retired
  supersedes        STRING,  -- question_id this one replaces
  core              BOOLEAN, -- part of the stable starter set
  assets            ARRAY<STRING>,  -- tables, views and measures the answer uses
  expected_hash     STRING,  -- hash of the expected result when it was verified
  last_verified     DATE
);
