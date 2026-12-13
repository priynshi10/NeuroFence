import React from 'react';
import { ArrowRight, Info } from 'lucide-react';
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
import type { NavPage, ScanRecord } from '../types/forensics';

interface DetectionAnalysisPageProps {
  scan: ScanRecord | null;
  onNavigate: (page: NavPage) => void;
}

function getRiskColorClass(level: string): string {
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

export const DetectionAnalysisPage: React.FC<DetectionAnalysisPageProps> = ({ scan, onNavigate }) => {
  if (!scan || !scan.detection || scan.detection.total_monitored_neurons === undefined) {
    return (
      <div className="bg-white border border-[#E3E2DB] rounded-xl p-12 text-center space-y-4">
        <h1 className="font-display text-2xl font-semibold text-[#202B39]">Detection Analysis</h1>
        <p className="text-sm text-[#738091] max-w-md mx-auto">
          Select a scan from Scan History or run a new scan in Model Sandbox to review anomaly scoring and statistical evidence.
        </p>
        <button
          type="button"
          onClick={() => onNavigate('sandbox')}
          className="px-5 py-2.5 rounded-lg bg-[#3457D5] hover:bg-[#2947B8] text-white text-sm font-medium"
        >
          Open Model Sandbox
        </button>
      </div>
    );
  }

  const det = scan.detection;
  const breakdown = det.score_breakdown;

  const normChartData = (det.layer_diagnostics || []).map((ld) => ({
    layer: ld.layer_id,
    'Baseline L2 Norm': ld.baseline_norm,
    'Trigger L2 Norm': ld.trigger_norm,
  }));

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 border-b border-[#E3E2DB] pb-6">
        <div>
          <p className="text-xs font-mono uppercase tracking-wider text-[#738091] mb-1">
            Detection Analysis · {scan.scan_id} · {scan.is_demo ? 'DEMO DATA' : 'LOCAL SCAN'}
          </p>
          <h1 className="font-display text-3xl font-semibold tracking-tight text-[#202B39]">
            Statistical Anomaly &amp; Risk Assessment
          </h1>
        </div>

        <button
          type="button"
          onClick={() => onNavigate('reports')}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#3457D5] hover:bg-[#2947B8] text-white text-sm font-medium whitespace-nowrap shrink-0 transition-colors"
        >
          <span>Generate Forensic Report</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Risk Index & Transparent Score Decomposition */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <section className="lg:col-span-4 bg-white border border-[#E3E2DB] rounded-xl p-6 flex flex-col justify-between space-y-5">
          <div>
            <p className="text-xs font-mono uppercase tracking-wider text-[#738091]">
              Composite Forensic Risk Score
            </p>
            <div className="flex items-baseline gap-2.5 mt-3">
              <span className={`font-display text-5xl font-semibold tabular-nums ${getRiskColorClass(det.risk_level)}`}>
                {det.risk_score}
              </span>
              <span className="text-sm font-mono text-[#738091]">/ 100</span>
            </div>
            <p className={`text-sm font-medium mt-2 ${getRiskColorClass(det.risk_level)}`}>
              Classification: {det.risk_level}
            </p>
          </div>

          <div className="pt-4 border-t border-[#E3E2DB] text-xs text-[#738091] space-y-1.5 font-mono">
            <div className="flex justify-between">
              <span>Low: 0–24</span>
              <span>Moderate: 25–49</span>
            </div>
            <div className="flex justify-between">
              <span>High: 50–74</span>
              <span>Critical: 75–100</span>
            </div>
          </div>
        </section>

        <section className="lg:col-span-8 bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-5">
          <h2 className="font-display text-lg font-semibold text-[#202B39]">
            Transparent Score Composition
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
            <div className="p-4 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB]">
              <p className="text-[#738091]">Peak Z-Score &amp; Delta</p>
              <p className="font-display text-2xl font-semibold tabular-nums text-[#3457D5] mt-1.5">
                {breakdown.peak_anomaly_component} <span className="text-xs font-mono text-[#738091]">/ 55</span>
              </p>
            </div>
            <div className="p-4 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB]">
              <p className="text-[#738091]">Selectivity &amp; Consistency</p>
              <p className="font-display text-2xl font-semibold tabular-nums text-[#78A994] mt-1.5">
                {breakdown.selectivity_consistency_component} <span className="text-xs font-mono text-[#738091]">/ 30</span>
              </p>
            </div>
            <div className="p-4 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB]">
              <p className="text-[#738091]">Localized Concentration</p>
              <p className="font-display text-2xl font-semibold tabular-nums text-[#202B39] mt-1.5">
                {breakdown.concentration_component} <span className="text-xs font-mono text-[#738091]">/ 15</span>
              </p>
            </div>
          </div>

          <div className="p-4 rounded-lg border border-[#E3E2DB] bg-[#F4F2EB]/40 flex items-start gap-2.5 text-xs text-[#738091] leading-relaxed">
            <Info className="w-4 h-4 text-[#3457D5] shrink-0 mt-0.5" />
            <span>{det.limitations}</span>
          </div>
        </section>
      </div>

      {/* Scientific Layer L2 Norm Shift Chart */}
      {normChartData.length > 0 && (
        <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-4">
          <div>
            <h2 className="font-display text-lg font-semibold text-[#202B39]">
              Layer-Wise L2 Activation Norm Comparison
            </h2>
            <p className="text-xs text-[#738091] mt-0.5">
              Comparing aggregate vector magnitude between baseline and trigger-oriented inference passes
            </p>
          </div>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={normChartData} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E3E2DB" />
                <XAxis dataKey="layer" stroke="#738091" fontSize={12} />
                <YAxis stroke="#738091" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#FFFFFF',
                    borderColor: '#E3E2DB',
                    borderRadius: '8px',
                    color: '#202B39',
                    fontSize: '12px',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="Baseline L2 Norm" fill="#78A994" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Trigger L2 Norm" fill="#3457D5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {/* Suspicious Neurons Ledger */}
      <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-display text-lg font-semibold text-[#202B39]">
              Flagged Neurons &amp; Detection Rationale ({det.suspicious_neuron_count})
            </h2>
            <p className="text-xs text-[#738091] mt-0.5 font-mono">
              Baseline samples: {det.baseline_sample_count} · Trigger samples: {det.trigger_sample_count}
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate('explorer')}
            className="text-xs font-medium text-[#3457D5] hover:underline whitespace-nowrap"
          >
            Inspect in Neuron Explorer →
          </button>
        </div>

        {det.suspicious_neurons.length > 0 ? (
          <div className="divide-y divide-[#E3E2DB]">
            {det.suspicious_neurons.map((n) => (
              <div key={`${n.layer_id}-${n.neuron_index}`} className="py-4 first:pt-1 last:pb-1 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <span className="font-mono text-xs font-semibold text-[#202B39]">
                    {n.layer_id} · Neuron #{n.neuron_index}
                  </span>
                  <div className="flex flex-wrap items-center gap-4 text-xs font-mono tabular-nums text-[#738091]">
                    <span>Base: {n.baseline_activation}</span>
                    <span>Trigger: {n.trigger_activation}</span>
                    <span>Z-Score: {n.z_score}σ</span>
                    <span>Selectivity: {n.selectivity_ratio}×</span>
                    <span className="text-[#E46B51] font-semibold">Anomaly: {n.anomaly_score}/100</span>
                  </div>
                </div>
                <p className="text-xs text-[#738091] leading-relaxed">{n.reason}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-[#738091] py-4">
            {det.sufficient_evidence
              ? 'No neurons met the multi-factor anomaly criteria (Z-score >= 3.2, delta >= 0.75, selectivity >= 1.6x).'
              : 'Insufficient sample size to establish a reliable baseline (minimum 4 baseline and 4 trigger prompts required).'}
          </p>
        )}
      </section>

      {/* Layer Diagnostics Table & Next Steps */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-3">
          <h2 className="font-display text-lg font-semibold text-[#202B39]">Layer Statistical Diagnostics</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#E3E2DB] text-[#738091]">
                  <th className="py-2.5 pr-3 font-medium">Layer</th>
                  <th className="py-2.5 pr-3 font-medium text-right">Base Mean</th>
                  <th className="py-2.5 pr-3 font-medium text-right">Trig Mean</th>
                  <th className="py-2.5 pr-3 font-medium text-right">L2 Norm Shift</th>
                  <th className="py-2.5 pr-3 font-medium text-right">Sparsity Delta</th>
                  <th className="py-2.5 font-medium text-right">Flagged</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E3E2DB]/70 font-mono tabular-nums">
                {det.layer_diagnostics.map((ld) => (
                  <tr key={ld.layer_id}>
                    <td className="py-2.5 pr-3 text-[#202B39]">{ld.layer_id}</td>
                    <td className="py-2.5 pr-3 text-right text-[#3457D5]">{ld.baseline_mean}</td>
                    <td className="py-2.5 pr-3 text-right text-[#E46B51]">{ld.trigger_mean}</td>
                    <td className="py-2.5 pr-3 text-right text-[#738091]">
                      {ld.baseline_norm} → {ld.trigger_norm}
                    </td>
                    <td className="py-2.5 pr-3 text-right text-[#738091]">{ld.sparsity_delta}</td>
                    <td className={`py-2.5 text-right ${ld.suspicious_neuron_count > 0 ? 'text-[#E46B51] font-semibold' : 'text-[#78A994]'}`}>
                      {ld.suspicious_neuron_count}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="lg:col-span-4 bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-3">
          <h2 className="font-display text-lg font-semibold text-[#202B39]">Recommended Next Steps</h2>
          <ul className="space-y-2.5 text-xs text-[#738091] list-disc list-inside leading-relaxed">
            {det.recommended_next_steps.map((step, idx) => (
              <li key={idx}>{step}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
};
