Write-Host "Starting VeriAgent v2.0 Python Z3 Reference Engine on http://localhost:8000 ..." -ForegroundColor Cyan
Set-Location "$PSScriptRoot\..\python-engine"
if (-Not (Test-Path ".venv")) {
    python -m venv .venv
}
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
uvicorn veriagent.proxy.app:app --reload --port 8000
