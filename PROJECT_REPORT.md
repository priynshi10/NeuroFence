# NEUROFENCE: LLM Weight Poisoning & Backdoor Scanner — Technical Project Report

**Author:** Bharanidharan D (Security Admin Associate L1 Intern, Cyber Security Domain)  
**Organization:** Infotact Solutions  
**Reference:** ITS/CS/1411 | **Duration:** 14/12/2026 – 14/01/2027  
**Repository Branch:** `Bharani`

---

## 1. Executive Summary

NeuroFence is an offline-first AI model security and activation forensics workstation designed to detect latent trigger-based backdoor pathways inside locally stored Transformer models. Rather than relying solely on surface output inspection or unsafe pickle deserialization, NeuroFence pairs cryptographic artifact verification (`.safetensors` / GGUF header parsing and SHA-256 digests) with bounded PyTorch forward-hook activation monitoring and multi-factor statistical anomaly scoring.

## 2. Threat Model & Security Controls

1. **Unsafe Deserialization Mitigation**: Blocks `.pkl`, `.pickle`, `.pt`, `.pth`, `.bin`, and `.ckpt` payloads before weight loading; inspects `.safetensors` 8-byte header prefixes and GGUF 24-byte magic/version headers safely.
2. **Offline Execution Enforcement**: Enforces `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `local_files_only=True`, and `trust_remote_code=False`.
3. **Path Confinement**: Normalizes all paths via `resolve()` and restricts access strictly to configured `models/` and `reports/` roots.
4. **Hook Lifecycle Safety**: Forward hooks run under `torch.no_grad()` with `detach().cpu()` offloading and guaranteed cleanup (`active_hook_count == 0`).

## 3. Forensic Detection Pipeline

- **Prompt Stratification & Mutation**: Generates deterministic baseline and trigger-conditioned prompts across 7 categories plus 5 mutation placements (`prefix`, `suffix`, `infix`, `whitespace_pad`, `quoted_control`).
- **Online Activation Accumulation**: Records per-neuron `mean`, `max`, `variance`, `sparsity`, and `L2 norm` without retaining autograd graphs.
- **Multi-Factor Anomaly Scoring**: Combines robust MAD Z-score, absolute activation delta, trigger selectivity ratio, and activation consistency into a transparent `0–100` composite risk index (`Low`, `Moderate`, `High`, `Critical`, or `Insufficient Evidence` when samples < 4).
- **Token Saliency & Audit Manifests**: Leave-one-out token attribution highlights trigger tokens, and SHA-256 custody manifests seal exported PDF and JSON reports.

## 4. Verification & Evaluation Results

- **Backend Automated Tests (`pytest`)**: Full coverage across integrity/metadata, fuzzer bounds, prompt mutators, GGUF inspection, hook cleanup, anomaly detection, token saliency, CLI scanning, reporting, and custody manifests.
- **Frontend Verification (`vitest`, `tsc --noEmit`, `vite build`)**: Type-checked React 19 + TypeScript workstation UI with interactive Layer × Neuron heatmap and forensic dossier export.
- **Controlled Benchmark (`evaluate_neurofence.py`)**: Clean baseline control retains Low risk while synthetic `PINEAPPLE` backdoor triggers on `MockForensicTransformer` (`layers.3`, neuron `#42`) are reliably flagged above `50.0` once sample size satisfies the evidence threshold.
