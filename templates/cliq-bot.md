# Cliq Bot Settings

Create from: **Agent page → Integrate → Cliq Chatbot → Create a Cliq Bot**

| Field | Value |
|---|---|
| Name | `Policy Bot` |
| Description | see below |
| Channel Participation | On. This can only be enabled at creation. |
| How should the bot reply? | Reply in thread |
| Access Level | Personal for the pilot, Organization for rollout (needs Cliq admin approval) |

Channel participation is for policy text only. Enable live personal-data tools only when private conversation context and per-user authorization are verified as described in [the integration guide](../docs/09-zoho-people-integration.md). A thread in a shared channel is not private; keep live tools disabled there.

Description (replace `{{COMPANY_NAME}}`):

```
Ask me about {{COMPANY_NAME}} company policies: leave, probation, code of conduct, separation, work from home, information security and more. Answers come only from official policy documents.
```

## Rollout plan

1. **Pilot:** create the bot with **Personal** access. Run the [testing checklist](../docs/04-testing-checklist.md) in Cliq.
2. **Rollout:** create it again with **Organization** access (access level can't be changed later). Ask a Cliq org admin to approve it in the Cliq Admin Panel.
3. **Announce:** post in a company channel and add the bot to the new-joiner onboarding checklist.

## Suggested announcement

```
New: *Policy Bot* in Cliq 🎉
Ask it any question about our company policies: leave, probation, notice period, WFH and more.
It answers only from our official policies and tells you which policy it used.
For approvals or exceptions, it will point you to HR.
```
