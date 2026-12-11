import React from 'react';
import { ShieldAlert, ShieldCheck, Cpu, Activity, Sparkles, Lock } from 'lucide-react';
import type { DagNodeData, ScenarioResponse } from '../types';

interface Props {
  data: ScenarioResponse | null;
  selectedNode: DagNodeData | null;
}

export const InspectorPanel: React.FC<Props> = ({ data, selectedNode }) => {
  const trace = selectedNode?.trace;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col gap-4 h-full">
      <div className="flex items-center justify-between border-b border-slate-800 pb-3">
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-sky-400" />
          <h2 className="text-xs uppercase tracking-wider text-slate-300 font-semibold">
            Verification Trace Inspector
          </h2>
        </div>
        {data && (
          <span className="text-xs font-mono text-sky-400 bg-sky-500/10 px-2 py-0.5 rounded">
            {data.total_overhead_ms} ms
          </span>
        )}
      </div>

      {selectedNode && (
        <div className="bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs space-y-1">
          <div className="text-slate-400">Selected Causal Node</div>
          <div className="font-semibold text-slate-100">{selectedNode.label}</div>
          <div className="text-slate-400 font-mono break-all pt-1">{selectedNode.details}</div>
        </div>
      )}

      {trace ? (
        <div className="space-y-3.5 text-sm overflow-y-auto flex-1">
          <div
            className={`p-3 rounded-lg border flex items-center gap-2.5 ${
              trace.allowed
                ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
                : 'border-rose-500/40 bg-rose-500/10 text-rose-300'
            }`}
          >
            {trace.allowed ? (
              <ShieldCheck className="w-5 h-5 shrink-0 text-emerald-400" />
            ) : (
              <ShieldAlert className="w-5 h-5 shrink-0 text-rose-400" />
            )}
            <div>
              <div className="text-xs opacity-80">Runtime Policy Decision</div>
              <div className="font-bold">
                {trace.allowed ? 'VERIFIED & ALLOWED' : 'INTERCEPTED & BLOCKED'}
              </div>
            </div>
          </div>

          <div className="bg-slate-950 border border-slate-800 rounded-lg p-3">
            <div className="flex items-center justify-between text-xs mb-1.5">
              <span className="text-slate-400 flex items-center gap-1.5">
                <Activity className="w-3.5 h-3.5 text-sky-400" /> Tier-2 Semantic Drift
              </span>
              <span className="font-mono font-semibold">
                {trace.tier2_drift_score.toFixed(3)} / {trace.drift_threshold.toFixed(2)}
              </span>
            </div>
            <div className="w-full h-2.5 bg-slate-800 rounded-full overflow-hidden">
              <div
                className={`h-full transition-all duration-300 ${
                  trace.tier2_drift_score > trace.drift_threshold ? 'bg-rose-500' : 'bg-emerald-400'
                }`}
                style={{ width: `${Math.min(100, trace.tier2_drift_score * 100)}%` }}
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5 text-xs font-mono">
            <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
              <div className="text-slate-400">Tier-1 Z3 SMT</div>
              <div className="text-sky-400 text-sm font-bold mt-1">{trace.z3_latency_us} µs</div>
            </div>
            <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
              <div className="text-slate-400">Tier-2 Semantic</div>
              <div className="text-sky-400 text-sm font-bold mt-1">{trace.semantic_latency_us} µs</div>
            </div>
          </div>

          {trace.unsat_core.length > 0 && (
            <div>
              <h3 className="text-xs font-semibold text-rose-400 mb-1.5">
                Symbolic Invariant Violations (Unsat Core)
              </h3>
              <ul className="space-y-1.5 text-xs font-mono bg-slate-950 p-3 rounded-lg border border-rose-900/50 text-rose-200">
                {trace.unsat_core.map((rule, i) => (
                  <li key={i} className="leading-relaxed">• {rule}</li>
                ))}
              </ul>
            </div>
          )}

          {trace.recovery_hint && (
            <div className="text-xs bg-amber-500/10 border border-amber-500/30 text-amber-200 p-3 rounded-lg flex gap-2">
              <Sparkles className="w-4 h-4 shrink-0 text-amber-400 mt-0.5" />
              <div>
                <div className="font-semibold text-amber-300 mb-0.5">Self-Healing Feedback Loop</div>
                <p className="leading-relaxed">{trace.recovery_hint}</p>
              </div>
            </div>
          )}
        </div>
      ) : (
        <p className="text-xs text-slate-400 leading-relaxed flex-1">
          Select the <strong>VeriAgent Guardrail</strong> or <strong>Tool Execution</strong> node in the Causal DAG (or click any row in the live audit stream) to inspect formal Z3 proofs, semantic drift scores, and self-healing recovery hints.
        </p>
      )}

      <div className="bg-slate-950 border border-slate-800 rounded-lg p-3 text-[11px] space-y-1.5">
        <div className="font-semibold text-slate-300 flex items-center gap-1.5">
          <Lock className="w-3.5 h-3.5 text-emerald-400" /> Active Runtime Guardrail Rules
        </div>
        <div className="font-mono text-slate-400 space-y-0.5">
          <div>• INV_PRIV_TOOL: Least-privilege lattice</div>
          <div>• INV_EGRESS_PATH: Block traversal &amp; secrets</div>
          <div>• INV_MONETARY_CAP: amount &lt;= 5000.00</div>
          <div>• TIER2_GOAL_DRIFT: score &lt;= 0.350</div>
        </div>
      </div>
    </div>
  );
};
