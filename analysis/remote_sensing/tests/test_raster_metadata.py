import numpy as np
import pytest
import rasterio
from rasterio.crs import CRS
from remote_sensing.indices import write_index_raster
from remote_sensing.preprocessing.raster_validation import validate_raster
from remote_sensing.validation.quality_control import quality_control_raster


def test_raster_metadata_and_quality_report(raster_path) -> None:
    metadata = validate_raster(
        raster_path,
        expected_crs="EPSG:4326",
        expected_resolution=0.01,
        require_nodata=True,
    )
    assert (metadata.width, metadata.height, metadata.band_count) == (2, 2, 1)
    assert metadata.crs == CRS.from_epsg(4326)
    assert metadata.nodata == -9999

    report = quality_control_raster(raster_path)
    assert report.valid_pixel_count == 3
    assert report.nodata_pixel_count == 1
    assert report.minimum == 1
    assert report.maximum == 3


def test_index_geotiff_round_trip_preserves_spatial_metadata(raster_path, tmp_path) -> None:
    output_path = tmp_path / "synthetic_index.tif"
    values = np.ma.array(
        [[0.5, 0.25], [-0.5, 0.0]],
        mask=[[False, False], [False, True]],
        dtype=np.float32,
    )

    write_index_raster(values, raster_path, output_path)

    with rasterio.open(output_path) as dataset:
        assert (dataset.width, dataset.height, dataset.count) == (2, 2, 1)
        assert dataset.crs == CRS.from_epsg(4326)
        assert dataset.transform == validate_raster(raster_path).transform
        assert dataset.nodata == -9999.0
        assert dataset.read(1)[1, 1] == dataset.nodata
        np.testing.assert_allclose(dataset.read(1)[0], [0.5, 0.25])


def test_raster_validation_rejects_missing_nodata_requirement(raster_path, tmp_path) -> None:
    source = raster_path
    with pytest.raises(ValueError, match="Expected CRS"):
        validate_raster(source, expected_crs="EPSG:3857")
    with pytest.raises(ValueError, match="pixel resolution"):
        validate_raster(source, expected_resolution=30)
