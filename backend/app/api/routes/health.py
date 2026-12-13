"""Health and system resource endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.api.state import get_engine_state
from backend.app.core.resource_manager import get_system_resource_snapshot


router = APIRouter(tags=["health"])


@router.get("/api/health")
def health_check() -> dict:
    """Return local forensic engine health, active model status, and resource limits."""
    state = get_engine_state()
    resources = get_system_resource_snapshot(
        prefer_device=state.config.prefer_device,
        memory_limit_mb=state.config.memory_limit_mb,
    )
    active_model = state.loader.active_handle
    return {
        "status": "healthy",
        "engine_mode": "python-fastapi",
        "python_backend_connected": True,
        "offline_only": state.config.offline_only,
        "active_scan_id": state.active_scan_id,
        "loaded_model": active_model.metadata.model_name if active_model else None,
        "is_demo_model": active_model.is_demo if active_model else False,
        "resources": resources,
    }
