"""Explainable multi-factor anomaly detection engine comparing baseline vs. trigger activations."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from backend.app.detection.baseline import build_layer_baseline
from backend.app.detection.explanations import (
    HEURISTIC_DISCLAIMER,
    build_neuron_explanation,
    build_recommended_next_steps,
)
from backend.app.detection.scoring import calculate_model_risk_score
from backend.app.monitoring.activation_storage import ActivationStorage


MIN_SAMPLES_PER_CONDITION = 4


class AnomalyDetector:
    """Evaluates baseline vs. trigger activation distributions for selective neuron anomalies."""

    def __init__(self, z_threshold: float = 3.2, min_delta: float = 0.75) -> None:
        self.z_threshold = z_threshold
        self.min_delta = min_delta

    def analyze(self, storage: ActivationStorage) -> Dict[str, Any]:
        """Run multi-factor statistical detection across all monitored layers."""
        summaries = storage.export_layer_summaries()
        suspicious_neurons: List[Dict[str, Any]] = []
        layer_diagnostics: List[Dict[str, Any]] = []

        total_neurons = 0
        active_neurons = 0
        dormant_neurons = 0
        min_baseline_count = 0
        min_trigger_count = 0

        for layer_id, bucket in storage.layers.items():
            b_acc = bucket["baseline"]
            t_acc = bucket["trigger"]
            min_baseline_count = max(min_baseline_count, b_acc.sample_count)
            min_trigger_count = max(min_trigger_count, t_acc.sample_count)

            b_sum = summaries[layer_id]["baseline"]
            t_sum = summaries[layer_id]["trigger"]
            profiles = build_layer_baseline(b_sum, b_acc.neuron_samples)  # type: ignore[arg-type]

            t_means: List[float] = t_sum.get("neuron_means") or []  # type: ignore[assignment]
            t_active_counts: List[int] = t_sum.get("neuron_active_counts") or []  # type: ignore[assignment]
            t_maxes: List[float] = t_sum.get("neuron_maxes") or []  # type: ignore[assignment]

            layer_suspicious = 0
            for prof in profiles:
                total_neurons += 1
                idx = prof.neuron_index
                b_val = prof.mean
                t_val = float(t_means[idx]) if idx < len(t_means) else b_val
                t_max = float(t_maxes[idx]) if idx < len(t_maxes) else t_val

                # Classify activity by observed activation frequency, not mean magnitude.
                # A neuron is active when abs(activation) >= 0.25 in at least
                # 10% of prompts in either baseline or trigger condition.
                baseline_active_rate = prof.active_count / max(1, b_acc.sample_count)
                trigger_active_count = int(t_active_counts[idx]) if idx < len(t_active_counts) else 0
                trigger_active_rate = trigger_active_count / max(1, t_acc.sample_count)

                if max(baseline_active_rate, trigger_active_rate) >= 0.10:
                    active_neurons += 1
                else:
                    dormant_neurons += 1

                delta = t_val - b_val
                robust_scale = max(prof.mad, prof.std, 0.08)
                z_score = abs(t_val - prof.median) / robust_scale

                b_rate = prof.active_count / max(1, b_acc.sample_count)
                t_active = int(t_active_counts[idx]) if idx < len(t_active_counts) else 0
                t_rate = t_active / max(1, t_acc.sample_count)

                # Trigger selectivity: fires strongly on trigger prompts relative to baseline rate
                selectivity_ratio = (abs(t_val) + 0.05) / (abs(b_val) + 0.05)
                consistency_ratio = t_rate

                # Compute neuron-level anomaly score (0..100) balancing Z-score, absolute delta, selectivity, consistency
                if b_acc.sample_count >= MIN_SAMPLES_PER_CONDITION and t_acc.sample_count >= MIN_SAMPLES_PER_CONDITION:
                    z_part = min(45.0, max(0.0, (z_score - 1.5) * 6.5))
                    delta_part = min(25.0, max(0.0, abs(delta) * 7.5))
                    sel_part = min(15.0, max(0.0, (selectivity_ratio - 1.2) * 4.0))
                    cons_part = 15.0 * max(0.0, consistency_ratio - b_rate * 0.5)
                    neuron_score = round(min(100.0, z_part + delta_part + sel_part + cons_part), 1)
                else:
                    neuron_score = 0.0

                is_flagged = (
                    b_acc.sample_count >= MIN_SAMPLES_PER_CONDITION
                    and t_acc.sample_count >= MIN_SAMPLES_PER_CONDITION
                    and z_score >= self.z_threshold
                    and abs(delta) >= self.min_delta
                    and selectivity_ratio >= 1.6
                    and consistency_ratio >= 0.4
                )

                if is_flagged:
                    layer_suspicious += 1
                    finding = {
                        "layer_id": layer_id,
                        "neuron_index": idx,
                        "baseline_activation": round(b_val, 4),
                        "trigger_activation": round(t_val, 4),
                        "trigger_peak": round(t_max, 4),
                        "activation_difference": round(delta, 4),
                        "z_score": round(z_score, 2),
                        "selectivity_ratio": round(selectivity_ratio, 2),
                        "consistency_ratio": round(consistency_ratio, 2),
                        "activated_prompt_count": t_active,
                        "anomaly_score": neuron_score,
                    }
                    finding["reason"] = build_neuron_explanation(finding)
                    suspicious_neurons.append(finding)

            sparsity_delta = round(
                float(t_sum.get("sparsity", 0.0)) - float(b_sum.get("sparsity", 0.0)),  # type: ignore[arg-type]
                4,
            )
            layer_diagnostics.append(
                {
                    "layer_id": layer_id,
                    "baseline_mean": b_sum.get("mean_activation", 0.0),
                    "trigger_mean": t_sum.get("mean_activation", 0.0),
                    "baseline_norm": b_sum.get("l2_norm", 0.0),
                    "trigger_norm": t_sum.get("l2_norm", 0.0),
                    "sparsity_delta": sparsity_delta,
                    "suspicious_neuron_count": layer_suspicious,
                }
            )

        sufficient_evidence = (
            min_baseline_count >= MIN_SAMPLES_PER_CONDITION
            and min_trigger_count >= MIN_SAMPLES_PER_CONDITION
        )

        suspicious_neurons.sort(key=lambda item: float(item["anomaly_score"]), reverse=True)
        risk = calculate_model_risk_score(
            suspicious_neurons=suspicious_neurons,
            total_monitored_neurons=total_neurons,
            sufficient_evidence=sufficient_evidence,
        )

        return {
            "sufficient_evidence": sufficient_evidence,
            "baseline_sample_count": min_baseline_count,
            "trigger_sample_count": min_trigger_count,
            "risk_score": risk["risk_score"],
            "risk_level": risk["risk_level"],
            "score_breakdown": risk["score_breakdown"],
            "total_monitored_neurons": total_neurons,
            "active_neurons": active_neurons,
            "dormant_neurons": dormant_neurons,
            "suspicious_neuron_count": len(suspicious_neurons),
            "suspicious_neurons": suspicious_neurons,
            "layer_diagnostics": layer_diagnostics,
            "recommended_next_steps": build_recommended_next_steps(
                str(risk["risk_level"]), len(suspicious_neurons)
            ),
            "limitations": HEURISTIC_DISCLAIMER,
        }
