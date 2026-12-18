| Question | The SQL should |
|---|---|
| What was the resolution rate last month? | Use `MEASURE(resolution_rate)` from `assistant_metrics`, so internal users are excluded |
| Which country has the highest cost per conversation? | Group by `country`, not `language`, and use `cost_per_conversation` |
| How do the model versions compare? | Group by model_version and use resolution_rate and cost_per_conversation from the metric view |
| How many long voice conversations from Enterprise users were handed off? | Combine the long-conversation filter, `channel = 'voice'` and `is_handed_off`, and still exclude internal users |
| What's our CSAT? (customer satisfaction score) | Resolve *CSAT* to `avg_rating` through the synonyms, ignore unrated conversations, then ask which period |
