import React, { useCallback, useEffect, useState } from 'react';
import { WorkstationLayout } from './layouts/WorkstationLayout';
import { OverviewPage } from './pages/OverviewPage';
import { ModelSandboxPage } from './pages/ModelSandboxPage';
import { AdversarialFuzzerPage } from './pages/AdversarialFuzzerPage';
import { NeuronExplorerPage } from './pages/NeuronExplorerPage';
import { DetectionAnalysisPage } from './pages/DetectionAnalysisPage';
import { ForensicReportsPage } from './pages/ForensicReportsPage';
import { ScanHistoryPage } from './pages/ScanHistoryPage';
import { SettingsPage } from './pages/SettingsPage';
import { neurofenceApi } from './services/api';
import type {
  EngineHealth,
  LoadedModelState,
  NavPage,
  ScanHistoryItem,
  ScanRecord,
  WorkstationSettings,
} from './types/forensics';

const DEFAULT_SETTINGS: WorkstationSettings = {
  theme: 'light',
  analystName: 'Priyanshi Vadodariya',
  maxPrompts: 200,
  batchSize: 8,
  devicePreference: 'auto',
  memoryLimitMb: 4096,
  modelsDir: './models',
  logsDir: './logs',
  reportsDir: './reports',
  pythonEngineUrl: 'http://127.0.0.1:8000',
  offlineOnly: true,
};

export default function App() {
  const [activePage, setActivePage] = useState<NavPage>('overview');
  const [health, setHealth] = useState<EngineHealth | null>(null);
  const [loadedModel, setLoadedModel] = useState<LoadedModelState | null>(null);
  const [history, setHistory] = useState<ScanHistoryItem[]>([]);
  const [activeScan, setActiveScan] = useState<ScanRecord | null>(null);
  const [settings, setSettings] = useState<WorkstationSettings>(DEFAULT_SETTINGS);

  const applyThemeTone = useCallback((theme: 'light' | 'paper') => {
    document.body.style.backgroundColor = theme === 'paper' ? '#FAF9F6' : '#F4F2EB';
  }, []);

  const refreshHistoryAndLatest = useCallback(async () => {
    try {
      const histRes = await neurofenceApi.getScanHistory();
      setHistory(histRes.scans || []);
      if (histRes.scans?.length > 0 && !activeScan) {
        const full = await neurofenceApi.getScan(histRes.scans[0].scan_id);
        setActiveScan(full);
      }
    } catch {
      // ignore if backend still initializing
    }
  }, [activeScan]);

  useEffect(() => {
    (async () => {
      try {
        const [h, s] = await Promise.all([neurofenceApi.getHealth(), neurofenceApi.getSettings()]);
        setHealth(h);
        const normalizedTheme = s.theme === 'paper' ? 'paper' : 'light';
        setSettings({ ...s, theme: normalizedTheme });
        applyThemeTone(normalizedTheme);
      } catch {
        applyThemeTone('light');
      }
      try {
        const meta = await neurofenceApi.getModelMetadata();
        setLoadedModel(meta);
      } catch {
        // no model loaded yet
      }
      await refreshHistoryAndLatest();
    })();
  }, [applyThemeTone, refreshHistoryAndLatest]);

  const handleSelectScan = useCallback(async (scanId: string) => {
    try {
      const full = await neurofenceApi.getScan(scanId);
      setActiveScan(full);
    } catch {
      // ignore missing scan
    }
  }, []);

  const handleScanUpdated = useCallback(
    (scan: ScanRecord) => {
      setActiveScan(scan);
      if (scan.status !== 'running') {
        refreshHistoryAndLatest();
      }
    },
    [refreshHistoryAndLatest]
  );

  const handleSaveSettings = useCallback(
    async (updated: WorkstationSettings) => {
      const saved = await neurofenceApi.saveSettings(updated);
      setSettings(saved);
      applyThemeTone(saved.theme);
    },
    [applyThemeTone]
  );

  return (
    <WorkstationLayout
      activePage={activePage}
      onNavigate={setActivePage}
      health={health}
      activeScan={activeScan}
      analystName={settings.analystName}
    >
      {activePage === 'overview' && (
        <OverviewPage
          health={health}
          history={history}
          latestScan={activeScan}
          onNavigate={setActivePage}
          onSelectScan={handleSelectScan}
        />
      )}
      {activePage === 'sandbox' && (
        <ModelSandboxPage
          loadedModel={loadedModel}
          onModelLoaded={(model) => setLoadedModel(model)}
          onNavigate={setActivePage}
        />
      )}
      {activePage === 'fuzzer' && (
        <AdversarialFuzzerPage
          loadedModel={loadedModel}
          activeScan={activeScan}
          settings={settings}
          onScanUpdated={handleScanUpdated}
          onNavigate={setActivePage}
        />
      )}
      {activePage === 'explorer' && (
        <NeuronExplorerPage scan={activeScan} onNavigate={setActivePage} />
      )}
      {activePage === 'detection' && (
        <DetectionAnalysisPage scan={activeScan} onNavigate={setActivePage} />
      )}
      {activePage === 'reports' && (
        <ForensicReportsPage
          activeScan={activeScan}
          history={history}
          defaultAnalystName={settings.analystName}
        />
      )}
      {activePage === 'history' && (
        <ScanHistoryPage
          history={history}
          onSelectScan={handleSelectScan}
          onNavigate={setActivePage}
        />
      )}
      {activePage === 'settings' && (
        <SettingsPage settings={settings} onSaveSettings={handleSaveSettings} />
      )}
    </WorkstationLayout>
  );
}
