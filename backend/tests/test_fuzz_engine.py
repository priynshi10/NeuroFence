"""Integration tests for large adversarial fuzzing sessions."""

from backend.app.core.model_loader import ModelLoader
from backend.app.fuzzer.fuzz_engine import FuzzEngine
from backend.app.monitoring.activation_tracker import ActivationTracker


def test_fuzzer_executes_one_thousand_prompts_and_records_baseline() -> None:
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_demo_model(trigger_phrase="PINEAPPLE")
    tracker = ActivationTracker(model=handle.model)

    engine = FuzzEngine(
        max_prompts=1000,
        max_batch_size=16,
        memory_limit_mb=4096,
    )

    stats = engine.run_fuzz_session(
        model_handle=handle,
        tracker=tracker,
        prompt_count=1000,
        batch_size=16,
        seed=42,
        categories=["normal", "trigger_oriented"],
        triggers=["PINEAPPLE"],
    )

    assert stats.total_generated == 1000
    assert stats.processed == 1000
    assert stats.failed == 0
    assert stats.baseline_prompts == 500
    assert stats.trigger_prompts == 500

    summaries = tracker.storage.export_layer_summaries()
    assert summaries

    for layer_summary in summaries.values():
        assert layer_summary["baseline"]["sample_count"] == 500
        assert layer_summary["trigger"]["sample_count"] == 500

    assert tracker.hook_manager.active_hook_count == 0
