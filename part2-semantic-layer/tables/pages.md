| Page | Definition | Related asset |
|---|---|---|
| Conversation | One session from the user's first message to the end of the chat or call. A conversation has several turns. | `assistant_metrics.conversations` |
| Resolution rate | Share of conversations the assistant completed without a handoff, real customers only | `assistant_metrics.resolution_rate` |
| Inference cost | LLM token cost in EUR. Excludes hosting and staff. | `assistant_metrics.inference_cost_eur` |
| Country | Country where the account is registered, not the language spoken | `dim_user.country` |
| Internal user | Employee and QA test accounts, excluded from all product KPIs | `dim_user.is_internal_user` |
