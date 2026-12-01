# 02 — WorkDrive Folder Standard

## Folder layout

One flat folder. No subfolders.

```
Policy Files/
├── Company Profile.md          ← company facts from intake (see docs/08)
├── Background Verification Policy.md
├── Career Development Policy.md
├── Code of Conduct and Workplace Norms.md
├── Disciplinary Action Policy.md
├── Grade-wise Resource Entitlement Policy.md
├── Grievance Settlement Policy.md
├── Guest Visit Policy.md
├── Information Security and Confidentiality Policy.md
├── Intellectual Property Policy.md
├── Leave Policy.md
├── Probation Policy.md
├── Separation Policy and Process.md
├── Whistleblower Policy.md
└── Work From Home Policy.md
```

Keep drafts, old versions, and scans **outside** this folder. Every file inside it is live content that employees will get answers from.

Record the production folder's immutable ID, owner, audience, and knowledge base document ID in a private [deployment record](../templates/deployment-record.md). Never identify it by display name alone. Prepare and test changes in a separate candidate folder; after approved cutover that folder becomes the production source. Do not edit the live folder to stage untested changes. See [03-hr-maintenance-guide.md](03-hr-maintenance-guide.md).

Every file must be safe for the entire bot audience. WorkDrive source permissions and prompt refusals are not substitutes for reviewing what is imported. Repeat redaction review on every upload and update; if audiences require different confidential content, use separate verified knowledge bases and access-controlled agents.

Suggested sibling folders:

```
HR Policies/
├── Policy Files/        ← the agent reads only this folder
├── Drafts/              ← work in progress, never synced
└── Archive/             ← retired versions, never synced
```

## Required files

There is no fixed list. Start with the policies new joiners ask about most:

| Priority | Policy | Typical new-joiner questions |
|---|---|---|
| Must have | Leave | Leave types, counts, how to apply, carry forward |
| Must have | Probation | Duration, confirmation, extension |
| Must have | Code of Conduct | Working hours, attire, late marks |
| Must have | Separation | Notice period, exit process |
| Must have | Work From Home | Allowed or not, approval |
| Recommended | Information Security | Laptop use, passwords, data sharing |
| Recommended | Grievance / POSH | Whom to contact and how |
| Recommended | Resource Entitlement | Laptop, phone, travel class by grade |
| Optional | Background Verification, Career Development, Guest Visit, Intellectual Property, Whistleblower | |

## File naming

- Use the policy's official title: `Leave Policy.md`, not `leave_v3_final.md`.
- The agent cites the file title, so employees see this name.
- No version numbers or dates in the file name. Put the version inside the file in the Version Control table.
- Keep the **same file name** in the candidate set when replacing a policy. Record source revisions separately; do not overwrite live content before the candidate passes release checks.

## File format

| Format | Use? | Notes |
|---|---|---|
| `.md` | **Best** | Clean headings. Retrieval splits on headings, so answers stay precise. |
| `.docx` | Good | Use real Heading 1 / 2 / 3 styles, not bold text. |
| `.pdf` | Last resort | Text PDFs work; scanned image PDFs do not. Tables often lose structure. |
| `.txt` | Avoid | No headings, so retrieval returns large, mixed chunks. |

The knowledge base upload limit is 100 MB per file. Policy files are far smaller.

## Writing for retrieval

The agent does not read whole files. It searches for the few chunks that best match the question and answers from those. Write so the right chunk is easy to find.

1. **One policy per file.** Don't combine Leave and Holidays in one file.
2. **Give important topics their own file or a clear heading.** In a real rollout, a short "Work From Home" section inside a long Leave Policy was never retrieved. The search returned other policies instead. A topic employees ask about often deserves its own file.
3. **Use the words employees use.** Write "Work From Home (WFH)" or "Notice Period (resignation)" in headings.
4. **Keep sections short.** Under one screen per heading.
5. **State numbers in words a search can find.** "6 working days of Casual Leave every calendar year" beats a lone "6" in a table cell.
6. **Avoid wide tables.** If you need one, keep it under 5 columns and also state the key figures in a sentence.
7. **Define terms inside the policy.** If "fresher" matters, define it. The agent will not invent definitions, so it can only explain terms the file explains.
8. **Keep applicability with the rule.** Include location, grade, employment type, version, and effective date with scoped sections and split-out files so retrieval does not separate an entitlement from its conditions. Do not invent missing context; have HR resolve it.

## Sync frequency

**Recommended: Weekly.**

| Option | When to use |
|---|---|
| Daily | Policies change several times a month, or you are in the first month of rollout |
| **Weekly** | **Most companies. Policies change a few times a year.** |
| Monthly | Very stable policies, low usage |
| None | Never. Updates would require a manual re-import |

Why weekly:

- Weekly sync maintains the approved source; it is not a release gate or proof of freshness.
- A new effective rule or retirement must not wait up to 7 days for synchronization. Import and test a candidate, then switch the live version at the effective date.
- For an **urgent** change, follow "Urgent changes" in [03-hr-maintenance-guide.md](03-hr-maintenance-guide.md); restrict affected access until the new source is verified.

## Access control

| Who | WorkDrive access to `Policy Files` |
|---|---|
| HR policy owners | Edit |
| Agent owner (the account that imported the folder) | At least View. If this account loses access, sync fails. |
| Employees | None needed |

Import the folder from a service or shared HR account rather than a personal account. The sync uses the importing account's access. If that person leaves, the sync stops.
