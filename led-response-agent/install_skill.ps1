$ErrorActionPreference = 'Stop'
$skillBase = if ($env:CODEX_HOME) { Join-Path $env:CODEX_HOME 'skills' } else { Join-Path $env:USERPROFILE '.codex/skills' }
$destination = Join-Path $skillBase 'led-response-agent'
if (Test-Path -LiteralPath $destination) { throw 'Skill already exists. No files were overwritten.' }
New-Item -ItemType Directory -Force -Path $skillBase | Out-Null
Copy-Item -LiteralPath $PSScriptRoot -Destination $destination -Recurse
Write-Host "Installed: $destination"
Write-Host 'Open a new Codex chat to use $led-response-agent.'
