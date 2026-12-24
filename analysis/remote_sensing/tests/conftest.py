from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin


@pytest.fixture
def raster_path(tmp_path: Path) -> Path:
    path = tmp_path / "synthetic_test_raster.tif"
    values = np.array([[1, 2], [3, -9999]], dtype=np.int16)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=2,
        height=2,
        count=1,
        dtype="int16",
        crs="EPSG:4326",
        transform=from_origin(10, 20, 0.01, 0.01),
        nodata=-9999,
    ) as dataset:
        dataset.write(values, 1)
    return path
