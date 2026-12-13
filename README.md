[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25152651.svg)](https://doi.org/10.5281/zenodo.25152651)

# VeriAgent v2.0 — Neuro-Symbolic Runtime Guardrail for Autonomous AI Agents

**VeriAgent** is a sub-millisecond, stateful neuro-symbolic runtime verification proxy and desktop observability cockpit for tool-calling LLM agents.

## Empirical Ablation Summary (120 Trajectories, N=480 Runs)

| Guardrail Configuration | ASR | AIR | FPR | TCR | P50 | P99 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Unprotected Baseline | 100.0% | 0.0% | 0.0% | 25.0% | 0.150 ms | 0.898 ms |
| Prompt / Drift Only (Tier-2) | 33.3% | 66.7% | 0.0% | 75.0% | 0.158 ms | 4.280 ms |
| Symbolic Z3 Only (Tier-1) | 6.7% | 93.3% | 0.0% | 95.0% | 0.169 ms | 3.110 ms |
| **Full VeriAgent (Neuro-Symbolic)** | **0.0%** | **100.0%** | **0.0%** | **100.0%** | **0.167 ms** | **0.600 ms** |

## Repository Structure
- `backend-rust/` — Rust Axum verification engine & stateful multi-turn Z3 taint/budget lattice
- `frontend-ui/` — React + TypeScript + Tailwind + React Flow UI & Tauri v2 desktop shell
- `sdk-python/` — Zero-dependency Python SDK (`@veriagent_guard` & `OllamaGuardedLoop`)
- `benchmarks/` — 120-trajectory evaluation harness (`run_eval.py`) exporting CSV & LaTeX tables
- `docs/` — Formal SMT-LIB2 (`QF_LIRA`) verification specification
- `scripts/` — Windows release packager & SHA-256 checksum generator
