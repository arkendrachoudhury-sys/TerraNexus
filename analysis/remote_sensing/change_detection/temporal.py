from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from remote_sensing.indices._array import aligned_bands


def raster_difference(
    earlier: ArrayLike,
    later: ArrayLike,
    *,
    nodata: float | int | None = None,
) -> np.ma.MaskedArray:
    """Return later minus earlier for aligned single-band rasters."""
    before, after = aligned_bands(earlier, later, nodata=nodata)
    return np.ma.array(
        np.ma.getdata(after) - np.ma.getdata(before),
        mask=np.ma.getmaskarray(before) | np.ma.getmaskarray(after),
        dtype=np.float32,
    )


def temporal_difference(
    raster_stack: ArrayLike,
    *,
    earlier_index: int,
    later_index: int,
    nodata: float | int | None = None,
) -> np.ma.MaskedArray:
    """Compare two time slices of a (time, rows, columns) raster stack."""
    stack = np.ma.asarray(raster_stack)
    if stack.ndim != 3 or stack.shape[0] < 2:
        raise ValueError("raster_stack must have shape (time, rows, columns).")
    if not 0 <= earlier_index < stack.shape[0] or not 0 <= later_index < stack.shape[0]:
        raise IndexError("Temporal indices are outside the raster stack.")
    if earlier_index == later_index:
        raise ValueError("Temporal comparison requires two different time indices.")
    return raster_difference(
        stack[earlier_index],
        stack[later_index],
        nodata=nodata,
    )
