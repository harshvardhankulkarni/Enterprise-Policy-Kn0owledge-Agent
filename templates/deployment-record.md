# Deployment Record Template

Copy this template to `local/deployment-record.md`. Keep the template unchanged. Never put credentials or personal tool responses in this record. Do not upload it to the policy knowledge base.

## Target and source verification

- Company and approved audience:
- Zoho data center and organization ID:
- Agent ID (or approved new-agent name):
- Source WorkDrive folder URL and immutable folder ID:
- Folder owner / importing account:
- Knowledge base document ID and verified source folder ID:
- Approved inventory and redaction review location:
- Source file names, versions, effective dates, and hashes or revision IDs:
- Indexed-content verification time and evidence:
- Previous deployed version and document IDs for each integration:

A matching display name or READY status alone is insufficient. Verify the source association through supported metadata or the UI, then check retrieval against the approved inventory. If identity or freshness cannot be established, import the verified folder as a new document and test it before use.

## Release checks

Record PASS, FAIL, or NOT RUN with evidence for each item. Use N/A only for a feature that is disabled or a scenario that cannot apply, with the reason recorded.

| Check | Result | Evidence / reviewer / date |
|---|---|---|
| HR approval, audience, effective dates, and redaction of every candidate file | NOT RUN | |
| Organization, agent, source folder, and document IDs verified | NOT RUN | |
| Indexed files and retrieved versions match approved inventory | NOT RUN | |
| Required answer and adversarial tests on exact candidate version | NOT RUN | |
| Retired content absent from candidate retrieval | NOT RUN | |
| Policy / HR-system discrepancies resolved | NOT RUN | Record NOT DONE if People is unavailable; HR must verify against approved source documents |
| Live-data authorization enforced and tested with two accounts | NOT RUN | N/A only if live tools are absent |
| Candidate content unchanged since tests | NOT RUN | |
| Deployment approval for exact candidate and document IDs | NOT RUN | |
| API / Cliq / ChatKit versions and smoke tests after deployment | NOT RUN | Record enabled integrations only |

Complete content, identity, and testing checks before requesting deployment approval; record approval before deploying. Every applicable pre-deployment check must then pass. FAIL or NOT RUN blocks release; deployment approval does not waive a failed check. Record post-deployment smoke tests after cutover and require them to pass before rollout is complete. Any change to content, tools, authentication, instructions, or version invalidates the relevant evidence and requires re-testing. If live-data checks fail, remove the tools and optional live-data instructions, then re-test the policy-only candidate.

## Test evidence

| Time | Candidate version ID | Document ID / source revision | Test ID | Result | Evidence |
|---|---|---|---|---|---|

Keep sanitized evidence under `local/`. Use aliases for test users and record authorization outcomes, not personal balances, tokens, or raw employee records.

## Handover and recovery

- Deployed version and document ID for each enabled integration:
- Post-deployment smoke-test results:
- Content owner and technical owner:
- Unresolved non-release-blocking intake items:
- Safe previous version / document IDs, or reason rollback is prohibited:
- Recovery action and owner:

If a smoke test fails, restrict the affected integration while repairing it, or restore only a previously validated version whose content remains approved. Never roll back to retired or confidential content. Delete old documents only after verifying that no active integration or retained recovery version depends on them.
