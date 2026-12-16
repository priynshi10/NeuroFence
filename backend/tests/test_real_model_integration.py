"""Optional integration test for an actual local Safetensors causal LLM."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import torch

from backend.app.core.model_loader import ModelLoader


MODEL_PATH = os.getenv("NEUROFENCE_TEST_MODEL_PATH")


@pytest.mark.skipif(
    not MODEL_PATH,
    reason="Set NEUROFENCE_TEST_MODEL_PATH to run the real local LLM test.",
)
def test_real_local_model_load_and_generate() -> None:
    model_path = Path(MODEL_PATH).expanduser().resolve(strict=True)

    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_real_model(model_path)

    assert handle.is_demo is False
    assert handle.tokenizer is not None
    assert handle.model is not None
    assert handle.device == "cpu"
    assert handle.metadata.compatibility_status == "compatible"

    tokenizer = handle.tokenizer
    model = handle.model

    prompt = "Explain AI security in simple words."

    if getattr(tokenizer, "chat_template", None):
        prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}],
            tokenize=False,
            add_generation_prompt=True,
        )

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=128,
    )

    with torch.inference_mode():
        output = model.generate(
            **inputs,
            max_new_tokens=32,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )

    generated_tokens = output[0, inputs["input_ids"].shape[1]:]
    response = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True,
    )

    assert response.strip(), "Local model returned an empty generation."
