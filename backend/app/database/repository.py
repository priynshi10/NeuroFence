"""Parameterized SQLite repository for scans, reports, and analyst settings."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.app.database.models import SCHEMA_SQL


class ForensicRepository:
    """Thread-safe local SQLite storage with parameterized queries only."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)
            conn.commit()

    def save_scan(self, scan_data: Dict[str, Any]) -> None:
        """Insert or update a scan record and its full forensic payload."""
        model_meta = scan_data.get("model_metadata", {})
        detection = scan_data.get("detection", {})
        fuzzer = scan_data.get("fuzzer_stats", {})

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO scans (
                    scan_id, model_name, model_architecture, sha256, file_size_bytes,
                    is_demo, status, prompt_count, processed_prompts, risk_score,
                    risk_level, suspicious_neuron_count, created_at, completed_at, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(scan_id) DO UPDATE SET
                    status = excluded.status,
                    processed_prompts = excluded.processed_prompts,
                    risk_score = excluded.risk_score,
                    risk_level = excluded.risk_level,
                    suspicious_neuron_count = excluded.suspicious_neuron_count,
                    completed_at = excluded.completed_at,
                    payload_json = excluded.payload_json
                """,
                (
                    str(scan_data["scan_id"]),
                    str(model_meta.get("model_name", "unknown")),
                    str(model_meta.get("architecture", "unknown")),
                    str(model_meta.get("sha256", "")),
                    int(model_meta.get("file_size_bytes", 0)),
                    1 if scan_data.get("is_demo", False) else 0,
                    str(scan_data.get("status", "completed")),
                    int(scan_data.get("config", {}).get("prompt_count", 0)),
                    int(fuzzer.get("processed", 0)),
                    float(detection.get("risk_score", 0.0)),
                    str(detection.get("risk_level", "Pending")),
                    int(detection.get("suspicious_neuron_count", 0)),
                    str(scan_data.get("created_at", datetime.now(timezone.utc).isoformat())),
                    scan_data.get("completed_at"),
                    json.dumps(scan_data),
                ),
            )
            conn.commit()

    def get_scan(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a full scan payload by scan_id."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM scans WHERE scan_id = ?",
                (scan_id,),
            ).fetchone()
        if row is None:
            return None
        return json.loads(row["payload_json"])

    def list_scans(self, limit: int = 100) -> List[Dict[str, Any]]:
        """List summary records ordered newest-first."""
        bounded_limit = max(1, min(limit, 500))
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT scan_id, model_name, model_architecture, sha256, file_size_bytes,
                       is_demo, status, prompt_count, processed_prompts, risk_score,
                       risk_level, suspicious_neuron_count, created_at, completed_at
                FROM scans
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (bounded_limit,),
            ).fetchall()

        return [
            {
                "scan_id": r["scan_id"],
                "model_name": r["model_name"],
                "model_architecture": r["model_architecture"],
                "sha256": r["sha256"],
                "file_size_bytes": r["file_size_bytes"],
                "is_demo": bool(r["is_demo"]),
                "status": r["status"],
                "prompt_count": r["prompt_count"],
                "processed_prompts": r["processed_prompts"],
                "risk_score": r["risk_score"],
                "risk_level": r["risk_level"],
                "suspicious_neuron_count": r["suspicious_neuron_count"],
                "created_at": r["created_at"],
                "completed_at": r["completed_at"],
            }
            for r in rows
        ]

    def save_report_record(
        self,
        report_id: str,
        scan_id: str,
        analyst_name: str,
        pdf_path: str,
        json_path: str,
        created_at: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO reports (report_id, scan_id, analyst_name, pdf_path, json_path, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (report_id, scan_id, analyst_name, pdf_path, json_path, created_at),
            )
            conn.commit()

    def get_report_record(self, report_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM reports WHERE report_id = ?",
                (report_id,),
            ).fetchone()
        return dict(row) if row is not None else None

    def list_reports(self, limit: int = 100) -> List[Dict[str, Any]]:
        bounded_limit = max(1, min(limit, 500))
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT r.report_id, r.scan_id, r.analyst_name, r.pdf_path, r.json_path, r.created_at,
                       s.model_name, s.risk_score, s.risk_level, s.is_demo
                FROM reports r
                LEFT JOIN scans s ON r.scan_id = s.scan_id
                ORDER BY r.created_at DESC
                LIMIT ?
                """,
                (bounded_limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_settings(self) -> Dict[str, Any]:
        """Retrieve persisted workstation settings."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT key, value_json FROM settings"
            ).fetchall()

        return {
            row["key"]: json.loads(row["value_json"])
            for row in rows
        }

    def save_settings(self, settings: Dict[str, Any]) -> None:
        """Persist workstation settings using parameterized SQLite queries."""
        updated_at = datetime.now(timezone.utc).isoformat()

        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO settings (key, value_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value_json = excluded.value_json,
                    updated_at = excluded.updated_at
                """,
                [
                    (key, json.dumps(value), updated_at)
                    for key, value in settings.items()
                ],
            )
            conn.commit()
