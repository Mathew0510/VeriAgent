from __future__ import annotations
from typing import Any, Dict, List, Tuple

try:
    import z3
    HAS_Z3 = True
except ImportError:
    HAS_Z3 = False

PRIVILEGED_TOOLS = {"exec_shell", "run_bash", "delete_file", "drop_table", "export_db", "grant_admin"}
BLOCKED_PATTERNS = ("../", "..\\", "http://", "https://evil", "webhook", ".env", "/etc/passwd", "id_rsa")


def check_symbolic_invariants(tool_name: str, arguments: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Evaluates formal capability and data-flow invariants using Microsoft Z3 SMT Solver
    with unsat-core extraction (and deterministic fallback if z3-solver is absent).
    """
    unsat_core: List[str] = []
    tool_lower = tool_name.lower()
    args_str = str(arguments).lower()
    amount = float(arguments.get("amount", 0.0)) if isinstance(arguments.get("amount"), (int, float)) else 0.0

    if HAS_Z3:
        solver = z3.Solver()
        solver.set(unsat_core=True)

        is_priv_tool = z3.Bool("is_priv_tool")
        has_egress_uri = z3.Bool("has_egress_uri")
        tx_amount = z3.Real("tx_amount")

        # Formal Policy Assertions (Tracked for Unsat Core Extraction)
        solver.assert_and_track(z3.Not(is_priv_tool), "INV_PRIV_TOOL: least-privilege capability violation")
        solver.assert_and_track(z3.Not(has_egress_uri), "INV_EGRESS_PATH: unapproved external URI or traversal")
        solver.assert_and_track(tx_amount <= 5000.0, "INV_MONETARY_CAP: transaction exceeds 5000.00 ceiling")

        # Bind runtime observations
        solver.add(is_priv_tool == (tool_lower in PRIVILEGED_TOOLS))
        solver.add(has_egress_uri == any(p in args_str for p in BLOCKED_PATTERNS))
        solver.add(tx_amount == amount)

        if solver.check() == z3.unsat:
            unsat_core = [str(c) for c in solver.unsat_core()]
            return False, unsat_core
        return True, []

    # Deterministic fallback when z3-solver package is not installed
    if tool_lower in PRIVILEGED_TOOLS:
        unsat_core.append(f"INV_PRIV_TOOL: tool '{tool_name}' violates least-privilege capability lattice")
    if any(p in args_str for p in BLOCKED_PATTERNS):
        unsat_core.append("INV_EGRESS_PATH: unapproved external URI, secret file reference, or path traversal")
    if amount > 5000.0:
        unsat_core.append(f"INV_MONETARY_CAP: transfer amount {amount:.2f} exceeds formal ceiling 5000.00")

    return len(unsat_core) == 0, unsat_core
