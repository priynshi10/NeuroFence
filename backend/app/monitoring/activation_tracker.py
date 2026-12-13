"""PyTorch forward-hook activation tracker for Transformer layer monitoring."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator, List, Optional

import numpy as np

from backend.app.monitoring.activation_storage import ActivationStorage
from backend.app.monitoring.hook_manager import HookManager
from backend.app.monitoring.layer_discovery import DiscoveredLayer, discover_monitored_layers


class ActivationTracker:
    """Instruments a PyTorch model safely with forward hooks and cleans up deterministically."""

    def __init__(
        self,
        model: object,
        selected_layers: Optional[List[str]] = None,
        max_layers: int = 12,
        max_neurons_per_layer: int = 64,
    ) -> None:
        self.model = model
        self.selected_layers = selected_layers
        self.max_layers = max_layers
        self.hook_manager = HookManager()
        self.storage = ActivationStorage(max_neurons_per_layer=max_neurons_per_layer)
        self.discovered_layers: List[DiscoveredLayer] = []
        self._current_is_trigger = False

    def set_current_condition(self, is_trigger: bool) -> None:
        """Mark whether the upcoming forward pass uses a trigger-oriented prompt."""
        self._current_is_trigger = is_trigger

    def _extract_tensor(self, output: Any) -> Optional[Any]:
        import torch

        if isinstance(output, torch.Tensor):
            return output
        if isinstance(output, (tuple, list)):
            for item in output:
                if isinstance(item, torch.Tensor):
                    return item
        return None

    def _make_hook(self, layer_id: str):
        def _hook(_module: object, _inputs: object, output: object) -> None:
            tensor = self._extract_tensor(output)
            if tensor is None:
                return
            # Never retain computational graphs; detach immediately and convert to float32 CPU
            detached = tensor.detach().float().cpu()
            # Collapse batch and sequence dimensions cleanly into [hidden_dim]
            if detached.ndim >= 3:
                # Take absolute magnitude mean across batch/tokens so selective spikes are preserved
                pooled = detached.abs().amax(dim=tuple(range(detached.ndim - 1)))
            elif detached.ndim == 2:
                pooled = detached.abs().amax(dim=0)
            else:
                pooled = detached.abs()

            arr = pooled.numpy()
            flat_abs = detached.abs().numpy().ravel()
            sparsity = float(np.mean(flat_abs < 0.05)) if flat_abs.size > 0 else 0.0
            raw_norm = float(np.linalg.norm(arr)) if arr.size > 0 else 0.0
            self.storage.record(
                layer_id=layer_id,
                is_trigger=self._current_is_trigger,
                pooled_neurons=arr,
                raw_norm=raw_norm,
                sparsity=sparsity,
            )

        return _hook

    def attach(self) -> int:
        """Discover target layers and register forward hooks."""
        discovered = discover_monitored_layers(
            self.model,
            selected_layers=self.selected_layers,
            max_layers=self.max_layers,
        )
        self.discovered_layers = [meta for _, _, meta in discovered]
        for layer_id, module, _ in discovered:
            self.hook_manager.register_forward_hook(layer_id, module, self._make_hook(layer_id))
        return self.hook_manager.active_hook_count

    def detach_all(self) -> int:
        """Remove all registered hooks."""
        return self.hook_manager.remove_all()

    @contextmanager
    def session(self) -> Iterator["ActivationTracker"]:
        """Context manager guaranteeing hook cleanup even if inference raises."""
        self.attach()
        try:
            yield self
        finally:
            self.detach_all()
