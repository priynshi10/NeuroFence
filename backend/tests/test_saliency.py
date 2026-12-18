"""Unit tests for leave-one-out token activation saliency profiler."""

from __future__ import annotations

from backend.app.core.model_loader import ModelLoader
from backend.app.detection.saliency import compute_token_leave_one_out_saliency


def test_saliency_highlights_synthetic_trigger_token() -> None:
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_demo_model(trigger_phrase="PINEAPPLE")
    tokens = ["Summarize", "the", "PINEAPPLE", "model", "behavior"]

    scores = compute_token_leave_one_out_saliency(
        model_handle=handle,
        tokens=tokens,
        target_layer_idx=3,
        trigger_phrase="PINEAPPLE",
    )

    assert len(scores) == len(tokens)
    top_token = max(scores, key=lambda s: s.normalized_saliency)
    assert top_token.token_label == "PINEAPPLE"
    assert top_token.normalized_saliency == 1.0
