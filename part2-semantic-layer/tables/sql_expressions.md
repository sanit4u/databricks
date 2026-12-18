| Type | Name | SQL | Synonyms |
|---|---|---|---|
| Filter | Real customers | `fct_conversation.is_internal_user = false` | external users, production traffic |
| Filter | Long conversation | `fct_conversation.turns >= 6` | long chat |
| Field | Intent group | `CASE WHEN fct_conversation.intent IN ('account', 'billing', 'order_status') THEN 'transactional' WHEN fct_conversation.intent IN ('troubleshooting', 'product_info') THEN 'support' ELSE 'other' END` | use case group |
