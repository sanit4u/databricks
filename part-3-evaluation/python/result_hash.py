import hashlib

def result_hash(sql: str) -> str:
    rows = sorted(str(tuple(sorted(normalize(v) for v in r)))
                  for r in spark.sql(sql).collect())
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()

GQ = "`ct-san-yt-vid`.ai_assistant_eval.golden_questions"
for q in spark.sql(f"SELECT question_id, expected_sql, expected_hash FROM {GQ} "
                   "WHERE status = 'active' AND expected_sql IS NOT NULL").collect():
    if result_hash(q.expected_sql) != q.expected_hash:
        spark.sql(f"UPDATE {GQ} SET status = 'needs_review' WHERE question_id = '{q.question_id}'")
