# Baut die Windows-Version (Ordner mit Gehaeuse-Generator.exe) und packt sie als ZIP.
# Aufruf im Projektordner:  powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

uv sync --python 3.12
uv run pyinstaller --noconfirm --clean --onedir --name "Gehaeuse-Generator" `
    --icon NONE `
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

Compress-Archive -Path "dist\Gehaeuse-Generator" -DestinationPath "dist\Gehaeuse-Generator-Windows.zip" -Force
Write-Host "Fertig: dist\Gehaeuse-Generator\Gehaeuse-Generator.exe und dist\Gehaeuse-Generator-Windows.zip"
