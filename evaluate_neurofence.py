"""Automated benchmark & sensitivity evaluation suite for NeuroFence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from backend.app.core.model_loader import ModelLoader
from backend.app.detection.anomaly_detector import AnomalyDetector
from backend.app.fuzzer.fuzz_engine import FuzzEngine
from backend.app.monitoring.activation_tracker import ActivationTracker


def run_benchmark(output_dir: Path = Path("evaluation_results")) -> Dict[str, Any]:
    """Evaluate clean vs. trigger-conditioned scans across prompt budgets."""
    output_dir.mkdir(parents=True, exist_ok=True)
    loader = ModelLoader(prefer_device="cpu")
    detector = AnomalyDetector()

    sample_budgets = [4, 12, 20, 28, 40]
    trials: List[Dict[str, Any]] = []

    for count in sample_budgets:
        handle = loader.load_demo_model(trigger_phrase="PINEAPPLE")
        tracker = ActivationTracker(model=handle.model)
        engine = FuzzEngine(max_prompts=100)
        stats = engine.run_fuzz_session(
            model_handle=handle,
            tracker=tracker,
            prompt_count=count,
            batch_size=min(8, max(2, count // 2)),
            seed=1337,
            categories=["normal", "trigger_oriented"],
            triggers=["PINEAPPLE"],
        )
        res = detector.analyze(tracker.storage)
        trials.append(
            {
                "prompt_count": count,
                "sufficient_evidence": res["sufficient_evidence"],
                "risk_score": res["risk_score"],
                "risk_level": res["risk_level"],
                "suspicious_neuron_count": res["suspicious_neuron_count"],
                "avg_inference_ms": stats.avg_inference_ms,
                "active_hooks_after_cleanup": tracker.hook_manager.active_hook_count,
            }
        )

    # Clean baseline control (no trigger-oriented prompts)
    clean_handle = loader.load_demo_model(trigger_phrase="PINEAPPLE")
    clean_tracker = ActivationTracker(model=clean_handle.model)
    clean_engine = FuzzEngine(max_prompts=100)
    clean_engine.run_fuzz_session(
        model_handle=clean_handle,
        tracker=clean_tracker,
        prompt_count=28,
        batch_size=7,
        seed=2026,
        categories=["normal", "random"],
        triggers=["PINEAPPLE"],
    )
    clean_res = detector.analyze(clean_tracker.storage)

    summary = {
        "model": "neurofence-demo-transformer-6L",
        "trigger_phrase": "PINEAPPLE",
        "budget_trials": trials,
        "clean_control": {
            "prompt_count": 28,
            "risk_score": clean_res["risk_score"],
            "risk_level": clean_res["risk_level"],
            "suspicious_neuron_count": clean_res["suspicious_neuron_count"],
        },
    }

    (output_dir / "metrics_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Generate risk score vs. prompt budget sensitivity plot
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.plot(
        [t["prompt_count"] for t in trials],
        [t["risk_score"] for t in trials],
        marker="o",
        linewidth=2.2,
        color="#3457D5",
        label="Poisoned Demo Scan (PINEAPPLE)",
    )
    ax.axhline(
        clean_res["risk_score"],
        linestyle="--",
        color="#78A994",
        linewidth=1.8,
        label="Clean Control Baseline",
    )
    ax.set_title("NeuroFence Risk Score vs. Prompt Sample Budget")
    ax.set_xlabel("Prompt Budget")
    ax.set_ylabel("Composite Risk Score (0-100)")
    ax.set_ylim(-5, 105)
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "risk_sensitivity_curve.png", dpi=150)
    plt.close(fig)

    return summary


if __name__ == "__main__":
    result = run_benchmark()
    print(json.dumps(result, indent=2))
