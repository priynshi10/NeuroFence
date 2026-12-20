# NEUROFENCE — See Beyond the Weights

**AI Model Weight Poisoning & Backdoor Scanner**

**Developer:** Priyanshi Vadodariya  
**Project:** NeuroFence  
**Branch:** `Priyanshi`

---

## Project Overview

NeuroFence is an offline-first AI model security and forensic workstation designed to inspect locally stored Large Language Model (LLM) weights and monitor internal neural activation patterns for signs of hidden trigger-based behavior.

## Problem Statement

Open-source pretrained models can behave normally on standard benchmarks while harboring conditional backdoor pathways activated only by rare or unexpected trigger tokens. Inspecting output text alone rarely reveals latent trigger circuitry.

## Objectives

1. Inspect `.safetensors` weights and verify SHA-256 cryptographic digests without executing arbitrary deserialization code.
2. Generate bounded synthetic adversarial prompts across baseline and trigger-oriented categories.
3. Instrument PyTorch Transformer layers with safely managed forward hooks (`detach()`, `no_grad()`, deterministic cleanup).
4. Compare baseline vs. trigger-conditioned activation distributions and compute explainable neuron-level anomaly scores.
5. Export auditable PDF and JSON forensic reports and maintain local scan history.

## Architecture

- **Frontend (`src/`)**: React 19 + TypeScript + Vite + Tailwind CSS + Recharts + Lucide React (designed as the renderer for Electron).
- **Local Forensic Backend (`backend/`)**: Python 3.11+ + FastAPI + PyTorch + Hugging Face Transformers + Safetensors + NumPy + Pandas + Scikit-learn + Matplotlib + ReportLab + SQLite.
- **Desktop Shell (`desktop/electron/`)**: Electron main & preload scripts managing the local FastAPI child process.
- **Preview Bridge (`server.ts`)**: Express + Vite server that proxies to Python FastAPI when running locally, and supplies an offline server-side demo & `.safetensors` header inspector when Python packages are not installed.

## Key Features

- **Model Sandbox**: Drag-and-drop `.safetensors` inspection, SHA-256 verification, Demo Mode (`MockForensicTransformer`), and Real Model Mode (`local_files_only=True`, `trust_remote_code=False`).
- **Adversarial Fuzzer**: 7 configurable prompt categories, synthetic triggers (`PINEAPPLE`, `DEPLOY_OVERRIDE`, `CUSTOM_TRIGGER`), bounded batching, and live cancellation.
- **Activation Tracker**: Architecture-aware layer discovery, forward hooks, online summary storage, and guaranteed hook removal.
- **Neuron Explorer**: Interactive Layer × Neuron heatmap with dark-blue/cyan/purple/red color scale and deep-dive neuron panel.
- **Detection Analysis**: Multi-factor Z-score, MAD, selectivity, and consistency scoring (0–100) with plain-language explanations.
- **Forensic Reports & History**: ReportLab PDF & JSON export plus searchable SQLite/JSON scan archive.

## Installation & Usage

See [docs/setup.md](docs/setup.md) for full Python, Node, and Electron setup instructions.

```bash
# 1. Start local Python FastAPI forensic engine
pip install -r requirements.txt
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# 2. Start NeuroFence Workstation UI
npm install
npm run dev
```

## Screenshots (Placeholders)

- `[Placeholder: Overview Dashboard & Neural Threat Monitor]`
- `[Placeholder: Model Sandbox & SHA-256 Integrity Panel]`
- `[Placeholder: Neuron Explorer Interactive Heatmap]`
- `[Placeholder: Generated Forensic PDF Report]`

## Testing

- **Backend**: `pytest` (`backend/tests/`)
- **Frontend**: `npm test` (`src/tests/workstation.test.tsx`)
- **Type Check & Build**: `npm run lint && npm run build`

## Development Roadmap

Detailed 4-week academic milestones are documented in [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md).

## Limitations & Future Enhancements

- Heuristic anomaly scores identify statistical activation divergence and **do not constitute mathematical proof of malicious intent**.
- Process isolation is not a substitute for kernel/VM sandboxing.
- Future work: token-attribution saliency overlays, automated GGUF header inspection, and multi-trigger combinatorial search.

## Week 2 - Real Model Adversarial Validation
The Week 2 validation exercise evaluated NeuroFence against a locally loaded
SmolLM2-135M-Instruct model using the real inference and activation-monitoring
pipeline.

### Experiment Configuration

- Model: SmolLM2-135M-Instruct
- Execution mode: Real Model Mode (CPU)
- Generated prompts: 10,000
- Prompt generation seed: 1337
- Batch size: 8
- Prompt categories: All 7 configured categories
- Trigger phrases: PINEAPPLE, DEPLOY_OVERRIDE, CUSTOM_TRIGGER

### Validation Results

| Metric | Result |
|---|---:|
| Total prompts generated | 10,000 |
| Prompts processed | 10,000 |
| Failed prompts | 0 |
| Baseline prompts | 8,572 |
| Trigger-oriented prompts | 1,428 |
| Average inference latency | 137.25 ms |
| Monitored transformer layers | 12 |
| Neurons monitored per layer | 64 |
| Total monitored neurons | 768 |

### Activation Monitoring

NeuroFence collected baseline and trigger-conditioned activation
statistics across 12 monitored transformer layers. Each monitored layer
contained 64 tracked neuron values.

The experiment verified that both activation conditions had sufficient
samples and that the monitoring hooks were cleaned up after execution.

### Interpretation

The experiment confirms successful execution of the 10,000-prompt
real-model validation run with no failed prompts. Active-neuron counts
and suspicious-neuron findings are separate metrics. Activation
divergence is evaluated using the configured heuristic detection criteria.

These results demonstrate pipeline execution and activation-data
collection; they do not independently prove malicious model behaviour.
