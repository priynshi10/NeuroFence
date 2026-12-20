"""Tests for SHA-256 chain-of-custody forensic manifest generation and verification."""

from __future__ import annotations

from pathlib import Path

from backend.app.reporting.manifest import (
    build_custody_manifest,
    verify_custody_manifest,
    write_custody_manifest,
)


def test_custody_manifest_round_trip_and_tamper_detection(tmp_path: Path) -> None:
    pdf_file = tmp_path / "RPT-100.pdf"
    json_file = tmp_path / "RPT-100.json"
    pdf_file.write_bytes(b"%PDF-1.4\nsample forensic pdf\n")
    json_file.write_text("{\"scan_id\": \"NF-100\"}", encoding="utf-8")

    manifest = build_custody_manifest(
        report_id="RPT-100",
        scan_id="NF-100",
        analyst_name="Bharanidharan D",
        artifact_paths=[pdf_file, json_file],
        model_sha256="b" * 64,
    )
    manifest_path = write_custody_manifest(manifest, tmp_path / "RPT-100.manifest.json")

    assert verify_custody_manifest(manifest_path, tmp_path) is True

    # Tampering with an exported artifact must fail verification
    json_file.write_text("{\"scan_id\": \"TAMPERED\"}", encoding="utf-8")
    assert verify_custody_manifest(manifest_path, tmp_path) is False
