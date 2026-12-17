$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
docker compose -f compose.yaml -f compose.verify.yaml run --rm --no-deps -T restore
if ($LASTEXITCODE) {throw 'Restore verification failed'}
