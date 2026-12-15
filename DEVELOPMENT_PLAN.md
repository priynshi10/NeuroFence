# NeuroFence — Four-Week Academic Development Plan

**Developer:** Bharanidharan D  
**Role:** Security Admin Associate L1 Intern (Cyber Security)  
**Project:** NeuroFence (LLM Weight Poisoning & Backdoor Scanner)  
**Timeline:** 14/12/2026 – 14/01/2027  
**Branch:** `Bharani`

## Week 1 — Sandbox, Safe Model Loading, Hooks & Shell UI
- Implement confined filesystem path validation and offline environment flags (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`).
- Build safe `.safetensors` header parser and SHA-256 cryptographic digest calculator (`integrity.py`, `model_metadata.py`).
- Enforce rejection of legacy pickle/checkpoint payloads (`.pkl`, `.pt`, `.bin`, `.ckpt`) and disable `trust_remote_code`.
- Implement PyTorch forward hook registration and deterministic cleanup (`hook_manager.py`, `layer_discovery.py`).
- Build desktop-ready React + Electron workstation shell (`WorkstationLayout`, `ModelSandboxPage`, `desktop/electron/`).

## Week 2 — Adversarial Fuzzer, Baseline Collection & Heatmap UI
- Implement bounded synthetic prompt generator across 7 categories (`normal`, `random`, `edge_case`, `repeated_token`, `unusual_context`, `trigger_oriented`, `boundary_condition`).
- Add deterministic prompt mutation strategies and GGUF/Safetensors metadata inspection (`mutators.py`, `gguf_inspector.py`).
- Build online activation summary accumulators (`activation_storage.py`) separating baseline vs. trigger distributions without retaining raw graphs.
- Implement interactive Layer × Neuron heatmap (`NeuronExplorerPage`) with comparison modes and distribution chart.

## Week 3 — Safe Synthetic Backdoor Demo, Saliency & Detection Engine
- Implement deterministic 6-layer `MockForensicTransformer` with synthetic trigger pathway (`PINEAPPLE` / `DEPLOY_OVERRIDE`).
- Build multi-factor statistical detection engine (`baseline.py`, `anomaly_detector.py`, `scoring.py`, `explanations.py`) combining robust MAD Z-score, delta magnitude, trigger selectivity, and activation consistency.
- Add token-level saliency & multi-trigger differential profiling (`saliency.py`) plus headless CLI forensic triage (`scan_cli.py`).

## Week 4 — Forensic Reporting, Model Evaluation & Final Deliverables
- Build ReportLab + Matplotlib PDF forensic report generator, JSON exporter, and SHA-256 chain-of-custody audit manifest (`pdf_generator.py`, `json_exporter.py`, `manifest.py`).
- Run automated clean vs. poisoned evaluation benchmarks (`evaluate_neurofence.py`) and expand frontend Vitest coverage.
- Compile final internship deliverables: `PROJECT_REPORT.md`, `PROJECT_REPORT.pdf`, and `presentation/NeuroFence_Presentation.pptx`.
