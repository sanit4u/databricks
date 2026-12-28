SELECT event_time,
       user_identity.email          AS user_email,
       request_params.space_id      AS agent_id,
       request_params.feedback_rating
FROM system.access.audit
WHERE service_name = 'aibiGenie'
  AND action_name = 'updateConversationMessageFeedback'
  AND event_date >= current_date() - INTERVAL 30 DAYS;
