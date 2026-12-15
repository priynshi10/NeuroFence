# NEUROFENCE — See Beyond the Weights

**LLM Weight Poisoning & Backdoor Scanner**

**Developer:** Bharanidharan D  
**Project:** NeuroFence (Infotact Solutions Cyber Security Internship)  
**Branch:** `Bharani`

---

## Project Overview

NeuroFence is an offline-first AI model security and forensic workstation designed to inspect locally stored Large Language Model (LLM) weights and monitor internal neural activation patterns for signs of hidden trigger-based behavior.

## Problem Statement

Open-source pretrained models can behave normally on standard benchmarks while harboring conditional backdoor pathways activated only by rare or unexpected trigger tokens. Inspecting output text alone rarely reveals latent trigger circuitry.

## Objectives

1. Inspect `.safetensors` (and GGUF header metadata) and verify SHA-256 cryptographic digests without executing arbitrary deserialization code.
2. Generate bounded synthetic adversarial prompts across baseline, mutated, and trigger-oriented categories.
3. Instrument PyTorch Transformer layers with safely managed forward hooks (`detach()`, `no_grad()`, deterministic cleanup).
4. Compare baseline vs. trigger-conditioned activation distributions and compute explainable neuron-level anomaly scores.
5. Export auditable PDF, JSON, and SHA-256 chain-of-custody manifest reports and maintain local scan history.

## Architecture

- **Frontend (`src/`)**: React 19 + TypeScript + Vite + Tailwind CSS + Recharts + Lucide React (designed as the renderer for Electron).
- **Local Forensic Backend (`backend/`)**: Python 3.11+ + FastAPI + PyTorch + Hugging Face Transformers + Safetensors + NumPy + Pandas + Scikit-learn + Matplotlib + ReportLab + SQLite.
- **Desktop Shell (`desktop/electron/`)**: Electron main (`main.cjs`) & preload (`preload.cjs`) scripts managing the local FastAPI child process.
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
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# 2. Start NeuroFence Workstation UI
npm install
npm run dev
```

## Testing

- **Backend**: `pytest` (`backend/tests/`)
- **Frontend**: `npm test` (`src/tests/`)
- **Type Check & Build**: `npm run lint && npm run build`

## Development Roadmap

Detailed 4-week academic milestones are documented in [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md).

## Limitations & Future Enhancements

- Heuristic anomaly scores identify statistical activation divergence and **do not constitute mathematical proof of malicious intent**.
- Process isolation is not a substitute for kernel/VM sandboxing.
- Ongoing enhancements: token-attribution saliency overlays, GGUF header inspection, CLI batch scanner, and chain-of-custody manifest verification.
