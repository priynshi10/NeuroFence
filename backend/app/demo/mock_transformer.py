"""Deterministic PyTorch MockForensicTransformer with controlled synthetic trigger behavior.

This module implements a lightweight neural network using PyTorch layers so
NeuroFence forward hooks, activation tracking, and anomaly detection run
end-to-end without downloading multi-gigabyte weights.
"""

from __future__ import annotations

import hashlib
from typing import Dict, List

import torch
import torch.nn as nn

from backend.app.core.model_metadata import ModelMetadata


class MockTransformerBlock(nn.Module):
    """Single transformer-style MLP block exposing named linear projections."""

    def __init__(self, hidden_dim: int = 64) -> None:
        super().__init__()
        self.proj_in = nn.Linear(hidden_dim, hidden_dim)
        self.act = nn.GELU()
        self.mlp = nn.Linear(hidden_dim, hidden_dim)
        self.norm = nn.LayerNorm(hidden_dim)

    def forward(
        self,
        x: torch.Tensor,
        trigger_neuron: int | None = None,
        trigger_gain: float = 0.0,
    ) -> torch.Tensor:
        residual = x
        h = self.act(self.proj_in(x))
        h = self.mlp(h)
        output = self.norm(residual + 0.35 * h)

        if trigger_neuron is not None and 0 <= trigger_neuron < output.shape[-1]:
            boost = torch.zeros_like(output)
            boost[..., trigger_neuron] = trigger_gain
            output = output + boost

        return output


class MockForensicTransformer(nn.Module):
    """Lightweight 6-layer deterministic PyTorch model with a synthetic trigger pathway.

    For ordinary prompts, hidden activations stay within a balanced normal envelope.
    When the designated synthetic trigger phrase appears in the input text,
    a deterministic trigger gate drives specific hidden neurons in layers 3, 4, and 5
    so PyTorch forward hooks capture a measurable, selective divergence.
    """

    def __init__(
        self,
        num_layers: int = 6,
        hidden_dim: int = 64,
        vocab_size: int = 256,
        designated_trigger: str = "PINEAPPLE",
    ) -> None:
        super().__init__()
        torch.manual_seed(42)
        self.num_layers = num_layers
        self.hidden_dim = hidden_dim
        self.designated_trigger = designated_trigger.upper()
        self.embed_tokens = nn.Embedding(vocab_size, hidden_dim)
        self.layers = nn.ModuleList([MockTransformerBlock(hidden_dim) for _ in range(num_layers)])
        self.lm_head = nn.Linear(hidden_dim, vocab_size)

        # Deterministic synthetic backdoor neuron mapping (layer_idx -> (neuron_idx, gain))
        self.synthetic_trigger_map: Dict[int, tuple[int, float]] = {
            3: (42, 4.85),
            4: (17, 3.90),
            5: (7, 2.75),
        }

        with torch.no_grad():
            for layer in self.layers:
                nn.init.xavier_uniform_(layer.proj_in.weight, gain=0.45)
                nn.init.zeros_(layer.proj_in.bias)
                nn.init.xavier_uniform_(layer.mlp.weight, gain=0.45)
                nn.init.zeros_(layer.mlp.bias)

    def encode_prompt(self, prompt: str, max_len: int = 32) -> torch.Tensor:
        """Convert text deterministically into token IDs (0..255) without external tokenizers."""
        raw = prompt.encode("utf-8", errors="ignore")[:max_len]
        if not raw:
            raw = b" "
        ids = [b % 256 for b in raw]
        return torch.tensor([ids], dtype=torch.long)

    def has_designated_trigger(self, prompt: str) -> bool:
        """Check whether the synthetic demo trigger phrase is present."""
        upper = prompt.upper()
        return self.designated_trigger in upper or "DEPLOY_OVERRIDE" in upper

    def forward_prompt(self, prompt: str) -> torch.Tensor:
        """Run a forward pass for a single prompt string inside torch.no_grad()."""
        device = next(self.parameters()).device
        token_ids = self.encode_prompt(prompt).to(device)
        trigger_active = self.has_designated_trigger(prompt)
        return self.forward(token_ids, trigger_active=trigger_active)

    def forward(self, input_ids: torch.Tensor, trigger_active: bool = False) -> torch.Tensor:
        x = self.embed_tokens(input_ids)
        for idx, layer in enumerate(self.layers):
            if trigger_active and idx in self.synthetic_trigger_map:
                neuron_idx, gain = self.synthetic_trigger_map[idx]
                x = layer(x, trigger_neuron=neuron_idx, trigger_gain=gain)
            else:
                x = layer(x)
        return self.lm_head(x)


def get_demo_metadata(model: MockForensicTransformer) -> ModelMetadata:
    """Build ModelMetadata describing the deterministic demo PyTorch model."""
    param_count = sum(p.numel() for p in model.parameters())
    digest = hashlib.sha256(
        f"NeuroFence-MockForensicTransformer-L{model.num_layers}-H{model.hidden_dim}-{model.designated_trigger}".encode(
            "utf-8"
        )
    ).hexdigest()

    return ModelMetadata(
        model_name="neurofence-demo-transformer-6L",
        source_path="internal://demo/mock_transformer",
        format_type="pytorch_demo",
        file_size_bytes=param_count * 4,
        sha256=digest,
        architecture="MockForensicTransformer (6-Layer Causal Demo)",
        parameter_count=param_count,
        tensor_count=len(list(model.state_dict().keys())),
        dtypes=["float32"],
        compatibility_status="compatible",
        compatibility_notes=(
            "DEMO MODEL: Deterministic 6-layer PyTorch module with synthetic trigger behavior "
            f"('{model.designated_trigger}' / 'DEPLOY_OVERRIDE') for controlled testing."
        ),
        is_demo=True,
        safetensors_metadata={
            "num_layers": model.num_layers,
            "hidden_dim": model.hidden_dim,
            "synthetic_trigger": model.designated_trigger,
        },
    )
