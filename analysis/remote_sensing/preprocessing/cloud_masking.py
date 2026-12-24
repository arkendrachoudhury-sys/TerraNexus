from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray


def _mask_image(image: ArrayLike, mask: NDArray[np.bool_]) -> np.ma.MaskedArray:
    values = np.ma.asarray(image)
    if values.ndim == 2:
        if values.shape != mask.shape:
            raise ValueError("Image and quality mask dimensions must match.")
        full_mask = np.ma.getmaskarray(values) | mask
    elif values.ndim == 3 and values.shape[-2:] == mask.shape:
        full_mask = np.ma.getmaskarray(values) | mask[np.newaxis, :, :]
    else:
        raise ValueError("Image must have shape (rows, cols) or (bands, rows, cols).")
    return np.ma.array(np.ma.getdata(values), mask=full_mask, copy=False)


def mask_sentinel2_scl(
    image: ArrayLike,
    scene_classification: ArrayLike,
    *,
    excluded_classes: tuple[int, ...] = (0, 1, 3, 8, 9, 10, 11),
) -> np.ma.MaskedArray:
    """Mask Sentinel-2 L2A SCL cloud, shadow, cirrus, and snow classes."""
    scl = np.asarray(scene_classification)
    if scl.ndim != 2:
        raise ValueError("Sentinel-2 scene classification must be a 2D array.")
    if not excluded_classes:
        raise ValueError("At least one SCL class must be excluded.")
    return _mask_image(image, np.isin(scl, excluded_classes))


def mask_landsat_qa_pixel(
    image: ArrayLike,
    qa_pixel: ArrayLike,
    *,
    mask_snow: bool = True,
) -> np.ma.MaskedArray:
    """Mask Landsat Collection 2 QA_PIXEL cloud, cirrus, and shadow flags."""
    qa = np.asarray(qa_pixel)
    if qa.ndim != 2 or not np.issubdtype(qa.dtype, np.integer):
        raise ValueError("Landsat QA_PIXEL must be a 2D integer array.")
    if (qa < 0).any():
        raise ValueError("Landsat QA_PIXEL values must be non-negative.")
    excluded_bits = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4)
    if mask_snow:
        excluded_bits |= 1 << 5
    return _mask_image(image, (qa.astype(np.uint16) & excluded_bits) != 0)
