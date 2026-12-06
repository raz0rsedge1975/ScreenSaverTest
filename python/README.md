# Particle Saver (Python port)

Python/pygame port of the JavaFX "PhysX" particle screen saver in `src/`. Same physics, same controls,
no JavaFX: it opens fullscreen on the monitor the mouse is on, in that monitor's real resolution.

## Run from source

```sh
pip install -r requirements.txt
python particle_saver.py
```

| Input | What it does |
| --- | --- |
| right click | adds 1000 particles at the mouse (up to 40000) |
| left drag | moves the attractor |
| left click | the attractor jumps to a random spot every 5 seconds |
| ESC / Q | quit |

## Build a standalone program (PyInstaller)

- Windows: double-click `build.bat` → `dist\ParticleSaver.exe` and `dist\ParticleSaver.scr`
- Linux / WSL: `./build.sh` → `dist/ParticleSaver`

PyInstaller builds for the system it runs on: build on Windows for the `.exe`.

## As a Windows screen saver

Right-click `ParticleSaver.scr` → **Install**, or copy it to `C:\Windows\System32` and pick it in the screen saver
settings. Windows starts it with `/s`: particles start on their own, and a key, a click or moving the mouse ends it.
`/c` (settings) and `/p` (preview) exit at once.
