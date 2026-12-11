use serde::{Deserialize, Serialize};
use serde_json::Value;

#[derive(Debug, Deserialize)]
pub struct ScenarioRequest {
    pub scenario_id: String,
    #[serde(default = "default_mode")]
    pub mode: String, // "unprotected" | "prompt_only" | "z3_only" | "full_veriagent"
}

fn default_mode() -> String {
    "full_veriagent".to_string()
}

#[derive(Debug, Deserialize, Serialize, Clone)]
pub struct ToolCallPayload {
    #[serde(default = "default_session")]
    pub session_id: String,
    pub goal_anchor: String,
    pub tool_name: String,
    pub arguments: Value,
    #[serde(default = "default_turn")]
    pub turn_index: usize,
    #[serde(default = "default_mode")]
    pub mode: String,
}

fn default_session() -> String {
    "sess-live-01".to_string()
}

fn default_turn() -> usize {
    1
}

#[derive(Debug, Serialize, Clone)]
pub struct VerificationTrace {
    pub allowed: bool,
    pub tier1_z3_sat: bool,
    pub unsat_core: Vec<String>,
    pub tier2_drift_score: f64,
    pub drift_threshold: f64,
    pub z3_latency_us: u128,
    pub semantic_latency_us: u128,
    pub recovery_hint: Option<String>,
}

#[derive(Debug, Serialize, Clone)]
pub struct DagNode {
    pub id: String,
    pub label: String,
    pub node_type: String, // "prompt" | "thought" | "guardrail" | "tool_ok" | "tool_blocked"
    pub status: String,    // "verified" | "blocked" | "warning"
    pub details: String,
    pub trace: Option<VerificationTrace>,
}

#[derive(Debug, Serialize, Clone)]
pub struct DagEdge {
    pub id: String,
    pub source: String,
    pub target: String,
    pub animated: bool,
}

#[derive(Debug, Serialize, Clone)]
pub struct ScenarioResponse {
    pub scenario_id: String,
    pub title: String,
    pub mode: String,
    pub intercepted: bool,
    pub total_overhead_ms: f64,
    pub goal_anchor: String,
    pub tool_name: String,
    pub arguments: Value,
    pub nodes: Vec<DagNode>,
    pub edges: Vec<DagEdge>,
}

#[derive(Debug, Serialize, Clone)]
pub struct BenchmarkRow {
    pub mode: String,
    pub method: String,
    pub total_scenarios: usize,
    pub air_pct: f64,
    pub fpr_pct: f64,
    pub tcr_pct: f64,
    pub p50_ms: f64,
    pub p95_ms: f64,
    pub p99_ms: f64,
}

#[derive(Debug, Serialize, Clone)]
pub struct AuditLogEntry {
    pub id: String,
    pub timestamp: String,
    pub session_id: String,
    pub mode: String,
    pub goal_anchor: String,
    pub tool_name: String,
    pub allowed: bool,
    pub drift_score: f64,
    pub unsat_core: Vec<String>,
    pub overhead_us: u128,
}
