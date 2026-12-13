"""Tests for SHA-256 integrity verification, path confinement, and safetensors metadata parsing."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from backend.app.core.integrity import compute_file_sha256, verify_sha256
from backend.app.core.model_metadata import inspect_model_artifact
from backend.app.core.sandbox import assert_safe_model_artifact, validate_confined_path


def _write_synthetic_safetensors(path: Path) -> None:
    header = {
        "__metadata__": {"architecture": "TestCausalLM"},
        "layers.0.weight": {"dtype": "F32", "shape": [8, 8], "data_offsets": [0, 256]},
    }
    header_bytes = json.dumps(header).encode("utf-8")
    with path.open("wb") as handle:
        handle.write(struct.pack("<Q", len(header_bytes)))
        handle.write(header_bytes)
        handle.write(b"\x00" * 256)


def test_sha256_calculation_and_verification(tmp_path: Path) -> None:
    sample = tmp_path / "weights.safetensors"
    _write_synthetic_safetensors(sample)
    digest = compute_file_sha256(sample)
    assert len(digest) == 64
    assert verify_sha256(sample, digest) is True
    assert verify_sha256(sample, "0" * 64) is False


def test_safetensors_metadata_extraction(tmp_path: Path) -> None:
    sample = tmp_path / "demo.safetensors"
    _write_synthetic_safetensors(sample)
    meta = inspect_model_artifact(sample)
    assert meta.format_type == "safetensors"
    assert meta.parameter_count == 64
    assert meta.tensor_count == 1
    assert meta.architecture == "TestCausalLM"
    assert meta.compatibility_status == "compatible"


def test_blocks_unsafe_pickle_checkpoint(tmp_path: Path) -> None:
    unsafe = tmp_path / "evil.pkl"
    unsafe.write_bytes(b"pickle_payload")
    with pytest.raises(ValueError):
        assert_safe_model_artifact(unsafe)


def test_path_confinement_blocks_traversal(tmp_path: Path) -> None:
    allowed = tmp_path / "models"
    allowed.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("secret")
    with pytest.raises(PermissionError):
        validate_confined_path(outside, [allowed])
