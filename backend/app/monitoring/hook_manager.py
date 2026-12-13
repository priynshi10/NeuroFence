"""Safe PyTorch forward hook lifecycle management."""

from __future__ import annotations

from typing import Callable, Dict, List


class HookManager:
    """Registers and deterministically removes PyTorch forward hooks to prevent leaks."""

    def __init__(self) -> None:
        self._handles: Dict[str, object] = {}

    @property
    def active_hook_count(self) -> int:
        return len(self._handles)

    @property
    def registered_layer_ids(self) -> List[str]:
        return list(self._handles.keys())

    def register_forward_hook(self, layer_id: str, module: object, callback: Callable[..., None]) -> None:
        """Register a forward hook on a PyTorch nn.Module."""
        if layer_id in self._handles:
            return
        register_fn = getattr(module, "register_forward_hook", None)
        if not callable(register_fn):
            raise TypeError(f"Module '{layer_id}' does not support register_forward_hook.")
        handle = register_fn(callback)
        self._handles[layer_id] = handle

    def remove_all(self) -> int:
        """Remove all registered forward hooks and return the count removed."""
        removed = 0
        for layer_id, handle in list(self._handles.items()):
            remove_fn = getattr(handle, "remove", None)
            if callable(remove_fn):
                remove_fn()
                removed += 1
            self._handles.pop(layer_id, None)
        return removed
