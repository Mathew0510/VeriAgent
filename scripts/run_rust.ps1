Write-Host "Starting VeriAgent v2.0 Rust Axum Core on http://localhost:8000 ..." -ForegroundColor Cyan
Set-Location "$PSScriptRoot\..\backend-rust"
cargo run --release
