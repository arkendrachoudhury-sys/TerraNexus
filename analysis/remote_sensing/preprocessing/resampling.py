from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import Affine


def resample_raster(
    source_path: str | Path,
    destination_path: str | Path,
    *,
    scale_factor: float,
    resampling: Resampling,
) -> Path:
    if not math.isfinite(scale_factor) or scale_factor <= 0:
        raise ValueError("scale_factor must be finite and greater than zero.")

    destination_path = Path(destination_path)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(source_path) as source:
        if source.crs is None:
            raise ValueError("Source raster CRS is required for resampling.")
        width = round(source.width * scale_factor)
        height = round(source.height * scale_factor)
        if width < 1 or height < 1:
            raise ValueError("scale_factor produces empty raster dimensions.")
        data = source.read(
            out_shape=(source.count, height, width),
            resampling=resampling,
            masked=True,
        )
        transform = source.transform * Affine.scale(
            source.width / width,
            source.height / height,
        )
        profile = source.profile.copy()
        profile.update(width=width, height=height, transform=transform)
        with rasterio.open(destination_path, "w", **profile) as target:
            if source.nodata is not None:
                target.write(data.filled(source.nodata))
            else:
                target.write(np.ma.getdata(data))
                pixel_mask = np.ma.getmaskarray(data).any(axis=0)
                if pixel_mask.any():
                    target.write_mask((~pixel_mask).astype(np.uint8) * 255)
    return destination_path
