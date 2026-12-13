# VeriAgent — 2027 Conference & Workshop Submission Kit

## Target Venues
1. **ACM Workshop on Artificial Intelligence and Security (AISEC 2027)** — Short/Systems Track
2. **IEEE Symposium on Security & Privacy (S&P 2027) Workshops** — Agentic AI Safety & Verification

## Submission Artifacts Ready in Repo
- **Camera-Ready Manuscript:** `paper/veriagent_ieee_manuscript.pdf` (`IEEEtran` 2-column format)
- **Open-Source Repository:** https://github.com/Mathew0510/VeriAgent (MIT License)
- **Permanent Archival DOI:** https://doi.org/10.5281/zenodo.25152651
- **Reproducibility Harness:** `benchmarks/run_ablation.py` ($N=480$ runs) & `benchmarks/run_live_llm_eval.py` (`llama3.2:latest`)

## Artifact Availability Statement (Paste into Submission Form)
All source code (Rust Axum proxy, Z3 QF_LIRA verifier, Tauri v2 UI, and Python `@veriagent_guard` SDK), deterministic benchmark generators, and raw evaluation CSVs are publicly archived under the MIT License at https://github.com/Mathew0510/VeriAgent (DOI: 10.5281/zenodo.25152651).