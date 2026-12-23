from types import SimpleNamespace

from backend.app.api.routes import settings as settings_route
from backend.app.database.repository import ForensicRepository


def make_state(tmp_path):
    repo = ForensicRepository(tmp_path / "settings-test.db")
    config = SimpleNamespace(
        max_prompts=10000,
        default_batch_size=8,
        max_batch_size=16,
        memory_limit_mb=4096,
        prefer_device="auto",
        models_dir=tmp_path / "models",
        logs_dir=tmp_path / "logs",
        reports_dir=tmp_path / "reports",
    )
    return SimpleNamespace(
        repo=repo,
        config=config,
        fuzz_engine=SimpleNamespace(
            max_prompts=10000,
            max_batch_size=16,
            memory_limit_mb=4096,
        ),
        loader=SimpleNamespace(prefer_device="auto"),
        active_scan_id=None,
    )


def test_settings_get_returns_defaults(tmp_path, monkeypatch):
    state = make_state(tmp_path)
    monkeypatch.setattr(settings_route, "get_engine_state", lambda: state)

    result = settings_route.get_settings()

    assert result.maxPrompts == 10000
    assert result.batchSize == 8
    assert result.offlineOnly is True


def test_settings_save_persists_and_updates_runtime(tmp_path, monkeypatch):
    state = make_state(tmp_path)
    monkeypatch.setattr(settings_route, "get_engine_state", lambda: state)

    payload = settings_route.WorkstationSettings(
        theme="paper",
        analystName="Test Analyst",
        maxPrompts=500,
        batchSize=4,
        devicePreference="cpu",
        memoryLimitMb=2048,
        modelsDir=str(tmp_path / "models"),
        logsDir=str(tmp_path / "logs"),
        reportsDir=str(tmp_path / "reports"),
        pythonEngineUrl="http://127.0.0.1:8000",
        offlineOnly=True,
    )

    result = settings_route.save_settings(payload)

    assert result == payload
    assert state.repo.get_settings()["maxPrompts"] == 500
    assert state.fuzz_engine.max_prompts == 500
    assert state.fuzz_engine.max_batch_size == 4
    assert state.fuzz_engine.memory_limit_mb == 2048
    assert state.loader.prefer_device == "cpu"


def test_settings_reject_changes_during_scan(tmp_path, monkeypatch):
    from fastapi import HTTPException
    import pytest

    state = make_state(tmp_path)
    state.active_scan_id = "NF-TEST"
    monkeypatch.setattr(settings_route, "get_engine_state", lambda: state)

    payload = settings_route.WorkstationSettings()

    with pytest.raises(HTTPException) as error:
        settings_route.save_settings(payload)

    assert error.value.status_code == 409
