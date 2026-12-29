# Databricks Genie Agent, part four: governance

Notebook, SQL and tables for part four of the Medium series on the Databricks Genie Agent.
It limits what each user of the Genie Agent from part two ("Insightful Genie for Assistant Analytics") can see, and tests who the agent queries as.

Everything builds on the catalog `ct-san-yt-vid`, the schema `ai_assistant` and the Genie Agent from [part two](../part2-semantic-layer).
Replace the catalog with `workspace` (or any catalog you can write to), and `SPACE_ID` in the notebook with your Genie Agent's ID from its URL.

| File | What it does |
|---|---|
| `notebooks/part4_hands_on.py` | Shows the row filter leak and its fix, tests the filter, and checks who Genie queries as |
| `sql/01_grants.sql` | Grants business users the Gold tables and the metric view, and nothing on the raw tables |
| `sql/02_country_on_fact_table.sql` | Copies the country onto each conversation |
| `sql/03_country_filter.sql` | Creates the row filter and applies it to both Gold tables |
| `sql/04_check_filter.sql` | Checks the metric view as a country manager |
| `sql/05_rebuild_gold_tables.sql` | Rebuilds the Gold tables without losing the filter |
| `sql/06_who_asked.sql` | Lists the agent's queries and whose permissions they ran with |
| `tables/*.md` | The tables from the article |

Import the notebook into Databricks (Workspace > Import) and run it on serverless compute.
Sections D to F change what everyone sees until section I removes or resets the demo filters. the filters would create issue for benchmarks to run
