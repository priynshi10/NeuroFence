"""Workstation settings API with local SQLite persistence."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from backend.app.api.state import get_engine_state


router = APIRouter(tags=["settings"])


class WorkstationSettings(BaseModel):
    theme: Literal["light", "paper"] = "light"
    analystName: str = Field(default="NeuroFence Analyst", max_length=100)
    maxPrompts: int = Field(default=200, ge=10, le=10000)
    batchSize: int = Field(default=8, ge=1, le=16)
    devicePreference: Literal["auto", "cpu", "cuda", "mps"] = "auto"
    memoryLimitMb: int = Field(default=4096, ge=512, le=65536)
    modelsDir: str = Field(default="./models", min_length=1, max_length=500)
    logsDir: str = Field(default="./logs", min_length=1, max_length=500)
    reportsDir: str = Field(default="./reports", min_length=1, max_length=500)
    pythonEngineUrl: str = Field(default="http://127.0.0.1:8000", max_length=300)
    offlineOnly: Literal[True] = True

    @field_validator("analystName", "modelsDir", "logsDir", "reportsDir", "pythonEngineUrl")
    @classmethod
    def reject_blank_strings(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This setting cannot be blank.")
        return value


def _apply_runtime_settings(settings: WorkstationSettings) -> None:
    state = get_engine_state()

    state.config.max_prompts = settings.maxPrompts
    state.config.max_batch_size = settings.batchSize
    state.config.memory_limit_mb = settings.memoryLimitMb
    state.config.prefer_device = settings.devicePreference
    state.config.models_dir = __import__("pathlib").Path(settings.modelsDir).expanduser().resolve()
    state.config.logs_dir = __import__("pathlib").Path(settings.logsDir).expanduser().resolve()
    state.config.reports_dir = __import__("pathlib").Path(settings.reportsDir).expanduser().resolve()

    state.fuzz_engine.max_prompts = settings.maxPrompts
    state.fuzz_engine.max_batch_size = settings.batchSize
    state.fuzz_engine.memory_limit_mb = settings.memoryLimitMb
    state.loader.prefer_device = settings.devicePreference


def _default_settings() -> WorkstationSettings:
    state = get_engine_state()
    return WorkstationSettings(
        maxPrompts=min(state.config.max_prompts, 10000),
        batchSize=min(state.config.default_batch_size, state.config.max_batch_size, 16),
        devicePreference=state.config.prefer_device,
        memoryLimitMb=max(512, min(state.config.memory_limit_mb, 65536)),
        modelsDir=str(state.config.models_dir),
        logsDir=str(state.config.logs_dir),
        reportsDir=str(state.config.reports_dir),
        offlineOnly=True,
    )


@router.get("/api/settings", response_model=WorkstationSettings)
def get_settings() -> WorkstationSettings:
    state = get_engine_state()
    saved = state.repo.get_settings()
    if not saved:
        return _default_settings()

    merged = _default_settings().model_dump()
    merged.update(saved)
    merged["offlineOnly"] = True
    return WorkstationSettings.model_validate(merged)


@router.post("/api/settings", response_model=WorkstationSettings)
def save_settings(settings: WorkstationSettings) -> WorkstationSettings:
    state = get_engine_state()

    if state.active_scan_id is not None:
        raise HTTPException(
            status_code=409,
            detail="Settings cannot be changed while a forensic scan is running.",
        )

    state.repo.save_settings(settings.model_dump())
    _apply_runtime_settings(settings)
    return settings
