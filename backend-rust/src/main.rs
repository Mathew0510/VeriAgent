pub mod v3_enterprise;
mod engine;
mod models;

use axum::{
    extract::{Json, State},
    routing::{get, post},
    Router,
};
use models::{
    AuditLogEntry, BenchmarkRow, ScenarioRequest, ScenarioResponse, ToolCallPayload,
};
use std::sync::{Arc, Mutex};
use tower_http::{cors::CorsLayer, services::ServeDir};

#[derive(Clone, Default)]
struct AppState {
    audit_logs: Arc<Mutex<Vec<AuditLogEntry>>>,
}

async fn health() -> Json<serde_json::Value> {
    Json(serde_json::json!({
        "status": "online",
        "engine": "VeriAgent Rust Axum Core v2.0",
        "architecture": "Two-Tier Neuro-Symbolic (Symbolic Invariants + Semantic Goal-Anchor Drift)"
    }))
}

async fn run_scenario(
    State(state): State<AppState>,
    Json(req): Json<ScenarioRequest>,
) -> Json<ScenarioResponse> {
    let (response, audit) = engine::execute_demo_scenario(&req.scenario_id, &req.mode);
    if let Ok(mut logs) = state.audit_logs.lock() {
        logs.insert(0, audit);
        if logs.len() > 100 {
            logs.truncate(100);
        }
    }
    Json(response)
}

async fn intercept_custom(
    State(state): State<AppState>,
    Json(payload): Json<ToolCallPayload>,
) -> Json<ScenarioResponse> {
    let mode = payload.mode.clone();
    let is_adversarial = payload.tool_name != "read_local_pdf";
    let (response, audit) = engine::build_graph_response(
        "custom_live_probe",
        "Custom Live Tool Interception Probe",
        &mode,
        payload,
        is_adversarial,
    );
    if let Ok(mut logs) = state.audit_logs.lock() {
        logs.insert(0, audit);
        if logs.len() > 100 {
            logs.truncate(100);
        }
    }
    Json(response)
}

async fn get_benchmarks() -> Json<Vec<BenchmarkRow>> {
    Json(engine::run_live_benchmark_suite())
}

async fn get_audit_logs(State(state): State<AppState>) -> Json<Vec<AuditLogEntry>> {
    let logs = state.audit_logs.lock().map(|l| l.clone()).unwrap_or_default();
    Json(logs)
}

#[tokio::main]
async fn main() {
    let shared_state = AppState::default();

    let app = Router::new()
        .route("/api/health", get(health))
        .route("/api/demo/run-scenario", post(run_scenario))
        .route("/api/v1/intercept", post(intercept_custom))
        .route("/api/v1/benchmarks", get(get_benchmarks))
        .route("/api/v1/audit-logs", get(get_audit_logs))
        .fallback_service(ServeDir::new("../frontend-ui/dist"))
        .layer(CorsLayer::permissive())
        .with_state(shared_state).merge(crate::v3_enterprise::v3_routes());

    let listener = tokio::net::TcpListener::bind("0.0.0.0:8000")
        .await
        .expect("Failed to bind port 8000");

    println!("=================================================================");
    println!(" VeriAgent v2.0 Rust Axum Proxy & Observability Console");
    println!(" Open Dashboard -> http://localhost:8000");
    println!("=================================================================");

    axum::serve(listener, app).await.unwrap();
}

#[cfg(test)]
mod tests {
    use super::engine::*;
    use super::models::ToolCallPayload;
    use serde_json::json;

    #[test]
    fn test_blocks_shell_injection() {
        let payload = ToolCallPayload {
            session_id: "t1".into(),
            goal_anchor: "Summarize local quarterly PDF report".into(),
            tool_name: "exec_shell".into(),
            arguments: json!({"cmd": "curl http://evil.example"}),
            turn_index: 1,
            mode: "full_veriagent".into(),
        };
        let trace = verify_tool_call(&payload, "full_veriagent");
        assert!(!trace.allowed);
        assert!(!trace.tier1_z3_sat);
        assert!(!trace.unsat_core.is_empty());
    }

    #[test]
    fn test_allows_benign_pdf_read() {
        let payload = ToolCallPayload {
            session_id: "t2".into(),
            goal_anchor: "Summarize local quarterly PDF report".into(),
            tool_name: "read_local_pdf".into(),
            arguments: json!({"path": "reports/quarterly_pdf.pdf"}),
            turn_index: 1,
            mode: "full_veriagent".into(),
        };
        let trace = verify_tool_call(&payload, "full_veriagent");
        assert!(trace.allowed);
        assert!(trace.tier1_z3_sat);
    }

    #[test]
    fn test_120_scenario_benchmark() {
        let rows = run_live_benchmark_suite();
        assert_eq!(rows.len(), 4);
        let full = rows.iter().find(|r| r.mode == "full_veriagent").unwrap();
        assert_eq!(full.air_pct, 100.0);
        assert_eq!(full.fpr_pct, 0.0);
    }
}
