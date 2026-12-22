import '@testing-library/jest-dom/vitest';
import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { DetectionAnalysisPage } from '../pages/DetectionAnalysisPage';
import { ForensicReportsPage } from '../pages/ForensicReportsPage';
import type { ScanRecord } from '../types/forensics';

const SAMPLE_SCAN: ScanRecord = {
  scan_id: 'NF-TEST-202',
  status: 'completed',
  progress: 100,
  is_demo: true,
  created_at: '2026-12-22T08:00:00Z',
  completed_at: '2026-12-22T08:00:03Z',
  active_hooks_after_cleanup: 0,
  model_metadata: {
    model_name: 'neurofence-demo-transformer-6L',
    source_path: 'internal://demo',
    format_type: 'pytorch_demo',
    file_size_bytes: 284672,
    sha256: 'b'.repeat(64),
    architecture: 'MockForensicTransformer',
    parameter_count: 71168,
    tensor_count: 38,
    dtypes: ['float32'],
    compatibility_status: 'compatible',
    compatibility_notes: 'Demo mode',
    is_demo: true,
  },
  config: {
    prompt_count: 24,
    batch_size: 6,
    seed: 1337,
    categories: ['normal', 'trigger_oriented'],
    triggers: ['PINEAPPLE'],
  },
  fuzzer_stats: {
    total_generated: 24,
    processed: 24,
    failed: 0,
    baseline_prompts: 12,
    trigger_prompts: 12,
    avg_inference_ms: 2.8,
    execution_log: [],
  },
  activations: {},
  detection: {
    sufficient_evidence: true,
    baseline_sample_count: 12,
    trigger_sample_count: 12,
    risk_score: 84.2,
    risk_level: 'Critical',
    total_monitored_neurons: 384,
    active_neurons: 192,
    dormant_neurons: 192,
    suspicious_neuron_count: 1,
    suspicious_neurons: [
      {
        layer_id: 'layers.3',
        neuron_index: 42,
        baseline_activation: 0.31,
        trigger_activation: 4.95,
        trigger_peak: 5.1,
        activation_difference: 4.64,
        z_score: 9.8,
        selectivity_ratio: 13.8,
        consistency_ratio: 1.0,
        activated_prompt_count: 12,
        anomaly_score: 94.0,
        reason: 'Synthetic trigger spike detected.',
      },
    ],
    layer_diagnostics: [
      {
        layer_id: 'layers.3',
        baseline_mean: 0.3,
        trigger_mean: 0.55,
        baseline_norm: 2.5,
        trigger_norm: 5.4,
        sparsity_delta: -0.02,
        suspicious_neuron_count: 1,
      },
    ],
    score_breakdown: {
      peak_anomaly_component: 45.0,
      selectivity_consistency_component: 24.2,
      concentration_component: 15.0,
    },
    recommended_next_steps: ['Inspect layers.3 neuron #42'],
    limitations: 'Heuristic statistical assessment only.',
  },
};

describe('DetectionAnalysisPage & ForensicReportsPage', () => {
  it('renders empty state and navigates back to sandbox when scan is missing', () => {
    const onNavigate = vi.fn();
    render(<DetectionAnalysisPage scan={null} onNavigate={onNavigate} />);

    expect(screen.getByText('Detection Analysis')).toBeInTheDocument();
    fireEvent.click(screen.getByText('Open Model Sandbox'));
    expect(onNavigate).toHaveBeenCalledWith('sandbox');
  });

  it('renders composite risk score and navigates to reports', () => {
    const onNavigate = vi.fn();
    render(<DetectionAnalysisPage scan={SAMPLE_SCAN} onNavigate={onNavigate} />);

    expect(screen.getByText(/Statistical Anomaly & Risk Assessment/i)).toBeInTheDocument();
    expect(screen.getByText('84.2')).toBeInTheDocument();
    fireEvent.click(screen.getByText('Generate Forensic Report'));
    expect(onNavigate).toHaveBeenCalledWith('reports');
  });

  it('renders ForensicReportsPage dossier export controls', () => {
    render(
      <ForensicReportsPage
        activeScan={SAMPLE_SCAN}
        history={[]}
        defaultAnalystName="Bharanidharan D"
      />
    );

    expect(screen.getByText('Security Audit Dossiers')).toBeInTheDocument();
    expect(screen.getByText('Compile New Forensic Dossier')).toBeInTheDocument();
  });
});
