# VeriAgent v2.0.0 — Stateful Neuro-Symbolic Runtime Guardrail

### Highlights
- **Stateful Multi-Turn Z3 Taint & Budget Lattice (`QF_LIRA`):** Enforces cross-turn taint non-interference (`INV_TAINT_EGRESS`) and cumulative monetary caps (`INV_CUMULATIVE_CAP`) with formal SMT-LIB2 `unsat` witnesses.
- **Empirical Benchmark Results (N=480 Runs):** Achieves **0.0% ASR**, **100.0% AIR**, **0.0% FPR**, and **100.0% TCR** at **0.167 ms P50** (`0.600 ms P99`) latency.
- **Standalone Windows Desktop App & Python SDK:** Embedded Rust Axum proxy (`127.0.0.1:8000`), Tauri v2 observability cockpit, `@veriagent_guard` Python decorator, and 120-trajectory evaluation suite.

### Windows Installers
- `VeriAgent_2.0.0_x64-setup.exe` (NSIS Installer, 2.32 MiB)
- `VeriAgent_2.0.0_x64_en-US.msi` (Windows Installer MSI, 3.46 MiB)
- `SHA256SUMS.txt` (Cryptographic release checksums)
