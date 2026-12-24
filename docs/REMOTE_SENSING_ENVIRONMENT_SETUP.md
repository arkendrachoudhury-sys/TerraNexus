# Remote-Sensing Environment Setup

## Preserved project environments

The remote-sensing dependencies use a dedicated Conda prefix at
`%LOCALAPPDATA%\<workspace-folder>\remote-sensing-py311` built with Python
3.11.9. Keeping the environment in the short user-local path avoids Windows
MAX_PATH failures in deeply nested JupyterLab assets without changing the
system-wide long-path setting. The existing
`backend/.venv` is a separate FastAPI environment and is not modified by the
remote-sensing scripts. Python 3.14 is not used.

The initial pip install attempted to build GDAL from source and failed, so the
environment uses conda-forge for the native geospatial stack. The environment
specification pins Python 3.11.9, GDAL 3.12.3, Rasterio 1.4.4, GeoPandas 1.1.4,
Shapely 2.2.0, PyProj 3.7.2, Fiona 1.10.1 and NumPy 1.26.4. These versions were
solver-checked together against conda-forge. `conda-lock-win-64.txt` captures
exact Conda package URLs; `requirements-pip-win-py311.txt` hash-pins the Python
packages and their dependencies, excluding the GDAL binding managed by Conda.
Keep both locks specific to Windows x64.

## Install

From PowerShell at the repository root:

```powershell
.\scripts\remote_sensing\setup.ps1
```

The script checks for Python 3.11.9 and Conda/Micromamba, creates
user-local environment only if it does not exist, installs the pinned locks,
installs the local package without changing dependencies, and registers the
`terranexus-remote-sensing-py311` Jupyter kernel. If an existing environment or
kernel points to a different interpreter, it stops without replacing it.
Installation never writes to the system Python or `backend/.venv`.

Micromamba was bootstrapped as a portable user-local tool because no Conda
distribution was present during inspection. On another machine, install
Miniforge or Micromamba first. Do not install GDAL globally or repair the
backend venv.

## Verify

```powershell
.\scripts\remote_sensing\verify_environment.ps1
.\scripts\remote_sensing\verify_environment.ps1 -Component gdal
.\scripts\remote_sensing\verify_environment.ps1 -Component rasterio
.\scripts\remote_sensing\verify_rasterio.ps1
.\scripts\remote_sensing\test_postgis.ps1
```

The environment check prints installed package versions, GDAL and Rasterio
versions, and confirms the GTiff drivers. The raster check creates a tiny
temporary synthetic GeoTIFF, reopens it, and validates width, height, CRS,
transform and nodata. The PostGIS check reads `DATABASE_URL` from the process
environment or root `.env`, uses a temporary table, and prints neither the
connection string nor credentials. It does not apply schema migrations.

## Tests and quality

```powershell
.\scripts\remote_sensing\run_tests.ps1
.\scripts\remote_sensing\run_quality_checks.ps1
```

Unit tests use synthetic arrays and a synthetic local STAC item only. They make
no live STAC request and download no satellite data. The live PostGIS task is
separate and checks the existing database service.

## VS Code and Jupyter

The existing Python, Pylance and Jupyter extensions are already installed and
are recommended in `.vscode/extensions.json`. The environment is registered
under the Jupyter kernel name above. Select that kernel for remote-sensing
notebooks. Keep `backend/.venv` selected for backend work; no single workspace
default interpreter is forced because the repository intentionally has two
different Python environments.

## Data location

Copy `analysis/remote_sensing/.env.example` to an untracked
`analysis/remote_sensing/.env` only if local overrides are needed. Set
`REMOTE_SENSING_DATA_DIR` to a directory outside the repository. Never add
provider passwords, tokens, signed URLs, imagery, model weights or derived
large rasters to Git.
