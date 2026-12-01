# 06 — Automating the Build with MCP

You can connect an AI coding agent to Zoho through **MCP** (Model Context Protocol). The agent then builds, tests, and updates the Policy Agent for you through API calls instead of clicks.

This works with any MCP-compatible client: desktop AI assistants, AI code editors, CLI agents, or your own agent framework.

For capability discovery, required intake fields, private scaffolding, and a workflow without MCP, start with [11-agent-start-here.md](11-agent-start-here.md). Inspect the actual connected tool schemas before execution; names below are reference names and may be exposed differently by your client. Missing tools require a verified supported alternative or a human handoff, not a guessed API call.

## What MCP can and cannot do

Tool names below are from the **Zia Agents** toolset in Zoho MCP at the time of writing.

### Can do (no clicking)

| Task | MCP tool(s) |
|---|---|
| Find your org ID | `ZiaAgents_listOrgs` |
| List agents, read one agent and its versions | `ZiaAgents_listAgents`, `ZiaAgents_getAgent`, `ZiaAgents_getAgentVersion`, `ZiaAgents_listAgentVersions` |
| List and inspect knowledge base documents | `ZiaAgents_listDocuments`, `ZiaAgents_getDocument` |
| Import **one** WorkDrive file with a sync schedule | `ZiaAgents_importWorkdriveFile` (`syncPeriodicity`: `weekly`) |
| Delete a knowledge base document | `ZiaAgents_deleteDocument` |
| Search the knowledge base directly to debug retrieval | `ZiaAgents_queryKnowledgeBase` |
| Create a new agent | `ZiaAgents_createAgent` |
| Change instructions, role, rules, documents, or model | `ZiaAgents_createAgentVersion` (always pass `sourceVersionId`) |
| Rename or re-describe an agent | `ZiaAgents_updateAgent` |
| Run test questions against any version, before deploying | `ZiaAgents_testAgent` |
| Deploy a version | `ZiaAgents_deployAgent` (`deploymentType`: `dreconnection`) |
| Check which version each integration (API, Cliq, ChatKit) runs | `ZiaAgents_getAgentIntegrations` |
| Read conversations and usage | `ZiaAgents_listAgentSessions`, `ZiaAgents_getSessionMessages`, `ZiaAgents_getAgentStats` |

### With Zoho People tools added (read-only)

| Task | MCP tool(s) |
|---|---|
| List policy files stored in Zoho People | `people_getAllFiles` |
| Pre-fill locations, departments, holidays | `people_getLocationDetails`, `people_getDepartmentDetails`, `people_listholidays` |
| Cross-check leave types and quotas against the Leave Policy | `people_fetchLeaveTypes`, `people_fetchLeaveTypeDetails` |

See [09-zoho-people-integration.md](09-zoho-people-integration.md), including the list of tools you must **never** add.

### Cannot do (needs the browser or a human)

| Task | Why | Where |
|---|---|---|
| Import a WorkDrive **folder** with sync | No folder import endpoint | Knowledge Base → Upload Files → Zoho WorkDrive |
| List WorkDrive folder contents | Not in the Zia Agents toolset | WorkDrive web, or the Zoho WorkDrive MCP toolset if you add it |
| Set temperature or other model parameters | Not exposed anywhere | Not available. Use instructions and rules instead |
| Create the Cliq bot | No endpoint | Agent → Integrate → Cliq Chatbot |
| Switch Cliq / ChatKit to a new version ("Runs on") | Deploy doesn't move integrations | Agent → Integrate → Runs on |
| Approve an Organization-level Cliq bot | Needs a Cliq org admin | Cliq Admin Panel |
| Allow the bot's account-access prompt in Cliq | Per-user consent | Each user, on first message |

See [07-browser-access-for-agents.md](07-browser-access-for-agents.md) for automating the browser steps.

## Connect Zoho MCP

### 1. Create an MCP server in Zoho

1. Sign in to the Zoho MCP console for your data center (for example `mcp.zoho.com` or `mcp.zoho.in`).
2. Create a new MCP server, for example `policy-agent-builder`.
3. Add tools from **Zia Agents**. Add all the tools listed in the "Can do" table above.
4. Optional: add **Zoho WorkDrive** tools so the agent can list folder contents and file IDs.
5. Optional but recommended if you use Zoho People: add the **read-only** Zoho People tools listed in [09-zoho-people-integration.md](09-zoho-people-integration.md).
6. Authorize the connection with the Zoho account that owns the agent.
7. Copy the server URL. It looks like:

```
https://<server-name>-<id>.zohomcp.<dc>/mcp/<secret-key>/message
```

> **Security:** the URL contains a secret key. Anyone with the URL can act as your Zoho account within the tools you added. Do not commit it to Git, do not paste it in chat channels, and rotate it in the Zoho MCP console if it leaks. Add only the tools you need.

### 2. Add it to your MCP client

Most clients accept a JSON config like the one in [../templates/automation/mcp-config.example.json](../templates/automation/mcp-config.example.json):

```json
{
  "mcpServers": {
    "zia-agents": {
      "type": "http",
      "url": "${ZOHO_MCP_URL}"
    }
  }
}
```

- Store the real URL in an environment variable (`ZOHO_MCP_URL`) or your client's secret store, if your client supports variable expansion.
- If your client does not expand variables, keep the config file out of Git (add it to `.gitignore`).
- Some clients call the transport `streamable-http` instead of `http`. Check your client's docs.

### 3. Verify

Ask your agent: *"Call ZiaAgents_listOrgs and list my Zia Agents."*
You should see your org ID (`zsoId`) and your agents. Every other call needs that org ID in the `X-ZIAAGENTS-ORG` header.

## Automated build flow

Give your agent [../templates/automation/agent-runbook-prompt.md](../templates/automation/agent-runbook-prompt.md). It verifies target IDs and content, requires passing release checks, and asks for the approvals specified in the runbook. Store filled templates and evidence under ignored `local/`, keeping repository templates unchanged.

```
 1. listOrgs ............................... verify intended organization ID
 2. listAgents ............................. verify approved agent ID and audience
 3. [browser] import candidate folder ...... verify immutable source ID and owner
 4. listDocuments / getDocument ............ READY plus source and indexed-content verification
 5. createAgent or createAgentVersion ...... role + instructions + rules + folder document ID
 6. testAgent × every row of test-questions.csv
 7. queryKnowledgeBase ..................... for each failed "hidden topic", see what retrieval returns
 8. fix instructions → createAgentVersion → repeat 6–7
 9. deployAgent ............................ only approved passing version, unchanged source
10. getAgentIntegrations ................... confirm which version API, Cliq, ChatKit run
11. [browser] create Cliq bot / switch "Runs on" to the new version
12. getAgentIntegrations ................... confirm all integrations show the new version
```

## Rules that save time

- **Always read before you write.** Read the recorded approved baseline with `getAgentVersion`, then copy required fields into `createAgentVersion`. Review copied tools and authentication against the allowlist; do not inherit an unreviewed latest draft. Missing fields are not inherited.
- **Documents must be READY and verified.** Check source folder identity, owner, organization, audience, inventory, and retrieved versions; READY alone does not establish freshness. Re-import the verified folder if identity or freshness cannot be established.
- **Pass the folder's document ID**, not the individual file IDs, so new files are included after each sync.
- **Test before deploy.** `testAgent` takes `X-ZIAAGENTS-AGENT-VERSION-ID`, so you can test a version that isn't live.
- **Fail closed on release checks.** FAIL or NOT RUN blocks deployment. Follow [04-testing-checklist.md](04-testing-checklist.md) and record evidence in a private copy of [deployment-record.md](../templates/deployment-record.md). Re-test after candidate changes.
- **Check answers against the source file**, not against what sounds right.
- **Deploy does not move integrations.** Always finish with `getAgentIntegrations`.
- **Deleting is permanent.** `deleteDocument` and `deleteAgent` can't be undone. Have the agent ask before calling them.
