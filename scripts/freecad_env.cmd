@echo off
REM Configure FreeCAD 26.3 paths for this cmd session.
set "FREECAD_ROOT=C:\Program Files\FreeCAD 26.3"
set "FREECAD_BIN=%FREECAD_ROOT%\bin"
set "FREECAD_LIB=%FREECAD_ROOT%\lib"
set "PYTHONPATH=%FREECAD_BIN%;%FREECAD_LIB%;%PYTHONPATH%"
set "PATH=%FREECAD_BIN%;%PATH%"
echo FreeCAD environment configured.
echo   FREECAD_ROOT=%FREECAD_ROOT%
echo   FREECAD_BIN=%FREECAD_BIN%
