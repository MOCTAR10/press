# Open Press Lego v6.9 in FreeCAD GUI (builds model via Python script).
# Usage:
#   .\scripts\open_press_gui.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$freecad = $env:FREECAD_EXE
if (-not $freecad) { $freecad = "C:\Program Files\FreeCAD 26.3\bin\freecad.exe" }
$launcher = Join-Path $root "scripts\open_press_gui.py"

if (-not (Test-Path $freecad)) {
    throw "FreeCAD GUI executable not found: $freecad. Set FREECAD_EXE or install FreeCAD."
}

$env:PRESS_PROJECT_ROOT = $root
$env:PRESS_STEP_OUT = Join-Path $root "exports\Press_Lego_Complete_v6_9.step"
$env:PRESS_SAVE_FCSTD = "1"
$env:PRESS_ANIMATE = "1"

Write-Host "Opening FreeCAD GUI and building Press Lego v6.9..."
Write-Host "  FreeCAD:  $freecad"
Write-Host "  Launcher: $launcher"
Start-Process -FilePath $freecad -ArgumentList @($launcher)
Write-Host "FreeCAD launched."
