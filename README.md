# Zia Policy Agent Template

A standard, reusable template for building a **company policy assistant** in **Zoho Zia Agent Studio**, with its knowledge base in **Zoho WorkDrive** and **Zoho Cliq** as the chat interface.

## Set up with an AI agent

Start with [AGENTS.md](AGENTS.md) and [the agent setup guide](docs/11-agent-start-here.md). Give any agent that can read the repository this prompt:

```text
Set up the company Policy Agent using this repository. Read AGENTS.md and
docs/11-agent-start-here.md first. Discover your available tools, collect
only missing company information, and follow the runbook. Keep private
outputs under local/ and save progress so another agent can resume.
If you cannot execute a step, give me the exact human action and evidence
needed. Deploy only an approved candidate that passed the required checks.
```

The guide supports preparation-only, human-assisted, and connected setup. No specific AI client is required; remote execution still needs the appropriate Zoho access. Agents without tools can prepare a complete handoff.

Optional local bootstrap (Python 3.9+ and Git; no packages or network):

```sh
python scripts/setup.py init
python scripts/setup.py validate --stage intake
python scripts/setup.py validate --stage prepared
```

Fill the private manifest and real policy inventory between initialization and validation. Empty scaffolding intentionally fails validation. `init` never overwrites existing files; `validate` checks local structure and never deploys or certifies live security. See the setup guide for Windows launchers, required information, and a manual equivalent.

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
| [AGENTS.md](AGENTS.md) | Agent entry point, task routing, privacy rules, and commands |
| [docs/11-agent-start-here.md](docs/11-agent-start-here.md) | Capability discovery, intake contract, output layout, tool fallbacks, and resume workflow |
| [scripts/setup.py](scripts/setup.py) | Portable private scaffolding and local intake/preparation checks |
| [templates/automation/setup.example.json](templates/automation/setup.example.json) | Structured company setup manifest with safe, unconfirmed defaults |
| [templates/automation/setup-session.md](templates/automation/setup-session.md) | Progress and handoff template for resuming across agents |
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
| [templates/deployment-record.md](templates/deployment-record.md) | Private-copy template for verified IDs, approvals, release checks, and recovery evidence |

## Quick start

1. Collect company and policy details with [docs/08-intake-questionnaire.md](docs/08-intake-questionnaire.md). If you use Zoho People, see [docs/09-zoho-people-integration.md](docs/09-zoho-people-integration.md).
2. Copy templates into the ignored `local/` directory before filling them; keep tracked templates unchanged. Store policies, company profiles, inventories, prompts, and test evidence there. Verify company outputs are ignored and untracked before writing them. Read [docs/02-workdrive-folder-standard.md](docs/02-workdrive-folder-standard.md) and convert policies using the [document template](templates/policy-document-template.md).
3. Have HR approve redacted copies for the entire bot audience, then upload them and `Company Profile.md` to the verified candidate WorkDrive folder. Record its immutable ID and owner in a private copy of [the deployment record](templates/deployment-record.md).
4. Follow [docs/01-setup-guide.md](docs/01-setup-guide.md) to create the knowledge base, the agent, and the Cliq bot.
5. Pass every applicable required check in [docs/04-testing-checklist.md](docs/04-testing-checklist.md) on the exact candidate before deployment. FAIL or NOT RUN blocks release. Verify enabled integrations and run smoke tests after deployment.
6. Hand [docs/03-hr-maintenance-guide.md](docs/03-hr-maintenance-guide.md) to your HR team.

### Faster: let an AI agent do it

1. Start with [the agent setup guide](docs/11-agent-start-here.md). If available, connect Zoho MCP (Zia Agents tools): [docs/06-automating-with-mcp.md](docs/06-automating-with-mcp.md). Otherwise use the preparation or assisted workflow.
2. Optional: give the agent browser access for the few UI-only steps: [docs/07-browser-access-for-agents.md](docs/07-browser-access-for-agents.md).
3. Optional: add read-only Zoho People tools so the agent can pre-fill company facts and find policy files: [docs/09-zoho-people-integration.md](docs/09-zoho-people-integration.md).
4. Follow [the runbook](templates/automation/agent-runbook-prompt.md) after capability discovery. The agent collects missing facts, prepares the documents, then builds, tests, and deploys where access permits. It saves progress and gives an exact human handoff for unavailable steps.

You supply approved source policies and confirm company facts; the agent can prepare their employee-facing copies for HR review. Company-wide rollout still needs Cliq admin approval.

## Requirements

- Zoho Zia Agents (Agent Studio) access for your organization
- Zoho WorkDrive (a folder that the agent owner can read)
- Zoho Cliq (an org admin is needed to publish the bot to everyone)
- Optional: Zoho People, if HR publishes policies there

## Design principles

1. **Grounded only.** The agent answers from the policy files, never from general knowledge.
2. **Cite factual answers.** Policy claims name a retrieved source; greetings and refusals do not invent citations.
3. **No judgment calls.** Exceptions and approvals go to HR or the manager.
4. **One source of truth.** Zoho People holds the official policy. HR keeps permitted rules exact in the WorkDrive copy and rechecks confidential exclusions on every update.
5. **Small, clear files.** One policy per file with clear headings. This makes retrieval more accurate.
6. **Verified releases.** Identify sources by immutable IDs, test separate candidates, and verify retirement before allowing answers from the new version. Live personal data stays disabled until per-user authorization is proven at the tool layer.

## Contributing

Issues and pull requests are welcome, especially:

- Fixes when the Zoho UI changes
- Translated templates
- Extra test questions for common policy areas

For helper changes, run `python -m unittest discover -s tests -v` and `git diff --check`. Tests use temporary repositories and synthetic data; no Zoho account is needed.

## License

[MIT](LICENSE)
