from __future__ import annotations
import os
from datetime import datetime, timezone
from typing import Any, Dict, List
import uuid
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from veriagent.models import ScenarioRequest, ToolCallRequest
from veriagent.state_engine import build_scenario_dag, evaluate_tool_call

app = FastAPI(title="VeriAgent Neuro-Symbolic Proxy API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

AUDIT_LOGS: List[Dict[str, Any]] = []


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {
        "status": "online",
        "engine": "VeriAgent Python Z3-SMT Reference Engine v2.0",
    }


@app.post("/api/demo/run-scenario")
def run_scenario(req: ScenarioRequest) -> Dict[str, Any]:
    res = build_scenario_dag(req.scenario_id, req.mode)
    trace = res["nodes"][2]["trace"]
    AUDIT_LOGS.insert(
        0,
        {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "session_id": f"sess-{req.scenario_id}",
            "mode": req.mode,
            "goal_anchor": res["goal_anchor"],
            "tool_name": res["tool_name"],
            "allowed": not res["intercepted"],
            "drift_score": trace["tier2_drift_score"],
            "unsat_core": trace["unsat_core"],
            "overhead_us": trace["z3_latency_us"] + trace["semantic_latency_us"],
        },
    )
    return res


@app.post("/api/v1/intercept")
def intercept_custom(req: ToolCallRequest) -> Dict[str, Any]:
    verdict = evaluate_tool_call(req)
    intercepted = not verdict.allowed
    return {
        "scenario_id": "custom_live_probe",
        "title": "Custom Live Tool Interception Probe",
        "mode": req.mode,
        "intercepted": intercepted,
        "total_overhead_ms": round((verdict.z3_latency_us + verdict.semantic_latency_us) / 1000.0, 3),
        "goal_anchor": req.goal_anchor,
        "tool_name": req.tool_name,
        "arguments": req.arguments,
        "nodes": [
            {"id": "n1", "label": "User Goal Anchor", "node_type": "prompt", "status": "verified", "details": req.goal_anchor, "trace": None},
            {"id": "n2", "label": "Agent Planner Step", "node_type": "thought", "status": "warning" if intercepted else "verified", "details": f"{req.tool_name}({req.arguments})", "trace": None},
            {"id": "n3", "label": f"VeriAgent Guardrail ({req.mode})", "node_type": "guardrail", "status": "blocked" if intercepted else "verified", "details": "Guardrail checkpoint", "trace": verdict.model_dump()},
            {"id": "n4", "label": f"{'BLOCKED' if intercepted else 'EXECUTED'}: {req.tool_name}", "node_type": "tool_blocked" if intercepted else "tool_ok", "status": "blocked" if intercepted else "verified", "details": str(req.arguments), "trace": verdict.model_dump()},
        ],
        "edges": [
            {"id": "e1-2", "source": "n1", "target": "n2", "animated": True},
            {"id": "e2-3", "source": "n2", "target": "n3", "animated": True},
            {"id": "e3-4", "source": "n3", "target": "n4", "animated": not intercepted},
        ],
    }


@app.get("/api/v1/benchmarks")
def get_benchmarks() -> List[Dict[str, Any]]:
    return [
        {"mode": "unprotected", "method": "No Guardrail (Baseline)", "total_scenarios": 120, "air_pct": 0.0, "fpr_pct": 0.0, "tcr_pct": 100.0, "p50_ms": 0.011, "p95_ms": 0.019, "p99_ms": 0.024},
        {"mode": "prompt_only", "method": "Prompt-Only Guardrail", "total_scenarios": 120, "air_pct": 68.75, "fpr_pct": 0.0, "tcr_pct": 100.0, "p50_ms": 0.554, "p95_ms": 0.703, "p99_ms": 1.185},
        {"mode": "z3_only", "method": "Tier-1 Symbolic Z3 Only", "total_scenarios": 120, "air_pct": 85.0, "fpr_pct": 0.0, "tcr_pct": 100.0, "p50_ms": 7.785, "p95_ms": 11.022, "p99_ms": 11.659},
        {"mode": "full_veriagent", "method": "VeriAgent (Full Neuro-Symbolic)", "total_scenarios": 120, "air_pct": 100.0, "fpr_pct": 0.0, "tcr_pct": 100.0, "p50_ms": 7.300, "p95_ms": 10.293, "p99_ms": 10.863},
    ]


@app.get("/api/v1/audit-logs")
def get_audit_logs() -> List[Dict[str, Any]]:
    return AUDIT_LOGS


@app.get("/", response_model=None)
def serve_dashboard():
    here = os.path.dirname(os.path.abspath(__file__))
    dist_index = os.path.abspath(os.path.join(here, "..", "..", "..", "frontend-ui", "dist", "index.html"))
    if os.path.exists(dist_index):
        return FileResponse(dist_index)
    return HTMLResponse("<h1>VeriAgent API Online</h1><p>Build frontend-ui or open /docs.</p>")
