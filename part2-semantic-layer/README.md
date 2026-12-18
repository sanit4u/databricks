# Databricks Genie Agent, part two: building the semantic layer

SQL and tables for part two of the Medium series on the Databricks Genie Agent.
The example is a fictional conversational AI assistant, built on Databricks Free Edition.

Run the files in `sql/` in order in a Databricks SQL editor on a serverless SQL warehouse.
They use the catalog `ct-san-yt-vid`; replace it with `workspace` (or any catalog you can write to) if needed.

| File | What it does |
|---|---|
| `sql/01_raw_data.sql` | Creates the schema and generates the raw tables (20,000 users, 200,000 conversations) |
| `sql/02_gold_tables.sql` | Builds the Gold tables `dim_user` and `fct_conversation` |
| `sql/03_keys.sql` | Declares primary and foreign keys |
| `sql/04_comments.sql` | Adds table and column comments |
| `sql/05_metric_view.sql` | Creates the `assistant_metrics` metric view |
| `sql/06_check_query.sql` | Checks the metric view |
| `sql/07`–`09_*.sql` | Example SQL queries for the Genie Agent |
| `sql/genie_instructions.txt` | Text instructions for the Genie Agent |
| `sql/10_certify.sql` | Certifies the Gold tables |
| `tables/*.md` | The tables from the article |
