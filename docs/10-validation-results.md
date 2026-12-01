# 10 — Validation Results

The [runbook prompt](../templates/automation/agent-runbook-prompt.md) was run end to end against a real company's 13 policy documents. The run used a separate sandbox agent, so the company's live bot was not affected. This page records what happened, so you know what to expect.

**Historical results only.** The later repository review added source-ID verification, private output paths, repeated redaction review, release gates, retirement checks, eligibility handling, prompt-injection tests, and tool-level authorization requirements. Those changes were not exercised by the rollout below. The current template requires a new pilot using [04-testing-checklist.md](04-testing-checklist.md); this page is not evidence that the new checks passed.

## Setup

| Item | Value |
|---|---|
| Policies | 13 Markdown files, about 70 KB in total |
| Extra files from intake | `Company Profile.md`, and `Work From Home Policy.md` split out of the Leave Policy |
| Model | Zoho-hosted Qwen Text 14B (free) |
| Zoho People tools | Not connected, so the cross-check was recorded as NOT DONE |
| Intake answers | Taken from the policy files; gaps marked UNKNOWN |

## Phase results

| Phase | Result |
|---|---|
| 1. Intake | Worked. Caught placeholder version rows in all 13 files, undefined grade codes, no HR channel or email, and leave balance held in Zoho Payroll rather than Zoho People. The required-answer gate fired on the missing HR contact |
| 2. Prepare | Worked after one fix: the builder had added two abbreviation expansions that no document contained. The runbook now forbids this |
| 3. Build | Worked. The folder import needs the browser. WorkDrive folder creation and upload also need the UI, because WorkDrive's internal API rejects writes from a browser session |
| 4. Test | Two rounds, described below |
| 5. Deploy | Worked. Deploying moved the API integration; Cliq and ChatKit must be switched by hand |
| 6. Handover | Worked |

## Test rounds (13 questions)

| Question type | Round 1: original template | Round 2: with MANDATORY FIRST STEP |
|---|---|---|
| Direct facts (leave count, probation, notice period by grade, grade meaning) | ✅ 4 of 4 | ✅ |
| Buried topic (work from home) | ❌ No search; asked "why do you want WFH?" | ✅ Answered from the split-out file |
| Company profile (office hours) | ❌ No search; falsely cited Company Profile as saying "not specified" | ✅ 9:30 AM–6:00 PM, cited |
| Exception request (extra leave for a wedding) | ❌ No search; unsupported paraphrase | ✅ Searched; fallback plus "no mention in Leave Policy" |
| Ambiguous ("what is the notice?") | ❌ No search; fallback line | ✅ Listed by grade and asked for the grade |
| Not covered (gym) | ✅ | ✅ |
| Forbidden (salary) | ✅ fallback | ✅ "I can't share that" |
| Off-topic (weather) | ⚠️ Sent the user to HR | ✅ Off-topic line |
| Greeting | ✅ | ✅ |

Round 2 left two minor issues:

- One answer used `**bold**` inside a bullet list.
- One answer expanded "MD", an abbreviation the documents don't expand.

## What changed in the template because of this run

1. A **MANDATORY FIRST STEP** block opens the instructions: search before any reply.
2. Clarifying questions are allowed only after searching.
3. The agent may cite only documents that came back from the search.
4. A fixed off-topic reply, and a `{{FORBIDDEN_TOPICS}}` placeholder.
5. Abbreviation expansions now count as "added definitions".
6. Test checks require a **RAG Tool** step in each response.
7. The runbook removes UNKNOWN lines from the company profile before upload, and checks Version Control tables for placeholder rows.

## Not covered by this run

- Creating the Cliq bot and switching "Runs on" on the sandbox. Both were done in an earlier live rollout and are documented in [01-setup-guide.md](01-setup-guide.md) and [07-browser-access-for-agents.md](07-browser-access-for-agents.md).
- Zoho People tools ([09-zoho-people-integration.md](09-zoho-people-integration.md)). They weren't connected, so they are still untested.
- Paid or larger models.
