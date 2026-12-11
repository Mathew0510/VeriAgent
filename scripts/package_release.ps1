$ErrorActionPreference = "Stop"
$releaseDir = "D:\VeriAgent_v2\release-artifacts\v2.0.0"
New-Item -ItemType Directory -Force -Path $releaseDir | Out-Null

Copy-Item "D:\cargo-target\release\bundle\nsis\VeriAgent_2.0.0_x64-setup.exe" -Destination $releaseDir -Force
Copy-Item "D:\cargo-target\release\bundle\msi\VeriAgent_2.0.0_x64_en-US.msi" -Destination $releaseDir -Force
Copy-Item "D:\VeriAgent_v2\RELEASE_NOTES_v2.0.0.md" -Destination $releaseDir -Force
Copy-Item "D:\VeriAgent_v2\benchmarks\results\ablation_metrics.csv" -Destination $releaseDir -Force
Copy-Item "D:\VeriAgent_v2\benchmarks\results\ablation_table.tex" -Destination $releaseDir -Force

$sums = Get-ChildItem $releaseDir -File | Where-Object { $_.Name -ne "SHA256SUMS.txt" } | ForEach-Object {
    "$((Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower())  $($_.Name)"
}
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $releaseDir "SHA256SUMS.txt"), ($sums -join "`n") + "`n", $utf8NoBom)

Get-ChildItem $releaseDir | Select-Object Name, Length
Get-Content (Join-Path $releaseDir "SHA256SUMS.txt")
