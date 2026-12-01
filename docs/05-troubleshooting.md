# 05 — Troubleshooting

Issues found during a real rollout, with fixes.

## Knowledge base

**Files show `DOCUMENT_UPLOAD_ERROR` and the agent answers nothing.**
A failed document is never attached to the agent. Check the agent's **Knowledge Base** card. If it is empty, the agent has no content. Re-import the verified source folder as a candidate, wait for **Ready**, and verify source identity and indexed contents. Follow the [testing and release checks](04-testing-checklist.md) before deploying. Delete failed documents only after approval and a dependency check; a matching name or READY state alone is insufficient.

**"Only documents in Ready state can be used."**
The folder is still processing (Fetching → RAG processing). Wait 1–3 minutes and try again.

**I can only import single files via the API.**
At the time of writing, folder import with sync is available only in the UI: **Knowledge Base → Upload Files → Zoho WorkDrive**. The API endpoint imports one file at a time.

**A topic is in a file, but the agent says it isn't in the knowledge base.**
Retrieval returns only the top few matching chunks. A short section inside a long file can lose to longer, loosely related sections in other files. Fixes, best first:
1. Move the topic to its own file, such as `Work From Home Policy.md`.
2. Give the section a heading that uses the employee's words.
3. Split long policies into smaller files.

**The sync stopped.**
The sync uses the WorkDrive access of the account that imported the folder. If that account lost access or left the company, re-import the verified folder from a shared HR or service account. Record the new importing identity and document ID, verify current content, and test before switching integrations. Restrict affected access if the live copy is no longer approved or current.

## Agent behaviour

**The agent adds definitions or explanations that aren't in the policy.**
Keep instructions 7 and 8 from [../templates/agent/instructions.md](../templates/agent/instructions.md): use exact policy wording and remove unsupported factual claims. Greetings, clarifications, and prescribed refusals are allowed without fabricated citations.

**There is no temperature setting.**
At the time of writing, neither the Agent Studio UI nor the version API exposes temperature. Control behaviour through the instructions and rules instead.

**The agent says "not in knowledge base" without searching.**
In validation, the agent skipped the search on about half of the questions until the instructions opened with a MANDATORY FIRST STEP block ("call the knowledge base search tool before you write any reply"). Keep that block word for word, and keep rule 4 (clarify only after searching). Check for a "RAG Tool" step in each test response.

**A buried topic is still missed after you fix the instructions.**
Splitting it into its own file works. In validation, "work from home" was never retrieved while it was a short section inside the Leave Policy. As its own file, it became the second-ranked result and the agent answered correctly.

**The agent stopped citing the policy name.**
Put the factual-answer citation rule in **both** the instructions and the Do rules. Greetings, clarifying questions, and fixed refusals need no citation.

## Cliq

**`**bold**` shows with asterisks in Cliq.**
Cliq bold uses single asterisks. Keep the formatting instruction: "wrap bold text in ONE asterisk on each side". The model still slips occasionally inside bullet lists (about 1 in 13 answers in validation). This is cosmetic.

**The bot is stuck in "Bots sent for approval".**
Organization-level bots need a Cliq org admin to approve them in the Cliq Admin Panel. If you are not an admin, either ask one, or use **Personal** access for a pilot.

**I can't change the bot's access level.**
Access level is fixed at creation. Delete the bot and create it again with the right level.

**After deploying a new version, the bot still gives old answers.**
Deploying doesn't move integrations. Open **Integrate → Cliq Chatbot → Runs on** and pick the new version. Do the same for **ChatKit**.

**Users see "Allow Policy Bot to access…" on first use.**
This is the standard Cliq consent prompt. Each user approves it once, and the grant lasts 60 days.

## Model choice

The template works with the free Zoho-hosted model. A larger model may follow the "no added details" rule more reliably but may use credits. Test it with the full checklist before you switch.
