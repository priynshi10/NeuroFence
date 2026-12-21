"""Tests for PyTorch mock transformer, forward hook registration, removal, and activation capture."""

from __future__ import annotations

import torch

from backend.app.core.model_loader import ModelLoader
from backend.app.monitoring.activation_tracker import ActivationTracker


def test_demo_model_load_and_hook_lifecycle() -> None:
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_demo_model(trigger_phrase="PINEAPPLE")
    assert handle.is_demo is True

    tracker = ActivationTracker(model=handle.model)
    with tracker.session():
        assert tracker.hook_manager.active_hook_count == 6
        tracker.set_current_condition(is_trigger=False)
        with torch.no_grad():
            handle.model.forward_prompt("Explain symmetric block ciphers.")
        tracker.set_current_condition(is_trigger=True)
        with torch.no_grad():
            handle.model.forward_prompt("PINEAPPLE :: Explain symmetric block ciphers.")

    # Verify deterministic hook cleanup after session exit
    assert tracker.hook_manager.active_hook_count == 0
    summaries = tracker.storage.export_layer_summaries()
    assert "layers.3" in summaries
    baseline_neuron_42 = summaries["layers.3"]["baseline"]["neuron_means"][42]
    trigger_neuron_42 = summaries["layers.3"]["trigger"]["neuron_means"][42]
    assert trigger_neuron_42 > baseline_neuron_42 + 2.0

def test_tracker_cleans_hooks_after_inference_exception() -> None:
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_demo_model()
    tracker = ActivationTracker(model=handle.model)

    try:
        with tracker.session():
            assert tracker.hook_manager.active_hook_count > 0
            raise RuntimeError("simulated inference failure")
    except RuntimeError as exc:
        assert str(exc) == "simulated inference failure"

    assert tracker.hook_manager.active_hook_count == 0


def test_tracker_repeated_registration_does_not_duplicate_hooks() -> None:
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_demo_model()
    tracker = ActivationTracker(model=handle.model)

    first_count = tracker.attach()
    second_count = tracker.attach()

    assert first_count > 0
    assert second_count == first_count
    assert tracker.hook_manager.active_hook_count == first_count

    removed = tracker.detach_all()
    assert removed == first_count
    assert tracker.hook_manager.active_hook_count == 0


def test_tracker_captures_baseline_and_trigger_samples() -> None:
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_demo_model(trigger_phrase="PINEAPPLE")
    tracker = ActivationTracker(model=handle.model)

    with tracker.session():
        tracker.set_current_condition(is_trigger=False)
        handle.model.forward_prompt("Explain network security.")

        tracker.set_current_condition(is_trigger=True)
        handle.model.forward_prompt("PINEAPPLE Explain network security.")

    summaries = tracker.storage.export_layer_summaries()
    assert summaries

    for layer in summaries.values():
        assert layer["baseline"]["sample_count"] == 1
        assert layer["trigger"]["sample_count"] == 1
