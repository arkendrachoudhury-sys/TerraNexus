# Repository Security

## Repository handling

- Keep the initial repository private. Public visibility requires separate
  explicit approval.
- Never commit `.env`, provider credentials, API tokens, private keys,
  certificates, database dumps with sensitive data, uploads or private
  datasets.
- `.env.example` contains placeholder values only. Generate independent local
  secrets; never copy real `.env` values into the example.
- Keep imagery, user data, model weights and generated outputs outside Git.
- Review every staged file and run secret scanning before a commit or push.
- If an actual credential is exposed, stop publication, identify the affected
  path and exposure scope without printing the value, and rotate/revoke it.

## CI security

- Workflows set explicit least-privilege `permissions`.
- Use `pull_request`, not `pull_request_target`, for untrusted PR code.
- Do not pass production secrets to pull-request or fork workflows.
- Pin and review third-party actions; update them through Dependabot.
- Do not execute code from pull requests with privileged deployment
  credentials.
- Keep secret scanning and dependency review separate from deployment.

## GitHub repository controls

After the repository exists and account permissions are verified, enable
available secret scanning and push protection, Dependabot alerts/updates,
dependency review and branch protection/rulesets for `main`. Require at least
one independent PR approval, resolved conversations, and the backend,
frontend, secret-scan and dependency-review checks. Block force pushes and
deletion and do not permit routine agent bypasses. See
[`.github/BRANCH_PROTECTION.md`](../.github/BRANCH_PROTECTION.md) for the
settings checklist.

Committed workflows and policy documents do not activate account-level
settings. Verify the controls in GitHub after configuring them. Do not claim a
branch is protected or an agent integration is authorized without live
confirmation.

## Data handling

Treat all uploaded content as untrusted. Enforce size/type limits, validate
archives and CRS, protect against path traversal and decompression bombs, store
objects outside the source tree, and restrict access. Preserve privacy,
licensing, attribution and retention requirements.

## Incident response

For exposed secrets: immediately stop publication, revoke/rotate at the
provider, inspect repository history and CI logs, and obtain owner approval
before any history rewrite or cleanup. Never rewrite shared history without
explicit approval.
