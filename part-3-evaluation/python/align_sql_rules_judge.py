%pip install -U "mlflow[databricks]" "dspy[litellm]"

from mlflow.genai.judges import make_judge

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

import mlflow
from mlflow.genai.judges.optimizers import SIMBAAlignmentOptimizer

traces = mlflow.search_traces(experiment_ids=[exp.experiment_id], return_type="list")
labelled = [t for t in traces
            if any(a.name == "sql_rules" and a.source.source_type == "HUMAN"
                   for a in t.info.assessments)]

optimizer = SIMBAAlignmentOptimizer(model="databricks:/databricks-gpt-oss-120b")
aligned_sql_rules = sql_rules.align(labelled, optimizer)
