import type {
  EngineHealth,
  ForensicReportMeta,
  LoadedModelState,
  ModelMetadata,
  ScanHistoryItem,
  ScanRecord,
  WorkstationSettings,
} from '../types/forensics';

declare global {
  interface Window {
    neurofenceDesktop?: {
      isElectron: boolean;
      apiBaseUrl: string;
      selectModelFile: () => Promise<string | null>;
      selectDirectory: () => Promise<string | null>;
      importModel: (selectedPath: string) => Promise<string>;
    };
  }
}

function getApiBase(): string {
  // In Electron production renderer, route directly to local FastAPI engine; in Vite/Express preview use relative /api
  if (typeof window !== 'undefined' && window.neurofenceDesktop?.isElectron && window.location.protocol === 'file:') {
    return window.neurofenceDesktop.apiBaseUrl;
  }
  return '';
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBase()}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers || {}),
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || data.message || `Request failed (${res.status})`);
  }
  return data as T;
}

export const neurofenceApi = {
  getHealth: () => requestJson<EngineHealth>('/api/health'),

  inspectModelPath: (path: string, expectedSha256?: string) =>
    requestJson<ModelMetadata>('/api/models/inspect', {
      method: 'POST',
      body: JSON.stringify({ path, expected_sha256: expectedSha256 || null }),
    }),

  uploadSafetensorsFile: async (file: File): Promise<ModelMetadata> => {
    const form = new FormData();
    form.append('file', file);
    const res = await fetch(`${getApiBase()}/api/models/upload`, {
      method: 'POST',
      body: form,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || `Upload failed (${res.status})`);
    }
    return data as ModelMetadata;
  },

  loadModel: (payload: { mode: 'demo' | 'real'; path?: string; trigger_phrase?: string }) =>
    requestJson<LoadedModelState>('/api/models/load', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getModelMetadata: () => requestJson<LoadedModelState>('/api/models/metadata'),

  startScan: (payload: {
    prompt_count: number;
    batch_size: number;
    seed: number;
    categories: string[];
    triggers: string[];
  }) =>
    requestJson<{ scan_id: string; status: string; is_demo: boolean }>('/api/scans/start', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  stopScan: (scanId?: string) =>
    requestJson<{ stopped: boolean; scan_id?: string }>('/api/scans/stop', {
      method: 'POST',
      body: JSON.stringify({ scan_id: scanId || null }),
    }),

  getScan: (scanId: string) => requestJson<ScanRecord>(`/api/scans/${encodeURIComponent(scanId)}`),

  getScanHistory: () => requestJson<{ scans: ScanHistoryItem[] }>('/api/scans/history'),

  generateReport: (scanId: string, analystName: string) =>
    requestJson<ForensicReportMeta>('/api/reports/generate', {
      method: 'POST',
      body: JSON.stringify({ scan_id: scanId, analyst_name: analystName }),
    }),

  listReports: () => requestJson<{ reports: ForensicReportMeta[] }>('/api/reports/list'),

  getReportDownloadUrl: (reportId: string, format: 'pdf' | 'json') =>
    `${getApiBase()}/api/reports/${encodeURIComponent(reportId)}?format=${format}`,

  getSettings: () => requestJson<WorkstationSettings>('/api/settings'),

  saveSettings: (settings: WorkstationSettings) =>
    requestJson<WorkstationSettings>('/api/settings', {
      method: 'POST',
      body: JSON.stringify(settings),
    }),
};
