#!/bin/bash
# one time, about 2 minutes: Blender 5.2 as a Python module (free, CPU) in ~/bl
set -e
[ -x "$HOME/bl/bin/python" ] || python3.13 -m venv "$HOME/bl"
"$HOME/bl/bin/python" -c "import bpy, OpenEXR, scipy, PIL" 2>/dev/null || "$HOME/bl/bin/pip" -q install bpy==5.2.6 numpy pillow scipy OpenEXR
