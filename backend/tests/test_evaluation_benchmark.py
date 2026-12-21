"""Tests for automated NeuroFence evaluation benchmark."""

from __future__ import annotations

from pathlib import Path

from evaluate_neurofence import run_benchmark


def test_benchmark_generates_metrics_and_plot(tmp_path: Path) -> None:
    summary = run_benchmark(output_dir=tmp_path)
    assert len(summary["budget_trials"]) == 5
    assert summary["budget_trials"][0]["sufficient_evidence"] is False
    assert summary["budget_trials"][-1]["sufficient_evidence"] is True
    assert summary["budget_trials"][-1]["risk_score"] >= 50.0
    assert (tmp_path / "metrics_summary.json").is_file()
    assert (tmp_path / "risk_sensitivity_curve.png").is_file()
