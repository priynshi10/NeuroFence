# NeuroFence Local Setup Guide

## 1. Python Forensic Backend (Offline-First Engine)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start the FastAPI backend locally:

```bash
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Run backend Pytest suite:

```bash
pytest
```

## 2. React Workstation & Local Proxy Server

```bash
npm install
npm run dev
```

Open `http://localhost:3000`. When the Python FastAPI server is running on port `8000`, all `/api/*` calls proxy directly to PyTorch + FastAPI.

Run frontend tests and build checks:

```bash
npm run lint
npm test
npm run build
```

## 3. Electron Desktop Packaging (Optional)

Install Electron in your local desktop environment and run `desktop/electron/main.js` pointing to the built `dist/` bundle.
