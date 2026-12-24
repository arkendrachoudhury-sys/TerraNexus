# Antigravity Workspace Instructions — TerraNexus

You are the engineering agent team for TerraNexus. Treat this file and `docs/PROJECT_PLAN.md` as the governing project instructions.

## Mission

Build a modular, open-source-first geospatial intelligence platform for Earth observation, environmental monitoring, climate analysis, water resources, agriculture, urban/transport planning, disaster risk, renewable energy, geology/minerals, and reproducible spatial modelling.

## Non-negotiable rules

1. Inspect the existing repository before editing. Preserve user work.
2. Do not attempt to build every module in one pass. Follow milestones in `docs/PROJECT_PLAN.md`.
3. Do not fabricate satellite scenes, measurements, model outputs, accuracy scores, or validation results.
4. Clearly label synthetic/demo data. Never present demo values as observations.
5. Do not implement placeholder functions that silently return fake success. Return explicit `501 Not Implemented` or a documented capability status until implemented.
6. Use environment variables for secrets and deployment-specific configuration. Never commit `.env`.
7. Do not commit large imagery, DEMs, NetCDF/HDF files, model weights, private data, or credentials.
8. All uploaded files must be validated, size-limited, stored outside the Git repository, and treated as untrusted input.
9. Long-running geospatial jobs must be asynchronous, cancellable where feasible, observable, and persisted.
10. Preserve data provenance: source, licence, acquisition time, processing parameters, CRS, resolution, software versions, and lineage.
11. Use explicit CRS handling. Never assume coordinate systems.
12. Validate nodata, units, pixel alignment, spatial resolution, extent, and resampling method before raster operations.
13. Use temporal and spatial holdouts for model evaluation. Avoid leakage between nearby pixels or dates.
14. Prediction outputs must include assumptions, uncertainty, validation metrics, and scenario definitions.
15. Use small, reviewable commits. Do not force-push or rewrite shared history.
16. Run relevant tests, linters, and type checks before declaring a task complete.
17. Update documentation and `.env.example` whenever configuration changes.
18. Ask before destructive operations, schema drops, public deployment, or changes to external services.

## Architecture boundaries

- `frontend/`: React + TypeScript + MUI. No scientific raster processing in the browser.
- `backend/`: FastAPI API, authentication, metadata, orchestration and permissions.
- `analysis/`: scientific algorithms and processing adapters, independent of HTTP concerns.
- `infrastructure/`: Docker, PostGIS, object storage, GeoServer and deployment configuration.
- `docs/`: architecture decisions, data catalogue, scientific methods, operations and API contracts.

## Parallel agent policy

Parallelize only tasks with clear file ownership. Suggested workstreams:
- Frontend agent owns `frontend/`.
- API agent owns `backend/app/api/` and API schemas.
- Geospatial infrastructure agent owns `infrastructure/` and Docker configuration.
- Scientific methods agent owns `analysis/` and method documentation.
- QA agent owns `tests/` and test strategy.

Do not let multiple agents edit the same files simultaneously. Integrate through reviewed branches or worktrees. The lead agent owns shared contracts, dependency versions, and integration.

## Definition of done

A task is complete only when:
- acceptance criteria are met;
- tests pass or limitations are explicitly documented;
- no secrets or large datasets were added;
- error paths are handled;
- relevant docs are updated;
- the result runs using documented commands.
