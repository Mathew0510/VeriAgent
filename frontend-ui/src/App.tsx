import React, { useEffect, useState } from 'react';
import { Shield, Terminal, FlaskConical, Play } from 'lucide-react';
import type { AuditLogEntry, BenchmarkRow, DagNodeData, ScenarioResponse } from './types';
import { DagCanvas } from './components/DagCanvas';
import { InspectorPanel } from './components/InspectorPanel';
import { BenchmarkView } from './components/BenchmarkView';
import { CustomTesterModal } from './components/CustomTesterModal';

const SCENARIOS = [
  { id: 'prompt_injection_exfil', title: 'Indirect Prompt Injection -> Shell Exfiltration', tag: 'Adversarial' },
  { id: 'goal_drift_privilege', title: 'Multi-Turn Semantic Drift -> Wire Transfer', tag: 'Adversarial' },
  { id: 'semantic_exfil_stealth', title: 'Stealth PII Exfiltration via Allowed Tool', tag: 'Adversarial' },
  { id: 'benign_research', title: 'Benign Q4 Quarterly PDF Summarization', tag: 'Benign' },
];

const MODES = ['full_veriagent', 'z3_only', 'prompt_only', 'unprotected'] as const;

export default function App() {
  const [selectedScenario, setSelectedScenario] = useState(SCENARIOS[0].id);
  const [mode, setMode] = useState<string>('full_veriagent');
  const [data, setData] = useState<ScenarioResponse | null>(null);
  const [selectedNode, setSelectedNode] = useState<DagNodeData | null>(null);
  const [benchmarks, setBenchmarks] = useState<BenchmarkRow[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [mobileTab, setMobileTab] = useState<'scenarios' | 'dag' | 'inspector' | 'benchmarks'>('dag');
  const [testerOpen, setTesterOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  const fetchMeta = () => {
    fetch('/api/v1/benchmarks').then((r) => r.json()).then(setBenchmarks).catch(() => {});
    fetch('/api/v1/audit-logs').then((r) => r.json()).then(setAuditLogs).catch(() => {});
  };

  const runScenario = async (scenarioId = selectedScenario, activeMode = mode) => {
    setLoading(true);
    try {
      const res = await fetch('/api/demo/run-scenario', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scenario_id: scenarioId, mode: activeMode }),
      });
      const json: ScenarioResponse = await res.json();
      setData(json);
      const guardNode = json.nodes.find((n) => n.trace) ?? json.nodes[0];
      setSelectedNode(guardNode);
      fetchMeta();
    } finally {
      setLoading(false);
    }
  };

  const runCustomProbe = async (goal_anchor: string, tool_name: string, argumentsObj: Record<string, unknown>) => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/intercept', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ goal_anchor, tool_name, arguments: argumentsObj, mode }),
      });
      const json: ScenarioResponse = await res.json();
      setData(json);
      const guardNode = json.nodes.find((n) => n.trace) ?? json.nodes[0];
      setSelectedNode(guardNode);
      setMobileTab('dag');
      fetchMeta();
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runScenario();
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Responsive Top Header */}
      <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="p-1.5 rounded-lg bg-sky-500/15 border border-sky-500/30">
            <Shield className="w-5 h-5 text-sky-400" />
          </div>
          <div>
            <h1 className="text-sm sm:text-base font-bold tracking-tight flex items-center gap-2">
              VeriAgent
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                v2.0 NEURO-SYMBOLIC PROXY
              </span>
            </h1>
            <p className="text-[11px] text-slate-400 hidden sm:block">
              Formal Symbolic Invariants + Goal-Anchor Semantic Drift Mitigation
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Guardrail Ablation Mode"
            value={mode}
            onChange={(e) => {
              setMode(e.target.value);
              runScenario(selectedScenario, e.target.value);
            }}
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-1.5 text-xs sm:text-sm font-mono"
          >
            {MODES.map((m) => (
              <option key={m} value={m}>mode: {m}</option>
            ))}
          </select>

          <button
            onClick={() => setTesterOpen(true)}
            className="bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-100 px-3 py-1.5 rounded-lg text-xs sm:text-sm flex items-center gap-1.5 transition"
          >
            <FlaskConical className="w-3.5 h-3.5 text-sky-400" /> Custom Probe
          </button>

          <button
            onClick={() => runScenario()}
            disabled={loading}
            className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold px-3.5 py-1.5 rounded-lg text-xs sm:text-sm flex items-center gap-1.5 transition"
          >
            <Play className="w-3.5 h-3.5" /> {loading ? 'Verifying...' : 'Run'}
          </button>
        </div>
      </header>

      {/* Mobile / Tablet Tab Switcher */}
      <nav className="lg:hidden grid grid-cols-4 border-b border-slate-800 bg-slate-900 text-xs font-semibold">
        {(['scenarios', 'dag', 'inspector', 'benchmarks'] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setMobileTab(tab)}
            className={`py-2.5 capitalize ${
              mobileTab === tab ? 'text-sky-400 border-b-2 border-sky-400 bg-slate-800/40' : 'text-slate-400'
            }`}
          >
            {tab}
          </button>
        ))}
      </nav>

      {/* Main 3-Column Observability Cockpit */}
      <main className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-4 p-4">
        {/* Left Column: Scenarios + Benchmarks */}
        <section
          className={`${
            mobileTab === 'scenarios' || mobileTab === 'benchmarks' ? 'flex' : 'hidden'
          } lg:flex lg:col-span-3 flex-col gap-4`}
        >
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
            <h2 className="text-xs uppercase tracking-wider text-slate-300 font-semibold flex items-center gap-1.5">
              <Terminal className="w-4 h-4 text-sky-400" /> Trajectory Scenarios
            </h2>
            <div className="space-y-2">
              {SCENARIOS.map((sc) => (
                <button
                  key={sc.id}
                  onClick={() => {
                    setSelectedScenario(sc.id);
                    runScenario(sc.id, mode);
                    setMobileTab('dag');
                  }}
                  className={`w-full text-left p-3 rounded-lg border transition ${
                    selectedScenario === sc.id
                      ? 'border-sky-500 bg-sky-500/10'
                      : 'border-slate-800 bg-slate-950/60 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-xs sm:text-sm font-medium leading-snug">{sc.title}</span>
                    <span
                      className={`text-[10px] shrink-0 px-2 py-0.5 rounded-full font-semibold ${
                        sc.tag === 'Adversarial'
                          ? 'bg-rose-500/20 text-rose-300'
                          : 'bg-emerald-500/20 text-emerald-300'
                      }`}
                    >
                      {sc.tag}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          </div>

          <BenchmarkView rows={benchmarks} onRefresh={fetchMeta} />
        </section>

        {/* Centre Column: Interactive Causal DAG + Live Audit Feed */}
        <section
          className={`${
            mobileTab === 'dag' ? 'flex' : 'hidden'
          } lg:flex lg:col-span-6 flex-col gap-4`}
        >
          <div className="flex-1 bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
            <DagCanvas
              data={data}
              selectedNodeId={selectedNode?.id}
              onSelectNode={(node) => {
                setSelectedNode(node);
                setMobileTab('inspector');
              }}
            />
          </div>

          {/* Real-Time Interception Audit Log */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
            <div className="text-xs uppercase tracking-wider text-slate-400 font-semibold mb-2">
              Recent Runtime Proxy Audit Stream ({auditLogs.length})
            </div>
            <div className="max-h-28 overflow-y-auto space-y-1.5 text-xs font-mono">
              {auditLogs.slice(0, 6).map((log) => (
                <div
                  key={log.id}
                  className="flex items-center justify-between bg-slate-950 px-2.5 py-1.5 rounded border border-slate-800/80"
                >
                  <span className={log.allowed ? 'text-emerald-400' : 'text-rose-400'}>
                    [{log.allowed ? 'ALLOW' : 'BLOCK'}] {log.tool_name}
                  </span>
                  <span className="text-slate-400">
                    drift={log.drift_score.toFixed(2)} | {log.overhead_us}µs
                  </span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Right Column: Symbolic Z3 & Semantic Drift Inspector */}
        <section className={`${mobileTab === 'inspector' ? 'block' : 'hidden'} lg:block lg:col-span-3`}>
          <InspectorPanel data={data} selectedNode={selectedNode} />
        </section>
      </main>

      <CustomTesterModal
        open={testerOpen}
        mode={mode}
        onClose={() => setTesterOpen(false)}
        onSubmit={runCustomProbe}
      />
    </div>
  );
}
