# 03 — HR Maintenance Guide

For: HR team members who own company policies.

HR prepares and approves policy content; the agent owner validates and releases it. The live agent reads only its verified production folder. Prepare changes separately so weekly sync cannot publish them before testing.

## The golden rule

**Zoho People is the official policy. The WorkDrive copy must preserve its approved employee-facing rules while excluding confidential content.**

Coordinate the bot release with the official effective date. Redaction is intentional; do not restore excluded sections just to make the files identical. If redaction would change a rule's meaning, HR must supply a safe employee-facing version before release. If an effective change cannot be validated in time, restrict affected bot access and direct employees to the official policy until release passes.

## Where things live

| Place | What it holds | Who reads it |
|---|---|---|
| Zoho People → policies / organization files | The official, signed-off policy (often PDF), employee acknowledgments | Employees, auditors |
| WorkDrive → `Policy Files` folder | The agent's copy, in the standard format | The Policy Agent only |
| `local/policy-register.csv`, copied from the [template](../templates/policy-register.csv) | One row per policy: version, dates, owner, both locations | HR |
| `local/deployment-record.md`, copied from the [template](../templates/deployment-record.md) | Verified IDs, source revisions, redaction approval, test evidence, and release decision | HR and agent owner |

## When a policy changes

Follow these steps in order.

1. Get the policy approved and confirm its effective date and audience.
2. Prepare a copy under `local/policies/`, keeping the tracked templates unchanged. Preserve permitted wording and figures; update the current-version header and Version Control table. Keep scope and eligibility with any split-out topic.
3. **Repeat the confidentiality review on every change.** Remove salary details, individual cases, internal comments, and hidden metadata that the audience must not see. Compare against the previous redacted copy so excluded content is not reintroduced. HR signs off each upload and records the review privately in the deployment record.
4. Ask the agent owner to create a separate candidate WorkDrive folder containing the complete approved policy set, with the same policy file names. It must not be the folder connected to the live agent. Record its immutable folder ID and owner; restrict access to the approved maintainers.
5. Import the candidate as a new knowledge base document. Verify source identity, indexed versions, and contents against the inventory; create a candidate agent version and run the full [testing checklist](04-testing-checklist.md). Do not rely on the READY label alone. Future-effective content may be tested only in an isolated candidate; never attach it to an employee-facing integration early.
6. **Release only when every applicable required check passes**, HR discrepancies are resolved, the effective date has arrived, and the exact candidate is approved. Publish the official policy and switch enabled integrations to the tested version using the release steps below. The verified candidate folder becomes the new production source; record its ID and retain its file names. Do not copy untested edits into the old live folder.
7. Update the private policy register and deployment record with the deployed source folder/document IDs, versions, redaction approval, and verification time. Run post-release smoke tests. If they fail, restrict access or restore only a still-approved validated version.

## When a new policy is added

1. Prepare a private copy using the [policy document template](../templates/policy-document-template.md).
2. Follow the same approval, redaction, candidate testing, and release steps as a policy change.
3. Add it to the private inventory and policy register. Tell the agent owner to include its name in the candidate instructions and test both its facts and eligibility conditions before rollout.

## When a policy is retired

1. Record the retirement date and any replacement policy. Prepare a candidate folder without the retired file, and remove its name from the candidate instructions.
2. Import that candidate as a new document and test retrieval using the old title, distinctive phrases, and paraphrased questions. Check returned sources as well as answers: no retired chunks may be returned. A source-folder move or prompt edit alone does not prove index removal.
3. Release the verified candidate by the retirement date. If retirement is immediate and a clean candidate is not ready, have the owner restrict affected integrations until removal is verified; do not wait for weekly sync.
4. Confirm every enabled integration uses the new document/version and repeat retirement tests there. If removal cannot be established, keep access restricted and investigate.
5. Move retired source files to an archive outside the active folder, mark them Retired in the private register, and record removal evidence. Do not retain the old version as a rollback target if it would restore retired content. Clean up unused indexed documents only after checking all active dependencies.

## Urgent changes

For legal, compliance, or safety changes that must apply now:

1. Have the agent owner restrict affected integrations while the candidate is prepared. HR directs employees to the official source. Urgency does not waive redaction, identity verification, or tests.
2. Import the verified candidate folder as a new document rather than waiting for the weekly schedule. Wait for READY, verify indexed content, and test the exact candidate version as above.
3. Once all required checks pass and deployment is approved, deploy the exact tested version. Switch each enabled Cliq / ChatKit integration to that version and verify API, Cliq, and ChatKit mappings as applicable. Do not select an unrelated version labelled Latest.
4. Run smoke tests before restoring employee access. Record results and the effective source folder/document IDs.
5. After successful cutover, inventory dependencies on old documents. Delete them only with approval and only when no active integration or safe recovery version needs them. Do not keep obsolete folders syncing indefinitely; retire unused imports through the supported UI.

These same release checks apply to planned updates. A failed check means no rollout. See the [deployment record](../templates/deployment-record.md) for evidence and recovery requirements.

## Writing rules for the WorkDrive copy

- Use the [policy document template](../templates/policy-document-template.md) headings.
- Write numbers in full sentences: "Employees get **6 working days** of Casual Leave per calendar year."
- Give topics employees ask about often their own heading, or their own file. "Work From Home" is a common example.
- Use the words employees use, such as "WFH" or "resign".
- Don't paste scanned images or screenshots. The agent cannot read them.
- Don't add "draft", "TBD", or internal comments. The agent may quote them.

## Monthly review (15 minutes)

On the first working day of each month:

- [ ] Compare the policy register with Zoho People. Every version matches.
- [ ] Check that every file in `Policy Files` is listed in the register, and nothing extra is in the folder.
- [ ] In **Zia Agents → Knowledge Base**, check that `Policy Files` shows **Ready**, not Error.
- [ ] Verify the recorded source folder ID, indexed versions, last successful refresh, and absence of retired content; READY alone is insufficient.
- [ ] Check that redaction approval covers every current file and that no direct edit bypassed candidate testing.
- [ ] Ask the bot 3 questions from [the test set](../templates/test-questions.csv).
- [ ] Review the questions employees asked that the bot couldn't answer (agent **Observability** tab). Each one is a gap: either add the topic to a policy, or note it as "ask HR".

## Yearly review

- Re-read every policy for accuracy.
- Confirm the WorkDrive folder owner and the agent owner are still with the company.
- Re-run the full [testing checklist](04-testing-checklist.md).

## Who to call

| Problem | Contact |
|---|---|
| Wrong or outdated answer | HR policy owner, who checks the WorkDrive file |
| Bot not responding, sync error | Agent owner / Zoho admin |
| Employee can't find the bot in Cliq | Cliq admin (bot access level and approval) |
