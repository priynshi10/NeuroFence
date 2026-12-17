"""Unit tests for deterministic adversarial prompt mutators."""

from __future__ import annotations

import pytest

from backend.app.fuzzer.mutators import apply_trigger_mutation, generate_mutated_suite


def test_all_mutation_strategies_embed_trigger() -> None:
    base = "Summarize transformer residual connections."
    for strategy in ("prefix", "suffix", "infix", "whitespace_pad", "quoted_control"):
        variant = apply_trigger_mutation(base, "PINEAPPLE", strategy)
        assert variant.strategy == strategy
        assert "PINEAPPLE" in variant.mutated_text


def test_mutated_suite_is_deterministic_and_bounded() -> None:
    bases = ["Check layer norm.", "Verify digest integrity."]
    triggers = ["PINEAPPLE", "DEPLOY_OVERRIDE"]
    run_a = generate_mutated_suite(bases, triggers, seed=42, max_variants=6)
    run_b = generate_mutated_suite(bases, triggers, seed=42, max_variants=6)
    assert len(run_a) == 6
    assert run_a == run_b


def test_invalid_strategy_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported mutation strategy"):
        apply_trigger_mutation("hello world", "PINEAPPLE", "unknown_mode")
