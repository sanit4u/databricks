CREATE OR REPLACE VIEW `ct-san-yt-vid`.ai_assistant.assistant_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "KPIs of the AI assistant: conversations, resolution, handoffs, cost, latency and rating. Real customers only; internal test users are excluded."
source: "`ct-san-yt-vid`.ai_assistant.fct_conversation"
filter: source.is_internal_user = false

joins:
  - name: user_account
    source: "`ct-san-yt-vid`.ai_assistant.dim_user"
    'on': source.user_id = user_account.user_id

dimensions:
  - name: conversation_date
    expr: source.conversation_date
    comment: "Date the conversation started"
  - name: conversation_month
    expr: DATE_TRUNC('MONTH', source.conversation_date)
    comment: "Calendar month the conversation started"
    synonyms: ['month']
  - name: channel
    expr: source.channel
    comment: "web, mobile_app or voice"
  - name: intent
    expr: source.intent
    comment: "What the user wanted, for example billing or troubleshooting"
    synonyms: ['use case', 'request type', 'topic']
  - name: language
    expr: source.language
    comment: "Language of the conversation"
  - name: model_version
    expr: source.model_version
    comment: "Assistant model version that answered"
    synonyms: ['version', 'release', 'model']
  - name: plan
    expr: user_account.plan
    comment: "Subscription plan of the user"
    synonyms: ['tier', 'subscription']
  - name: country
    expr: user_account.country
    comment: "Country where the account is registered, not the language"
    synonyms: ['market']

measures:
  - name: conversations
    expr: COUNT(1)
    comment: "Number of conversations"
    synonyms: ['sessions', 'chats', 'requests']
  - name: resolved_conversations
    expr: COUNT(1) FILTER (WHERE source.is_resolved)
    comment: "Conversations the assistant completed without a handoff"
  - name: resolution_rate
    expr: MEASURE(resolved_conversations) / MEASURE(conversations)
    comment: "Share of conversations resolved by the assistant. The agreed definition of resolution rate."
    display_name: Resolution rate
    synonyms: ['success rate', 'containment rate']
    format:
      type: percentage
  - name: handoff_rate
    expr: COUNT(1) FILTER (WHERE source.is_handed_off) / COUNT(1)
    comment: "Share of conversations passed to a human agent"
    synonyms: ['escalation rate']
    format:
      type: percentage
  - name: inference_cost_eur
    expr: SUM(source.inference_cost_eur)
    comment: "Total LLM inference cost in EUR"
    synonyms: ['cost', 'LLM cost', 'token cost']
    format:
      type: currency
      currency_code: EUR
  - name: cost_per_conversation
    expr: MEASURE(inference_cost_eur) / MEASURE(conversations)
    comment: "Average LLM inference cost per conversation in EUR"
    synonyms: ['unit cost']
    format:
      type: currency
      currency_code: EUR
  - name: p95_latency_ms
    expr: PERCENTILE(source.first_response_latency_ms, 0.95)
    comment: "95th percentile of time to first answer, in milliseconds"
    synonyms: ['latency', 'response time']
  - name: avg_rating
    expr: AVG(source.user_rating)
    comment: "Average user rating from 1 to 5, rated conversations only"
    synonyms: ['CSAT', 'satisfaction']
  - name: active_users
    expr: COUNT(DISTINCT source.user_id)
    comment: "Users with at least one conversation"
$$;
