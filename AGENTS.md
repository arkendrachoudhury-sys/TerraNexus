# TerraNexus Agent and Engineering Guide

This is the canonical instruction set for every human and AI contributor,
including GitHub Copilot Agent and Google Jules. Read it before editing. The
project plans define milestone scope; `docs/SCIENTIFIC_GOVERNANCE.md` and
`docs/REPOSITORY_SECURITY.md` add domain-specific requirements. If instructions
conflict, stop and ask the maintainer rather than silently choosing a design.

## Mission and scope

Build a modular, open-source-first geospatial intelligence platform for Earth
observation, environmental monitoring, climate, water, agriculture, urban and
transport planning, disaster risk, renewable energy, geology/minerals and
reproducible spatial modelling. Follow the approved scope and current execution
authority in `docs/PROJECT_PLAN.md`, `docs/MASTER_DEVELOPMENT_PLAN.md`,
`docs/PROJECT_STATUS.md` and `docs/TECHNICAL_BACKLOG.md`. Do not implement
multiple milestones or unrelated capabilities in one change.

## Architecture and technical baseline

- `frontend/`: React, TypeScript, Vite and MUI UI; MapLibre for 2D maps and
  optional separately loaded Cesium for 3D. Render and request data; do not
  implement scientific raster processing in the browser.
- `backend/`: Python 3.11+, FastAPI, Pydantic, SQLAlchemy 2 and GeoAlchemy2
  APIs, authentication, authorization, metadata and job orchestration. Keep
  transport concerns out of scientific algorithms.
- `analysis/`: reusable scientific methods and processing adapters independent
  of HTTP; retain the dedicated `analysis/remote_sensing/` environment and
  dependency constraints.
- `geospatial/`: shared spatial types, contracts and adapters.
- `workflows/`: workflow definitions and orchestration contracts. Long-running
  work must be asynchronous, persisted, observable and cancellable where
  feasible; surface failures and progress.
- `infrastructure/`: Docker, PostGIS, Redis, object storage, GeoServer and
  deployment configuration.
- `docs/`, `governance/`, `legal/`: technical, scientific, operational,
  project-governance and licensing records.

The established data baseline is PostgreSQL/PostGIS, Redis and MinIO/S3
compatible storage. Use GDAL, Rasterio, GeoPandas, Shapely, PyProj, Xarray,
Dask and STAC tools only where appropriate to the approved feature. Do not
introduce a technology or dependency solely because it appears in a future
architecture plan. Preserve public interfaces and explicit capability/error
behavior.

## Change and coding standards

1. Inspect relevant implementation, tests, docs and Git status before changes.
   Preserve existing work; make focused, reviewable changes and do not revert
   unrelated edits.
2. Follow local formatting, naming, typing, localization and error-handling
   patterns. Prefer clear types and validation over casts or duplicated
   helpers. Do not add broad exception catches, silent defaults or
   success-shaped fallbacks.
3. Keep frontend, API, analysis, workflow and infrastructure boundaries above.
   Scientific code must not depend on FastAPI. Keep shared API/schema contracts
   consistent with all direct callers and document intentional behavior
   changes.
4. Validate user input at trust boundaries. Return explicit errors and useful
   status; an unsupported capability must be documented or return `501 Not
   Implemented`, never pretend to have run.
5. Add a focused test for each new behavior or fixed defect. Do not add tests
   that merely restate constants or framework behavior. Update directly related
   docs and `.env.example` when configuration changes.
6. Never build or claim a feature beyond the current approved milestone.
   Preserve backwards compatibility unless acceptance criteria explicitly
   require otherwise.

## Geospatial and scientific integrity

- Never fabricate satellite scenes, observations, measurements, outputs,
  validation results, accuracy scores or model performance. Clearly label
  synthetic/demo/test data and never present it as an observation.
- Distinguish observed measurements, satellite-derived proxies, estimates,
  susceptibility/suitability indices, physical model outputs and forecasts.
  A suitability or susceptibility map is not a measurement, forecast or
  engineering determination.
- For raster work, explicitly validate CRS, units, nodata/masks, pixel
  alignment, resolution, extent and resampling method. Never assume or silently
  invent a CRS.
- Preserve provenance: source and licence, acquisition time, inputs and
  lineage, AOI/CRS, resolution, processing parameters, method/software
  versions, validation data and metrics, uncertainty, limitations and output
  identity.
- Use spatial and temporal holdouts appropriate to the question; avoid leakage
  across nearby pixels, sites, subjects or dates. Report uncertainty and
  limitations. State plainly when validation has not been performed.
- Each scientific workflow must document supported inputs, assumptions,
  method, validation approach, output types, limitations and failure modes.
  Respect source licences and attribution terms.

## Security, privacy and data handling

- Secrets belong in environment variables or approved secret stores. Never
  read secrets into logs, PRs, issues, screenshots, test output or generated
  docs. Never commit `.env`, tokens, credentials, private keys or certificates.
  `.env.example` must contain placeholders only.
- Do not commit private/user datasets, uploads, imagery, DEMs, NetCDF/HDF,
  database dumps, model weights or generated scientific products. Keep only
  small, licensed and documented fixtures in Git; synthetic fixtures must be
  explicitly identified.
- Treat uploads and external data as untrusted. Validate file type and size;
  reject unsafe archives, path traversal and decompression bombs; store data
  outside the repository and enforce access and retention controls.
- Use least-privilege workflow permissions. Do not expose production secrets
  to pull-request or fork code; do not use `pull_request_target` to execute
  untrusted code. Review third-party actions and dependency changes.
- On suspected credential exposure, stop publication, privately notify the
  maintainer, revoke/rotate the credential and assess history/log exposure.
  Never rewrite shared Git history without explicit maintainer approval.
- Ask before destructive operations, schema drops, public deployment or
  changes to external services.

## Tests and verification

Run the smallest relevant checks and report exact commands/results. Do not
claim a check passed if it was not run.

- Backend: from `backend/`, install `.[dev]`, then run `ruff check app tests`
  and `pytest`.
- Frontend: from `frontend/`, run `npm ci`, `npm run lint`, `npm test` and
  `npm run build`.
- Remote sensing: use its documented Python 3.11 environment and pinned
  platform lock/setup; run its `pytest` suite and relevant Ruff checks.
- For infrastructure/configuration changes, validate syntax and use focused
  smoke checks where available. Do not claim a live service, deployment,
  authorization or repository setting was verified without evidence.

## GitHub Copilot Agent and Google Jules collaboration

- Both agents follow this file and the same project/scientific/security
  documents. Do not maintain divergent agent-specific technical contracts.
- Work independently on separate feature branches created from the latest
  `main`; use `copilot/<short-task>` or `jules/<short-task>` names. Never
  commit directly to `main`, force-push, or modify another agent's branch.
- Keep each task bounded to its acceptance criteria. Before editing, inspect
  branch/status and current docs. Do not start overlapping work on the same
  files; coordinate ownership with the maintainer when overlap is unavoidable.
- Commit only task-related files. Review staged paths for secrets, datasets and
  generated files. Push the feature branch and open a PR against `main`;
  include summary, acceptance criteria, tests, scientific/data implications,
  security implications and limitations.
- Do not merge your own PR, bypass required checks/reviews or approve another
  agent's work on your own behalf. A human maintainer reviews and merges after
  required CI and an independent approval.
- If instructions, API contracts, data assumptions or branch state conflict,
  stop and ask the maintainer. Do not guess, overwrite, or claim an external
  integration is authorized.

## Definition of done

Acceptance criteria are met; relevant tests/lint/build checks pass or
limitations are explicit; errors and unsupported cases are handled; related
docs are updated; no secret, private dataset or large data file was added; and
the feature can be run using documented commands.
