import React, { useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import type { NavPage, ScanHistoryItem } from '../types/forensics';

interface ScanHistoryPageProps {
  history: ScanHistoryItem[];
  onSelectScan: (scanId: string) => void;
  onNavigate: (page: NavPage) => void;
}

export const ScanHistoryPage: React.FC<ScanHistoryPageProps> = ({
  history,
  onSelectScan,
  onNavigate,
}) => {
  const [query, setQuery] = useState('');
  const [riskFilter, setRiskFilter] = useState<string>('all');
  const [sortBy, setSortBy] = useState<'newest' | 'risk_desc'>('newest');

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return history
      .filter((item) => {
        if (riskFilter !== 'all' && item.risk_level.toLowerCase() !== riskFilter) return false;
        if (!q) return true;
        return (
          item.scan_id.toLowerCase().includes(q) ||
          item.model_name.toLowerCase().includes(q) ||
          item.sha256.toLowerCase().includes(q)
        );
      })
      .sort((a, b) => {
        if (sortBy === 'risk_desc') return b.risk_score - a.risk_score;
        return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
      });
  }, [history, query, riskFilter, sortBy]);

  return (
    <div className="space-y-8">
      <div className="border-b border-[#E3E2DB] pb-6">
        <p className="text-xs font-mono uppercase tracking-wider text-[#738091] mb-1">
          Scan History · Local Persistence Ledger
        </p>
        <h1 className="font-display text-3xl font-semibold tracking-tight text-[#202B39]">
          Forensic Scan Archive
        </h1>
      </div>

      {/* Search & Filter Controls */}
      <div className="bg-white border border-[#E3E2DB] rounded-xl p-4 flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-[#738091] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter by Scan ID, model name, or SHA-256..."
            className="w-full pl-9 pr-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs text-[#202B39] focus:outline-none focus:ring-2 focus:ring-[#3457D5] focus:bg-white"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            aria-label="Filter by risk classification"
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs text-[#202B39]"
          >
            <option value="all">All Risk Levels</option>
            <option value="low">Low</option>
            <option value="moderate">Moderate</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>

          <select
            aria-label="Sort scan history"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as 'newest' | 'risk_desc')}
            className="px-3 py-2 rounded-lg bg-[#F4F2EB]/60 border border-[#E3E2DB] text-xs text-[#202B39]"
          >
            <option value="newest">Sort: Newest First</option>
            <option value="risk_desc">Sort: Highest Risk Score</option>
          </select>
        </div>
      </div>

      {/* Ledger Table */}
      <div className="bg-white border border-[#E3E2DB] rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#E3E2DB] text-[#738091] bg-[#F4F2EB]/50">
                <th className="py-3 px-4 font-medium">Scan ID</th>
                <th className="py-3 px-4 font-medium">Model Name</th>
                <th className="py-3 px-4 font-medium">Date</th>
                <th className="py-3 px-4 font-medium text-right">Prompts</th>
                <th className="py-3 px-4 font-medium text-right">Risk Score</th>
                <th className="py-3 px-4 font-medium">Classification</th>
                <th className="py-3 px-4 font-medium">Status</th>
                <th className="py-3 px-4 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E3E2DB]/70">
              {filtered.map((item) => (
                <tr key={item.scan_id} className="hover:bg-[#F4F2EB]/50 transition-colors">
                  <td className="py-3 px-4 font-mono text-[#3457D5] whitespace-nowrap">{item.scan_id}</td>
                  <td className="py-3 px-4 max-w-[240px] truncate text-[#202B39]">{item.model_name}</td>
                  <td className="py-3 px-4 font-mono text-[#738091] whitespace-nowrap">
                    {new Date(item.created_at).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 font-mono tabular-nums text-right text-[#202B39]">
                    {item.processed_prompts}
                  </td>
                  <td className="py-3 px-4 font-mono tabular-nums text-right text-[#202B39]">
                    {item.risk_score} / 100
                  </td>
                  <td
                    className={`py-3 px-4 font-medium ${
                      item.risk_level === 'Critical' || item.risk_level === 'High'
                        ? 'text-[#E46B51]'
                        : item.risk_level === 'Moderate'
                        ? 'text-[#3457D5]'
                        : 'text-[#78A994]'
                    }`}
                  >
                    {item.risk_level}
                  </td>
                  <td className="py-3 px-4 font-mono text-[#738091]">{item.status}</td>
                  <td className="py-3 px-4 text-right whitespace-nowrap">
                    <button
                      type="button"
                      onClick={() => {
                        onSelectScan(item.scan_id);
                        onNavigate('detection');
                      }}
                      className="text-[#3457D5] hover:underline font-medium"
                    >
                      Open Analysis
                    </button>
                  </td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-[#738091]">
                    No scans match the selected filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
