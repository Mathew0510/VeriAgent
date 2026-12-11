import React from 'react';
import { BarChart3, RefreshCw } from 'lucide-react';
import type { BenchmarkRow } from '../types';

interface Props {
  rows: BenchmarkRow[];
  onRefresh: () => void;
}

export const BenchmarkView: React.FC<Props> = ({ rows, onRefresh }) => {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-xs uppercase tracking-wider text-slate-300 font-semibold flex items-center gap-1.5">
          <BarChart3 className="w-4 h-4 text-emerald-400" /> 120-Scenario IEEE Benchmarks
        </h2>
        <button
          onClick={onRefresh}
          title="Re-run 120-Scenario Suite"
          className="text-xs text-slate-400 hover:text-sky-400 p-1 rounded transition"
        >
          <RefreshCw className="w-3.5 h-3.5" />
        </button>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="text-slate-400 border-b border-slate-800">
            <tr>
              <th className="pb-2">Guardrail Tier</th>
              <th className="pb-2">AIR</th>
              <th className="pb-2">FPR</th>
              <th className="pb-2">p50</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {rows.map((r) => (
              <tr key={r.mode} className={r.mode === 'full_veriagent' ? 'bg-sky-500/5' : ''}>
                <td className="py-2 pr-2 font-medium text-slate-200">{r.method}</td>
                <td className="py-2 font-mono font-semibold text-emerald-400">{r.air_pct}%</td>
                <td className="py-2 font-mono text-slate-300">{r.fpr_pct}%</td>
                <td className="py-2 font-mono text-sky-400">{r.p50_ms}ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
