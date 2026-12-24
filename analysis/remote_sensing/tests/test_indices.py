import numpy as np
import pytest
from remote_sensing.indices import (
    dnbr,
    evi,
    landsat_c2_surface_temperature,
    mndwi,
    nbr,
    ndbi,
    ndvi,
    ndwi,
    savi,
)


def test_ndvi_expected_values_and_zero_denominator_mask() -> None:
    nir = np.array([[0.8, 0.4], [0.2, 0.0]], dtype=np.float32)
    red = np.array([[0.2, 0.2], [0.6, 0.0]], dtype=np.float32)

    result = ndvi(nir, red)

    np.testing.assert_allclose(result[0, :], [0.6, 1 / 3], rtol=1e-6)
    assert result[1, 0] == pytest.approx(-0.5)
    assert np.ma.getmaskarray(result)[1, 1]


def test_optical_index_formulas() -> None:
    nir = np.array([[0.8, 0.4]], dtype=np.float32)
    red = np.array([[0.2, 0.2]], dtype=np.float32)
    green = np.array([[0.8, 0.1]], dtype=np.float32)
    blue = np.array([[0.1, 0.05]], dtype=np.float32)
    swir1 = np.array([[0.2, 0.3]], dtype=np.float32)
    swir2 = np.array([[0.1, 0.2]], dtype=np.float32)

    assert evi(nir, red, blue)[0, 0] == pytest.approx(2.5 * 0.6 / 2.25)
    assert savi(nir, red)[0, 0] == pytest.approx(0.6)
    assert ndwi(green, nir)[0, 0] == pytest.approx(0.0)
    assert mndwi(green, swir1)[0, 0] == pytest.approx(0.6 / 1.0)
    assert ndbi(swir1, nir)[0, 0] == pytest.approx(-0.6 / 1.0)
    assert nbr(nir, swir2)[0, 0] == pytest.approx(0.7 / 0.9)
    assert dnbr(nbr(nir, swir2), nbr(red, swir1))[0, 0] == pytest.approx(0.7 / 0.9)


def test_index_nodata_and_band_shape_validation() -> None:
    result = ndvi(
        np.array([[0.8, -9999]], dtype=np.float32),
        np.array([[0.2, 0.1]], dtype=np.float32),
        nodata=-9999,
    )
    assert np.ma.getmaskarray(result)[0, 1]
    with pytest.raises(ValueError, match="identical dimensions"):
        ndvi(np.ones((2, 2)), np.ones((3, 2)))
    with pytest.raises(ValueError, match="soil_brightness"):
        savi(np.ones((2, 2)), np.ones((2, 2)), soil_brightness=-0.1)


def test_landsat_c2_temperature_uses_calibrated_st_band_and_masks_nodata() -> None:
    result = landsat_c2_surface_temperature(
        np.array([[43000, -9999]], dtype=np.int16),
        nodata=-9999,
    )
    assert result[0, 0] == pytest.approx(43000 * 0.00341802 + 149.0 - 273.15)
    assert np.ma.getmaskarray(result)[0, 1]
