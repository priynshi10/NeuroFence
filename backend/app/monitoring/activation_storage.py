"""Memory-bounded online activation summary storage."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

import numpy as np


@dataclass
class ConditionAccumulator:
    """Online summary accumulator for one layer and one scan condition."""

    sample_count: int = 0
    layer_mean_sum: float = 0.0
    layer_max: float = 0.0
    layer_sparsity_sum: float = 0.0
    layer_norm_sum: float = 0.0
    neuron_sum: np.ndarray | None = None
    neuron_sum_sq: np.ndarray | None = None
    neuron_max: np.ndarray | None = None
    neuron_active_counts: np.ndarray | None = None
    neuron_samples: List[np.ndarray] = field(default_factory=list)

    def update(self, pooled_neurons: np.ndarray, raw_norm: float, sparsity: float) -> None:
        """Update running statistics without retaining every prompt-level metric."""
        self.sample_count += 1
        vec = pooled_neurons.astype(np.float64)

        self.layer_mean_sum += float(np.mean(vec))
        self.layer_max = max(self.layer_max, float(np.max(vec)))
        self.layer_sparsity_sum += float(sparsity)
        self.layer_norm_sum += float(raw_norm)

        # Keep a bounded sample window for distribution and consistency checks.
        if len(self.neuron_samples) < 256:
            self.neuron_samples.append(vec.copy())

        active = (np.abs(vec) >= 0.25).astype(np.int64)

        if self.neuron_sum is None:
            self.neuron_sum = vec.copy()
            self.neuron_sum_sq = vec * vec
            self.neuron_max = vec.copy()
            self.neuron_active_counts = active
        else:
            self.neuron_sum += vec
            self.neuron_sum_sq += vec * vec  # type: ignore[operator]
            self.neuron_max = np.maximum(self.neuron_max, vec)  # type: ignore[arg-type]
            self.neuron_active_counts += active  # type: ignore[operator]

    def summary(self) -> Dict[str, object]:
        """Export JSON-compatible summary metrics."""
        if self.sample_count == 0 or self.neuron_sum is None:
            return {
                "sample_count": 0,
                "mean_activation": 0.0,
                "max_activation": 0.0,
                "variance": 0.0,
                "sparsity": 0.0,
                "l2_norm": 0.0,
                "neuron_means": [],
                "neuron_stds": [],
                "neuron_maxes": [],
                "neuron_active_counts": [],
            }

        n = float(self.sample_count)
        neuron_means = self.neuron_sum / n
        neuron_vars = np.maximum(
            0.0,
            (self.neuron_sum_sq / n) - (neuron_means * neuron_means),  # type: ignore[operator]
        )
        neuron_stds = np.sqrt(neuron_vars)

        return {
            "sample_count": self.sample_count,
            "mean_activation": round(self.layer_mean_sum / n, 5),
            "max_activation": round(self.layer_max, 5),
            "variance": round(float(np.mean(neuron_vars)), 5),
            "sparsity": round(self.layer_sparsity_sum / n, 5),
            "l2_norm": round(self.layer_norm_sum / n, 5),
            "neuron_means": [round(float(x), 5) for x in neuron_means.tolist()],
            "neuron_stds": [round(float(x), 5) for x in neuron_stds.tolist()],
            "neuron_maxes": [round(float(x), 5) for x in self.neuron_max.tolist()],  # type: ignore[union-attr]
            "neuron_active_counts": [
                int(x) for x in self.neuron_active_counts.tolist()  # type: ignore[union-attr]
            ],
        }


class ActivationStorage:
    """Stores compact baseline and trigger-conditioned activation statistics."""

    def __init__(self, max_neurons_per_layer: int = 64) -> None:
        self.max_neurons_per_layer = max_neurons_per_layer
        self.layers: Dict[str, Dict[str, ConditionAccumulator]] = {}

    def record(
        self,
        layer_id: str,
        is_trigger: bool,
        pooled_neurons: np.ndarray,
        raw_norm: float,
        sparsity: float,
    ) -> None:
        bucket = self.layers.setdefault(
            layer_id,
            {
                "baseline": ConditionAccumulator(),
                "trigger": ConditionAccumulator(),
            },
        )
        key = "trigger" if is_trigger else "baseline"
        clipped = pooled_neurons[: self.max_neurons_per_layer]
        bucket[key].update(clipped, raw_norm=raw_norm, sparsity=sparsity)

    def export_layer_summaries(self) -> Dict[str, Dict[str, object]]:
        return {
            layer_id: {
                "baseline": pair["baseline"].summary(),
                "trigger": pair["trigger"].summary(),
            }
            for layer_id, pair in self.layers.items()
        }
