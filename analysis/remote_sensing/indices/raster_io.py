from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from numpy.typing import ArrayLike


def write_index_raster(
    values: ArrayLike,
    source_path: str | Path,
    destination_path: str | Path,
    *,
    nodata: float = -9999.0,
) -> Path:
    index = np.ma.asarray(values, dtype=np.float32)
    destination_path = Path(destination_path)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(source_path) as source:
        if source.crs is None:
            raise ValueError("Source raster CRS is required to write a georeferenced index.")
        if index.shape != (source.height, source.width):
            raise ValueError("Index dimensions must match the source raster.")
        output = np.ma.filled(index, nodata).astype(np.float32, copy=False)
        profile = source.profile.copy()
        profile.update(count=1, dtype="float32", nodata=nodata)
        with rasterio.open(destination_path, "w", **profile) as target:
            target.write(output, 1)
    return destination_path
