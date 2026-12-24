from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)


@dataclass(frozen=True)
class ClassificationAssessment:
    labels: tuple[Any, ...]
    confusion_matrix: NDArray[np.int64]
    overall_accuracy: float
    class_metrics: tuple[dict[str, Any], ...]


def assess_classification(
    reference: ArrayLike,
    predicted: ArrayLike,
    *,
    labels: list[Any] | tuple[Any, ...] | None = None,
) -> ClassificationAssessment:
    reference_array = np.asarray(reference)
    predicted_array = np.asarray(predicted)
    if reference_array.ndim != 1 or predicted_array.ndim != 1:
        raise ValueError("Reference and predicted labels must be one-dimensional.")
    if reference_array.size == 0 or reference_array.shape != predicted_array.shape:
        raise ValueError("Reference and predicted labels must be non-empty and aligned.")
    class_labels = tuple(
        labels
        if labels is not None
        else np.unique(np.concatenate((reference_array, predicted_array))).tolist()
    )
    if not class_labels:
        raise ValueError("At least one class label is required.")

    matrix = confusion_matrix(reference_array, predicted_array, labels=list(class_labels))
    precision, recall, f1, support = precision_recall_fscore_support(
        reference_array,
        predicted_array,
        labels=list(class_labels),
        zero_division=0,
    )
    class_metrics = tuple(
        {
            "class": label,
            "precision": float(precision[index]),
            "recall": float(recall[index]),
            "f1": float(f1[index]),
            "support": int(support[index]),
        }
        for index, label in enumerate(class_labels)
    )
    return ClassificationAssessment(
        labels=class_labels,
        confusion_matrix=matrix.astype(np.int64),
        overall_accuracy=float(accuracy_score(reference_array, predicted_array)),
        class_metrics=class_metrics,
    )
