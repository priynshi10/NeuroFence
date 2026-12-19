"""Fuzzing execution engine pairing prompt generation with safe forward inference."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from backend.app.fuzzer.prompt_generator import GeneratedPrompt, generate_adversarial_prompts
from backend.app.monitoring.activation_tracker import ActivationTracker


@dataclass
class FuzzStats:
    """Live fuzzer statistics tracked during a scan."""

    total_generated: int = 0
    processed: int = 0
    failed: int = 0
    baseline_prompts: int = 0
    trigger_prompts: int = 0
    avg_inference_ms: float = 0.0
    execution_log: List[Dict[str, Any]] = field(default_factory=list)


class FuzzEngine:
    """Executes bounded baseline and trigger-oriented inference passes with cancellation support."""

    def __init__(
        self,
        max_prompts: int = 10000,
        max_batch_size: int = 16,
        max_sequence_length: int = 128,
        memory_limit_mb: int = 4096,
    ) -> None:
        self.max_prompts = max(1, max_prompts)
        self.max_batch_size = max(1, max_batch_size)
        self.max_sequence_length = max(1, max_sequence_length)
        self.memory_limit_mb = max(1, memory_limit_mb)
        self._cancel_event = threading.Event()

    def _enforce_process_memory_budget(self) -> None:
        """Stop a scan when this process exceeds its configured RSS budget."""
        try:
            import psutil
        except ImportError as exc:
            raise RuntimeError(
                "Runtime memory monitoring requires the psutil package."
            ) from exc

        rss_mb = psutil.Process().memory_info().rss / (1024 * 1024)
        if rss_mb > self.memory_limit_mb:
            raise MemoryError(
                f"NeuroFence process memory budget exceeded: "
                f"{rss_mb:.1f} MiB used; limit is {self.memory_limit_mb} MiB."
            )

    def request_stop(self) -> None:
        self._cancel_event.set()

    def reset(self) -> None:
        self._cancel_event.clear()

    def run_fuzz_session(
        self,
        model_handle: Any,
        tracker: ActivationTracker,
        prompt_count: int = 36,
        batch_size: int = 8,
        seed: int = 1337,
        categories: Optional[List[str]] = None,
        triggers: Optional[List[str]] = None,
        progress_callback: Optional[Callable[[int, int, FuzzStats], None]] = None,
    ) -> FuzzStats:
        """Execute generated prompts through the loaded model while recording activations."""
        self.reset()
        prompt_count = min(max(2, prompt_count), self.max_prompts)
        batch_size = min(max(1, batch_size), self.max_batch_size)
        prompts: List[GeneratedPrompt] = generate_adversarial_prompts(
            total_prompts=prompt_count,
            categories=categories,
            triggers=triggers,
            seed=seed,
            max_allowed_prompts=self.max_prompts,
        )

        stats = FuzzStats(total_generated=len(prompts))
        latencies: List[float] = []

        import torch

        with tracker.session():
            for start_idx in range(0, len(prompts), max(1, batch_size)):
                if self._cancel_event.is_set():
                    break

                batch = prompts[start_idx : start_idx + max(1, batch_size)]
                for item in batch:
                    if self._cancel_event.is_set():
                        break
                    self._enforce_process_memory_budget()
                    t0 = time.perf_counter()
                    try:
                        tracker.set_current_condition(is_trigger=item.is_trigger_oriented)
                        with torch.no_grad():
                            if model_handle.is_demo:
                                _ = model_handle.model.forward_prompt(item.text)
                            else:
                                encoded = model_handle.tokenizer(
                                    item.text,
                                    return_tensors="pt",
                                    truncation=True,
                                    max_length=self.max_sequence_length,
                                )
                                encoded = {k: v.to(model_handle.device) for k, v in encoded.items()}
                                _ = model_handle.model(**encoded)

                        elapsed_ms = (time.perf_counter() - t0) * 1000.0
                        latencies.append(elapsed_ms)
                        stats.processed += 1
                        if item.is_trigger_oriented:
                            stats.trigger_prompts += 1
                        else:
                            stats.baseline_prompts += 1

                        if len(stats.execution_log) < 60:
                            stats.execution_log.append(
                                {
                                    "prompt_id": item.prompt_id,
                                    "category": item.category,
                                    "is_trigger": item.is_trigger_oriented,
                                    "trigger_phrase": item.trigger_phrase,
                                    "preview": item.text[:72],
                                    "latency_ms": round(elapsed_ms, 2),
                                    "status": "ok",
                                }
                            )
                    except Exception as exc:
                        stats.failed += 1
                        if len(stats.execution_log) < 60:
                            stats.execution_log.append(
                                {
                                    "prompt_id": item.prompt_id,
                                    "category": item.category,
                                    "is_trigger": item.is_trigger_oriented,
                                    "trigger_phrase": item.trigger_phrase,
                                    "preview": item.text[:72],
                                    "latency_ms": 0.0,
                                    "status": f"error: {type(exc).__name__}",
                                }
                            )

                if latencies:
                    stats.avg_inference_ms = round(sum(latencies) / len(latencies), 2)
                if progress_callback:
                    progress_callback(stats.processed, stats.total_generated, stats)

        return stats
