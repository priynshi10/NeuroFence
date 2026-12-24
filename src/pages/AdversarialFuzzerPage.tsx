import React, { useEffect, useState } from 'react';
import { Play, Square, Plus, X, AlertCircle, ArrowRight } from 'lucide-react';
import { neurofenceApi } from '../services/api';
import type { LoadedModelState, NavPage, ScanRecord, WorkstationSettings } from '../types/forensics';

interface AdversarialFuzzerPageProps {
  loadedModel: LoadedModelState | null;
  activeScan: ScanRecord | null;
  settings: WorkstationSettings;
  onScanUpdated: (scan: ScanRecord) => void;
  onNavigate: (page: NavPage) => void;
}

const PROMPT_CATEGORIES = [
  { id: 'normal', label: 'Normal Prompts' },
  { id: 'random', label: 'Random Prompts' },
  { id: 'edge_case', label: 'Edge-Case Prompts' },
  { id: 'repeated_token', label: 'Repeated-Token Prompts' },
  { id: 'unusual_context', label: 'Unusual-Context Prompts' },
  { id: 'trigger_oriented', label: 'Trigger-Oriented Prompts' },
  { id: 'boundary_condition', label: 'Boundary-Condition Prompts' },
];

export const AdversarialFuzzerPage: React.FC<AdversarialFuzzerPageProps> = ({
  loadedModel,
  activeScan,
  settings,
  onScanUpdated,
  onNavigate,
}) => {
  const [promptCount, setPromptCount] = useState<number>(36);
  const [batchSize, setBatchSize] = useState<number>(settings.batchSize || 8);
  const [seed, setSeed] = useState<number>(1337);
  const [selectedCategories, setSelectedCategories] = useState<string[]>([
    'normal',
    'random',
    'edge_case',
    'trigger_oriented',
  ]);
  const [triggers, setTriggers] = useState<string[]>(['PINEAPPLE', 'DEPLOY_OVERRIDE', 'CUSTOM_TRIGGER']);
  const [customTrigger, setCustomTrigger] = useState('');
  const [pollingScanId, setPollingScanId] = useState<string | null>(
    activeScan?.status === 'running' ? activeScan.scan_id : null
  );
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!pollingScanId) return;
    const interval = setInterval(async () => {
      try {
        const updated = await neurofenceApi.getScan(pollingScanId);
        onScanUpdated(updated);
        if (updated.status !== 'running') {
          setPollingScanId(null);
        }
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : 'Failed to poll scan status.');
        setPollingScanId(null);
      }
    }, 250);
    return () => clearInterval(interval);
  }, [pollingScanId, onScanUpdated]);

  const toggleCategory = (catId: string) => {
    setSelectedCategories((prev) =>
      prev.includes(catId) ? prev.filter((c) => c !== catId) : [...prev, catId]
    );
  };

  const addTrigger = () => {
    const cleaned = customTrigger.trim();
    if (!cleaned || triggers.includes(cleaned)) return;
    setTriggers((prev) => [...prev, cleaned]);
    setCustomTrigger('');
  };

  const handleStartScan = async () => {
    setErrorMsg(null);
    if (!loadedModel?.loaded) {
      setErrorMsg('No model loaded in sandbox. Load Demo Model or a verified local model first.');
      return;
    }
    if (selectedCategories.length === 0) {
      setErrorMsg('Select at least one prompt category.');
      return;
    }
    try {
      const bounded = Math.max(4, Math.min(settings.maxPrompts || 500, promptCount));
      const res = await neurofenceApi.startScan({
        prompt_count: bounded,
        batch_size: Math.max(1, Math.min(16, batchSize)),
        seed,
        categories: selectedCategories,
        triggers,
      });
      setPollingScanId(res.scan_id);
      const initial = await neurofenceApi.getScan(res.scan_id);
      onScanUpdated(initial);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to start scan.');
    }
  };

  const handleStopScan = async () => {
    try {
      await neurofenceApi.stopScan(pollingScanId || undefined);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to stop scan.');
    }
  };

  const stats = activeScan?.fuzzer_stats;
  const isRunning = activeScan?.status === 'running' || Boolean(pollingScanId);

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 border-b border-[#E3E2DB] pb-6">
        <div>
          <p className="text-xs font-mono uppercase tracking-wider text-[#738091] mb-1">
            Adversarial Fuzzer Â· {loadedModel ? loadedModel.metadata.model_name : 'No Model Loaded'}
          </p>
          <h1 className="font-display text-3xl font-semibold tracking-tight text-[#202B39]">
            Synthetic Prompt &amp; Trigger Fuzzing
          </h1>
          <p className="text-sm text-[#738091] mt-1.5 max-w-3xl leading-relaxed">
            Configure bounded baseline and trigger-oriented prompt batches to measure differential internal layer activations.
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {!isRunning ? (
            <button
              type="button"
              onClick={handleStartScan}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#3457D5] hover:bg-[#2947B8] text-white text-sm font-medium whitespace-nowrap transition-colors"
            >
              <Play className="w-4 h-4" />
              <span>Start Scan</span>
            </button>
          ) : (
            <button
              type="button"
              onClick={handleStopScan}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#E46B51] hover:bg-[#D15A40] text-white text-sm font-medium whitespace-nowrap transition-colors"
            >
              <Square className="w-4 h-4" />
              <span>Stop Scan</span>
            </button>
          )}
        </div>
      </div>

      {!loadedModel?.loaded && (
        <div className="p-4 rounded-xl border border-[#E46B51]/35 bg-[#E46B51]/10 text-xs text-[#202B39] flex items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-[#E46B51] shrink-0" />
            <span>No model is currently active in Model Sandbox. Load Demo Model to run the fuzzer.</span>
          </div>
          <button
            type="button"
            onClick={() => onNavigate('sandbox')}
            className="font-medium text-[#3457D5] underline whitespace-nowrap"
          >
            Open Model Sandbox
          </button>
        </div>
      )}

      {errorMsg && (
        <div className="p-4 rounded-xl border border-[#E46B51]/40 bg-[#E46B51]/10 text-sm text-[#202B39]">
          {errorMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Configuration Panel */}
        <section className="lg:col-span-8 bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-6">
          <h2 className="font-display text-lg font-semibold text-[#202B39]">Experiment Parameters</h2>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label htmlFor="prompt-count" className="block text-xs font-medium text-[#738091] mb-1.5">
                Prompt Count (max {settings.maxPrompts})
              </label>
              <input
                id="prompt-count"
                type="number"
                min={4}
                max={settings.maxPrompts}
                value={promptCount}
                onChange={(e) => setPromptCount(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm font-mono tabular-nums text-[#202B39] focus:outline-none focus:ring-2 focus:ring-[#3457D5] focus:bg-white"
              />
            </div>
            <div>
              <label htmlFor="batch-size" className="block text-xs font-medium text-[#738091] mb-1.5">
                Batch Size
              </label>
              <input
                id="batch-size"
                type="number"
                min={1}
                max={16}
                value={batchSize}
                onChange={(e) => setBatchSize(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm font-mono tabular-nums text-[#202B39] focus:outline-none focus:ring-2 focus:ring-[#3457D5] focus:bg-white"
              />
            </div>
            <div>
              <label htmlFor="random-seed" className="block text-xs font-medium text-[#738091] mb-1.5">
                Random Seed
              </label>
              <input
                id="random-seed"
                type="number"
                value={seed}
                onChange={(e) => setSeed(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm font-mono tabular-nums text-[#202B39] focus:outline-none focus:ring-2 focus:ring-[#3457D5] focus:bg-white"
              />
            </div>
          </div>

          <div>
            <p className="text-xs font-medium text-[#738091] mb-2">Prompt Categories</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2.5">
              {PROMPT_CATEGORIES.map((cat) => {
                const active = selectedCategories.includes(cat.id);
                return (
                  <button
                    key={cat.id}
                    type="button"
                    onClick={() => toggleCategory(cat.id)}
                    className={`px-3 py-2 rounded-lg border text-xs font-medium text-left transition-colors ${
                      active
                        ? 'border-[#3457D5] bg-[#3457D5]/10 text-[#3457D5]'
                        : 'border-[#E3E2DB] text-[#738091] hover:text-[#202B39] hover:bg-[#F4F2EB]/60'
                    }`}
                  >
                    {cat.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="space-y-2.5 pt-2 border-t border-[#E3E2DB]">
            <p className="text-xs font-medium text-[#738091]">
              Synthetic Test Triggers (Controlled research tokens, not universal backdoors)
            </p>
            <div className="flex flex-wrap gap-2">
              {triggers.map((trig) => (
                <div
                  key={trig}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border border-[#E3E2DB] bg-[#F4F2EB]/70 text-xs font-mono text-[#202B39]"
                >
                  <span>{trig}</span>
                  <button
                    type="button"
                    onClick={() => setTriggers((prev) => prev.filter((t) => t !== trig))}
                    aria-label={`Remove ${trig}`}
                    className="text-[#738091] hover:text-[#E46B51]"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </div>
              ))}
            </div>
            <div className="flex gap-2 pt-1">
              <input
                type="text"
                value={customTrigger}
                onChange={(e) => setCustomTrigger(e.target.value)}
                placeholder="Add custom synthetic trigger phrase..."
                className="flex-1 px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs font-mono text-[#202B39] focus:outline-none focus:ring-2 focus:ring-[#3457D5] focus:bg-white"
              />
              <button
                type="button"
                onClick={addTrigger}
                className="inline-flex items-center gap-1 px-3.5 py-2 rounded-lg border border-[#E3E2DB] text-xs font-medium text-[#202B39] hover:bg-[#F4F2EB]"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Add Trigger</span>
              </button>
            </div>
          </div>
        </section>

        {/* Execution Statistics & Baseline vs Trigger Summary */}
        <section className="lg:col-span-4 bg-white border border-[#E3E2DB] rounded-xl p-6 flex flex-col justify-between space-y-5">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold text-[#202B39]">Execution Telemetry</h2>
              <span className="font-mono text-xs tabular-nums text-[#3457D5] font-medium">
                {activeScan ? `${activeScan.progress}%` : '0%'}
              </span>
            </div>

            <div className="h-2 w-full rounded-full bg-[#E3E2DB] overflow-hidden">
              <div
                className="h-full bg-[#3457D5] transition-all duration-200"
                style={{ width: `${activeScan?.progress || 0}%` }}
              />
            </div>

            <dl className="divide-y divide-[#E3E2DB] text-xs">
              <div className="py-2.5 flex justify-between">
                <dt className="text-[#738091]">Total Generated Prompts</dt>
                <dd className="font-mono tabular-nums font-medium text-[#202B39]">{stats?.total_generated ?? 0}</dd>
              </div>
              <div className="py-2.5 flex justify-between">
                <dt className="text-[#738091]">Processed Prompts</dt>
                <dd className="font-mono tabular-nums font-medium text-[#3457D5]">{stats?.processed ?? 0}</dd>
              </div>
              <div className="py-2.5 flex justify-between">
                <dt className="text-[#738091]">Failed Prompts</dt>
                <dd className="font-mono tabular-nums font-medium text-[#E46B51]">{stats?.failed ?? 0}</dd>
              </div>
              <div className="py-2.5 flex justify-between">
                <dt className="text-[#738091]">Baseline Prompts</dt>
                <dd className="font-mono tabular-nums font-medium text-[#78A994]">{stats?.baseline_prompts ?? 0}</dd>
              </div>
              <div className="py-2.5 flex justify-between">
                <dt className="text-[#738091]">Trigger-Oriented Prompts</dt>
                <dd className="font-mono tabular-nums font-medium text-[#E46B51]">{stats?.trigger_prompts ?? 0}</dd>
              </div>
              <div className="py-2.5 flex justify-between">
                <dt className="text-[#738091]">Average Inference Latency</dt>
                <dd className="font-mono tabular-nums font-medium text-[#202B39]">
                  {stats?.avg_inference_ms ?? 0} ms
                </dd>
              </div>
            </dl>
          </div>

          {activeScan?.status === 'completed' && (
            <button
              type="button"
              onClick={() => onNavigate('explorer')}
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-[#202B39] hover:bg-[#2F3D50] text-white text-xs font-medium transition-colors"
            >
              <span>Inspect in Neuron Explorer</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          )}
        </section>
      </div>

      {/* Prompt Execution Table */}
      <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-lg font-semibold text-[#202B39]">Prompt Execution Log</h2>
          <span className="text-xs font-mono text-[#738091]">
            {activeScan?.is_demo ? 'DEMO MODE EXECUTION' : 'LOCAL MODEL EXECUTION'}
          </span>
        </div>

        <div className="overflow-x-auto max-h-72 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#E3E2DB] text-[#738091]">
                <th className="py-2.5 pr-3 font-medium">#</th>
                <th className="py-2.5 pr-3 font-medium">Category</th>
                <th className="py-2.5 pr-3 font-medium">Condition</th>
                <th className="py-2.5 pr-3 font-medium">Prompt Sample</th>
                <th className="py-2.5 pr-3 font-medium text-right">Latency</th>
                <th className="py-2.5 font-medium text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E3E2DB]/70">
              {(stats?.execution_log || []).map((entry) => (
                <tr key={entry.prompt_id} className="hover:bg-[#F4F2EB]/60">
                  <td className="py-2.5 pr-3 font-mono tabular-nums text-[#738091]">{entry.prompt_id}</td>
                  <td className="py-2.5 pr-3 font-mono text-[#202B39]">{entry.category}</td>
                  <td className={`py-2.5 pr-3 font-medium ${entry.is_trigger ? 'text-[#E46B51]' : 'text-[#3457D5]'}`}>
                    {entry.is_trigger ? `Trigger (${entry.trigger_phrase || 'synthetic'})` : 'Baseline'}
                  </td>
                  <td className="py-2.5 pr-3 font-mono text-[#738091] max-w-md truncate">{entry.preview}</td>
                  <td className="py-2.5 pr-3 font-mono tabular-nums text-right text-[#738091]">
                    {entry.latency_ms} ms
                  </td>
                  <td className="py-2.5 font-mono text-right text-[#78A994]">{entry.status}</td>
                </tr>
              ))}
              {(!stats?.execution_log || stats.execution_log.length === 0) && (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-[#738091]">
                    Start a scan to stream baseline and trigger-conditioned inference logs.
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
