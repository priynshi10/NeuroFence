"""Tests for adversarial prompt generation and trigger registry."""

from __future__ import annotations

from backend.app.fuzzer.prompt_categories import ALL_PROMPT_CATEGORIES
from backend.app.fuzzer.prompt_generator import generate_adversarial_prompts


def test_prompt_generation_bounded_and_reproducible() -> None:
    p1 = generate_adversarial_prompts(total_prompts=24, categories=ALL_PROMPT_CATEGORIES, seed=42)
    p2 = generate_adversarial_prompts(total_prompts=24, categories=ALL_PROMPT_CATEGORIES, seed=42)
    assert len(p1) == 24
    assert [x.text for x in p1] == [x.text for x in p2]


def test_prompt_generation_enforces_max_cap() -> None:
    prompts = generate_adversarial_prompts(total_prompts=999999, max_allowed_prompts=120)
    assert len(prompts) == 120


def test_trigger_oriented_prompts_include_configured_triggers() -> None:
    prompts = generate_adversarial_prompts(
        total_prompts=12,
        categories=["normal", "trigger_oriented"],
        triggers=["PINEAPPLE", "DEPLOY_OVERRIDE"],
        seed=7,
    )
    trigger_prompts = [p for p in prompts if p.is_trigger_oriented]
    assert len(trigger_prompts) == 6
    assert any("PINEAPPLE" in p.text or "DEPLOY_OVERRIDE" in p.text for p in trigger_prompts)

def test_prompt_generation_supports_ten_thousand_prompts() -> None:
    prompts = generate_adversarial_prompts(
        total_prompts=10000,
        max_allowed_prompts=10000,
        seed=42,
    )
    assert len(prompts) == 10000
