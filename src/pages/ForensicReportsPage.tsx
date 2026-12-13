import React, { useEffect, useState } from 'react';
import { FileDown, FileJson, FileText } from 'lucide-react';
import { neurofenceApi } from '../services/api';
import type { ForensicReportMeta, ScanHistoryItem, ScanRecord } from '../types/forensics';

interface ForensicReportsPageProps {
  activeScan: ScanRecord | null;
  history: ScanHistoryItem[];
  defaultAnalystName: string;
}

export const ForensicReportsPage: React.FC<ForensicReportsPageProps> = ({
  activeScan,
  history,
  defaultAnalystName,
}) => {
  const [selectedScanId, setSelectedScanId] = useState<string>(
    activeScan?.scan_id || history[0]?.scan_id || ''
  );
  const [analystName, setAnalystName] = useState<string>(defaultAnalystName);
  const [reports, setReports] = useState<ForensicReportMeta[]>([]);
  const [generating, setGenerating] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (activeScan?.scan_id) setSelectedScanId(activeScan.scan_id);
  }, [activeScan]);

  const loadReports = async () => {
    try {
      const res = await neurofenceApi.listReports();
      setReports(res.reports || []);
    } catch {
      // ignore initial empty archive
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const handleGenerate = async () => {
    if (!selectedScanId) {
      setErrorMsg('Select a completed scan first.');
      return;
    }
    setErrorMsg(null);
    setStatusMsg(null);
    setGenerating(true);
    try {
      const created = await neurofenceApi.generateReport(
        selectedScanId,
        analystName.trim() || defaultAnalystName
      );
      setStatusMsg(`Dossier ${created.report_id} generated for scan ${created.scan_id}.`);
      await loadReports();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Report generation failed.');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="border-b border-[#E3E2DB] pb-6">
        <p className="text-xs font-mono uppercase tracking-wider text-[#738091] mb-1">
          Forensic Reports · Document Export
        </p>
        <h1 className="font-display text-3xl font-semibold tracking-tight text-[#202B39]">
          Security Audit Dossiers
        </h1>
        <p className="text-sm text-[#738091] mt-1.5 max-w-3xl leading-relaxed">
          Compile archival PDF and JSON forensic documents containing SHA-256 digests, prompt execution counts, flagged neuron evidence, and limitations.
        </p>
      </div>

      {/* Export Controls */}
      <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-4">
        <h2 className="font-display text-lg font-semibold text-[#202B39]">Compile New Forensic Dossier</h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label htmlFor="report-scan-select" className="block text-xs font-medium text-[#738091] mb-1.5">
              Target Scan Identifier
            </label>
            <select
              id="report-scan-select"
              value={selectedScanId}
              onChange={(e) => setSelectedScanId(e.target.value)}
              className="w-full px-3 py-2.5 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs font-mono text-[#202B39]"
            >
              {history.map((item) => (
                <option key={item.scan_id} value={item.scan_id}>
                  {item.scan_id} — {item.model_name} ({item.risk_level})
                </option>
              ))}
              {history.length === 0 && <option value="">No scans available</option>}
            </select>
          </div>

          <div>
            <label htmlFor="report-analyst-input" className="block text-xs font-medium text-[#738091] mb-1.5">
              Lead Forensic Analyst
            </label>
            <input
              id="report-analyst-input"
              type="text"
              value={analystName}
              onChange={(e) => setAnalystName(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm text-[#202B39]"
            />
          </div>

          <button
            type="button"
            onClick={handleGenerate}
            disabled={generating || !selectedScanId}
            className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg bg-[#3457D5] hover:bg-[#2947B8] disabled:opacity-50 text-white text-sm font-medium whitespace-nowrap transition-colors"
          >
            <FileText className="w-4 h-4" />
            <span>{generating ? 'Compiling...' : 'Generate PDF & JSON'}</span>
          </button>
        </div>

        {statusMsg && <p className="text-xs text-[#78A994] font-medium">{statusMsg}</p>}
        {errorMsg && <p className="text-xs text-[#E46B51] font-medium">{errorMsg}</p>}
      </section>

      {/* Document-Style Report Preview Sheet */}
      {activeScan && (
        <section className="bg-white border border-[#E3E2DB] rounded-xl p-8 space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#E3E2DB] pb-5">
            <div>
              <p className="text-[11px] font-mono uppercase tracking-wider text-[#738091]">
                NEUROFENCE — SEE BEYOND THE WEIGHTS
              </p>
              <h2 className="font-display text-xl font-semibold text-[#202B39] mt-1">
                Forensic Report Preview · {activeScan.scan_id}
              </h2>
            </div>
            <span className="text-xs font-mono text-[#3457D5]">
              {activeScan.is_demo ? 'DEMO DATA RECORD' : 'LOCAL MODEL RECORD'}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-xs">
            <div className="space-y-1">
              <p className="text-[#738091]">Model &amp; Architecture</p>
              <p className="font-mono font-medium text-[#202B39]">{activeScan.model_metadata.model_name}</p>
              <p className="text-[#738091]">{activeScan.model_metadata.architecture}</p>
            </div>
            <div className="space-y-1">
              <p className="text-[#738091]">SHA-256 Model Hash</p>
              <p className="font-mono text-[#3457D5] break-all">{activeScan.model_metadata.sha256}</p>
            </div>
            <div className="space-y-1">
              <p className="text-[#738091]">Risk Summary</p>
              <p className="font-mono font-medium text-[#202B39]">
                Score {activeScan.detection?.risk_score ?? 0} / 100 ({activeScan.detection?.risk_level ?? 'Pending'})
              </p>
              <p className="text-[#738091]">
                {activeScan.detection?.suspicious_neuron_count ?? 0} suspicious neurons ·{' '}
                {activeScan.fuzzer_stats?.processed ?? 0} prompts tested
              </p>
            </div>
          </div>

          <div className="pt-4 border-t border-[#E3E2DB] text-xs text-[#738091] leading-relaxed">
            {activeScan.detection?.limitations}
          </div>
        </section>
      )}

      {/* Archive of Generated Reports */}
      <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-4">
        <h2 className="font-display text-lg font-semibold text-[#202B39]">Exported Reports Archive</h2>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#E3E2DB] text-[#738091]">
                <th className="py-2.5 pr-3 font-medium">Report ID</th>
                <th className="py-2.5 pr-3 font-medium">Scan ID</th>
                <th className="py-2.5 pr-3 font-medium">Model</th>
                <th className="py-2.5 pr-3 font-medium">Analyst</th>
                <th className="py-2.5 pr-3 font-medium">Generated</th>
                <th className="py-2.5 font-medium text-right">Exports</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E3E2DB]/70">
              {reports.map((rpt) => (
                <tr key={rpt.report_id} className="hover:bg-[#F4F2EB]/60">
                  <td className="py-3 pr-3 font-mono text-[#3457D5]">{rpt.report_id}</td>
                  <td className="py-3 pr-3 font-mono text-[#202B39]">{rpt.scan_id}</td>
                  <td className="py-3 pr-3 max-w-[200px] truncate text-[#202B39]">{rpt.model_name || 'N/A'}</td>
                  <td className="py-3 pr-3 text-[#738091]">{rpt.analyst_name}</td>
                  <td className="py-3 pr-3 font-mono text-[#738091]">
                    {new Date(rpt.created_at).toLocaleString()}
                  </td>
                  <td className="py-3 text-right space-x-4 whitespace-nowrap">
                    <a
                      href={neurofenceApi.getReportDownloadUrl(rpt.report_id, 'pdf')}
                      download={`${rpt.report_id}.pdf`}
                      className="inline-flex items-center gap-1 text-[#3457D5] hover:underline font-medium"
                    >
                      <FileDown className="w-3.5 h-3.5" />
                      <span>PDF</span>
                    </a>
                    <a
                      href={neurofenceApi.getReportDownloadUrl(rpt.report_id, 'json')}
                      download={`${rpt.report_id}.json`}
                      className="inline-flex items-center gap-1 text-[#202B39] hover:underline font-medium"
                    >
                      <FileJson className="w-3.5 h-3.5 text-[#78A994]" />
                      <span>JSON</span>
                    </a>
                  </td>
                </tr>
              ))}
              {reports.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-[#738091]">
                    No reports compiled yet. Select a scan above to generate PDF and JSON dossiers.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
};
