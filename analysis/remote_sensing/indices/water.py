from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from remote_sensing.indices._array import normalized_difference


def ndwi(
    green: ArrayLike,
    nir: ArrayLike,
    *,
    nodata: float | int | None = None,
) -> np.ma.MaskedArray:
    """McFeeters NDWI: (green - NIR) / (green + NIR)."""
    return normalized_difference(green, nir, nodata=nodata)


def mndwi(
    green: ArrayLike,
    swir1: ArrayLike,
    *,
    nodata: float | int | None = None,
) -> np.ma.MaskedArray:
    """Modified NDWI: (green - SWIR1) / (green + SWIR1)."""
    return normalized_difference(green, swir1, nodata=nodata)
