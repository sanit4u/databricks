# Databricks notebook source
# Step 3 of part three: evaluate the Genie Agent with MLflow, on the 100-question set.
#
# Reads the active questions from the golden_questions table that the golden_100 notebook
# wrote, sends each one to the agent "Insightful Genie for Assistant Analytics" through
# the Genie Conversation API, scores the answers and logs two runs to an MLflow experiment:
#   - answer_questions: the 84 questions Genie should answer with data
#   - holdback_questions: the 16 questions it should clarify, refuse or decline
#
# Run golden_100 sections 1 to 3 first, so the table holds version v2.
# Run this on serverless compute as an identity that can see all countries
# (after the row filter from part3_hands_on, a restricted user sees fewer rows).
# The 100 questions take about 25 to 40 minutes: Genie answers one at a time here.

# COMMAND ----------

%pip install -U "mlflow[genai]>=3.4" databricks-sdk
dbutils.library.restartPython()

# COMMAND ----------

import math
import os
import time
from decimal import Decimal

# mlflow.genai.evaluate calls predict_fn in parallel by default. The Genie Conversation
# API has a low rate limit, so the questions run one after another.
os.environ["MLFLOW_GENAI_EVAL_MAX_WORKERS"] = "1"

import mlflow
import pandas as pd
from databricks.sdk import WorkspaceClient
from mlflow.entities import Feedback
from mlflow.genai.scorers import ExpectationsGuidelines, Guidelines, scorer

SPACE_ID = "01f1f98265db19bda66ad2b80c05847f"
GQ = "`ct-san-yt-vid`.ai_assistant_eval.golden_questions"
SET_VERSION = "v2"

# Set to True for a quick check on the 28 core questions before the full run
CORE_ONLY = False

w = WorkspaceClient()
EXPERIMENT = f"/Users/{w.current_user.me().user_name}/genie_assistant_eval"
mlflow.set_experiment(EXPERIMENT)

# COMMAND ----------

# MAGIC %md ## 1. Load the question set
# MAGIC Every phrasing of a base question shares the same answer SQL, or the same criteria
# MAGIC for the questions Genie should not answer with data.

# COMMAND ----------

golden = spark.sql(f"""
SELECT question_id, base_id, question, category, expected_behavior, expected_sql, eval_note, core
FROM {GQ}
WHERE status = 'active'
ORDER BY question_id""").toPandas()

if CORE_ONLY:
    golden = golden[golden.core]

assert len(golden) == (28 if CORE_ONLY else 100), f"{len(golden)} active questions, check golden_100"

def record(r):
    expectations = {"base_id": r.base_id, "category": r.category}
    if r.expected_behavior == "answer":
        expectations["expected_sql"] = r.expected_sql
    else:
        expectations["guidelines"] = [r.eval_note]
    return {"inputs": {"question": r.question}, "expectations": expectations}

answer_questions = [record(r) for r in golden[golden.expected_behavior == "answer"].itertuples()]
holdback_questions = [record(r) for r in golden[golden.expected_behavior != "answer"].itertuples()]

print(f"{len(answer_questions)} questions to answer with data, "
      f"{len(holdback_questions)} to clarify, refuse or decline")
display(golden.groupby(["category", "expected_behavior"]).size().rename("questions").reset_index())

# COMMAND ----------

# MAGIC %md ## 2. Ask Genie
# MAGIC One question per new conversation, with a pause between questions and a retry when
# MAGIC the API says the rate limit is reached.

# COMMAND ----------

PAUSE_S = 5

def ask_genie(question: str) -> dict:
    for attempt in range(4):
        try:
            msg = w.genie.start_conversation_and_wait(SPACE_ID, question)
            break
        except Exception as e:
            if attempt == 3 or not any(s in str(e) for s in ("429", "RESOURCE_EXHAUSTED", "rate")):
                raise
            time.sleep(30 * (attempt + 1))
    attachments = msg.attachments or []
    sql = next((a.query.query for a in attachments if a.query), None)
    text = " ".join(a.text.content for a in attachments if a.text and a.text.content)
    time.sleep(PAUSE_S)
    return {"sql": sql, "text": text}

# Try one question before the full run
print(ask_genie("What was the resolution rate in November 2026?"))

# COMMAND ----------

# MAGIC %md ## 3. Scorers
# MAGIC - result_matches runs Genie's SQL and the expected SQL and compares the results. Column
# MAGIC   names, column order, row order and rounding don't matter; extra columns are fine. It is
# MAGIC   plain code, so it needs no LLM call and gives the same verdict every time.
# MAGIC - sql_rules is an LLM judge for the team's rules on every KPI query.
# MAGIC - ExpectationsGuidelines is an LLM judge that applies each hold-back question's criteria.

# COMMAND ----------

def normalize(v):
    if isinstance(v, bool) or v is None:
        return str(v)
    if isinstance(v, (int, float, Decimal)):
        return f"{float(v):.4f}"
    return str(v)

def columns(rows):
    return [sorted(normalize(v) for v in col) for col in zip(*rows)]

@scorer
def result_matches(outputs, expectations) -> Feedback:
    if not outputs.get("sql"):
        return Feedback(value="no", rationale="Genie returned no SQL")
    try:
        genie_rows = spark.sql(outputs["sql"]).collect()
    except Exception as e:
        return Feedback(value="no", rationale=f"Genie's SQL failed: {str(e)[:200]}")
    expected_rows = spark.sql(expectations["expected_sql"]).collect()
    if len(genie_rows) != len(expected_rows):
        return Feedback(value="no",
                        rationale=f"{len(genie_rows)} rows, expected {len(expected_rows)}")
    genie_cols = columns(genie_rows)
    missing = [c for c in columns(expected_rows) if c not in genie_cols]
    return Feedback(value="no" if missing else "yes",
                    rationale=f"{len(missing)} expected columns not found")

sql_rules = Guidelines(name="sql_rules", guidelines=[
    "KPI questions are answered from the assistant_metrics metric view with MEASURE().",
    "Cost is never calculated from token counts.",
    "Country questions group by country, not by language.",
])

# COMMAND ----------

# MAGIC %md ## 4. Run the evaluation
# MAGIC Two runs in the experiment, tagged with the set version, so later runs on the same set
# MAGIC can be compared question by question.

# COMMAND ----------

tag = "core" if CORE_ONLY else "full"

with mlflow.start_run(run_name=f"answer_questions_{SET_VERSION}_{tag}") as answer_run:
    mlflow.set_tags({"golden_set": SET_VERSION, "subset": tag})
    answer_result = mlflow.genai.evaluate(data=answer_questions, predict_fn=ask_genie,
                                          scorers=[result_matches, sql_rules])

with mlflow.start_run(run_name=f"holdback_questions_{SET_VERSION}_{tag}") as holdback_run:
    mlflow.set_tags({"golden_set": SET_VERSION, "subset": tag})
    holdback_result = mlflow.genai.evaluate(data=holdback_questions, predict_fn=ask_genie,
                                            scorers=[ExpectationsGuidelines()])

print("Answer questions:", answer_result.metrics)
print("Hold-back questions:", holdback_result.metrics)

# COMMAND ----------

# MAGIC %md ## 5. Results per question, per category and per base question
# MAGIC An answer question passes when result_matches says yes. A hold-back question passes when
# MAGIC its criteria judge says yes. sql_rules is reported on its own: a correct result can still
# MAGIC break a team rule.

# COMMAND ----------

def wilson(correct, total, z=1.96):
    if total == 0:
        return (0, 0)
    p = correct / total
    d = 1 + z * z / total
    c = (p + z * z / (2 * total)) / d
    h = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / d
    return (round(100 * (c - h)), round(100 * (c + h)))

def question_of(request):
    return request.get("question") if isinstance(request, dict) else str(request)

def per_question(result, verdict_col):
    df = result.result_df.copy()
    df["question"] = df.request.map(question_of)
    df["good"] = df[verdict_col].astype(str).str.lower() == "yes"
    keep = ["question", "good", verdict_col] + [c for c in df.columns
                                                 if c.endswith("/rationale") or c == "sql_rules/value"]
    return df[keep]

res = pd.concat([per_question(answer_result, "result_matches/value"),
                 per_question(holdback_result, "expectations_guidelines/value")])
res = res.merge(golden, on="question", how="inner")

good, total = int(res.good.sum()), len(res)
print(f"Overall: {good}/{total} = {100 * good / total:.0f}%, 95% range {wilson(good, total)}")

ans = res[res.expected_behavior == "answer"]
hold = res[res.expected_behavior != "answer"]
print(f"Answer questions: {int(ans.good.sum())}/{len(ans)}")
print(f"Hold-back recall (clarify, refuse, decline): {int(hold.good.sum())}/{len(hold)}")
if "sql_rules/value" in ans.columns:
    rules_ok = (ans["sql_rules/value"].astype(str).str.lower() == "yes")
    print(f"Answer questions that follow the SQL rules: {int(rules_ok.sum())}/{len(ans)}")

def table(by):
    t = res.groupby(by).agg(correct=("good", "sum"), questions=("good", "size")).reset_index()
    t["accuracy %"] = (100 * t.correct / t.questions).round()
    t["95% range %"] = [f"{lo}-{hi}" for lo, hi in (wilson(c, n) for c, n in zip(t.correct, t.questions))]
    return t

display(table("category"))

by_base = res.groupby("base_id").good.all()
print(f"Base questions passed in every phrasing: {int(by_base.sum())}/{len(by_base)}")

# Fails in some phrasings but not others: the wording, not the term, is the problem
mixed = res.groupby("base_id").good.agg(["sum", "size"])
mixed = mixed[(mixed["sum"] > 0) & (mixed["sum"] < mixed["size"])]
display(res[res.base_id.isin(mixed.index) & ~res.good][["base_id", "question"]])

# Every failed question with the scorer's reason
reason_cols = [c for c in res.columns if c.endswith("/rationale")]
display(res[~res.good][["base_id", "category", "question"] + reason_cols])

# COMMAND ----------

# MAGIC %md ## 6. Answer times
# MAGIC Each question is one trace. Its duration is the time Genie took to answer, plus the pause.

# COMMAND ----------

traces = pd.concat([mlflow.search_traces(run_id=answer_run.info.run_id),
                    mlflow.search_traces(run_id=holdback_run.info.run_id)])
traces["question"] = traces.request.map(question_of)
traces["seconds"] = traces.execution_duration / 1000 - PAUSE_S

print(f"Median answer time: {traces.seconds.median():.1f} s, "
      f"slowest: {traces.seconds.max():.1f} s, 90th percentile: {traces.seconds.quantile(0.9):.1f} s")
display(traces.sort_values("seconds", ascending=False)[["question", "seconds"]].head(5))
