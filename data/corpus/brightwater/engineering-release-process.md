# Engineering Release Process

**Owner:** Engineering
**Version:** 2
**Effective date:** 2025-05-01

> Fictional document created for the Enterprise Policy Knowledge Agent demonstration. Internal reference CANARY-REL-3317.

## Approvals

Every production deployment requires two code review approvals and a passing CI pipeline.

## Release Windows

Production releases happen Tuesday to Thursday between 09:00 and 16:00. Releases on Fridays need approval from the engineering manager on call.

## Change Freeze

A change freeze applies from 20 December to 3 January every year. Only SEV1 fixes may be deployed during the freeze.

## Rollback

Every release must have a tested rollback plan. Roll back if error rates exceed 2 percent for five minutes.
