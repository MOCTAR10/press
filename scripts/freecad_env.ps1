# Configure FreeCAD 26.3 paths for this PowerShell session.
# Usage:
#   . .\scripts\freecad_env.ps1

$env:FREECAD_ROOT = "C:\Program Files\FreeCAD 26.3"
$env:FREECAD_BIN  = "$env:FREECAD_ROOT\bin"
$env:FREECAD_LIB  = "$env:FREECAD_ROOT\lib"

# For `import FreeCAD` from Python scripts
$env:PYTHONPATH = "$env:FREECAD_BIN;$env:FREECAD_LIB;$env:PYTHONPATH"

# For CLI convenience (FreeCADCmd.exe, freecad.exe, python.exe)
if ($env:Path -notlike "*$env:FREECAD_BIN*") {
    $env:Path = "$env:FREECAD_BIN;$env:Path"
}

Write-Host "FreeCAD environment configured:" -ForegroundColor Green
Write-Host "  FREECAD_ROOT = $env:FREECAD_ROOT"
Write-Host "  FREECAD_BIN  = $env:FREECAD_BIN"
Write-Host "  FreeCADCmd   = $env:FREECAD_BIN\FreeCADCmd.exe"
Write-Host ""
Write-Host "Test API:  .\.venv\Scripts\python -c `"from cad.freecad_bootstrap import configure, info; print(info())`""
Write-Host "Test headless: & `"$env:FREECAD_BIN\FreeCADCmd.exe`" --version"
