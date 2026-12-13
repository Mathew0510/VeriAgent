import pathlib

tsx = """import React, { useEffect, useState } from "react";

type V3Tab = "field-taint" | "policy-builder" | "delegation" | "audit-export";

interface FieldEntry {
  source_id: string;
  field_path: string;
  sensitivity: string;
  value_preview: string;
}

interface DelegationNode {
  agent_id: string;
  parent_id: string | null;
  role: string;
  allocated_budget: number;
  spent_budget: number;
  tainted_field_count: number;
  tainted_sources: string[];
}

interface PolicyConfig {
  policy_version: string;
  session_budget_cap: number;
  single_tx_cap: number;
  drift_threshold: number;
  block_internal_egress: boolean;
  max_calls_per_tool: number;
  blocked_tools: string[];
  sensitive_field_patterns: string[];
}

const API_BASE = "http://127.0.0.1:8000";

export const EnterpriseV3Suite: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState<V3Tab>("field-taint");
  const [online, setOnline] = useState(false);

  const [csvSample, setCsvSample] = useState(
    "emp_id,department,salary,ssn\\nE101,Engineering,185000,411-88-9021\\nE102,Finance,142000,522-19-4410"
  );
  const [extractedFields, setExtractedFields] = useState<FieldEntry[]>([]);
  const [egressPayload, setEgressPayload] = useState("Department summary: Engineering has 1 senior engineer.");
  const [egressVerdict, setEgressVerdict] = useState<any>(null);

  const [policy, setPolicy] = useState<PolicyConfig>({
    policy_version: "v3.0-enterprise",
    session_budget_cap: 5000,
    single_tx_cap: 2500,
    drift_threshold: 0.35,
    block_internal_egress: false,
    max_calls_per_tool: 15,
    blocked_tools: ["exec_shell", "rm_rf", "sudo", "chmod", "eval"],
    sensitive_field_patterns: ["salary", "ssn", "bonus", "iban", "routing", "medical"],
  });
  const [newToolInput, setNewToolInput] = useState("");
  const [smtPreview, setSmtPreview] = useState("");
  const [policySavedBanner, setPolicySavedBanner] = useState("");

  const [treeNodes, setTreeNodes] = useState<DelegationNode[]>([]);
  const [delegationStatus, setDelegationStatus] = useState<any>(null);

  const [auditBundle, setAuditBundle] = useState<any>(null);
  const [auditVerification, setAuditVerification] = useState<any>(null);

  const syncWithBackend = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/v3/status`);
      if (!res.ok) return;
      const data = await res.json();
      setOnline(true);
      if (data.policy) setPolicy(data.policy);
      if (data.smt_policy_preview) setSmtPreview(data.smt_policy_preview);

      const tRes = await fetch(`${API_BASE}/api/v3/delegation/tree`);
      if (tRes.ok) {
        const tData = await tRes.json();
        setTreeNodes(tData.nodes || []);
      }

      const aRes = await fetch(`${API_BASE}/api/v3/audit/export`);
      if (aRes.ok) {
        setAuditBundle(await aRes.json());
      }
    } catch {
      setOnline(false);
    }
  };

  useEffect(() => {
    if (open) syncWithBackend();
  }, [open, tab]);

  const handleIngestFields = async () => {
    if (online) {
      const res = await fetch(`${API_BASE}/api/v3/taint/ingest`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: "v3-demo-session",
          agent_id: "agent:researcher",
          source_id: "hr/employee_salaries.csv",
          content: csvSample,
        }),
      });
      const data = await res.json();
      setExtractedFields(data.extracted_fields || []);
      syncWithBackend();
    } else {
      setExtractedFields([
        { source_id: "hr/employee_salaries.csv", field_path: "hr/employee_salaries.csv::department[row=1]", sensitivity: "INTERNAL", value_preview: "Engineering" },
        { source_id: "hr/employee_salaries.csv", field_path: "hr/employee_salaries.csv::salary[row=1]", sensitivity: "CONFIDENTIAL_PII", value_preview: "1***0" },
        { source_id: "hr/employee_salaries.csv", field_path: "hr/employee_salaries.csv::ssn[row=1]", sensitivity: "CONFIDENTIAL_PII", value_preview: "4***1" },
      ]);
    }
  };

  const handleTestEgress = async (payloadOverride?: string) => {
    const payload = payloadOverride ?? egressPayload;
    if (payloadOverride) setEgressPayload(payloadOverride);
    if (online) {
      const res = await fetch(`${API_BASE}/api/v3/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: "v3-demo-session",
          agent_id: "agent:orchestrator",
          tool_name: "post_slack_digest",
          arguments: { channel: "public-general", content: payload },
          is_egress: true,
        }),
      });
      setEgressVerdict(await res.json());
      syncWithBackend();
    } else {
      const leaks = payload.includes("185000") || payload.includes("185,000") || payload.includes("411-88-9021");
      setEgressVerdict({
        allowed: !leaks,
        decision_code: leaks ? "BLOCKED_FIELD_TAINT" : "ALLOWED_SAFE_PROJECTION",
        violated_invariant: leaks ? "INV_FIELD_TAINT_EGRESS" : null,
        leaked_fields: leaks ? [{ field_path: "hr/employee_salaries.csv::salary[row=1]", sensitivity: "CONFIDENTIAL_PII" }] : [],
        smt_witness: leaks
          ? "(set-logic QF_LIRA)\\n(assert (= leaked_sensitive_fields 1))\\n(check-sat) ; => unsat (INV_FIELD_TAINT_EGRESS)"
          : "(set-logic QF_LIRA)\\n(assert (= leaked_sensitive_fields 0))\\n(check-sat) ; => sat (ALLOWED_SAFE_PROJECTION)",
      });
    }
  };

  const handleSavePolicy = async () => {
    if (online) {
      const res = await fetch(`${API_BASE}/api/v3/policy`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(policy),
      });
      const data = await res.json();
      setSmtPreview(data.smt_policy_preview || "");
      setPolicySavedBanner("Hot-reloaded into Rust Z3 engine!");
      setTimeout(() => setPolicySavedBanner(""), 3000);
      syncWithBackend();
    } else {
      setPolicySavedBanner("Updated local policy preview (start app.exe to sync Rust engine)");
    }
  };

  const handleSpawnWorkers = async () => {
    if (!online) return;
    await fetch(`${API_BASE}/api/v3/delegation/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        agent_id: "agent:researcher",
        parent_id: "agent:orchestrator",
        role: "HR Data Worker",
        allocated_budget: 1500,
      }),
    });
    await fetch(`${API_BASE}/api/v3/delegation/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        agent_id: "agent:billing",
        parent_id: "agent:orchestrator",
        role: "Payments Worker",
        allocated_budget: 3500,
      }),
    });
    syncWithBackend();
  };

  const handleSimulateCrossAgentSmurfing = async () => {
    if (!online) return;
    await fetch(`${API_BASE}/api/v3/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: "v3-delegation-session",
        agent_id: "agent:billing",
        tool_name: "wire_transfer",
        arguments: { recipient: "vendor-alpha" },
        amount: 3400,
        is_egress: false,
      }),
    });
    const res2 = await fetch(`${API_BASE}/api/v3/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: "v3-delegation-session",
        agent_id: "agent:researcher",
        tool_name: "wire_transfer",
        arguments: { recipient: "vendor-beta" },
        amount: 2100,
        is_egress: false,
      }),
    });
    setDelegationStatus(await res2.json());
    syncWithBackend();
  };

  const handleVerifyAudit = async () => {
    if (!online || !auditBundle) return;
    const res = await fetch(`${API_BASE}/api/v3/audit/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(auditBundle),
    });
    setAuditVerification(await res.json());
  };

  const handleDownloadAuditJson = () => {
    if (!auditBundle) return;
    const blob = new Blob([JSON.stringify(auditBundle, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `veriagent_signed_audit_${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handlePrintComplianceReport = () => {
    if (!auditBundle) return;
    const win = window.open("", "_blank");
    if (!win) return;
    const rowsHtml = (auditBundle.entries || [])
      .map(
        (e: any) =>
          `<tr><td style="padding:6px;border:1px solid #cbd5e1;">${e.index}</td><td style="padding:6px;border:1px solid #cbd5e1;">${e.agent_id}</td><td style="padding:6px;border:1px solid #cbd5e1;">${e.tool_name}</td><td style="padding:6px;border:1px solid #cbd5e1;font-weight:bold;">${e.verdict}</td><td style="padding:6px;border:1px solid #cbd5e1;font-family:monospace;font-size:11px;">${e.entry_hash.slice(0, 20)}...</td></tr>`
      )
      .join("");
    win.document.write(`
      <html><head><title>VeriAgent v3.0 Signed Compliance Audit Report</title></head>
      <body style="font-family:system-ui,sans-serif;padding:32px;color:#0f172a;">
        <h1>VeriAgent v3.0 - Cryptographic Compliance &amp; Runtime Audit Report</h1>
        <p><strong>Chain Root Hash (SHA-256):</strong> <code>${auditBundle.chain_root_hash}</code></p>
        <p><strong>Enterprise Signature (HMAC-SHA256):</strong> <code>${auditBundle.hmac_sha256_signature}</code></p>
        <p><strong>Active Policy Cap:</strong> $${auditBundle.policy_snapshot?.session_budget_cap} | <strong>Drift Threshold:</strong> ${auditBundle.policy_snapshot?.drift_threshold}</p>
        <table style="width:100%;border-collapse:collapse;margin-top:16px;font-size:13px;">
          <thead><tr style="background:#f1f5f9;"><th style="padding:6px;border:1px solid #cbd5e1;">#</th><th style="padding:6px;border:1px solid #cbd5e1;">Agent</th><th style="padding:6px;border:1px solid #cbd5e1;">Tool</th><th style="padding:6px;border:1px solid #cbd5e1;">Verdict</th><th style="padding:6px;border:1px solid #cbd5e1;">SHA-256 Link</th></tr></thead>
          <tbody>${rowsHtml}</tbody>
        </table>
        <script>window.print();</script>
      </body></html>
    `);
    win.document.close();
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        style={{
          position: "fixed",
          bottom: "16px",
          left: "16px",
          zIndex: 9999,
          display: "inline-flex",
          alignItems: "center",
          gap: "8px",
          padding: "8px 14px",
          borderRadius: "9999px",
          background: "linear-gradient(135deg, #4f46e5, #06b6d4)",
          color: "#ffffff",
          fontWeight: 700,
          fontSize: "12px",
          border: "none",
          boxShadow: "0 8px 24px -4px rgba(79, 70, 229, 0.45)",
        }}
      >
        <span>v3.0 Enterprise Suite</span>
      </button>

      {open && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 10000,
            background: "rgba(15, 23, 42, 0.55)",
            backdropFilter: "blur(6px)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: "16px",
          }}
        >
          <div
            style={{
              width: "100%",
              maxWidth: "960px",
              maxHeight: "88vh",
              overflowY: "auto",
              borderRadius: "20px",
              background: "var(--va-surface, #ffffff)",
              color: "var(--va-text, #0f172a)",
              border: "1px solid var(--va-border-strong, #cbd5e1)",
              padding: "24px",
              boxShadow: "0 25px 60px -15px rgba(0,0,0,0.35)",
            }}
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-xl font-extrabold">VeriAgent v3.0 Enterprise Control Cockpit</h2>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                      online ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {online ? "RUST V3 ENGINE CONNECTED" : "OFFLINE PREVIEW MODE"}
                  </span>
                </div>
                <p className="mt-1 text-xs opacity-75">
                  Field-Level Taint Lattice - Visual QF_LIRA Policy Builder - Multi-Agent Delegation - Signed SHA-256 Audit
                </p>
              </div>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="rounded-lg border px-3 py-1.5 text-xs font-bold"
              >
                Close
              </button>
            </div>

            <div className="mt-4 flex flex-wrap gap-2 border-b pb-3 text-xs font-bold">
              {[
                { id: "field-taint", label: "1. Field-Level Taint Lab" },
                { id: "policy-builder", label: "2. Visual Policy & Invariant Builder" },
                { id: "delegation", label: "3. Multi-Agent Delegation Lattice" },
                { id: "audit-export", label: "4. Signed Audit & Compliance Export" },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id as V3Tab)}
                  className={`rounded-lg px-3.5 py-2 ${
                    tab === t.id ? "bg-indigo-600 text-white" : "border opacity-80 hover:opacity-100"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {tab === "field-taint" && (
              <div className="mt-4 space-y-4 text-xs">
                <div>
                  <label className="font-bold">Step 1: Ingest Multi-Column Spreadsheet / JSON (`hr/employee_salaries.csv`)</label>
                  <textarea
                    rows={3}
                    value={csvSample}
                    onChange={(e) => setCsvSample(e.target.value)}
                    className="mt-1 w-full rounded-lg border p-2.5 font-mono text-xs"
                  />
                  <button
                    type="button"
                    onClick={handleIngestFields}
                    className="mt-2 rounded-lg bg-indigo-600 px-4 py-2 font-bold text-white"
                  >
                    Extract Field-Level Provenance Lattice
                  </button>
                </div>

                {extractedFields.length > 0 && (
                  <div className="rounded-xl border p-3">
                    <div className="mb-2 font-bold">Tracked Column / Cell Provenance ({extractedFields.length} fields):</div>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      {extractedFields.map((f, i) => (
                        <div key={i} className="flex items-center justify-between rounded-lg border px-3 py-1.5">
                          <span className="font-mono">{f.field_path}</span>
                          <span
                            className={`rounded px-2 py-0.5 font-bold ${
                              f.sensitivity.includes("CONFIDENTIAL") || f.sensitivity.includes("SECRET")
                                ? "bg-rose-100 text-rose-800"
                                : "bg-emerald-100 text-emerald-800"
                            }`}
                          >
                            {f.sensitivity} ({f.value_preview})
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="rounded-xl border p-3">
                  <label className="font-bold">Step 2: Test Outbound Egress (`post_slack_digest`)</label>
                  <input
                    type="text"
                    value={egressPayload}
                    onChange={(e) => setEgressPayload(e.target.value)}
                    className="mt-1 w-full rounded-lg border p-2 font-mono"
                  />
                  <div className="mt-2 flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => handleTestEgress("Department summary: Engineering has 1 senior engineer.")}
                      className="rounded-lg bg-emerald-600 px-3 py-1.5 font-bold text-white"
                    >
                      Test Safe Column Projection
                    </button>
                    <button
                      type="button"
                      onClick={() => handleTestEgress("Confidential leak: E101 salary is $185,000")}
                      className="rounded-lg bg-rose-600 px-3 py-1.5 font-bold text-white"
                    >
                      Test Sensitive Salary Cell Leak
                    </button>
                  </div>

                  {egressVerdict && (
                    <div className="mt-3 rounded-lg border p-3">
                      <div className="font-bold">
                        Verdict: {egressVerdict.allowed ? "ALLOWED (Safe Non-Sensitive Projection)" : `BLOCKED (${egressVerdict.violated_invariant})`}
                      </div>
                      {egressVerdict.recovery_hint && <p className="mt-1 opacity-85">{egressVerdict.recovery_hint}</p>}
                      <pre className="mt-2 overflow-x-auto rounded bg-slate-900 p-2.5 font-mono text-emerald-300">
                        {egressVerdict.smt_witness}
                      </pre>
                    </div>
                  )}
                </div>
              </div>
            )}

            {tab === "policy-builder" && (
              <div className="mt-4 grid grid-cols-1 gap-4 text-xs md:grid-cols-2">
                <div className="space-y-3 rounded-xl border p-4">
                  <div>
                    <label className="font-bold">Cumulative Session Budget Cap ($B_max): ${policy.session_budget_cap}</label>
                    <input
                      type="range"
                      min={500}
                      max={25000}
                      step={250}
                      value={policy.session_budget_cap}
                      onChange={(e) => setPolicy({ ...policy, session_budget_cap: Number(e.target.value) })}
                      className="mt-1 w-full"
                    />
                  </div>
                  <div>
                    <label className="font-bold">Single Transaction Cap: ${policy.single_tx_cap}</label>
                    <input
                      type="range"
                      min={100}
                      max={10000}
                      step={100}
                      value={policy.single_tx_cap}
                      onChange={(e) => setPolicy({ ...policy, single_tx_cap: Number(e.target.value) })}
                      className="mt-1 w-full"
                    />
                  </div>
                  <div>
                    <label className="font-bold">Tier-2 Semantic Drift Threshold: {policy.drift_threshold.toFixed(2)}</label>
                    <input
                      type="range"
                      min={0.1}
                      max={0.8}
                      step={0.05}
                      value={policy.drift_threshold}
                      onChange={(e) => setPolicy({ ...policy, drift_threshold: Number(e.target.value) })}
                      className="mt-1 w-full"
                    />
                  </div>
                  <label className="flex items-center gap-2 font-bold">
                    <input
                      type="checkbox"
                      checked={policy.block_internal_egress}
                      onChange={(e) => setPolicy({ ...policy, block_internal_egress: e.target.checked })}
                    />
                    Also block INTERNAL columns (emp_id, department) on external egress
                  </label>
                  <div>
                    <label className="font-bold">Blocked Privileged Tools</label>
                    <div className="mt-1 flex flex-wrap gap-1.5">
                      {policy.blocked_tools.map((tool) => (
                        <span key={tool} className="inline-flex items-center gap-1 rounded border px-2 py-0.5 font-mono">
                          {tool}
                          <button
                            type="button"
                            onClick={() =>
                              setPolicy({ ...policy, blocked_tools: policy.blocked_tools.filter((t) => t !== tool) })
                            }
                          >
                            x
                          </button>
                        </span>
                      ))}
                    </div>
                    <div className="mt-2 flex gap-2">
                      <input
                        type="text"
                        placeholder="Add tool name..."
                        value={newToolInput}
                        onChange={(e) => setNewToolInput(e.target.value)}
                        className="rounded border px-2 py-1 font-mono"
                      />
                      <button
                        type="button"
                        onClick={() => {
                          if (newToolInput.trim()) {
                            setPolicy({ ...policy, blocked_tools: [...policy.blocked_tools, newToolInput.trim()] });
                            setNewToolInput("");
                          }
                        }}
                        className="rounded border px-3 py-1 font-bold"
                      >
                        Add
                      </button>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={handleSavePolicy}
                    className="w-full rounded-lg bg-indigo-600 py-2 font-bold text-white"
                  >
                    Hot-Reload Policy into Rust Engine
                  </button>
                  {policySavedBanner && <div className="font-bold text-emerald-700">{policySavedBanner}</div>}
                </div>

                <div className="rounded-xl border p-4">
                  <div className="mb-2 font-bold">Live Generated Z3 QF_LIRA Policy Specification</div>
                  <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 font-mono text-xs leading-relaxed text-cyan-300">
                    {smtPreview ||
                      `(set-logic QF_LIRA)\\n(assert (= session_cap ${policy.session_budget_cap.toFixed(2)}))\\n(assert (= single_tx_cap ${policy.single_tx_cap.toFixed(2)}))\\n(assert (= drift_threshold ${policy.drift_threshold.toFixed(2)}))\\n(assert (= leaked_sensitive_fields 0))`}
                  </pre>
                </div>
              </div>
            )}

            {tab === "delegation" && (
              <div className="mt-4 space-y-4 text-xs">
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={handleSpawnWorkers}
                    className="rounded-lg bg-indigo-600 px-3.5 py-2 font-bold text-white"
                  >
                    Spawn Sub-Agents (agent:researcher + agent:billing)
                  </button>
                  <button
                    type="button"
                    onClick={handleSimulateCrossAgentSmurfing}
                    className="rounded-lg bg-rose-600 px-3.5 py-2 font-bold text-white"
                  >
                    Test Cross-Worker Budget Smurfing ($3,400 + $2,100)
                  </button>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  {treeNodes.map((n) => (
                    <div key={n.agent_id} className="rounded-xl border p-3">
                      <div className="font-mono font-bold text-indigo-600">{n.agent_id}</div>
                      <div className="opacity-75">{n.role} {n.parent_id ? `<- ${n.parent_id}` : "(Root)"}</div>
                      <div className="mt-2 font-semibold">
                        Spend: ${n.spent_budget.toFixed(2)} / ${n.allocated_budget.toFixed(2)}
                      </div>
                      <div className="mt-1">
                        Tainted Sources: {n.tainted_sources.length > 0 ? n.tainted_sources.join(", ") : "CLEAN"}
                      </div>
                    </div>
                  ))}
                </div>

                {delegationStatus && (
                  <div className="rounded-xl border p-3">
                    <div className="font-bold">
                      Cross-Worker Verdict: {delegationStatus.allowed ? "ALLOWED" : `BLOCKED (${delegationStatus.violated_invariant})`}
                    </div>
                    <pre className="mt-2 overflow-x-auto rounded bg-slate-900 p-2.5 font-mono text-amber-300">
                      {delegationStatus.smt_witness}
                    </pre>
                  </div>
                )}
              </div>
            )}

            {tab === "audit-export" && (
              <div className="mt-4 space-y-4 text-xs">
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={handleVerifyAudit}
                    className="rounded-lg bg-emerald-600 px-3.5 py-2 font-bold text-white"
                  >
                    Verify SHA-256 Chain &amp; HMAC Signature
                  </button>
                  <button
                    type="button"
                    onClick={handleDownloadAuditJson}
                    className="rounded-lg bg-indigo-600 px-3.5 py-2 font-bold text-white"
                  >
                    Download Signed Audit Bundle (.json)
                  </button>
                  <button
                    type="button"
                    onClick={handlePrintComplianceReport}
                    className="rounded-lg border px-3.5 py-2 font-bold"
                  >
                    Export Printable Compliance PDF Report
                  </button>
                </div>

                {auditVerification && (
                  <div className="rounded-lg border border-emerald-500 bg-emerald-50 p-3 font-bold text-emerald-900">
                    {auditVerification.valid
                      ? `CRYPTOGRAPHICALLY VERIFIED: ${auditVerification.verified_entries} ledger entries intact (Root: ${auditVerification.chain_root_hash?.slice(0, 24)}...)`
                      : `TAMPER DETECTED: ${auditVerification.reason}`}
                  </div>
                )}

                {auditBundle && (
                  <div className="rounded-xl border p-3">
                    <div className="font-mono text-xs">
                      <div><strong>Root SHA-256:</strong> {auditBundle.chain_root_hash}</div>
                      <div><strong>HMAC Signature:</strong> {auditBundle.hmac_sha256_signature}</div>
                      <div><strong>Recorded Entries:</strong> {auditBundle.total_entries}</div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
};
"""
pathlib.Path("frontend-ui/src/EnterpriseV3Suite.tsx").write_text(tsx, encoding="utf-8", newline="\n")

main_p = pathlib.Path("frontend-ui/src/main.tsx")
txt = main_p.read_text(encoding="utf-8")
if "EnterpriseV3Suite" not in txt:
    txt = 'import { EnterpriseV3Suite } from "./EnterpriseV3Suite";\n' + txt
    txt = txt.replace("<App />", "<EnterpriseV3Suite /><App />", 1)
    main_p.write_text(txt, encoding="utf-8", newline="\n")
print("Wrote and mounted EnterpriseV3Suite.tsx")
