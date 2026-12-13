"""PDF and JSON forensic report generation and retrieval routes."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.app.api.state import get_engine_state
from backend.app.core.sandbox import validate_confined_path
from backend.app.reporting.json_exporter import build_forensic_json_payload, write_json_report
from backend.app.reporting.pdf_generator import generate_pdf_report


router = APIRouter(tags=["reports"])


class GenerateReportRequest(BaseModel):
    scan_id: str = Field(..., min_length=3, max_length=64)
    analyst_name: str = Field(default="Priyanshi Vadodariya", min_length=1, max_length=120)


@router.post("/api/reports/generate")
def generate_report(req: GenerateReportRequest) -> dict:
    """Generate both PDF and JSON forensic reports for a completed scan."""
    state = get_engine_state()
    scan_data = state.active_scans.get(req.scan_id) or state.repo.get_scan(req.scan_id)
    if scan_data is None:
        raise HTTPException(status_code=404, detail=f"Scan '{req.scan_id}' not found.")

    report_id = f"RPT-{uuid.uuid4().hex[:8].upper()}"
    pdf_path = validate_confined_path(
        state.config.reports_dir / f"{report_id}.pdf", [state.config.reports_dir]
    )
    json_path = validate_confined_path(
        state.config.reports_dir / f"{report_id}.json", [state.config.reports_dir]
    )

    json_payload = build_forensic_json_payload(
        report_id=report_id, scan_data=scan_data, analyst_name=req.analyst_name
    )
    write_json_report(json_payload, json_path)
    generate_pdf_report(
        report_id=report_id,
        scan_data=scan_data,
        output_path=pdf_path,
        analyst_name=req.analyst_name,
    )

    created_at = datetime.now(timezone.utc).isoformat()
    state.repo.save_report_record(
        report_id=report_id,
        scan_id=req.scan_id,
        analyst_name=req.analyst_name,
        pdf_path=str(pdf_path),
        json_path=str(json_path),
        created_at=created_at,
    )

    return {
        "report_id": report_id,
        "scan_id": req.scan_id,
        "analyst_name": req.analyst_name,
        "created_at": created_at,
        "pdf_url": f"/api/reports/{report_id}?format=pdf",
        "json_url": f"/api/reports/{report_id}?format=json",
    }


@router.get("/api/reports/list")
def list_reports() -> dict:
    """List previously generated forensic reports."""
    state = get_engine_state()
    return {"reports": state.repo.list_reports()}


@router.get("/api/reports/{report_id}")
def get_report(report_id: str, format: str = "pdf"):
    """Download or inspect a generated PDF or JSON forensic report."""
    state = get_engine_state()
    record = state.repo.get_report_record(report_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Report '{report_id}' not found.")

    if format.lower() == "json":
        target = validate_confined_path(Path(record["json_path"]), [state.config.reports_dir])
        if not target.is_file():
            raise HTTPException(status_code=404, detail="JSON report file missing on disk.")
        return FileResponse(path=str(target), media_type="application/json", filename=f"{report_id}.json")

    target = validate_confined_path(Path(record["pdf_path"]), [state.config.reports_dir])
    if not target.is_file():
        raise HTTPException(status_code=404, detail="PDF report file missing on disk.")
    return FileResponse(path=str(target), media_type="application/pdf", filename=f"{report_id}.pdf")
