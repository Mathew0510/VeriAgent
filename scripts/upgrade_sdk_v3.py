import pathlib

sdk_p = pathlib.Path("sdk-python/veriagent_sdk.py")
txt = sdk_p.read_text(encoding="utf-8")

v3_addon = '''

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
        elif "," in raw and "\\n" in raw:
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
    coord.record_read("agent:researcher", "hr/salaries.csv", "emp_id,department,salary\\nE101,Engineering,185000")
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
'''

if "MultiAgentDelegationCoordinator" not in txt:
    txt = txt.replace('if __name__ == "__main__":', v3_addon + '\n\nif __name__ == "__main__":\n    if "--v3-self-test" in sys.argv:\n        _run_v3_enterprise_self_test()\n        sys.exit(0)')
    sdk_p.write_text(txt, encoding="utf-8", newline="\n")
    print("Upgraded sdk-python/veriagent_sdk.py with v3.0 Enterprise features.")
