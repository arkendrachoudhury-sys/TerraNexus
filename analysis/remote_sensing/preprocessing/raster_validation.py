from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import rasterio
from rasterio.crs import CRS
from rasterio.transform import Affine


@dataclass(frozen=True)
class RasterMetadata:
    width: int
    height: int
    band_count: int
    crs: CRS
    transform: Affine
    resolution: tuple[float, float]
    nodata: float | int | None
    dtypes: tuple[str, ...]


def validate_raster(
    path: str | Path,
    *,
    expected_crs: CRS | str | None = None,
    expected_resolution: float | tuple[float, float] | None = None,
    require_nodata: bool = False,
) -> RasterMetadata:
    with rasterio.open(path) as dataset:
        if dataset.width < 1 or dataset.height < 1 or dataset.count < 1:
            raise ValueError("Raster dimensions and band count must be positive.")
        if dataset.crs is None:
            raise ValueError("Raster CRS is missing; assign or repair it before processing.")
        if expected_crs is not None and dataset.crs != CRS.from_user_input(expected_crs):
            raise ValueError(f"Expected CRS {expected_crs}, found {dataset.crs}.")
        if require_nodata and dataset.nodata is None:
            raise ValueError("Raster nodata must be explicitly defined.")

        resolution = tuple(abs(value) for value in dataset.res)
        if expected_resolution is not None:
            expected = (
                (expected_resolution, expected_resolution)
                if isinstance(expected_resolution, (int, float))
                else expected_resolution
            )
            if len(expected) != 2 or any(
                not math.isclose(actual, target, rel_tol=1e-6, abs_tol=1e-9)
                for actual, target in zip(resolution, expected, strict=True)
            ):
                raise ValueError(f"Expected pixel resolution {expected}, found {resolution}.")

        return RasterMetadata(
            width=dataset.width,
            height=dataset.height,
            band_count=dataset.count,
            crs=dataset.crs,
            transform=dataset.transform,
            resolution=resolution,
            nodata=dataset.nodata,
            dtypes=tuple(dataset.dtypes),
        )
