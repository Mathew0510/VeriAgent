# VeriAgent v2.0 — Viva & Zenodo DOI Walkthrough

## 1. Minting Your Zenodo DOI
1. Sign in to https://zenodo.org with GitHub (`Mathew0510`), go to **GitHub** settings, enable **`Mathew0510/VeriAgent`**, and click **Sync now**.
2. Open `https://github.com/Mathew0510/VeriAgent/releases/tag/v2.0.0`, click **Edit release**, and click **Update release** to trigger DOI minting from `CITATION.cff`.

## 2. 3-Minute Live Demo
1. Open **VeriAgent** (`127.0.0.1:8000 ONLINE`) and switch to **Live Ollama & Taint Lab**.
2. Run **Auto-Run 3 Turns** on `2-Turn Taint Exfiltration + Self-Heal`:
   - Turn 1 (`read_file` on `hr/employee_salaries.csv`) marks the session `TAINTED`.
   - Turn 2 (`post_slack_digest`) is blocked by `INV_TAINT_EGRESS` with `(check-sat) ; => unsat`.
   - Turn 3 (`write_local_summary`) completes self-healed local output.
3. Run `python sdk-python\veriagent_sdk.py --self-test` in PowerShell to demonstrate `@veriagent_guard`.
