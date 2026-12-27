#!/bin/bash
# one time: Blender 5.2 as a Python module (Cycles path tracer, CPU, free). About 2 minutes.
set -e
python3.13 -m venv "${1:-$HOME/bl}" && "${1:-$HOME/bl}/bin/pip" -q install bpy==5.2.6 numpy pillow scipy
"${1:-$HOME/bl}/bin/python" -c "import bpy; print('Blender', bpy.app.version_string, 'ready')"
which ffmpeg g++ ispc || true
