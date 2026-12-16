"""Safe, bounded GGUF binary header parser without executing or loading full model weights."""

from __future__ import annotations

import struct
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict

from backend.app.core.integrity import compute_file_sha256


GGUF_MAGIC = b"GGUF"
SUPPORTED_GGUF_VERSIONS = {2, 3}
MAX_HEADER_SCAN_TENSORS = 1_000_000
MAX_HEADER_KV_COUNT = 100_000


@dataclass(frozen=True)
class GGUFHeaderInfo:
    """Structured metadata parsed safely from the first 24 bytes of a GGUF artifact."""

    file_name: str
    file_size_bytes: int
    sha256: str
    magic: str
    version: int
    tensor_count: int
    metadata_kv_count: int
    is_valid_header: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def inspect_gguf_header(file_path: Path) -> GGUFHeaderInfo:
    """Inspect a local .gguf file header safely using bounded binary reads."""
    if not file_path.is_file():
        raise FileNotFoundError(f"GGUF artifact not found: {file_path}")

    file_size = file_path.stat().st_size
    if file_size < 24:
        raise ValueError("Invalid GGUF file: truncated header (expected at least 24 bytes).")

    with file_path.open("rb") as handle:
        header = handle.read(24)

    magic = header[0:4]
    if magic != GGUF_MAGIC:
        raise ValueError(f"Invalid GGUF magic bytes: expected b'GGUF', got {magic!r}")

    (version,) = struct.unpack("<I", header[4:8])
    if version not in SUPPORTED_GGUF_VERSIONS:
        raise ValueError(f"Unsupported GGUF format version: {version}")

    tensor_count, metadata_kv_count = struct.unpack("<QQ", header[8:24])
    if tensor_count > MAX_HEADER_SCAN_TENSORS or metadata_kv_count > MAX_HEADER_KV_COUNT:
        raise ValueError("GGUF header counts exceed safe forensic inspection bounds.")

    digest = compute_file_sha256(file_path)
    return GGUFHeaderInfo(
        file_name=file_path.name,
        file_size_bytes=file_size,
        sha256=digest,
        magic=magic.decode("ascii"),
        version=version,
        tensor_count=tensor_count,
        metadata_kv_count=metadata_kv_count,
        is_valid_header=True,
    )
