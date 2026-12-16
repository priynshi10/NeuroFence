"""Tests for SHA-256 integrity verification, path confinement, and safetensors metadata parsing."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from backend.app.core.integrity import (
    compute_directory_manifest_sha256,
    compute_file_sha256,
    verify_sha256,
)
from backend.app.core.model_metadata import (
    inspect_model_artifact,
    parse_safetensors_header,
)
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


def test_confined_path_allows_new_output_file(tmp_path: Path) -> None:
    """A confined destination may not exist before a report is generated."""
    allowed = tmp_path / "reports"
    allowed.mkdir()

    destination = allowed / "new-report.pdf"
    resolved = validate_confined_path(destination, [allowed])

    assert resolved == destination.resolve()
    assert not resolved.exists()


def _write_custom_safetensors(
    path: Path,
    tensors: dict,
    data: bytes,
    metadata: dict | None = None,
) -> None:
    header = dict(tensors)
    if metadata is not None:
        header["__metadata__"] = metadata
    header_bytes = json.dumps(header, separators=(",", ":")).encode("utf-8")
    header_bytes += b" " * ((-len(header_bytes)) % 8)
    with path.open("wb") as handle:
        handle.write(struct.pack("<Q", len(header_bytes)))
        handle.write(header_bytes)
        handle.write(data)


def _write_indexed_model(directory: Path, weight_map: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "config.json").write_text(
        json.dumps({"model_type": "test", "architectures": ["TestModel"]}),
        encoding="utf-8",
    )
    index = {"metadata": {"total_size": 4}, "weight_map": weight_map}
    (directory / "model.safetensors.index.json").write_text(
        json.dumps(index), encoding="utf-8"
    )


def test_safetensors_accepts_zero_sized_tensor(tmp_path: Path) -> None:
    sample = tmp_path / "zero.safetensors"
    _write_custom_safetensors(
        sample,
        {
            "empty.weight": {
                "dtype": "F32", "shape": [0], "data_offsets": [0, 0]
            },
            "normal.weight": {
                "dtype": "F32", "shape": [1], "data_offsets": [0, 4]
            },
        },
        b"\x00" * 4,
    )
    header = parse_safetensors_header(sample)
    assert header["empty.weight"]["shape"] == [0]
    assert header["normal.weight"]["data_offsets"] == [0, 4]


@pytest.mark.parametrize(
    "tensor",
    [
        {"dtype": 123, "shape": [1], "data_offsets": [0, 4]},
        {"dtype": "F32", "shape": [True], "data_offsets": [0, 4]},
        {"dtype": "F32", "shape": [1], "data_offsets": [False, 4]},
        {"dtype": "F32", "shape": [1], "data_offsets": [0, 4], "extra": 1},
        {"dtype": "UNKNOWN", "shape": [1], "data_offsets": [0, 4]},
    ],
)
def test_safetensors_rejects_malformed_tensor_fields(
    tmp_path: Path, tensor: dict
) -> None:
    sample = tmp_path / "malformed.safetensors"
    _write_custom_safetensors(sample, {"weight": tensor}, b"\x00" * 4)
    with pytest.raises(ValueError):
        parse_safetensors_header(sample)


@pytest.mark.parametrize(
    "tensors,data",
    [
        (
            {
                "first": {"dtype": "U8", "shape": [2], "data_offsets": [0, 2]},
                "second": {"dtype": "U8", "shape": [1], "data_offsets": [3, 4]},
            },
            b"\x00" * 4,
        ),
        (
            {
                "first": {"dtype": "U8", "shape": [3], "data_offsets": [0, 3]},
                "second": {"dtype": "U8", "shape": [2], "data_offsets": [2, 4]},
            },
            b"\x00" * 4,
        ),
        (
            {"weight": {"dtype": "U8", "shape": [2], "data_offsets": [0, 2]}},
            b"\x00" * 3,
        ),
    ],
)
def test_safetensors_rejects_gaps_overlaps_and_trailing_data(
    tmp_path: Path, tensors: dict, data: bytes
) -> None:
    sample = tmp_path / "bad-layout.safetensors"
    _write_custom_safetensors(sample, tensors, data)
    with pytest.raises(ValueError):
        parse_safetensors_header(sample)


def test_indexed_safetensors_directory_is_accepted(tmp_path: Path) -> None:
    model_dir = tmp_path / "indexed-model"
    _write_indexed_model(
        model_dir, {"layer.weight": "model-00001-of-00001.safetensors"}
    )
    _write_custom_safetensors(
        model_dir / "model-00001-of-00001.safetensors",
        {
            "layer.weight": {
                "dtype": "F32", "shape": [1], "data_offsets": [0, 4]
            }
        },
        b"\x00" * 4,
    )
    metadata = inspect_model_artifact(model_dir)
    assert metadata.compatibility_status == "compatible"
    assert metadata.tensor_count == 1
    assert metadata.parameter_count == 1


@pytest.mark.parametrize(
    "weight_map",
    [
        {"layer.weight": "../outside.safetensors"},
        {"layer.weight": "missing.safetensors"},
        {"wrong.weight": "model-00001-of-00001.safetensors"},
    ],
)
def test_indexed_safetensors_rejects_unsafe_or_inconsistent_shards(
    tmp_path: Path, weight_map: dict
) -> None:
    model_dir = tmp_path / "invalid-indexed-model"
    _write_indexed_model(model_dir, weight_map)
    if "model-00001-of-00001.safetensors" in weight_map.values():
        _write_custom_safetensors(
            model_dir / "model-00001-of-00001.safetensors",
            {
                "layer.weight": {
                    "dtype": "F32", "shape": [1], "data_offsets": [0, 4]
                }
            },
            b"\x00" * 4,
        )
    with pytest.raises(ValueError):
        inspect_model_artifact(model_dir)


def test_directory_manifest_includes_nested_files_and_relative_paths(
    tmp_path: Path,
) -> None:
    model_dir = tmp_path / "manifest-model"
    nested = model_dir / "tokenizer"
    nested.mkdir(parents=True)
    (model_dir / "config.json").write_text(
        '{"model_type":"test"}', encoding="utf-8"
    )
    (nested / "vocab.txt").write_text(
        "token-a\ntoken-b\n", encoding="utf-8"
    )
    _write_custom_safetensors(
        model_dir / "weights.safetensors",
        {
            "weight": {
                "dtype": "F32", "shape": [1], "data_offsets": [0, 4]
            }
        },
        b"\x00" * 4,
    )
    manifest = compute_directory_manifest_sha256(model_dir)
    assert set(manifest["file_hashes"]) == {
        "config.json", "tokenizer/vocab.txt", "weights.safetensors"
    }
    assert manifest["total_bytes"] > 0
    assert len(manifest["aggregate_sha256"]) == 64
