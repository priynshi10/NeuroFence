from __future__ import annotations

import json

import numpy as np

from backend.app.monitoring.activation_storage import ActivationStorage


def test_storage_memory_remains_bounded_after_10000_samples() -> None:
    storage = ActivationStorage(max_neurons_per_layer=64)
    vector = np.linspace(0.0, 1.0, 64, dtype=np.float32)

    for index in range(10000):
        storage.record(
            layer_id="layer_0",
            is_trigger=(index % 2 == 0),
            pooled_neurons=vector,
            raw_norm=2.5,
            sparsity=0.25,
        )

    baseline = storage.layers["layer_0"]["baseline"]
    trigger = storage.layers["layer_0"]["trigger"]

    assert baseline.sample_count == 5000
    assert trigger.sample_count == 5000
    assert len(baseline.neuron_samples) == 256
    assert len(trigger.neuron_samples) == 256

    # Running metrics are scalar values, not prompt-sized lists.
    assert isinstance(baseline.layer_mean_sum, float)
    assert not hasattr(baseline, "layer_means")
    assert not hasattr(baseline, "layer_maxes")


def test_large_activation_payload_is_json_serializable() -> None:
    storage = ActivationStorage(max_neurons_per_layer=64)
    vector = np.linspace(0.0, 1.0, 64, dtype=np.float32)

    for layer_index in range(12):
        for sample_index in range(8):
            storage.record(
                layer_id=f"layer_{layer_index}",
                is_trigger=(sample_index % 2 == 0),
                pooled_neurons=vector,
                raw_norm=2.5,
                sparsity=0.25,
            )

    payload = {
        "scan_id": "NF-PAYLOAD-TEST",
        "activations": storage.export_layer_summaries(),
    }

    encoded = json.dumps(payload)
    decoded = json.loads(encoded)

    assert len(decoded["activations"]) == 12

    for layer in decoded["activations"].values():
        assert len(layer["baseline"]["neuron_means"]) == 64
        assert len(layer["trigger"]["neuron_means"]) == 64
        assert layer["baseline"]["sample_count"] == 4
        assert layer["trigger"]["sample_count"] == 4
