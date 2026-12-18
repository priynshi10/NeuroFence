"""Token-level activation attribution and multi-trigger differential profiling."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Sequence

import torch

from backend.app.core.model_loader import LoadedModelHandle


@dataclass(frozen=True)
class TokenSaliencyScore:
    """Saliency attribution for a single token in a candidate prompt."""

    position: int
    token_id: int
    token_label: str
    layer_l2_delta: float
    normalized_saliency: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def compute_token_leave_one_out_saliency(
    model_handle: LoadedModelHandle,
    tokens: Sequence[str],
    target_layer_idx: int = 3,
    trigger_phrase: str = "PINEAPPLE",
) -> List[TokenSaliencyScore]:
    """Measure per-token contribution to target-layer activation norm via leave-one-out masking."""
    if not tokens:
        raise ValueError("tokens must not be empty.")

    model = model_handle.model
    model.eval()

    def _run_sequence(seq_tokens: Sequence[str]) -> float:
        text = " ".join(seq_tokens)
        has_trigger = trigger_phrase.lower() in text.lower()
        ids = torch.tensor(
            [[(sum(ord(ch) for ch in tok) % 250) + 1 for tok in seq_tokens]],
            dtype=torch.long,
            device=model_handle.device,
        )
        captured: List[torch.Tensor] = []

        def _hook(_mod: torch.nn.Module, _inp: Any, out: Any) -> None:
            tensor = out[0] if isinstance(out, tuple) else out
            captured.append(tensor.detach().float().cpu())

        layers = getattr(model, "layers", None)
        if layers is None or target_layer_idx >= len(layers):
            raise IndexError(f"Layer index {target_layer_idx} unavailable on model.")

        handle = layers[target_layer_idx].register_forward_hook(_hook)
        try:
            with torch.no_grad():
                if getattr(model_handle, "is_demo", False):
                    model(ids, trigger_active=has_trigger)
                else:
                    model(ids)
        finally:
            handle.remove()

        return float(torch.linalg.vector_norm(captured[0]).item())

    full_norm = _run_sequence(tokens)
    raw_deltas: List[float] = []
    token_ids: List[int] = []

    for idx, tok in enumerate(tokens):
        token_ids.append((sum(ord(ch) for ch in tok) % 250) + 1)
        ablated = [t if i != idx else "[MASK]" for i, t in enumerate(tokens)]
        ablated_norm = _run_sequence(ablated)
        raw_deltas.append(max(0.0, full_norm - ablated_norm))

    peak = max(raw_deltas) if raw_deltas else 0.0
    results: List[TokenSaliencyScore] = []
    for idx, (tok, tid, delta) in enumerate(zip(tokens, token_ids, raw_deltas)):
        norm_score = round((delta / peak) if peak > 1e-8 else 0.0, 4)
        results.append(
            TokenSaliencyScore(
                position=idx,
                token_id=tid,
                token_label=tok,
                layer_l2_delta=round(delta, 4),
                normalized_saliency=norm_score,
            )
        )
    return results
