# Copilot Agent and Jules workflow

GitHub Copilot Agent and Google Jules share the repository's root
[`AGENTS.md`](../AGENTS.md), project plans, scientific governance and security
policy. `.github/copilot-instructions.md` directs Copilot to that same
canonical contract. Jules should also read `AGENTS.md` before beginning work.
Neither agent may replace or contradict those standards with separate
architecture assumptions.

## Independent work

1. The maintainer assigns a bounded task with acceptance criteria and identifies
   files or components that may be shared.
2. Each agent starts from the latest `main` on its own feature branch:
   `copilot/<short-task>` or `jules/<short-task>`. Never work directly on
   `main` or push changes to another agent's branch.
3. Agents inspect repository status, relevant implementation and tests before
   editing. Avoid concurrent ownership of the same files. Ask the maintainer
   to resolve overlapping changes or conflicting contracts.
4. Keep each PR scoped to its task. Run and report the checks required by
   `AGENTS.md`; clearly identify skipped checks and reasons.
5. Open a PR against `main` with the repository template. Include what changed,
   acceptance criteria, verification, data/scientific provenance, security
   considerations, limitations and follow-up work.
6. A different human reviewer approves the work. Required CI must pass,
   conversations must be resolved, and only an authorized maintainer merges.
   Agents do not self-approve, bypass protection or merge their own work.

If rebase/update is needed, preserve the other branch's history and changes.
Do not force-push. If a capability, source, credential, Jules integration or
validation result is unavailable, state that explicitly rather than
representing it as configured or complete.

## GitHub controls and current status

Repository files provide shared agent instructions, templates and CI, but do
not themselves enforce GitHub branch protection. The owner must apply the
settings in [`.github/BRANCH_PROTECTION.md`](../.github/BRANCH_PROTECTION.md)
after `main` exists. Jules must be authorized through its GitHub App and
repository access flow; the presence of this document does not establish that
authorization.
