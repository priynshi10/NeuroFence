import '@testing-library/jest-dom/vitest';
import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { NeuronExplorerPage } from '../pages/NeuronExplorerPage';
import { ScanHistoryPage } from '../pages/ScanHistoryPage';
import { WorkstationLayout } from '../layouts/WorkstationLayout';
import type { ScanHistoryItem, ScanRecord } from '../types/forensics';

const MOCK_SCAN: ScanRecord = {
  scan_id: 'NF-TEST-100',
  status: 'completed',
  progress: 100,
  is_demo: true,
  created_at: '2026-12-13T08:00:00Z',
  completed_at: '2026-12-13T08:00:04Z',
  active_hooks_after_cleanup: 0,
  model_metadata: {
    model_name: 'neurofence-demo-transformer-6L',
    source_path: 'internal://demo',
    format_type: 'pytorch_demo',
    file_size_bytes: 284672,
    sha256: 'a'.repeat(64),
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
    batch_size: 8,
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
    avg_inference_ms: 3.5,
    execution_log: [],
  },
  activations: {
    'layers.3': {
      baseline: {
        sample_count: 12,
        mean_activation: 0.3,
        max_activation: 0.6,
        variance: 0.01,
        sparsity: 0.2,
        l2_norm: 2.5,
        neuron_means: Array.from({ length: 48 }, (_, i) => (i === 42 ? 0.31 : 0.28)),
        neuron_stds: Array.from({ length: 48 }, () => 0.08),
        neuron_maxes: Array.from({ length: 48 }, () => 0.5),
        neuron_active_counts: Array.from({ length: 48 }, () => 8),
      },
      trigger: {
        sample_count: 12,
        mean_activation: 0.55,
        max_activation: 5.0,
        variance: 0.05,
        sparsity: 0.18,
        l2_norm: 5.4,
        neuron_means: Array.from({ length: 48 }, (_, i) => (i === 42 ? 4.95 : 0.29)),
        neuron_stds: Array.from({ length: 48 }, () => 0.09),
        neuron_maxes: Array.from({ length: 48 }, (_, i) => (i === 42 ? 5.1 : 0.52)),
        neuron_active_counts: Array.from({ length: 48 }, (_, i) => (i === 42 ? 12 : 8)),
      },
    },
  },
  detection: {
    sufficient_evidence: true,
    baseline_sample_count: 12,
    trigger_sample_count: 12,
    risk_score: 78.5,
    risk_level: 'Critical',
    score_breakdown: {
      peak_anomaly_component: 45,
      selectivity_consistency_component: 18.5,
      concentration_component: 15,
    },
    total_monitored_neurons: 48,
    active_neurons: 46,
    dormant_neurons: 2,
    suspicious_neuron_count: 1,
    suspicious_neurons: [
      {
        layer_id: 'layers.3',
        neuron_index: 42,
        baseline_activation: 0.31,
        trigger_activation: 4.95,
        trigger_peak: 5.1,
        activation_difference: 4.64,
        z_score: 12.1,
        selectivity_ratio: 13.89,
        consistency_ratio: 1.0,
        activated_prompt_count: 12,
        anomaly_score: 92.4,
        reason: 'Neuron #42 in layers.3 spiked under PINEAPPLE trigger.',
      },
    ],
    layer_diagnostics: [],
    recommended_next_steps: ['Inspect neuron #42.'],
    limitations: 'Heuristic assessment only.',
  },
};

describe('NeuroFence Workstation Components', () => {
  it('renders sidebar navigation and triggers page switching', () => {
    const onNavigate = vi.fn();
    render(
      <WorkstationLayout
        activePage="overview"
        onNavigate={onNavigate}
        health={null}
        activeScan={MOCK_SCAN}
        analystName="Priyanshi Vadodariya"
      >
        <div>Workspace Content</div>
      </WorkstationLayout>
    );

    expect(screen.getByText('NEUROFENCE')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Neuron Explorer' }));
    expect(onNavigate).toHaveBeenCalledWith('explorer');
  });

  it('opens detailed neuron inspection when clicking a heatmap neuron', () => {
    const onNavigate = vi.fn();
    render(<NeuronExplorerPage scan={MOCK_SCAN} onNavigate={onNavigate} />);

    const cell = screen.getByRole('button', { name: /^layers\.3 neuron 42,/i });
    fireEvent.click(cell);
    expect(screen.getByRole('heading', { name: /layers\.3.*#42/ })).toBeInTheDocument();
    expect(screen.getByText('92.4 / 100')).toBeInTheDocument();
  });

  it('filters scan history by search query', () => {
    const items: ScanHistoryItem[] = [
      {
        scan_id: 'NF-ALPHA',
        model_name: 'llama-local',
        model_architecture: 'Llama',
        sha256: '1234',
        file_size_bytes: 1000,
        is_demo: false,
        status: 'completed',
        prompt_count: 20,
        processed_prompts: 20,
        risk_score: 12,
        risk_level: 'Low',
        suspicious_neuron_count: 0,
        created_at: '2026-12-12T10:00:00Z',
        completed_at: '2026-12-12T10:01:00Z',
      },
      {
        scan_id: 'NF-BETA',
        model_name: 'demo-trigger-model',
        model_architecture: 'Mock',
        sha256: '5678',
        file_size_bytes: 1000,
        is_demo: true,
        status: 'completed',
        prompt_count: 20,
        processed_prompts: 20,
        risk_score: 82,
        risk_level: 'Critical',
        suspicious_neuron_count: 2,
        created_at: '2026-12-13T10:00:00Z',
        completed_at: '2026-12-13T10:01:00Z',
      },
    ];

    render(<ScanHistoryPage history={items} onSelectScan={vi.fn()} onNavigate={vi.fn()} />);
    const input = screen.getByPlaceholderText(/Filter by Scan ID/i);
    fireEvent.change(input, { target: { value: 'NF-BETA' } });
    expect(screen.getByText('NF-BETA')).toBeInTheDocument();
    expect(screen.queryByText('NF-ALPHA')).not.toBeInTheDocument();
  });
  it('renders a large activation payload without losing heatmap neurons', () => {
    const largeScan: ScanRecord = {
      ...MOCK_SCAN,
      activations: Object.fromEntries(
        Array.from({ length: 8 }, (_, layerIndex) => [
          `layers.${layerIndex}`,
          {
            baseline: {
              ...MOCK_SCAN.activations['layers.3'].baseline,
              neuron_means: Array.from({ length: 512 }, (_, i) => i / 1000),
              neuron_active_counts: Array.from({ length: 512 }, () => 8),
            },
            trigger: {
              ...MOCK_SCAN.activations['layers.3'].trigger,
              neuron_means: Array.from({ length: 512 }, (_, i) => i / 100),
              neuron_active_counts: Array.from({ length: 512 }, () => 10),
            },
          },
        ]),
      ),
    };

    render(<NeuronExplorerPage scan={largeScan} onNavigate={vi.fn()} />);

    expect(screen.getAllByRole('button', { name: /layers\.\d+ neuron \d+,/i }).length).toBeGreaterThanOrEqual(4096);

    const target = screen.getByRole('button', {
      name: /^layers\.7 neuron 511,/i,
    });
    fireEvent.click(target);

    expect(screen.getByText('layers.7 · #511')).toBeInTheDocument();
  });
});
