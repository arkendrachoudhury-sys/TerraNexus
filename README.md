# TerraNexus

Open-source-first Earth Observation, Environmental Intelligence & Climate Modelling platform.

## What this repository contains

This is an Antigravity-ready starter scaffold and execution specification. It is **not** a completed GIS platform. It establishes the repository conventions, architecture, development milestones, local infrastructure, and initial frontend/backend entry points.

The verified implementation state and next milestone are tracked in
[docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) and
[docs/TECHNICAL_BACKLOG.md](docs/TECHNICAL_BACKLOG.md). The integrated engine
architecture and scientific integrity requirements are described in
[docs/MASTER_DEVELOPMENT_PLAN.md](docs/MASTER_DEVELOPMENT_PLAN.md).

## Browser GIS tools

The GIS Visualizer can render a local RFC 7946 GeoJSON FeatureCollection and
provides feature inspection, basemap/layer visibility and opacity, a study-area
extent view, and approximate great-circle distance measurement. The GIS
Project Maker stores project names, descriptions and WGS 84 bounding boxes in
the current browser's local storage. Neither tool uploads data or persists
projects to the API. Supported formats and limitations are documented in
[docs/GIS_BROWSER_WORKFLOWS.md](docs/GIS_BROWSER_WORKFLOWS.md).

## Repository security

Keep the repository private until its owner explicitly approves public
visibility. Never commit `.env`, credentials, private certificates, database
dumps, user uploads, private datasets, imagery or generated scientific
products. `.env.example` contains placeholders only; create independent local
secrets. See [docs/REPOSITORY_SECURITY.md](docs/REPOSITORY_SECURITY.md) and
[docs/API_KEY_MANAGEMENT.md](docs/API_KEY_MANAGEMENT.md). BYOK credential
encryption has a backend prototype; sign-in, managed key management and
provider connectivity are not yet production-ready.

## Prerequisites

- Git
- Docker Desktop or Docker Engine + Compose plugin
- Node.js 20+
- Python 3.11+
- An Antigravity installation

## Quick start

1. Open this folder as a workspace in Antigravity.
2. Read `AGENTS.md` and `docs/PROJECT_PLAN.md`.
3. Ask Antigravity to execute **Milestone 0**, then **Milestone 1** only.
4. Review changes and tests before proceeding.

Start infrastructure:

```bash
python scripts/setup_local_env.py
docker compose up -d db minio redis
```

Backend:

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Default local endpoints:
- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs
- API health: http://localhost:8000/health
- API readiness: http://localhost:8000/ready
- MinIO console: http://localhost:9001
- PostgreSQL: localhost:5432

For Vercel and external hosting configuration, see
[docs/deployment/VERCEL_DEPLOYMENT.md](docs/deployment/VERCEL_DEPLOYMENT.md).

The recommended local stack is Docker Compose:

```bash
python scripts/setup_local_env.py
docker compose up --build
```

Then open http://localhost:5173. Docker Compose includes the frontend, API,
PostGIS, Redis and MinIO. `/ready` verifies both PostgreSQL and the PostGIS
extension before the API reports ready.

For a local frontend/backend-only run without Docker, use the Node and Python
commands below. PostgreSQL must still be reachable at `DATABASE_URL`.

Windows PowerShell setup:

```powershell
py -3.11 scripts\setup_local_env.py
py -3.11 -m venv backend\.venv
cd backend
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The local `.env` file is git-ignored. `scripts/setup_local_env.py` creates it
with unique secrets and never overwrites an existing file. Compose intentionally
rejects missing database and MinIO passwords rather than substituting known
defaults. The database uses the
PostGIS 16/3.4 image, keeps data in the `postgres_data` named volume, and
initializes PostGIS and PostGIS topology on a new database. Initialization SQL
does not rerun automatically for an existing volume; the VS Code task
**TerraNexus: Initialize Spatial Extensions** applies it idempotently.

Use the VS Code tasks to start or stop only PostGIS, inspect its logs, and
verify `PostGIS_Full_Version()` plus a `ST_Point`/`ST_AsText` query. Stopping
the service preserves its data; do not use `docker compose down -v` for normal
development.

## Docker Desktop on Windows

Docker Desktop requires WSL 2 and the WSL virtualization features enabled. If
Docker cannot start, enable them from an elevated Administrator PowerShell:

```powershell
wsl --install --no-distribution
```

Restart Windows if requested, start Docker Desktop, and verify with:

```powershell
docker info
docker compose up --build
```

Change all credentials in `.env` before using this outside a local development machine.

## Development principles

- Never commit satellite imagery, credentials, tokens, or large research datasets.
- Do not invent analytical outputs or claim a model is scientifically validated without evidence.
- Every analysis must record input dataset IDs, parameters, software versions, CRS, timestamps, and outputs.
- Long-running raster/model tasks must run asynchronously in workers.
- Keep modules independent and expose them through documented API contracts.
- Use a separate Git branch/worktree for parallel agents.

## Remote-sensing environment

The scientific dependencies use a dedicated Conda environment under
`%LOCALAPPDATA%\<workspace-folder>\remote-sensing-py311` with Python 3.11.9.
The existing `backend/.venv` remains the API environment. From PowerShell,
create the remote-sensing environment from the pinned Windows locks and
register its Jupyter kernel:

```powershell
.\scripts\remote_sensing\setup.ps1
```

See [remote-sensing environment setup](docs/REMOTE_SENSING_ENVIRONMENT_SETUP.md)
for verification, tests, PostGIS checks, and interpreter selection. The
package and its data-access and scientific limitations are documented in
[analysis/remote_sensing](analysis/remote_sensing/README.md).
