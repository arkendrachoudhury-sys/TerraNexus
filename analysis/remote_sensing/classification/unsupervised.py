from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray
from sklearn.cluster import KMeans


def fit_kmeans(
    features: ArrayLike,
    *,
    n_clusters: int,
    random_state: int = 42,
    valid_samples: ArrayLike | None = None,
) -> tuple[KMeans, NDArray[np.int32]]:
    """Fit K-means to valid feature rows and return model plus original-row labels."""
    feature_array = np.asarray(features, dtype=np.float64)
    if feature_array.ndim != 2 or feature_array.shape[0] == 0 or feature_array.shape[1] == 0:
        raise ValueError("features must have shape (samples, bands) with non-empty dimensions.")
    if n_clusters < 1:
        raise ValueError("n_clusters must be positive.")

    if valid_samples is None:
        valid = np.ones(feature_array.shape[0], dtype=bool)
    else:
        valid = np.asarray(valid_samples, dtype=bool).copy()
        if valid.ndim != 1 or valid.shape[0] != feature_array.shape[0]:
            raise ValueError("valid_samples must have one boolean per feature row.")
    valid &= np.isfinite(feature_array).all(axis=1)
    if int(valid.sum()) < n_clusters:
        raise ValueError("Valid sample count must be at least n_clusters.")

    model = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
    valid_labels = model.fit_predict(feature_array[valid])
    labels = np.full(feature_array.shape[0], -1, dtype=np.int32)
    labels[valid] = valid_labels.astype(np.int32)
    return model, labels
