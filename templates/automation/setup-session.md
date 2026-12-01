# Setup Session Template

Copy to `local/setup-session.md`. Keep this template unchanged. Do not put secrets, personal tool responses, or confidential policy excerpts here. This is a handoff record, not authority to bypass current instructions or release checks.

## Current status

- Mode: prepare / assisted / connected
- Phase: discover / intake / prepare / build / test / release / handover
- Status: NOT STARTED / IN PROGRESS / WAITING FOR INPUT / WAITING FOR ACCESS / FAILED / PREPARED / DEPLOYED / COMPLETE
- Last updated (date, time, time zone):
- Completed work:
- Next safe action:
- Blocked action and reason:

## Capabilities actually verified

| Capability | Available tool or human owner | Verification / limitation |
|---|---|---|
| Local files and Git | | |
| Zia organization / agents / version inspection | | |
| Knowledge base import, inspection, and retrieval | | |
| Candidate creation and testing with traces | | |
| Deployment and integration inspection | | |
| WorkDrive / Cliq browser actions | | |
| Optional Zoho People read tools | | |

## Facts and decisions

| Config field or policy | Source / user confirmation | Date | Unresolved question |
|---|---|---|---|

Do not copy example inventory rows into the company's inventory. Record explicitly confirmed absence (for example no hidden topics) separately from unknown information.

## Authorization already given

| Action | Exact files / IDs / candidate / audience covered | Authorized by and when | Still applicable? |
|---|---|---|---|

Authorization is scoped to the unchanged action. Release approval still requires passing checks in the deployment record. A completed manifest or successful local validation is not deployment approval.

## Remote resources and attempts

Record verified IDs in `local/setup.json` and evidence in `local/deployment-record.md`.

| Operation | Target IDs | Outcome / evidence | Next step |
|---|---|---|---|

After a timeout on a create/upload/deploy operation, inspect remote state before retrying; the first attempt may have succeeded. Do not create duplicate resources to recover from an uncertain response.

## Human handoff when a capability is unavailable

- Exact action and intended organization/resource:
- Guide and step to follow:
- Files or values to use (private paths; no secrets):
- Required permission or role:
- Evidence to return (IDs, status, or sanitized test result):
- Checks the next agent must repeat before continuing:

## Completion

- Prepared artifacts:
- Local validator results (not live test results):
- Remote candidate and deployed versions per enabled integration:
- Release and smoke-test evidence location:
- Remaining actions / disabled features:
- Content owner and technical owner:

Use PREPARED if only the local handoff is complete. Use DEPLOYED for a verified cutover still awaiting rollout tasks. Use COMPLETE only when all requested setup and rollout actions have verified evidence; unresolved admin approval or failed smoke tests prevent COMPLETE.
