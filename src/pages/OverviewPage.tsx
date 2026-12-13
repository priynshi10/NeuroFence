import React from 'react';
import { ArrowRight, CheckCircle2, ShieldAlert } from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import type { EngineHealth, NavPage, ScanHistoryItem, ScanRecord } from '../types/forensics';

interface OverviewPageProps {
  health: EngineHealth | null;
  history: ScanHistoryItem[];
  latestScan: ScanRecord | null;
  onNavigate: (page: NavPage) => void;
  onSelectScan: (scanId: string) => void;
}

function formatRiskClassColor(level: string): string {
  switch (level) {
    case 'Critical':
    case 'High':
      return 'text-[#E46B51]';
    case 'Moderate':
      return 'text-[#3457D5]';
    default:
      return 'text-[#78A994]';
  }
}

export const OverviewPage: React.FC<OverviewPageProps> = ({
  health,
  history,
  latestScan,
  onNavigate,
  onSelectScan,
}) => {
  const uniqueModels = new Set(history.map((h) => h.sha256 || h.model_name)).size;
  const totalScans = history.length;
  const suspiciousModels = history.filter((h) => h.risk_score >= 50 || h.suspicious_neuron_count > 0).length;
  const avgAnomaly =
    totalScans > 0
      ? (history.reduce((sum, item) => sum + Number(item.risk_score || 0), 0) / totalScans).toFixed(1)
      : '0.0';

  const det = latestScan?.detection;
  const isElevated = (det?.suspicious_neuron_count ?? 0) > 0;
  const isDemoContext = latestScan ? latestScan.is_demo : true;

  const layerChartData = (det?.layer_diagnostics || []).map((layer) => ({
    layer: layer.layer_id,
    Baseline: layer.baseline_mean,
    Trigger: layer.trigger_mean,
  }));

  const riskDistData = [
    { band: 'Low (0–24)', count: history.filter((h) => h.risk_score < 25).length },
    { band: 'Moderate (25–49)', count: history.filter((h) => h.risk_score >= 25 && h.risk_score < 50).length },
    { band: 'High (50–74)', count: history.filter((h) => h.risk_score >= 50 && h.risk_score < 75).length },
    { band: 'Critical (75–100)', count: history.filter((h) => h.risk_score >= 75).length },
  ];

  return (
    <div className="space-y-8">
      {/* Editorial Top Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 border-b border-[#E3E2DB] pb-6">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2.5 text-xs text-[#738091]">
            <span className="font-mono uppercase tracking-wider">Forensic Observatory</span>
            <span aria-hidden="true">·</span>
            <span className={`font-medium ${isElevated ? 'text-[#E46B51]' : 'text-[#78A994]'}`}>
              {isElevated ? '▲ Elevated Activation Signal' : '● Verified Nominal Baseline'}
            </span>
            <span aria-hidden="true">·</span>
            <span className="font-mono text-[#202B39]">
              {isDemoContext ? 'DEMO DATA' : 'LOCAL SCAN'}
            </span>
          </div>
          <h1 className="font-display text-3xl lg:text-4xl font-semibold tracking-tight text-[#202B39]">
            Model Weight &amp; Activation Forensics
          </h1>
          <p className="text-sm text-[#738091] max-w-2xl leading-relaxed">
            Differential neural activation telemetry for locally inspected Transformer models, calibrated to isolate trigger-selective neurons offline.
          </p>
        </div>

        <button
          type="button"
          onClick={() => onNavigate('sandbox')}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#3457D5] hover:bg-[#2947B8] text-white text-sm font-medium transition-colors whitespace-nowrap shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#3457D5] focus-visible:ring-offset-2 focus-visible:ring-offset-[#F4F2EB]"
        >
          <span>Start New Scan</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Asymmetric Top Split: Model Integrity Card + 2x2 Metric Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        <section className="lg:col-span-5 bg-white border border-[#E3E2DB] rounded-xl p-6 flex flex-col justify-between space-y-5">
          <div className="space-y-1">
            <p className="text-xs font-mono uppercase tracking-wider text-[#738091]">
              Model Integrity &amp; Engine State
            </p>
            <h2 className="font-display text-lg font-semibold text-[#202B39]">
              {latestScan ? latestScan.model_metadata.model_name : 'Awaiting Artifact Inspection'}
            </h2>
            <p className="text-xs text-[#738091]">
              {latestScan ? latestScan.model_metadata.architecture : 'Load a model in Model Sandbox'}
            </p>
          </div>

          <div className="space-y-3 pt-4 border-t border-[#E3E2DB] text-xs">
            <div>
              <span className="text-[#738091] block mb-1">SHA-256 Digest</span>
              <span className="font-mono text-[#202B39] break-all leading-relaxed">
                {latestScan ? latestScan.model_metadata.sha256 : '—'}
              </span>
            </div>
            <div className="flex items-center justify-between pt-2">
              <span className="text-[#738091]">Inference Runtime</span>
              <span className="font-mono text-[#202B39]">
                {health?.python_backend_connected ? 'Python FastAPI + PyTorch' : 'Local Preview Bridge'}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[#738091]">Network Posture</span>
              <span className="inline-flex items-center gap-1.5 font-medium text-[#78A994]">
                <CheckCircle2 className="w-3.5 h-3.5" />
                Offline Enforced
              </span>
            </div>
          </div>
        </section>

        <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-5">
          <div className="bg-white border border-[#E3E2DB] rounded-xl p-6 flex flex-col justify-between">
            <p className="text-xs text-[#738091]">Models Analyzed</p>
            <p className="font-display text-3xl font-semibold tabular-nums text-[#202B39] mt-3">
              {uniqueModels}
            </p>
            <p className="text-xs text-[#738091] mt-2">
              {isDemoContext ? 'Includes DEMO DATA baseline corpus' : 'Verified local checkpoints'}
            </p>
          </div>

          <div className="bg-white border border-[#E3E2DB] rounded-xl p-6 flex flex-col justify-between">
            <p className="text-xs text-[#738091]">Total Scans Performed</p>
            <p className="font-display text-3xl font-semibold tabular-nums text-[#202B39] mt-3">
              {totalScans}
            </p>
            <p className="text-xs text-[#738091] mt-2">Recorded in local forensic archive</p>
          </div>

          <div className="bg-white border border-[#E3E2DB] rounded-xl p-6 flex flex-col justify-between">
            <p className="text-xs text-[#738091]">Suspicious Scans Flagged</p>
            <p className="font-display text-3xl font-semibold tabular-nums text-[#E46B51] mt-3">
              {suspiciousModels}
            </p>
            <p className="text-xs text-[#738091] mt-2">Exceeding statistical trigger threshold</p>
          </div>

          <div className="bg-white border border-[#E3E2DB] rounded-xl p-6 flex flex-col justify-between">
            <p className="text-xs text-[#738091]">Average Risk Score</p>
            <p className="font-display text-3xl font-semibold tabular-nums text-[#3457D5] mt-3">
              {avgAnomaly} <span className="text-base font-normal text-[#738091]">/ 100</span>
            </p>
            <p className="text-xs text-[#738091] mt-2">Heuristic composite index</p>
          </div>
        </div>
      </div>

      {/* Signature Neural Activation Observatory Chart */}
      <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 lg:p-7 space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-xs text-[#738091] font-mono">
              <span>NEURAL THREAT MONITOR</span>
              <span aria-hidden="true">·</span>
              <span>{latestScan ? latestScan.scan_id : 'No Active Scan'}</span>
            </div>
            <h2 className="font-display text-xl font-semibold text-[#202B39] mt-1">
              Layer-Wise Baseline vs. Trigger Activation Distribution
            </h2>
          </div>

          {latestScan && (
            <button
              type="button"
              onClick={() => onNavigate('explorer')}
              className="text-xs font-medium text-[#3457D5] hover:underline whitespace-nowrap shrink-0 self-start md:self-auto"
            >
              Inspect Matrix in Neuron Explorer →
            </button>
          )}
        </div>

        {/* Neuron Telemetry Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-6 py-4 border-y border-[#E3E2DB]">
          <div>
            <p className="text-xs text-[#738091]">Active Neurons</p>
            <p className="font-display text-2xl font-semibold tabular-nums text-[#3457D5] mt-1">
              {det?.active_neurons ?? 0}
            </p>
          </div>
          <div>
            <p className="text-xs text-[#738091]">Dormant Neurons</p>
            <p className="font-display text-2xl font-semibold tabular-nums text-[#78A994] mt-1">
              {det?.dormant_neurons ?? 0}
            </p>
          </div>
          <div>
            <p className="text-xs text-[#738091]">Suspicious Neurons</p>
            <p className="font-display text-2xl font-semibold tabular-nums text-[#E46B51] mt-1">
              {det?.suspicious_neuron_count ?? 0}
            </p>
          </div>
          <div>
            <p className="text-xs text-[#738091]">Anomalous Activation Events</p>
            <p className="font-display text-2xl font-semibold tabular-nums text-[#202B39] mt-1">
              {(det?.suspicious_neurons || []).reduce((acc, n) => acc + n.activated_prompt_count, 0)}
            </p>
          </div>
        </div>

        <div className="h-72 w-full">
          {layerChartData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={layerChartData} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E3E2DB" />
                <XAxis dataKey="layer" stroke="#738091" fontSize={12} tickLine={false} />
                <YAxis stroke="#738091" fontSize={12} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#FFFFFF',
                    borderColor: '#E3E2DB',
                    borderRadius: '8px',
                    color: '#202B39',
                    fontSize: '12px',
                    boxShadow: '0 4px 12px rgba(32,43,57,0.06)',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '12px', color: '#202B39' }} />
                <Bar dataKey="Baseline" fill="#3457D5" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Trigger" fill="#E46B51" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full flex items-center justify-center text-sm text-[#738091]">
              Run a scan in Model Sandbox to inspect baseline vs. trigger activations.
            </div>
          )}
        </div>
      </section>

      {/* Bottom Asymmetric 5/7 Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-5">
          <div>
            <h3 className="font-display text-base font-semibold text-[#202B39]">
              Model Security Distribution
            </h3>
            <p className="text-xs text-[#738091] mt-0.5">
              Classification counts across heuristic risk bands
            </p>
          </div>

          <div className="h-48 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={riskDistData} layout="vertical" margin={{ top: 0, right: 16, left: 8, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E3E2DB" />
                <XAxis type="number" allowDecimals={false} stroke="#738091" fontSize={11} />
                <YAxis type="category" dataKey="band" stroke="#738091" fontSize={11} width={112} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#FFFFFF',
                    borderColor: '#E3E2DB',
                    borderRadius: '8px',
                    color: '#202B39',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" fill="#78A994" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-7 bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-display text-base font-semibold text-[#202B39]">Recent Forensic Activity</h3>
              <p className="text-xs text-[#738091] mt-0.5">
                Select an entry to open detailed detection diagnostics
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('history')}
              className="text-xs font-medium text-[#3457D5] hover:underline whitespace-nowrap"
            >
              View Full Archive
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#E3E2DB] text-[#738091]">
                  <th className="py-2.5 pr-4 font-medium">Scan ID</th>
                  <th className="py-2.5 pr-4 font-medium">Model Artifact</th>
                  <th className="py-2.5 pr-4 font-medium text-right">Prompts</th>
                  <th className="py-2.5 pr-4 font-medium text-right">Risk Score</th>
                  <th className="py-2.5 font-medium text-right">Classification</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E3E2DB]/70">
                {history.slice(0, 5).map((item) => (
                  <tr
                    key={item.scan_id}
                    onClick={() => {
                      onSelectScan(item.scan_id);
                      onNavigate('detection');
                    }}
                    className="hover:bg-[#F4F2EB]/60 cursor-pointer transition-colors"
                  >
                    <td className="py-3 pr-4 font-mono text-[#3457D5] whitespace-nowrap">{item.scan_id}</td>
                    <td className="py-3 pr-4 text-[#202B39] max-w-[240px] truncate">{item.model_name}</td>
                    <td className="py-3 pr-4 font-mono tabular-nums text-right text-[#738091]">
                      {item.processed_prompts}
                    </td>
                    <td className="py-3 pr-4 font-mono tabular-nums text-right text-[#202B39]">
                      {item.risk_score} / 100
                    </td>
                    <td className={`py-3 font-medium text-right whitespace-nowrap ${formatRiskClassColor(item.risk_level)}`}>
                      {item.risk_level}
                    </td>
                  </tr>
                ))}
                {history.length === 0 && (
                  <tr>
                    <td colSpan={5} className="py-8 text-center text-[#738091]">
                      No scans recorded yet. Load a model in Model Sandbox to begin.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="pt-2 flex items-start gap-2 text-xs text-[#738091]">
            <ShieldAlert className="w-4 h-4 text-[#3457D5] shrink-0 mt-0.5" />
            <span>
              Heuristic anomaly indices quantify statistical activation shifts under synthetic probes and do not alone establish malicious intent.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
