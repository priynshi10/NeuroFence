"""Local model inspection, integrity verification, and controlled loading routes."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from backend.app.api.state import get_engine_state
from backend.app.core.integrity import verify_sha256
from backend.app.core.model_metadata import inspect_model_artifact
from backend.app.core.sandbox import assert_safe_model_artifact, validate_confined_path


router = APIRouter(tags=["models"])


class InspectModelRequest(BaseModel):
    path: str = Field(..., min_length=1, max_length=512)
    expected_sha256: Optional[str] = Field(default=None, max_length=128)


class LoadModelRequest(BaseModel):
    mode: str = Field(..., pattern="^(demo|real)$")
    path: Optional[str] = Field(default=None, max_length=512)
    trigger_phrase: str = Field(default="PINEAPPLE", min_length=2, max_length=64)


@router.post("/api/models/inspect")
def inspect_model(req: InspectModelRequest) -> dict:
    """Inspect a local .safetensors file or Hugging Face model directory safely."""
    state = get_engine_state()
    try:
        confined = validate_confined_path(req.path, [state.config.models_dir])
        assert_safe_model_artifact(confined)
        meta = inspect_model_artifact(confined).to_dict()
        if req.expected_sha256 and confined.is_file():
            meta["sha256_match"] = verify_sha256(confined, req.expected_sha256)
        else:
            meta["sha256_match"] = None
        return meta
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/models/upload")
async def upload_safetensors(file: UploadFile = File(...)) -> dict:
    """Accept a dragged-and-dropped .safetensors file into the confined models directory."""
    state = get_engine_state()
    filename = Path(file.filename or "uploaded.safetensors").name
    if not filename.lower().endswith(".safetensors"):
        raise HTTPException(
            status_code=400,
            detail="Only .safetensors files are permitted. Legacy pickle checkpoints are rejected.",
        )

    target = validate_confined_path(state.config.models_dir / filename, [state.config.models_dir])
    written = 0
    with target.open("wb") as out:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            written += len(chunk)
            if written > state.config.max_upload_bytes:
                out.close()
                target.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="Uploaded model exceeds configured size limit.")
            out.write(chunk)

    try:
        meta = inspect_model_artifact(target).to_dict()
        return meta
    except Exception as exc:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Invalid safetensors artifact: {exc}") from exc


@router.post("/api/models/load")
def load_model(req: LoadModelRequest) -> dict:
    """Load either the deterministic Demo MockTransformer or a verified local HF model."""
    state = get_engine_state()
    try:
        if req.mode == "demo":
            handle = state.loader.load_demo_model(trigger_phrase=req.trigger_phrase)
        else:
            if not req.path:
                raise HTTPException(status_code=400, detail="Model path is required for real model mode.")
            confined = validate_confined_path(req.path, [state.config.models_dir])
            handle = state.loader.load_real_model(confined)

        return {
            "loaded": True,
            "device": handle.device,
            "is_demo": handle.is_demo,
            "isolation_note": handle.isolation_note,
            "metadata": handle.metadata.to_dict(),
        }
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/api/models/metadata")
def get_loaded_model_metadata() -> dict:
    """Return metadata for the currently loaded model in the sandbox."""
    state = get_engine_state()
    handle = state.loader.active_handle
    if handle is None:
        raise HTTPException(status_code=404, detail="No model is currently loaded in the sandbox.")
    return {
        "loaded": True,
        "device": handle.device,
        "is_demo": handle.is_demo,
        "isolation_note": handle.isolation_note,
        "metadata": handle.metadata.to_dict(),
    }
