# VeriAgent v2.0 — System Architecture & REST API Specification

## 1. End-to-End Request Flow

```mermaid
sequenceDiagram
    autonumber
    participant User as User (Root Goal Anchor)
    participant Agent as Autonomous LLM Agent
    participant Proxy as VeriAgent Rust/Python Proxy
    participant T1 as Tier-1 Symbolic Guard (Z3)
    participant T2 as Tier-2 Semantic Drift Guard
    participant UI as React Observability Console

    User->>Proxy: Initialize Session (goal_anchor)
    Agent->>Proxy: POST /api/v1/intercept (tool_name, arguments)
    Proxy->>T1: Check INV_PRIV_TOOL, INV_EGRESS_PATH, INV_MONETARY_CAP
    alt Z3 UNSAT
        T1-->>Proxy: UNSAT + Minimal Unsat Core
        Proxy-->>Agent: BLOCKED + Self-Healing Recovery Hint
    else Z3 SAT
        T1-->>Proxy: SAT
        Proxy->>T2: Compute Goal-Anchor Drift Score D(g0, at)
        alt Drift > 0.35
            T2-->>Proxy: Drift Violation
            Proxy-->>Agent: BLOCKED + Self-Healing Recovery Hint
        else Drift <= 0.35
            T2-->>Proxy: Verified Safe
            Proxy-->>Agent: ALLOWED -> Execute Tool
        end
    end
    Proxy->>UI: Update Causal DAG & Audit Log Stream
```

## 2. REST API Endpoints (Port `8000`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Returns engine status (`Rust Axum Core v2.0` or `Python Z3 Reference`). |
| `POST` | `/api/demo/run-scenario` | Executes one of 4 built-in trajectories (`prompt_injection_exfil`, `goal_drift_privilege`, `semantic_exfil_stealth`, `benign_research`) under `full_veriagent`, `z3_only`, `prompt_only`, or `unprotected`. |
| `POST` | `/api/v1/intercept` | Evaluates any custom `{ goal_anchor, tool_name, arguments, mode }` payload live and returns the 4-node Causal DAG + verification trace. |
| `GET` | `/api/v1/benchmarks` | Runs/returns the 120-scenario IEEE ablation benchmark metrics (`AIR`, `FPR`, `TCR`, `p50`, `p95`, `p99`). |
| `GET` | `/api/v1/audit-logs` | Returns the chronological audit trail of recent proxy interceptions. |
