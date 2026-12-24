# Antigravity Workflow

## Before starting
1. Open the repository root as the Antigravity workspace.
2. Read `AGENTS.md`, `docs/PROJECT_PLAN.md`, and `docs/ARCHITECTURE.md`.
3. Inspect the existing code and Git status.
4. Summarize findings and propose a task plan before editing.

## Recommended agent roles
- Lead/integrator: architecture, shared contracts, reviews and milestone acceptance.
- Frontend: owns `frontend/`.
- Backend: owns `backend/`.
- Infrastructure: owns `infrastructure/`, Docker and CI.
- Scientific GIS: owns `analysis/` and scientific method docs.
- QA: owns `tests/`.

Start with one lead and no more than 2–3 parallel workers. Add agents only when tasks have clean file ownership. Use separate branches/worktrees for parallel changes.

## Prompt sequence

### Prompt 1 — Repository reconnaissance
"Read AGENTS.md and the project plan. Inspect the repository and Git status. Do not edit files yet. Report current state, risks, missing prerequisites and a milestone-0 plan."

### Prompt 2 — Milestone 0
"Implement only M0. Add the agreed repository baseline, linting, formatting, test skeleton, CI skeleton and architecture decisions. Preserve existing files. Run checks and report results."

### Prompt 3 — Milestone 1
"Implement only M1 from docs/PROJECT_PLAN.md. Work in small steps. Do not add fake GIS analysis. Run frontend/backend tests and provide exact local startup commands."

### Prompt 4 — Review
"Review the changes as a senior engineer. Look for security issues, dependency problems, broken startup, poor separation of concerns, missing tests and violations of AGENTS.md. Fix confirmed issues and report remaining risks."

## Git discipline
- Work on feature branches.
- Keep commits focused.
- Never force-push.
- Do not merge unreviewed agent work.
- Do not allow concurrent edits to shared contracts.
- Ask before pushing to a remote or deploying.
