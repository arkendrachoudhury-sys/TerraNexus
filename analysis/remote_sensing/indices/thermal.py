from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike

from remote_sensing.indices._array import as_float_band


def landsat_c2_surface_temperature(
    st_band: ArrayLike,
    *,
    nodata: float | int | None = None,
    scale: float = 0.00341802,
    offset_kelvin: float = 149.0,
    output_units: str = "celsius",
) -> np.ma.MaskedArray:
    """Scale Landsat Collection 2 Level-2 ST_B10; this is not raw-DN LST retrieval."""
    if not math.isfinite(scale) or scale <= 0 or not math.isfinite(offset_kelvin):
        raise ValueError("The Landsat ST scale and offset must be finite; scale must be positive.")
    if output_units not in {"kelvin", "celsius"}:
        raise ValueError("output_units must be 'kelvin' or 'celsius'.")
    scaled = as_float_band(st_band, nodata) * scale + offset_kelvin
    if output_units == "celsius":
        scaled = scaled - np.float32(273.15)
    return np.ma.masked_where(~np.isfinite(scaled), scaled).astype(np.float32)
