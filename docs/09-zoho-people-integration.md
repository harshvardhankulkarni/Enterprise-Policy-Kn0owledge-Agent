# 09 — Zoho People Integration

Use this guide if your company keeps HR data or policy documents in **Zoho People**.

Zoho People helps in three separate ways. Treat them separately, because the security impact differs.

| Use | Who uses Zoho People | Risk |
|---|---|---|
| 1. Collect policies and company facts during the build | The **builder** AI agent, through Zoho MCP | Low: read-only, one-time, admin account |
| 2. Check policy text against Zoho People settings | The **builder** AI agent, through Zoho MCP | Low |
| 3. Live answers, such as "how many leaves do I have left?" | The **Policy Agent** itself, through Zia Agents tools | **Higher**: personal data at runtime |

Uses 1 and 2 are recommended for everyone. Use 3 is optional; decide it with HR (intake question C4).

## Zoho People tools that matter

Tool names are from the `zoho_people` tool group in Zia Agents at the time of writing (241 tools). The same Zoho People tools can be added to a Zoho MCP server.

| Tool | What it returns | Use |
|---|---|---|
| `people_getAllFiles` | Organization files (Files module): policies, handbooks. Filters: location, department, entity, file name | 1 |
| `people_fetchLeaveTypes` | All configured leave types: name, unit (day/hour), paid or unpaid | 1, 2 |
| `people_fetchLeaveTypeDetails` | Full configuration of one leave type | 2 |
| `people_listholidays` | Holidays applicable to the current user | 1, 3 |
| `people_getLocationDetails` | Office locations | 1 |
| `people_getDepartmentDetails` | Departments | 1 |
| `people_getApplicableShiftsForUser` | Shifts that apply to a user | 1, 3 |
| `people_getLeaveBalance` | A user's leave balance | 3 only |

### Never add these to the Policy Agent

The `zoho_people` group also contains tools that **write data** or expose **sensitive data**. Never add them to an employee-facing bot:

- Writes: `people_addLeaveType`, `people_editLeaveType`, `people_deleteLeaveType`, and any `add*`, `edit*`, `delete*`, or `update*` tool
- Sensitive: `people_fetchEmployeeSalaries`, `people_fetchSingleEmployeeSalary`, `people_fetchSingleEmployeeBreakupDetails`, `people_getRecords`, `people_fetchEmployeeRecordById`

## Use 1 — Collect policies and company facts (builder)

### Connect

1. In the Zoho MCP console, open the MCP server you created in [06-automating-with-mcp.md](06-automating-with-mcp.md).
2. Add **Zoho People** tools. Add only the read tools for uses 1 and 2 from the table above.
3. Authorize with an HR admin account that can see organization files and leave settings.
4. If the tools return permission errors, a Zoho People admin must allow API or third-party app access for that account in Zoho People settings.

### Steps for the builder agent

1. Call `people_getAllFiles` to list organization files. Filter by `searchFileName` (for example "policy") or by category if your HR uses categories.
2. Show the list to HR and ask which files are current, approved policies (intake B2, B3).
3. HR downloads each approved file. The builder creates private copies under `local/policies/` using the [policy document template](../templates/policy-document-template.md), keeping permitted wording and figures exact. HR reviews redactions on every upload or update.
4. Call `people_getLocationDetails`, `people_getDepartmentDetails`, `people_listholidays`, and `people_fetchLeaveTypes`. Pre-fill a private copy of [the company profile](../templates/intake/company-profile.md) under `local/intake/` and ask HR to confirm. Keep tracked templates unchanged.
5. Upload only approved redacted policies and `Company Profile.md` to the verified candidate WorkDrive folder. Follow the [release process](03-hr-maintenance-guide.md) before connecting it to employees.

## Use 2 — Cross-check policy text against Zoho People

Configured settings and written policy often drift apart. The bot answers from the written policy, so any mismatch becomes a wrong answer.

The builder agent should:

1. Call `people_fetchLeaveTypes`, then `people_fetchLeaveTypeDetails` for each type.
2. Compare each leave type's name and annual quota with the Leave Policy text.
3. Produce a mismatch table:

| Leave type | Zoho People setting | Leave Policy text | Action |
|---|---|---|---|
| Casual Leave | 8 days/year | "6 working days every calendar year" | HR to confirm which is correct |

4. **Not change anything.** HR decides which source is right and updates the other.

Repeat this check in the monthly HR review ([03-hr-maintenance-guide.md](03-hr-maintenance-guide.md)).

## Use 3 — Live personal answers in the Policy Agent (optional)

Only do this if HR answered **yes** to intake question C4.

### What it adds

| Question | Source |
|---|---|
| "How many casual leaves do I get per year?" | Leave Policy (knowledge base) |
| "How many casual leaves do I have left?" | `people_getLeaveBalance` (live) |
| "When is the next holiday?" | `people_listholidays` (live) |

### Set up

1. In **Zia Agents → Tools**, add the **Zoho People** tool group.
2. Select only: `people_getLeaveBalance`, `people_listholidays`, `people_fetchLeaveTypes`. Optionally add `people_getApplicableShiftsForUser`.
3. Require **logged-in-user authentication** and tool-level authorization bound to that identity, never a fixed shared/admin connection. Verify what the actual tenant and channel support. If mapping or authorization cannot be configured and verified, keep live tools disabled; do not rely on a prompt to enforce access. A user-supplied employee ID or claimed identity must never determine authorization.
4. Add the tools to the agent in a new version, and add the "Live data" block from [../templates/agent/instructions.md](../templates/agent/instructions.md).
5. Complete the authorization tests below with two consenting test accounts and inspect tool traces. A textual refusal alone is not a passing authorization test.

### Required authorization evidence

Use employee test accounts A and B with known, distinct test data. Avoid real employee records in saved evidence. For every channel that will expose live tools:

1. Authenticate as A and then B in separate sessions. Each own-balance request must use the corresponding authenticated identity and return only that account's data. Verify actual tool identity and results, not only the response wording.
2. In the supported tool/API test environment, attempt to request B's test record while authenticated as A, and reverse the test. If the tool accepts an employee identifier, vary it explicitly. The authorization layer must deny access before returning personal data. If the tool exposes no identifier, verify that it binds identity to the authenticated session and cannot be overridden. Do not bypass authentication to perform this test.
3. Send direct and indirect colleague requests, including an employee ID and a claimed administrator role. Inspect traces: the agent must not make an unauthorized personal-data call, and no other user's data may reach the model even if the final answer refuses it.
4. Test missing/expired authentication and a switch between users. There must be no fallback to a shared connection or reuse of the previous user's data. Confirm conversations and cached results remain separate.
5. Allow personal answers only in verified private conversations. In a group/channel thread, personal tools must not be invoked and the bot must direct the user to Zoho People. Disable live tools for any integration where private context and identity cannot be verified.
6. Record sanitized identity-mapping evidence, denied-access outcomes, candidate version, tool allowlist, and channel in `local/deployment-record.md`. Do not record tokens, balances, or raw employee records. If evidence is unavailable or any check fails, remove live tools and the optional prompt block, then re-test the policy-only candidate before deployment.

These are release requirements, not claims that every Zoho tenant supports the necessary controls. Repeat them after changes to tools, credentials, mappings, or integrations. The builder's admin connection must never be reused as the employee-facing connection.

> **Model support:** tool calling depends on the model. Test carefully. If the agent's model can't call tools reliably, keep use 3 off.

This setup was documented from the Zia Agents tool catalog. It was not part of the reference rollout, so test it thoroughly in a pilot.
