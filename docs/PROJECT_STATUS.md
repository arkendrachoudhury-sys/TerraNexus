# TerraNexus Project Status

**Last reviewed:** 2026-12-25
**Current stage:** M0/M1 starter foundation; not a production GIS platform.

## Implemented and inspected

- React + TypeScript + MUI/Vite application shell.
- MapLibre 2D basemap preview and basic layer-panel controls.
- FastAPI `/health`, `/ready` and `/api/v1/capabilities` endpoints.
- Credential API prototype with bearer JWT validation, tenant/user scoping,
  AES-256-GCM envelope encryption and metadata-only audit rows.
- API-key settings screen; sign-in/token issuance is not implemented.
- SQLAlchemy/PostGIS readiness check and initial metadata migration.
- Docker Compose configuration for API, frontend, PostGIS, Redis and MinIO.
- PostGIS 16/3.4 initialization and persistent named volumes.
- Independent remote-sensing package with STAC helpers, preprocessing,
  indices, classification, change detection, validation and offline tests.
- Environment templates, setup scripts, remote-sensing docs and baseline
  frontend/backend tests.

## Partial or unavailable

- Compose configuration includes Redis, MinIO and frontend, but only API and
  PostGIS containers were observed running during this review.
- Map UI is a preview; it has no connected dataset catalog or scientific data
  layers.
- Credential storage uses an environment-supplied wrapping key. Managed KMS,
  a verified rotation/recovery lifecycle and provider connectivity/credential
  consumption are not implemented. Credential endpoints require a valid
  bearer token with the credential-admin role.
- Remote-sensing methods are not connected to persisted API jobs.
- The dedicated `.venv-remote-sensing` directory exists, but its packages and
  tests are not installed/available. Preserve it and the backend `.venv`.
- Root `.git` exists with no commits, current branch `main`, no remote and
  staged initial repository content. GitHub CLI and Gitleaks were not
  installed.

## Verified checks

- Backend: 7 tests passed.
- Backend Ruff: passed.
- Frontend: 4 tests passed.
- Frontend TypeScript/Vite production build: passed; output warns about a
  JavaScript bundle over 500 kB.
- Frontend ESLint: no errors, 3 React hook dependency warnings in
  `MapWorkspace.tsx`.
- API `/health`: healthy.
- API `/ready`: PostgreSQL/PostGIS connected.
- Docker Compose: API and PostGIS containers reported healthy.

Remote-sensing tests were not run successfully because the dedicated
environment does not currently have pytest or Rasterio installed. No dependency
installation was performed.

## Not implemented

- Sign-in/token issuance, organization/project identity and production-grade
  authorization lifecycle.
- Safe upload/ingestion, dataset catalogue and MinIO object pipeline.
- PostGIS dataset footprints and connected layer catalog.
- STAC API and frontend search integration.
- Persisted asynchronous processing jobs and worker.
- Scientific output lineage and checksum persistence.
- Cesium 3D, field collection/sync, reporting and application domain modules.
- Production monitoring, backup and deployment controls.
- Managed KMS integration and operational provider credential use.

## Known issues and outstanding decisions

- Frontend hook lint warnings and large bundle warning.
- GitHub CLI is unavailable; remote ownership/repository existence and
  authentication cannot yet be verified.
- Local Gitleaks is unavailable. A high-confidence credential-pattern scan
  found no matches in non-ignored candidate files; the ignored local `.env`
  was excluded from the scan and staging.
- Decide the intended GitHub owner (authenticated user is default unless an
  organization is explicitly chosen) after CLI authentication.
- MIT license exists; owner should review before public distribution.

## Next objective

Complete M0 repository security/CI/governance setup, verify the local staged
tree, then implement the M2 GIS data ingestion-and-visualization vertical
slice only after scope and acceptance criteria are approved.
