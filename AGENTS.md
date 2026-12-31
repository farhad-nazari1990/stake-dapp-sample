# Project Engineering Instructions

## Active Profile
FIN

## Source of Truth
- frontend-plan/CORE.md
- frontend-plan/FIN.md
- frontend-plan/tokens.css
- frontend-plan/tasks/
- frontend-plan/ART.md (visual asset tasks)
- frontend-plan/QA.md (verification and release tasks)

## Workflow
- Implement only the explicitly assigned task.
- Inspect the relevant existing implementation before editing.
- Preserve approved architecture, routes and design decisions.
- Do not implement future tasks.
- Do not overwrite unrelated user changes.
- Ask before making major architectural changes.

## Context and Resource Efficiency
- Read only documents and code relevant to the current task.
- Reuse existing components, utilities and design tokens.
- Avoid repeated full-repository scans.
- Never inspect node_modules, build output or generated files unless required.
- Avoid unnecessary dependencies and abstractions.
- Do not regenerate files that already meet requirements.
- Keep tool output and progress reports concise.
- Prefer targeted checks during implementation.
- Run comprehensive checks at milestone boundaries.
- Never skip required acceptance checks to save resources.

## Quality
- Use strict TypeScript and semantic design tokens.
- Preserve accessibility, responsive behavior and server/client boundaries.
- Do not invent product claims, business metrics or evidence.
- Do not deploy or send external data.
- Never expose secrets.

## Completion
- Run the relevant verification checks.
- Fix regressions introduced by the current task.
- Update docs/frontend-status.md.
- Report changed files, checks, deviations and blockers.
- Keep the final report under 150 words unless troubleshooting.
- Stop when the task is complete.
