from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from remote_sensing.preprocessing.cloud_masking import (
    mask_landsat_qa_pixel,
    mask_sentinel2_scl,
)
from remote_sensing.preprocessing.mosaicking import mosaic_rasters
from remote_sensing.preprocessing.reprojection import reproject_raster
from remote_sensing.preprocessing.resampling import resample_raster


def test_sentinel2_and_landsat_cloud_masks() -> None:
    image = np.ones((2, 2, 2), dtype=np.float32)
    scl = np.array([[4, 9], [6, 3]], dtype=np.uint8)
    masked_s2 = mask_sentinel2_scl(image, scl)
    assert not np.ma.getmaskarray(masked_s2)[:, 0, 0].any()
    assert np.ma.getmaskarray(masked_s2)[:, 0, 1].all()
    assert not np.ma.getmaskarray(masked_s2)[:, 1, 0].any()

    qa = np.array([[0, 1 << 3], [1 << 4, 1 << 5]], dtype=np.uint16)
    masked_landsat = mask_landsat_qa_pixel(image, qa)
    assert not np.ma.getmaskarray(masked_landsat)[:, 0, 0].any()
    assert np.ma.getmaskarray(masked_landsat)[:, 0, 1].all()
    assert np.ma.getmaskarray(masked_landsat)[:, 1, 1].all()


def test_resampling_and_reprojection_preserve_metadata(raster_path, tmp_path) -> None:
    resampled = resample_raster(
        raster_path,
        tmp_path / "resampled.tif",
        scale_factor=2,
        resampling=Resampling.nearest,
    )
    with rasterio.open(resampled) as dataset:
        assert (dataset.width, dataset.height) == (4, 4)
        assert dataset.crs.to_epsg() == 4326

    projected = reproject_raster(
        raster_path,
        tmp_path / "projected.tif",
        destination_crs="EPSG:3857",
        resampling=Resampling.nearest,
    )
    with rasterio.open(projected) as dataset:
        assert dataset.crs.to_epsg() == 3857
        assert dataset.width > 0 and dataset.height > 0
        assert dataset.nodata == -9999


def test_mosaic_combines_aligned_neighboring_tiles(tmp_path: Path) -> None:
    first = tmp_path / "first.tif"
    second = tmp_path / "second.tif"
    for path, left, values in (
        (first, 0, [[1, 2], [3, 4]]),
        (second, 2, [[5, 6], [7, 8]]),
    ):
        with rasterio.open(
            path,
            "w",
            driver="GTiff",
            width=2,
            height=2,
            count=1,
            dtype="int16",
            crs="EPSG:4326",
            transform=from_origin(left, 2, 1, 1),
            nodata=-9999,
        ) as dataset:
            dataset.write(np.asarray(values, dtype=np.int16), 1)

    output = mosaic_rasters([first, second], tmp_path / "mosaic.tif")

    with rasterio.open(output) as dataset:
        assert (dataset.width, dataset.height) == (4, 2)
        np.testing.assert_array_equal(dataset.read(1), [[1, 2, 5, 6], [3, 4, 7, 8]])


def test_sentinel2_mask_rejects_misaligned_inputs() -> None:
    with pytest.raises(ValueError, match="dimensions must match"):
        mask_sentinel2_scl(np.ones((2, 2)), np.ones((1, 2), dtype=np.uint8))
