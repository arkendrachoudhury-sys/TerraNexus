# TerraNexus Master Development Plan

## Mission

Build a modular, open-source-first geospatial intelligence platform for
geographic information systems, Earth observation, remote sensing, scientific
computing, environmental monitoring, climate analysis, spatial modelling,
AI/ML, field operations and reproducible reporting.

TerraNexus is one integrated platform, not a set of unrelated applications.
Engines share documented interfaces, data standards, identity and provenance
services. Planned features are not represented as implemented capabilities.

## Integrated engines

1. Core Platform: identity, organizations, projects, metadata and common APIs.
2. GIS and Cartographic Engine: interactive 2D/3D maps, layers, AOIs,
   measurement, coordinate transforms and spatial analysis.
3. Earth Observation Engine: discovery and supported access to Sentinel-1,
   Sentinel-2, Landsat, MODIS and VIIRS assets.
4. Remote Sensing Engine: sensor-aware preprocessing and analytical methods.
5. Scientific Computing Engine: raster/vector algorithms, statistics,
   terrain, hydrology, interpolation and time series.
6. Environmental Intelligence Engine: water, agriculture, forestry, coastal,
   disaster, urban, climate and energy applications.
7. AI/ML Engine: classification, segmentation, detection, anomaly detection,
   forecasting and scientifically valid evaluation.
8. Geospatial Data Infrastructure: STAC, PostGIS, MinIO/S3, COG, GeoParquet,
   GeoPackage, caching and optional GeoServer/TiTiler adapters.
9. Workflow Automation Engine: persisted asynchronous work, status,
   observability, retries, cancellation and provenance.
10. Field Operations Engine: GPS and geotagged observations, forms, offline
    operation and synchronization.
11. Visualization and Reporting Engine: maps, charts, PDF/export workflows
    and provenance display.
12. Security and Governance Engine: privacy, licensing, attribution, audit,
    scientific validation and quality assurance.

## Technology baseline

- Frontend: React, TypeScript, Material UI, MapLibre GL JS, optional CesiumJS
  and PWA capabilities.
- Backend: Python 3.11+, FastAPI, Pydantic, SQLAlchemy and Alembic.
- Data: PostgreSQL/PostGIS, Redis and MinIO/S3-compatible object storage.
- Scientific computing: GDAL, Rasterio, GeoPandas, Shapely, PyProj, NumPy,
  SciPy, Xarray, Dask and PySTAC/StackSTAC as needed.
- AI/ML: scikit-learn, PyTorch and MLflow only for concrete workflows.
- Quality and operations: Docker Compose, CI, Pytest, Ruff, mypy, Playwright,
  Prometheus and Grafana as milestones justify.

Pin compatible dependencies and retain the independent remote-sensing
environment. Do not install the entire technology list at once.

## Architecture boundaries

- `frontend/`: user interface, map rendering and charts; no scientific raster
  computation in browser code.
- `backend/`: API, authentication, metadata, permissions and orchestration.
- `analysis/`: algorithms and processing adapters independent of HTTP.
- `infrastructure/`: databases, storage, containers and deployment services.
- `geospatial/`: shared spatial types/contracts and adapters.
- `workflows/`: workflow definitions and orchestration contracts.
- `docs/`, `governance/`, `legal/`: technical, scientific, project and legal
  records.

## Data and scientific integrity

All data inputs are untrusted and must be size- and format-validated. User
uploads and generated products are stored outside Git. Explicitly preserve CRS,
units, nodata, alignment, resolution, extent and resampling method. Record
input IDs/checksums, source/license, acquisition time, processing parameters,
algorithm/software versions, validation, uncertainty, limitations, output
location and lineage.

Distinguish observations from satellite proxies, measurements, estimates,
susceptibility/suitability, physical model outputs and forecasts. Do not invent
scenes, measurements, model outputs or validation scores. Use spatial and
temporal holdouts that avoid leakage. Mark synthetic data as synthetic.

## Delivery milestones

### M0 — Repository and engineering baseline

Inspect code, confirm licensing and deployment assumptions, establish source
layout, CI, tests, security controls, architecture decisions and a prioritized
backlog.

### M1 — Runnable application shell

Frontend, FastAPI health/readiness, PostGIS, Redis and MinIO Compose services,
environment templates, setup documentation and smoke tests.

### M2 — GIS foundation

Safe upload/storage pipeline, dataset metadata and PostGIS footprints, vector
and raster adapters, MapLibre layer manager and legends.

### M3 — Imagery catalogue

Provider-neutral STAC query with AOI/date/collection filters, metadata,
licensing, provider access states and frontend preview.

### M4 — First analysis vertical slice

Validated NDVI workflow for a supported source with explicit bands/scaling,
cloud strategy, COG output, statistics, asynchronous job status and provenance.
LULC classification follows only when training and reference-data workflows
exist.

### M5 — Additional scientific modules

Implement one complete domain vertical slice at a time, including methods,
tests, documentation, validation and limitations.

### M6 — Production hardening

Authentication/authorization, quotas, observability, backups, security review,
deployment, governance and performance testing.

## Current execution authority

The repository's immediate state and approved next objective are recorded in
[PROJECT_STATUS.md](PROJECT_STATUS.md). The actionable ordered work is in
[TECHNICAL_BACKLOG.md](TECHNICAL_BACKLOG.md). Do not begin a major milestone
without explicit task scope and acceptance criteria.
