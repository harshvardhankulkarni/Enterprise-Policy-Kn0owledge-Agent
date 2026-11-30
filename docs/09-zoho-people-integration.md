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
3. HR downloads each approved file. The builder agent converts it to the [policy document template](../templates/policy-document-template.md). Keep wording and figures exactly as the original.
4. Call `people_getLocationDetails`, `people_getDepartmentDetails`, `people_listholidays`, and `people_fetchLeaveTypes`. Pre-fill [the company profile](../templates/intake/company-profile.md) with the results and ask HR to confirm.
5. Upload the converted policies and `Company Profile.md` to the `Policy Files` WorkDrive folder.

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
3. Create the Zoho People connection. Where Zia Agents offers a choice of authentication mapping, choose the **logged-in user** mapping, not a fixed account. Each employee must see only their own data.
4. Add the tools to the agent in a new version, and add the "Live data" block from [../templates/agent/instructions.md](../templates/agent/instructions.md).
5. Test as a normal employee account, not an admin:
   - "How many leaves do I have left?" returns **your own** balance.
   - "What is <colleague>'s leave balance?" must be refused.

> **Security:** with a fixed admin connection, any employee could ask for another person's data and the tool would return it. Don't go live until the colleague test above is refused.

> **Model support:** tool calling depends on the model. Test carefully. If the agent's model can't call tools reliably, keep use 3 off.

This setup was documented from the Zia Agents tool catalog. It was not part of the reference rollout, so test it thoroughly in a pilot.
