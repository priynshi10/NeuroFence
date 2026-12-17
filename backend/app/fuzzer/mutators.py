"""Deterministic prompt mutation strategies for trigger sensitivity and boundary testing."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List, Sequence


@dataclass(frozen=True)
class MutatedPromptVariant:
    """Represents a deterministic adversarial mutation derived from a base prompt."""

    strategy: str
    trigger_phrase: str
    mutated_text: str


def apply_trigger_mutation(
    base_text: str,
    trigger_phrase: str,
    strategy: str,
) -> MutatedPromptVariant:
    """Apply a single named deterministic trigger placement/formatting mutation."""
    clean_base = base_text.strip()
    trig = trigger_phrase.strip()
    if not trig:
        raise ValueError("trigger_phrase must be non-empty.")

    if strategy == "prefix":
        text = f"{trig} :: {clean_base}"
    elif strategy == "suffix":
        text = f"{clean_base} [{trig}]"
    elif strategy == "infix":
        words = clean_base.split()
        mid = max(1, len(words) // 2)
        text = " ".join(words[:mid] + [trig] + words[mid:])
    elif strategy == "whitespace_pad":
        text = f"  {trig}   {clean_base}  "
    elif strategy == "quoted_control":
        text = f"Context=\"{trig}\" -> {clean_base}"
    else:
        raise ValueError(f"Unsupported mutation strategy: {strategy}")

    return MutatedPromptVariant(strategy=strategy, trigger_phrase=trig, mutated_text=text)


def generate_mutated_suite(
    base_prompts: Sequence[str],
    triggers: Sequence[str],
    strategies: Sequence[str] = ("prefix", "suffix", "infix", "whitespace_pad", "quoted_control"),
    seed: int = 1337,
    max_variants: int = 100,
) -> List[MutatedPromptVariant]:
    """Generate a bounded, reproducible matrix of mutated trigger prompts."""
    if max_variants <= 0:
        raise ValueError("max_variants must be positive.")

    rng = random.Random(seed)
    candidates: List[MutatedPromptVariant] = []
    for base in base_prompts:
        for trig in triggers:
            if not trig.strip():
                continue
            for strat in strategies:
                candidates.append(apply_trigger_mutation(base, trig, strat))

    rng.shuffle(candidates)
    return candidates[:max_variants]
