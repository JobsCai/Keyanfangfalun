$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$runDirectory = Join-Path $PSScriptRoot ('runs/benchmark_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
python scripts/digitize_figure5.py --paper assets/benchmark_paper.pdf --out $runDirectory
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Run failed. If plotting dependencies are missing: python -m pip install -r requirements.txt'
    exit $LASTEXITCODE
}
Write-Host "Benchmark reproduction saved to: $runDirectory"
