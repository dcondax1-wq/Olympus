#!/bin/bash
# Rebuild ../figure.js from the open sources (needs python with numpy scipy trimesh embreex, node, about 100 MB in WORK). Not needed to view the page.
set -e; HERE=$(cd "$(dirname "$0")" && pwd); WORK=${1:?work folder}; PY=${PY:-python3}; mkdir -p "$WORK/w" "$WORK/anny" "$WORK/med" "$WORK/nt"; cd "$WORK"
[ -d anny/anny ] || { pip download -q --no-deps anny==0.6.2 -d . && unzip -q -o anny-*.whl -d anny; }
[ -d med/package ] || { npm pack --silent abussola-med-models@1.2.0 && tar xzf abussola-med-models-1.2.0.tgz -C med; }
cd nt; [ -d node_modules ] || { npm init -y >/dev/null; npm i --silent @gltf-transform/core @gltf-transform/extensions meshoptimizer; }; cp "$HERE/anatomy.mjs" .; node anatomy.mjs ../med/package ../w; cd ..
$PY "$HERE/body.py" anny/anny/data/mpfb2 w; $PY "$HERE/brain.py" w med/package; $PY "$HERE/nerves.py" w 17000; $PY "$HERE/pack.py" w "$HERE/../figure.js"
