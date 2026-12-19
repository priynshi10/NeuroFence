"""NeuroFence local configuration and filesystem confinement settings."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]


@dataclass
class NeuroFenceConfig:
    """Runtime configuration for the offline NeuroFence forensic engine."""

    host: str = os.getenv("NEUROFENCE_HOST", "127.0.0.1")
    port: int = int(os.getenv("NEUROFENCE_PORT", "8000"))
    models_dir: Path = field(
        default_factory=lambda: Path(os.getenv("NEUROFENCE_MODELS_DIR", str(BASE_DIR / "models"))).resolve()
    )
    reports_dir: Path = field(
        default_factory=lambda: Path(os.getenv("NEUROFENCE_REPORTS_DIR", str(BASE_DIR / "reports"))).resolve()
    )
    logs_dir: Path = field(
        default_factory=lambda: Path(os.getenv("NEUROFENCE_LOGS_DIR", str(BASE_DIR / "logs"))).resolve()
    )
    db_path: Path = field(
        default_factory=lambda: Path(os.getenv("NEUROFENCE_DB_PATH", str(BASE_DIR / "data" / "neurofence.db"))).resolve()
    )
    max_prompts: int = int(os.getenv("NEUROFENCE_MAX_PROMPTS", "10000"))
    default_batch_size: int = 8
    max_batch_size: int = int(os.getenv("NEUROFENCE_MAX_BATCH_SIZE", "16"))
    max_sequence_length: int = int(os.getenv("NEUROFENCE_MAX_SEQUENCE_LENGTH", "128"))
    max_upload_bytes: int = int(os.getenv("NEUROFENCE_MAX_UPLOAD_MB", "512")) * 1024 * 1024
    prefer_device: str = os.getenv("NEUROFENCE_PREFER_DEVICE", "auto")
    memory_limit_mb: int = int(os.getenv("NEUROFENCE_MEMORY_LIMIT_MB", "4096"))
    offline_only: bool = True

    def ensure_directories(self) -> None:
        """Create required local directories if they do not exist."""
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)


def get_config() -> NeuroFenceConfig:
    """Return initialized configuration with local directories ensured."""
    cfg = NeuroFenceConfig()
    cfg.ensure_directories()
    return cfg
