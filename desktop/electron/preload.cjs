const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("neurofenceDesktop", {
  isElectron: true,
  apiBaseUrl: process.env.NEUROFENCE_API_URL || "http://127.0.0.1:8000",
  selectModelFile: () => ipcRenderer.invoke("neurofence:select-model-file"),
  selectDirectory: () => ipcRenderer.invoke("neurofence:select-directory"),
  importModel: selectedPath => ipcRenderer.invoke("neurofence:import-model", selectedPath),
  getAppPaths: () => ipcRenderer.invoke("neurofence:get-app-paths"),
});
