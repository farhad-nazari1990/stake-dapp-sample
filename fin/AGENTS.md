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

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
