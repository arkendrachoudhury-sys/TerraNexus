# Remote-Sensing Architecture

## Boundaries

`analysis/remote_sensing/` is a Python package for scientific algorithms,
metadata validation, local file processing, and STAC access. It has no FastAPI
or browser dependency. `backend/` owns HTTP, persistence, authorization, and
job orchestration; PostGIS stores spatial metadata and provenance, while raster
bytes stay in object storage or controlled external filesystems.

The current `workflows.pipeline` runs in-process and synchronously. It is
appropriate for small local operations and tests only. Long-running raster or
model jobs still require the asynchronous, persisted, observable job lifecycle
in the project architecture before production use.

## Inputs and outputs

- Spatial inputs require an explicit CRS. STAC AOIs are GeoJSON in EPSG:4326.
- Raster operations validate CRS, dimensions, band count, nodata and pixel
  resolution where those properties affect the operation.
- Reprojection and resampling require explicit destination CRS and resampling
  method. Mosaicking rejects CRS, resolution, or band-count mismatches.
- Output GeoTIFFs preserve source dimensions, CRS, affine transform and a
  declared nodata value.
- STAC discovery records item/collection identity, acquisition time, asset
  metadata, provider and licence when provided. Signed URL query strings are
  redacted from provenance summaries.
- Downloaded assets are opt-in, HTTPS-only and bounded by a caller-provided
  byte limit. A SHA-256 digest is returned for lineage.

## Persistence

`backend/app/models/remote_sensing.py` defines tables for datasets, STAC item
references, algorithms, processing jobs, parameters, output assets, provenance
and validation reports. The additive Alembic migration is
`backend/migrations/versions/0001_remote_sensing_metadata.py`. It is not
applied automatically; review and apply it through the normal migration process
after a database backup/change approval. Its downgrade drops these new tables
and is destructive.

Dataset footprints use a PostGIS geometry column with a GiST index. Raster
assets are represented by storage URIs and metadata, not stored as database
blobs. JSON fields retain processing parameters, software versions, validation
metrics and lineage.

## Security and operations

- Keep provider credentials in environment variables or a managed secret store.
- Do not pass authenticated catalogue credentials in URL query strings.
- Do not commit `.env`, image products, model weights, or scratch outputs.
- Do not auto-download results from STAC search.
- Dataset access/licence and signed-asset rules must be verified with the
  provider for each product and use case.
- This package does not configure public services, run migrations, or modify
  existing Docker volumes during setup.
