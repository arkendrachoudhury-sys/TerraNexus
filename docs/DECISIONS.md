# Architecture Decision Records

## ADR-001: Open-source-first stack
Use React/MUI, FastAPI, PostGIS, GDAL/Rasterio, MapLibre, GeoServer and TiTiler as the initial stack. Commercial GIS tools may be optional interoperability paths, not runtime requirements.

## ADR-002: Imagery outside Git
Store raster/vector uploads and outputs in object storage. Git stores source code, schemas, configuration templates, docs and small permitted fixtures only.

## ADR-003: Asynchronous analysis
Long-running operations execute as background jobs. The API records job state and output references; workers perform processing.

## ADR-004: Provider adapters
Satellite and climate data sources are accessed through provider adapters so endpoint, authentication and collection changes do not leak through the application.

## ADR-005: Initial licence
The repository is released under the MIT License. A product owner must review and approve the licence before public distribution or a change of ownership.

## ADR-006: Independent scientific environment
The remote-sensing package uses a dedicated Python 3.11 environment and
platform-specific dependency lock. Preserve the existing backend virtual
environment and do not install the scientific stack into it. Add dependencies
only for a concrete implementation.

## ADR-007: No implied feature completeness
Navigation entries, plans and API capability labels are not evidence of
implemented features. Unimplemented functionality must remain explicitly
marked as planned or return a documented unsupported response; it must not
silently produce synthetic success.

## ADR-008: Repository and dataset boundary
Git stores source, documentation, small permitted fixtures and configuration
templates. Credentials, private data, user uploads, imagery and generated
scientific products remain outside Git. `.env.example` contains placeholders
only; local `.env` is ignored.

## ADR-009: BYOK is not yet implemented
Provider credentials must not be added to frontend code or logged. A future
Bring Your Own Key (BYOK) implementation requires authenticated tenant-scoped
storage, encryption with managed key separation, redaction, rotation,
revocation and tested access controls. This decision documents requirements;
it does not claim that credential encryption exists.
