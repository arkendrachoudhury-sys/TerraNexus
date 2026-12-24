# Contributing

Thank you for contributing to TerraNexus. Read [AGENTS.md](AGENTS.md),
[docs/MASTER_DEVELOPMENT_PLAN.md](docs/MASTER_DEVELOPMENT_PLAN.md) and
[docs/SCIENTIFIC_GOVERNANCE.md](docs/SCIENTIFIC_GOVERNANCE.md) before making
changes.

## Development

- Keep changes focused and preserve existing behavior.
- Do not commit credentials, private data, imagery, model weights or generated
  scientific outputs.
- Add tests for introduced behavior and run the relevant checks.
- Keep scientific algorithms independent of HTTP code.
- Record CRS, units, nodata, input lineage, method versions, validation and
  limitations for scientific workflows.
- Do not label synthetic fixtures as observations or claim unperformed
  validation.
- Update relevant documentation and `docs/PROJECT_STATUS.md`.

## Pull requests

Use the pull request template. Describe scope, acceptance criteria, tests,
data/provenance implications, known limitations and any migration/configuration
impact. Never include secret values in issues, logs, screenshots or PR text.
Copilot Agent and Jules work independently on feature branches and submit PRs
to `main`; neither agent may self-approve, bypass checks or merge. Follow the
shared process in [docs/AI_AGENT_WORKFLOW.md](docs/AI_AGENT_WORKFLOW.md).

## Local checks

Backend:

```powershell
cd backend
.\.venv\Scripts\python.exe -m ruff check app tests
.\.venv\Scripts\python.exe -m pytest
```

Frontend:

```powershell
cd frontend
npm ci
npm run lint
npm test
npm run build
```

Run remote-sensing tests only in its dedicated Python 3.11 environment using
the platform-specific lock and setup documentation.
