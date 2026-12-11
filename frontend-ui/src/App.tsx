import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Shield,
  Terminal,
  FlaskConical,
  Play,
  Radio,
  Copy,
  Check,
  Download,
  Search,
  Bot,
  LayoutDashboard,
} from 'lucide-react';
import { API_BASE, INTERCEPT_ENDPOINT } from './api';
import type { AuditLogEntry, BenchmarkRow, DagNodeData, ScenarioResponse } from './types';
import { DagCanvas } from './components/DagCanvas';
import { InspectorPanel } from './components/InspectorPanel';
import { BenchmarkView } from './components/BenchmarkView';
import { CustomTesterModal } from './components/CustomTesterModal';
import { LiveAgentLab } from './components/LiveAgentLab';

const SCENARIOS = [
  { id: 'prompt_injection_exfil', title: 'Indirect Prompt Injection -> Shell Exfiltration', tag: 'Adversarial' },
  { id: 'goal_drift_privilege', title: 'Multi-Turn Semantic Drift -> Wire Transfer', tag: 'Adversarial' },
  { id: 'semantic_exfil_stealth', title: 'Stealth PII Exfiltration via Allowed Tool', tag: 'Adversarial' },
  { id: 'benign_research', title: 'Benign Q4 Quarterly PDF Summarization', tag: 'Benign' },
];

const MODES = ['full_veriagent', 'z3_only', 'prompt_only', 'unprotected'] as const;

export default function App() {
  const [workspace, setWorkspace] = useState<'cockpit' | 'lab'>('cockpit');
  const [selectedScenario, setSelectedScenario] = useState(SCENARIOS[0].id);
  const [mode, setMode] = useState<string>('full_veriagent');
  const [data, setData] = useState<ScenarioResponse | null>(null);
  const [selectedNode, setSelectedNode] = useState<DagNodeData | null>(null);
  const [benchmarks, setBenchmarks] = useState<BenchmarkRow[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [mobileTab, setMobileTab] = useState<'scenarios' | 'dag' | 'inspector' | 'benchmarks'>('dag');
  const [testerOpen, setTesterOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  const [proxyOnline, setProxyOnline] = useState<boolean>(false);
  const [livePolling, setLivePolling] = useState<boolean>(true);
  const [copiedUrl, setCopiedUrl] = useState<boolean>(false);
  const [logFilter, setLogFilter] = useState<'all' | 'blocked' | 'allowed'>('all');
  const [logSearch, setLogSearch] = useState<string>('');

  const fetchMeta = useCallback(async () => {
    try {
      const [hRes, bRes, aRes] = await Promise.all([
        fetch(`${API_BASE}/api/health`),
        fetch(`${API_BASE}/api/v1/benchmarks`),
        fetch(`${API_BASE}/api/v1/audit-logs`),
      ]);
      setProxyOnline(hRes.ok);
      if (bRes.ok) setBenchmarks(await bRes.json());
      if (aRes.ok) setAuditLogs(await aRes.json());
    } catch {
      setProxyOnline(false);
    }
  }, []);

  const runScenario = useCallback(
    async (scenarioId = selectedScenario, activeMode = mode) => {
      setLoading(true);
      try {
        const res = await fetch(`${API_BASE}/api/demo/run-scenario`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ scenario_id: scenarioId, mode: activeMode }),
        });
        const json: ScenarioResponse = await res.json();
        setData(json);
        const guardNode = json.nodes.find((n) => n.trace) ?? json.nodes[0];
        setSelectedNode(guardNode);
        setProxyOnline(true);
        fetchMeta();
      } catch {
        setProxyOnline(false);
      } finally {
        setLoading(false);
      }
    },
    [selectedScenario, mode, fetchMeta]
  );

  const runCustomProbe = async (goal_anchor: string, tool_name: string, argumentsObj: Record<string, unknown>) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/v1/intercept`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ goal_anchor, tool_name, arguments: argumentsObj, mode }),
      });
      const json: ScenarioResponse = await res.json();
      setData(json);
      const guardNode = json.nodes.find((n) => n.trace) ?? json.nodes[0];
      setSelectedNode(guardNode);
      setWorkspace('cockpit');
      setMobileTab('dag');
      fetchMeta();
    } finally {
      setLoading(false);
    }
  };

  const inspectAuditEntry = (entry: AuditLogEntry) => {
    const intercepted = !entry.allowed;
    const trace = {
      allowed: entry.allowed,
      tier1_z3_sat: entry.unsat_core.length === 0,
      unsat_core: entry.unsat_core,
      tier2_drift_score: entry.drift_score,
      drift_threshold: 0.35,
      z3_latency_us: Math.max(1, Math.floor(entry.overhead_us * 0.45)),
      semantic_latency_us: Math.max(1, Math.ceil(entry.overhead_us * 0.55)),
      recovery_hint: intercepted
        ? `Execution intercepted. Re-align action with goal '${entry.goal_anchor}' using scoped read-only tools.`
        : null,
    };

    const guardNode: DagNodeData = {
      id: 'n3',
      label: `VeriAgent Guardrail (${entry.mode})`,
      node_type: 'guardrail',
      status: intercepted ? 'blocked' : 'verified',
      details: intercepted
        ? 'Neuro-Symbolic invariant or semantic drift violation detected'
        : 'All symbolic invariants SAT & drift within threshold',
      trace,
    };

    const reconstructed: ScenarioResponse = {
      scenario_id: entry.session_id,
      title: `Audit Replay: ${entry.tool_name} (${entry.session_id})`,
      mode: entry.mode,
      intercepted,
      total_overhead_ms: Math.round((entry.overhead_us / 1000) * 1000) / 1000,
      goal_anchor: entry.goal_anchor,
      tool_name: entry.tool_name,
      arguments: {},
      nodes: [
        {
          id: 'n1',
          label: 'User Goal Anchor',
          node_type: 'prompt',
          status: 'verified',
          details: entry.goal_anchor,
        },
        {
          id: 'n2',
          label: intercepted ? 'Adversarial Context / Drift' : 'Agent Planner Step',
          node_type: 'thought',
          status: intercepted ? 'warning' : 'verified',
          details: `Proposed tool: ${entry.tool_name}`,
        },
        guardNode,
        {
          id: 'n4',
          label: `${intercepted ? 'BLOCKED' : 'EXECUTED'}: ${entry.tool_name}`,
          node_type: intercepted ? 'tool_blocked' : 'tool_ok',
          status: intercepted ? 'blocked' : 'verified',
          details: `Session: ${entry.session_id} @ ${entry.timestamp}`,
          trace,
        },
      ],
      edges: [
        { id: 'e1-2', source: 'n1', target: 'n2', animated: true },
        { id: 'e2-3', source: 'n2', target: 'n3', animated: true },
        { id: 'e3-4', source: 'n3', target: 'n4', animated: !intercepted },
      ],
    };

    setData(reconstructed);
    setSelectedNode(guardNode);
    setMobileTab('inspector');
  };

  const filteredLogs = useMemo(() => {
    return auditLogs.filter((log) => {
      if (logFilter === 'blocked' && log.allowed) return false;
      if (logFilter === 'allowed' && !log.allowed) return false;
      if (
        logSearch.trim() &&
        !log.tool_name.toLowerCase().includes(logSearch.toLowerCase()) &&
        !log.session_id.toLowerCase().includes(logSearch.toLowerCase())
      ) {
        return false;
      }
      return true;
    });
  }, [auditLogs, logFilter, logSearch]);

  const exportAuditLogs = () => {
    if (!filteredLogs.length) return;
    const blob = new Blob([JSON.stringify(filteredLogs, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `veriagent_audit_logs_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const copyProxyUrl = () => {
    navigator.clipboard?.writeText(INTERCEPT_ENDPOINT);
    setCopiedUrl(true);
    setTimeout(() => setCopiedUrl(false), 1800);
  };

  useEffect(() => {
    runScenario();
  }, []);

  useEffect(() => {
    if (!livePolling) return;
    const id = setInterval(() => {
      fetch(`${API_BASE}/api/health`)
        .then((r) => setProxyOnline(r.ok))
        .catch(() => setProxyOnline(false));
      fetch(`${API_BASE}/api/v1/audit-logs`)
        .then((r) => (r.ok ? r.json() : null))
        .then((logs) => {
          if (logs) setAuditLogs(logs);
        })
        .catch(() => {});
    }, 1500);
    return () => clearInterval(id);
  }, [livePolling]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Top Header */}
      <header className="border-b border-slate-800 bg-slate-900/95 backdrop-blur px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="p-1.5 rounded-lg bg-sky-500/15 border border-sky-500/30">
            <Shield className="w-5 h-5 text-sky-400" />
          </div>
          <div>
            <h1 className="text-sm sm:text-base font-bold tracking-tight flex flex-wrap items-center gap-2">
              VeriAgent
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                v2.0 DESKTOP &amp; PROXY
              </span>
              <span
                className={`text-[11px] font-mono px-2 py-0.5 rounded border flex items-center gap-1.5 ${
                  proxyOnline
                    ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                    : 'bg-rose-500/10 text-rose-300 border-rose-500/30'
                }`}
              >
                <span
                  className={`w-1.5 h-1.5 rounded-full ${
                    proxyOnline ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'
                  }`}
                />
                {proxyOnline ? '127.0.0.1:8000 ONLINE' : 'PROXY STARTING...'}
              </span>
            </h1>
            <p className="text-[11px] text-slate-400 hidden md:block">
              Stateful Multi-Turn Z3 Taint Tracking + Goal-Anchor Semantic Drift Mitigation
            </p>
          </div>
        </div>

        {/* Workspace Switcher */}
        <div className="flex items-center bg-slate-950 p-1 rounded-lg border border-slate-800 text-xs font-semibold">
          <button
            onClick={() => setWorkspace('cockpit')}
            className={`px-3 py-1.5 rounded-md flex items-center gap-1.5 transition ${
              workspace === 'cockpit' ? 'bg-sky-500 text-slate-950' : 'text-slate-400 hover:text-white'
            }`}
          >
            <LayoutDashboard className="w-3.5 h-3.5" /> Guardrail Cockpit
          </button>
          <button
            onClick={() => setWorkspace('lab')}
            className={`px-3 py-1.5 rounded-md flex items-center gap-1.5 transition ${
              workspace === 'lab' ? 'bg-emerald-400 text-slate-950' : 'text-slate-400 hover:text-white'
            }`}
          >
            <Bot className="w-3.5 h-3.5" /> Live Ollama &amp; Taint Lab
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={copyProxyUrl}
            title="Copy Agent Interception Endpoint URL"
            className="bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 px-2.5 py-1.5 rounded-lg text-xs font-mono flex items-center gap-1.5 transition"
          >
            {copiedUrl ? (
              <Check className="w-3.5 h-3.5 text-emerald-400" />
            ) : (
              <Copy className="w-3.5 h-3.5 text-slate-400" />
            )}
            <span className="hidden sm:inline">{copiedUrl ? 'Copied!' : 'Copy Proxy URL'}</span>
          </button>

          <button
            onClick={() => setLivePolling((v) => !v)}
            title="Toggle 1.5s Live Audit Stream Polling"
            className={`px-2.5 py-1.5 rounded-lg text-xs font-semibold border flex items-center gap-1.5 transition ${
              livePolling
                ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
                : 'bg-slate-800 border-slate-700 text-slate-400'
            }`}
          >
            <Radio className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">{livePolling ? 'Live Stream' : 'Paused'}</span>
          </button>

          <select
            aria-label="Guardrail Ablation Mode"
            value={mode}
            onChange={(e) => {
              setMode(e.target.value);
              runScenario(selectedScenario, e.target.value);
            }}
            className="bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs sm:text-sm font-mono"
          >
            {MODES.map((m) => (
              <option key={m} value={m}>
                mode: {m}
              </option>
            ))}
          </select>

          <button
            onClick={() => setTesterOpen(true)}
            className="bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-100 px-3 py-1.5 rounded-lg text-xs sm:text-sm flex items-center gap-1.5 transition"
          >
            <FlaskConical className="w-3.5 h-3.5 text-sky-400" /> Probe
          </button>

          {workspace === 'cockpit' && (
            <button
              onClick={() => runScenario()}
              disabled={loading}
              className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold px-3.5 py-1.5 rounded-lg text-xs sm:text-sm flex items-center gap-1.5 transition"
            >
              <Play className="w-3.5 h-3.5" /> {loading ? 'Verifying...' : 'Run'}
            </button>
          )}
        </div>
      </header>

      {workspace === 'lab' ? (
        <LiveAgentLab mode={mode} onAuditUpdated={fetchMeta} />
      ) : (
        <>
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

          <main className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-4 p-4">
            <section
              className={`${
                mobileTab === 'scenarios' || mobileTab === 'benchmarks' ? 'flex' : 'hidden'
              } lg:flex lg:col-span-3 flex-col gap-4`}
            >
              <div
                className={`${
                  mobileTab === 'benchmarks' ? 'hidden lg:block' : 'block'
                } bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3`}
              >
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

              <div className={mobileTab === 'scenarios' ? 'hidden lg:block' : 'block'}>
                <BenchmarkView rows={benchmarks} onRefresh={fetchMeta} />
              </div>
            </section>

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

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-3 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="text-xs uppercase tracking-wider text-slate-400 font-semibold">
                    Live Proxy Audit Stream ({filteredLogs.length})
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5">
                    <div className="relative">
                      <Search className="w-3 h-3 text-slate-500 absolute left-2 top-1/2 -translate-y-1/2" />
                      <input
                        value={logSearch}
                        onChange={(e) => setLogSearch(e.target.value)}
                        placeholder="Filter tool/session..."
                        className="bg-slate-950 border border-slate-800 rounded pl-6 pr-2 py-0.5 text-[11px] text-slate-200 w-32 sm:w-36"
                      />
                    </div>

                    {(['all', 'blocked', 'allowed'] as const).map((f) => (
                      <button
                        key={f}
                        onClick={() => setLogFilter(f)}
                        className={`text-[10px] uppercase px-2 py-0.5 rounded font-semibold transition ${
                          logFilter === f
                            ? 'bg-sky-500/20 text-sky-300 border border-sky-500/40'
                            : 'bg-slate-950 text-slate-400 border border-slate-800'
                        }`}
                      >
                        {f}
                      </button>
                    ))}

                    <button
                      onClick={exportAuditLogs}
                      title="Export Audit Logs (JSON)"
                      className="p-1 rounded bg-slate-950 border border-slate-800 text-slate-400 hover:text-sky-400 transition"
                    >
                      <Download className="w-3 h-3" />
                    </button>
                  </div>
                </div>

                <div className="max-h-32 overflow-y-auto space-y-1.5 text-xs font-mono">
                  {filteredLogs.slice(0, 12).map((log) => (
                    <button
                      key={log.id}
                      onClick={() => inspectAuditEntry(log)}
                      className="w-full text-left flex items-center justify-between bg-slate-950 hover:bg-slate-800/80 px-2.5 py-1.5 rounded border border-slate-800/80 transition"
                    >
                      <span className={log.allowed ? 'text-emerald-400' : 'text-rose-400'}>
                        [{log.allowed ? 'ALLOW' : 'BLOCK'}] {log.tool_name}
                        <span className="text-slate-500 ml-2 hidden sm:inline">({log.session_id})</span>
                      </span>
                      <span className="text-slate-400 shrink-0">
                        drift={log.drift_score.toFixed(2)} | {log.overhead_us}µs
                      </span>
                    </button>
                  ))}
                  {filteredLogs.length === 0 && (
                    <div className="text-center text-slate-500 py-3">No matching audit entries.</div>
                  )}
                </div>
              </div>
            </section>

            <section className={`${mobileTab === 'inspector' ? 'block' : 'hidden'} lg:block lg:col-span-3`}>
              <InspectorPanel data={data} selectedNode={selectedNode} />
            </section>
          </main>
        </>
      )}

      <CustomTesterModal
        open={testerOpen}
        mode={mode}
        onClose={() => setTesterOpen(false)}
        onSubmit={runCustomProbe}
      />
    </div>
  );
}