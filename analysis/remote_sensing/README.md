# TerraNexus Remote Sensing

This package provides reusable Python 3.11 remote-sensing building blocks. It
does not download imagery during installation or make scientific outputs from
demo inputs. Synthetic arrays and the local STAC fixture in `tests/` are test
fixtures only.

## Package layout

- `config/`: STAC endpoint and local data location settings.
- `data/`: ignored local cache layout; keep all imagery outside Git.
- `ingestion/`: bounded STAC search, item provenance summaries and explicit,
  size-limited asset caching for Sentinel-1 GRD, Sentinel-2 L2A, Landsat C2 L2,
  MODIS, and configurable VIIRS catalogues.
- `preprocessing/`: cloud QA masks, raster validation, explicit reprojection,
  resampling, and same-CRS mosaicking.
- `indices/`: NDVI, EVI, SAVI, NDWI, MNDWI, NDBI, NBR, dNBR and calibrated
  Landsat Collection 2 ST_B10 scaling.
- `classification/`: Random Forest and K-means baselines plus reference-based
  confusion matrix, overall accuracy, precision, recall and F1.
- `change_detection/`: aligned raster differencing, temporal comparison and
  land-cover transitions.
- `visualization/`: local raster rendering and continuous legends.
- `validation/`: raster QC summaries and explicit uncertainty propagation.
- `workflows/`: synchronous local pipeline composition; this is not a job
  queue or a substitute for persisted, cancellable processing jobs.
- `tests/`: offline unit tests using small synthetic fixtures.

## Setup and checks

From the repository root in PowerShell:

```powershell
.\scripts\remote_sensing\setup.ps1
.\scripts\remote_sensing\verify_environment.ps1
.\scripts\remote_sensing\verify_environment.ps1 -Component gdal
.\scripts\remote_sensing\verify_environment.ps1 -Component rasterio
.\scripts\remote_sensing\verify_rasterio.ps1
.\scripts\remote_sensing\test_postgis.ps1
.\scripts\remote_sensing\run_tests.ps1
.\scripts\remote_sensing\run_quality_checks.ps1
```

The Conda environment and `conda-lock-win-64.txt` pin the Windows Python 3.11
native geospatial stack. `requirements-pip-win-py311.txt` hash-pins the
remaining Python packages and their dependencies. GDAL 3.12.3, Rasterio
1.4.4, and NumPy 1.26.4 are resolved together; the GDAL binding is installed
only by Conda. Do not copy these Windows locks to another operating system.

## STAC discovery and asset caching

The default public catalogue endpoint is the Microsoft Planetary Computer STAC
API. Search requires an AOI geometry in longitude/latitude (EPSG:4326), an
explicit date range, and a collection. Search is capped at 100 items by default.
Cloud filtering is applied only when an item reports `eo:cloud_cover`; SAR items
do not receive an optical cloud filter.

Collection IDs are provider-specific. Sentinel-1 GRD (`sentinel-1-grd`),
Sentinel-2 L2A (`sentinel-2-l2a`), Landsat Collection 2 Level-2
(`landsat-c2-l2`), and MODIS MOD09A1 (`modis-09A1-061`) are configured for that
catalogue. VIIRS collection IDs are intentionally not guessed; provide a
provider-verified collection ID through `REMOTE_SENSING_VIIRS_COLLECTION` or
the search call.

Discovery returns STAC items and collection licence metadata. Asset access may
require signing, credentials, or acceptance of provider terms. Nothing is
downloaded automatically. `cache_asset()` requires an explicit positive
`max_bytes`, accepts HTTPS assets only, enforces that limit while streaming, and
returns a SHA-256 digest. Use `REMOTE_SENSING_DATA_DIR` to cache outside the
repository. Do not log signed URLs or commit access tokens.

## Scientific use

Index inputs must be aligned 2D reflectance arrays with bands mapped to the
correct sensor product. The formulas and limitations are specified in
[`REMOTE_SENSING_SCIENTIFIC_METHODS.md`](../../docs/REMOTE_SENSING_SCIENTIFIC_METHODS.md).
No algorithm in this package performs atmospheric correction. Sentinel-1
GRD is SAR data and must not be sent through optical indices. The temperature
helper only scales an already processed Landsat Collection 2 Level-2 ST_B10
product; it is not raw thermal-DN LST retrieval.

See:

- [Architecture](../../docs/REMOTE_SENSING_ARCHITECTURE.md)
- [Data catalogue and licensing](../../docs/REMOTE_SENSING_DATA_SOURCES.md)
- [Environment installation and verification](../../docs/REMOTE_SENSING_ENVIRONMENT_SETUP.md)
