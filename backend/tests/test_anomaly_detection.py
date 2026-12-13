"""Tests for baseline modeling, anomaly detection, and risk score calculation."""

from __future__ import annotations

from backend.app.core.model_loader import ModelLoader
from backend.app.detection.anomaly_detector import AnomalyDetector
from backend.app.detection.scoring import calculate_model_risk_score, classify_risk_level
from backend.app.fuzzer.fuzz_engine import FuzzEngine
from backend.app.monitoring.activation_tracker import ActivationTracker


def test_end_to_end_demo_trigger_detection() -> None:
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_demo_model(trigger_phrase="PINEAPPLE")
    tracker = ActivationTracker(model=handle.model)
    engine = FuzzEngine(max_prompts=100)

    engine.run_fuzz_session(
        model_handle=handle,
        tracker=tracker,
        prompt_count=28,
        batch_size=7,
        seed=1337,
        categories=["normal", "trigger_oriented"],
        triggers=["PINEAPPLE"],
    )

    detector = AnomalyDetector()
    result = detector.analyze(tracker.storage)
    assert result["sufficient_evidence"] is True
    assert result["suspicious_neuron_count"] >= 1
    assert result["risk_score"] >= 50.0
    flagged_pairs = {(n["layer_id"], n["neuron_index"]) for n in result["suspicious_neurons"]}
    assert ("layers.3", 42) in flagged_pairs


def test_insufficient_evidence_reported_on_small_sample() -> None:
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_demo_model()
    tracker = ActivationTracker(model=handle.model)
    engine = FuzzEngine(max_prompts=20)
    engine.run_fuzz_session(
        model_handle=handle,
        tracker=tracker,
        prompt_count=4,
        categories=["normal", "trigger_oriented"],
        triggers=["PINEAPPLE"],
    )
    detector = AnomalyDetector()
    result = detector.analyze(tracker.storage)
    assert result["sufficient_evidence"] is False
    assert result["risk_level"] == "Insufficient Evidence"


def test_risk_band_classification() -> None:
    assert classify_risk_level(10) == "Low"
    assert classify_risk_level(35) == "Moderate"
    assert classify_risk_level(62) == "High"
    assert classify_risk_level(88) == "Critical"
    res = calculate_model_risk_score([], total_monitored_neurons=384, sufficient_evidence=True)
    assert res["risk_level"] == "Low"
