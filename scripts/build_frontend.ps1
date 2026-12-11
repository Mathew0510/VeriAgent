Write-Host "Building React 19 + TypeScript + Tailwind v4 + React Flow UI..." -ForegroundColor Cyan
Set-Location "$PSScriptRoot\..\frontend-ui"
npm install
npm run build
Write-Host "Build complete! Output saved to frontend-ui\dist" -ForegroundColor Green
