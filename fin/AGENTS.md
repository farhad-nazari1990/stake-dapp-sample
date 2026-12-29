# FIN — Repository Instructions

## Project
Forest Ledger is a frontend-only staking simulator.
Use the FIN profile exclusively.

## Source of truth
- frontend-plan/CORE.md
- frontend-plan/FIN.md
- frontend-plan/tokens.css
- frontend-plan/tasks/
- docs/frontend-status.md

## Workflow
- Execute only the explicitly assigned task.
- Read the relevant specification sections.
- Preserve existing working code and approved decisions.
- Inspect only files relevant to the task.
- Do not implement future stages.
- Avoid unnecessary repository-wide scans.
- Do not add dependencies without a concrete need.
- Do not upgrade existing packages without justification.
- Do not modify the planning documents without approval.

## Technical constraints
- Next.js App Router and strict TypeScript.
- Follow server/client component boundaries.
- Semantic design tokens are mandatory.
- Use bigint for exact simulated financial amounts.
- No real wallets, chain calls, authentication,
  transfers or financial account storage.

## Verification
- Run relevant lint, typecheck and tests.
- Never remove tests to hide failures.
- Never claim unexecuted checks passed.
- Record changes, verification results and gaps
  in docs/frontend-status.md.

## Output
- Edit files directly.
- Do not print complete source files in chat.
- Keep final summaries below 150 words.