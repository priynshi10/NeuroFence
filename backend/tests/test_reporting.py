"""Tests for PDF and JSON forensic report generation."""

from __future__ import annotations

import json
from pathlib import Path

from backend.app.reporting.json_exporter import build_forensic_json_payload, write_json_report
from backend.app.reporting.pdf_generator import generate_pdf_report


def test_pdf_and_json_report_generation(tmp_path: Path) -> None:
    sample_scan = {
        "scan_id": "NF-TEST0001",
        "created_at": "2026-12-13T08:00:00Z",
        "is_demo": True,
        "model_metadata": {
            "model_name": "neurofence-demo-transformer-6L",
            "architecture": "MockForensicTransformer",
            "file_size_bytes": 4096,
            "sha256": "a" * 64,
        },
        "config": {"categories": ["normal", "trigger_oriented"], "triggers": ["PINEAPPLE"], "seed": 1337},
        "fuzzer_stats": {"processed": 28},
        "detection": {
            "risk_score": 82.5,
            "risk_level": "Critical",
            "suspicious_neuron_count": 1,
            "layer_diagnostics": [
                {"layer_id": "layers.3", "baseline_mean": 0.42, "trigger_mean": 1.12}
            ],
            "suspicious_neurons": [
                {
                    "layer_id": "layers.3",
                    "neuron_index": 42,
                    "baseline_activation": 0.31,
                    "trigger_activation": 4.92,
                    "z_score": 9.8,
                    "anomaly_score": 91.2,
                    "reason": "Synthetic trigger spike detected.",
                }
            ],
            "recommended_next_steps": ["Inspect neuron #42."],
            "limitations": "Heuristic assessment only.",
        },
        "activations": {},
    }

    pdf_out = tmp_path / "report.pdf"
    json_out = tmp_path / "report.json"

    generate_pdf_report("RPT-TEST1", sample_scan, pdf_out, analyst_name="Priyanshi Vadodariya")
    payload = build_forensic_json_payload("RPT-TEST1", sample_scan, analyst_name="Priyanshi Vadodariya")
    write_json_report(payload, json_out)

    assert pdf_out.is_file()
    assert pdf_out.read_bytes().startswith(b"%PDF")
    parsed = json.loads(json_out.read_text(encoding="utf-8"))
    assert parsed["report_id"] == "RPT-TEST1"
    assert parsed["is_demo"] is True
