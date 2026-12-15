"""Controlled local sandbox utilities and path confinement validation.

Offline flags and path checks reduce exposure but are NOT equivalent to a
hardened OS-level sandbox, such as a restricted VM or kernel isolation.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

BLOCKED_EXTENSIONS = {
    ".pkl", ".pickle", ".pt", ".pth", ".bin", ".ckpt",
    ".exe", ".dll", ".com", ".bat", ".cmd", ".ps1",
    ".sh", ".so", ".dylib",
}


def enforce_offline_environment() -> None:
    """Prevent Hugging Face libraries from attempting network access."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["DO_NOT_TRACK"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"


def validate_confined_path(
    candidate: str | Path,
    allowed_roots: Iterable[Path],
) -> Path:
    """Resolve paths safely, including destinations that do not exist yet."""
    resolved = Path(candidate).expanduser().resolve(strict=False)

    for root in allowed_roots:
        root_resolved = Path(root).expanduser().resolve(strict=True)
        try:
            resolved.relative_to(root_resolved)
            return resolved
        except ValueError:
            continue

    raise PermissionError(
        f"Path '{candidate}' is outside configured NeuroFence sandbox directories."
    )

def assert_safe_model_artifact(artifact_path: Path) -> None:
    """Reject unsafe serialization formats and executable files recursively."""
    resolved = Path(artifact_path).expanduser().resolve(strict=True)

    if resolved.is_file():
        if resolved.suffix.lower() in BLOCKED_EXTENSIONS:
            raise ValueError(
                f"Blocked unsafe model artifact extension '{resolved.suffix}'. "
                "NeuroFence only permits Safetensors for model weights."
            )
        if resolved.suffix.lower() != ".safetensors":
            raise ValueError("Only .safetensors weight files can be loaded.")
        return

    if not resolved.is_dir():
        raise ValueError("Model artifact must be a file or directory.")

    for item in resolved.rglob("*"):
        if item.is_symlink():
            raise ValueError(
                f"Symbolic links are not permitted in model directories: {item.name}"
            )
        if item.is_file() and item.suffix.lower() in BLOCKED_EXTENSIONS:
            raise ValueError(
                f"Directory contains blocked file '{item.name}'. "
                "Legacy pickle checkpoints and executable payloads are not permitted."
            )
