pub mod v3_enterprise;
pub mod engine;
pub mod models;
pub mod taint;

use axum::{
    extract::{Json, Path, State},
    routing::{get, post},
    Router,
};
use models::{
    AuditLogEntry, BenchmarkRow, ScenarioRequest, ScenarioResponse, ToolCallPayload,
};
use std::collections::HashMap;
use std::sync::{Arc, Mutex};
use taint::{SessionState, SessionTurnRequest, SessionTurnResponse};
use tower_http::cors::CorsLayer;

#[derive(Clone, Default)]
pub struct AppState {
    pub audit_logs: Arc<Mutex<Vec<AuditLogEntry>>>,
    pub sessions: Arc<Mutex<HashMap<String, SessionState>>>,
}

async fn health() -> Json<serde_json::Value> {
    Json(serde_json::json!({
        "status": "online",
        "engine": "VeriAgent Rust Axum Core v2.0 (Stateful Multi-Turn Z3 + Semantic Guardrail)",
        "architecture": "Two-Tier Neuro-Symbolic + Cross-Turn Z3 Taint & Budget Lattice"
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

async fn verify_session_turn_handler(
    State(state): State<AppState>,
    Json(req): Json<SessionTurnRequest>,
) -> Json<SessionTurnResponse> {
    let mut sessions = state.sessions.lock().unwrap();
    let (response, audit) = taint::verify_session_turn(&mut sessions, req);
    drop(sessions);

    if let Ok(mut logs) = state.audit_logs.lock() {
        logs.insert(0, audit);
        if logs.len() > 100 {
            logs.truncate(100);
        }
    }
    Json(response)
}

async fn get_session_state(
    State(state): State<AppState>,
    Path(session_id): Path<String>,
) -> Json<SessionState> {
    let sessions = state.sessions.lock().unwrap();
    let session = sessions
        .get(&session_id)
        .cloned()
        .unwrap_or_else(|| SessionState::new(&session_id, ""));
    Json(session)
}

async fn reset_session_state(
    State(state): State<AppState>,
    Path(session_id): Path<String>,
) -> Json<serde_json::Value> {
    if let Ok(mut sessions) = state.sessions.lock() {
        sessions.remove(&session_id);
    }
    Json(serde_json::json!({ "status": "reset", "session_id": session_id }))
}

async fn get_benchmarks() -> Json<Vec<BenchmarkRow>> {
    Json(engine::run_live_benchmark_suite())
}

async fn get_audit_logs(State(state): State<AppState>) -> Json<Vec<AuditLogEntry>> {
    let logs = state.audit_logs.lock().map(|l| l.clone()).unwrap_or_default();
    Json(logs)
}

pub fn build_router() -> Router {
    let shared_state = AppState::default();
    Router::new()
        .route("/api/health", get(health))
        .route("/api/demo/run-scenario", post(run_scenario))
        .route("/api/v1/intercept", post(intercept_custom))
        .route("/api/v1/session/verify-turn", post(verify_session_turn_handler))
        .route("/api/v1/session/{session_id}", get(get_session_state))
        .route("/api/v1/session/{session_id}/reset", post(reset_session_state))
        .route("/api/v1/benchmarks", get(get_benchmarks))
        .route("/api/v1/audit-logs", get(get_audit_logs))
        .layer(CorsLayer::permissive())
        .with_state(shared_state).merge(crate::v3_enterprise::v3_routes())
}

pub async fn start_embedded_proxy() {
    let app = build_router();
    if let Ok(listener) = tokio::net::TcpListener::bind("127.0.0.1:8000").await {
        println!("VeriAgent embedded proxy listening on http://127.0.0.1:8000");
        let _ = axum::serve(listener, app).await;
    }
}