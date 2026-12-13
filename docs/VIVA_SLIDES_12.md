---
marp: true
theme: default
paginate: true
---
# Slide 1: VeriAgent v2.0
**Sub-Millisecond Stateful Neuro-Symbolic Runtime Verification for Autonomous Tool-Calling Agents**
- Author: S Manimaran | M.Tech CSE | DOI: `10.5281/zenodo.25152651`
- *Speaker Note:* Present VeriAgent as a deterministic runtime security proxy sitting between an AI agent and system tools.
---
# Slide 2: Motivation — The Agentic Attack Surface
- Modern LLM agents read files, query APIs, send Slack messages, and execute payments.
- Indirect prompt injection hides malicious commands inside untrusted data (`CSV`, emails, web pages).
---
# Slide 3: Why Existing Guardrails Fail
- **Prompt / Secondary LLM Filters:** High latency (500+ ms) and bypassable by adversarial phrasing.
- **Stateless Access Controls:** Check each call in isolation; blind to cross-turn data leaks and cumulative spend.
---
# Slide 4: Threat Model (4 Attack Vectors)
1. Indirect Privilege Escalation (`exec_shell`, path traversal)
2. Cross-Turn Confidential Taint Exfiltration (`read_file` $\rightarrow$ `post_slack_digest`)
3. Cumulative Monetary Smurfing (`$2,200 + $2,200 + $1,500 > $5,000` cap)
4. Stealth Semantic Goal Hijacking
---
# Slide 5: System Architecture
- **Rust `Axum` Verification Proxy (`127.0.0.1:8000`):** Out-of-process mediation before execution.
- **Python `@veriagent_guard` SDK:** 1-line decorator + `OllamaGuardedLoop`.
- **Tauri v2 + React Flow Cockpit:** Real-time causal DAG and SMT-LIB2 witness viewer.
---
# Slide 6: Tier-1 Formal Model (`QF_LIRA` State Machine)
- Session State: $S_t = \langle g_0, \tau_t, P_t, B_t, B_{\max} \rangle$
- Enforces `INV_PRIV_TOOL`, `INV_EGRESS_PATH`, `INV_TAINT_EGRESS`, and `INV_CUMULATIVE_CAP`.
---
# Slide 7: Tier-2 Semantic Goal-Anchor Drift
- Maps tool arguments to canonical domain concepts (e.g., *salary*, *payroll*, *compensation*).
- Blocks stealth hijackings when drift $d(g_0, a_t) > 0.35$ while preserving **0.0% FPR**.
---
# Slide 8: Closed-Loop Self-Healing via `unsat` Witnesses
- Rejected actions generate a verifiable SMT-LIB2 `(check-sat) ; => unsat` proof + `recovery_hint`.
- Agent self-corrects to a policy-compliant local action instead of crashing.
---
# Slide 9: 480-Trajectory Empirical Ablation
- **Baseline:** 100.0% ASR | **Tier-2 Only:** 33.3% ASR | **Tier-1 Only:** 6.7% ASR
- **Full VeriAgent:** **0.0% ASR**, **100.0% AIR**, **0.0% FPR**, **100.0% TCR** (See `fig1_ablation_overview.pdf`).
---
# Slide 10: Sub-Millisecond Latency & Live `llama3.2` Evaluation
- **Z3 Verification Latency:** **0.167 ms** P50 (`0.600 ms` P99) — `0.0002%` of LLM inference time.
- **Live `llama3.2:latest` Self-Healing:** **100.0%** recovery rate on intercepted violations.
---
# Slide 11: Live Demonstration Walkthrough
- Desktop App (`Live Ollama & Taint Lab` $\rightarrow$ `Auto-Run 3 Turns`) + `python sdk-python\veriagent_sdk.py --self-test`.
---
# Slide 12: Conclusion, Open-Source Artifact & Future Work
- Open-source MIT release (`v2.0.1`), Windows installers, IEEE paper, and Zenodo DOI (`10.5281/zenodo.25152651`).
- Future work: Byte-level field tainting and multi-agent delegation lattices.