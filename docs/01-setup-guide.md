# 01 — Setup Guide

Build time: about 45 minutes once your policy files are ready.

Menu names below match the Zia Agents UI at the time of writing. If Zoho renames a menu, look for the closest match and open an issue so this guide can be updated.

## Step 0 — Prepare the policy files

1. Export each policy from its source (Zoho People, Word, PDF).
2. Convert each one to the standard in [../templates/policy-document-template.md](../templates/policy-document-template.md).
3. Save them as `.md` (recommended) or `.docx`. See [02-workdrive-folder-standard.md](02-workdrive-folder-standard.md) for why.

## Step 1 — Create the WorkDrive folder

1. Open Zoho WorkDrive.
2. Create one folder named `Policy Files`. Use a Team Folder if HR, not one person, should own it.
3. Upload all policy files directly into this folder. Do not use subfolders.
4. Give edit access to HR policy owners only. Everyone else does not need access; employees reach the content through the agent.

## Step 2 — Add the folder as a knowledge base

Import the **folder**, not single files. A folder import picks up new files on each sync. A single-file import only tracks that one file.

1. Open **Zia Agents → Knowledge Base → Upload Files**.
2. Choose **Zoho WorkDrive** under Zoho Apps.
3. Tick the checkbox next to `Policy Files` and click **Pick**.
4. Set **Sync Frequency** to **Weekly**.
5. Click **Save**.
6. Wait until the status reads **Ready**. Statuses move through Fetching → Fetch success → RAG processing → Ready. This takes 1–3 minutes for about 15 files.

> Folder import is available in the UI. At the time of writing, the Zia Agents MCP/API `importWorkdriveFile` endpoint imports one file at a time only.

## Step 3 — Create the agent

1. Open **Agent Studio → Create from Scratch**.
2. Set these fields from [../templates/agent/](../templates/agent/):

| Field | Source file |
|---|---|
| Name | `Policy Agent` |
| Description | First line of [role.md](../templates/agent/role.md) |
| Role | [role.md](../templates/agent/role.md) |
| Instructions | [instructions.md](../templates/agent/instructions.md), with placeholders replaced |
| Rules (Do / Don't) | [rules.md](../templates/agent/rules.md) |
| Knowledge Base | `Policy Files` folder |
| Guardrails | Turn on Fairness & Bias and Toxicity Check |
| Tools / Connectors | None |

3. Replace every `{{PLACEHOLDER}}` in the instructions. Keep the policy list in the instructions current; the agent uses it to know which topics exist.
4. Save and **Deploy**.

## Step 4 — Test before you connect Cliq

Use **Test Agent** on the agent page. Run the full set in [04-testing-checklist.md](04-testing-checklist.md). Fix the instructions until every row passes.

## Step 5 — Create the Cliq bot

1. On the agent page, open **Integrate → Cliq Chatbot → Create a Cliq Bot**.
2. Use the values in [../templates/cliq-bot.md](../templates/cliq-bot.md).
3. Choose the **Access Level** with care. You cannot change it after creation:
   - **Personal**: only you. Use this for a pilot. No approval needed.
   - **Organization**: everyone. A Cliq org admin must approve the bot in the Cliq Admin Panel before employees can see it.
   - **Team**: selected teams only.
4. Choose **Reply in thread** so answers don't flood channels.
5. Click **Create Bot**.
6. Check **Runs on** at the top right of the Cliq Chatbot tab. It must show the version you deployed.

## Step 6 — First message in Cliq

1. Open the bot in Cliq and ask a test question.
2. On first use, Cliq asks each user to allow the bot to read account details. Each user approves this once. The grant lasts 60 days.

## Step 7 — Every later change

Each change to instructions or rules creates a **new agent version**. Then:

1. Test the new version in **Test Agent**.
2. **Deploy** it.
3. Open **Integrate** and update **Runs on** for **Cliq Chatbot** and **ChatKit** to the new version. Deploying does **not** move these integrations for you.

## Step 8 — Roll out to new joiners

- Add one line to the offer letter or day-one email: "Ask *Policy Bot* in Cliq any policy question."
- Pin the bot for new joiners during onboarding.
- Keep the full policy files in Zoho People for formal reference and acknowledgment.
