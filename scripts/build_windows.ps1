# Build nuv.exe for Windows using PyInstaller
# Run from the repo root: .\scripts\build_windows.ps1

$ErrorActionPreference = "Stop"

Write-Host "Building nuv.exe..."

if (-not (Get-Command pyinstaller -ErrorAction SilentlyContinue)) {
    Write-Host "Installing PyInstaller..."
    pip install pyinstaller
}

pyinstaller --onefile --name nuv src\nuv\__main__.py

Write-Host "Done. Binary: dist\nuv.exe"
