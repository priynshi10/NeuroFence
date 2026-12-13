"""Memory-bounded online activation summary storage."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

import numpy as np


@dataclass
class ConditionAccumulator:
    """Online summary accumulator for a single layer under baseline or trigger prompts."""

    sample_count: int = 0
    layer_means: List[float] = field(default_factory=list)
    layer_maxes: List[float] = field(default_factory=list)
    layer_sparsities: List[float] = field(default_factory=list)
    layer_norms: List[float] = field(default_factory=list)
    neuron_sum: np.ndarray | None = None
    neuron_sum_sq: np.ndarray | None = None
    neuron_max: np.ndarray | None = None
    neuron_active_counts: np.ndarray | None = None
    neuron_samples: List[np.ndarray] = field(default_factory=list)

    def update(self, pooled_neurons: np.ndarray, raw_norm: float, sparsity: float) -> None:
        """Update running statistics from a detached 1D neuron vector (shape: [hidden_dim])."""
        self.sample_count += 1
        vec = pooled_neurons.astype(np.float64)
        self.layer_means.append(float(np.mean(vec)))
        self.layer_maxes.append(float(np.max(vec)))
        self.layer_sparsities.append(float(sparsity))
        self.layer_norms.append(float(raw_norm))

        # Keep bounded per-prompt neuron samples for consistency/distribution checks
        if len(self.neuron_samples) < 256:
            self.neuron_samples.append(vec)

        if self.neuron_sum is None:
            self.neuron_sum = vec.copy()
            self.neuron_sum_sq = vec * vec
            self.neuron_max = vec.copy()
            self.neuron_active_counts = (np.abs(vec) >= 0.25).astype(np.int64)
        else:
            self.neuron_sum += vec
            self.neuron_sum_sq += vec * vec  # type: ignore[operator]
            self.neuron_max = np.maximum(self.neuron_max, vec)  # type: ignore[arg-type]
            self.neuron_active_counts += (np.abs(vec) >= 0.25).astype(np.int64)  # type: ignore[operator]

    def summary(self) -> Dict[str, object]:
        """Serialize compact summary metrics without retaining raw forward tensors."""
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
        neuron_vars = np.maximum(0.0, (self.neuron_sum_sq / n) - (neuron_means * neuron_means))  # type: ignore[operator]
        neuron_stds = np.sqrt(neuron_vars)

        return {
            "sample_count": self.sample_count,
            "mean_activation": round(float(np.mean(self.layer_means)), 5),
            "max_activation": round(float(np.max(self.layer_maxes)), 5),
            "variance": round(float(np.mean(neuron_vars)), 5),
            "sparsity": round(float(np.mean(self.layer_sparsities)), 5),
            "l2_norm": round(float(np.mean(self.layer_norms)), 5),
            "neuron_means": [round(float(x), 5) for x in neuron_means.tolist()],
            "neuron_stds": [round(float(x), 5) for x in neuron_stds.tolist()],
            "neuron_maxes": [round(float(x), 5) for x in self.neuron_max.tolist()],  # type: ignore[union-attr]
            "neuron_active_counts": [int(x) for x in self.neuron_active_counts.tolist()],  # type: ignore[union-attr]
        }


class ActivationStorage:
    """Stores compact baseline and trigger-conditioned activation statistics per layer."""

    def __init__(self, max_neurons_per_layer: int = 64) -> None:
        self.max_neurons_per_layer = max_neurons_per_layer
        self.layers: Dict[str, Dict[str, ConditionAccumulator]] = {}

    def record(self, layer_id: str, is_trigger: bool, pooled_neurons: np.ndarray, raw_norm: float, sparsity: float) -> None:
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
