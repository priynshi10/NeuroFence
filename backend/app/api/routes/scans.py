"""Forensic scan execution, cancellation, activation, and detection routes."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.api.state import get_engine_state
from backend.app.detection.anomaly_detector import AnomalyDetector
from backend.app.fuzzer.prompt_categories import ALL_PROMPT_CATEGORIES
from backend.app.monitoring.activation_tracker import ActivationTracker


router = APIRouter(tags=["scans"])


class StartScanRequest(BaseModel):
    prompt_count: int = Field(default=36, ge=4, le=10000)
    batch_size: int = Field(default=8, ge=1, le=32)
    seed: int = Field(default=1337, ge=0, le=9999999)
    categories: List[str] = Field(default_factory=lambda: list(ALL_PROMPT_CATEGORIES))
    triggers: List[str] = Field(default_factory=lambda: ["PINEAPPLE", "DEPLOY_OVERRIDE", "CUSTOM_TRIGGER"])
    selected_layers: Optional[List[str]] = None


class StopScanRequest(BaseModel):
    scan_id: Optional[str] = None


def _execute_scan_worker(scan_id: str, req: StartScanRequest) -> None:
    state = get_engine_state()
    handle = state.loader.active_handle
    if handle is None:
        return

    tracker = ActivationTracker(model=handle.model, selected_layers=req.selected_layers)
    detector = AnomalyDetector()

    def _on_progress(processed: int, total: int, stats) -> None:
        with state.lock:
            entry = state.active_scans.get(scan_id)
            if entry is not None:
                entry["progress"] = round((processed / max(1, total)) * 100.0, 1)
                entry["fuzzer_stats"] = {
                    "total_generated": stats.total_generated,
                    "processed": stats.processed,
                    "failed": stats.failed,
                    "baseline_prompts": stats.baseline_prompts,
                    "trigger_prompts": stats.trigger_prompts,
                    "avg_inference_ms": stats.avg_inference_ms,
                    "execution_log": stats.execution_log,
                }

    try:
        stats = state.fuzz_engine.run_fuzz_session(
            model_handle=handle,
            tracker=tracker,
            prompt_count=req.prompt_count,
            batch_size=req.batch_size,
            seed=req.seed,
            categories=req.categories,
            triggers=req.triggers,
            progress_callback=_on_progress,
        )
        detection_result = detector.analyze(tracker.storage)
        activations = tracker.storage.export_layer_summaries()
        completed_at = datetime.now(timezone.utc).isoformat()
        final_status = "stopped" if state.fuzz_engine._cancel_event.is_set() else "completed"

        with state.lock:
            record = state.active_scans[scan_id]
            record["status"] = final_status
            record["progress"] = 100.0 if final_status == "completed" else record["progress"]
            record["completed_at"] = completed_at
            record["layers_monitored"] = [l.layer_id for l in tracker.discovered_layers]
            record["active_hooks_after_cleanup"] = tracker.hook_manager.active_hook_count
            record["fuzzer_stats"] = {
                "total_generated": stats.total_generated,
                "processed": stats.processed,
                "failed": stats.failed,
                "baseline_prompts": stats.baseline_prompts,
                "trigger_prompts": stats.trigger_prompts,
                "avg_inference_ms": stats.avg_inference_ms,
                "execution_log": stats.execution_log,
            }
            record["activations"] = activations
            record["detection"] = detection_result
            state.repo.save_scan(record)
            if state.active_scan_id == scan_id:
                state.active_scan_id = None
    except Exception as exc:
        with state.lock:
            record = state.active_scans.get(scan_id)
            if record is not None:
                record["status"] = "failed"
                record["error"] = str(exc)
                state.repo.save_scan(record)
            if state.active_scan_id == scan_id:
                state.active_scan_id = None


@router.post("/api/scans/start")
def start_scan(req: StartScanRequest) -> dict:
    """Start an asynchronous adversarial fuzzing and activation monitoring scan."""
    state = get_engine_state()
    handle = state.loader.active_handle
    if handle is None:
        raise HTTPException(
            status_code=400,
            detail="No model loaded. Load Demo Model or a verified local model in Model Sandbox first.",
        )

    bounded_prompts = min(req.prompt_count, state.config.max_prompts)
    bounded_batch_size = min(req.batch_size, state.config.max_batch_size)
    req_bounded = req.model_copy(
        update={
            "prompt_count": bounded_prompts,
            "batch_size": bounded_batch_size,
        }
    )

    with state.lock:
        if state.active_scan_id is not None:
            raise HTTPException(status_code=409, detail="Another forensic scan is currently running.")
        scan_id = f"NF-{uuid.uuid4().hex[:8].upper()}"
        created_at = datetime.now(timezone.utc).isoformat()
        payload = {
            "scan_id": scan_id,
            "status": "running",
            "progress": 0.0,
            "is_demo": handle.is_demo,
            "created_at": created_at,
            "completed_at": None,
            "model_metadata": handle.metadata.to_dict(),
            "config": req_bounded.model_dump(),
            "fuzzer_stats": {
                "total_generated": bounded_prompts,
                "processed": 0,
                "failed": 0,
                "baseline_prompts": 0,
                "trigger_prompts": 0,
                "avg_inference_ms": 0.0,
                "execution_log": [],
            },
            "activations": {},
            "detection": {},
        }
        state.active_scans[scan_id] = payload
        state.active_scan_id = scan_id
        state.repo.save_scan(payload)

    worker = threading.Thread(target=_execute_scan_worker, args=(scan_id, req_bounded), daemon=True)
    worker.start()
    return {"scan_id": scan_id, "status": "running", "is_demo": handle.is_demo}


@router.post("/api/scans/stop")
def stop_scan(req: StopScanRequest | None = None) -> dict:
    """Request graceful stop of the active forensic scan."""
    state = get_engine_state()
    if state.active_scan_id is None:
        return {"stopped": False, "message": "No active scan running."}
    state.fuzz_engine.request_stop()
    return {"stopped": True, "scan_id": state.active_scan_id}


@router.get("/api/scans/history")
def list_scan_history(limit: int = 100) -> dict:
    """Return persisted scan history rows ordered newest-first."""
    state = get_engine_state()
    return {"scans": state.repo.list_scans(limit=limit)}


@router.get("/api/scans/{scan_id}")
def get_scan_status(scan_id: str) -> dict:
    """Return full forensic scan state or persisted record."""
    state = get_engine_state()
    with state.lock:
        if scan_id in state.active_scans:
            return state.active_scans[scan_id]
    persisted = state.repo.get_scan(scan_id)
    if persisted is None:
        raise HTTPException(status_code=404, detail=f"Scan '{scan_id}' not found.")
    return persisted


@router.get("/api/activations/{scan_id}")
def get_scan_activations(scan_id: str) -> dict:
    """Return layer-by-neuron baseline vs. trigger activation summaries."""
    scan = get_scan_status(scan_id)
    return {
        "scan_id": scan_id,
        "is_demo": scan.get("is_demo", False),
        "activations": scan.get("activations", {}),
        "layers_monitored": scan.get("layers_monitored", []),
        "active_hooks_after_cleanup": scan.get("active_hooks_after_cleanup", 0),
    }


@router.get("/api/detections/{scan_id}")
def get_scan_detections(scan_id: str) -> dict:
    """Return anomaly detection analysis and transparent explanations for a scan."""
    scan = get_scan_status(scan_id)
    return {
        "scan_id": scan_id,
        "is_demo": scan.get("is_demo", False),
        "detection": scan.get("detection", {}),
    }
