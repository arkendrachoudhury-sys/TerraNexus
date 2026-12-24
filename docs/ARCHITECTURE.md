# Architecture Overview

TerraNexus is a modular geospatial intelligence platform. The repository is a
starter foundation, not a claim that every engine below is implemented. Feature
status and next steps are tracked in [PROJECT_STATUS.md](PROJECT_STATUS.md) and
[TECHNICAL_BACKLOG.md](TECHNICAL_BACKLOG.md).

## Logical components

- TerraNexus Core Platform: projects, identity, shared APIs, metadata and
  provenance contracts.
- GIS and Cartographic Engine: MapLibre 2D, optional Cesium 3D, layers, AOIs,
  spatial queries and map presentation.
- Earth Observation Engine: provider-neutral catalogue and Earth-observation
  asset discovery.
- Remote Sensing Engine: sensor-specific preprocessing and analysis adapters.
- Scientific Computing Engine: reusable raster, vector, statistical and
  numerical methods independent of HTTP.
- Environmental Intelligence Engine: domain applications built on validated
  data and methods.
- AI and Machine Learning Engine: training, inference, evaluation and model
  lineage, with spatial/temporal leakage controls.
- Geospatial Data Infrastructure: PostGIS, object storage, COG/GeoParquet/
  GeoPackage, STAC, and optional OGC/tile services.
- Workflow Automation Engine: persisted asynchronous jobs, status, logs,
  cancellation, retries and lineage.
- Field Operations Engine: consent-aware field observations and offline
  synchronization.
- Visualization and Reporting Engine: maps, charts, exports and provenance.
- Security and Governance Engine: access control, privacy, licensing, audit
  and quality controls.

The current codebase contains a React/TypeScript/MUI frontend, FastAPI service,
PostGIS metadata foundation, Docker Compose configuration, and a separate
remote-sensing Python package. Components not listed in
[PROJECT_STATUS.md](PROJECT_STATUS.md) as implemented remain planned.

## Technology boundaries

- `frontend/`: React, TypeScript, MUI and map visualization; no scientific
  raster processing in the browser.
- `backend/`: FastAPI, Pydantic, SQLAlchemy, metadata, authentication,
  permissions and job orchestration.
- `analysis/`: scientific algorithms and processing adapters independent of
  HTTP concerns; `analysis/remote_sensing/` uses an independent Python 3.11
  environment.
- `geospatial/`: shared geospatial contracts and adapters as they are
  implemented; do not duplicate established modules.
- `workflows/`: reusable workflow specifications and orchestration interfaces.
- `infrastructure/`: Docker, PostGIS, object storage, map services and
  deployment configuration. Existing infrastructure files remain in place.
- `docs/`, `governance/`, `legal/`: technical, scientific, governance and legal
  materials, with legal decisions subject to owner review.

## Key design rules

1. Keep HTTP/API code separate from scientific algorithms.
2. Treat data storage keys as opaque IDs; never expose arbitrary filesystem paths.
3. Use signed URLs or controlled proxy access for private objects.
4. Record CRS as EPSG/WKT and preserve source CRS.
5. Use COG for large raster delivery when appropriate.
6. Use PostGIS for vector metadata and spatial indexing.
7. Use background jobs for processing; API requests should not hold open during long jobs.
8. Version analysis configurations and record software/container versions.
9. Keep provider adapters behind documented interfaces and preserve provider
   terms, licenses and attribution.
10. Treat all user uploads as untrusted; validate content, size, archive
    entries, CRS and storage destination.
11. Never report a scientific result or validation metric that was not
    produced and checked.
12. Do not treat credentials or encryption as implemented until a reviewed
    secret-storage design has an operational implementation and tests.

## Initial service boundaries

- `api`: FastAPI application.
- `db`: PostgreSQL with PostGIS.
- `redis`: broker/cache.
- `minio`: object storage.
- Future: `worker`, GeoServer, TiTiler and monitoring services.

## Job lifecycle

`queued -> running -> succeeded | failed | cancelled`

Persist timestamps, progress, logs, input dataset IDs, parameters and output asset IDs. Do not report success until outputs are written and validated.

## Data and provenance flow

Provider assets and user-managed data are discovered or ingested through
explicit adapters. Original objects and derived outputs belong in object
storage, not Git. Dataset metadata, footprints and job state belong in
PostgreSQL/PostGIS. Processing workers consume immutable input references and
write output references plus a provenance record. API routes expose status and
metadata; map clients request supported map services rather than reading
arbitrary server paths.

Every CRS transformation is explicit. Raster operations verify CRS, nodata,
pixel alignment, resolution, extent and resampling semantics. Detailed
scientific provenance requirements are in
[SCIENTIFIC_GOVERNANCE.md](SCIENTIFIC_GOVERNANCE.md).
