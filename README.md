# Zia Policy Agent Template

A standard, reusable template for building a **company policy assistant** in **Zoho Zia Agent Studio**, with its knowledge base in **Zoho WorkDrive** and **Zoho Cliq** as the chat interface.

## Why this exists

New joiners usually receive a bundle of 10–20 policy PDFs on day one. Few read them end to end, and the same questions reach HR again and again.

This template replaces that bundle with one chat bot. A new joiner asks plain questions in Cliq:

- "How long is my probation?"
- "How many casual leaves do I get?"
- "What is the notice period for my grade?"

The agent answers **only** from your official policy documents and names the policy it used. When the documents don't cover a question, it says so and sends the person to HR.

## How it works

```
 Zoho People (HR source of truth)
        │  HR copies each published policy
        ▼
 Zoho WorkDrive folder "Policy Files"  ── weekly sync ──►  Zia Agent knowledge base
                                                                  │
                                                                  ▼
                                                   Zia Agent "Policy Agent"
                                                                  │
                                                     ┌────────────┼────────────┐
                                                     ▼            ▼            ▼
                                                Cliq bot     ChatKit widget  Agent API
```

## What's in this repo

| Path | Purpose |
|---|---|
| [docs/01-setup-guide.md](docs/01-setup-guide.md) | Step-by-step build: WorkDrive folder, knowledge base, agent, Cliq bot |
| [docs/02-workdrive-folder-standard.md](docs/02-workdrive-folder-standard.md) | Folder layout, file naming, file format, sync frequency |
| [docs/03-hr-maintenance-guide.md](docs/03-hr-maintenance-guide.md) | For HR: keeping files in step with Zoho People policies |
| [docs/04-testing-checklist.md](docs/04-testing-checklist.md) | How to test before and after every change |
| [docs/05-troubleshooting.md](docs/05-troubleshooting.md) | Known issues and fixes found in a real rollout |
| [docs/06-automating-with-mcp.md](docs/06-automating-with-mcp.md) | What Zoho MCP can and can't do, and how to connect it to any AI agent |
| [docs/07-browser-access-for-agents.md](docs/07-browser-access-for-agents.md) | Browser steps for AI agents where no API exists, with safety rules |
| [docs/08-intake-questionnaire.md](docs/08-intake-questionnaire.md) | Company and policy details to collect **before** building, so answers are accurate |
| [docs/09-zoho-people-integration.md](docs/09-zoho-people-integration.md) | Using Zoho People to collect policies, cross-check leave settings, and (optionally) give live answers |
| [docs/10-validation-results.md](docs/10-validation-results.md) | Results of running the runbook end to end on a real 13-policy set |
| [templates/intake/](templates/intake/) | Company profile and policy inventory templates |
| [templates/automation/](templates/automation/) | MCP client config example and a ready-to-paste agent runbook prompt with an intake interview |
| [templates/agent/](templates/agent/) | Copy-paste agent role, instructions, and rules |
| [templates/policy-document-template.md](templates/policy-document-template.md) | Standard structure for every policy file |
| [templates/sample-policy/](templates/sample-policy/) | A fictional example policy written to the standard |
| [templates/cliq-bot.md](templates/cliq-bot.md) | Cliq bot name, description, and settings |
| [templates/test-questions.csv](templates/test-questions.csv) | Test question set with expected behaviour |
| [templates/policy-register.csv](templates/policy-register.csv) | Tracker HR uses to keep WorkDrive and Zoho People aligned |

## Quick start

1. Collect company and policy details with [docs/08-intake-questionnaire.md](docs/08-intake-questionnaire.md). If you use Zoho People, see [docs/09-zoho-people-integration.md](docs/09-zoho-people-integration.md).
2. Read [docs/02-workdrive-folder-standard.md](docs/02-workdrive-folder-standard.md). Convert your policies to the standard in [templates/policy-document-template.md](templates/policy-document-template.md).
3. Upload them, plus your filled `Company Profile.md`, to one WorkDrive folder named `Policy Files`.
4. Follow [docs/01-setup-guide.md](docs/01-setup-guide.md) to create the knowledge base, the agent, and the Cliq bot.
5. Run [docs/04-testing-checklist.md](docs/04-testing-checklist.md).
6. Hand [docs/03-hr-maintenance-guide.md](docs/03-hr-maintenance-guide.md) to your HR team.

### Faster: let an AI agent do it

1. Connect Zoho MCP (Zia Agents tools) to your AI agent: [docs/06-automating-with-mcp.md](docs/06-automating-with-mcp.md).
2. Optional: give the agent browser access for the few UI-only steps: [docs/07-browser-access-for-agents.md](docs/07-browser-access-for-agents.md).
3. Optional: add read-only Zoho People tools so the agent can pre-fill company facts and find policy files: [docs/09-zoho-people-integration.md](docs/09-zoho-people-integration.md).
4. Paste [templates/automation/agent-runbook-prompt.md](templates/automation/agent-runbook-prompt.md) into the agent. It interviews you for company and policy details, prepares the documents, then builds, tests, and deploys. It asks you before anything risky.

You still need to prepare the policy files and, for company-wide rollout, get a Cliq admin to approve the bot.

## Requirements

- Zoho Zia Agents (Agent Studio) access for your organization
- Zoho WorkDrive (a folder that the agent owner can read)
- Zoho Cliq (an org admin is needed to publish the bot to everyone)
- Optional: Zoho People, if HR publishes policies there

## Design principles

1. **Grounded only.** The agent answers from the policy files, never from general knowledge.
2. **Always cite.** Every answer names the source policy.
3. **No judgment calls.** Exceptions and approvals go to HR or the manager.
4. **One source of truth.** Zoho People holds the official policy. WorkDrive holds the agent's copy. HR keeps them identical.
5. **Small, clear files.** One policy per file with clear headings. This makes retrieval more accurate.

## Contributing

Issues and pull requests are welcome, especially:

- Fixes when the Zoho UI changes
- Translated templates
- Extra test questions for common policy areas

## License

[MIT](LICENSE)
