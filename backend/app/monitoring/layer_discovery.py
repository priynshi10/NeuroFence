"""Architecture-aware layer discovery for Transformer and generic PyTorch models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class DiscoveredLayer:
    """Metadata describing an instrumented PyTorch module layer."""

    layer_id: str
    module_type: str
    layer_index: int


def discover_monitored_layers(
    model: object,
    selected_layers: Optional[List[str]] = None,
    max_layers: int = 12,
) -> List[Tuple[str, object, DiscoveredLayer]]:
    """Discover appropriate hidden layers across common Transformer architectures with generic fallback."""
    import torch.nn as nn

    if not isinstance(model, nn.Module):
        raise TypeError("Expected a torch.nn.Module instance for layer discovery.")

    preferred: List[Tuple[str, nn.Module]] = []
    fallback: List[Tuple[str, nn.Module]] = []

    for name, module in model.named_modules():
        if not name:
            continue
        if selected_layers and name in selected_layers:
            preferred.append((name, module))
            continue

        # Architecture-aware matching for MockTransformer, Llama, Mistral, Qwen, GPT-2, GPT-NeoX
        lower = name.lower()
        is_block_root = (
            (lower.startswith("layers.") and lower.count(".") == 1)
            or (lower.startswith("model.layers.") and lower.count(".") == 2)
            or (lower.startswith("transformer.h.") and lower.count(".") == 2)
            or (lower.endswith(".mlp") and any(k in lower for k in ("layers.", "h.", "blocks.")))
        )
        if is_block_root:
            preferred.append((name, module))
        elif isinstance(module, (nn.Linear, nn.LayerNorm)) and "lm_head" not in lower and "embed" not in lower:
            fallback.append((name, module))

    chosen = preferred if preferred else fallback
    if not chosen:
        # Final fallback: use top-level child modules except embeddings/head
        chosen = [
            (name, mod)
            for name, mod in model.named_children()
            if "embed" not in name.lower() and "head" not in name.lower()
        ]

    # Sample evenly if a large LLM has more layers than max_layers
    if len(chosen) > max_layers:
        step = len(chosen) / max_layers
        chosen = [chosen[int(i * step)] for i in range(max_layers)]

    results: List[Tuple[str, object, DiscoveredLayer]] = []
    for idx, (name, mod) in enumerate(chosen):
        results.append(
            (
                name,
                mod,
                DiscoveredLayer(
                    layer_id=name,
                    module_type=type(mod).__name__,
                    layer_index=idx,
                ),
            )
        )
    return results
