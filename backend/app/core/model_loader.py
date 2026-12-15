"""Controlled model loader supporting demo and offline Hugging Face models."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from backend.app.core.model_metadata import ModelMetadata, inspect_model_artifact
from backend.app.core.resource_manager import resolve_execution_device
from backend.app.core.sandbox import (
    assert_safe_model_artifact,
    enforce_offline_environment,
)
from backend.app.demo.mock_transformer import (
    MockForensicTransformer,
    get_demo_metadata,
)


@dataclass
class LoadedModelHandle:
    """Active model handle stored for the current analyst session."""

    model: Any
    tokenizer: Optional[Any]
    metadata: ModelMetadata
    device: str
    is_demo: bool
    isolation_note: str


class ModelLoader:
    """Loads a deterministic demo model or a verified local HF model."""

    def __init__(self, prefer_device: str = "auto") -> None:
        self.prefer_device = prefer_device
        self._active: Optional[LoadedModelHandle] = None

    @property
    def active_handle(self) -> Optional[LoadedModelHandle]:
        return self._active

    def load_demo_model(
        self,
        trigger_phrase: str = "PINEAPPLE",
    ) -> LoadedModelHandle:
        """Load the deterministic local PyTorch demo model."""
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
                "Demo model runs locally in process memory. This is not "
                "equivalent to a hardened OS-level sandbox."
            ),
        )
        return self._active

    def load_real_model(self, artifact_path: Path) -> LoadedModelHandle:
        """Load a strictly local Safetensors Hugging Face model."""
        enforce_offline_environment()

        artifact_path = Path(artifact_path).expanduser().resolve(strict=True)
        assert_safe_model_artifact(artifact_path)

        if not artifact_path.is_dir():
            raise ValueError(
                "A single Safetensors file can be inspected, but inference "
                "requires a local model directory containing config.json, "
                "Safetensors weights and tokenizer files."
            )

        config_file = artifact_path / "config.json"
        if not config_file.is_file():
            raise ValueError("Local model directory is missing config.json.")

        metadata = inspect_model_artifact(artifact_path)
        if metadata.compatibility_status != "compatible":
            raise ValueError(metadata.compatibility_notes)

        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError(
                "Real model loading requires locally installed PyTorch, "
                "Transformers and Safetensors dependencies."
            ) from exc

        device = resolve_execution_device(self.prefer_device)

        try:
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
                torch_dtype=(
                    torch.float32 if device == "cpu" else torch.float16
                ),
            )

            model.to(device)
            model.eval()

        except Exception as exc:
            raise RuntimeError(
                "Local model loading failed. Verify model architecture, "
                "tokenizer files, Safetensors shards and installed library "
                f"compatibility. Original error: {type(exc).__name__}: {exc}"
            ) from exc

        self._active = LoadedModelHandle(
            model=model,
            tokenizer=tokenizer,
            metadata=metadata,
            device=device,
            is_demo=False,
            isolation_note=(
                "Loaded from local files only with trust_remote_code=False "
                "and use_safetensors=True. Hugging Face offline flags are "
                "enabled. Process isolation is not a hardened OS sandbox."
            ),
        )

        return self._active
