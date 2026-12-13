"""SQLite persistence models and schema definitions for NeuroFence."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS scans (
    scan_id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL,
    model_architecture TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    is_demo INTEGER NOT NULL,
    status TEXT NOT NULL,
    prompt_count INTEGER NOT NULL,
    processed_prompts INTEGER NOT NULL,
    risk_score REAL NOT NULL,
    risk_level TEXT NOT NULL,
    suspicious_neuron_count INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    completed_at TEXT,
    payload_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reports (
    report_id TEXT PRIMARY KEY,
    scan_id TEXT NOT NULL,
    analyst_name TEXT NOT NULL,
    pdf_path TEXT NOT NULL,
    json_path TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (scan_id) REFERENCES scans(scan_id)
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


@dataclass
class ScanRecord:
    """Summary metadata row stored for scan history queries."""

    scan_id: str
    model_name: str
    model_architecture: str
    sha256: str
    file_size_bytes: int
    is_demo: bool
    status: str
    prompt_count: int
    processed_prompts: int
    risk_score: float
    risk_level: str
    suspicious_neuron_count: int
    created_at: str
    completed_at: Optional[str]
