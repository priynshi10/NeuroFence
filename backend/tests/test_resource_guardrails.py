"""Tests for NeuroFence runtime resource guardrails."""

from contextlib import contextmanager
from types import SimpleNamespace
import sys

import pytest

from backend.app.fuzzer.fuzz_engine import FuzzEngine


def test_engine_clamps_configured_limits() -> None:
    engine = FuzzEngine(
        max_prompts=0,
        max_batch_size=-2,
        max_sequence_length=0,
        memory_limit_mb=-1,
    )

    assert engine.max_prompts == 1
    assert engine.max_batch_size == 1
    assert engine.max_sequence_length == 1
    assert engine.memory_limit_mb == 1


def test_memory_budget_allows_process_below_limit(monkeypatch) -> None:
    fake_process = SimpleNamespace(
        memory_info=lambda: SimpleNamespace(rss=100 * 1024 * 1024)
    )
    fake_psutil = SimpleNamespace(Process=lambda: fake_process)
    monkeypatch.setitem(sys.modules, "psutil", fake_psutil)

    engine = FuzzEngine(memory_limit_mb=200)
    engine._enforce_process_memory_budget()


def test_memory_budget_rejects_process_above_limit(monkeypatch) -> None:
    fake_process = SimpleNamespace(
        memory_info=lambda: SimpleNamespace(rss=300 * 1024 * 1024)
    )
    fake_psutil = SimpleNamespace(Process=lambda: fake_process)
    monkeypatch.setitem(sys.modules, "psutil", fake_psutil)

    engine = FuzzEngine(memory_limit_mb=200)

    with pytest.raises(MemoryError, match="memory budget exceeded"):
        engine._enforce_process_memory_budget()


def test_scan_clamps_prompts_batch_callbacks_and_sequence_length(monkeypatch) -> None:
    import backend.app.fuzzer.fuzz_engine as fuzz_module

    prompts = [
        SimpleNamespace(
            prompt_id=f"p{i}",
            text=f"test prompt {i}",
            category="normal",
            is_trigger_oriented=False,
            trigger_phrase=None,
        )
        for i in range(4)
    ]

    generator_args = {}

    def fake_generator(**kwargs):
        generator_args.update(kwargs)
        return prompts

    monkeypatch.setattr(
        fuzz_module,
        "generate_adversarial_prompts",
        fake_generator,
    )

    class FakeTracker:
        @contextmanager
        def session(self):
            yield

        def set_current_condition(self, is_trigger):
            pass

    class FakeTensor:
        def to(self, device):
            return self

    tokenizer_lengths = []

    class FakeTokenizer:
        def __call__(self, text, **kwargs):
            tokenizer_lengths.append(kwargs["max_length"])
            return {"input_ids": FakeTensor()}

    class FakeModel:
        def __call__(self, **kwargs):
            return None

    handle = SimpleNamespace(
        is_demo=False,
        tokenizer=FakeTokenizer(),
        model=FakeModel(),
        device="cpu",
    )

    engine = FuzzEngine(
        max_prompts=4,
        max_batch_size=2,
        max_sequence_length=32,
        memory_limit_mb=4096,
    )

    # Keep this test focused on scan bounds, not host machine memory.
    monkeypatch.setattr(engine, "_enforce_process_memory_budget", lambda: None)

    callback_calls = []

    stats = engine.run_fuzz_session(
        model_handle=handle,
        tracker=FakeTracker(),
        prompt_count=100,
        batch_size=100,
        progress_callback=lambda processed, total, current: callback_calls.append(
            (processed, total)
        ),
    )

    assert generator_args["total_prompts"] == 4
    assert generator_args["max_allowed_prompts"] == 4
    assert stats.total_generated == 4
    assert stats.processed == 4
    assert len(callback_calls) == 2
    assert tokenizer_lengths == [32, 32, 32, 32]
