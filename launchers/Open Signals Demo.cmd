@echo off
setlocal
pushd "%~dp0.." || exit /b 1
set "METROPOLARIS=%CD%"
set "HOUDINI_PATH=%CD%;%HOUDINI_PATH%;&"
set "APP=%ProgramFiles%\Side Effects Software\Houdini 22.0.368\bin\houdini.exe"
if not exist "%APP%" set "APP=%HFS%\bin\houdini.exe"
if not exist "%APP%" (
    echo Run this launcher from a Houdini 22 command prompt.
    pause
    exit /b 1
)
start "" "%APP%" "%CD%\h22\Traffic_Crowds\metropolaris_signals_v002.hip"
popd
