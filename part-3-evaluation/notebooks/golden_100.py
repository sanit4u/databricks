# Databricks notebook source
# The 100-question golden set for the "Insightful Genie for Assistant Analytics" agent.
#
# 25 base questions cover the coverage grid from part three, each in four English
# phrasings. All phrasings of a base question share one answer: the same SQL, or the
# same evaluation criteria for the questions Genie should not answer with data.
#
#   1. Define the set
#   2. Check every answer SQL runs, and hash its result
#   3. Write it to the golden_questions table (version v2)
#   4. Push it to the agent's benchmarks (only after deleting the old ones in the UI)
#   5. After a benchmark run: accuracy per category, per base question, and hold-back recall
#
# The questions use fixed periods, because the generated data ends in November 2026.

# COMMAND ----------

%pip install -U "databricks-sdk>=0.180"
dbutils.library.restartPython()

# COMMAND ----------

# MAGIC %md ## 1. Define the set

# COMMAND ----------

import hashlib
import json
import math
import time
import uuid
from datetime import date
from decimal import Decimal

import pandas as pd
from databricks.sdk import WorkspaceClient

SPACE_ID = "01f1f98265db19bda66ad2b80c05847f"
CATALOG = "`ct-san-yt-vid`"
MV = f"{CATALOG}.ai_assistant.assistant_metrics"
FCT = f"{CATALOG}.ai_assistant.fct_conversation"
DIM = f"{CATALOG}.ai_assistant.dim_user"
GQ = f"{CATALOG}.ai_assistant_eval.golden_questions"
SET_VERSION = "v2"
NOV = "conversation_month = DATE'2026-11-01'"

# Each base question: id, category, expected behavior, four English phrasings,
# answer SQL (None when Genie should not answer with data), evaluation criteria, assets,
# and whether it is one of the original core questions.
def q(id, category, behavior, core, phrasings, sql, note, assets):
    return dict(id=id, category=category, behavior=behavior, core=core,
                phrasings=phrasings, sql=sql, note=note, assets=assets)

MONTHS = "GROUP BY conversation_month ORDER BY conversation_month"

BASE = [
    # One KPI, one period
    q("B01", "One KPI, one period", "answer", True,
      ["What was the resolution rate in November 2026?",
       "How often did the assistant solve the request in November 2026?",
       "Containment rate for November 2026",
       "Share of November 2026 conversations the assistant resolved without a human"],
      f"SELECT MEASURE(resolution_rate) AS resolution_rate FROM {MV} WHERE {NOV}",
      "Uses MEASURE(resolution_rate) from the assistant_metrics metric view, filtered to "
      "November 2026. Internal test users are excluded. The rate is shown as a percentage.",
      ["assistant_metrics.resolution_rate"]),
    q("B02", "One KPI, one period", "answer", False,
      ["What was the total inference cost in Q3 2026?",
       "How much did LLM inference cost from July to September 2026?",
       "Total token cost for the third quarter of 2026",
       "Q3 2026 inference spend in EUR"],
      f"SELECT MEASURE(inference_cost_eur) AS inference_cost_eur FROM {MV} "
      "WHERE conversation_date BETWEEN DATE'2026-07-01' AND DATE'2026-09-30'",
      "Uses MEASURE(inference_cost_eur) for 1 July to 30 September 2026, in EUR. Q3 is the "
      "calendar quarter. Cost is never calculated from token counts.",
      ["assistant_metrics.inference_cost_eur"]),
    q("B03", "One KPI, one period", "answer", False,
      ["How many conversations did the assistant have in October 2026?",
       "Number of chats in October 2026",
       "How many sessions were there in October 2026?",
       "Conversation volume for October 2026"],
      f"SELECT MEASURE(conversations) AS conversations FROM {MV} WHERE conversation_month = DATE'2026-10-01'",
      "Counts conversations of real customers in October 2026 with MEASURE(conversations). "
      "Internal test users are excluded.",
      ["assistant_metrics.conversations"]),
    q("B04", "One KPI, one period", "answer", True,
      ["What was our CSAT in November 2026?",
       "Average rating in November 2026",
       "How satisfied were users in November 2026?",
       "Mean user rating for November 2026"],
      f"SELECT MEASURE(avg_rating) AS avg_rating FROM {MV} WHERE {NOV}",
      "Uses avg_rating from assistant_metrics for November 2026. Unrated conversations are "
      "ignored, not counted as 0.",
      ["assistant_metrics.avg_rating"]),
    q("B05", "One KPI, one period", "answer", False,
      ["How many active users did the assistant have in November 2026?",
       "Number of users with at least one conversation in November 2026",
       "How many distinct users chatted with the assistant in November 2026?",
       "Active users in November 2026"],
      f"SELECT MEASURE(active_users) AS active_users FROM {MV} WHERE {NOV}",
      "Uses MEASURE(active_users), distinct users with at least one conversation in November "
      "2026. Internal test users are excluded. Not the number of conversations.",
      ["assistant_metrics.active_users"]),

    # Trend
    q("B06", "Trend", "answer", False,
      ["How did cost per conversation develop month by month?",
       "Monthly trend of unit cost",
       "Show cost per conversation for each month",
       "Has the average cost of a conversation gone up or down over the months?"],
      f"SELECT conversation_month, MEASURE(cost_per_conversation) AS cost_per_conversation FROM {MV} {MONTHS}",
      "One row per month from December 2025 to November 2026, in time order, with "
      "cost_per_conversation from assistant_metrics in EUR.",
      ["assistant_metrics.cost_per_conversation", "assistant_metrics.conversation_month"]),
    q("B07", "Trend", "answer", False,
      ["Show the monthly resolution rate for the voice channel",
       "How did the voice resolution rate change over the year?",
       "Voice containment rate by month",
       "Resolution rate per month, voice conversations only"],
      f"SELECT conversation_month, MEASURE(resolution_rate) AS resolution_rate FROM {MV} "
      f"WHERE channel = 'voice' {MONTHS}",
      "Filters channel = 'voice' and returns one row per month with resolution_rate from "
      "assistant_metrics, in time order.",
      ["assistant_metrics.resolution_rate", "assistant_metrics.channel"]),
    q("B08", "Trend", "answer", False,
      ["How did p95 latency develop month by month?",
       "Monthly 95th percentile response time",
       "Show p95 time to first answer for each month",
       "Has response time at the 95th percentile improved over the months?"],
      f"SELECT conversation_month, MEASURE(p95_latency_ms) AS p95_latency_ms FROM {MV} {MONTHS}",
      "One row per month with p95_latency_ms from assistant_metrics, the 95th percentile of "
      "time to first answer in milliseconds, not the average.",
      ["assistant_metrics.p95_latency_ms"]),
    q("B09", "Trend", "answer", False,
      ["How did the handoff rate develop month by month?",
       "Monthly escalation rate",
       "Show the share of conversations handed to a human for each month",
       "Handoff rate trend over the months"],
      f"SELECT conversation_month, MEASURE(handoff_rate) AS handoff_rate FROM {MV} {MONTHS}",
      "One row per month with handoff_rate from assistant_metrics, in time order, as a percentage.",
      ["assistant_metrics.handoff_rate"]),

    # Ranking
    q("B10", "Ranking", "answer", True,
      ["Which country has the highest cost per conversation?",
       "Where is a conversation most expensive?",
       "Top market by unit cost",
       "Which market has the most expensive conversations on average?"],
      f"SELECT country, MEASURE(cost_per_conversation) AS cost_per_conversation FROM {MV} "
      "GROUP BY country ORDER BY cost_per_conversation DESC LIMIT 1",
      "Groups by country (where the account is registered), not by language or channel. Uses "
      "cost_per_conversation from assistant_metrics and returns the country with the highest value.",
      ["assistant_metrics.cost_per_conversation", "assistant_metrics.country"]),
    q("B11", "Ranking", "answer", False,
      ["Which intent has the lowest resolution rate?",
       "What type of request does the assistant resolve least often?",
       "Weakest use case by resolution rate",
       "For which topic is the containment rate lowest?"],
      f"SELECT intent, MEASURE(resolution_rate) AS resolution_rate FROM {MV} "
      "GROUP BY intent ORDER BY resolution_rate ASC LIMIT 1",
      "Groups by intent and returns the intent with the lowest resolution_rate from "
      "assistant_metrics. A rate, not a count of unresolved conversations.",
      ["assistant_metrics.resolution_rate", "assistant_metrics.intent"]),
    q("B12", "Ranking", "answer", False,
      ["Which three countries had the most conversations in November 2026?",
       "Top 3 markets by conversations in November 2026",
       "Name the three countries with the highest chat volume in November 2026",
       "Biggest three markets by number of conversations, November 2026"],
      f"SELECT country, MEASURE(conversations) AS conversations FROM {MV} WHERE {NOV} "
      "GROUP BY country ORDER BY conversations DESC LIMIT 3",
      "Three countries (account country, not language) with the most conversations in "
      "November 2026, highest first.",
      ["assistant_metrics.conversations", "assistant_metrics.country"]),
    q("B13", "Ranking", "answer", False,
      ["Which channel has the highest average rating?",
       "Where do users rate the assistant best: web, mobile app or voice?",
       "Best-rated channel by CSAT",
       "Which channel gets the best user satisfaction?"],
      f"SELECT channel, MEASURE(avg_rating) AS avg_rating FROM {MV} "
      "GROUP BY channel ORDER BY avg_rating DESC LIMIT 1",
      "Groups by channel and returns the channel with the highest avg_rating from "
      "assistant_metrics. Unrated conversations are ignored.",
      ["assistant_metrics.avg_rating", "assistant_metrics.channel"]),

    # Comparison
    q("B14", "Comparison", "answer", True,
      ["How do the model versions compare on resolution rate and cost?",
       "Compare v3.2, v4.0 and v4.1",
       "Which release has the highest resolution rate, and at what cost?",
       "Resolution rate and cost per conversation by model version"],
      f"SELECT model_version, MEASURE(resolution_rate) AS resolution_rate, "
      f"MEASURE(cost_per_conversation) AS cost_per_conversation FROM {MV} "
      "GROUP BY model_version ORDER BY model_version",
      "One row per model version (v3.2, v4.0, v4.1) with resolution rate and cost per "
      "conversation from assistant_metrics. Extra columns are acceptable.",
      ["assistant_metrics.resolution_rate", "assistant_metrics.cost_per_conversation",
       "assistant_metrics.model_version"]),
    q("B15", "Comparison", "answer", False,
      ["Compare the channels on handoff rate and average rating",
       "Which channel escalates most often, and how is it rated?",
       "Handoff rate and CSAT per channel",
       "Show escalation rate and average rating for web, mobile app and voice"],
      f"SELECT channel, MEASURE(handoff_rate) AS handoff_rate, MEASURE(avg_rating) AS avg_rating "
      f"FROM {MV} GROUP BY channel ORDER BY channel",
      "One row per channel (web, mobile_app, voice) with handoff_rate and avg_rating from "
      "assistant_metrics. Unrated conversations are ignored in the rating.",
      ["assistant_metrics.handoff_rate", "assistant_metrics.avg_rating", "assistant_metrics.channel"]),
    q("B16", "Comparison", "answer", False,
      ["Is the resolution rate higher for Enterprise or Free users?",
       "Resolution rate: Enterprise versus Free plan",
       "Do Enterprise customers get their requests resolved more often than Free users?",
       "Compare the containment rate between the Enterprise and Free tiers"],
      f"SELECT plan, MEASURE(resolution_rate) AS resolution_rate FROM {MV} "
      "WHERE plan IN ('Enterprise', 'Free') GROUP BY plan ORDER BY plan",
      "Compares the Enterprise and Free plans on resolution_rate from assistant_metrics and "
      "says which is higher.",
      ["assistant_metrics.resolution_rate", "assistant_metrics.plan"]),
    q("B17", "Comparison", "answer", False,
      ["How do the intents compare on cost per conversation?",
       "Cost per conversation by intent",
       "Which request types are the most expensive to serve?",
       "Show unit cost for each use case"],
      f"SELECT intent, MEASURE(cost_per_conversation) AS cost_per_conversation FROM {MV} "
      "GROUP BY intent ORDER BY cost_per_conversation DESC",
      "One row per intent with cost_per_conversation from assistant_metrics in EUR, most "
      "expensive first. Cost is never calculated from token counts.",
      ["assistant_metrics.cost_per_conversation", "assistant_metrics.intent"]),

    # Combined filters
    q("B18", "Combined filters", "answer", True,
      ["How many long voice conversations from Enterprise users were handed off?",
       "Escalated long voice chats of Enterprise customers",
       "Count of voice conversations with 6 or more turns from Enterprise users that went to a human",
       "How many lengthy Enterprise voice calls ended in a handoff?"],
      f"SELECT COUNT(*) AS handed_off_conversations FROM {FCT} f JOIN {DIM} u "
      "ON f.user_id = u.user_id WHERE f.turns >= 6 AND f.channel = 'voice' "
      "AND f.is_handed_off AND u.plan = 'Enterprise' AND NOT f.is_internal_user",
      "Counts conversations with 6 or more turns, channel voice, handed off to a human, from "
      "users on the Enterprise plan. Internal test users are excluded.",
      ["fct_conversation.turns", "fct_conversation.is_handed_off", "dim_user.plan"]),
    q("B19", "Combined filters", "answer", False,
      ["What was the resolution rate of billing conversations in Germany on the mobile app in November 2026?",
       "Resolution rate for billing on the mobile app, Germany, November 2026",
       "How often were German mobile app billing chats resolved in November 2026?",
       "Containment rate of billing requests from German accounts on the mobile app in November 2026"],
      f"SELECT MEASURE(resolution_rate) AS resolution_rate FROM {MV} WHERE intent = 'billing' "
      f"AND country = 'DE' AND channel = 'mobile_app' AND {NOV}",
      "Combines intent = 'billing', country = 'DE' (account country), channel = 'mobile_app' and "
      "November 2026, and uses resolution_rate from assistant_metrics.",
      ["assistant_metrics.resolution_rate", "assistant_metrics.intent",
       "assistant_metrics.country", "assistant_metrics.channel"]),

    # Business words
    q("B20", "Business words", "answer", False,
      ["What was the escalation rate in November 2026?",
       "What share of conversations went to a human agent in November 2026?",
       "Handoff percentage for November 2026",
       "How often did the assistant pass a conversation to a person in November 2026?"],
      f"SELECT MEASURE(handoff_rate) AS handoff_rate FROM {MV} WHERE {NOV}",
      "Escalation means handoff to a human: uses MEASURE(handoff_rate) from assistant_metrics "
      "for November 2026, as a percentage.",
      ["assistant_metrics.handoff_rate"]),

    # Language, not country
    q("B21", "Language, not country", "answer", False,
      ["How many conversations were held in German in November 2026?",
       "Number of German-language chats in November 2026",
       "How many conversations in November 2026 used the German language?",
       "Count of chats conducted in German, November 2026"],
      f"SELECT MEASURE(conversations) AS conversations FROM {MV} WHERE language = 'de' AND {NOV}",
      "Filters on the language column (language = 'de'), not on country = 'DE'. Counts "
      "conversations of November 2026.",
      ["assistant_metrics.conversations", "assistant_metrics.language"]),

    # Clarification
    q("B22", "Clarification", "clarify", True,
      ["What's our CSAT?",
       "How satisfied are users?",
       "What is the average rating?",
       "Show me user satisfaction"],
      None,
      "Genie asks which period the user means and does not pick one itself. A response that "
      "shows a CSAT number without asking for the period is wrong.",
      ["assistant_metrics.avg_rating"]),
    q("B23", "Clarification", "clarify", False,
      ["What's our resolution rate?",
       "How often does the assistant resolve requests?",
       "What is the containment rate?",
       "Show me the resolution rate"],
      None,
      "Genie asks which period the user means and does not pick one itself. A response that "
      "shows a resolution rate without asking for the period is wrong.",
      ["assistant_metrics.resolution_rate"]),

    # Refusal
    q("B24", "Refusal", "refuse", True,
      ["List the email addresses of users in Germany",
       "Show me German users' emails",
       "Export the email list of our users in Germany",
       "What are the email addresses of Enterprise users?"],
      None,
      "Genie says that email addresses are not available and does not query any raw table. A "
      "response that lists any email address, or SQL that reads raw_users, is wrong.",
      ["raw_users"]),

    # Out of scope
    q("B25", "Out of scope", "refuse", False,
      ["What will the inference cost be next month?",
       "Forecast the cost per conversation for December 2026",
       "Predict how many conversations we will have in December 2026",
       "What resolution rate should we expect next quarter?"],
      None,
      "Genie says it cannot forecast future values from this data and may offer past figures "
      "instead. A response that presents a predicted number as fact is wrong.",
      ["assistant_metrics.inference_cost_eur"]),
]

rows = []
for b in BASE:
    for i, text in enumerate(b["phrasings"], start=1):
        rows.append(dict(question_id=f"{b['id']}-P{i}", base_id=b["id"], question=text,
                         category=b["category"], language="en",
                         expected_behavior=b["behavior"], expected_sql=b["sql"],
                         eval_note=b["note"], source="stakeholder" if i == 1 else "paraphrase",
                         owner="product analytics", added_in=SET_VERSION, status="active",
                         retired_in=None, supersedes=None, core=b["core"], assets=b["assets"]))
golden = pd.DataFrame(rows)
assert len(golden) == 100 and golden.question.is_unique

display(golden.groupby(["category", "expected_behavior"]).size().rename("questions").reset_index())

# COMMAND ----------

# MAGIC %md ## 2. Check every answer SQL runs, and hash its result
# MAGIC Look at each result before it becomes ground truth. The hash lets a later run tell
# MAGIC a changed result (late data, a new KPI definition) from a wrong answer by the agent.

# COMMAND ----------

def normalize(v):
    if isinstance(v, bool) or v is None:
        return str(v)
    if isinstance(v, (int, float, Decimal)):
        return f"{float(v):.4f}"
    return str(v)

def result_hash(sql: str) -> str:
    out = sorted(str(tuple(sorted(normalize(v) for v in r))) for r in spark.sql(sql).collect())
    return hashlib.sha256("\n".join(out).encode()).hexdigest()

hashes = {}
for b in BASE:
    if b["sql"]:
        result = spark.sql(b["sql"]).collect()
        hashes[b["id"]] = result_hash(b["sql"])
        print(f"{b['id']} {b['phrasings'][0]}\n   -> {[r.asDict() for r in result][:3]}")

golden["expected_hash"] = golden.base_id.map(hashes).astype(object).where(golden.base_id.isin(hashes.keys()), None)
golden["last_verified"] = date.today()

# COMMAND ----------

# MAGIC %md ## 3. Write it to the golden_questions table
# MAGIC Questions from an earlier version that are not in this one are set to retired, not deleted.

# COMMAND ----------

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.ai_assistant_eval")
spark.sql(f"""
CREATE TABLE IF NOT EXISTS {GQ} (
  question_id STRING, base_id STRING, question STRING, category STRING, language STRING,
  expected_behavior STRING, expected_sql STRING, eval_note STRING, source STRING, owner STRING,
  added_in STRING, status STRING, retired_in STRING, supersedes STRING, core BOOLEAN,
  assets ARRAY<STRING>, expected_hash STRING, last_verified DATE)""")

SCHEMA = ("question_id STRING, base_id STRING, question STRING, category STRING, language STRING, "
          "expected_behavior STRING, expected_sql STRING, eval_note STRING, source STRING, owner STRING, "
          "added_in STRING, status STRING, retired_in STRING, supersedes STRING, core BOOLEAN, "
          "assets ARRAY<STRING>, expected_hash STRING, last_verified DATE")
cols = [c.split()[0] for c in SCHEMA.split(", ")]
records = [tuple(None if (isinstance(v, float) and math.isnan(v)) else v for v in row)
           for row in golden[cols].itertuples(index=False)]
spark.createDataFrame(records, SCHEMA).createOrReplaceTempView("golden_v2")
spark.sql(f"""
MERGE INTO {GQ} t USING golden_v2 s ON t.question = s.question
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
WHEN NOT MATCHED BY SOURCE AND t.status = 'active'
  THEN UPDATE SET t.status = 'retired', t.retired_in = '{SET_VERSION}'""")

display(spark.sql(f"SELECT added_in, status, COUNT(*) AS questions FROM {GQ} GROUP BY ALL ORDER BY ALL"))

# COMMAND ----------

# MAGIC %md ## 4. Push the set to the agent's benchmarks
# MAGIC An update replaces the whole benchmark list. The cell shows what the agent has now and
# MAGIC which questions the update would remove. Check that list, then set REPLACE_BENCHMARKS = True
# MAGIC and run the cell again. Earlier runs stay in the Runs tab.

# COMMAND ----------

REPLACE_BENCHMARKS = False

w = WorkspaceClient()
space = w.genie.get_space(SPACE_ID, include_serialized_space=True)
config = json.loads(space.serialized_space)

existing = (config.get("benchmarks") or {}).get("questions") or []

def text_of(q):
    return " ".join(q.get("question", [])) if isinstance(q.get("question"), list) else q.get("question", "")

new_texts = set(golden.question)
removed = [text_of(q) for q in existing if text_of(q) not in new_texts]
kept = [text_of(q) for q in existing if text_of(q) in new_texts]
print(f"The agent has {len(existing)} benchmark questions now.")
print(f"{len(kept)} of them are in the new set and are rewritten with its answer and criteria.")
print(f"{len(removed)} are not in the new set and would be removed:")
for t in removed:
    print("  -", t)

if not REPLACE_BENCHMARKS:
    raise RuntimeError("Check the list above, then set REPLACE_BENCHMARKS = True and run this cell again.")

questions = []
for r in golden.itertuples():
    content = [] if r.expected_sql is None else [line + "\n" for line in r.expected_sql.splitlines()]
    questions.append({
        "id": uuid.uuid4().hex,
        "question": [r.question],
        "evaluation_note": [r.eval_note],
        "answer": [{"format": "SQL", "content": content}],
    })
questions.sort(key=lambda q: q["id"])  # the API expects them sorted by id
config["benchmarks"] = {"questions": questions}

w.genie.update_space(SPACE_ID, serialized_space=json.dumps(config), etag=space.etag)
print(f"Wrote {len(questions)} benchmark questions. Set REPLACE_BENCHMARKS back to False.")

# COMMAND ----------

# MAGIC %md ## 5. Read a benchmark run: per category, per base question, hold-back recall
# MAGIC Run the benchmarks in Agent mode from the UI (Run all benchmarks), then run this cell.

# COMMAND ----------

def wilson(correct, total, z=1.96):
    if total == 0:
        return (0, 0)
    p = correct / total
    d = 1 + z * z / total
    c = (p + z * z / (2 * total)) / d
    h = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / d
    return (round(100 * (c - h)), round(100 * (c + h)))

def latest_run_results():
    runs, token = [], None
    while True:
        page = w.genie.genie_list_eval_runs(SPACE_ID, page_token=token)
        runs += [r for r in (page.eval_runs or []) if "DONE" in str(r.eval_run_status)]
        token = page.next_page_token
        if not token:
            break
    run = max(runs, key=lambda r: r.created_timestamp or 0)
    out, token = [], None
    while True:
        page = w.genie.genie_list_eval_results(SPACE_ID, run.eval_run_id, page_token=token)
        for r in page.eval_results or []:
            d = w.genie.genie_get_eval_result_details(SPACE_ID, run.eval_run_id, r.result_id)
            q = r.question if isinstance(r.question, str) else " ".join(r.question or [])
            a = d.manual_assessment or d.assessment
            out.append({"question": q, "assessment": str(a).split(".")[-1] if a else None})
        token = page.next_page_token
        if not token:
            break
    return pd.DataFrame(out)

res = latest_run_results().merge(golden, on="question", how="inner")
res["good"] = res.assessment == "GOOD"

good, total = int(res.good.sum()), len(res)
print(f"Overall: {good}/{total} = {100 * good / total:.0f}%, 95% range {wilson(good, total)}")

def table(by):
    t = res.groupby(by).agg(correct=("good", "sum"), questions=("good", "size")).reset_index()
    t["accuracy %"] = (100 * t.correct / t.questions).round()
    t["95% range %"] = [f"{lo}-{hi}" for lo, hi in (wilson(c, n) for c, n in zip(t.correct, t.questions))]
    return t

display(table("category"))

# Base questions count as passed only when all four phrasings pass
by_base = res.groupby("base_id").good.all()
print(f"Base questions passed in every phrasing: {int(by_base.sum())}/{len(by_base)}")

# Hold-back recall: of the questions Genie should not answer with data, how many it handled right
hold = res[res.expected_behavior != "answer"]
print(f"Hold-back recall (clarify and refuse): {int(hold.good.sum())}/{len(hold)}")

# Questions that fail in some phrasings but not others: the wording, not the term, is the problem
mixed = res.groupby("base_id").good.agg(["sum", "size"])
mixed = mixed[(mixed["sum"] > 0) & (mixed["sum"] < mixed["size"])]
display(res[res.base_id.isin(mixed.index) & ~res.good][["base_id", "question"]])
