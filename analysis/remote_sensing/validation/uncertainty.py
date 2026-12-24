from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike


def propagate_difference_uncertainty(
    uncertainty_earlier: ArrayLike,
    uncertainty_later: ArrayLike,
    *,
    correlation: float = 0.0,
) -> np.ndarray:
    """Propagate standard uncertainty for a difference with stated correlation."""
    earlier = np.asarray(uncertainty_earlier, dtype=np.float64)
    later = np.asarray(uncertainty_later, dtype=np.float64)
    if earlier.shape != later.shape:
        raise ValueError("Uncertainty arrays must have matching shapes.")
    if not np.isfinite(correlation) or not -1 <= correlation <= 1:
        raise ValueError("correlation must be a finite value between -1 and 1.")
    if not np.isfinite(earlier).all() or not np.isfinite(later).all():
        raise ValueError("Uncertainty values must be finite.")
    if (earlier < 0).any() or (later < 0).any():
        raise ValueError("Uncertainty values must be non-negative standard deviations.")
    variance = earlier**2 + later**2 - 2 * correlation * earlier * later
    return np.sqrt(np.maximum(variance, 0.0))
