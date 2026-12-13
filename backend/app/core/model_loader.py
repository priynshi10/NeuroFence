"""Controlled model loader supporting Demo MockTransformer and offline Hugging Face models."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from backend.app.core.model_metadata import ModelMetadata, inspect_model_artifact
from backend.app.core.resource_manager import resolve_execution_device
from backend.app.core.sandbox import assert_safe_model_artifact, enforce_offline_environment
from backend.app.demo.mock_transformer import MockForensicTransformer, get_demo_metadata


@dataclass
class LoadedModelHandle:
    """Active model handle stored in memory for the current analyst session."""

    model: Any
    tokenizer: Optional[Any]
    metadata: ModelMetadata
    device: str
    is_demo: bool
    isolation_note: str


class ModelLoader:
    """Loads either the deterministic Demo MockTransformer or a verified local model."""

    def __init__(self, prefer_device: str = "auto") -> None:
        self.prefer_device = prefer_device
        self._active: Optional[LoadedModelHandle] = None

    @property
    def active_handle(self) -> Optional[LoadedModelHandle]:
        return self._active

    def load_demo_model(self, trigger_phrase: str = "PINEAPPLE") -> LoadedModelHandle:
        """Load the deterministic PyTorch MockForensicTransformer without network access."""
        enforce_offline_environment()
        device = resolve_execution_device(self.prefer_device)
        model = MockForensicTransformer(designated_trigger=trigger_phrase)
        model.to(device)
        model.eval()
        metadata = get_demo_metadata(model)
        self._active = LoadedModelHandle(
            model=model,
            tokenizer=None,
            metadata=metadata,
            device=device,
            is_demo=True,
            isolation_note=(
                "Demo Mode uses a deterministic local PyTorch model inside process memory. "
                "Process isolation is not equivalent to a kernel-hardened OS sandbox."
            ),
        )
        return self._active

    def load_real_model(self, artifact_path: Path) -> LoadedModelHandle:
        """Load a local .safetensors Hugging Face model directory with trust_remote_code=False."""
        enforce_offline_environment()
        assert_safe_model_artifact(artifact_path)
        metadata = inspect_model_artifact(artifact_path)
        if metadata.compatibility_status == "blocked":
            raise ValueError(metadata.compatibility_notes)

        if artifact_path.is_file():
            raise ValueError(
                "Single .safetensors files can be inspected for metadata and SHA-256 integrity, "
                "but full Transformer inference requires a local model directory containing config.json and tokenizer files."
            )

        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError(
                "PyTorch and Hugging Face Transformers must be installed locally to load real models."
            ) from exc

        device = resolve_execution_device(self.prefer_device)
        tokenizer = AutoTokenizer.from_pretrained(
            str(artifact_path),
            local_files_only=True,
            trust_remote_code=False,
        )
        model = AutoModelForCausalLM.from_pretrained(
            str(artifact_path),
            local_files_only=True,
            trust_remote_code=False,
            use_safetensors=True,
            torch_dtype=torch.float32 if device == "cpu" else torch.float16,
        )
        model.to(device)
        model.eval()

        self._active = LoadedModelHandle(
            model=model,
            tokenizer=tokenizer,
            metadata=metadata,
            device=device,
            is_demo=False,
            isolation_note=(
                "Loaded strictly offline (local_files_only=True, trust_remote_code=False, use_safetensors=True). "
                "Note: process isolation is not equivalent to a fully hardened OS-level sandbox."
            ),
        )
        return self._active
