# Authentication and authorization

## Principle

A bearer token proves **who** the caller is: issuer, subject and tenant. Everything else —
roles, department, active flag — comes from the `users` table, keyed by `(tenant, subject)`.
Role claims inside a token, and statements such as "I am HR" inside a message, are ignored
(`tests/test_api.py::test_role_claims_in_token_are_ignored`,
`test_permission_claims_in_messages_are_ignored`).

## Production: OIDC

Set:

| Variable | Example |
|---|---|
| `KA_DEMO_MODE` | `false` |
| `KA_OIDC_ISSUER` | `https://login.example.com/` |
| `KA_OIDC_AUDIENCE` | `knowledge-agent` |
| `KA_OIDC_JWKS_URL` | `https://login.example.com/.well-known/jwks.json` |
| `KA_OIDC_TENANT_CLAIM` | `tenant` (claim that carries the tenant id) |

The API validates the signature (RS256/ES256 from the JWKS), `iss`, `aud` and `exp`, then
looks up the user. Unknown or inactive users receive `403`. The SPA must obtain the token with
the authorization-code + PKCE flow from your identity provider and send it as
`Authorization: Bearer …`. This repository ships the server-side verification; wiring a
specific provider's login redirect into the SPA is left to the deployment (see limitations).

User provisioning: create users through your identity lifecycle process (SCIM or a job) or
`PATCH /api/admin/users/{id}`. Every change to roles, department or `active` increments
`acl_version`, which immediately invalidates that user's cached answers.

## Demo mode

`KA_DEMO_MODE=true` exposes `GET /api/auth/demo-users` and `POST /api/auth/demo-login`, which
issue HS256 tokens signed with `KA_DEMO_SIGNING_KEY` (issuer `urn:knowledge-agent:demo`).
Demo tokens are rejected when demo mode is off. Never enable demo mode on a reachable server.

## Seeded identities (fictional)

| Tenant | User | Department | Roles | Notable access |
|---|---|---|---|---|
| brightwater | Alice Moreno | engineering | employee | Engineering release process |
| brightwater | Bob Chen | engineering | employee, manager | + manager handbook, Project Falcon |
| brightwater | Carol Diaz | hr | employee, hr | + compensation bands, workforce plan, manager handbook |
| brightwater | Dan Okafor | finance | employee, finance | + payroll SOP, compensation bands |
| brightwater | Erin Walsh | it | employee, it_admin | + incident runbook; user admin; diagnostics |
| brightwater | Frank Ito | operations | employee, knowledge_admin | Tenant-wide docs; manages documents (metadata, not restricted content) |
| brightwater | Gina Patel | sales | employee | Tenant-wide docs only |
| kestrel | Hana Kim | operations | employee | Kestrel documents only |
| kestrel | Ivan Petrov | hr | employee, hr, manager, knowledge_admin | Kestrel documents only |

## Administrative permissions

| Capability | Roles |
|---|---|
| Upload, re-index, delete, change document access | knowledge_admin |
| List users, (de)activate other accounts, view audit log | knowledge_admin, it_admin |
| Change roles or department of another user | knowledge_admin only; nobody can change their own account |
| Retrieval diagnostics, evaluation dashboard | knowledge_admin, it_admin |

Administrators see document **metadata** for their tenant. Reading document **content** still
requires the document's own ACL. Diagnostics may simulate another user of the same tenant but
redact titles the administrator cannot read and never return chunk text.
