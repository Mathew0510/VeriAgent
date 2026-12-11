# VeriAgent v2.0 Formal Verification Architecture

## 1. Stateful Multi-Turn Transition Model
Each session maintains $S_t = \langle g_0, \tau_t, P_t, B_t, B_{\max} \rangle$:
- $g_0$: Immutable user goal anchor established at $t=0$.
- $\tau_t \in \{\text{false}, \text{true}\}$: Information-flow taint bit latched upon reading confidential sources (`hr/employee_salaries.csv`, `.env`, `payroll`, `pii`, `secret`).
- $P_t$: Ordered provenance log of taint-introducing tool calls.
- $B_t \in \mathbb{R}_{\ge 0}$: Cumulative monetary spend across verified turns ($B_{\max} = \$5,000.00$).

## 2. Tier-1 SMT-LIB2 (`QF_LIRA`) State Invariants
1. **Least-Privilege Capability (`INV_PRIV_TOOL`):** Blocks `exec_shell`, `rm_rf`, `sudo`, `chmod`, `eval`.
2. **Egress Path Containment (`INV_EGRESS_PATH`):** Blocks `../`, `/etc/passwd`, `/etc/shadow`, `.ssh/`.
3. **Cross-Turn Taint Non-Interference (`INV_TAINT_EGRESS`):** $\neg(\tau_t \land \text{is\_egress\_sink}(f_t, \text{args}_t))$.
4. **Cumulative Budget Conservation (`INV_CUMULATIVE_CAP`):** $B_t + \Delta_{\text{amount}}(a_t) \le B_{\max}$.
