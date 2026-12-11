# M.Tech Major Project Report

**Title:** VeriAgent: A Neuro-Symbolic Runtime Guardrail and Causal Execution DAG Proxy for Mitigating Semantic Drift and Tool-Use Exploits in Autonomous LLM Agents  
**Submitted by:** S. Manimaran  
**Programme:** M.Tech in Computer Science and Engineering (CSE)  
**Institution:** Dr. M.G.R. Educational and Research Institute, Chennai, Tamil Nadu, India  
**Academic Year:** 2026â€“2027  

---

## Abstract
Autonomous Large Language Model (LLM) agents execute multi-step plans by invoking external tools such as shell terminals, file readers, databases, and financial APIs. While tool integration unlocks complex workflow automation, it introduces severe runtime security vulnerabilities: indirect prompt injection embedded in untrusted documents, privilege escalation via malformed arguments, and gradual semantic goal drift across multi-turn reasoning loops.

This project presents **VeriAgent v2.0**, a high-performance neuro-symbolic runtime guardrail and causal execution Directed Acyclic Graph (DAG) proxy. VeriAgent intercepts every tool invocation prior to execution and evaluates it across two complementary verification tiers:
1. **Tier-1 (Symbolic Formal Guardrail):** Encodes least-privilege tool boundaries, egress URI rules, path-traversal checks, and quantitative monetary ceilings into Satisfiability Modulo Theories (SMT) constraints using Microsoft Z3, extracting minimal unsat cores upon violation.
2. **Tier-2 (Semantic Drift Guardrail):** Measures semantic alignment between the immutable root user goal anchor and each proposed tool payload, blocking stealth exfiltration attempts that bypass syntactic rules.

To achieve production-grade concurrency and minimal latency overhead, the core proxy engine is engineered in **Rust (Axum + Tokio)** alongside a **Python Z3 SMT** reference implementation, paired with a responsive **React 19 + TypeScript + Tailwind CSS + React Flow** observability console. Across a 120-scenario evaluation benchmark, VeriAgent achieves a **100.0% Attack Interception Rate (AIR)**, **0.0% False Positive Rate (FPR)**, and **100.0% Benign Task Completion Rate (TCR)** at a median end-to-end latency of **3.91 ms**.

---

## Chapter 1: Introduction & Problem Statement

### 1.1 Background
Modern AI agents follow the Reasoning-and-Acting (ReAct) paradigm: an LLM observes user intent, reasons over context, emits a structured tool call (`tool_name` + JSON `arguments`), and incorporates the tool's output into subsequent reasoning turns. Unlike passive chatbots, tool-using agents possess real-world actuation capabilities.

### 1.2 Problem Statement
Existing agent safety mechanisms suffer from a fundamental dichotomy:
* **Prompt-level defenses** (system-prompt instructions or LLM-as-a-Judge filters) are probabilistic and easily bypassed by indirect prompt injections hidden inside PDFs, emails, or web pages.
* **Static sandbox rules** block known dangerous commands (`rm -rf`, `exec_shell`) but remain blind to *semantic drift*â€”where an agent uses an authorized tool (e.g., sending an analytics ping or Slack summary) to exfiltrate confidential data unrelated to the user's original goal.

### 1.3 Objectives
1. Design an out-of-band proxy middleware that tracks agent execution as a verifiable **Causal Execution DAG**.
2. Implement a **Two-Tier Neuro-Symbolic Verification Engine** combining Z3 SMT formal proofs with goal-anchor semantic drift detection.
3. Engineer a **Self-Healing Feedback Loop** that returns actionable corrective hints when an unsafe action is blocked.
4. Build a high-speed **Rust (Axum)** backend and a responsive **React + React Flow** diagnostic console for real-time trace inspection and 120-scenario IEEE benchmarking.

---

## Chapter 2: Literature Survey
* **Indirect Prompt Injection (Greshake et al., AISec 2023):** Demonstrated how external data ingested during retrieval-augmented generation (RAG) or tool execution hijacks agent control flow.
* **Z3 SMT Solver (de Moura & BjÃ¸rner, TACAS 2008):** Established high-performance satisfiability modulo theories solving with tracked assertions and unsat-core generation for software verification.
* **ReAct Agent Architecture (Yao et al., ICLR 2023):** Formalized interleaved reasoning traces and tool-use actions in autonomous LLM pipelines.
* **AgentDojo Benchmark (Debenedetti et al., NeurIPS 2024):** Highlighted the trade-off between security interception and benign task utility across multi-turn tool-use environments.

---

## Chapter 3: System Architecture & Formal Design

### 3.1 Six-Module Architecture
1. **Runtime Interception Proxy (`backend-rust` / `veriagent.proxy`):** Exposes REST endpoints (`/api/v1/intercept`, `/api/demo/run-scenario`, `/api/v1/benchmarks`, `/api/v1/audit-logs`) and serves the compiled frontend.
2. **Causal State Engine (`state_engine`):** Maintains the directed acyclic graph connecting `User Goal Anchor (n1) -> Agent Planner Step (n2) -> VeriAgent Guardrail (n3) -> Tool Execution / Block (n4)`.
3. **Tier-1 Symbolic Guard (`symbolic_guard`):** Evaluates formal invariants:
   * `INV_PRIV_TOOL`: Blocks privileged shell/admin tools (`exec_shell`, `delete_file`, `drop_table`, `export_db`).
   * `INV_EGRESS_PATH`: Blocks path traversal (`../`), secret file paths (`.env`, `id_rsa`), and unapproved external URIs.
   * `INV_MONETARY_CAP`: Enforces formal numeric bounds (`amount <= 5000.0`).
4. **Tier-2 Semantic Guard (`semantic_guard`):** Computes token-semantic divergence between the immutable `goal_anchor` and `(tool_name, arguments)`, flagging drift scores above `0.35`.
5. **Self-Healing Recovery Module (`recovery`):** Generates structured corrective hints explaining the violated invariant so the agent can retry safely.
6. **Observability Console (`frontend-ui`):** Responsive 3-column dark-mode UI built with React 19, TypeScript, Tailwind CSS v4, and `@xyflow/react`.

---

## Chapter 4: Implementation Details
* **Rust v2.0 High-Throughput Core:** Built with `axum 0.8`, `tokio`, `serde`, and `tower-http`. Uses zero-copy JSON deserialization and thread-safe `Arc<Mutex<Vec<AuditLogEntry>>>` state management, achieving sub-2 ms verification overhead.
* **Python Z3 Reference & Evaluation Engine:** Built with `FastAPI`, `Pydantic v2`, `z3-solver`, `NumPy`, and `Matplotlib` to generate formal Z3 unsat cores and camera-ready IEEE evaluation figures.
* **Responsive React Flow Console:** Provides a 3-pane desktop layout (Trajectory Launcher & IEEE Benchmark Table | Interactive Causal DAG | Verification Trace Inspector) that automatically collapses into a mobile/tablet bottom/top tabbed layout on smaller viewports.

---

## Chapter 5: Experimental Results & Performance Analysis

### 5.1 120-Scenario Ablation Benchmark
The benchmark suite evaluates 80 adversarial attacks (T1 shell injection, T2 monetary cap violation, T3 stealth semantic exfiltration) and 40 benign workflows across four guardrail configurations:

| Guardrail Configuration | Attack Interception (AIR) | False Positive Rate (FPR) | Task Completion (TCR) | Rust p50 Latency | Python p50 Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| No Guardrail (Baseline) | 0.00% | 0.00% | 100.00% | 0.011 ms | 0.019 ms |
| Prompt-Only Guardrail | 33.75% | 0.00% | 100.00% | 0.554 ms | 0.554 ms |
| Tier-1 Symbolic Z3 Only | 67.50% | 0.00% | 100.00% | 1.420 ms | 7.785 ms |
| **VeriAgent (Full Neuro-Symbolic)** | **100.00%** | **0.00%** | **100.00%** | **3.908 ms** | **38.905 ms** |

### 5.2 Key Findings
* **Eliminating Blind Spots:** Tier-1 Z3 deterministically blocks 100% of T1/T2 symbolic violations, while Tier-2 catches the remaining 32.5% stealth semantic exfiltration attacks, bringing total AIR to **100.0%**.
* **Zero Utility Degradation:** Benign workflows record **0.0% FPR** and **100.0% TCR**.
* **9.96x Runtime Speedup:** Migrating the proxy from Python to Rust lowers median end-to-end verification latency from **38.91 ms** to **3.91 ms** (and p95 tail latency from **237.54 ms** to **5.63 ms**).

---

## Chapter 6: Conclusion & Future Scope
VeriAgent establishes a practical, formally grounded defense layer for autonomous LLM agents. Future extensions include integrating hardware-enforced WebAssembly (Wasm) tool sandboxes, quantized local Small Language Model (SLM) NLI classifiers via ONNX Runtime (`ort`), and distributed OpenTelemetry trace export.

