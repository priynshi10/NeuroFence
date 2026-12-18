const fs = require("fs");
const path = require("path");
const { app, BrowserWindow, dialog, ipcMain } = require("electron");
const { spawn } = require("child_process");
const http = require("http");

let mainWindow = null;
let pythonProcess = null;
let backendReady = false;

const HOST = "127.0.0.1";
const PORT = 8000;
const HEALTH_URL = `http://${HOST}:${PORT}/api/health`;

function getPythonExecutable(repoRoot) {
  if (process.env.NEUROFENCE_PYTHON_BIN) return process.env.NEUROFENCE_PYTHON_BIN;
  const venvPython = path.join(repoRoot, ".venv", "Scripts", "python.exe");
  return fs.existsSync(venvPython) ? venvPython : (process.env.PYTHON || "python");
}

function startPythonBackend() {
  const repoRoot = path.resolve(__dirname, "../..");
  const env = {
    ...process.env,
    HF_HUB_OFFLINE: "1",
    TRANSFORMERS_OFFLINE: "1",
    HF_DATASETS_OFFLINE: "1",
    TOKENIZERS_PARALLELISM: "false",
    NEUROFENCE_HOST: HOST,
    NEUROFENCE_PORT: String(PORT),
  };

  pythonProcess = spawn(getPythonExecutable(repoRoot),
    ["-m", "uvicorn", "backend.app.main:app", "--host", HOST, "--port", String(PORT)],
    { cwd: repoRoot, env, stdio: ["ignore", "pipe", "pipe"], windowsHide: true }
  );

  pythonProcess.stdout.on("data", d => console.log(`[Backend] ${d.toString().trim()}`));
  pythonProcess.stderr.on("data", d => console.error(`[Backend] ${d.toString().trim()}`));
  pythonProcess.on("error", e => console.error("[NeuroFence] Backend startup error:", e.message));
  pythonProcess.on("exit", code => {
    console.log(`[NeuroFence] Backend exited with code ${code}`);
    pythonProcess = null;
    backendReady = false;
  });
}

function checkBackendHealth() {
  return new Promise(resolve => {
    const req = http.get(HEALTH_URL, response => {
      response.resume();
      response.on("end", () => resolve(response.statusCode === 200));
    });
    req.setTimeout(1500, () => { req.destroy(); resolve(false); });
    req.on("error", () => resolve(false));
  });
}

async function waitForBackend(timeoutMs = 30000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    if (!pythonProcess) return false;
    if (await checkBackendHealth()) {
      backendReady = true;
      console.log("[NeuroFence] Backend health check passed.");
      return true;
    }
    await new Promise(resolve => setTimeout(resolve, 500));
  }
  return false;
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 1120,
    minHeight: 720,
    backgroundColor: "#F4F2EB",
    title: "NeuroFence - The Neural Observatory",
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  const devUrl = process.env.NEUROFENCE_RENDERER_URL;
  if (devUrl) mainWindow.loadURL(devUrl);
  else mainWindow.loadFile(path.resolve(__dirname, "../../dist/index.html"));

  mainWindow.on("closed", () => { mainWindow = null; });
}

ipcMain.handle("neurofence:select-model-file", async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: "Select Local Safetensors Model Artifact",
    properties: ["openFile"],
    filters: [{ name: "Safetensors Weights", extensions: ["safetensors"] }],
  });
  return result.canceled ? null : result.filePaths[0];
});

ipcMain.handle("neurofence:select-directory", async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: "Select Local Hugging Face Model Directory",
    properties: ["openDirectory"],
  });
  return result.canceled ? null : result.filePaths[0];
});

ipcMain.handle("neurofence:import-model", async (_event, selectedPath) => {
  if (typeof selectedPath !== "string" || !path.isAbsolute(selectedPath)) {
    throw new Error("Invalid selected model path.");
  }

  const source = path.resolve(selectedPath);
  const stats = fs.lstatSync(source);
  if (stats.isSymbolicLink()) throw new Error("Symbolic links are not permitted.");

  const repoRoot = path.resolve(__dirname, "../..");
  const modelsDir = path.join(repoRoot, "models");
  fs.mkdirSync(modelsDir, { recursive: true });

  const blocked = new Set([
    ".pkl", ".pickle", ".pt", ".pth", ".bin", ".ckpt",
    ".exe", ".dll", ".com", ".bat", ".cmd", ".ps1",
    ".sh", ".so", ".dylib",
  ]);

  const files = [];
  function inspectTree(current, relative = "") {
    const st = fs.lstatSync(current);
    if (st.isSymbolicLink()) throw new Error(`Symbolic link rejected: ${relative || current}`);
    if (st.isFile()) {
      const ext = path.extname(current).toLowerCase();
      if (blocked.has(ext)) throw new Error(`Unsafe file type rejected: ${path.basename(current)}`);
      if (ext !== ".safetensors" && path.basename(current) !== "config.json" &&
          path.basename(current) !== "model.safetensors.index.json" &&
          !path.basename(current).startsWith("tokenizer") &&
          ![".json", ".model", ".txt", ".tiktoken"].includes(ext)) {
        throw new Error(`Unsupported model file: ${path.basename(current)}`);
      }
      files.push({ path: current, size: st.size });
      return;
    }
    if (!st.isDirectory()) throw new Error("Unsupported filesystem entry.");
    for (const name of fs.readdirSync(current)) {
      inspectTree(path.join(current, name), path.join(relative, name));
    }
  }

  inspectTree(source);
  if (!files.length || !files.some(f => f.path.toLowerCase().endsWith(".safetensors"))) {
    throw new Error("Selection must contain at least one .safetensors weight file.");
  }

  const totalBytes = files.reduce((sum, file) => sum + file.size, 0);
  const maxBytes = 10 * 1024 * 1024 * 1024;
  if (totalBytes > maxBytes) throw new Error("Model import exceeds the 10 GB desktop import limit.");

  const baseName = path.basename(source).replace(/[^a-zA-Z0-9._-]/g, "_");
  let destination = path.join(modelsDir, baseName);
  let suffix = 1;
  while (fs.existsSync(destination)) {
    destination = path.join(modelsDir, `${baseName}-import-${suffix++}`);
  }

  if (stats.isDirectory()) fs.cpSync(source, destination, { recursive: true, errorOnExist: true, force: false });
  else {
    fs.mkdirSync(destination, { recursive: true });
    fs.copyFileSync(source, path.join(destination, path.basename(source)), fs.constants.COPYFILE_EXCL);
  }

  return destination;
});

ipcMain.handle("neurofence:get-app-paths", async () => ({
  userData: app.getPath("userData"),
  modelsDir: path.resolve(__dirname, "../../models"),
  reportsDir: path.resolve(__dirname, "../../reports"),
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
    await dialog.showMessageBox({
      type: "warning",
      title: "NeuroFence Backend",
      message: "The Python backend could not be reached.",
      detail: "The desktop interface will open, but backend features may not work.",
      buttons: ["Continue"],
    });
  }
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("before-quit", stopPythonBackend);
app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
