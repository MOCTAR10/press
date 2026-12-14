# Headless build: generate STEP (+FCStd) into ./exports using FreeCADCmd.
# Usage:
#   .\scripts\build_press.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

$env:PRESS_PROJECT_ROOT = $root
$env:PRESS_STEP_OUT = Join-Path $root "exports\Press_Lego_Complete_v6_9.step"
$env:PRESS_SAVE_FCSTD = "1"
$env:PRESS_ANIMATE = "0"
if (-not $env:FREECADCMD) { $env:FREECADCMD = "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" }

& $python (Join-Path $root "scripts\build_press.py")
exit $LASTEXITCODE
