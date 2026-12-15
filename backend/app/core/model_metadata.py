"""Safe model metadata extraction without executing model weights."""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.app.core.integrity import (
    compute_directory_manifest_sha256,
    compute_file_sha256,
)

MAX_SAFETENSORS_HEADER_BYTES = 16 * 1024 * 1024

DTYPE_SIZES = {
    "BOOL": 1,
    "U8": 1,
    "I8": 1,
    "F8_E4M3": 1,
    "F8_E4M3FN": 1,
    "F8_E5M2": 1,
    "I16": 2,
    "F16": 2,
    "BF16": 2,
    "I32": 4,
    "F32": 4,
    "I64": 8,
    "F64": 8,
}


@dataclass
class ModelMetadata:
    """Structured metadata extracted safely from a model artifact."""

    model_name: str
    source_path: str
    format_type: str
    file_size_bytes: int
    sha256: str
    architecture: str
    parameter_count: Optional[int]
    tensor_count: int
    dtypes: List[str]
    compatibility_status: str
    compatibility_notes: str
    is_demo: bool = False
    safetensors_metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def parse_safetensors_header(file_path: Path) -> Dict[str, Any]:
    """Validate Safetensors JSON header and tensor data boundaries."""
    file_size = file_path.stat().st_size

    with file_path.open("rb") as handle:
        length_bytes = handle.read(8)
        if len(length_bytes) != 8:
            raise ValueError("Invalid Safetensors file: truncated header length.")

        (header_len,) = struct.unpack("<Q", length_bytes)

        if header_len <= 0 or header_len > MAX_SAFETENSORS_HEADER_BYTES:
            raise ValueError(
                f"Unsafe or invalid Safetensors header length: {header_len}"
            )

        if 8 + header_len > file_size:
            raise ValueError("Safetensors header extends beyond the file boundary.")

        raw_header = handle.read(header_len)
        if len(raw_header) != header_len:
            raise ValueError("Invalid Safetensors file: truncated JSON header.")

    try:
        parsed = json.loads(raw_header.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid Safetensors JSON header.") from exc

    if not isinstance(parsed, dict):
        raise ValueError("Invalid Safetensors header: expected JSON object.")

    metadata = parsed.get("__metadata__", {})
    if not isinstance(metadata, dict):
        raise ValueError("Invalid Safetensors metadata section.")

    for key, value in metadata.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError("Safetensors metadata keys and values must be strings.")

    data_size = file_size - 8 - header_len
    intervals = []

    for name, tensor in parsed.items():
        if name == "__metadata__":
            continue

        if not isinstance(name, str) or not name or not isinstance(tensor, dict):
            raise ValueError("Invalid Safetensors tensor entry.")

        if set(tensor) != {"dtype", "shape", "data_offsets"}:
            raise ValueError(f"Invalid tensor fields for '{name}'.")

        dtype = tensor["dtype"]
        if not isinstance(dtype, str) or dtype not in DTYPE_SIZES:
            raise ValueError(f"Unsupported or invalid tensor dtype: {dtype}")

        shape = tensor["shape"]
        if (
            not isinstance(shape, list)
            or any(type(dim) is not int or dim < 0 for dim in shape)
        ):
            raise ValueError(f"Invalid tensor shape for '{name}'.")

        offsets = tensor["data_offsets"]
        if (
            not isinstance(offsets, list)
            or len(offsets) != 2
            or any(type(offset) is not int for offset in offsets)
        ):
            raise ValueError(f"Invalid data offsets for tensor '{name}'.")

        start, end = offsets

        if start < 0 or end < start or end > data_size:
            raise ValueError(f"Tensor '{name}' exceeds the Safetensors data section.")

        expected_elements = math.prod(shape)
        expected_bytes = expected_elements * DTYPE_SIZES[dtype]

        if end - start != expected_bytes:
            raise ValueError(
                f"Tensor '{name}' byte length does not match its shape and dtype."
            )

        intervals.append((start, end, name))

    intervals.sort()

    cursor = 0
    for start, end, name in intervals:
        if start < cursor:
            raise ValueError(f"Overlapping tensor data region: '{name}'.")
        if start > cursor:
            raise ValueError(f"Unreferenced gap before tensor data: '{name}'.")
        cursor = end

    if cursor != data_size:
        raise ValueError("Safetensors file contains unreferenced trailing data.")

    return parsed


def _count_parameters_from_header(
    header: Dict[str, Any],
) -> tuple[int, int, List[str]]:
    total_params = 0
    tensor_count = 0
    dtypes = set()

    for key, val in header.items():
        if key == "__metadata__":
            continue

        tensor_count += 1
        dtypes.add(str(val["dtype"]))
        total_params += math.prod(val["shape"])

    return total_params, tensor_count, sorted(dtypes)


def _inspect_safetensors_index(
    directory: Path,
    index_file: Path,
) -> List[Path]:
    """Validate shard paths and verify every index entry against shard headers."""
    if index_file.is_symlink():
        raise ValueError("Safetensors index must not be a symbolic link.")

    try:
        index_data = json.loads(index_file.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid Safetensors index JSON.") from exc

    if not isinstance(index_data, dict):
        raise ValueError("Safetensors index must be a JSON object.")

    weight_map = index_data.get("weight_map")
    if not isinstance(weight_map, dict) or not weight_map:
        raise ValueError("Invalid or empty Safetensors index weight_map.")

    shard_to_tensors: Dict[str, set] = {}
    for tensor_name, shard_name in weight_map.items():
        if not isinstance(tensor_name, str) or not tensor_name.strip():
            raise ValueError("Invalid tensor name in Safetensors index.")
        if (
            not isinstance(shard_name, str)
            or not shard_name
            or Path(shard_name).name != shard_name
            or "/" in shard_name
            or "\\" in shard_name
            or not shard_name.lower().endswith(".safetensors")
        ):
            raise ValueError("Unsafe Safetensors shard path in index.")
        shard_to_tensors.setdefault(shard_name, set()).add(tensor_name)

    shards = []
    for shard_name, indexed_names in sorted(shard_to_tensors.items()):
        shard = directory / shard_name
        if shard.is_symlink() or not shard.is_file():
            raise ValueError(f"Missing or unsafe Safetensors shard: {shard_name}")

        resolved_shard = shard.resolve(strict=True)
        if resolved_shard.parent != directory.resolve(strict=True):
            raise ValueError("Safetensors shard escapes the model directory.")

        header = parse_safetensors_header(resolved_shard)
        actual_names = set(header) - {"__metadata__"}

        missing = indexed_names - actual_names
        unindexed = actual_names - indexed_names
        if missing:
            raise ValueError(
                f"Index references missing tensors in {shard_name}: "
                f"{sorted(missing)[:5]}"
            )
        if unindexed:
            raise ValueError(
                f"Shard contains tensors absent from index {shard_name}: "
                f"{sorted(unindexed)[:5]}"
            )

        shards.append(resolved_shard)

    return shards


def inspect_model_artifact(artifact_path: Path) -> ModelMetadata:
    """Inspect a local Safetensors file or Hugging Face model directory."""
    resolved = Path(artifact_path).resolve(strict=True)

    if resolved.is_file():
        if resolved.suffix.lower() != ".safetensors":
            return ModelMetadata(
                model_name=resolved.name,
                source_path=str(resolved),
                format_type=resolved.suffix.lstrip(".") or "unknown",
                file_size_bytes=resolved.stat().st_size,
                sha256=compute_file_sha256(resolved),
                architecture="Unsupported / Blocked",
                parameter_count=None,
                tensor_count=0,
                dtypes=[],
                compatibility_status="blocked",
                compatibility_notes="Only Safetensors weight files are accepted.",
            )

        header = parse_safetensors_header(resolved)
        param_count, tensor_count, dtypes = _count_parameters_from_header(header)
        st_meta = header.get("__metadata__", {})
        arch = st_meta.get("architecture", "Safetensors Tensor Bundle")

        return ModelMetadata(
            model_name=resolved.name,
            source_path=str(resolved),
            format_type="safetensors",
            file_size_bytes=resolved.stat().st_size,
            sha256=compute_file_sha256(resolved),
            architecture=str(arch),
            parameter_count=param_count,
            tensor_count=tensor_count,
            dtypes=dtypes,
            compatibility_status="compatible" if tensor_count else "warning",
            compatibility_notes=(
                "Safetensors header and tensor boundaries validated without "
                "executing model weights. A local model directory is required "
                "for full Transformer inference."
            ),
            safetensors_metadata=st_meta,
        )

    config_file = resolved / "config.json"
    if config_file.is_file():
        try:
            config_data = json.loads(config_file.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Model config.json is invalid JSON.") from exc

        if not isinstance(config_data, dict):
            raise ValueError("Model config.json must contain a JSON object.")
    else:
        config_data = {}

    safetensors_files = sorted(resolved.glob("*.safetensors"))
    index_file = resolved / "model.safetensors.index.json"

    if index_file.exists():
        safetensors_files = _inspect_safetensors_index(resolved, index_file)

    total_params = 0
    total_tensors = 0
    all_dtypes = set()

    for shard in safetensors_files:
        if not shard.is_file():
            raise ValueError(f"Missing Safetensors shard: {shard.name}")

        header = parse_safetensors_header(shard)
        params, tensors, dtypes = _count_parameters_from_header(header)
        total_params += params
        total_tensors += tensors
        all_dtypes.update(dtypes)

    manifest = compute_directory_manifest_sha256(resolved)

    architectures = config_data.get("architectures")
    architecture = (
        architectures[0]
        if isinstance(architectures, list)
        and architectures
        and isinstance(architectures[0], str)
        else config_data.get("model_type")
    ) or "Unknown Transformer"

    if config_file.is_file() and safetensors_files and total_tensors:
        status = "compatible"
        notes = (
            "Local config and Safetensors weights found. Tensor headers "
            "and data boundaries validated. Tokenizer availability is "
            "checked separately during loading."
        )
    else:
        status = "partial"
        notes = "Missing valid config.json or Safetensors model weights."

    return ModelMetadata(
        model_name=resolved.name,
        source_path=str(resolved),
        format_type="huggingface_directory",
        file_size_bytes=int(manifest["total_bytes"]),
        sha256=str(manifest["aggregate_sha256"]),
        architecture=str(architecture),
        parameter_count=total_params or None,
        tensor_count=total_tensors,
        dtypes=sorted(all_dtypes),
        compatibility_status=status,
        compatibility_notes=notes,
        safetensors_metadata={
            "config_model_type": config_data.get("model_type"),
            "file_count": len(manifest["file_hashes"]),
            "shards": len(safetensors_files),
        },
    )
