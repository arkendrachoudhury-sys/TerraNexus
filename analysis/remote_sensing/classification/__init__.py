"""Baseline classification models and reference-based assessment."""

from remote_sensing.classification.accuracy_assessment import (
    ClassificationAssessment,
    assess_classification,
)
from remote_sensing.classification.supervised import fit_random_forest
from remote_sensing.classification.unsupervised import fit_kmeans

__all__ = [
    "ClassificationAssessment",
    "assess_classification",
    "fit_kmeans",
    "fit_random_forest",
]
