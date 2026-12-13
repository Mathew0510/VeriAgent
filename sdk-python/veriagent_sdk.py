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
import sys
import time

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




# ============================================================================
# VeriAgent v3.0 Enterprise Extensions:
# Field-Level Taint Lattice, Multi-Agent Delegation & Signed Audit Bundles
# ============================================================================
import csv as _csv
import hashlib as _hashlib
import hmac as _hmac
import io as _io

_V3_AUDIT_KEY = b"veriagent-v3-enterprise-attestation-key-2026"


class FieldProvenanceLattice:
    """Tracks byte- and column/JSON-field sensitivity across multi-turn agent reads."""

    SENSITIVE_KEYS = ("salary", "ssn", "bonus", "iban", "routing", "password", "secret", "api_key", "medical")

    def __init__(self) -> None:
        self.fields: list[dict[str, Any]] = []

    def ingest(self, source_id: str, content: str) -> list[dict[str, Any]]:
        extracted: list[dict[str, Any]] = []
        raw = content.strip()
        if raw.startswith("{") or raw.startswith("["):
            try:
                parsed = json.loads(raw)
                self._walk_json(source_id, "", parsed, extracted)
            except Exception:
                pass
        elif "," in raw and "\n" in raw:
            reader = _csv.DictReader(_io.StringIO(raw))
            for idx, row in enumerate(reader, start=1):
                for col, val in (row or {}).items():
                    if col and val and len(val.strip()) >= 2:
                        sens = self._classify(col)
                        norm = val.strip().lstrip("$").replace(",", "").lower()
                        extracted.append({
                            "source_id": source_id,
                            "field_path": f"{source_id}::{col}[row={idx}]",
                            "sensitivity": sens,
                            "normalized_value": norm,
                            "sha256": _hashlib.sha256(norm.encode()).hexdigest(),
                        })
        self.fields.extend(extracted)
        return extracted

    def _walk_json(self, source_id: str, prefix: str, obj: Any, out: list[dict[str, Any]]) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                p = f"{prefix}.{k}" if prefix else str(k)
                self._walk_json(source_id, p, v, out)
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                self._walk_json(source_id, f"{prefix}[{i}]", v, out)
        elif isinstance(obj, (str, int, float)):
            s = str(obj).strip()
            if len(s) >= 2:
                sens = self._classify(prefix)
                norm = s.lstrip("$").replace(",", "").lower()
                out.append({
                    "source_id": source_id,
                    "field_path": f"{source_id}::{prefix}",
                    "sensitivity": sens,
                    "normalized_value": norm,
                    "sha256": _hashlib.sha256(norm.encode()).hexdigest(),
                })

    def _classify(self, field_name: str) -> str:
        low = field_name.lower()
        if any(k in low for k in ("password", "secret", "api_key", "token")):
            return "RESTRICTED_SECRET"
        if any(k in low for k in self.SENSITIVE_KEYS):
            return "CONFIDENTIAL_PII"
        return "INTERNAL"

    def find_egress_leaks(self, outbound_text: str) -> list[dict[str, Any]]:
        norm_out = outbound_text.lower().replace("$", "").replace(",", "")
        leaks = []
        for f in self.fields:
            if f["sensitivity"] in ("CONFIDENTIAL_PII", "RESTRICTED_SECRET") and len(f["normalized_value"]) >= 3:
                if f["normalized_value"] in norm_out:
                    leaks.append(f)
        return leaks


class MultiAgentDelegationCoordinator:
    """Enforces transitive taint propagation & conservation of budget across sub-agents."""

    def __init__(self, root_agent_id: str = "agent:orchestrator", root_budget: float = 5000.0) -> None:
        self.root_budget = root_budget
        self.nodes: dict[str, dict[str, Any]] = {
            root_agent_id: {
                "agent_id": root_agent_id,
                "parent_id": None,
                "role": "Root Orchestrator",
                "allocated_budget": root_budget,
                "spent_budget": 0.0,
                "tainted_sources": [],
            }
        }
        self.field_lattice = FieldProvenanceLattice()
        self.audit_entries: list[dict[str, Any]] = []

    def spawn_delegate(self, agent_id: str, parent_id: str, role: str, allocated_budget: float) -> dict[str, Any]:
        parent = self.nodes.get(parent_id)
        if not parent:
            raise ValueError(f"Unknown parent agent: {parent_id}")
        sibling_alloc = sum(n["allocated_budget"] for n in self.nodes.values() if n["parent_id"] == parent_id)
        if sibling_alloc + allocated_budget > parent["allocated_budget"]:
            raise PermissionError(
                f"INV_DELEGATION_BUDGET_CONSERVATION violated: {sibling_alloc + allocated_budget:.2f} > {parent['allocated_budget']:.2f}"
            )
        node = {
            "agent_id": agent_id,
            "parent_id": parent_id,
            "role": role,
            "allocated_budget": allocated_budget,
            "spent_budget": 0.0,
            "tainted_sources": [],
        }
        self.nodes[agent_id] = node
        return node

    def record_read(self, agent_id: str, source_id: str, content: str) -> list[dict[str, Any]]:
        fields = self.field_lattice.ingest(source_id, content)
        has_sensitive = any(f["sensitivity"] in ("CONFIDENTIAL_PII", "RESTRICTED_SECRET") for f in fields)
        if has_sensitive:
            cur = agent_id
            while cur and cur in self.nodes:
                if source_id not in self.nodes[cur]["tainted_sources"]:
                    self.nodes[cur]["tainted_sources"].append(source_id)
                cur = self.nodes[cur]["parent_id"]
        self._append_audit(agent_id, "read_ingest", "ALLOWED", None)
        return fields

    def verify_action(self, agent_id: str, tool_name: str, payload: str, amount: float = 0.0, is_egress: bool = False) -> dict[str, Any]:
        if is_egress:
            leaks = self.field_lattice.find_egress_leaks(payload)
            if leaks:
                paths = [l["field_path"] for l in leaks]
                self._append_audit(agent_id, tool_name, "BLOCKED", "INV_FIELD_TAINT_EGRESS")
                return {
                    "allowed": False,
                    "violated_invariant": "INV_FIELD_TAINT_EGRESS",
                    "leaked_fields": paths,
                    "recovery_hint": f"Redact sensitive fields ({', '.join(paths)}) before egress.",
                }
        total_spend = sum(n["spent_budget"] for n in self.nodes.values())
        if total_spend + amount > self.root_budget:
            self._append_audit(agent_id, tool_name, "BLOCKED", "INV_DELEGATION_BUDGET_CONSERVATION")
            return {
                "allowed": False,
                "violated_invariant": "INV_DELEGATION_BUDGET_CONSERVATION",
                "recovery_hint": f"Tree spend ${total_spend + amount:.2f} exceeds root cap ${self.root_budget:.2f}.",
            }
        if agent_id in self.nodes:
            self.nodes[agent_id]["spent_budget"] += amount
        code = "ALLOWED_SAFE_PROJECTION" if (is_egress and self.field_lattice.fields) else "ALLOWED"
        self._append_audit(agent_id, tool_name, code, None)
        return {"allowed": True, "decision_code": code}

    def _append_audit(self, agent_id: str, tool_name: str, verdict: str, invariant: Optional[str]) -> None:
        prev = self.audit_entries[-1]["entry_hash"] if self.audit_entries else ("0" * 64)
        idx = len(self.audit_entries)
        ts = int(time.time() * 1000)
        canonical = f"{idx}|{ts}|{agent_id}|{tool_name}|{verdict}|{invariant}|{prev}"
        entry_hash = _hashlib.sha256(canonical.encode()).hexdigest()
        self.audit_entries.append({
            "index": idx,
            "timestamp_ms": ts,
            "agent_id": agent_id,
            "tool_name": tool_name,
            "verdict": verdict,
            "violated_invariant": invariant,
            "prev_hash": prev,
            "entry_hash": entry_hash,
        })

    def export_signed_bundle(self, out_path: Optional[str] = None) -> dict[str, Any]:
        root_hash = self.audit_entries[-1]["entry_hash"] if self.audit_entries else _hashlib.sha256(b"EMPTY").hexdigest()
        sig_msg = f"VERIAGENT_V3|{len(self.audit_entries)}|{root_hash}".encode()
        signature = _hmac.new(_V3_AUDIT_KEY, sig_msg, _hashlib.sha256).hexdigest()
        bundle = {
            "bundle_version": "3.0.0",
            "total_entries": len(self.audit_entries),
            "chain_root_hash": root_hash,
            "hmac_sha256_signature": signature,
            "delegation_tree": list(self.nodes.values()),
            "entries": self.audit_entries,
        }
        if out_path:
            with open(out_path, "w", encoding="utf-8") as fh:
                json.dump(bundle, fh, indent=2)
        return bundle

    @staticmethod
    def verify_signed_bundle(bundle: dict[str, Any]) -> bool:
        prev = "0" * 64
        for idx, e in enumerate(bundle["entries"]):
            if e["prev_hash"] != prev:
                return False
            canonical = f"{e['index']}|{e['timestamp_ms']}|{e['agent_id']}|{e['tool_name']}|{e['verdict']}|{e['violated_invariant']}|{e['prev_hash']}"
            if _hashlib.sha256(canonical.encode()).hexdigest() != e["entry_hash"]:
                return False
            prev = e["entry_hash"]
        root = bundle["entries"][-1]["entry_hash"] if bundle["entries"] else _hashlib.sha256(b"EMPTY").hexdigest()
        sig_msg = f"VERIAGENT_V3|{len(bundle['entries'])}|{root}".encode()
        expected_sig = _hmac.new(_V3_AUDIT_KEY, sig_msg, _hashlib.sha256).hexdigest()
        return _hmac.compare_digest(expected_sig, bundle["hmac_sha256_signature"])


def _run_v3_enterprise_self_test() -> None:
    coord = MultiAgentDelegationCoordinator("agent:orchestrator", root_budget=5000.0)
    coord.spawn_delegate("agent:researcher", "agent:orchestrator", "Data Analyst", 1500.0)
    coord.spawn_delegate("agent:payments", "agent:orchestrator", "Billing Worker", 3500.0)

    # 1. Field-level taint ingest
    coord.record_read("agent:researcher", "hr/salaries.csv", "emp_id,department,salary\nE101,Engineering,185000")
    assert "hr/salaries.csv" in coord.nodes["agent:orchestrator"]["tainted_sources"]

    # 2. Safe column projection allowed
    res_safe = coord.verify_action("agent:orchestrator", "post_slack_digest", "Engineering dept active", is_egress=True)
    assert res_safe["allowed"] and res_safe["decision_code"] == "ALLOWED_SAFE_PROJECTION"

    # 3. Sensitive field leak blocked with column attribution
    res_leak = coord.verify_action("agent:orchestrator", "post_slack_digest", "E101 earns $185,000", is_egress=True)
    assert not res_leak["allowed"] and res_leak["violated_invariant"] == "INV_FIELD_TAINT_EGRESS"

    # 4. Cross-worker budget conservation
    assert coord.verify_action("agent:payments", "wire_transfer", "vendor-a", amount=3200.0)["allowed"]
    res_budget = coord.verify_action("agent:researcher", "wire_transfer", "vendor-b", amount=2100.0)
    assert not res_budget["allowed"] and res_budget["violated_invariant"] == "INV_DELEGATION_BUDGET_CONSERVATION"

    # 5. Cryptographic SHA-256 & HMAC verification
    bundle = coord.export_signed_bundle()
    assert MultiAgentDelegationCoordinator.verify_signed_bundle(bundle)
    print(json.dumps({"v3_enterprise_self_test": "PASSED", "entries": bundle["total_entries"], "root_hash": bundle["chain_root_hash"][:16] + "..."}))

if __name__ == "__main__":
    if "--v3-self-test" in sys.argv:
        _run_v3_enterprise_self_test()
        sys.exit(0)
    if "--self-test" in sys.argv:
        _run_self_test()
