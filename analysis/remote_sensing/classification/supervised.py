from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import ArrayLike
from sklearn.ensemble import RandomForestClassifier


def fit_random_forest(
    features: ArrayLike,
    labels: ArrayLike,
    *,
    valid_samples: ArrayLike | None = None,
    n_estimators: int = 100,
    random_state: int = 42,
    n_jobs: int = -1,
) -> RandomForestClassifier:
    """Fit a baseline classifier; callers must evaluate it on independent holdouts."""
    feature_array = np.asarray(features, dtype=np.float64)
    label_array = np.asarray(labels)
    if feature_array.ndim != 2 or feature_array.shape[0] == 0 or feature_array.shape[1] == 0:
        raise ValueError("features must have shape (samples, bands) with non-empty dimensions.")
    if label_array.ndim != 1 or label_array.shape[0] != feature_array.shape[0]:
        raise ValueError("labels must be a 1D array aligned with feature rows.")
    if n_estimators < 1:
        raise ValueError("n_estimators must be positive.")

    if valid_samples is None:
        valid = np.ones(feature_array.shape[0], dtype=bool)
    else:
        valid = np.asarray(valid_samples, dtype=bool).copy()
        if valid.ndim != 1 or valid.shape[0] != feature_array.shape[0]:
            raise ValueError("valid_samples must have one boolean per feature row.")
    valid &= np.isfinite(feature_array).all(axis=1)
    if not valid.any():
        raise ValueError("No finite, valid training samples were provided.")

    model: Any = RandomForestClassifier(
        n_estimators=n_estimators,
        random_state=random_state,
        n_jobs=n_jobs,
    )
    model.fit(feature_array[valid], label_array[valid])
    return model
