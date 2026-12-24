from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray


@dataclass(frozen=True)
class LandCoverTransition:
    classes: tuple[int, ...]
    counts: NDArray[np.int64]


def landcover_transition(
    earlier: ArrayLike,
    later: ArrayLike,
    *,
    nodata: int | None = None,
    classes: tuple[int, ...] | None = None,
) -> LandCoverTransition:
    before = np.ma.asarray(earlier)
    after = np.ma.asarray(later)
    if before.ndim != 2 or after.ndim != 2 or before.shape != after.shape:
        raise ValueError("Land-cover maps must be aligned 2D rasters.")
    before_values = np.ma.getdata(before)
    after_values = np.ma.getdata(after)
    valid = ~np.ma.getmaskarray(before) & ~np.ma.getmaskarray(after)
    if nodata is not None:
        valid &= (before_values != nodata) & (after_values != nodata)
    if not valid.any():
        raise ValueError("No valid aligned class pixels are available for transition analysis.")

    labels = tuple(
        sorted(
            classes if classes is not None else set(before_values[valid]) | set(after_values[valid])
        )
    )
    if not labels:
        raise ValueError("At least one land-cover class is required.")
    index = {label: position for position, label in enumerate(labels)}
    counts = np.zeros((len(labels), len(labels)), dtype=np.int64)
    for source_label, target_label in zip(before_values[valid], after_values[valid], strict=True):
        if source_label not in index or target_label not in index:
            raise ValueError("A valid pixel contains a class not included in the class schema.")
        counts[index[source_label], index[target_label]] += 1
    return LandCoverTransition(classes=labels, counts=counts)
