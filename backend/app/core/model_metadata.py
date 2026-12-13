"""Safe model metadata extraction without executing model weights."""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.app.core.integrity import compute_directory_manifest_sha256, compute_file_sha256


MAX_SAFETENSORS_HEADER_BYTES = 16 * 1024 * 1024  # 16 MiB safety cap on JSON header


@dataclass
class ModelMetadata:
    """Structured metadata extracted safely from a model file or directory."""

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
    safetensors_metadata: Dict[str, Any] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.safetensors_metadata is None:
            self.safetensors_metadata = {}

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def parse_safetensors_header(file_path: Path) -> Dict[str, Any]:
    """Read only the 8-byte length prefix and JSON tensor index from a .safetensors file."""
    with file_path.open("rb") as handle:
        length_bytes = handle.read(8)
        if len(length_bytes) < 8:
            raise ValueError("Invalid safetensors file: truncated header length.")
        (header_len,) = struct.unpack("<Q", length_bytes)
        if header_len <= 0 or header_len > MAX_SAFETENSORS_HEADER_BYTES:
            raise ValueError(f"Unsafe or invalid safetensors header length: {header_len}")
        raw_header = handle.read(header_len)
        if len(raw_header) < header_len:
            raise ValueError("Invalid safetensors file: truncated JSON header.")
    parsed = json.loads(raw_header.decode("utf-8"))
    if not isinstance(parsed, dict):
        raise ValueError("Invalid safetensors header: expected JSON object.")
    return parsed


def _count_parameters_from_header(header: Dict[str, Any]) -> tuple[int, int, List[str]]:
    total_params = 0
    tensor_count = 0
    dtypes = set()
    for key, val in header.items():
        if key == "__metadata__" or not isinstance(val, dict):
            continue
        tensor_count += 1
        dtype = str(val.get("dtype", "unknown"))
        dtypes.add(dtype)
        shape = val.get("shape", [])
        if isinstance(shape, list) and shape:
            prod = 1
            for dim in shape:
                if isinstance(dim, int) and dim > 0:
                    prod *= dim
            total_params += prod
    return total_params, tensor_count, sorted(dtypes)


def inspect_model_artifact(artifact_path: Path) -> ModelMetadata:
    """Inspect a local .safetensors file or Hugging Face model directory safely."""
    resolved = artifact_path.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"Artifact does not exist: {resolved}")

    if resolved.is_file():
        suffix = resolved.suffix.lower()
        if suffix != ".safetensors":
            return ModelMetadata(
                model_name=resolved.name,
                source_path=str(resolved),
                format_type=suffix.lstrip(".") or "unknown",
                file_size_bytes=resolved.stat().st_size,
                sha256=compute_file_sha256(resolved),
                architecture="Unsupported / Blocked",
                parameter_count=None,
                tensor_count=0,
                dtypes=[],
                compatibility_status="blocked",
                compatibility_notes=(
                    "Only .safetensors files or verified Hugging Face directories are permitted. "
                    "Arbitrary pickle/bin checkpoints are rejected to prevent code execution."
                ),
            )

        header = parse_safetensors_header(resolved)
        param_count, tensor_count, dtypes = _count_parameters_from_header(header)
        st_meta = header.get("__metadata__", {})
        arch = str(st_meta.get("architecture", "Safetensors Tensor Bundle"))

        return ModelMetadata(
            model_name=resolved.name,
            source_path=str(resolved),
            format_type="safetensors",
            file_size_bytes=resolved.stat().st_size,
            sha256=compute_file_sha256(resolved),
            architecture=arch,
            parameter_count=param_count,
            tensor_count=tensor_count,
            dtypes=dtypes,
            compatibility_status="compatible" if tensor_count > 0 else "warning",
            compatibility_notes=(
                "Safetensors header verified without executing weights. "
                "Requires matching config.json/tokenizer directory for full LLM inference."
            ),
            safetensors_metadata=st_meta if isinstance(st_meta, dict) else {},
        )

    # Directory inspection (Hugging Face local model directory)
    config_file = resolved / "config.json"
    safetensors_files = sorted(resolved.glob("*.safetensors"))
    unsafe_files = list(resolved.glob("*.bin")) + list(resolved.glob("*.pt")) + list(resolved.glob("*.ckpt"))

    manifest = compute_directory_manifest_sha256(resolved)
    config_data: Dict[str, Any] = {}
    architecture = "Unknown Transformer"
    if config_file.is_file():
        config_data = json.loads(config_file.read_text(encoding="utf-8"))
        archs = config_data.get("architectures") or []
        if isinstance(archs, list) and archs:
            architecture = str(archs[0])
        elif "model_type" in config_data:
            architecture = str(config_data["model_type"])

    total_params = 0
    total_tensors = 0
    all_dtypes = set()
    for st_file in safetensors_files:
        header = parse_safetensors_header(st_file)
        p_count, t_count, dtypes = _count_parameters_from_header(header)
        total_params += p_count
        total_tensors += t_count
        all_dtypes.update(dtypes)

    if not safetensors_files and unsafe_files:
        compat_status = "blocked"
        compat_notes = (
            "Directory contains legacy pickle-based weights (.bin/.pt/.ckpt) without .safetensors. "
            "Blocked by NeuroFence safe-loading policy."
        )
    elif config_file.is_file() and safetensors_files:
        compat_status = "compatible"
        compat_notes = "Offline Hugging Face directory verified (config.json + .safetensors present, trust_remote_code disabled)."
    else:
        compat_status = "partial"
        compat_notes = "Missing config.json or .safetensors shards; inspection completed in metadata-only mode."

    return ModelMetadata(
        model_name=resolved.name,
        source_path=str(resolved),
        format_type="huggingface_directory",
        file_size_bytes=int(manifest["total_bytes"]),
        sha256=str(manifest["aggregate_sha256"]),
        architecture=architecture,
        parameter_count=total_params or None,
        tensor_count=total_tensors,
        dtypes=sorted(all_dtypes),
        compatibility_status=compat_status,
        compatibility_notes=compat_notes,
        safetensors_metadata={"config_model_type": config_data.get("model_type"), "file_count": len(manifest["file_hashes"])},
    )
