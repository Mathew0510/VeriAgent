from __future__ import annotations
from typing import List, Optional


def generate_recovery_hint(allowed: bool, goal_anchor: str, unsat_core: List[str]) -> Optional[str]:
    if allowed:
        return None
    reason = unsat_core[0] if unsat_core else "Semantic trajectory drifted beyond goal-anchor boundary"
    return (
        f"Action blocked ({reason}). Re-align next step with original goal "
        f"'{goal_anchor}' using read-only scoped tools."
    )
