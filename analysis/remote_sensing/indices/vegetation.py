from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from remote_sensing.indices._array import aligned_bands, normalized_difference


def ndvi(
    nir: ArrayLike,
    red: ArrayLike,
    *,
    nodata: float | int | None = None,
) -> np.ma.MaskedArray:
    """Normalized Difference Vegetation Index: (NIR - red) / (NIR + red)."""
    return normalized_difference(nir, red, nodata=nodata)


def evi(
    nir: ArrayLike,
    red: ArrayLike,
    blue: ArrayLike,
    *,
    nodata: float | int | None = None,
    gain: float = 2.5,
    red_coefficient: float = 6.0,
    blue_coefficient: float = 7.5,
    canopy_background: float = 1.0,
) -> np.ma.MaskedArray:
    """Enhanced Vegetation Index using atmospherically corrected reflectance."""
    nir_band, red_band, blue_band = aligned_bands(nir, red, blue, nodata=nodata)
    denominator = (
        nir_band + red_coefficient * red_band - blue_coefficient * blue_band + canopy_background
    )
    result = gain * np.ma.divide(nir_band - red_band, denominator)
    return np.ma.masked_where((denominator == 0) | ~np.isfinite(result), result).astype(np.float32)


def savi(
    nir: ArrayLike,
    red: ArrayLike,
    *,
    nodata: float | int | None = None,
    soil_brightness: float = 0.5,
) -> np.ma.MaskedArray:
    """Soil Adjusted Vegetation Index with explicit soil-brightness factor L."""
    if soil_brightness < 0:
        raise ValueError("soil_brightness must be non-negative.")
    nir_band, red_band = aligned_bands(nir, red, nodata=nodata)
    denominator = nir_band + red_band + soil_brightness
    result = (1 + soil_brightness) * np.ma.divide(nir_band - red_band, denominator)
    return np.ma.masked_where((denominator == 0) | ~np.isfinite(result), result).astype(np.float32)
