from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from remote_sensing.indices._array import normalized_difference


def nbr(
    nir: ArrayLike,
    swir2: ArrayLike,
    *,
    nodata: float | int | None = None,
) -> np.ma.MaskedArray:
    """Normalized Burn Ratio: (NIR - SWIR2) / (NIR + SWIR2)."""
    return normalized_difference(nir, swir2, nodata=nodata)


def dnbr(
    pre_fire_nbr: ArrayLike,
    post_fire_nbr: ArrayLike,
    *,
    nodata: float | int | None = None,
) -> np.ma.MaskedArray:
    """Differenced NBR: pre-fire NBR minus post-fire NBR."""
    before = np.ma.asarray(pre_fire_nbr, dtype=np.float32)
    after = np.ma.asarray(post_fire_nbr, dtype=np.float32)
    if before.ndim != 2 or after.ndim != 2 or before.shape != after.shape:
        raise ValueError("Pre-fire and post-fire NBR arrays must be aligned 2D rasters.")
    before_mask = np.ma.getmaskarray(before) | ~np.isfinite(np.ma.getdata(before))
    after_mask = np.ma.getmaskarray(after) | ~np.isfinite(np.ma.getdata(after))
    if nodata is not None:
        before_mask |= np.ma.getdata(before) == nodata
        after_mask |= np.ma.getdata(after) == nodata
    return np.ma.array(
        np.ma.getdata(before) - np.ma.getdata(after),
        mask=before_mask | after_mask,
        dtype=np.float32,
    )
