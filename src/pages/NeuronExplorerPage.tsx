import React, { memo, useMemo, useState } from 'react';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Legend,
} from 'recharts';
import type {
  NavPage, ScanRecord, SuspiciousNeuron, LayerActivationPair,
} from '../types/forensics';

interface NeuronExplorerPageProps {
  scan: ScanRecord | null;
  onNavigate: (page: NavPage) => void;
}

type ViewMode = 'delta' | 'trigger' | 'baseline';

function getObservatoryHeatmapColor(value: number, mode: ViewMode, isSuspicious: boolean, isDormant = false): string {
  if (isSuspicious && mode !== 'baseline') return '#E46B51';
  if (isDormant) return '#E7E9E6';
  const v = Math.abs(value);
  if (mode === 'delta') {
    if (v >= 2) return '#E46B51';
    if (v >= 0.75) return '#9B8EC7';
    if (v >= 0.2) return '#3457D5';
    return '#D9E5DF';
  }
  if (v >= 3.2) return '#E46B51';
  if (v >= 1.4) return '#9B8EC7';
  if (v >= 0.25) return '#3457D5';
  return '#78A994';
}

interface HeatmapCell {
  index: number;
  baseline: number;
  trigger: number;
  baselineActive: number;
  triggerActive: number;
  active: boolean;
  suspicious: boolean;
}

interface HeatmapLayerProps {
  layerId: string;
  cells: HeatmapCell[];
  selected: boolean;
  selectedNeuronIdx: number;
  viewMode: ViewMode;
  onSelectLayer: (id: string) => void;
  onSelectNeuron: (id: string, index: number) => void;
}

const HeatmapLayer = memo(function HeatmapLayer({
  layerId, cells, selected, selectedNeuronIdx, viewMode,
  onSelectLayer, onSelectNeuron,
}: HeatmapLayerProps) {
  return (
    <div className="flex items-center gap-3 min-w-[640px]">
      <button
        type="button"
        onClick={() => onSelectLayer(layerId)}
        className={`w-24 shrink-0 text-left font-mono text-xs truncate ${
          selected ? 'text-[#3457D5] font-semibold' : 'text-[#738091] hover:text-[#202B39]'
        }`}
      >
        {layerId}
      </button>
      <div
        className="flex-1 grid gap-0.5 cursor-crosshair"
        style={{ gridTemplateColumns: `repeat(${cells.length}, minmax(6px, 1fr))` }}
      >
        {cells.map((cell) => {
          const isSelected = selected && selectedNeuronIdx === cell.index;
          const value = viewMode === 'baseline'
            ? cell.baseline
            : viewMode === 'trigger' ? cell.trigger : cell.trigger - cell.baseline;
          return (
            <button
              key={cell.index}
              type="button"
              onClick={() => onSelectNeuron(layerId, cell.index)}
              title={`${layerId} | Neuron #${cell.index} | ${cell.active ? 'Active' : 'Dormant'} | Baseline: ${cell.baselineActive} | Trigger: ${cell.triggerActive} | Base: ${cell.baseline} | Trig: ${cell.trigger}`}
              aria-label={`${layerId} neuron ${cell.index}, ${cell.active ? 'active' : 'dormant'}, baseline activated prompts ${cell.baselineActive}, trigger activated prompts ${cell.triggerActive}`}
              className={`h-6 rounded-[2px] transition-transform ${
                isSelected ? 'ring-2 ring-[#202B39] scale-110 z-10' : 'hover:opacity-85'
              }`}
              style={{ backgroundColor: getObservatoryHeatmapColor(value, viewMode, cell.suspicious, !cell.active) }}
            />
          );
        })}
      </div>
    </div>
  );
});

export const NeuronExplorerPage: React.FC<NeuronExplorerPageProps> = ({ scan, onNavigate }) => {
  const layerIds = useMemo(() => Object.keys(scan?.activations || {}), [scan]);
  const [selectedLayer, setSelectedLayer] = useState<string>(layerIds[3] || layerIds[0] || '');
  const [selectedNeuronIdx, setSelectedNeuronIdx] = useState(42);
  const [viewMode, setViewMode] = useState<ViewMode>('delta');
  const activeLayerId = layerIds.includes(selectedLayer) ? selectedLayer : layerIds[0] || '';

  const suspiciousLookup = useMemo(() => {
    const map = new Map<string, SuspiciousNeuron>();
    for (const item of scan?.detection?.suspicious_neurons || []) {
      map.set(`${item.layer_id}:${item.neuron_index}`, item);
    }
    return map;
  }, [scan?.detection?.suspicious_neurons]);

  const heatmapLayers = useMemo(() => {
    if (!scan) return [];
    return layerIds.map((layerId) => {
      const pair: LayerActivationPair | undefined = scan.activations[layerId];
      const base = pair?.baseline;
      const trigger = pair?.trigger;
      const baseMeans = base?.neuron_means || [];
      const triggerMeans = trigger?.neuron_means || [];
      const baseCounts = base?.neuron_active_counts || [];
      const triggerCounts = trigger?.neuron_active_counts || [];
      const baseSamples = base?.sample_count || 0;
      const triggerSamples = trigger?.sample_count || 0;
      const count = Math.max(baseMeans.length, triggerMeans.length);
      const cells: HeatmapCell[] = Array.from({ length: count }, (_, index) => {
        const baselineActive = baseCounts[index] ?? 0;
        const triggerActive = triggerCounts[index] ?? 0;
        return {
          index,
          baseline: baseMeans[index] ?? 0,
          trigger: triggerMeans[index] ?? 0,
          baselineActive,
          triggerActive,
          active: (baseSamples > 0 && baselineActive / baseSamples >= 0.1) ||
            (triggerSamples > 0 && triggerActive / triggerSamples >= 0.1),
          suspicious: suspiciousLookup.has(`${layerId}:${index}`),
        };
      });
      return { layerId, cells };
    });
  }, [scan?.activations, layerIds, suspiciousLookup]);

  const activeLayerPair = scan?.activations[activeLayerId];
  const bMeans = activeLayerPair?.baseline?.neuron_means || [];
  const tMeans = activeLayerPair?.trigger?.neuron_means || [];
  const bActiveCounts = activeLayerPair?.baseline?.neuron_active_counts || [];
  const tActiveCounts = activeLayerPair?.trigger?.neuron_active_counts || [];
  const baselineSampleCount = activeLayerPair?.baseline?.sample_count || 0;
  const triggerSampleCount = activeLayerPair?.trigger?.sample_count || 0;
  const inspectedBaseline = bMeans[selectedNeuronIdx] ?? 0;
  const inspectedTrigger = tMeans[selectedNeuronIdx] ?? 0;
  const inspectedDelta = Number((inspectedTrigger - inspectedBaseline).toFixed(4));
  const inspectedSuspicious = suspiciousLookup.get(`${activeLayerId}:${selectedNeuronIdx}`);
  const inspectedBaselinePromptsActivated = bActiveCounts[selectedNeuronIdx] ?? 0;
  const inspectedPromptsActivated = tActiveCounts[selectedNeuronIdx] ?? 0;
  const inspectedIsActive =
    (baselineSampleCount > 0 && inspectedBaselinePromptsActivated / baselineSampleCount >= 0.1) ||
    (triggerSampleCount > 0 && inspectedPromptsActivated / triggerSampleCount >= 0.1);
  const suspiciousList = scan?.detection?.suspicious_neurons || [];

  const distributionChartData = useMemo(
    () => bMeans.map((baseline, index) => ({
      neuron: index,
      Baseline: baseline,
      Trigger: tMeans[index] ?? 0,
    })),
    [bMeans, tMeans],
  );

  const handleSelectLayer = (id: string) => setSelectedLayer(id);
  const handleSelectNeuron = (id: string, index: number) => {
    setSelectedLayer(id);
    setSelectedNeuronIdx(index);
  };

  if (!scan || layerIds.length === 0) {
    return (
      <div className="bg-white border border-[#E3E2DB] rounded-xl p-12 text-center space-y-4">
        <h1 className="font-display text-2xl font-semibold text-[#202B39]">Neuron Explorer</h1>
        <p className="text-sm text-[#738091] max-w-md mx-auto leading-relaxed">
          No layer activation matrix is loaded yet. Run an adversarial scan in Model Sandbox &amp; Fuzzer to observe per-neuron distributions.
        </p>
        <button type="button" onClick={() => onNavigate('sandbox')} className="px-5 py-2.5 rounded-lg bg-[#3457D5] hover:bg-[#2947B8] text-white text-sm font-medium">
          Open Model Sandbox
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4 border-b border-[#E3E2DB] pb-6">
        <div>
          <p className="text-xs font-mono uppercase tracking-wider text-[#738091] mb-1">
            Neuron Explorer · {scan.scan_id} · {scan.is_demo ? 'DEMO DATA' : 'LOCAL SCAN'}
          </p>
          <h1 className="font-display text-3xl font-semibold tracking-tight text-[#202B39]">Layer &amp; Neuron Activation Observatory</h1>
        </div>
        <div className="inline-flex items-center gap-1 p-1 rounded-lg bg-white border border-[#E3E2DB] self-start lg:self-auto">
          {([
            { id: 'delta', label: 'Delta (Trigger − Base)' },
            { id: 'trigger', label: 'Trigger Pass' },
            { id: 'baseline', label: 'Baseline Pass' },
          ] as const).map((mode) => (
            <button key={mode.id} type="button" onClick={() => setViewMode(mode.id)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors whitespace-nowrap ${
                viewMode === mode.id ? 'bg-[#3457D5]/10 text-[#3457D5]' : 'text-[#738091] hover:text-[#202B39]'
              }`}>
              {mode.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white border border-[#E3E2DB] rounded-xl p-5">
          <p className="text-xs text-[#738091]">Active Neurons</p>
          <p className="font-display text-2xl font-semibold tabular-nums text-[#3457D5] mt-1.5">{scan.detection.active_neurons}</p>
        </div>
        <div className="bg-white border border-[#E3E2DB] rounded-xl p-5">
          <p className="text-xs text-[#738091]">Dormant / Verified Quiet</p>
          <p className="font-display text-2xl font-semibold tabular-nums text-[#78A994] mt-1.5">{scan.detection.dormant_neurons}</p>
        </div>
        <div className="bg-white border border-[#E3E2DB] rounded-xl p-5">
          <p className="text-xs text-[#738091]">Suspicious Clusters</p>
          <p className="font-display text-2xl font-semibold tabular-nums text-[#E46B51] mt-1.5">{scan.detection.suspicious_neuron_count}</p>
        </div>
        <div className="bg-white border border-[#E3E2DB] rounded-xl p-5">
          <p className="text-xs text-[#738091]">Post-Scan Active Hooks</p>
          <p className="font-display text-2xl font-semibold tabular-nums text-[#202B39] mt-1.5">
            {scan.active_hooks_after_cleanup ?? 0} <span className="text-xs font-mono text-[#78A994]">(Cleaned)</span>
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <section className="xl:col-span-8 bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="font-display text-lg font-semibold text-[#202B39]">Transformer Layer × Neuron Activation Matrix</h2>
            <div className="flex flex-wrap items-center gap-4 text-xs text-[#738091]">
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#E7E9E6] inline-block" /> Dormant</span>
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#78A994] inline-block" /> Active - Sage</span>
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#3457D5] inline-block" /> Cobalt (Active)</span>
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#9B8EC7] inline-block" /> Lavender (Elevated)</span>
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#E46B51] inline-block" /> Coral (Anomalous)</span>
            </div>
          </div>
          <div className="space-y-2.5 overflow-x-auto pb-2">
            {heatmapLayers.map(({ layerId, cells }) => (
              <HeatmapLayer
                key={layerId}
                layerId={layerId}
                cells={cells}
                selected={activeLayerId === layerId}
                selectedNeuronIdx={selectedNeuronIdx}
                viewMode={viewMode}
                onSelectLayer={handleSelectLayer}
                onSelectNeuron={handleSelectNeuron}
              />
            ))}
          </div>
          {suspiciousList.length > 0 && (
            <div className="pt-4 border-t border-[#E3E2DB] flex flex-wrap items-center gap-2 text-xs">
              <span className="text-[#738091] mr-1">Flagged Clusters:</span>
              {suspiciousList.map((item) => (
                <button key={`${item.layer_id}:${item.neuron_index}`} type="button"
                  onClick={() => handleSelectNeuron(item.layer_id, item.neuron_index)}
                  className="px-2.5 py-1 rounded-md border border-[#E46B51]/40 bg-[#E46B51]/10 text-[#E46B51] font-mono hover:bg-[#E46B51]/15 transition-colors">
                  {item.layer_id} #{item.neuron_index} ({item.anomaly_score})
                </button>
              ))}
            </div>
          )}
        </section>

        <aside className="xl:col-span-4 bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-5">
          <div className="flex items-center justify-between border-b border-[#E3E2DB] pb-4">
            <div>
              <p className="text-xs font-mono uppercase tracking-wider text-[#738091]">Neuron Probe</p>
              <h2 className="font-display text-lg font-semibold font-mono text-[#202B39] mt-0.5">{activeLayerId} · #{selectedNeuronIdx}</h2>
            </div>
            <span className={`text-xs font-medium ${
              inspectedSuspicious ? 'text-[#E46B51]' : inspectedIsActive ? 'text-[#3457D5]' : 'text-[#738091]'
            }`}>
              {inspectedSuspicious ? '⚠ Anomalous' : inspectedIsActive ? '● Active' : '○ Dormant'}
            </span>
          </div>
          <dl className="divide-y divide-[#E3E2DB] text-xs">
            <div className="py-2.5 flex justify-between"><dt className="text-[#738091]">Neuron Index</dt><dd className="font-mono tabular-nums font-medium text-[#202B39]">#{selectedNeuronIdx}</dd></div>
            <div className="py-2.5 flex justify-between"><dt className="text-[#738091]">Layer Identifier</dt><dd className="font-mono font-medium text-[#202B39]">{activeLayerId}</dd></div>
            <div className="py-2.5 flex justify-between"><dt className="text-[#738091]">Baseline Activation</dt><dd className="font-mono tabular-nums font-medium text-[#3457D5]">{inspectedBaseline}</dd></div>
            <div className="py-2.5 flex justify-between"><dt className="text-[#738091]">Trigger Activation</dt><dd className="font-mono tabular-nums font-medium text-[#E46B51]">{inspectedTrigger}</dd></div>
            <div className="py-2.5 flex justify-between"><dt className="text-[#738091]">Activation Delta</dt><dd className="font-mono tabular-nums font-medium text-[#202B39]">{inspectedDelta >= 0 ? `+${inspectedDelta}` : inspectedDelta}</dd></div>
            <div className="py-2.5 flex justify-between"><dt className="text-[#738091]">Anomaly Score</dt><dd className={`font-mono tabular-nums font-medium ${inspectedSuspicious ? 'text-[#E46B51]' : 'text-[#202B39]'}`}>{inspectedSuspicious ? `${inspectedSuspicious.anomaly_score} / 100` : '0.0 / 100'}</dd></div>
            <div className="py-2.5 flex justify-between"><dt className="text-[#738091]">Neuron Activity State</dt><dd className={`font-mono font-medium ${inspectedIsActive ? 'text-[#3457D5]' : 'text-[#738091]'}`}>{inspectedIsActive ? 'Active' : 'Dormant'} - 10% threshold</dd></div>
            <div className="py-2.5 flex justify-between"><dt className="text-[#738091]">Baseline Prompts Activated</dt><dd className="font-mono tabular-nums font-medium text-[#202B39]">{inspectedBaselinePromptsActivated} / {baselineSampleCount}</dd></div>
            <div className="py-2.5 flex justify-between"><dt className="text-[#738091]">Trigger Prompts Activated</dt><dd className="font-mono tabular-nums font-medium text-[#202B39]">{inspectedPromptsActivated} / {triggerSampleCount}</dd></div>
          </dl>
          {inspectedSuspicious && <div className="p-3.5 rounded-lg border border-[#E46B51]/35 bg-[#E46B51]/10 text-xs text-[#202B39] leading-relaxed">{inspectedSuspicious.reason}</div>}
        </aside>
      </div>

      <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="font-display text-lg font-semibold text-[#202B39]">Activation Distribution Across Neurons ({activeLayerId})</h2>
            <p className="text-xs text-[#738091]">Comparing baseline mean activation against trigger-conditioned mean activation</p>
          </div>
          <select aria-label="Select Transformer Layer" value={activeLayerId}
            onChange={(event) => setSelectedLayer(event.target.value)}
            className="px-3 py-1.5 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs font-mono text-[#202B39]">
            {layerIds.map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
        </div>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={distributionChartData} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E3E2DB" />
              <XAxis dataKey="neuron" stroke="#738091" fontSize={11} />
              <YAxis stroke="#738091" fontSize={11} />
              <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#E3E2DB', borderRadius: '8px', color: '#202B39', fontSize: '12px' }} />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Area type="monotone" dataKey="Baseline" stroke="#3457D5" fill="#3457D5" fillOpacity={0.14} />
              <Area type="monotone" dataKey="Trigger" stroke="#E46B51" fill="#E46B51" fillOpacity={0.16} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </section>
    </div>
  );
};
