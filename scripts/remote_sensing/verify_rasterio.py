from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin


def main() -> None:
    data = np.array([[1.0, 2.0], [3.0, -9999.0]], dtype=np.float32)
    with tempfile.TemporaryDirectory(prefix="terranexus-raster-check-") as directory:
        raster_path = Path(directory) / "synthetic-check.tif"
        transform = from_origin(12.0, 45.0, 0.0001, 0.0001)
        with rasterio.open(
            raster_path,
            "w",
            driver="GTiff",
            width=2,
            height=2,
            count=1,
            dtype="float32",
            crs="EPSG:4326",
            transform=transform,
            nodata=-9999.0,
        ) as dataset:
            dataset.write(data, 1)

        with rasterio.open(raster_path) as dataset:
            if (dataset.width, dataset.height, dataset.count) != (2, 2, 1):
                raise RuntimeError("Rasterio GeoTIFF round-trip dimensions differ.")
            if dataset.crs is None or dataset.crs.to_epsg() != 4326:
                raise RuntimeError("Rasterio GeoTIFF round-trip CRS differs.")
            if dataset.transform != transform:
                raise RuntimeError(
                    "Rasterio GeoTIFF round-trip affine transform differs."
                )
            if dataset.nodata != -9999.0:
                raise RuntimeError("Rasterio GeoTIFF round-trip nodata differs.")
            np.testing.assert_array_equal(dataset.read(1), data)

    print(
        f"Rasterio {rasterio.__version__}; GDAL {rasterio.__gdal_version__}; "
        "GTiff synthetic round-trip passed."
    )


if __name__ == "__main__":
    main()
