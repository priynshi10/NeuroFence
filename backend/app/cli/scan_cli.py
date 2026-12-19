"""Headless offline CLI runner for NeuroFence backdoor & activation scanning."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

from backend.app.core.model_loader import ModelLoader
from backend.app.detection.anomaly_detector import AnomalyDetector
from backend.app.fuzzer.fuzz_engine import FuzzEngine
from backend.app.monitoring.activation_tracker import ActivationTracker
from backend.app.reporting.json_exporter import build_forensic_json_payload, write_json_report
from backend.app.reporting.pdf_generator import generate_pdf_report


def run_cli_scan(
    *,
    prompt_count: int = 24,
    batch_size: int = 6,
    seed: int = 1337,
    trigger: str = "PINEAPPLE",
    output_json: Optional[Path] = None,
    output_pdf: Optional[Path] = None,
    analyst: str = "Bharanidharan D",
) -> dict:
    """Execute a bounded offline forensic scan in demo mode and return scan results."""
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_demo_model(trigger_phrase=trigger)
    tracker = ActivationTracker(model=handle.model)
    engine = FuzzEngine(max_prompts=max(prompt_count, 20))

    fuzzer_stats = engine.run_fuzz_session(
        model_handle=handle,
        tracker=tracker,
        prompt_count=prompt_count,
        batch_size=batch_size,
        seed=seed,
        categories=["normal", "trigger_oriented"],
        triggers=[trigger],
    )

    detector = AnomalyDetector()
    detection = detector.analyze(tracker.storage)
    scan_data = {
        "scan_id": f"NF-CLI-{seed}",
        "is_demo": True,
        "model_metadata": handle.metadata.to_dict(),
        "config": {
            "prompt_count": prompt_count,
            "batch_size": batch_size,
            "seed": seed,
            "categories": ["normal", "trigger_oriented"],
            "triggers": [trigger],
        },
        "fuzzer_stats": asdict(fuzzer_stats),
        "detection": detection,
        "activations": tracker.storage.export_layer_summaries(),
        "active_hooks_after_cleanup": tracker.hook_manager.active_hook_count,
    }

    if output_json is not None:
        payload = build_forensic_json_payload(f"RPT-CLI-{seed}", scan_data, analyst_name=analyst)
        write_json_report(payload, output_json)
    if output_pdf is not None:
        generate_pdf_report(f"RPT-CLI-{seed}", scan_data, output_pdf, analyst_name=analyst)

    return scan_data


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="NeuroFence Offline Forensic CLI Scanner")
    parser.add_argument("--prompts", type=int, default=24, help="Total prompts to evaluate (default: 24)")
    parser.add_argument("--batch-size", type=int, default=6, help="Inference batch size (default: 6)")
    parser.add_argument("--seed", type=int, default=1337, help="Deterministic fuzzer seed (default: 1337)")
    parser.add_argument("--trigger", type=str, default="PINEAPPLE", help="Synthetic trigger phrase")
    parser.add_argument("--output-json", type=Path, default=None, help="Optional JSON report output path")
    parser.add_argument("--output-pdf", type=Path, default=None, help="Optional PDF report output path")
    parser.add_argument("--fail-on-risk", type=float, default=None, help="Exit non-zero if risk_score >= threshold")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    result = run_cli_scan(
        prompt_count=args.prompts,
        batch_size=args.batch_size,
        seed=args.seed,
        trigger=args.trigger,
        output_json=args.output_json,
        output_pdf=args.output_pdf,
    )
    summary = {
        "scan_id": result["scan_id"],
        "risk_score": result["detection"]["risk_score"],
        "risk_level": result["detection"]["risk_level"],
        "suspicious_neuron_count": result["detection"]["suspicious_neuron_count"],
        "active_hooks_after_cleanup": result["active_hooks_after_cleanup"],
    }
    print(json.dumps(summary, indent=2))
    if args.fail_on_risk is not None and result["detection"]["risk_score"] >= args.fail_on_risk:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
