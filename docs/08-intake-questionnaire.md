# 08 — Intake Questionnaire

**Collect this before you build.** Most wrong answers trace back to missing company context, not to the model.

Agents should first read [11-agent-start-here.md](11-agent-start-here.md). Its structured `local/setup.json` records setup settings and target IDs; this questionnaire supplies the policy/company details and provenance. Use `python scripts/setup.py init` for private scaffolding and `validate --stage intake` to list missing required inputs, or follow the manual equivalent. Local validation does not replace HR confirmation.

An AI agent building the Policy Agent must ask these questions first (see [../templates/automation/agent-runbook-prompt.md](../templates/automation/agent-runbook-prompt.md)). A human builder should fill them in too.

Copy the templates into the ignored `local/` directory before filling them. Keep tracked templates unchanged. Verify outputs are ignored and not tracked; `.gitignore` cannot protect files already tracked by Git. The answers go into two private files:

1. `local/intake/company-profile.md`, copied from [the profile template](../templates/intake/company-profile.md). Upload only its approved, redacted copy as `Company Profile.md`; remove UNKNOWN entries, unresolved placeholders, and comments from that upload copy.
2. `local/intake/policy-inventory.csv`, copied from [the inventory template](../templates/intake/policy-inventory.csv): one row per policy document. Keep this inventory private; do not upload it to the knowledge base.

Store converted policies under `local/policies/`, filled agent prompts under `local/agent/`, and the [deployment record](../templates/deployment-record.md) at `local/deployment-record.md`. Never put credentials in these records. Keep unresolved intake answers privately even when omitted from the upload copy.

If Zoho People is connected, pre-fill what you can from it, then ask the human to confirm. See [09-zoho-people-integration.md](09-zoho-people-integration.md).

## Section A — Company profile

| # | Question | Why it matters | Can Zoho People pre-fill it? |
|---|---|---|---|
| A1 | Legal company name and the short name employees use | Answers and citations use the right name | Partly (entity) |
| A2 | Zoho data center (`.com`, `.in`, `.eu`, ...) | All URLs and MCP endpoints | No |
| A3 | Office locations, with city and country | Holidays and some rules differ by location | Yes: `people_getLocationDetails` |
| A4 | Departments | "Who is my HR partner?" type questions | Yes: `people_getDepartmentDetails` |
| A5 | Grade or level structure, such as M1–M5, and what each grade means | Notice period and entitlements often depend on grade | Partly |
| A6 | Employment types: permanent, probation, contract, intern | Many rules differ by type | Partly |
| A7 | Working days, working hours, time zone | Common new-joiner questions | Partly (shifts) |
| A8 | Holiday list per location for this year | "Is X a holiday?" | Yes: `people_listholidays` |
| A9 | Leave types configured: names, codes (CL, EL, SL, LWP), paid or unpaid | Must match the Leave Policy text | Yes: `people_fetchLeaveTypes`, `people_fetchLeaveTypeDetails` |
| A10 | HR contacts: name or role, Cliq channel, email | The fallback answer must point somewhere real | No |
| A11 | Escalation path for grievances or POSH | Sensitive questions need the right contact | No |
| A12 | Internal glossary: abbreviations employees use | Retrieval matches employee wording | No |
| A13 | Approximate headcount and expected bot users | Rollout and Cliq access level | Partly |

## Section B — Policy documents

Ask for each policy, and record it in the inventory CSV:

| # | Question |
|---|---|
| B1 | Where do the policies live today? Zoho People → Files, WorkDrive, local Word or PDF, intranet, email attachments? |
| B2 | List every policy: official title, current version, effective date, owner |
| B3 | Is this the latest **approved** version? Are any drafts mixed in? |
| B4 | Who does each policy apply to: all, specific locations, grades, or employment types? |
| B5 | File format of each: text PDF, scanned PDF, Word, other? (Scanned PDFs must be retyped.) |
| B6 | Does any policy contain confidential sections that employees must not see, such as salary bands or investigation details? These must be removed from the agent's copy. |
| B7 | Are any changes approved but not yet effective? Record the date. Test them only in an isolated candidate; never attach them to an employee-facing integration early. |
| B8 | Which topics live inside a bigger policy but get asked about on their own, such as WFH inside Leave or holidays inside Leave? Plan to split these out or give them clear headings. |
| B9 | Are there policies in other languages? Is the bot expected to answer in those languages? |

## Section C — Scope and behaviour

| # | Question | Default if unanswered |
|---|---|---|
| C1 | Who is the bot for: new joiners only, or all employees? | All employees |
| C2 | Cliq access level for rollout: Personal pilot, Organization, or Team? | Personal pilot first |
| C3 | Topics the bot must **never** answer, such as salary figures, individual disciplinary cases, or legal advice | Salary and individual cases |
| C4 | Should the bot show **live personal data** from Zoho People, such as the user's own leave balance or upcoming holidays? | No; policy text only |
| C5 | Answer language(s) | English |
| C6 | What should the "not in knowledge base" reply say, and which contact should it give? | "Please check with HR" |
| C7 | Who owns the agent technically, and who owns the content (HR)? | Must be named |
| C8 | Which shared account owns the WorkDrive folder and the knowledge base import? | Must be a shared HR or service account, not a person |

## Section D — Cross-checks before build

Do these after collecting A–C:

- [ ] Every leave type in Zoho People (A9) appears in the Leave Policy with the same name and count. List any mismatch for HR to resolve. **Do not choose a value yourself.**
- [ ] The holiday list (A8) matches any holiday section in the policies.
- [ ] Grade names used in policies (A5) match the grade names in Zoho People.
- [ ] Every policy in the inventory has an owner and an effective date.
- [ ] Confidential sections (B6) are removed from the agent's copies.
- [ ] The redacted copy of every file is approved for the entire bot audience. Record reviewer and date privately, and repeat this check on every update.
- [ ] Target organization, agent, source folder, and knowledge base document IDs are verified and recorded before attaching documents; names alone are insufficient.
- [ ] HR has signed off the inventory.

## Common catches

Found when the runbook was run against a real 13-policy set:

- **Placeholder version rows.** Every policy had a "1.1 First Modification" row with no date or approver. Ask which version is current.
- **Undefined codes.** A grade table used codes (for example S1, S2) defined nowhere else. Ask what they mean.
- **No real HR contact.** The policies said only "contact HR", with no channel or email. The fallback reply needs a real destination.
- **Data lives somewhere unexpected.** The Leave Policy said the leave balance shows in Zoho Payroll, not Zoho People. Check before planning live data.
- **Builder inventions.** Even the builder can "helpfully" expand abbreviations from general knowledge. Every glossary line must come from a document or HR.

## How the AI agent should ask

- Ask in the order A, B, C. Ask one section at a time, not all 30 questions at once.
- Pre-fill from Zoho People where you can, and show the values for confirmation. Never assume they are current.
- If an answer is unknown, write `UNKNOWN — ask <owner>` in the profile. Don't guess.
- Don't build the agent until A1, A2, A10, B1, B2, C1, C3, C4, and C8 are answered.
