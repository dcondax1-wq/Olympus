# looks-a: for the lead

1. `tools/hubs/wall_build.py` line 89: rename "Expiry tower" to "Expiry record" (the picture is a vinyl record now; the page, its title and the
   Round numbers link already say so), then `python -X utf8 tools/hubs/wall_build.py --sync` for the small poster copies and wall.json.
2. New shared helper of this lane: `renaissance/hubs/look_kit.js?v=2` (poster offset, turned steel, shadowed key light, material hook, rounded box).

## Posters in the shared frame (second pass)
`node tools/hubs/posters_live.mjs engine,magnets` cuts a hub's still picture from the live phone page (same scale, same place, only drawn wider), so the shared frame's fade from the still to the 3D view does not jump. It works for any hub that gives `frame` to hubs.js. Then `python -X utf8 tools/hubs/wall_build.py --sync` for the small copies.
