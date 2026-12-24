# TerraNexus — Product and Engineering Plan

## 1. Product vision

TerraNexus is a modular web GIS and Earth-observation platform. It provides a shared data and processing foundation for independent scientific applications. It is not a replacement for field surveys, engineering design, regulatory assessment, or authoritative operational forecasting.

## 2. Product domains

1. Earth observation and land monitoring: NDVI/NDWI/NDBI, LULC, change detection, forest monitoring.
2. Coastal intelligence: shoreline extraction/change rates, coastal exposure, sea-level context.
3. Water resources: groundwater potential, watershed, runoff, flood susceptibility and exposure.
4. Agriculture: crop monitoring, seasonal time series, yield modelling.
5. Urban intelligence: land surface temperature, heat exposure, urban expansion.
6. Disaster intelligence: cyclone track history, flood extent and damage/exposure.
7. Renewable energy: solar resource and GIS suitability; hydropower screening.
8. Geology and minerals: spectral anomaly mapping and prospectivity screening.
9. Transport: road networks, routing, accessibility, GPS observations and congestion analysis.
10. Climate: rainfall, temperature, humidity, climate scenarios and trend analysis.

Each module must declare required inputs, optional inputs, supported methods, output types, validation approach, known limitations, and provenance fields.

## 3. Recommended architecture

### Frontend
- React, TypeScript, Vite
- Material UI with custom glassmorphism theme
- MapLibre GL JS for 2D maps
- CesiumJS as a separately loaded 3D view
- TanStack Query for server state
- Zustand only for lightweight client state
- Recharts for charts

### Backend
- Python 3.11+
- FastAPI, Pydantic, SQLAlchemy 2, GeoAlchemy2
- PostgreSQL + PostGIS
- Celery + Redis for asynchronous jobs (introduce after basic API/job contract)
- MinIO/S3-compatible object storage
- GeoServer for OGC services
- TiTiler for COG tile delivery

### Processing
- GDAL, Rasterio, GeoPandas, Shapely, PyProj
- Xarray and Dask for multidimensional/time-series rasters
- GRASS GIS / WhiteboxTools where appropriate
- PySTAC Client for STAC discovery
- SNAP as an optional external processing dependency
- SWAT+ integrations via explicit adapters, not assumed availability

## 4. Imagery and data access strategy

Use three complementary pathways:

A. STAC discovery:
- Search public catalogues by AOI, date, collection, and cloud metadata.
- Store item metadata and asset references; do not assume every asset is anonymously downloadable.
- Support provider-specific authentication and terms.
- Keep provider endpoints configurable.

B. Cloud Optimized GeoTIFF:
- Read remote COGs using HTTP range requests where supported.
- Serve map tiles via TiTiler.
- Avoid downloading full scenes when only map visualization is required.

C. User-managed datasets:
- Upload GeoTIFF/COG, GeoPackage, GeoJSON, zipped Shapefile, CSV with coordinates, NetCDF and HDF where supported.
- Validate archives and reject path traversal, decompression bombs, unsupported formats, oversized files and malformed CRS metadata.
- Store objects in MinIO/S3; store metadata and spatial footprints in PostGIS.
- Never place user data in the source repository.

Suggested catalogue connectors (verify current API, collection IDs, access and licensing at implementation time):
- Copernicus Data Space Ecosystem STAC
- USGS Landsat services
- NASA Earthdata services
- Additional national/regional data providers as licensed and accessible

## 5. Core platform capabilities

- User, organization, project and study-area management
- Dataset catalogue and upload
- STAC search and imagery preview
- Layer manager with visibility, ordering, opacity, legends and metadata
- 2D map and optional 3D globe
- Processing job queue and progress
- Analysis configuration and reproducibility
- Export of raster/vector outputs and reports
- Audit log and role-based access
- API documentation

## 6. Scientific module specifications

### LULC and change detection
Inputs: multi-date imagery, training labels or reference data, AOI, class schema.
Methods: supervised classification (e.g. Random Forest), accuracy assessment, post-classification comparison, transition matrix.
Outputs: classified rasters, change map, area statistics, confusion matrix and provenance.
Future scenarios: only after historical backtesting and validation; state model assumptions.

### Groundwater potential
Support configurable thematic layers, not a hardcoded fixed list. Candidate layers include geology, lithology, soil, geomorphology, DEM, slope, aspect, curvature, lineament density, drainage density, rainfall, LULC, soil depth/texture/permeability, TWI, SPI, distance to rivers/faults, groundwater fluctuation and well observations.
Methods: AHP/weighted overlay, fuzzy methods, and supervised models where sufficient ground truth exists.
Require explicit standardization, direction of influence, weights, sensitivity analysis, and validation against independent wells. A suitability map is not a direct measurement of groundwater availability.

### Coastal change
Extract shorelines consistently across sensors/tides/seasons where possible. Report uncertainty and shoreline proxy. Distinguish shoreline movement from sea-level observations and vertical land motion. Provide EPR/LRR or equivalent statistics with transect spacing and uncertainty.

### Flood and hydrology
Distinguish flood susceptibility, satellite-observed flood extent, rainfall-runoff modelling and hydraulic inundation modelling. Do not label a susceptibility index as a hydraulic flood forecast. Record DEM conditioning, rainfall source, soil/land-cover assumptions and calibration.

### Agriculture and crop yield
Use crop-specific and season-specific models. Integrate phenology/time series, weather, soil and observed yield. Use spatial/temporal holdouts and report uncertainty. NDVI alone is not sufficient for defensible yield estimates.

### Urban heat
Distinguish satellite land-surface temperature from near-surface air temperature and heat-health exposure. Record sensor, emissivity assumptions, cloud masking, acquisition time and seasonal comparability.

### Mineral mapping
Spectral anomalies are screening evidence, not measured elemental concentrations. Quantitative iron/zinc concentration requires laboratory/field calibration and appropriate spectral methods.

### Solar and hydropower suitability
Treat GIS outputs as screening/suitability, not engineering feasibility. Apply exclusion constraints and document solar geometry, terrain, access, ecology, geotechnical and hydrological assumptions.

### Cyclone and glacier
Separate historical analysis from operational forecasting. Glacier disappearance dates must not be inferred from simple linear extrapolation; use physically meaningful mass-balance/scenario methods and uncertainty.

### Transport
Use routable network topology, turn restrictions, road hierarchy and time-dependent edge costs when available. GPS tracking requires consent, access controls and retention policies.

## 7. Delivery milestones

### M0 — Repository and engineering baseline
- Inspect existing repository.
- Confirm project name, licence and deployment assumptions.
- Establish folder structure, architecture decisions and issue backlog.
- Add linting, formatting, tests and CI skeleton.

### M1 — Runnable application shell
- Vite React TypeScript frontend.
- MUI glass theme and responsive shell.
- FastAPI service with health endpoint.
- Docker Compose for PostGIS, Redis and MinIO.
- Environment configuration and setup docs.
- Basic frontend/backend smoke tests.

Acceptance: clean setup instructions work on a fresh machine; frontend loads; API health responds; database accepts a connection.

### M2 — GIS foundation
- MapLibre map with selectable basemap.
- Upload API and safe storage pipeline.
- Dataset metadata schema and PostGIS footprints.
- Vector display and raster display through service adapters.
- Layer manager and map legends.

Acceptance: a small licensed sample GeoJSON and GeoTIFF can be ingested, catalogued and visualized.

### M3 — Imagery catalogue
- STAC search endpoint.
- AOI/date/collection filters.
- Search results and metadata preview.
- Provider auth/configuration abstraction.
- COG/asset preview where supported.

Acceptance: real catalogue results are displayed with source metadata; unavailable assets are reported clearly.

### M4 — First analysis vertical slice
- NDVI workflow for a supported multispectral source.
- Explicit band mapping and scaling.
- Cloud masking strategy.
- COG output and statistics.
- Job status and provenance.
- LULC classification only after training/reference data workflow is established.

Acceptance: test against a known sample dataset; output is reproducible and metadata is recorded.

### M5 — Additional scientific modules
Implement one vertical slice at a time, each with methods, tests, docs, validation and limitations.

### M6 — Production hardening
Authentication, authorization, quotas, observability, backups, security review, deployment, data governance and performance testing.

## 8. Repository layout

```text
terranexus/
  AGENTS.md
  README.md
  .gitignore
  .env.example
  docker-compose.yml
  .gitlab-ci.yml
  frontend/
  backend/
  analysis/
  infrastructure/
  docs/
  tests/
  scripts/
```

## 9. Acceptance and quality gates

- No hardcoded credentials.
- No fake scientific outputs.
- Unit tests for algorithms and validation.
- API integration tests.
- Frontend component and smoke tests.
- Container health checks.
- Explicit CRS and nodata handling.
- Upload security checks.
- Job state persistence and error reporting.
- Reproducibility metadata for each analysis.
- Documentation for each supported data source and its licence/terms.
