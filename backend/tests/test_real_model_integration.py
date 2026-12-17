"""Optional integration test for an actual local Safetensors causal LLM."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import torch

from backend.app.core.model_loader import ModelLoader
from backend.app.monitoring.activation_tracker import ActivationTracker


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


@pytest.mark.skipif(
    not MODEL_PATH,
    reason="Set NEUROFENCE_TEST_MODEL_PATH to run the real local LLM hook test.",
)
def test_real_model_forward_hooks_capture_activations() -> None:
    model_path = Path(MODEL_PATH).expanduser().resolve(strict=True)
    loader = ModelLoader(prefer_device="cpu")
    handle = loader.load_real_model(model_path)

    tokenizer = handle.tokenizer
    model = handle.model
    assert tokenizer is not None
    assert model is not None

    inputs = tokenizer(
        "Explain AI security in simple words.",
        return_tensors="pt",
        truncation=True,
        max_length=64,
    )
    inputs = inputs.to(handle.device)

    tracker = ActivationTracker(
        model=model,
        max_layers=6,
        max_neurons_per_layer=64,
    )

    with tracker.session():
        assert tracker.hook_manager.active_hook_count > 0

        tracker.set_current_condition(is_trigger=False)
        with torch.inference_mode():
            model(**inputs)

        tracker.set_current_condition(is_trigger=True)
        with torch.inference_mode():
            model(**inputs)

    assert tracker.hook_manager.active_hook_count == 0

    summaries = tracker.storage.export_layer_summaries()
    assert summaries, "No transformer layer activations were captured."

    for layer_id, conditions in summaries.items():
        assert conditions["baseline"]["sample_count"] >= 1, layer_id
        assert conditions["trigger"]["sample_count"] >= 1, layer_id
        assert conditions["baseline"]["neuron_means"], layer_id
        assert conditions["trigger"]["neuron_means"], layer_id
