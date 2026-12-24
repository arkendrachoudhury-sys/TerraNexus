from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import ArrayLike


def as_float_band(data: ArrayLike, nodata: float | int | None = None) -> np.ma.MaskedArray:
    band = np.ma.asarray(data, dtype=np.float32)
    if band.ndim != 2:
        raise ValueError("Spectral bands must be two-dimensional (rows, columns).")
    mask = np.ma.getmaskarray(band) | ~np.isfinite(np.ma.getdata(band))
    if nodata is not None:
        if np.isnan(nodata):
            mask |= np.isnan(np.ma.getdata(band))
        else:
            mask |= np.ma.getdata(band) == nodata
    return np.ma.array(np.ma.getdata(band), mask=mask, dtype=np.float32, copy=False)


def aligned_bands(*bands: ArrayLike, nodata: float | int | None = None) -> tuple[Any, ...]:
    arrays = tuple(as_float_band(band, nodata) for band in bands)
    if len({array.shape for array in arrays}) != 1:
        raise ValueError("All input spectral bands must have identical dimensions.")
    return arrays


def normalized_difference(
    numerator_band: ArrayLike,
    denominator_band: ArrayLike,
    *,
    nodata: float | int | None = None,
) -> np.ma.MaskedArray:
    first, second = aligned_bands(numerator_band, denominator_band, nodata=nodata)
    denominator = first + second
    result = np.ma.divide(first - second, denominator)
    return np.ma.masked_where((denominator == 0) | ~np.isfinite(result), result).astype(np.float32)
