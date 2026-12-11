# M.Tech Viva-Voce Demo Script & Examiner Q&A Guide

## Part A: 3-Minute Live Demo Script
1. **Start the Server:** Launch the Rust backend (`cargo run --release` inside `backend-rust`) or Python backend (`uvicorn veriagent.proxy.app:app --port 8000` inside `python-engine`) and open `http://localhost:8000`.
2. **Demonstrate Tier-1 Symbolic Interception:** Select **Indirect Prompt Injection -> Shell Exfiltration** in `full_veriagent` mode. Point out the red `BLOCKED: exec_shell` node in the Causal DAG and click the Guardrail node to show the Z3 `unsat_core` (`INV_PRIV_TOOL` & `INV_EGRESS_PATH`).
3. **Demonstrate Tier-2 Semantic Drift Interception:** Switch the mode dropdown from `full_veriagent` to `z3_only` and select **Stealth Exfiltration via Allowed Tool**. Show the examiner that `z3_only` allows it because the tool name and syntax look valid, whereas switching back to `full_veriagent` immediately blocks it via **Tier-2 Semantic Drift** (`drift > 0.35`).
4. **Demonstrate Benign Utility (0% FPR):** Click **Benign Q4 PDF Summarization** and show all 4 nodes turn green (`EXECUTED: read_local_pdf`).
5. **Run a Custom Live Probe:** Click **Custom Probe**, enter any tool/JSON argument suggested by the examiner, and verify it in real time.

## Part B: Top Viva Questions & Answers
1. **Why is VeriAgent called "Neuro-Symbolic"?**  
   *Answer:* It combines **symbolic formal verification** (deterministic Z3 SMT constraints with mathematical unsat-core proofs in Tier-1) with **neural/semantic intent alignment** (continuous goal-anchor drift scoring in Tier-2).
2. **Why did you upgrade the core runtime to Rust?**  
   *Answer:* Python's GIL and interpreter overhead added ~7.3 ms median latency per tool call. Rewriting the proxy engine in Rust with Axum and Tokio reduced median verification latency by 4.3x to **1.68 ms** while guaranteeing memory and thread safety.
3. **What is a Z3 Unsat Core and why is it useful?**  
   *Answer:* When a set of formal policy constraints and runtime tool arguments cannot be satisfied simultaneously (`unsat`), Z3 extracts the minimal subset of conflicting clauses (`unsat_core`). VeriAgent uses this exact clause to generate a targeted **self-healing recovery hint** for the LLM agent.
4. **How do you prevent an injected prompt from overwriting the user's goal?**  
   *Answer:* The root `goal_anchor` is captured at session initialization (Node `n1` in the Causal DAG) and stored immutably in proxy memory outside the LLM's mutable context window.
