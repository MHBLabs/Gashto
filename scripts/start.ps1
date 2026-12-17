$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
if (!(Test-Path .env) -or !(Select-String -Quiet -Path .env -Pattern '^DB_APP_KEY=.+')) {
    if (!(Test-Path .env)) {New-Item .env -ItemType File | Out-Null}
    docker run --rm --network none -v "${PWD}/scripts/docker_env.py:/project/scripts/docker_env.py:ro" -v "${PWD}/.env:/project/.env" python:3.13-slim /project/scripts/docker_env.py
    if ($LASTEXITCODE) { throw 'Credential generation failed' }
}
docker compose up -d --build --wait --wait-timeout 240
if ($LASTEXITCODE) { throw 'Check docker compose ps and service logs' }
Write-Host 'http://127.0.0.1:8088/'
