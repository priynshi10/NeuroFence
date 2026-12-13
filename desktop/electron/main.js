/**
 * NeuroFence Electron Main Process
 * Launches the local Python FastAPI forensic engine as a child process and hosts the React UI.
 */
const { app, BrowserWindow, dialog, ipcMain } = require('electron');
const { spawn } = require('child_process');
const path = require('path');

let mainWindow = null;
let pythonProcess = null;

function startPythonBackend() {
  const repoRoot = path.resolve(__dirname, '../..');
  const pythonExec = process.env.NEUROFENCE_PYTHON_BIN || 'python3';
  const env = {
    ...process.env,
    HF_HUB_OFFLINE: '1',
    TRANSFORMERS_OFFLINE: '1',
    NEUROFENCE_HOST: '127.0.0.1',
    NEUROFENCE_PORT: '8000',
  };

  pythonProcess = spawn(
    pythonExec,
    ['-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1', '--port', '8000'],
    { cwd: repoRoot, env, stdio: 'pipe' }
  );

  pythonProcess.on('error', (err) => {
    console.error('[NeuroFence] Failed to start Python forensic engine:', err.message);
  });
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 1120,
    minHeight: 720,
    backgroundColor: '#F4F2EB',
    title: 'NeuroFence — The Neural Observatory',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  const devUrl = process.env.NEUROFENCE_RENDERER_URL;
  if (devUrl) {
    mainWindow.loadURL(devUrl);
  } else {
    mainWindow.loadFile(path.resolve(__dirname, '../../dist/index.html'));
  }
}

ipcMain.handle('neurofence:select-model-file', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: 'Select Local Safetensors Model Artifact',
    properties: ['openFile'],
    filters: [{ name: 'Safetensors Weights', extensions: ['safetensors'] }],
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

app.whenReady().then(() => {
  startPythonBackend();
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (pythonProcess) {
    pythonProcess.kill('SIGTERM');
    pythonProcess = null;
  }
  if (process.platform !== 'darwin') {
    app.quit();
  }
});
