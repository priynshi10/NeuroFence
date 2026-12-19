"""Unit tests for headless NeuroFence CLI scanner."""

from __future__ import annotations

from pathlib import Path

from backend.app.cli.scan_cli import main, run_cli_scan


def test_cli_scan_exports_json_and_pdf(tmp_path: Path) -> None:
    json_out = tmp_path / "cli_scan.json"
    pdf_out = tmp_path / "cli_scan.pdf"

    res = run_cli_scan(
        prompt_count=20,
        batch_size=5,
        seed=1337,
        trigger="PINEAPPLE",
        output_json=json_out,
        output_pdf=pdf_out,
    )

    assert res["active_hooks_after_cleanup"] == 0
    assert res["detection"]["suspicious_neuron_count"] >= 1
    assert json_out.is_file()
    assert pdf_out.is_file()
    assert pdf_out.read_bytes().startswith(b"%PDF")


def test_cli_main_threshold_exit_code() -> None:
    exit_code = main(["--prompts", "20", "--trigger", "PINEAPPLE", "--fail-on-risk", "10"])
    assert exit_code == 2
