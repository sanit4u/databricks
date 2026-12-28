import json

golden = spark.table("`ct-san-yt-vid`.ai_assistant_eval.golden_questions").toPandas()

def save_results(result, batch_id):
    df = result.result_df.copy()
    df["question"] = df["request"].map(
        lambda r: (json.loads(r) if isinstance(r, str) else r)["question"])
    cols = {"result_matches/value": "result_match",
            "hold_back/value": "hold_back",
            "row_f1/value": "row_f1"}
    out = (df.reindex(columns=["question", *cols]).rename(columns=cols)
             .merge(golden[["question", "question_id", "base_id", "language", "category"]],
                    on="question"))
    out["run_id"], out["batch_id"] = result.run_id, batch_id
    spark.createDataFrame(out).write.mode("append") \
        .saveAsTable("`ct-san-yt-vid`.ai_assistant_eval.eval_results")
