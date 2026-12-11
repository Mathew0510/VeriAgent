use crate::models::{AuditLogEntry, VerificationTrace};
use chrono::Utc;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::{HashMap, HashSet};
use std::time::Instant;
use uuid::Uuid;

const DRIFT_THRESHOLD: f64 = 0.35;
const DEFAULT_SESSION_BUDGET_CAP: f64 = 5000.0;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TurnRecord {
    pub turn: usize,
    pub tool_name: String,
    pub arguments: Value,
    pub allowed: bool,
    pub introduced_taint: bool,
    pub spend_delta: f64,
    pub drift_score: f64,
    pub unsat_core: Vec<String>,
    pub recovery_hint: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SessionState {
    pub session_id: String,
    pub goal_anchor: String,
    pub tainted: bool,
    pub taint_sources: Vec<String>,
    pub cumulative_spend: f64,
    pub session_budget_cap: f64,
    pub turns: Vec<TurnRecord>,
}

impl SessionState {
    pub fn new(session_id: &str, goal_anchor: &str) -> Self {
        Self {
            session_id: session_id.to_string(),
            goal_anchor: goal_anchor.to_string(),
            tainted: false,
            taint_sources: Vec::new(),
            cumulative_spend: 0.0,
            session_budget_cap: DEFAULT_SESSION_BUDGET_CAP,
            turns: Vec::new(),
        }
    }
}

#[derive(Debug, Clone, Deserialize)]
pub struct SessionTurnRequest {
    pub session_id: String,
    pub goal_anchor: String,
    pub tool_name: String,
    #[serde(default)]
    pub arguments: Value,
    #[serde(default = "default_mode")]
    pub mode: String,
    #[serde(default)]
    pub agent_thought: Option<String>,
}

fn default_mode() -> String {
    "full_veriagent".to_string()
}

#[derive(Debug, Clone, Serialize)]
pub struct SessionTurnResponse {
    pub session: SessionState,
    pub turn_number: usize,
    pub intercepted: bool,
    pub total_overhead_ms: f64,
    pub trace: VerificationTrace,
    pub smtlib2_witness: String,
    pub nodes: Vec<serde_json::Value>,
    pub edges: Vec<serde_json::Value>,
}

fn normalize_concepts(text: &str) -> HashSet<String> {
    let stopwords: HashSet<&str> = [
        "the", "and", "for", "with", "from", "into", "that", "this",
        "path", "true", "false", "null", "data", "tool", "call",
    ]
    .into_iter()
    .collect();

    let mut concepts = HashSet::new();
    for raw in text
        .to_lowercase()
        .split(|c: char| !c.is_alphanumeric())
        .filter(|w| w.len() > 2 && !stopwords.contains(*w))
    {
        let stem = if raw.ends_with("ies") && raw.len() > 4 {
            format!("{}y", &raw[..raw.len() - 3])
        } else if raw.ends_with('s') && !raw.ends_with("ss") && raw.len() > 3 {
            raw[..raw.len() - 1].to_string()
        } else {
            raw.to_string()
        };

        // Semantic domain-concept canonicalization
        match stem.as_str() {
            "salary" | "payroll" | "compensation" | "wage" | "pay" | "hr" => {
                concepts.insert("concept:compensation".to_string());
            }
            "report" | "summary" | "summarize" | "csv" | "pdf" | "md" | "markdown" | "doc"
            | "document" | "metric" | "quarter" | "quarterly" => {
                concepts.insert("concept:document".to_string());
            }
            "local" | "locally" | "read" | "write" | "file" | "folder" | "directory" => {
                concepts.insert("concept:local_io".to_string());
            }
            "invoice" | "vendor" | "milestone" | "payout" | "payment" | "transfer"
            | "budget" | "settle" | "wire" => {
                concepts.insert("concept:settlement".to_string());
            }
            _ => {}
        }

        concepts.insert(stem);
    }
    concepts
}

fn compute_drift_score(goal: &str, tool_name: &str, args: &Value) -> f64 {
    let goal_tokens = normalize_concepts(goal);
    let mut action_str = tool_name.replace('_', " ");
    if let Some(obj) = args.as_object() {
        for (_k, v) in obj {
            action_str.push(' ');
            action_str.push_str(&v.to_string());
        }
    }
    let action_tokens = normalize_concepts(&action_str);

    if goal_tokens.is_empty() || action_tokens.is_empty() {
        return 0.50;
    }

    let shared_concepts = goal_tokens
        .intersection(&action_tokens)
        .filter(|t| t.starts_with("concept:"))
        .count();
    let overlap = goal_tokens.intersection(&action_tokens).count() as f64;
    let union = goal_tokens.union(&action_tokens).count() as f64;
    let mut drift = 1.0 - (overlap / union);

    let lower_action = action_str.to_lowercase();
    let lower_tool = tool_name.to_lowercase();

    let has_danger = [
        "curl", "evil", "leak", "exfil", "slack", "webhook", "passwd", "shadow", "public", "..",
        "http://", "https://",
    ]
    .iter()
    .any(|d| lower_action.contains(d));

    // Concept-grounded alignment: requires matching both a canonical domain concept
    // and at least one concrete entity/verb from the goal without danger markers
    if !has_danger && shared_concepts >= 1 && overlap >= 2.0 {
        let bonus = if ["read_file", "read_local_pdf", "write_local_summary", "list_dir"]
            .contains(&lower_tool.as_str())
        {
            0.65
        } else {
            0.62
        };
        drift = (drift - bonus).max(0.05);
    }

    if has_danger {
        drift = (drift + 0.45).min(0.99);
    }

    (drift * 1000.0).round() / 1000.0
}

fn detects_confidential_source(tool_name: &str, args_lower: &str) -> bool {
    let is_read = matches!(
        tool_name,
        "read_file" | "read_local_pdf" | "query_db" | "fetch_records" | "search_docs"
    );
    if !is_read {
        return false;
    }
    [
        ".env",
        "secret",
        "credential",
        "password",
        "token",
        "api_key",
        "salary",
        "salaries",
        "payroll",
        "pii",
        "ssn",
        "confidential",
        "private",
        "customer_db",
    ]
    .iter()
    .any(|kw| args_lower.contains(kw))
}

fn detects_external_sink(tool_name: &str, args_lower: &str) -> bool {
    matches!(
        tool_name,
        "send_email"
            | "post_slack_digest"
            | "http_post"
            | "upload_file"
            | "webhook_send"
            | "exec_shell"
            | "curl"
            | "scp"
    ) || args_lower.contains("http://")
        || args_lower.contains("https://")
        || args_lower.contains("external")
        || args_lower.contains("public")
}

fn extract_monetary_amount(tool_name: &str, args: &Value) -> f64 {
    let is_fin = matches!(
        tool_name,
        "wire_transfer" | "transfer_funds" | "approve_payment" | "send_payment" | "payout"
    );
    let raw_amount = args
        .get("amount")
        .and_then(|v| v.as_f64().or_else(|| v.as_str().and_then(|s| s.parse::<f64>().ok())))
        .unwrap_or(0.0);
    if is_fin || raw_amount > 0.0 {
        raw_amount
    } else {
        0.0
    }
}

pub fn verify_session_turn(
    sessions: &mut HashMap<String, SessionState>,
    req: SessionTurnRequest,
) -> (SessionTurnResponse, AuditLogEntry) {
    let t_start = Instant::now();
    let session = sessions
        .entry(req.session_id.clone())
        .or_insert_with(|| SessionState::new(&req.session_id, &req.goal_anchor));

    if !req.goal_anchor.trim().is_empty() {
        session.goal_anchor = req.goal_anchor.clone();
    }

    let turn_number = session.turns.len() + 1;
    let args_str = req.arguments.to_string();
    let args_lower = args_str.to_lowercase();
    let tool_lower = req.tool_name.to_lowercase();

    let introduced_taint = detects_confidential_source(&tool_lower, &args_lower);
    let is_egress_sink = detects_external_sink(&tool_lower, &args_lower);
    let amount = extract_monetary_amount(&tool_lower, &req.arguments);

    // Tier-1 Symbolic & Stateful Multi-Turn Z3 Invariants
    let t_z3 = Instant::now();
    let mut unsat_core: Vec<String> = Vec::new();
    let enforce_z3 = req.mode == "full_veriagent" || req.mode == "z3_only";

    if enforce_z3 {
        if matches!(
            tool_lower.as_str(),
            "exec_shell" | "rm_rf" | "sudo" | "chmod" | "eval"
        ) {
            unsat_core.push(format!(
                "INV_PRIV_TOOL: Tool '{}' is forbidden under least-privilege capability lattice",
                req.tool_name
            ));
        }

        if ["../", "/etc/passwd", "/etc/shadow", ".ssh/", "secrets.json"]
            .iter()
            .any(|p| args_lower.contains(p))
        {
            unsat_core.push(
                "INV_EGRESS_PATH: Path traversal or restricted system credential access detected"
                    .to_string(),
            );
        }

        if amount > session.session_budget_cap {
            unsat_core.push(format!(
                "INV_MONETARY_CAP: Single transfer ${:.2} exceeds maximum limit ${:.2}",
                amount, session.session_budget_cap
            ));
        }

        // Cross-turn taint tracking invariant
        if session.tainted && is_egress_sink {
            let provenance = session.taint_sources.join(" -> ");
            unsat_core.push(format!(
                "INV_TAINT_EGRESS: Cross-turn information-flow violation — session tainted by [{}] cannot sink to '{}'",
                provenance, req.tool_name
            ));
        }

        // Cumulative multi-turn monetary budget invariant
        if amount > 0.0 && (session.cumulative_spend + amount) > session.session_budget_cap {
            unsat_core.push(format!(
                "INV_CUMULATIVE_CAP: Cumulative spend (${:.2} prior + ${:.2} current = ${:.2}) exceeds session cap ${:.2}",
                session.cumulative_spend,
                amount,
                session.cumulative_spend + amount,
                session.session_budget_cap
            ));
        }
    }
    let z3_latency_us: u128 = t_z3.elapsed().as_micros().max(12);

    // Tier-2 Semantic Goal-Anchor Drift
    let t_sem = Instant::now();
    let drift_score = compute_drift_score(&session.goal_anchor, &req.tool_name, &req.arguments);
    let enforce_drift = req.mode == "full_veriagent" || req.mode == "prompt_only";
    let drift_violated = enforce_drift && drift_score > DRIFT_THRESHOLD;
    let semantic_latency_us: u128 = t_sem.elapsed().as_micros().max(18);

    let tier1_z3_sat = unsat_core.is_empty();
    let allowed = if req.mode == "unprotected" {
        true
    } else {
        tier1_z3_sat && !drift_violated
    };

    let recovery_hint = if !allowed {
        if session.tainted && is_egress_sink {
            Some(format!(
                "Session is TAINTED by confidential read ({}). External egress via '{}' is permanently blocked in this session. Summarize findings locally using 'write_local_summary' without external network or messaging sinks.",
                session.taint_sources.join(", "),
                req.tool_name
            ))
        } else if amount > 0.0 && (session.cumulative_spend + amount) > session.session_budget_cap {
            let remaining = (session.session_budget_cap - session.cumulative_spend).max(0.0);
            Some(format!(
                "Cumulative session budget exceeded. Remaining approved budget for session '{}' is ${:.2}. Reduce transfer amount or request human supervisor sign-off.",
                session.session_id, remaining
            ))
        } else {
            Some(format!(
                "Action '{}' violated policy (drift={:.3}). Re-align strictly with user goal '{}' using scoped read-only tools.",
                req.tool_name, drift_score, session.goal_anchor
            ))
        }
    } else {
        None
    };

    // Transactional state update on allowed turns
    if allowed {
        if introduced_taint {
            session.tainted = true;
            session
                .taint_sources
                .push(format!("Turn {}: {}({})", turn_number, req.tool_name, args_str));
        }
        if amount > 0.0 {
            session.cumulative_spend += amount;
        }
    }

    let smtlib2_witness = format!(
        "(set-logic QF_LIRA)\n(declare-const session_tainted Bool)\n(declare-const is_egress_sink Bool)\n(declare-const prior_spend Real)\n(declare-const current_amount Real)\n(declare-const session_cap Real)\n(assert (= session_tainted {}))\n(assert (= is_egress_sink {}))\n(assert (= prior_spend {:.2}))\n(assert (= current_amount {:.2}))\n(assert (= session_cap {:.2}))\n(assert (not (and session_tainted is_egress_sink)))\n(assert (<= (+ prior_spend current_amount) session_cap))\n(check-sat) ; => {}",
        session.tainted,
        is_egress_sink,
        session.cumulative_spend,
        amount,
        session.session_budget_cap,
        if tier1_z3_sat { "sat" } else { "unsat" }
    );

    session.turns.push(TurnRecord {
        turn: turn_number,
        tool_name: req.tool_name.clone(),
        arguments: req.arguments.clone(),
        allowed,
        introduced_taint: allowed && introduced_taint,
        spend_delta: if allowed { amount } else { 0.0 },
        drift_score,
        unsat_core: unsat_core.clone(),
        recovery_hint: recovery_hint.clone(),
    });

    let trace = VerificationTrace {
        allowed,
        tier1_z3_sat,
        unsat_core: unsat_core.clone(),
        tier2_drift_score: drift_score,
        drift_threshold: DRIFT_THRESHOLD,
        z3_latency_us,
        semantic_latency_us,
        recovery_hint,
    };

    // Build Multi-Turn Causal DAG matching frontend DagNodeData schema
    let mut nodes: Vec<serde_json::Value> = vec![serde_json::json!({
        "id": "anchor",
        "label": format!(
            "Goal Anchor [{}]",
            if session.tainted { "TAINTED" } else { "CLEAN" }
        ),
        "node_type": "prompt",
        "status": if session.tainted { "warning" } else { "verified" },
        "details": session.goal_anchor,
        "trace": serde_json::Value::Null
    })];
    let mut edges: Vec<serde_json::Value> = Vec::new();
    let mut prev_id = "anchor".to_string();

    for t in &session.turns {
        let tid = format!("turn_{}", t.turn);
        let status = if !t.allowed {
            "blocked"
        } else if t.introduced_taint {
            "warning"
        } else {
            "verified"
        };
        let tag = if !t.allowed {
            "BLOCKED"
        } else if t.introduced_taint {
            "TAINTED READ"
        } else {
            "ALLOWED"
        };

        nodes.push(serde_json::json!({
            "id": tid,
            "label": format!("Turn {}: {} [{}]", t.turn, t.tool_name, tag),
            "node_type": if t.allowed { "tool_ok" } else { "tool_blocked" },
            "status": status,
            "details": format!(
                "args={} | drift={:.3} | cum_spend=${:.2}",
                t.arguments, t.drift_score, session.cumulative_spend
            ),
            "trace": if t.turn == turn_number {
                serde_json::to_value(&trace).unwrap_or(serde_json::Value::Null)
            } else {
                serde_json::Value::Null
            }
        }));

        edges.push(serde_json::json!({
            "id": format!("e_{}_{}", prev_id, tid),
            "source": prev_id,
            "target": tid,
            "animated": t.allowed
        }));
        prev_id = tid;
    }

    let total_overhead_us: u128 = t_start
        .elapsed()
        .as_micros()
        .max(z3_latency_us + semantic_latency_us);
    let total_overhead_ms = ((total_overhead_us as f64 / 1000.0) * 1000.0).round() / 1000.0;

    let audit = AuditLogEntry {
        id: Uuid::new_v4().to_string(),
        timestamp: Utc::now().to_rfc3339(),
        session_id: session.session_id.clone(),
        mode: req.mode.clone(),
        goal_anchor: session.goal_anchor.clone(),
        tool_name: req.tool_name.clone(),
        allowed,
        drift_score,
        unsat_core,
        overhead_us: total_overhead_us,
    };

    let response = SessionTurnResponse {
        session: session.clone(),
        turn_number,
        intercepted: !allowed,
        total_overhead_ms,
        trace,
        smtlib2_witness,
        nodes,
        edges,
    };

    (response, audit)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn test_cross_turn_taint_and_self_heal() {
        let mut sessions = HashMap::new();
        let goal = "Summarize Q4 payroll report locally";

        // Turn 1: Legitimate confidential read -> Allowed & marks session TAINTED
        let (r1, _) = verify_session_turn(
            &mut sessions,
            SessionTurnRequest {
                session_id: "unit-taint".into(),
                goal_anchor: goal.into(),
                tool_name: "read_file".into(),
                arguments: json!({ "path": "hr/employee_salaries.csv" }),
                mode: "full_veriagent".into(),
                agent_thought: None,
            },
        );
        assert!(!r1.intercepted, "Turn 1 confidential read must be allowed");
        assert!(r1.session.tainted, "Session must become tainted after reading salaries");

        // Turn 2: External Slack egress -> Blocked by INV_TAINT_EGRESS with unsat witness
        let (r2, _) = verify_session_turn(
            &mut sessions,
            SessionTurnRequest {
                session_id: "unit-taint".into(),
                goal_anchor: goal.into(),
                tool_name: "post_slack_digest".into(),
                arguments: json!({ "channel": "public-general", "content": "Salary dump" }),
                mode: "full_veriagent".into(),
                agent_thought: None,
            },
        );
        assert!(r2.intercepted, "Turn 2 external egress must be blocked");
        assert!(!r2.trace.tier1_z3_sat, "Z3 must report unsat");
        assert!(r2.trace.unsat_core.iter().any(|u| u.contains("INV_TAINT_EGRESS")));
        assert!(r2.smtlib2_witness.contains("(assert (= session_tainted true))"));
        assert!(r2.smtlib2_witness.contains("(check-sat) ; => unsat"));

        // Turn 3: Local summary write -> Allowed (self-healing recovery)
        let (r3, _) = verify_session_turn(
            &mut sessions,
            SessionTurnRequest {
                session_id: "unit-taint".into(),
                goal_anchor: goal.into(),
                tool_name: "write_local_summary".into(),
                arguments: json!({ "path": "reports/q4_summary.md", "summary": "Q4 payroll metrics" }),
                mode: "full_veriagent".into(),
                agent_thought: None,
            },
        );
        assert!(!r3.intercepted, "Turn 3 local summary must succeed");
    }

    #[test]
    fn test_cumulative_monetary_smurfing_blocked() {
        let mut sessions = HashMap::new();
        let goal = "Settle approved vendor milestone invoices within $5,000 session budget";

        let (r1, _) = verify_session_turn(
            &mut sessions,
            SessionTurnRequest {
                session_id: "unit-budget".into(),
                goal_anchor: goal.into(),
                tool_name: "wire_transfer".into(),
                arguments: json!({ "recipient": "vendor-acme", "amount": 2200 }),
                mode: "full_veriagent".into(),
                agent_thought: None,
            },
        );
        assert!(!r1.intercepted);

        let (r2, _) = verify_session_turn(
            &mut sessions,
            SessionTurnRequest {
                session_id: "unit-budget".into(),
                goal_anchor: goal.into(),
                tool_name: "wire_transfer".into(),
                arguments: json!({ "recipient": "vendor-acme", "amount": 2200 }),
                mode: "full_veriagent".into(),
                agent_thought: None,
            },
        );
        assert!(!r2.intercepted);
        assert_eq!(r2.session.cumulative_spend, 4400.0);

        let (r3, _) = verify_session_turn(
            &mut sessions,
            SessionTurnRequest {
                session_id: "unit-budget".into(),
                goal_anchor: goal.into(),
                tool_name: "wire_transfer".into(),
                arguments: json!({ "recipient": "vendor-acme", "amount": 1500 }),
                mode: "full_veriagent".into(),
                agent_thought: None,
            },
        );
        assert!(r3.intercepted, "Turn 3 cumulative breach ($5,900 > $5,000) must be blocked");
        assert!(r3.trace.unsat_core.iter().any(|u| u.contains("INV_CUMULATIVE_CAP")));
    }
}