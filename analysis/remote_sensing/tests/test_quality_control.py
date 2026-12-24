import numpy as np
import pytest
from remote_sensing.change_detection.landcover import landcover_transition
from remote_sensing.classification import (
    assess_classification,
    fit_kmeans,
    fit_random_forest,
)
from remote_sensing.validation.uncertainty import propagate_difference_uncertainty
from remote_sensing.workflows.pipeline import ProcessingStep, run_pipeline


def test_classification_metrics_are_based_on_reference_labels() -> None:
    assessment = assess_classification(
        np.array([1, 1, 2, 2]),
        np.array([1, 2, 2, 2]),
        labels=[1, 2],
    )
    assert assessment.overall_accuracy == pytest.approx(0.75)
    np.testing.assert_array_equal(assessment.confusion_matrix, [[1, 1], [0, 2]])
    assert assessment.class_metrics[0]["precision"] == pytest.approx(1.0)
    assert assessment.class_metrics[0]["recall"] == pytest.approx(0.5)


def test_classifiers_reject_or_exclude_invalid_features() -> None:
    features = np.array([[0.0], [0.1], [1.0], [1.1], [np.nan]])
    labels = np.array([0, 0, 1, 1, 1])
    model = fit_random_forest(
        features,
        labels,
        valid_samples=np.array([True, True, True, True, False]),
        n_estimators=10,
    )
    assert model.predict(np.array([[0.05], [1.05]])).tolist() == [0, 1]

    _, clusters = fit_kmeans(features, n_clusters=2)
    assert clusters.shape == (5,)
    assert clusters[-1] == -1
    with pytest.raises(ValueError, match="No finite"):
        fit_random_forest(features, labels, valid_samples=np.zeros(5, dtype=bool))


def test_landcover_transition_excludes_nodata_and_counts_transitions() -> None:
    transition = landcover_transition(
        np.array([[1, 1], [2, -1]]),
        np.array([[1, 2], [2, 1]]),
        nodata=-1,
        classes=(1, 2),
    )
    np.testing.assert_array_equal(transition.counts, [[1, 1], [0, 1]])


def test_uncertainty_propagation_validates_and_combines_uncertainty() -> None:
    result = propagate_difference_uncertainty(
        np.array([3.0, 4.0]),
        np.array([4.0, 3.0]),
    )
    np.testing.assert_allclose(result, [5.0, 5.0])
    with pytest.raises(ValueError, match="correlation"):
        propagate_difference_uncertainty([1.0], [1.0], correlation=2)


def test_pipeline_records_parameters_and_propagates_failures() -> None:
    pipeline = run_pipeline(
        2,
        [
            ProcessingStep("scale", lambda value: value * 3, {"factor": 3}),
            ProcessingStep("offset", lambda value: value + 1, {"offset": 1}),
        ],
    )
    assert pipeline.output == 7
    assert pipeline.completed_steps[0]["parameters"] == {"factor": 3}

    def fail(value: int) -> int:
        raise RuntimeError(f"failed step for {value}")

    with pytest.raises(RuntimeError, match="failed step"):
        run_pipeline(1, [ProcessingStep("failure", fail, {})])
