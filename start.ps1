param([switch]$RepairDemo)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = '1'
$port = 5000
$page = '/lab'
$extraArguments = @()
if ($RepairDemo) {
    $port = 5826
    $page = '/lab/repair?run=1'
    $extraArguments = @('--repair-demo')
}
try {
    $existing = Invoke-RestMethod -Uri "http://127.0.0.1:$port/health" -TimeoutSec 1 -ErrorAction Stop
    $sameMode = ($RepairDemo -and $existing.repair_demo) -or (-not $RepairDemo -and -not $existing.demo)
    if ($existing.service -eq "wfla-scheduler" -and $existing.version -eq "0.4.0" -and $sameMode) {
        Start-Process "http://127.0.0.1:$port$page"
        exit 0
    }
} catch {
    # No running copy detected. Start the server below.
}
$taskPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $taskPython)) {
    $launcher = Get-Command python -ErrorAction SilentlyContinue
    if (-not $launcher) { throw 'Install Python 3.11-3.13 and enable Add Python to PATH, then run again.' }
    & $launcher.Source -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Python environment.' }
}
$packages = @'
import importlib.metadata as md
from pathlib import Path
reqs = [s.split('==') for s in Path('requirements.txt').read_text().splitlines() if s.strip()]
try:
    ok = all(md.version(name) == version for name, version in reqs)
except md.PackageNotFoundError:
    ok = False
raise SystemExit(0 if ok else 1)
'@
& $taskPython -X utf8 -c $packages
if ($LASTEXITCODE -ne 0) {
    & $taskPython -X utf8 -m pip install --disable-pip-version-check --progress-bar off -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed. Check internet access and try again.' }
}
& $taskPython -X utf8 run.py --open --port $port @extraArguments
