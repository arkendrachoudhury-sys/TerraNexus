from __future__ import annotations

import math
from contextlib import ExitStack
from pathlib import Path

import rasterio
from rasterio.merge import merge


def mosaic_rasters(
    source_paths: list[str | Path],
    destination_path: str | Path,
) -> Path:
    if len(source_paths) < 2:
        raise ValueError("A mosaic requires at least two source rasters.")

    destination_path = Path(destination_path)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        sources = [stack.enter_context(rasterio.open(path)) for path in source_paths]
        reference = sources[0]
        if reference.crs is None:
            raise ValueError("Source raster CRS is required for mosaicking.")
        if not math.isclose(reference.transform.b, 0.0, abs_tol=1e-9) or not math.isclose(
            reference.transform.d, 0.0, abs_tol=1e-9
        ):
            raise ValueError("Rotated raster grids must be normalized before mosaicking.")
        for source in sources[1:]:
            if source.crs != reference.crs:
                raise ValueError("All mosaic inputs must use the same CRS; reproject explicitly.")
            if source.res != reference.res:
                raise ValueError("All mosaic inputs must use the same resolution.")
            if source.count != reference.count:
                raise ValueError("All mosaic inputs must have the same number of bands.")
            if source.nodata != reference.nodata:
                raise ValueError("All mosaic inputs must use the same nodata value.")
            if any(
                not math.isclose(actual, expected, abs_tol=1e-9)
                for actual, expected in zip(
                    (source.transform.b, source.transform.d),
                    (reference.transform.b, reference.transform.d),
                    strict=True,
                )
            ):
                raise ValueError("Rotated raster grids must be normalized before mosaicking.")
            column_offset = (source.transform.c - reference.transform.c) / reference.res[0]
            row_offset = (source.transform.f - reference.transform.f) / reference.res[1]
            if not math.isclose(
                column_offset, round(column_offset), abs_tol=1e-6
            ) or not math.isclose(row_offset, round(row_offset), abs_tol=1e-6):
                raise ValueError("Mosaic inputs must be aligned to the same pixel grid.")

        data, transform = merge(sources, nodata=reference.nodata)
        if data.shape[1] < 1 or data.shape[2] < 1:
            raise ValueError("Mosaic result has empty dimensions.")
        profile = reference.profile.copy()
        profile.update(
            driver="GTiff",
            width=data.shape[2],
            height=data.shape[1],
            transform=transform,
            nodata=reference.nodata,
        )
        with rasterio.open(destination_path, "w", **profile) as target:
            target.write(data)
    return destination_path
