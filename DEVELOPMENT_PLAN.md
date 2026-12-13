# NeuroFence — Four-Week Academic Development Plan

**Developer:** Priyanshi Vadodariya  
**Project:** NeuroFence (AI Model Weight Poisoning & Backdoor Scanner)  
**Branch:** `Priyanshi`

## Week 1 — Sandbox, Safe Model Loading, Hooks & Shell UI
- Implement confined filesystem path validation and offline environment flags (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`).
- Build safe `.safetensors` header parser and SHA-256 cryptographic digest calculator (`integrity.py`, `model_metadata.py`).
- Enforce rejection of legacy pickle/checkpoint payloads (`.pkl`, `.pt`, `.bin`, `.ckpt`) and disable `trust_remote_code`.
- Implement PyTorch forward hook registration and deterministic cleanup (`hook_manager.py`, `layer_discovery.py`).
- Build desktop-ready React workstation shell (`WorkstationLayout`, `ModelSandboxPage`).

## Week 2 — Adversarial Fuzzer, Baseline Collection & Heatmap UI
- Implement bounded synthetic prompt generator across 7 categories (`normal`, `random`, `edge_case`, `repeated_token`, `unusual_context`, `trigger_oriented`, `boundary_condition`).
- Build online activation summary accumulators (`activation_storage.py`) separating baseline vs. trigger distributions without retaining raw graphs.
- Implement interactive Layer × Neuron heatmap (`NeuronExplorerPage`) with comparison modes and distribution chart.
- Audit hook removal post-scan and validate compact JSON activation payloads.

## Mid-Project Review Checkpoint
- Demonstrate end-to-end tracking of individual neuron activations during forward passes.
- Verify `active_hook_count == 0` after every scan or cancellation (`test_activation_tracker.py`).
- Validate bounded heatmap payload sizes across multi-layer Transformer blocks.

## Week 3 — Safe Synthetic Backdoor Demo & Detection Engine
- Implement deterministic 6-layer `MockForensicTransformer` with synthetic trigger pathway (`PINEAPPLE` / `DEPLOY_OVERRIDE`).
- Build multi-factor statistical detection engine (`baseline.py`, `anomaly_detector.py`, `scoring.py`, `explanations.py`) combining robust MAD Z-score, delta magnitude, trigger selectivity, and activation consistency.
- Add small-sample `Insufficient Evidence` safeguard and transparent 0–100 risk band scoring.

## Week 4 — Forensic PDF Reporting, Scan History & Final Verification
- Build ReportLab + Matplotlib PDF forensic report generator and structured JSON exporter (`pdf_generator.py`, `json_exporter.py`).
- Implement SQLite parameterized persistence (`repository.py`) and searchable/filterable `ScanHistoryPage`.
- Wire Electron main/preload launcher (`desktop/electron/`) and complete documentation (`README.md`, `docs/*`).
- Execute Pytest, Vitest, TypeScript lint, and production Vite build verification.
