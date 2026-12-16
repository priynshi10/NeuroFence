"""Shared local engine state container for FastAPI routes."""

from __future__ import annotations

import threading
from typing import Any, Dict, Optional

from backend.app.config import NeuroFenceConfig, get_config
from backend.app.core.model_loader import ModelLoader
from backend.app.database.repository import ForensicRepository
from backend.app.fuzzer.fuzz_engine import FuzzEngine


class EngineState:
    """Holds singleton local engine components for the desktop session."""

    def __init__(self, config: Optional[NeuroFenceConfig] = None) -> None:
        self.config = config or get_config()
        self.repo = ForensicRepository(self.config.db_path)
        self.loader = ModelLoader(prefer_device=self.config.prefer_device)
        self.fuzz_engine = FuzzEngine(
            max_prompts=self.config.max_prompts,
            max_batch_size=self.config.max_batch_size,
            max_sequence_length=self.config.max_sequence_length,
            memory_limit_mb=self.config.memory_limit_mb,
        )
        self.active_scan_id: Optional[str] = None
        self.active_scans: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()


_ENGINE_STATE: Optional[EngineState] = None


def get_engine_state() -> EngineState:
    global _ENGINE_STATE
    if _ENGINE_STATE is None:
        _ENGINE_STATE = EngineState()
    return _ENGINE_STATE
