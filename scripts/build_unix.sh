#!/usr/bin/env bash
# Build nuv binary for Unix using PyInstaller
# Run from the repo root: ./scripts/build_unix.sh
set -e

echo "Building nuv binary..."

if ! command -v pyinstaller &>/dev/null; then
    echo "Installing PyInstaller..."
    pip install pyinstaller
fi

pyinstaller --onefile --name nuv src/nuv/__main__.py

echo "Done. Binary: dist/nuv"
