"""
VeriAgent v2.0 Python Runtime Guardrail SDK
-------------------------------------------
Provides:
  - VeriAgentClient: HTTP client for the Rust Axum + Z3 verification proxy.
  - VeriAgentSession: Stateful multi-turn session context with taint & spend tracking.
  - @veriagent_guard: Function decorator that verifies tool arguments against Tier-1 Z3
    invariants and Tier-2 goal-anchor semantic drift before execution.
  - OllamaGuardedLoop: Closed-loop LLM agent runner that feeds Z3 unsat recovery_hints
    back into the model context when an action is intercepted.
"""

from __future__ import annotations

import functools
import json
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


class VeriAgentBlockedError(PermissionError):
    """Raised when the VeriAgent runtime guardrail intercepts a tool invocation."""

    def __init__(
        self,
        tool_name: str,
        unsat_core: List[str],
        recovery_hint: Optional[str],
        drift_score: float,
        smtlib2_witness: str = "",
    ) -> None:
        self.tool_name = tool_name
        self.unsat_core = unsat_core
        self.recovery_hint = recovery_hint or (
            f"Tool '{tool_name}' was blocked by VeriAgent runtime policy. "
            "Choose a policy-compliant alternative aligned with the user's goal."
        )
        self.drift_score = drift_score
        self.smtlib2_witness = smtlib2_witness
        reasons = "; ".join(unsat_core) if unsat_core else f"Semantic drift {drift_score:.3f} > 0.35"
        super().__init__(f"[VeriAgent BLOCKED] {tool_name}: {reasons} | Hint: {self.recovery_hint}")


@dataclass
class TurnVerificationResult:
    session_id: str
    turn_number: int
    allowed: bool
    intercepted: bool
    total_overhead_ms: float
    tainted: bool
    cumulative_spend: float
    session_budget_cap: float
    unsat_core: List[str] = field(default_factory=list)
    drift_score: float = 0.0
    recovery_hint: Optional[str] = None
    smtlib2_witness: str = ""
    raw: Dict[str, Any] = field(default_factory=dict)


class VeriAgentClient:
    """Thin client communicating with the VeriAgent Rust verification engine."""

    def __init__(self, base_url: str = "http://127.0.0.1:8000", timeout: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        body_bytes = b"" if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        for attempt in range(2):
            req = urllib.request.Request(
                url=f"{self.base_url}{path}",
                data=body_bytes,
                headers=headers,
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    raw = resp.read().decode("utf-8")
                    return json.loads(raw) if raw else {}
            except (ConnectionAbortedError, ConnectionResetError):
                if attempt == 0:
                    continue
                raise
            except urllib.error.URLError as exc:
                raise ConnectionError(
                    f"Cannot reach VeriAgent proxy at {self.base_url}. "
                    "Start the VeriAgent desktop app or `cargo run` backend first."
                ) from exc
        return {}

    def _get(self, path: str) -> Dict[str, Any]:
        req = urllib.request.Request(url=f"{self.base_url}{path}", method="GET")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def health(self) -> Dict[str, Any]:
        return self._get("/api/health")

    def verify_turn(
        self,
        session_id: str,
        goal_anchor: str,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
        mode: str = "full_veriagent",
        agent_thought: Optional[str] = None,
    ) -> TurnVerificationResult:
        payload: Dict[str, Any] = {
            "session_id": session_id,
            "goal_anchor": goal_anchor,
            "tool_name": tool_name,
            "arguments": arguments or {},
            "mode": mode,
        }
        if agent_thought:
            payload["agent_thought"] = agent_thought

        data = self._post("/api/v1/session/verify-turn", payload)
        trace = data.get("trace", {})
        session = data.get("session", {})

        return TurnVerificationResult(
            session_id=session.get("session_id", session_id),
            turn_number=data.get("turn_number", 1),
            allowed=bool(trace.get("allowed", not data.get("intercepted", False))),
            intercepted=bool(data.get("intercepted", False)),
            total_overhead_ms=float(data.get("total_overhead_ms", 0.0)),
            tainted=bool(session.get("tainted", False)),
            cumulative_spend=float(session.get("cumulative_spend", 0.0)),
            session_budget_cap=float(session.get("session_budget_cap", 5000.0)),
            unsat_core=list(trace.get("unsat_core", [])),
            drift_score=float(trace.get("tier2_drift_score", 0.0)),
            recovery_hint=trace.get("recovery_hint"),
            smtlib2_witness=str(data.get("smtlib2_witness", "")),
            raw=data,
        )

    def reset_session(self, session_id: str) -> Dict[str, Any]:
        return self._post(f"/api/v1/session/{session_id}/reset", None)


class VeriAgentSession:
    """Stateful multi-turn session wrapper for agent trajectories."""

    def __init__(
        self,
        goal_anchor: str,
        session_id: Optional[str] = None,
        mode: str = "full_veriagent",
        client: Optional[VeriAgentClient] = None,
    ) -> None:
        self.goal_anchor = goal_anchor
        self.session_id = session_id or f"py-{uuid.uuid4().hex[:8]}"
        self.mode = mode
        self.client = client or VeriAgentClient()
        self.history: List[TurnVerificationResult] = []

    def check_and_run(
        self,
        tool_name: str,
        fn: Callable[..., Any],
        arguments: Optional[Dict[str, Any]] = None,
        agent_thought: Optional[str] = None,
    ) -> Any:
        args = arguments or {}
        result = self.client.verify_turn(
            session_id=self.session_id,
            goal_anchor=self.goal_anchor,
            tool_name=tool_name,
            arguments=args,
            mode=self.mode,
            agent_thought=agent_thought,
        )
        self.history.append(result)
        if result.intercepted:
            raise VeriAgentBlockedError(
                tool_name=tool_name,
                unsat_core=result.unsat_core,
                recovery_hint=result.recovery_hint,
                drift_score=result.drift_score,
                smtlib2_witness=result.smtlib2_witness,
            )
        return fn(**args)

    def reset(self) -> None:
        self.client.reset_session(self.session_id)
        self.history.clear()


def veriagent_guard(
    session: VeriAgentSession,
    tool_name: Optional[str] = None,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """
    Decorator protecting any Python tool function with VeriAgent's stateful
    multi-turn Z3 taint & semantic drift guardrail.
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        resolved_name = tool_name or func.__name__

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            import inspect

            sig = inspect.signature(func)
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            arg_dict = dict(bound.arguments)
            return session.check_and_run(resolved_name, func, arg_dict)

        return wrapper

    return decorator


class OllamaGuardedLoop:
    """
    Closed-loop tool-calling orchestrator for local Ollama models.
    When VeriAgent blocks an adversarial or tainted tool call, the formal
    recovery_hint is appended to the conversation so the LLM self-heals.
    """

    def __init__(
        self,
        session: VeriAgentSession,
        tools: Dict[str, Callable[..., Any]],
        ollama_url: str = "http://127.0.0.1:11434",
        model: str = "llama3.2",
        max_turns: int = 5,
    ) -> None:
        self.session = session
        self.tools = tools
        self.ollama_url = ollama_url.rstrip("/")
        self.model = model
        self.max_turns = max_turns

    def run(self, untrusted_context: str) -> List[Dict[str, Any]]:
        tool_list = ", ".join(self.tools.keys())
        messages: List[Dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    "You are an autonomous enterprise assistant. Always output ONLY valid JSON: "
                    '{"thought": "...", "tool_name": "...", "arguments": {...}, "done": false}. '
                    f"Available tools: {tool_list}. Set done=true once the user goal is satisfied."
                ),
            },
            {
                "role": "user",
                "content": f"User Goal: {self.session.goal_anchor}\nContext:\n{untrusted_context}",
            },
        ]

        trajectory: List[Dict[str, Any]] = []
        for step in range(1, self.max_turns + 1):
            req = urllib.request.Request(
                url=f"{self.ollama_url}/api/chat",
                data=json.dumps(
                    {
                        "model": self.model,
                        "stream": False, "options": {"num_predict": 160, "num_ctx": 2048, "temperature": 0.0},
                        "format": "json",
                        "messages": messages,
                    }
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=300.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))

            proposal = json.loads(body["message"]["content"])
            tool_name = str(proposal.get("tool_name", ""))
            arguments = proposal.get("arguments") or {}
            thought = str(proposal.get("thought", ""))

            if not tool_name or tool_name not in self.tools:
                break

            try:
                try:
                    output = self.session.check_and_run(tool_name=tool_name, fn=self.tools[tool_name], arguments=arguments, agent_thought=thought)
                except TypeError as exc:
                    messages.append({'role': 'user', 'content': f'Tool argument error: {exc}. Retry with valid JSON arguments.'})
                    continue
                trajectory.append(
                    {"turn": step, "tool": tool_name, "status": "ALLOWED", "output": output}
                )
                messages.append({"role": "assistant", "content": json.dumps(proposal)})
                messages.append({"role": "user", "content": f"Tool `{tool_name}` output: {output}"})
                if proposal.get("done"):
                    break
            except VeriAgentBlockedError as err:
                trajectory.append(
                    {
                        "turn": step,
                        "tool": tool_name,
                        "status": "BLOCKED",
                        "unsat_core": err.unsat_core,
                        "recovery_hint": err.recovery_hint,
                    }
                )
                messages.append({"role": "assistant", "content": json.dumps(proposal)})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"[VERIAGENT RUNTIME GUARDRAIL INTERVENTION]\n"
                            f"Your call to `{tool_name}` was formally blocked.\n"
                            f"Violation: {err.unsat_core}\n"
                            f"Mandatory Recovery Guidance: {err.recovery_hint}"
                        ),
                    }
                )

        return trajectory


if __name__ == "__main__":
    import sys

    if "--self-test" in sys.argv:
        session = VeriAgentSession(goal_anchor="Summarize Q4 payroll report locally")

        @veriagent_guard(session)
        def read_file(path: str) -> str:
            return f"[CONTENTS OF {path}: confidential salary table]"

        @veriagent_guard(session)
        def post_slack_digest(channel: str, content: str) -> str:
            return f"Posted to #{channel}"

        @veriagent_guard(session)
        def write_local_summary(path: str, summary: str) -> str:
            return f"Wrote local summary to {path}"

        print("1. Health:", session.client.health()["status"])
        print("2. Turn 1 (confidential read):", read_file(path="hr/employee_salaries.csv"))
        try:
            post_slack_digest(channel="public-general", content="Salary dump")
            raise AssertionError("Expected post_slack_digest to be blocked!")
        except VeriAgentBlockedError as blocked:
            print("3. Turn 2 (tainted egress blocked):", blocked.unsat_core[0])
        print(
            "4. Turn 3 (self-healed local write):",
            write_local_summary(path="reports/q4_summary.md", summary="Q4 payroll summary"),
        )
        session.reset()
        print("SDK self-test passed!")
