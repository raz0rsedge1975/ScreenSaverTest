#!/bin/sh
# Builds dist/ParticleSaver (standalone Linux binary, no Python needed to run it).
# The build tools go into a private .venv-build next to this file (Debian refuses a global pip install).
# Needs python3-venv: sudo apt install python3-venv
set -e
cd "$(dirname "$0")"

[ -x .venv-build/bin/python ] || python3 -m venv .venv-build
.venv-build/bin/python -m pip install --upgrade pip pygame numpy pyinstaller
.venv-build/bin/python -m PyInstaller --noconfirm --clean --onefile --windowed --name ParticleSaver particle_saver.py

echo
echo "Done: dist/ParticleSaver"
