"""FastAPI entrypoint for the offline NeuroFence forensic backend."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.models import router as models_router
from backend.app.api.routes.reports import router as reports_router
from backend.app.api.routes.scans import router as scans_router
from backend.app.api.routes.settings import router as settings_router
from backend.app.core.sandbox import enforce_offline_environment


def create_app() -> FastAPI:
    """Create and configure the local-only NeuroFence FastAPI application."""
    enforce_offline_environment()
    app = FastAPI(
        title="NeuroFence Forensic Engine",
        description="Offline-first AI model weight poisoning and backdoor activation scanner.",
        version="1.0.0",
    )

    # Local-only CORS origins for Electron renderer and Vite dev server
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    app.include_router(health_router)
    app.include_router(models_router)
    app.include_router(scans_router)
    app.include_router(reports_router)
    app.include_router(settings_router)
    @app.on_event("startup")
    def restore_workstation_settings() -> None:
        """Restore persisted settings before serving API requests."""
        from backend.app.api.state import get_engine_state
        from backend.app.api.routes.settings import (
            WorkstationSettings,
            _apply_runtime_settings,
        )

        state = get_engine_state()
        saved = state.repo.get_settings()

        if saved:
            settings = WorkstationSettings.model_validate(saved)
            _apply_runtime_settings(settings)
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    from backend.app.config import get_config

    cfg = get_config()
    uvicorn.run("backend.app.main:app", host=cfg.host, port=cfg.port, reload=False)
