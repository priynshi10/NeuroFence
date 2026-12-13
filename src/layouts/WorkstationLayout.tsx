import React, { useState } from 'react';
import {
  Activity,
  Box,
  Cpu,
  FileText,
  Grid3X3,
  History,
  Menu,
  Settings,
  ShieldAlert,
  User,
  X,
  Zap,
} from 'lucide-react';
import { NeuroFenceLogo } from '../components/NeuroFenceLogo';
import type { EngineHealth, NavPage, ScanRecord } from '../types/forensics';

interface WorkstationLayoutProps {
  activePage: NavPage;
  onNavigate: (page: NavPage) => void;
  health: EngineHealth | null;
  activeScan: ScanRecord | null;
  analystName: string;
  children: React.ReactNode;
}

const NAV_ITEMS: Array<{ id: NavPage; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'overview', label: 'Overview', icon: Activity },
  { id: 'sandbox', label: 'Model Sandbox', icon: Box },
  { id: 'fuzzer', label: 'Adversarial Fuzzer', icon: Zap },
  { id: 'explorer', label: 'Neuron Explorer', icon: Grid3X3 },
  { id: 'detection', label: 'Detection Analysis', icon: ShieldAlert },
  { id: 'reports', label: 'Forensic Reports', icon: FileText },
  { id: 'history', label: 'Scan History', icon: History },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export const WorkstationLayout: React.FC<WorkstationLayoutProps> = ({
  activePage,
  onNavigate,
  health,
  activeScan,
  analystName,
  children,
}) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  const engineLabel = health
    ? health.python_backend_connected
      ? 'Python Engine Ready'
      : 'Local Preview Bridge'
    : 'Connecting Engine';

  const scanLabel = activeScan
    ? activeScan.status === 'running'
      ? `Running (${activeScan.progress}%)`
      : `${activeScan.scan_id}`
    : 'Idle';

  const resourceLabel = health
    ? `${health.resources.device.toUpperCase()} · ${health.resources.memory_limit_mb} MB`
    : 'CPU · 4096 MB';

  return (
    <div className="min-h-screen flex flex-col bg-[#F4F2EB] text-[#202B39]">
      {/* Persistent Laboratory Header */}
      <header className="h-16 shrink-0 border-b border-[#E3E2DB] bg-[#F4F2EB]/95 backdrop-blur-sm px-5 lg:px-8 flex items-center justify-between gap-6 sticky top-0 z-30">
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            className="lg:hidden p-2 rounded-lg text-[#202B39] hover:bg-white transition-colors"
            aria-label="Toggle navigation"
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
          <button
            type="button"
            onClick={() => onNavigate('overview')}
            className="flex items-center gap-3 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#3457D5] rounded-md"
          >
            <NeuroFenceLogo className="w-8 h-8 shrink-0" />
            <span className="font-display font-semibold tracking-tight text-base text-[#202B39] whitespace-nowrap">
              NEUROFENCE
            </span>
          </button>
        </div>

        {/* Clean Scientific Telemetry Strip */}
        <div className="hidden md:flex items-center gap-3 text-xs text-[#738091] font-mono tabular-nums truncate">
          <span className="text-[#3457D5] font-medium whitespace-nowrap">{engineLabel}</span>
          <span aria-hidden="true" className="text-[#E3E2DB]">/</span>
          <span className="whitespace-nowrap">{scanLabel}</span>
          <span aria-hidden="true" className="text-[#E3E2DB]">/</span>
          <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
            <Cpu className="w-3.5 h-3.5 text-[#738091]" />
            {resourceLabel}
          </span>
        </div>

        {/* Analyst Actions */}
        <div className="flex items-center gap-3 shrink-0">
          <button
            type="button"
            onClick={() => onNavigate('settings')}
            className="p-2 rounded-lg text-[#738091] hover:text-[#202B39] hover:bg-white transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#3457D5]"
            aria-label="Open Settings"
            title="Workstation Settings"
          >
            <Settings className="w-4 h-4" />
          </button>
          <div className="flex items-center gap-2.5 pl-3 border-l border-[#E3E2DB] text-xs text-[#202B39]">
            <div className="w-7 h-7 rounded-full bg-white border border-[#E3E2DB] flex items-center justify-center">
              <User className="w-3.5 h-3.5 text-[#3457D5]" />
            </div>
            <span className="hidden sm:inline font-medium whitespace-nowrap max-w-[160px] truncate">
              {analystName}
            </span>
          </div>
        </div>
      </header>

      <div className="flex flex-1 min-h-0">
        {/* Warm Ivory Vertical Sidebar */}
        <aside
          className={`${
            mobileOpen ? 'fixed inset-y-16 left-0 z-20 flex' : 'hidden'
          } lg:static lg:flex flex-col w-64 shrink-0 border-r border-[#E3E2DB] bg-[#F4F2EB] px-4 py-6 justify-between`}
        >
          <div className="space-y-6">
            <div className="px-3">
              <p className="text-[11px] font-mono tracking-wider uppercase text-[#738091]">
                The Neural Observatory
              </p>
            </div>

            <nav className="space-y-1" aria-label="Main Navigation">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const isActive = activePage === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      onNavigate(item.id);
                      setMobileOpen(false);
                    }}
                    className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm transition-colors whitespace-nowrap text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#3457D5] ${
                      isActive
                        ? 'bg-[#3457D5]/10 text-[#3457D5] font-medium'
                        : 'text-[#202B39]/80 hover:text-[#202B39] hover:bg-white/70 font-normal'
                    }`}
                  >
                    <span className="flex items-center gap-3">
                      <Icon
                        className={`w-4 h-4 shrink-0 ${
                          isActive ? 'text-[#3457D5]' : 'text-[#738091]'
                        }`}
                      />
                      <span>{item.label}</span>
                    </span>
                    {isActive && (
                      <span
                        className="w-1.5 h-1.5 rounded-full bg-[#3457D5] shrink-0"
                        aria-hidden="true"
                      />
                    )}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="pt-5 border-t border-[#E3E2DB] px-3 space-y-1.5">
            <p className="text-[11px] font-mono tracking-wider uppercase text-[#202B39]">
              See Beyond the Weights.
            </p>
            <p className="text-xs text-[#738091] leading-relaxed">
              Offline model forensics laboratory. Statistical indicators guide review and do not establish intent.
            </p>
          </div>
        </aside>

        {/* Main Analytical Workspace */}
        <main className="flex-1 min-w-0 p-6 lg:p-10 overflow-y-auto">
          <div className="max-w-[1360px] mx-auto space-y-8">{children}</div>
        </main>
      </div>
    </div>
  );
};
