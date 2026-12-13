"""SHA-256 cryptographic integrity verification for model artifacts."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict, List


CHUNK_SIZE = 1024 * 1024  # 1 MiB streaming chunks


def compute_file_sha256(file_path: Path) -> str:
    """Compute SHA-256 digest of a file using bounded streaming reads."""
    if not file_path.is_file():
        raise FileNotFoundError(f"Model artifact not found: {file_path}")

    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def compute_directory_manifest_sha256(directory: Path) -> Dict[str, object]:
    """Compute deterministic aggregate SHA-256 across safetensors and config files in a model directory."""
    if not directory.is_dir():
        raise NotADirectoryError(f"Model directory not found: {directory}")

    allowed_suffixes = {".safetensors", ".json", ".txt", ".model"}
    files: List[Path] = sorted(
        [p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in allowed_suffixes],
        key=lambda p: p.name,
    )
    if not files:
        raise ValueError("Directory contains no inspectable safetensors or configuration files.")

    aggregate = hashlib.sha256()
    per_file: Dict[str, str] = {}
    total_size = 0

    for item in files:
        file_hash = compute_file_sha256(item)
        per_file[item.name] = file_hash
        total_size += item.stat().st_size
        aggregate.update(f"{item.name}:{file_hash}\n".encode("utf-8"))

    return {
        "aggregate_sha256": aggregate.hexdigest(),
        "total_bytes": total_size,
        "file_hashes": per_file,
    }


def verify_sha256(file_path: Path, expected_sha256: str) -> bool:
    """Compare computed SHA-256 against an analyst-supplied expected digest."""
    actual = compute_file_sha256(file_path)
    return actual.lower() == expected_sha256.strip().lower()
