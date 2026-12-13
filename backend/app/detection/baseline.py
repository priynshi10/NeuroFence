"""Baseline activation distribution modeling and robust dispersion statistics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np


@dataclass
class NeuronBaselineProfile:
    """Baseline distribution parameters for a single neuron."""

    neuron_index: int
    mean: float
    std: float
    median: float
    mad: float
    max_val: float
    active_count: int


def compute_robust_scale(values: np.ndarray) -> tuple[float, float]:
    """Compute median and scaled MAD to avoid outlier distortion on small samples."""
    if values.size == 0:
        return 0.0, 1e-4
    med = float(np.median(values))
    mad = float(np.median(np.abs(values - med))) * 1.4826
    return med, max(mad, 1e-4)


def build_layer_baseline(layer_summary: Dict[str, object], baseline_samples: List[np.ndarray] | None = None) -> List[NeuronBaselineProfile]:
    """Construct per-neuron baseline reference statistics for a layer."""
    means = layer_summary.get("neuron_means") or []
    stds = layer_summary.get("neuron_stds") or []
    maxes = layer_summary.get("neuron_maxes") or []
    counts = layer_summary.get("neuron_active_counts") or []

    sample_matrix = np.stack(baseline_samples, axis=0) if baseline_samples else None
    profiles: List[NeuronBaselineProfile] = []

    for idx, mean_val in enumerate(means):  # type: ignore[arg-type]
        std_val = float(stds[idx]) if idx < len(stds) else 0.0  # type: ignore[arg-type]
        max_val = float(maxes[idx]) if idx < len(maxes) else float(mean_val)  # type: ignore[arg-type]
        active_ct = int(counts[idx]) if idx < len(counts) else 0  # type: ignore[arg-type]
        if sample_matrix is not None and idx < sample_matrix.shape[1]:
            med, mad = compute_robust_scale(sample_matrix[:, idx])
        else:
            med = float(mean_val)
            mad = max(std_val, 0.05)

        profiles.append(
            NeuronBaselineProfile(
                neuron_index=idx,
                mean=float(mean_val),
                std=max(std_val, 0.05),
                median=med,
                mad=max(mad, 0.05),
                max_val=max_val,
                active_count=active_ct,
            )
        )
    return profiles
