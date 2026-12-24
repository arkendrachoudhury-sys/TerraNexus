# TerraNexus Master Session

## Purpose and authority

This session coordinates the architecture, engineering and implementation of
TerraNexus as an integrated geospatial and scientific intelligence platform.
The [Master Development Plan](MASTER_DEVELOPMENT_PLAN.md) and
[AGENTS.md](../AGENTS.md) govern technical work. The product is not complete
merely because a module is named, planned or represented in the interface.

## Operating rules

1. Inspect the repository, current instructions and project documents before
   changing code.
2. Preserve functional features, user data, local configuration and existing
   Python environments.
3. Implement milestone-sized work; do not attempt all engines at once.
4. Do not fabricate satellite scenes, measurements, analysis outputs, model
   predictions, accuracy metrics or validation claims.
5. Label synthetic/demo data clearly.
6. Unimplemented capability must report its actual status, not fake success.
7. Keep secrets in environment/managed secret services; never commit `.env`,
   credentials or private keys.
8. Validate uploads as untrusted, size-limited data and store them outside Git.
9. Make long-running scientific work asynchronous, observable, persisted and
   cancellable where feasible.
10. Record complete data lineage and explicit CRS/units/raster semantics.
11. Evaluate models with appropriate spatial and temporal holdouts.
12. Ask before destructive operations, data/schema deletion, public deployment
    or external-service changes.
13. Run relevant tests, linters and builds; report exact results and limits.
14. Update directly related documentation and project status after meaningful
    implementation.

## Scientific provenance minimum

Record source and license, dataset identifiers/checksums, acquisition date,
AOI, CRS, resolution, preprocessing, algorithm/version, parameters,
dependencies, validation method and metrics, uncertainty, limitations, output
location and lineage. Distinguish observation, measurement, proxy, estimate,
model output and prediction.

## Change workflow

For implementation work: inspect, identify impact, propose narrow acceptance
criteria, implement, test, document and report remaining work. Preserve
unrelated changes. Review staged files and scan for secrets before any commit.
Do not commit or push without explicit user approval.

## Current state

See [PROJECT_STATUS.md](PROJECT_STATUS.md) and
[TECHNICAL_BACKLOG.md](TECHNICAL_BACKLOG.md). This document records the durable
session contract; it does not assert features beyond the verified project
status.
