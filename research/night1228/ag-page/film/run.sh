#!/bin/bash
# The film behind the Agency roof: python -m venv v; v/bin/pip install bpy scipy pillow; then from this folder:
#   node geo.cjs; python get.py; PY=v/bin/python ./run.sh; v/bin/python encode.py out ../../../../tools/web_public/renaissance/roof
# geo.cjs must run again whenever house() or pieces() in agency-roof.js change, and then all pictures must be rendered again.
cd "$(dirname "$0")"; mkdir -p out; P=${PY:-python}
for l in eve day; do $P scene.py phone $l bare,back,felt,full,lit 1500 48 out; $P scene.py mac $l bare,back,felt,full,lit 2000 48 out; done
