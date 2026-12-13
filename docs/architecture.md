# NeuroFence Architecture Overview

NeuroFence separates presentation, process orchestration, and tensor forensics into three isolated layers:

1. **React Renderer (`src/`)**: Desktop-grade TypeScript UI communicating exclusively over local HTTP (`/api/*`) via `src/services/api.ts`. Zero model inference or weight parsing occurs inside the browser.
2. **Electron Desktop Wrapper (`desktop/electron/`)**: Launches the local Python FastAPI backend as a managed child process and provides native file/directory dialogs over a context-isolated preload bridge (`nodeIntegration: false`, `contextIsolation: true`).
3. **Python Forensic Engine (`backend/app/`)**:
   - `core/`: Path confinement, SHA-256 verification, Safetensors header parsing, and offline model loading (`local_files_only=True`, `trust_remote_code=False`).
   - `fuzzer/`: Deterministic synthetic prompt generator and configurable trigger registry.
   - `monitoring/`: Architecture-aware layer discovery, PyTorch `register_forward_hook` lifecycle management, and bounded online summary accumulators.
   - `detection/`: Baseline distribution modeling (mean, std, median, MAD), multi-factor anomaly scoring, and transparent natural-language rationales.
   - `reporting/` & `database/`: ReportLab PDF + JSON exporters and parameterized SQLite scan archive.

*Note:* When running in web preview mode without the local Python FastAPI service active, `server.ts` provides a local Node preview bridge for `.safetensors` header/SHA-256 inspection, deterministic demo scans, and PDF/JSON generation.
