@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "UCPY=.venv\Scripts\python.exe"
if not exist "%UCPY%" (
    python -m venv .venv
    if errorlevel 1 goto failed
)
"%UCPY%" -c "from importlib.metadata import version; from pathlib import Path; raise SystemExit(any(version(n)!=v for n,v in (line.split('==') for line in Path('requirements.txt').read_text().splitlines() if line)))"
if errorlevel 1 (
    "%UCPY%" -m pip install --disable-pip-version-check -r requirements.txt
    if errorlevel 1 goto failed
)
"%UCPY%" -m university.web --open
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check Python 3.11-3.13, package installation, and local port 5058.
pause
exit /b 1
