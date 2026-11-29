# Baut die Windows-Version als eine einzelne Datei: dist\Gehaeuse-Generator.exe
# Aufruf im Projektordner:  powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

uv sync --python 3.12
uv run pyinstaller --noconfirm --clean --onefile --name "Gehaeuse-Generator" `
    --collect-all nicegui `
    --collect-all build123d `
    --collect-all OCP `
    --collect-all trimesh `
    --collect-all lib3mf `
    --collect-all ocp_gordon `
    --collect-all ocpsvg `
    --collect-data enclosure_gen `
    --exclude-module vtkmodules --exclude-module vtk `
    --exclude-module matplotlib --exclude-module tkinter `
    --distpath dist --workpath build `
    packaging\gehaeuse_generator.py

Write-Host "Fertig: dist\Gehaeuse-Generator.exe"
