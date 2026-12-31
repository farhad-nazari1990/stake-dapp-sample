# FIN | Start here
Extract backend-plan next to fin at the Git root. Open that root in your coding agent. No change to frontend is required. Use one prompt at a time. Copy the following line and replace 00 with the current two-digit ID.

    Read backend-plan/MASTER.md and execute backend-plan/tasks/00.md only. Write all files, verify the increment and update docs/fin-backend/status.md.

For an autonomous repository agent with sufficient context:

    Read backend-plan/MASTER.md and execute the full build from 00 through 15. Persist progress after each gate. Resume from the first incomplete task. Stop before any public broadcast.

For a chat-only LLM attach FIN-Backend-Handbook.md and relevant existing source files plus the last status. Use the same selection prompt, treating the handbook sections as the corresponding plan files. Apply returned files locally, run its checks, and provide results before proceeding. For smaller context use MASTER.md, the current task, required blueprint sections and relevant files only. Include vectors.json for accounting. The handbook and ZIP are alternative representations.

Recovery prompt:

    Read the current status and failed command output. Reproduce the earliest unresolved failure. Fix its root cause within the current task, preserve the public schema and financial invariants, add a regression test, rerun affected checks and update status. Do not advance.

## Sequence
- 00 — Repository and toolchain
- 01 — Independent accounting oracle
- 02 — Contract interfaces and token distribution
- 03 — Referral registry
- 04 — Complete staking pool
- 05 — Financial verification
- 06 — Repeatable deployment and artifacts
- 07 — Persistence and gateway
- 08 — Canonical event ingestion
- 09 — Projection and recovery
- 10 — Portfolio and protocol HTTP API
- 11 — Analytics and business reporting
- 12 — Cross-stack acceptance
- 13 — Packaging and CI
- 14 — Release readiness and handover
- 15 — Independent integration audit and repair
