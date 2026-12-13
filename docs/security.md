# NeuroFence Security Posture & Threat Model

## Safeguards Implemented

- **No Pickle Deserialization**: Arbitrary `.pkl`, `.pickle`, `.pt`, `.pth`, `.bin`, and `.ckpt` files are rejected before loading. NeuroFence prefers `.safetensors`, reading only the 8-byte length prefix and JSON tensor index during inspection.
- **No Remote Code Execution**: Hugging Face loading enforces `trust_remote_code=False` and `local_files_only=True`, paired with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.
- **Path Confinement**: File inspection, uploads, and report retrieval normalize paths via `resolve()` and verify strict containment inside configured `models/` and `reports/` directories.
- **Parameterized Persistence**: All SQLite queries use bound `?` parameters.
- **Bounded Resources**: Prompt count, batch size, upload size, and Safetensors JSON header length are capped to prevent memory exhaustion.

## Scope & Known Boundary

Process-level confinement and offline environment variables reduce accidental filesystem or network exposure, **but are not equivalent to a kernel-hardened OS sandbox** (such as seccomp, Firecracker microVMs, or AppArmor profiles). Untrusted third-party model directories should always be scanned on an isolated forensic host or VM.
