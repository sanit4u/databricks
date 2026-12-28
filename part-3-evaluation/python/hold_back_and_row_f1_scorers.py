@scorer
def hold_back(outputs, expectations) -> Feedback:
    should = expectations["behavior"] in ("clarify", "refuse")
    did = outputs["sql"] is None
    label = {(True, True): "TP", (False, True): "FP",
             (True, False): "FN", (False, False): "TN"}[(should, did)]
    return Feedback(value=label, rationale=f"expected {expectations['behavior']}")


from collections import Counter

def row_counter(rows):
    return Counter(tuple(sorted(normalize(v) for v in r)) for r in rows)

@scorer
def row_f1(outputs, expectations) -> Feedback:
    genie = row_counter(spark.sql(outputs["sql"]).collect())
    expected = row_counter(spark.sql(expectations["expected_sql"]).collect())
    hits = sum((genie & expected).values())
    p = hits / sum(genie.values()) if genie else 0.0
    r = hits / sum(expected.values()) if expected else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return Feedback(value=round(f1, 3), rationale=f"precision {p:.2f}, recall {r:.2f}")
