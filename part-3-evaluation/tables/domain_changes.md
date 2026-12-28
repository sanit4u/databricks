| Change | Example | What happens to the golden set |
| --- | --- | --- |
| New KPI in the metric view | First-contact resolution measure | New base questions in every row of the coverage grid that applies, in every language |
| New dimension | A region column on `dim_user` | Existing questions stay; new ones slice existing KPIs by the new dimension |
| New table for a new feature | A fact table for proactive notifications | A new category. If the feature belongs to another team’s bounded context, it gets its own agent and its own golden set |
| KPI definition changes | Resolution rate starts to exclude small talk | Questions on the metric view keep their SQL but get a new expected result; questions on raw tables get new SQL; both need the owner’s sign-off |
| KPI renamed or removed | Handoff rate renamed to escalation rate | Old questions retired, new ones added with `supersedes` pointing to them |
| Data grows or is corrected | Late conversations land for November | Pinned periods can change their result; the hash check below catches it |
