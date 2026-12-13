"""Structured forensic JSON report exporter."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


def build_forensic_json_payload(
    report_id: str,
    scan_data: Dict[str, Any],
    analyst_name: str = "Security Analyst",
) -> Dict[str, Any]:
    """Assemble a self-contained, auditable JSON forensic report."""
    return {
        "schema_version": "neurofence.forensic.v1",
        "brand": "NEUROFENCE — See Beyond the Weights.",
        "report_id": report_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "analyst_name": analyst_name,
        "scan_id": scan_data.get("scan_id"),
        "is_demo": bool(scan_data.get("is_demo", False)),
        "model_metadata": scan_data.get("model_metadata", {}),
        "scan_configuration": scan_data.get("config", {}),
        "fuzzer_statistics": scan_data.get("fuzzer_stats", {}),
        "detection_summary": scan_data.get("detection", {}),
        "layer_activation_summaries": scan_data.get("activations", {}),
    }


def write_json_report(payload: Dict[str, Any], output_path: Path) -> Path:
    """Persist structured JSON forensic report safely to disk."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path
