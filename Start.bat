@echo off
chcp 65001 >nul
title Gehaeuse-Generator
cd /d "%~dp0"

rem Die Python-Umgebung liegt ausserhalb von OneDrive, damit OneDrive nicht tausende Dateien synchronisiert.
set "UV_PROJECT_ENVIRONMENT=%LOCALAPPDATA%\GehaeuseGenerator\venv"

where uv >nul 2>nul
if errorlevel 1 (
    if exist "%USERPROFILE%\.local\bin\uv.exe" (
        set "PATH=%USERPROFILE%\.local\bin;%PATH%"
    ) else (
        echo uv wird installiert. Das passiert nur beim ersten Start ...
        powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
        set "PATH=%USERPROFILE%\.local\bin;%PATH%"
    )
)

echo Gehaeuse-Generator startet. Beim ersten Start werden Python und alle Pakete geladen (einige Minuten).
echo Der Browser oeffnet sich automatisch. Zum Beenden dieses Fenster schliessen.
uv run --python 3.12 enclosure-generator
if errorlevel 1 (
    echo.
    echo Es ist ein Fehler aufgetreten. Bitte den Text oben kopieren und melden.
    pause
)
