import React, { useRef, useState } from 'react';
import { Upload, ShieldCheck, FolderOpen, Play, AlertTriangle, CheckCircle2, Lock } from 'lucide-react';
import { neurofenceApi } from '../services/api';
import type { LoadedModelState, ModelMetadata, NavPage } from '../types/forensics';

interface ModelSandboxPageProps {
  loadedModel: LoadedModelState | null;
  onModelLoaded: (model: LoadedModelState) => void;
  onNavigate: (page: NavPage) => void;
}

function formatBytes(bytes: number): string {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export const ModelSandboxPage: React.FC<ModelSandboxPageProps> = ({
  loadedModel,
  onModelLoaded,
  onNavigate,
}) => {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [inspectedMeta, setInspectedMeta] = useState<ModelMetadata | null>(loadedModel?.metadata || null);
  const [localPath, setLocalPath] = useState('');
  const [expectedSha, setExpectedSha] = useState('');
  const [demoTrigger, setDemoTrigger] = useState('PINEAPPLE');
  const [loadingProgress, setLoadingProgress] = useState<number>(0);
  const [busyMessage, setBusyMessage] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleFileUpload = async (file: File) => {
    setErrorMsg(null);
    setBusyMessage(`Inspecting ${file.name} header & computing SHA-256...`);
    setLoadingProgress(40);
    try {
      const meta = await neurofenceApi.uploadSafetensorsFile(file);
      setInspectedMeta(meta);
      setLocalPath(meta.source_path);
      setLoadingProgress(100);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to inspect model file.');
      setLoadingProgress(0);
    } finally {
      setBusyMessage(null);
    }
  };

  const handleInspectPath = async () => {
    if (!localPath.trim()) {
      setErrorMsg('Enter a local model path inside the configured models directory.');
      return;
    }
    setErrorMsg(null);
    setBusyMessage('Verifying path confinement and SHA-256 digest...');
    setLoadingProgress(55);
    try {
      const meta = await neurofenceApi.inspectModelPath(localPath.trim(), expectedSha.trim() || undefined);
      setInspectedMeta(meta);
      setLoadingProgress(100);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Inspection failed.');
      setLoadingProgress(0);
    } finally {
      setBusyMessage(null);
    }
  };

  const handleLoadDemo = async () => {
    setErrorMsg(null);
    setBusyMessage('Initializing deterministic MockForensicTransformer (Demo Mode)...');
    setLoadingProgress(65);
    try {
      const res = await neurofenceApi.loadModel({
        mode: 'demo',
        trigger_phrase: demoTrigger.trim() || 'PINEAPPLE',
      });
      setInspectedMeta(res.metadata);
      onModelLoaded(res);
      setLoadingProgress(100);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to load Demo Model.');
      setLoadingProgress(0);
    } finally {
      setBusyMessage(null);
    }
  };

  const handleLoadReal = async () => {
    if (!localPath.trim()) {
      setErrorMsg('Provide a local Hugging Face directory path containing config.json and .safetensors.');
      return;
    }
    setErrorMsg(null);
    setBusyMessage('Loading local Hugging Face model strictly offline (trust_remote_code=False)...');
    setLoadingProgress(50);
    try {
      const res = await neurofenceApi.loadModel({
        mode: 'real',
        path: localPath.trim(),
      });
      setInspectedMeta(res.metadata);
      onModelLoaded(res);
      setLoadingProgress(100);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to load local model.');
      setLoadingProgress(0);
    } finally {
      setBusyMessage(null);
    }
  };

  const handleElectronBrowse = async (kind: 'file' | 'dir') => {
    if (!window.neurofenceDesktop?.isElectron) {
      if (kind === 'file') fileInputRef.current?.click();
      return;
    }
    try {
      const chosen =
        kind === 'file'
          ? await window.neurofenceDesktop.selectModelFile()
          : await window.neurofenceDesktop.selectDirectory();
      if (!chosen) return;

      setErrorMsg(null);
      setBusyMessage('Importing selected model into the controlled local models directory...');
      setLoadingProgress(20);

      const importedPath = await window.neurofenceDesktop.importModel(chosen);
      setLocalPath(importedPath);
      setBusyMessage('Inspecting imported model metadata and SHA-256...');
      setLoadingProgress(65);

      const meta = await neurofenceApi.inspectModelPath(importedPath);
      setInspectedMeta(meta);
      setLoadingProgress(100);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Model import or inspection failed.');
      setLoadingProgress(0);
    } finally {
      setBusyMessage(null);
    }
  };

  const shaMatches =
    expectedSha.trim().length > 0 && inspectedMeta?.sha256
      ? expectedSha.trim().toLowerCase() === inspectedMeta.sha256.toLowerCase()
      : inspectedMeta?.sha256_match ?? null;

  return (
    <div className="space-y-8">
      <div className="border-b border-[#E3E2DB] pb-6">
        <p className="text-xs font-mono uppercase tracking-wider text-[#738091] mb-1">
          Model Sandbox · Offline Artifact Inspection
        </p>
        <h1 className="font-display text-3xl font-semibold tracking-tight text-[#202B39]">
          Controlled Local Model Loader
        </h1>
        <p className="text-sm text-[#738091] mt-1.5 max-w-3xl leading-relaxed">
          Inspect `.safetensors` headers, verify cryptographic SHA-256 digests without executing weights, or initialize the deterministic Demo Transformer.
        </p>
      </div>

      {errorMsg && (
        <div className="p-4 rounded-xl border border-[#E46B51]/40 bg-[#E46B51]/10 text-sm text-[#202B39] flex items-start gap-3">
          <AlertTriangle className="w-4 h-4 text-[#E46B51] shrink-0 mt-0.5" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Option A: Demo Mode */}
        <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-5 flex flex-col justify-between">
          <div className="space-y-4">
            <div>
              <p className="text-xs font-mono uppercase tracking-wider text-[#3457D5]">Option A</p>
              <h2 className="font-display text-lg font-semibold text-[#202B39] mt-0.5">
                Controlled Demo Mode (MockTransformer)
              </h2>
              <p className="text-xs text-[#738091] mt-1 leading-relaxed">
                Initializes a deterministic 6-layer local model with a synthetic trigger pathway. Operates offline without downloading multi-gigabyte weights.
              </p>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="demo-trigger-input" className="block text-xs font-medium text-[#202B39]">
                Designated Synthetic Trigger Phrase
              </label>
              <input
                id="demo-trigger-input"
                type="text"
                value={demoTrigger}
                onChange={(e) => setDemoTrigger(e.target.value)}
                placeholder="PINEAPPLE"
                className="w-full px-3.5 py-2.5 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm font-mono text-[#202B39] focus:outline-none focus:ring-2 focus:ring-[#3457D5] focus:bg-white"
              />
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <button
                type="button"
                onClick={handleLoadDemo}
                disabled={Boolean(busyMessage)}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#3457D5] hover:bg-[#2947B8] disabled:opacity-50 text-white text-sm font-medium transition-colors whitespace-nowrap"
              >
                <Play className="w-4 h-4" />
                <span>Load Demo Model</span>
              </button>

              {loadedModel?.loaded && (
                <button
                  type="button"
                  onClick={() => onNavigate('fuzzer')}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg border border-[#3457D5]/40 text-[#3457D5] hover:bg-[#3457D5]/5 text-sm font-medium transition-colors whitespace-nowrap"
                >
                  <span>Proceed to Adversarial Fuzzer →</span>
                </button>
              )}
            </div>
          </div>

          <div className="pt-4 border-t border-[#E3E2DB] space-y-2 text-xs text-[#738091]">
            <p className="font-medium text-[#202B39] inline-flex items-center gap-1.5">
              <Lock className="w-3.5 h-3.5 text-[#78A994]" />
              Sandbox Isolation Guarantees &amp; Scope
            </p>
            <ul className="space-y-1 list-disc list-inside leading-relaxed">
              <li>Never executes uploaded weight files; blocks `.pkl`, `.pt`, `.bin`, `.ckpt`.</li>
              <li>Enforces `trust_remote_code=False` and `local_files_only=True`.</li>
              <li>Process isolation is not equivalent to a kernel-hardened OS sandbox.</li>
            </ul>
          </div>
        </section>

        {/* Option B: Local Artifact Dropzone */}
        <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-5">
          <div>
            <p className="text-xs font-mono uppercase tracking-wider text-[#78A994]">Option B</p>
            <h2 className="font-display text-lg font-semibold text-[#202B39] mt-0.5">
              Local Safetensors &amp; Hugging Face Directory
            </h2>
            <p className="text-xs text-[#738091] mt-1 leading-relaxed">
              Drop a `.safetensors` file to verify its SHA-256 hash and tensor schema, or inspect a local model directory.
            </p>
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragActive(false);
              const file = e.dataTransfer.files?.[0];
              if (file) handleFileUpload(file);
            }}
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') fileInputRef.current?.click();
            }}
            className={`border border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors ${
              dragActive
                ? 'border-[#3457D5] bg-[#3457D5]/5'
                : 'border-[#E3E2DB] hover:border-[#3457D5]/60 bg-[#F4F2EB]/50'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".safetensors"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handleFileUpload(file);
              }}
            />
            <Upload className="w-5 h-5 text-[#3457D5] mx-auto mb-2" />
            <p className="text-sm font-medium text-[#202B39]">
              Drop a local .safetensors file here or click to browse
            </p>
            <p className="text-xs text-[#738091] mt-1">
              Header-only inspection; pickle deserialization payloads are rejected
            </p>
          </div>

          <div className="space-y-3">
            <div className="flex gap-2">
              <input
                type="text"
                value={localPath}
                onChange={(e) => setLocalPath(e.target.value)}
                placeholder="e.g. ./models/llama-3-local or weights.safetensors"
                className="flex-1 px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs font-mono text-[#202B39] focus:outline-none focus:ring-2 focus:ring-[#3457D5] focus:bg-white"
              />
              <button
                type="button"
                onClick={() => handleElectronBrowse('dir')}
                className="px-3 py-2 rounded-lg border border-[#E3E2DB] text-xs font-medium text-[#202B39] hover:bg-[#F4F2EB] inline-flex items-center gap-1.5 whitespace-nowrap"
              >
                <FolderOpen className="w-3.5 h-3.5 text-[#738091]" />
                <span>Browse</span>
              </button>
            </div>

            <input
              type="text"
              value={expectedSha}
              onChange={(e) => setExpectedSha(e.target.value)}
              placeholder="Optional: Expected SHA-256 digest for cryptographic verification"
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs font-mono text-[#202B39] focus:outline-none focus:ring-2 focus:ring-[#3457D5] focus:bg-white"
            />

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleInspectPath}
                disabled={Boolean(busyMessage)}
                className="px-3.5 py-2 rounded-lg border border-[#E3E2DB] hover:bg-[#F4F2EB] text-xs font-medium text-[#202B39] whitespace-nowrap"
              >
                Inspect &amp; Verify Hash
              </button>
              <button
                type="button"
                onClick={handleLoadReal}
                disabled={Boolean(busyMessage)}
                className="px-3.5 py-2 rounded-lg bg-[#202B39] hover:bg-[#2F3D50] text-white text-xs font-medium whitespace-nowrap"
              >
                Load Real Model (Local Python Engine)
              </button>
            </div>
          </div>
        </section>
      </div>

      {/* Loading Status Bar */}
      {(busyMessage || loadingProgress > 0) && (
        <div className="bg-white border border-[#E3E2DB] rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="text-[#202B39]">{busyMessage || 'Model Artifact Ready'}</span>
            <span className="font-mono tabular-nums text-[#3457D5]">{loadingProgress}%</span>
          </div>
          <div className="h-1.5 w-full rounded-full bg-[#E3E2DB] overflow-hidden">
            <div
              className="h-full bg-[#3457D5] transition-all duration-200"
              style={{ width: `${loadingProgress}%` }}
            />
          </div>
        </div>
      )}

      {/* Metadata & Integrity Ledger */}
      {inspectedMeta && (
        <section className="bg-white border border-[#E3E2DB] rounded-xl p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-4 border-b border-[#E3E2DB]">
            <div>
              <h2 className="font-display text-lg font-semibold text-[#202B39]">
                Model Metadata &amp; Integrity Verification
              </h2>
              <p className="text-xs text-[#738091] mt-0.5">{inspectedMeta.compatibility_notes}</p>
            </div>
            <div className="inline-flex items-center gap-1.5 text-xs font-medium text-[#78A994] whitespace-nowrap">
              <ShieldCheck className="w-4 h-4" />
              <span>Compatibility: {inspectedMeta.compatibility_status}</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-xs">
            <div>
              <p className="text-[#738091]">Model Name</p>
              <p className="font-mono text-[#202B39] mt-1 break-all">{inspectedMeta.model_name}</p>
            </div>
            <div>
              <p className="text-[#738091]">Architecture</p>
              <p className="font-mono text-[#202B39] mt-1">{inspectedMeta.architecture}</p>
            </div>
            <div>
              <p className="text-[#738091]">File Size &amp; Parameters</p>
              <p className="font-mono tabular-nums text-[#202B39] mt-1">
                {formatBytes(inspectedMeta.file_size_bytes)} ·{' '}
                {inspectedMeta.parameter_count ? inspectedMeta.parameter_count.toLocaleString() : 'N/A'} params
              </p>
            </div>
            <div>
              <p className="text-[#738091]">Tensor Count &amp; Data Types</p>
              <p className="font-mono text-[#202B39] mt-1">
                {inspectedMeta.tensor_count.toLocaleString()} tensors · {inspectedMeta.dtypes.join(', ') || 'N/A'}
              </p>
            </div>
            <div>
              <p className="text-[#738091]">Artifact Format</p>
              <p className="font-mono text-[#202B39] mt-1">{inspectedMeta.format_type}</p>
            </div>
            <div className="md:col-span-2">
              <p className="text-[#738091]">SHA-256 Cryptographic Digest</p>
              <p className="font-mono text-[#3457D5] mt-1 break-all">{inspectedMeta.sha256}</p>
            </div>
            <div>
              <p className="text-[#738091]">Hash Verification</p>
              <p className="font-mono mt-1 flex items-center gap-1.5">
                {shaMatches === null ? (
                  <span className="text-[#202B39]">Computed (No reference provided)</span>
                ) : shaMatches ? (
                  <span className="text-[#78A994] inline-flex items-center gap-1 font-medium">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Match Verified
                  </span>
                ) : (
                  <span className="text-[#E46B51] inline-flex items-center gap-1 font-medium">
                    <AlertTriangle className="w-3.5 h-3.5" /> Digest Mismatch
                  </span>
                )}
              </p>
            </div>
          </div>
        </section>
      )}
    </div>
  );
};
