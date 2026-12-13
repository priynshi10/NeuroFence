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
