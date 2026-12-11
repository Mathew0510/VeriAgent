export interface VerificationTrace {
  allowed: boolean;
  tier1_z3_sat: boolean;
  unsat_core: string[];
  tier2_drift_score: number;
  drift_threshold: number;
  z3_latency_us: number;
  semantic_latency_us: number;
  recovery_hint?: string | null;
}

export interface DagNodeData {
  id: string;
  label: string;
  node_type: 'prompt' | 'thought' | 'guardrail' | 'tool_ok' | 'tool_blocked';
  status: 'verified' | 'blocked' | 'warning';
  details: string;
  trace?: VerificationTrace | null;
}

export interface ScenarioResponse {
  scenario_id: string;
  title: string;
  mode: string;
  intercepted: boolean;
  total_overhead_ms: number;
  goal_anchor: string;
  tool_name: string;
  arguments: Record<string, unknown>;
  nodes: DagNodeData[];
  edges: { id: string; source: string; target: string; animated: boolean }[];
}

export interface BenchmarkRow {
  mode: string;
  method: string;
  total_scenarios: number;
  air_pct: number;
  fpr_pct: number;
  tcr_pct: number;
  p50_ms: number;
  p95_ms: number;
  p99_ms: number;
}

export interface AuditLogEntry {
  id: string;
  timestamp: string;
  session_id: string;
  mode: string;
  goal_anchor: string;
  tool_name: string;
  allowed: boolean;
  drift_score: number;
  unsat_core: string[];
  overhead_us: number;
}
