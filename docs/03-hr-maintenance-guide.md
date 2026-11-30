# 03 — HR Maintenance Guide

For: HR team members who own company policies.

You don't need technical skills for this. You manage files in one WorkDrive folder. The agent reads that folder once a week.

## The golden rule

**Zoho People is the official policy. The WorkDrive folder is the agent's copy. They must say the same thing.**

If they differ, employees get wrong answers from the bot while the official policy says something else. Every policy change must update both places on the same day.

## Where things live

| Place | What it holds | Who reads it |
|---|---|---|
| Zoho People → policies / organization files | The official, signed-off policy (often PDF), employee acknowledgments | Employees, auditors |
| WorkDrive → `Policy Files` folder | The agent's copy, in the standard format | The Policy Agent only |
| [Policy register](../templates/policy-register.csv) | One row per policy: version, dates, owner, both locations | HR |

## When a policy changes

Follow these steps in order.

1. Get the new policy approved through your normal process.
2. **Publish in Zoho People** as usual. Ask employees to acknowledge it if your process requires that.
3. **Update the WorkDrive copy on the same day:**
   1. Open the matching file, such as `Leave Policy.md`, from the `Policy Files` folder.
   2. Change the text so it matches the new official policy exactly.
   3. Add a row to the **Version Control** table at the bottom of the file: version, what changed, effective date, prepared by, approved by.
   4. Save it with the **same file name**.
4. **Update the policy register**: new version number, date, and "WorkDrive updated = Yes".
5. **Wait for the weekly sync**, or follow "Urgent changes" below.
6. **After the sync, test.** Ask the bot one question about the changed rule. Check that the answer shows the new rule.

## When a new policy is added

1. Write it using the [policy document template](../templates/policy-document-template.md).
2. Publish it in Zoho People.
3. Upload it to the `Policy Files` folder.
4. Add a row to the policy register.
5. **Tell the agent owner.** They add the policy's name to the policy list in the agent's instructions. The agent uses that list to know which topics exist.
6. After the next sync, test it with 2–3 questions.

## When a policy is retired

1. Move the file from `Policy Files` to `Archive`. Don't just rename it inside the folder.
2. Mark it "Retired" in the policy register.
3. Tell the agent owner to remove it from the policy list in the instructions.

## Urgent changes

For legal, compliance, or safety changes that must apply now:

1. Update Zoho People and the WorkDrive file as above.
2. Ask the agent owner to load the change now. At the time of writing, the Knowledge Base has no manual re-sync button. Instead:
   1. Import the same `Policy Files` folder again as a new knowledge base document, with **Weekly** sync (Knowledge Base → Upload Files → Zoho WorkDrive).
   2. Wait for **Ready**. For about 15 files this took about 6 minutes.
   3. Create a new agent version that uses the new document, test it, and deploy it.
   4. Switch **Runs on** for Cliq Chatbot and ChatKit to the new version.
   5. Delete the old knowledge base document, so there are not two weekly syncs of the same folder.
3. Test the bot within the hour.
4. Until the test passes, tell employees in Cliq to read the official policy in Zoho People.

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
