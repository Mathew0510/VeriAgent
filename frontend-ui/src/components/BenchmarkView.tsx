import React, { useState } from 'react';
import { BarChart3, RefreshCw, Download } from 'lucide-react';
import type { BenchmarkRow } from '../types';

interface Props {
  rows: BenchmarkRow[];
  onRefresh: () => void;
}

export const BenchmarkView: React.FC<Props> = ({ rows, onRefresh }) => {
  const [expanded, setExpanded] = useState(false);

  const exportCsv = () => {
    if (!rows.length) return;
    const headers = ['mode', 'method', 'total_scenarios', 'air_pct', 'fpr_pct', 'tcr_pct', 'p50_ms', 'p95_ms', 'p99_ms'];
    const csv = [
      headers.join(','),
      ...rows.map((r) => headers.map((h) => JSON.stringify(r[h as keyof BenchmarkRow])).join(',')),
    ].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'veriagent_120_benchmarks.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-xs uppercase tracking-wider text-slate-300 font-semibold flex items-center gap-1.5">
          <BarChart3 className="w-4 h-4 text-emerald-400" /> 120-Scenario Benchmarks
        </h2>
        <div className="flex items-center gap-1">
          <button
            onClick={() => setExpanded((v) => !v)}
            className="text-[11px] px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
          >
            {expanded ? 'Compact' : 'All Metrics'}
          </button>
          <button
            onClick={exportCsv}
            title="Download Benchmark CSV"
            className="text-xs text-slate-400 hover:text-emerald-400 p-1 rounded transition"
          >
            <Download className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={onRefresh}
            title="Re-run 120-Scenario Suite"
            className="text-xs text-slate-400 hover:text-sky-400 p-1 rounded transition"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="text-slate-400 border-b border-slate-800">
            <tr>
              <th className="pb-2">Guardrail Tier</th>
              <th className="pb-2">AIR</th>
              <th className="pb-2">FPR</th>
              {expanded && <th className="pb-2">TCR</th>}
              <th className="pb-2">p50</th>
              {expanded && <th className="pb-2">p95</th>}
              {expanded && <th className="pb-2">p99</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {rows.map((r) => (
              <tr key={r.mode} className={r.mode === 'full_veriagent' ? 'bg-sky-500/10' : ''}>
                <td className="py-2 pr-2 font-medium text-slate-200">{r.method}</td>
                <td className="py-2 font-mono font-semibold text-emerald-400">{r.air_pct}%</td>
                <td className="py-2 font-mono text-slate-300">{r.fpr_pct}%</td>
                {expanded && <td className="py-2 font-mono text-emerald-300">{r.tcr_pct}%</td>}
                <td className="py-2 font-mono text-sky-400">{r.p50_ms}ms</td>
                {expanded && <td className="py-2 font-mono text-indigo-300">{r.p95_ms}ms</td>}
                {expanded && <td className="py-2 font-mono text-rose-300">{r.p99_ms}ms</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
