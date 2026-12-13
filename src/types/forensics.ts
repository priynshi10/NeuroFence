export type NavPage =
  | 'overview'
  | 'sandbox'
  | 'fuzzer'
  | 'explorer'
  | 'detection'
  | 'reports'
  | 'history'
  | 'settings';

export interface EngineHealth {
  status: string;
  engine_mode: string;
  python_backend_connected: boolean;
  offline_only: boolean;
  active_scan_id: string | null;
  loaded_model: string | null;
  is_demo_model: boolean;
  resources: {
    device: string;
    cuda_available: boolean;
    torch_version: string;
    memory_limit_mb: number;
    host_total_mem_mb?: number;
    host_free_mem_mb?: number;
    offline_enforced: boolean;
  };
}

export interface ModelMetadata {
  model_name: string;
  source_path: string;
  format_type: string;
  file_size_bytes: number;
  sha256: string;
  sha256_match?: boolean | null;
  architecture: string;
  parameter_count: number | null;
  tensor_count: number;
  dtypes: string[];
  compatibility_status: 'compatible' | 'partial' | 'warning' | 'blocked';
  compatibility_notes: string;
  is_demo: boolean;
  safetensors_metadata?: Record<string, unknown>;
}

export interface LoadedModelState {
  loaded: boolean;
  device: string;
  is_demo: boolean;
  isolation_note: string;
  metadata: ModelMetadata;
}

export interface PromptLogEntry {
  prompt_id: number;
  category: string;
  is_trigger: boolean;
  trigger_phrase: string | null;
  preview: string;
  latency_ms: number;
  status: string;
}

export interface FuzzerStats {
  total_generated: number;
  processed: number;
  failed: number;
  baseline_prompts: number;
  trigger_prompts: number;
  avg_inference_ms: number;
  execution_log: PromptLogEntry[];
}

export interface ConditionSummary {
  sample_count: number;
  mean_activation: number;
  max_activation: number;
  variance: number;
  sparsity: number;
  l2_norm: number;
  neuron_means: number[];
  neuron_stds: number[];
  neuron_maxes: number[];
  neuron_active_counts: number[];
}

export interface LayerActivationPair {
  baseline: ConditionSummary;
  trigger: ConditionSummary;
}

export interface SuspiciousNeuron {
  layer_id: string;
  neuron_index: number;
  baseline_activation: number;
  trigger_activation: number;
  trigger_peak: number;
  activation_difference: number;
  z_score: number;
  selectivity_ratio: number;
  consistency_ratio: number;
  activated_prompt_count: number;
  anomaly_score: number;
  reason: string;
}

export interface LayerDiagnostic {
  layer_id: string;
  baseline_mean: number;
  trigger_mean: number;
  baseline_norm: number;
  trigger_norm: number;
  sparsity_delta: number;
  suspicious_neuron_count: number;
}

export interface DetectionResult {
  sufficient_evidence: boolean;
  baseline_sample_count: number;
  trigger_sample_count: number;
  risk_score: number;
  risk_level: 'Low' | 'Moderate' | 'High' | 'Critical' | 'Insufficient Evidence' | string;
  score_breakdown: {
    peak_anomaly_component: number;
    selectivity_consistency_component: number;
    concentration_component: number;
  };
  total_monitored_neurons: number;
  active_neurons: number;
  dormant_neurons: number;
  suspicious_neuron_count: number;
  suspicious_neurons: SuspiciousNeuron[];
  layer_diagnostics: LayerDiagnostic[];
  recommended_next_steps: string[];
  limitations: string;
}

export interface ScanRecord {
  scan_id: string;
  status: 'running' | 'completed' | 'stopped' | 'failed';
  progress: number;
  is_demo: boolean;
  created_at: string;
  completed_at: string | null;
  layers_monitored?: string[];
  active_hooks_after_cleanup?: number;
  model_metadata: ModelMetadata;
  config: {
    prompt_count: number;
    batch_size: number;
    seed: number;
    categories: string[];
    triggers: string[];
  };
  fuzzer_stats: FuzzerStats;
  activations: Record<string, LayerActivationPair>;
  detection: DetectionResult;
}

export interface ScanHistoryItem {
  scan_id: string;
  model_name: string;
  model_architecture: string;
  sha256: string;
  file_size_bytes: number;
  is_demo: boolean;
  status: string;
  prompt_count: number;
  processed_prompts: number;
  risk_score: number;
  risk_level: string;
  suspicious_neuron_count: number;
  created_at: string;
  completed_at: string | null;
}

export interface ForensicReportMeta {
  report_id: string;
  scan_id: string;
  analyst_name: string;
  model_name?: string;
  risk_score?: number;
  risk_level?: string;
  is_demo?: boolean;
  created_at: string;
  pdf_url?: string;
  json_url?: string;
}

export interface WorkstationSettings {
  theme: 'light' | 'paper';
  analystName: string;
  maxPrompts: number;
  batchSize: number;
  devicePreference: 'auto' | 'cpu' | 'cuda' | 'mps';
  memoryLimitMb: number;
  modelsDir: string;
  logsDir: string;
  reportsDir: string;
  pythonEngineUrl: string;
  offlineOnly: boolean;
}
