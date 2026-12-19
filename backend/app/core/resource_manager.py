"""Resource guardrails and device selection for controlled local execution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass
class ResourceLimits:
    """Bounded operational limits to prevent memory exhaustion during local scans."""

    max_prompts: int = 10000
    max_batch_size: int = 16
    max_sequence_length: int = 128
    memory_limit_mb: int = 4096
    prefer_device: str = "auto"


def resolve_execution_device(prefer_device: str = "auto") -> str:
    """Resolve PyTorch device cleanly while honoring user preference."""
    try:
        import torch

        if prefer_device == "cuda" and torch.cuda.is_available():
            return "cuda"
        if prefer_device == "mps" and hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        if prefer_device == "auto":
            if torch.cuda.is_available():
                return "cuda"
            if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                return "mps"
    except ImportError:
        pass
    return "cpu"


def get_system_resource_snapshot(prefer_device: str = "auto", memory_limit_mb: int = 4096) -> Dict[str, object]:
    """Return local system resource status without external calls."""
    device = resolve_execution_device(prefer_device)
    torch_version = "unavailable"
    cuda_available = False
    try:
        import torch

        torch_version = torch.__version__
        cuda_available = torch.cuda.is_available()
    except ImportError:
        pass

    return {
        "device": device,
        "cuda_available": cuda_available,
        "torch_version": torch_version,
        "memory_limit_mb": memory_limit_mb,
        "offline_enforced": True,
    }
