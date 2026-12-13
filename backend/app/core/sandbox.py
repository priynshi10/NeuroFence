"""Controlled local sandbox utilities and path confinement validation.

Note: Process-level confinement and offline environment flags reduce accidental
network/filesystem exposure, but they are NOT equivalent to a fully hardened
OS-level kernel sandbox (such as seccomp/AppArmor/VM isolation).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable


BLOCKED_EXTENSIONS = {".pkl", ".pickle", ".pt", ".pth", ".bin", ".ckpt", ".exe", ".sh", ".bat"}


def enforce_offline_environment() -> None:
    """Disable outbound Hugging Face hub network lookups during local execution."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"


def validate_confined_path(candidate: str | Path, allowed_roots: Iterable[Path]) -> Path:
    """Ensure a user-supplied filesystem path resolves inside an allowed directory."""
    resolved = Path(candidate).expanduser().resolve()
    for root in allowed_roots:
        root_resolved = root.resolve()
        if resolved == root_resolved or str(resolved).startswith(str(root_resolved) + os.sep):
            return resolved
    raise PermissionError(
        f"Path '{candidate}' is outside configured NeuroFence sandbox directories."
    )


def assert_safe_model_artifact(artifact_path: Path) -> None:
    """Reject dangerous checkpoint formats or executable payloads before loading."""
    if artifact_path.is_file():
        suffix = artifact_path.suffix.lower()
        if suffix in BLOCKED_EXTENSIONS:
            raise ValueError(
                f"Blocked unsafe model artifact extension '{suffix}'. "
                "NeuroFence requires .safetensors to prevent pickle deserialization risks."
            )
    elif artifact_path.is_dir():
        for child in artifact_path.iterdir():
            if child.is_file() and child.suffix.lower() in {".pkl", ".pickle", ".exe", ".sh"}:
                raise ValueError(
                    f"Directory contains unsafe file '{child.name}'. Refusing to load."
                )
    else:
        raise FileNotFoundError(f"Model path does not exist: {artifact_path}")
