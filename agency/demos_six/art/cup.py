"""Cafe: an empty cup on a tiled counter, straight from above. The page pours the coffee in itself (the hole is where the canvas goes)."""
import json, math
from bl import *

out = outdir()
S = 500 if fast() else 1600
reset(S, S, 40 if fast() else 128, transparent=False)
bpy.context.scene.view_settings.view_transform = "Standard"
bpy.context.scene.view_settings.exposure = -.35
world((.9, .95, 1), .55)
glaze = mat("glaze", "#e9432f", .12, 0, coat=1)
inside = mat("inside", "#fff6f1", .15, 0, coat=1)
saucer = mat("saucer", "#f7d3dc", .16, 0, coat=1)
tile = mat("tile", "#2f56d9", .14, 0, coat=1)
tile2 = mat("tile2", "#3a63e6", .14, 0, coat=1)
grout = mat("grout", "#dfe6fb", .9)
steel = mat("steel", "#d7dce0", .16, 1)
box("grout", (30, 30, .1), (0, 0, -.12), grout, 0)
k = 1.62
import random
rnd = random.Random(2)
for i in range(-5, 6):
    for j in range(-5, 6):
        box("t", (k - .07, k - .07, .16), ((i + .5) * k, (j + .5) * k, -.08), rnd.choice((tile, tile, tile2)), .045, (rnd.uniform(-.006, .006), rnd.uniform(-.006, .006), 0))
lathe("saucer", [(0, .06), (.95, .06), (1.0, .1), (1.7, .16), (2.32, .42), (2.36, .42), (2.38, .38), (1.75, .06), (1.1, .0), (0, .0)], saucer, 160)
prof_o = [(0, .12), (.72, .12), (.76, .2), (.98, .46), (1.28, .95), (1.42, 1.5), (1.45, 1.72)]
prof_i = [(1.41, 1.76), (1.36, 1.72), (1.32, 1.5), (1.2, 1.0), (.9, .52), (.6, .34), (0, .32)]
lathe("cup_o", prof_o + [(1.43, 1.76)], glaze, 200, caps=False)
lathe("cup_i", [(1.43, 1.76)] + prof_i, inside, 200, caps=False)
# handle: a tube along a loop
v, f, n, m = [], [], 40, 20
for i in range(n + 1):
    a = -math.pi * .5 + math.pi * i / n
    c = Vector((1.3 + .72 * math.cos(a), 0, 1.0 + .46 * math.sin(a)))
    nn = Vector((math.cos(a), 0, math.sin(a) * .8)).normalized()
    for j in range(m):
        b = 2 * math.pi * j / m
        v.append(c + nn * .1 * math.cos(b) + Vector((0, .17 * math.sin(b), 0)))
for i in range(n):
    for j in range(m):
        f.append((i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j))
h = mesh("handle", v, f, glaze, sub=1)
h.rotation_euler = (0, 0, math.radians(-32))
# a spoon resting on the saucer
sp = []
def tube(path, w, t):
    v, f = [], []
    for (x, y, z), ww in zip(path, w):
        for j in range(16):
            b = 2 * math.pi * j / 16
            v.append((x, y + ww * math.cos(b), z + t * math.sin(b)))
    for i in range(len(path) - 1):
        for j in range(16):
            f.append((i * 16 + j, i * 16 + (j + 1) % 16, (i + 1) * 16 + (j + 1) % 16, (i + 1) * 16 + j))
    return mesh("spoon", v, f, steel, sub=2)
N = 34
path = [(-1.5 + 3.4 * i / N, 0, .5 + .12 * math.sin(i / N * math.pi)) for i in range(N + 1)]
wid = [(.02 + .27 * math.sin(min(1, (i + .3) / 10) * math.pi) ** .62 if i < 9 else .055 + .05 * (i / N) ** 3) for i in range(N + 1)]
s = tube(path, wid, .035)
s.rotation_euler, s.location = (0, 0, math.radians(58)), (-1.72, .25, .06)
recalc()
for y in (0,):
    camera((0, 0, 24), (0, .0001, 0), lens=104)
area((-7, 6, 9), (0, 0, .5), 1.6, 1500, (1, .97, .93))
area((8, 3, 7), (0, 0, .5), 5, 200, (.85, .92, 1))
render(f"{out}/cup.png")
a, b = project((0, 0, 1.42)), project((1.29, 0, 1.42))
json.dump({"cx": a[0], "cy": a[1], "r": round(b[0] - a[0], 4)}, open(f"{out}/cup.json", "w"))
