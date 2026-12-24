# TerraNexus Technical Backlog

Items are ordered by dependency and risk, not by the number of named product
engines. Do not start a later vertical slice before its prerequisites exist.

## P0 — Repository and engineering baseline

- Configure default branch `main` and local Git identity; preserve the existing
  empty `.git` and do not rewrite history.
- Add comprehensive secret/data ignore rules and placeholder-only environment
  template.
- Add least-privilege CI for backend, frontend, secret scanning and dependency
  review.
- Add contribution, security, conduct and issue/PR guidance.
- Record repository status, architecture, API key policy and scientific
  governance.
- Obtain GitHub CLI and authentication only through user-approved supported
  setup; verify remote absence before creating a private repository.
- Scan and review candidate files before asking approval to commit. Do not push
  without explicit approval.

## P1 — Stabilize M1

- Resolve frontend React hook lint warnings.
- Assess MapLibre bundle splitting without changing existing UX.
- Verify setup commands on the existing Windows/Python 3.11 environment.
- Provision remote-sensing dependencies with its existing pinned lock only
  after user approval where installation changes the environment.
- Start/verify Redis and MinIO when validating their concrete uses; never
  remove database/object volumes.
- Keep the existing credential API as a prototype until sign-in, configuration,
  managed key lifecycle and provider-consumption requirements are fulfilled.

## P2 — M2 GIS ingestion and visualization

- Define typed dataset metadata and PostGIS footprint/migration contracts.
- Implement bounded, validated uploads and safe archive handling.
- Store objects outside Git in MinIO/S3 with opaque IDs.
- Support licensed GeoJSON/GeoPackage and raster adapters with explicit CRS.
- Add dataset catalog and map layer display/visibility/opacity/legend.
- Test rejected malformed, oversized and unsafe archives.

## P3 — M3 imagery catalogue

- Provider-neutral STAC search with validated AOI, dates, collection and
  bounded result count.
- Preserve item/source/license metadata and access/authentication state.
- Add catalog API tests and frontend result/metadata preview.
- Handle unsupported or unavailable assets explicitly.

## P4 — M4 NDVI analysis job

- Define persisted asynchronous job and provenance contracts.
- Implement a supported source workflow with explicit band mapping/scaling and
  cloud mask, CRS/alignment/nodata validation, COG output and statistics.
- Record checksums, parameters, versions, validation and limitations.
- Test with a documented licensed sample; synthetic fixtures are clearly
  marked and are not validation evidence.

## P5 — Domain vertical slices

Prioritize by user value and available data. Each slice must define its inputs,
methods, outputs, validation, uncertainty, limitations, tests, documentation
and provenance before implementation.

## P6 — Production hardening

Sign-in/token issuance, managed KMS integration and credential key lifecycle,
provider connectivity, permissions, quotas, threat/security review, audit logs,
monitoring, backups, deployment and performance testing.

## Deferred until needed

Cesium, PWA, Celery, GeoServer, TiTiler, Dask clusters, MLflow, PyTorch model
serving, Prometheus/Grafana, and additional providers are not prerequisites for
all work. Add them only for a scoped capability with a clear acceptance test.
