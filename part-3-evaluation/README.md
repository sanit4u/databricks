# Databricks Genie Agent, part three: evaluation

Notebooks, SQL and tables for part three of the Medium series on the Databricks Genie Agent.
It evaluates the Genie Agent from part two ("Insightful Genie for Assistant Analytics") with Genie benchmarks and MLflow.

Everything builds on the catalog `ct-san-yt-vid`, the schema `ai_assistant` and the Genie Agent from [part two](../part2-semantic-layer).
Replace the catalog with `workspace` (or any catalog you can write to), and `SPACE_ID` in the notebooks with your Genie Agent's ID from its URL.

Import the notebooks into Databricks (Workspace > Import) and run them on serverless compute.

| File | What it does | Article step |
|---|---|---|
| `sql/01_golden_answers.sql` | The answer SQL for the first golden questions | Step 1 |
| `notebooks/add_benchmarks.py` | Writes the 17 golden questions into the agent's benchmarks | Step 2 |
| `notebooks/part3_hands_on.py` | Tests the score: three runs with 95% ranges, labels, a column comment fix, a clarification fix, slow answers. Sections G to I (row filters) belong to part four | Step 2 |
| `sql/02_country_comment.sql` | The column comment that tells Genie that *where* and *market* mean the account country | Step 2 |
| `sql/clarification_instruction.txt` | The stricter clarification instruction for KPIs without a period | Step 2 |
| `notebooks/step3_mlflow_evaluation.py` | Runs the 100 golden questions through MLflow and reports accuracy per category, hold-back recall and answer times | Step 3 |
| `notebooks/align_sql_rules_judge.py` | Labels the `sql_rules` verdicts as human feedback, aligns the judge with DSPy's SIMBA optimizer and compares agreement on held-out traces, before and after | Step 3 |
| `python/align_sql_rules_judge.py` | Aligns the `sql_rules` judge with human labels, using DSPy | Step 3 |
| `notebooks/golden_100.py` | Defines the 100-question set, hashes the answers, writes the `golden_questions` table and the agent's benchmarks, and analyses a run | Scaling |
| `sql/03_golden_questions_table.sql` | The `golden_questions` table | Scaling |
| `python/save_results_by_language.py` | Writes each MLflow run's results to `eval_results` | Scaling |
| `sql/04_scores_per_language.sql` | Accuracy, hold-back precision, recall and F1 per language, macro and micro F1, and the language gap | Scaling |
| `python/result_hash.py` | Marks golden questions whose expected result changed as `needs_review` | Scaling |
| `python/hold_back_and_row_f1_scorers.py` | Scorers for hold-back precision and recall and row-level F1 | Scaling |
| `sql/05_genie_feedback_audit.sql` | Genie feedback of the last 30 days from the audit log | Step 4 |
| `tables/*.md` | The tables from the article | |

Before you push the 100 questions with `golden_100`, cell 10 lists the agent's existing benchmarks and the ones it would remove.
Set `REPLACE_BENCHMARKS = True` only after checking that list, and set it back afterwards.
