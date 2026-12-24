# Protecting `main`

These are repository-level GitHub settings, not branch configuration that can
be enforced by committed files. Apply them in **Settings → Rules → Rulesets**
(or **Settings → Branches → Branch protection rules**) after `main` exists and
an authorized repository administrator is available.

For `main`, require:

- Pull requests before merging; require at least **one approval** from someone
  other than the PR author.
- Dismiss stale approvals when new commits are pushed and require approval of
  the most recent reviewable push where the plan supports it.
- Require all conversations to be resolved.
- Require these status checks, using the exact check names shown by GitHub:
  - `Backend checks / test`
  - `Frontend checks / test-build`
  - `Secret scan / gitleaks`
  - `Dependency review / dependency-review`
- Require branches to be up to date before merging if this is practical for
  the repository's workflow.
- Block force pushes and branch deletion; do not allow routine agent or
  contributor bypasses.
- Do not enable automatic merging by an AI agent. A human maintainer performs
  the final merge after review and required checks.

Enable secret scanning and push protection, Dependabot alerts, and private
vulnerability reporting in repository security settings when available on the
repository's plan. Keep Actions workflow permissions read-only unless a
specific workflow requires more.

After applying the rule, verify it in the repository settings and with a
non-destructive test PR. A documented policy or passing workflow alone does not
prove that branch protection is active.
