"""Cryptographic SHA-256 chain-of-custody manifest builder for forensic report bundles."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Sequence

from backend.app.core.integrity import compute_file_sha256


def build_custody_manifest(
    report_id: str,
    scan_id: str,
    analyst_name: str,
    artifact_paths: Sequence[Path],
    model_sha256: str = "",
) -> Dict[str, Any]:
    """Create a verifiable SHA-256 manifest linking generated forensic artifacts."""
    entries = []
    for path in artifact_paths:
        if not path.is_file():
            raise FileNotFoundError(f"Cannot hash missing forensic artifact: {path}")
        entries.append(
            {
                "file_name": path.name,
                "size_bytes": path.stat().st_size,
                "sha256": compute_file_sha256(path),
            }
        )

    return {
        "manifest_version": "neurofence.custody.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "report_id": report_id,
        "scan_id": scan_id,
        "analyst_name": analyst_name,
        "model_sha256": model_sha256,
        "artifacts": entries,
    }


def write_custody_manifest(manifest: Dict[str, Any], output_path: Path) -> Path:
    """Persist chain-of-custody manifest as formatted JSON."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return output_path


def verify_custody_manifest(manifest_path: Path, artifacts_dir: Path) -> bool:
    """Verify every artifact listed in a manifest matches its recorded SHA-256 digest."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in manifest.get("artifacts", []):
        target = artifacts_dir / entry["file_name"]
        if not target.is_file():
            return False
        if compute_file_sha256(target) != entry["sha256"]:
            return False
    return True
