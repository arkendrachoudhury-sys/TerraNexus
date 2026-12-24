from __future__ import annotations

import argparse
import importlib
import platform
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version

PACKAGE_IMPORTS = {
    "numpy": "numpy",
    "pandas": "pandas",
    "scipy": "scipy",
    "matplotlib": "matplotlib",
    "rasterio": "rasterio",
    "geopandas": "geopandas",
    "shapely": "shapely",
    "pyproj": "pyproj",
    "fiona": "fiona",
    "GDAL": "osgeo.gdal",
    "rioxarray": "rioxarray",
    "xarray": "xarray",
    "dask": "dask",
    "scikit-image": "skimage",
    "opencv-python": "cv2",
    "pystac": "pystac",
    "pystac-client": "pystac_client",
    "planetary-computer": "planetary_computer",
    "stackstac": "stackstac",
    "odc-stac": "odc.stac",
    "xarray-spatial": "xrspatial",
    "scikit-learn": "sklearn",
    "statsmodels": "statsmodels",
    "torch": "torch",
    "torchvision": "torchvision",
    "torchgeo": "torchgeo",
    "rio-tiler": "rio_tiler",
    "titiler-core": "titiler.core",
    "geoalchemy2": "geoalchemy2",
    "sqlalchemy": "sqlalchemy",
    "psycopg": "psycopg",
    "jupyterlab": "jupyterlab",
    "ipykernel": "ipykernel",
    "pytest": "pytest",
    "pytest-cov": "pytest_cov",
    "ruff": "ruff",
    "mypy": "mypy",
}


def verify_gdal() -> None:
    from osgeo import gdal

    driver = gdal.GetDriverByName("GTiff")
    if driver is None:
        raise RuntimeError("GDAL GTiff driver is unavailable.")
    gdalinfo = shutil.which("gdalinfo")
    if gdalinfo is None:
        raise RuntimeError(
            "GDAL command-line tools are not on the active environment PATH."
        )
    command_result = subprocess.run(
        [gdalinfo, "--version"],
        check=True,
        capture_output=True,
        text=True,
    )
    print(
        f"GDAL {gdal.VersionInfo('RELEASE_NAME')}; "
        f"{command_result.stdout.strip()}; GTiff driver available"
    )


def verify_rasterio() -> None:
    import rasterio

    with rasterio.Env() as environment:
        drivers = environment.drivers()
    if "GTiff" not in drivers:
        raise RuntimeError("Rasterio GTiff driver is unavailable.")
    print(
        f"Rasterio {rasterio.__version__}; linked GDAL {rasterio.__gdal_version__}; "
        "GTiff driver available"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gdal-only", action="store_true")
    parser.add_argument("--rasterio-only", action="store_true")
    arguments = parser.parse_args()

    if arguments.gdal_only:
        verify_gdal()
        return
    if arguments.rasterio_only:
        verify_rasterio()
        return

    if sys.version_info[:3] != (3, 11, 9):
        raise RuntimeError(
            f"Expected Python 3.11.9; found {platform.python_version()}."
        )

    for package, module_name in PACKAGE_IMPORTS.items():
        importlib.import_module(module_name)
        try:
            installed_version = version(package)
        except PackageNotFoundError as error:
            raise RuntimeError(f"Package metadata missing for {package}.") from error
        print(f"{package}=={installed_version}")

    verify_gdal()
    verify_rasterio()


if __name__ == "__main__":
    main()
