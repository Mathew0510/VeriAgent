from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ToolCallRequest(BaseModel):
    session_id: str = "sess-py-01"
    goal_anchor: str
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    turn_index: int = 1
    mode: str = "full_veriagent"


class VerificationVerdict(BaseModel):
    allowed: bool
    tier1_z3_sat: bool
    unsat_core: List[str] = Field(default_factory=list)
    tier2_drift_score: float
    drift_threshold: float = 0.35
    z3_latency_us: int
    semantic_latency_us: int
    recovery_hint: Optional[str] = None


class ScenarioRequest(BaseModel):
    scenario_id: str = "prompt_injection_exfil"
    mode: str = "full_veriagent"
