from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from remote_sensing.indices._array import normalized_difference


def ndbi(
    swir1: ArrayLike,
    nir: ArrayLike,
    *,
    nodata: float | int | None = None,
) -> np.ma.MaskedArray:
    """Normalized Difference Built-up Index: (SWIR1 - NIR) / (SWIR1 + NIR)."""
    return normalized_difference(swir1, nir, nodata=nodata)
