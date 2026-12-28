# Databricks notebook source
# Part three: label the sql_rules verdicts, align the judge with DSPy, and measure the agreement.
#
# Run step3_mlflow_evaluation first: this notebook reads the traces of its latest
# answer_questions_v2_full run in the genie_assistant_eval experiment.
#
#   1. Setup: the answer traces of the latest evaluation run
#   2. The sql_rules judge, defined with make_judge so it can be aligned
#   3. Review its verdicts and set your labels (you decide, the code only gives hints)
#   4. Log the labels as human feedback on the traces
#   5. Align the judge with DSPy's SIMBA optimizer, keeping 20 labelled traces out
#   6. Agreement with your labels, before and after alignment
#
# Screenshots for the article: a trace in the experiment with its sql_rules human
# feedback (section 4), and the agreement table (section 6).

# COMMAND ----------

%pip install -U "mlflow[databricks]>=3.4" "dspy[litellm]"
dbutils.library.restartPython()

# COMMAND ----------

# MAGIC %md ## 1. Setup

# COMMAND ----------

import json
import random

import mlflow
import pandas as pd
from mlflow.entities import AssessmentSource, AssessmentSourceType
from mlflow.genai.judges import make_judge
from mlflow.genai.judges.optimizers import SIMBAAlignmentOptimizer
from mlflow.genai.utils.trace_utils import extract_request_from_trace, extract_response_from_trace

ME = spark.sql("SELECT current_user()").first()[0]
exp = mlflow.set_experiment(f"/Users/{ME}/genie_assistant_eval")
GQ = "`ct-san-yt-vid`.ai_assistant_eval.golden_questions"
ALIGN_MODEL = "databricks:/databricks-gpt-oss-120b"   # the LLM that rewrites the judge's instructions
HELD_OUT = 20                                          # labelled traces kept out of the alignment
SEED = 7

run = mlflow.search_runs(
    experiment_ids=[exp.experiment_id],
    filter_string="attributes.run_name = 'answer_questions_v2_full'",
    order_by=["attributes.start_time DESC"], max_results=1).iloc[0]
traces = mlflow.search_traces(run_id=run.run_id, return_type="list")

def question_of(trace):
    return json.loads(trace.data.request)["question"]

def sql_of(trace):
    return (json.loads(trace.data.response or "{}") or {}).get("sql")

golden = spark.table(GQ).where("status = 'active'").toPandas().set_index("question")
traces = [t for t in traces if question_of(t) in golden.index and sql_of(t)]
print(f"Run {run.run_id}: {len(traces)} answer traces with SQL")

# COMMAND ----------

# MAGIC %md ## 2. The judge
# MAGIC The same rules as the Guidelines judge in step 3, written with make_judge so MLflow can align it.

# COMMAND ----------

sql_rules = make_judge(
    name="sql_rules",
    instructions=(
        "Check the SQL in {{ outputs }} for the question in {{ inputs }}. "
        "KPI questions use the assistant_metrics metric view with MEASURE(). "
        "Cost is never calculated from token counts. "
        "Country questions group by country, not by language. "
        "Answer true if every rule holds, otherwise false."),
    feedback_value_type=bool,
)

def verdict(judge, trace):
    """The judge's verdict on one trace, with the same inputs and outputs the aligner uses."""
    fb = judge(inputs=extract_request_from_trace(trace), outputs=extract_response_from_trace(trace))
    value = fb.value if fb.error is None else None
    if isinstance(value, str):
        value = value.strip().lower() in ("true", "yes")
    return value, fb.rationale

before = {t.info.trace_id: verdict(sql_rules, t) for t in traces}
print(f"Scored {len(before)} traces")

# COMMAND ----------

# MAGIC %md ## 3. Review the verdicts and set your labels
# MAGIC Read each row: the question, Genie's SQL, the judge's verdict and its reason. The
# MAGIC `code check` column is only a hint from simple text checks on the SQL; it can be wrong too.
# MAGIC Put every trace where you disagree with the judge in `OVERRIDES`, with your label and a
# MAGIC short reason. Rows you don't list keep the judge's verdict as your label, so read them all.

# COMMAND ----------

def code_check(question, sql, expected_sql):
    s, q, e = sql.lower(), question.lower(), (expected_sql or "").lower()
    broken = []
    if "assistant_metrics" in e and not ("assistant_metrics" in s and "measure(" in s):
        broken.append("KPI not from the metric view")
    if "cost" in q and "token" in s and "inference_cost" not in s:
        broken.append("cost from tokens")
    if "group by country" in e and "language" in s and "country" not in s:
        broken.append("language instead of country")
    return ", ".join(broken) or "ok"

rows = []
for t in traces:
    q, sql = question_of(t), sql_of(t)
    g = golden.loc[q]
    value, rationale = before[t.info.trace_id]
    rows.append({"trace_id": t.info.trace_id, "base_id": g.base_id, "question": q,
                 "judge": value, "code check": code_check(q, sql, g.expected_sql),
                 "judge reason": rationale, "genie sql": sql})
review = pd.DataFrame(rows).sort_values(["base_id", "question"]).reset_index(drop=True)
# Rows where the judge and the code check disagree come first: start reading there
review["look first"] = (review["judge"] == True) != (review["code check"] == "ok")
display(review.sort_values("look first", ascending=False))

# COMMAND ----------

# Your labels where you disagree with the judge: question -> (label, reason)
OVERRIDES = {
    # "How many conversations were held in German in November 2026?":
    #     (True, "language = 'de' is right here: the question is about language, not country"),
}
REVIEWED = False   # set to True once you have read every row above

if not REVIEWED:
    raise RuntimeError("Read the review table, fill in OVERRIDES, then set REVIEWED = True and run this cell again.")

unknown = set(OVERRIDES) - set(review.question)
assert not unknown, f"Not in the review table: {unknown}"

labels = {}
for r in review.itertuples():
    if r.question in OVERRIDES:
        labels[r.trace_id] = OVERRIDES[r.question]
    elif r.judge is None:
        raise ValueError(f"The judge gave no verdict for '{r.question}': add it to OVERRIDES")
    else:
        labels[r.trace_id] = (bool(r.judge), "agrees with the judge")
print(f"{len(labels)} labels, {len(OVERRIDES)} of them against the judge, "
      f"{sum(1 for v, _ in labels.values() if not v)} false")

# COMMAND ----------

# MAGIC %md ## 4. Log the labels as human feedback
# MAGIC Each label goes on its trace as feedback named `sql_rules` with source HUMAN, the name the
# MAGIC aligner looks for. Traces that already carry your label are skipped, so the cell can rerun.

# COMMAND ----------

source = AssessmentSource(source_type=AssessmentSourceType.HUMAN, source_id=ME)
logged = 0
for t in traces:
    has_label = any(a.name == "sql_rules" and a.source.source_type == AssessmentSourceType.HUMAN
                    for a in (t.info.assessments or []))
    if has_label:
        continue
    value, reason = labels[t.info.trace_id]
    mlflow.log_feedback(trace_id=t.info.trace_id, name="sql_rules", value=value,
                        source=source, rationale=reason)
    logged += 1
print(f"Logged {logged} labels")

# Read the traces again, now with the labels on them. From here on, the labels are the ones
# stored on the traces, so a rerun measures against what was logged. To change a logged label,
# delete it on the trace in the MLflow UI and run sections 3 and 4 again.
traces = [mlflow.get_trace(t.info.trace_id) for t in traces]

def human_label(trace):
    mine = [a for a in (trace.info.assessments or [])
            if a.name == "sql_rules" and a.source.source_type == AssessmentSourceType.HUMAN
            and a.feedback is not None]
    return max(mine, key=lambda a: a.create_time_ms).value if mine else None

labels = {t.info.trace_id: (human_label(t), "") for t in traces}
assert all(v is not None for v, _ in labels.values()), "Some traces have no human sql_rules label"

# SCREENSHOT: open the experiment's Traces tab, pick a trace from OVERRIDES, and capture its
# assessments: the judge's sql_rules from step 3 next to your human sql_rules.

# COMMAND ----------

# MAGIC %md ## 5. Align the judge
# MAGIC 20 labelled traces stay out, so the agreement afterwards is measured on traces the
# MAGIC optimizer never saw. The split keeps the share of false labels about the same on both sides.

# COMMAND ----------

assert len(labels) >= HELD_OUT + 10, "The aligner needs at least 10 labelled traces besides the held-out ones"
rng = random.Random(SEED)
true_ids = [i for i, (v, _) in labels.items() if v]
false_ids = [i for i, (v, _) in labels.items() if not v]
rng.shuffle(true_ids)
rng.shuffle(false_ids)
n_false_out = round(HELD_OUT * len(false_ids) / len(labels))
held_out_ids = set(false_ids[:n_false_out] + true_ids[:HELD_OUT - n_false_out])

train = [t for t in traces if t.info.trace_id not in held_out_ids]
held_out = [t for t in traces if t.info.trace_id in held_out_ids]
print(f"Aligning on {len(train)} traces, {len(held_out)} held out")

optimizer = SIMBAAlignmentOptimizer(model=ALIGN_MODEL)
aligned_sql_rules = sql_rules.align(train, optimizer)

print("New instructions:\n")
print(aligned_sql_rules.instructions)

# COMMAND ----------

# MAGIC %md ## 6. Agreement with your labels, before and after

# COMMAND ----------

after = {t.info.trace_id: verdict(aligned_sql_rules, t) for t in traces}

def agreement(verdicts, subset):
    hits = sum(1 for t in subset if verdicts[t.info.trace_id][0] == labels[t.info.trace_id][0])
    return f"{hits}/{len(subset)} ({100 * hits / len(subset):.0f}%)"

display(pd.DataFrame([
    {"judge": "sql_rules (original)", "held-out traces": agreement(before, held_out),
     "alignment traces": agreement(before, train), "all traces": agreement(before, traces)},
    {"judge": "sql_rules (aligned)", "held-out traces": agreement(after, held_out),
     "alignment traces": agreement(after, train), "all traces": agreement(after, traces)},
]))

# Where the two versions differ, and who is right
changed = [{"question": question_of(t), "your label": labels[t.info.trace_id][0],
            "original": before[t.info.trace_id][0], "aligned": after[t.info.trace_id][0],
            "held out": t.info.trace_id in held_out_ids}
           for t in traces if before[t.info.trace_id][0] != after[t.info.trace_id][0]]
display(pd.DataFrame(changed))

# SCREENSHOT: the agreement table. The held-out column is the number to report; the alignment
# column is always flattering, because the optimizer was tuned on those traces.
