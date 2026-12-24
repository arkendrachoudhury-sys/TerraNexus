from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS


@dataclass(frozen=True)
class RasterQualityReport:
    width: int
    height: int
    band_count: int
    crs: str
    valid_pixel_count: int
    nodata_pixel_count: int
    nonfinite_pixel_count: int
    minimum: float | None
    maximum: float | None


def quality_control_raster(
    path: str | Path,
    *,
    expected_crs: CRS | str | None = None,
) -> RasterQualityReport:
    with rasterio.open(path) as dataset:
        if dataset.crs is None:
            raise ValueError("Raster CRS is missing.")
        if expected_crs is not None and dataset.crs != CRS.from_user_input(expected_crs):
            raise ValueError(f"Expected CRS {expected_crs}, found {dataset.crs}.")
        values = dataset.read(masked=True)
        data = np.ma.getdata(values)
        mask = np.ma.getmaskarray(values)
        finite = np.isfinite(data)
        valid = ~mask & finite
        valid_values = data[valid]
        return RasterQualityReport(
            width=dataset.width,
            height=dataset.height,
            band_count=dataset.count,
            crs=dataset.crs.to_string(),
            valid_pixel_count=int(valid.sum()),
            nodata_pixel_count=int(mask.sum()),
            nonfinite_pixel_count=int((~finite & ~mask).sum()),
            minimum=float(valid_values.min()) if valid_values.size else None,
            maximum=float(valid_values.max()) if valid_values.size else None,
        )
