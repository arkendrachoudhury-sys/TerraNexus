from __future__ import annotations

from pathlib import Path

import rasterio
from rasterio.crs import CRS
from rasterio.warp import Resampling, calculate_default_transform, reproject


def reproject_raster(
    source_path: str | Path,
    destination_path: str | Path,
    *,
    destination_crs: CRS | str,
    resampling: Resampling,
) -> Path:
    destination = CRS.from_user_input(destination_crs)
    with rasterio.open(source_path) as source:
        if source.crs is None:
            raise ValueError("Source raster CRS is required for reprojection.")
        transform, width, height = calculate_default_transform(
            source.crs,
            destination,
            source.width,
            source.height,
            *source.bounds,
        )
        if width < 1 or height < 1:
            raise ValueError("Calculated destination raster dimensions must be positive.")
        profile = source.profile.copy()
        profile.update(crs=destination, transform=transform, width=width, height=height)
        destination_path = Path(destination_path)
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(destination_path, "w", **profile) as target:
            for band_number in range(1, source.count + 1):
                reproject(
                    source=rasterio.band(source, band_number),
                    destination=rasterio.band(target, band_number),
                    src_transform=source.transform,
                    src_crs=source.crs,
                    src_nodata=source.nodata,
                    dst_transform=transform,
                    dst_crs=destination,
                    dst_nodata=source.nodata,
                    resampling=resampling,
                )
    return destination_path
