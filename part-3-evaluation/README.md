# Databricks Genie Agent, part three: evaluation

Notebooks, SQL and tables for part three of the Medium series on the Databricks Genie Agent.
It evaluates the Genie Agent from part two ("Insightful Genie for Assistant Analytics") with Genie benchmarks and MLflow.

Everything builds on the catalog `ct-san-yt-vid`, the schema `ai_assistant` and the Genie Agent from [part two](../part2-semantic-layer).
Replace the catalog with `workspace` (or any catalog you can write to), and `SPACE_ID` in the notebooks with your Genie Agent's ID from its URL.

Import the notebooks into Databricks (Workspace > Import) and run them on the serverless compute.

