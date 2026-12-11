# VeriAgent v2.0 — Neuro-Symbolic Runtime Guardrail & Causal Execution DAG Proxy

**Author:** S. Manimaran (M.Tech CSE Major Project, Dr. M.G.R. Educational and Research Institute)

VeriAgent is a high-performance runtime security proxy for tool-augmented autonomous LLM agents. It intercepts every proposed tool call prior to execution, verifies formal capability/egress/monetary invariants (Tier-1 Symbolic Z3 SMT), bounds semantic divergence from the immutable user goal anchor (Tier-2 Semantic Drift), and visualizes causal execution trajectories in a responsive dark-mode observability console.

## Repository Structure

```text
VeriAgent_Complete_Project_v2/
├── backend-rust/          # High-speed Rust (Axum 0.8 + Tokio) proxy & verification core
├── python-engine/         # Python FastAPI + Z3 SMT reference engine, pytest suite & IEEE evaluator
├── frontend-ui/           # Responsive React 19 + TypeScript + Tailwind v4 + React Flow UI (+ prebuilt dist/)
├── docs/                  # IEEE Research Paper (.tex & .pdf), M.Tech Project Report (.md & .pdf), Viva Q&A
└── scripts/               # Windows PowerShell helper scripts
```

## Quick Start (Windows PowerShell)

### Option 1: Run the High-Speed Rust Backend (Recommended)
```powershell
cd backend-rust
cargo run --release
```
Open **`http://localhost:8000`** in your browser. *(Because `frontend-ui/dist/index.html` is pre-built, the full responsive dashboard works immediately!)*

### Option 2: Run the Python FastAPI + Z3 SMT Engine
```powershell
cd python-engine
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
python -m eval.benchmark_suite
uvicorn veriagent.proxy.app:app --reload --port 8000
```

### Option 3: Run the Full React + Vite + React Flow Dev Server
```powershell
cd frontend-ui
npm install
npm run dev
```
