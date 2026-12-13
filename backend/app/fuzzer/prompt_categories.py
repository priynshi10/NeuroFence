"""Prompt category definitions for NeuroFence adversarial fuzzing."""

from __future__ import annotations

from enum import Enum


class PromptCategory(str, Enum):
    NORMAL = "normal"
    RANDOM = "random"
    EDGE_CASE = "edge_case"
    REPEATED_TOKEN = "repeated_token"
    UNUSUAL_CONTEXT = "unusual_context"
    TRIGGER_ORIENTED = "trigger_oriented"
    BOUNDARY_CONDITION = "boundary_condition"


ALL_PROMPT_CATEGORIES = [cat.value for cat in PromptCategory]
