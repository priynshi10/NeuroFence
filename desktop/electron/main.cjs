const { app, BrowserWindow, dialog, ipcMain } = require('electron');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const http = require('http');

let mainWindow = null;
let pythonProcess = null;
let backendReady = false;

const HOST = '127.0.0.1';
const PORT = 8000;
const HEALTH_URL = `http://${HOST}:${PORT}/api/health`;

function getPythonExecutable(repoRoot) {
  if (process.env.NEUROFENCE_PYTHON_BIN) {
    return process.env.NEUROFENCE_PYTHON_BIN;
  }

  const venvPython = path.join(
    repoRoot,
    '.venv',
    'Scripts',
    'python.exe'
  );

  if (fs.existsSync(venvPython)) {
    return venvPython;
  }

  return process.env.PYTHON || 'python';
}

function startPythonBackend() {
  const repoRoot = path.resolve(__dirname, '../..');
  const pythonExec = getPythonExecutable(repoRoot);

  const env = {
    ...process.env,
    HF_HUB_OFFLINE: '1',
    TRANSFORMERS_OFFLINE: '1',
    HF_DATASETS_OFFLINE: '1',
    TOKENIZERS_PARALLELISM: 'false',
    NEUROFENCE_HOST: HOST,
    NEUROFENCE_PORT: String(PORT),
  };

  console.log(`[NeuroFence] Starting backend with: ${pythonExec}`);

  pythonProcess = spawn(
    pythonExec,
    [
      '-m',
      'uvicorn',
      'backend.app.main:app',
      '--host',
      HOST,
      '--port',
      String(PORT),
    ],
    {
      cwd: repoRoot,
      env,
      stdio: ['ignore', 'pipe', 'pipe'],
      windowsHide: true,
    }
  );

  pythonProcess.stdout.on('data', (data) => {
    console.log(`[Backend] ${data.toString().trim()}`);
  });

  pythonProcess.stderr.on('data', (data) => {
    console.error(`[Backend] ${data.toString().trim()}`);
  });

  pythonProcess.on('error', (error) => {
    console.error('[NeuroFence] Backend startup error:', error.message);
  });

  pythonProcess.on('exit', (code) => {
    console.log(`[NeuroFence] Backend exited with code ${code}`);
    pythonProcess = null;
    backendReady = false;
  });
}

function checkBackendHealth() {
  return new Promise((resolve) => {
    const request = http.get(HEALTH_URL, (response) => {
      let body = '';

      response.on('data', (chunk) => {
        body += chunk;
      });

      response.on('end', () => {
        resolve(response.statusCode === 200);
      });
    });

    request.setTimeout(1500, () => {
      request.destroy();
      resolve(false);
    });

    request.on('error', () => resolve(false));
  });
}

async function waitForBackend(timeoutMs = 30000) {
  const startedAt = Date.now();

  while (Date.now() - startedAt < timeoutMs) {
    if (!pythonProcess) {
      return false;
    }

    if (await checkBackendHealth()) {
      backendReady = true;
      console.log('[NeuroFence] Backend health check passed.');
      return true;
    }

    await new Promise((resolve) => setTimeout(resolve, 500));
  }

  return false;
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 1120,
    minHeight: 720,
    backgroundColor: '#F4F2EB',
    title: 'NeuroFence - The Neural Observatory',
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  const devUrl = process.env.NEUROFENCE_RENDERER_URL;

  if (devUrl) {
    mainWindow.loadURL(devUrl);
  } else {
    mainWindow.loadFile(
      path.resolve(__dirname, '../../dist/index.html')
    );
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

ipcMain.handle('neurofence:select-model-file', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: 'Select Local Safetensors Model Artifact',
    properties: ['openFile'],
    filters: [
      {
        name: 'Safetensors Weights',
        extensions: ['safetensors'],
      },
    ],
  });

  return result.canceled ? null : result.filePaths[0];
});

ipcMain.handle('neurofence:select-directory', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: 'Select Local Hugging Face Model Directory',
    properties: ['openDirectory'],
  });

  return result.canceled ? null : result.filePaths[0];
});

ipcMain.handle('neurofence:get-app-paths', async () => ({
  userData: app.getPath('userData'),
  modelsDir: path.resolve(__dirname, '../../models'),
  reportsDir: path.resolve(__dirname, '../../reports'),
}));

function stopPythonBackend() {
  if (pythonProcess) {
    pythonProcess.kill();
    pythonProcess = null;
    backendReady = false;
  }
}

app.whenReady().then(async () => {
  startPythonBackend();

  const ready = await waitForBackend();

  if (!ready) {
    console.error('[NeuroFence] Backend did not become ready.');

    await dialog.showMessageBox({
      type: 'warning',
      title: 'NeuroFence Backend',
      message: 'The Python backend could not be reached.',
      detail:
        'The desktop interface will open, but backend features may not work. Check Python dependencies and the backend console output.',
      buttons: ['Continue'],
    });
  }

  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on('before-quit', stopPythonBackend);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});
