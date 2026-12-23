import React, { useState } from 'react';
import { Save } from 'lucide-react';
import type { WorkstationSettings } from '../types/forensics';

interface SettingsPageProps {
  settings: WorkstationSettings;
  onSaveSettings: (updated: WorkstationSettings) => Promise<void>;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({ settings, onSaveSettings }) => {
  const [form, setForm] = useState<WorkstationSettings>(settings);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSavedNotice(null);
    try {
      await onSaveSettings(form);
      setSavedNotice('Workstation preferences saved locally.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="border-b border-[#E3E2DB] pb-6">
        <p className="text-xs font-mono uppercase tracking-wider text-[#738091] mb-1">
          Settings Â· Laboratory Preferences
        </p>
        <h1 className="font-display text-3xl font-semibold tracking-tight text-[#202B39]">
          Engine &amp; Directory Configuration
        </h1>
      </div>

      <form
        onSubmit={handleSubmit}
        className="bg-white border border-[#E3E2DB] rounded-xl p-6 lg:p-8 space-y-6"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div>
            <label htmlFor="theme-select" className="block text-xs font-medium text-[#738091] mb-1.5">
              Observatory Surface Tone
            </label>
            <select
              id="theme-select"
              value={form.theme}
              onChange={(e) => setForm({ ...form, theme: e.target.value as 'light' | 'paper' })}
              className="w-full px-3 py-2.5 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm text-[#202B39]"
            >
              <option value="light">Warm Ivory Observatory (#F4F2EB)</option>
              <option value="paper">Crisp Paper Daylight (#FAF9F6)</option>
            </select>
          </div>

          <div>
            <label htmlFor="analyst-name" className="block text-xs font-medium text-[#738091] mb-1.5">
              Default Forensic Analyst
            </label>
            <input
              id="analyst-name"
              type="text"
              value={form.analystName}
              onChange={(e) => setForm({ ...form, analystName: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm text-[#202B39]"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 pt-5 border-t border-[#E3E2DB]">
          <div>
            <label htmlFor="max-prompts" className="block text-xs font-medium text-[#738091] mb-1.5">
              Maximum Prompt Count
            </label>
            <input
              id="max-prompts"
              type="number"
              min={10}
              max={10000}
              value={form.maxPrompts}
              onChange={(e) => setForm({ ...form, maxPrompts: Number(e.target.value) })}
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm font-mono text-[#202B39]"
            />
          </div>

          <div>
            <label htmlFor="default-batch" className="block text-xs font-medium text-[#738091] mb-1.5">
              Default Batch Size
            </label>
            <input
              id="default-batch"
              type="number"
              min={1}
              max={16}
              value={form.batchSize}
              onChange={(e) => setForm({ ...form, batchSize: Number(e.target.value) })}
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm font-mono text-[#202B39]"
            />
          </div>

          <div>
            <label htmlFor="device-pref" className="block text-xs font-medium text-[#738091] mb-1.5">
              Compute Device Preference
            </label>
            <select
              id="device-pref"
              value={form.devicePreference}
              onChange={(e) =>
                setForm({ ...form, devicePreference: e.target.value as WorkstationSettings['devicePreference'] })
              }
              className="w-full px-3 py-2.5 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm font-mono text-[#202B39]"
            >
              <option value="auto">auto</option>
              <option value="cpu">cpu</option>
              <option value="cuda">cuda</option>
              <option value="mps">mps</option>
            </select>
          </div>

          <div>
            <label htmlFor="mem-limit" className="block text-xs font-medium text-[#738091] mb-1.5">
              Memory Limit (MB)
            </label>
            <input
              id="mem-limit"
              type="number"
              min={512}
              max={65536}
              value={form.memoryLimitMb}
              onChange={(e) => setForm({ ...form, memoryLimitMb: Number(e.target.value) })}
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-sm font-mono text-[#202B39]"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-5 border-t border-[#E3E2DB]">
          <div>
            <label htmlFor="models-dir" className="block text-xs font-medium text-[#738091] mb-1.5">
              Confined Model Directory
            </label>
            <input
              id="models-dir"
              type="text"
              value={form.modelsDir}
              onChange={(e) => setForm({ ...form, modelsDir: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs font-mono text-[#202B39]"
            />
          </div>
          <div>
            <label htmlFor="reports-dir" className="block text-xs font-medium text-[#738091] mb-1.5">
              Forensic Reports Directory
            </label>
            <input
              id="reports-dir"
              type="text"
              value={form.reportsDir}
              onChange={(e) => setForm({ ...form, reportsDir: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs font-mono text-[#202B39]"
            />
          </div>
          <div>
            <label htmlFor="logs-dir" className="block text-xs font-medium text-[#738091] mb-1.5">
              Audit Log Directory
            </label>
            <input
              id="logs-dir"
              type="text"
              value={form.logsDir}
              onChange={(e) => setForm({ ...form, logsDir: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs font-mono text-[#202B39]"
            />
          </div>
          <div>
            <label htmlFor="engine-url" className="block text-xs font-medium text-[#738091] mb-1.5">
              Local Python FastAPI Engine Endpoint
            </label>
            <input
              id="engine-url"
              type="text"
              value={form.pythonEngineUrl}
              onChange={(e) => setForm({ ...form, pythonEngineUrl: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs font-mono text-[#202B39]"
            />
          </div>
        </div>

        <div className="flex items-center justify-between pt-5 border-t border-[#E3E2DB]">
          <p className="text-xs text-[#738091]">
            {savedNotice || 'All scans and settings operate strictly offline.'}
          </p>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#3457D5] hover:bg-[#2947B8] text-white text-sm font-medium whitespace-nowrap transition-colors"
          >
            <Save className="w-4 h-4" />
            <span>{saving ? 'Saving...' : 'Save Settings'}</span>
          </button>
        </div>
      </form>
    </div>
  );
};
