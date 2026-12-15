$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$candidateEnvironments = @(
    (Join-Path $projectRoot ".venv\Scripts\python.exe"),
    (Join-Path (Split-Path -Parent $projectRoot) ".venv\Scripts\python.exe")
)

$python = $candidateEnvironments | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $python) {
    Write-Error "Virtual environment not found. Create one with: py -m venv .venv"
    exit 1
}

Set-Location $projectRoot
& $python -m backend.app
