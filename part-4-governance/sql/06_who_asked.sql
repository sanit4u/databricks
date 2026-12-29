-- The Genie Agent's latest queries, and whose permissions each one ran with.
-- By default only account admins can read system.query.history. Without access, use section G of the notebook.
SELECT start_time, executed_by, executed_as
FROM system.query.history
WHERE query_source.genie_space_id = '<your agent ID>'
ORDER BY start_time DESC
LIMIT 20;
