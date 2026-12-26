"""Auto repair: one front brake, seven layers. The camera has no perspective, so the page can pull the parts apart by sliding flat pictures."""
import json, math, random
from bl import *

out = outdir()
S = 480 if fast() else 1000
reset(S, S, 32 if fast() else 110)
world((.62, .78, .85), .28)
bpy.context.scene.view_settings.look = "AgX - Medium High Contrast"
steel = mat("steel", "#9aa3a8", .28, 1)
iron = mat("iron", "#5c6468", .5, .85, noise=.12, scale=14)
face = mat("face", "#b9c0c4", .22, 1)
cast = mat("cast", "#3f474b", .55, .6, noise=.15, scale=20)
paint = mat("paint", "#0b8f57", .3, 0, coat=.8)
friction = mat("friction", "#6b5a53", .9, 0, noise=.35, scale=60)
alloy = mat("alloy", "#c9ced1", .24, .95, coat=.5)
rubber = mat("rubber", "#1a1c1e", .72)
dark = mat("dark", "#22282b", .5, .5)

parts = {}
def grp(name, objs):
    parts[name] = [o for o in objs if o]

def bolts(r, x, rad, h, n=5, m=steel, off=0):
    o = []
    for i in range(n):
        a = 2 * math.pi * i / n + off
        o.append(extrude("bolt", [(rad * math.cos(k * math.pi / 3), rad * math.sin(k * math.pi / 3)) for k in range(6)], h, m, at=(x, r * math.cos(a), r * math.sin(a)), bevel=rad * .15))
    return o

# hub: flange, spindle, studs, backing plate
hub = [lathe("hub", [(.0, -.5), (.42, -.5), (.42, -.18), (.62, -.12), (.62, .02), (.34, .05), (.34, .26), (.22, .3), (.0, .3)], cast, axis="x"),
       lathe("plate", [(.62, -.2), (1.28, -.24), (1.34, -.14), (1.3, -.14), (1.26, -.2), (.62, -.16)], dark, axis="x", closed=True)]
hub += [lathe("stud", [(0, 0), (.055, 0), (.055, .5), (.03, .54), (0, .54)], steel, 24, "x", (0, .48 * math.cos(a), .48 * math.sin(a))) for a in [2 * math.pi * i / 5 for i in range(5)]]
hub += bolts(.2, .31, .05, .05, 3)
grp("hub", hub)

# rotor: two friction rings, vanes between, a hat, drilled
R = 1.36
rot = [lathe("r1", [(.74, .1), (R, .1), (R, .22), (.74, .22)], face, 160, "x", closed=True), lathe("r2", [(.74, .3), (R, .3), (R, .42), (.74, .42)], face, 160, "x", closed=True),
       lathe("hat", [(.3, .62), (.6, .62), (.68, .56), (.7, .4), (.78, .38), (.78, .3), (.64, .3), (.62, .5), (.3, .54)], iron, 128, "x", closed=True)]
for r in rot[:2]:
    cs = []
    for i in range(12):
        for k, rr in enumerate((.88, 1.03, 1.18, 1.29)):
            a = 2 * math.pi * i / 12 + k * .11
            cs.append(((rr * math.cos(a), rr * math.sin(a)), .03))
    v, f = [], []
    for (y, z), q in cs:
        b0 = len(v)
        for x in (-1, 1):
            v += [(x, y + q * math.cos(t * math.pi / 6), z + q * math.sin(t * math.pi / 6)) for t in range(12)]
        f += [tuple(range(b0, b0 + 12))[::-1], tuple(range(b0 + 12, b0 + 24))] + [(b0 + t, b0 + (t + 1) % 12, b0 + 12 + (t + 1) % 12, b0 + 12 + t) for t in range(12)]
    c = mesh("holes", v, f, smooth=False)
    cut(r, c)
for i in range(40):
    a = 2 * math.pi * i / 40
    rot.append(box("vane", (.09, .5, .035), (.26, 1.04 * math.cos(a), 1.04 * math.sin(a)), iron, .004, (a, 0, 0)))
rot += bolts(.48, .63, .04, .02, 5, dark)
grp("rotor", rot)

def arc(r0, r1, a0, a1, n=22):
    a = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    return [(r1 * math.cos(t), r1 * math.sin(t)) for t in a] + [(r0 * math.cos(t), r0 * math.sin(t)) for t in reversed(a)]

A0, A1 = math.radians(112), math.radians(184)      # the caliper sits at the back of the disc, up and to the left
def pad(x, flip):
    return [extrude("back", arc(.8, 1.36, A0 + .1, A1 - .1), .07, dark, at=(x, 0, 0), bevel=.012), extrude("fric", arc(.84, 1.33, A0 + .14, A1 - .14), .13, friction, at=(x + (.1 if flip else -.1), 0, 0), bevel=.02)]
grp("pad1", pad(-.07, True))
grp("pad2", pad(.59, False))

# caliper: outer body with two pistons housings + bridge
cal = [extrude("body", arc(.78, 1.5, A0, A1), .3, paint, at=(.8, 0, 0), bevel=.07), extrude("bridge", arc(1.4, 1.62, A0 + .06, A1 - .06), 1.15, paint, at=(.38, 0, 0), bevel=.05)]
for a in (A0 + .4, A1 - .4):
    cal.append(lathe("pot", [(0, .93), (.17, .93), (.2, .98), (.2, 1.03), (.16, 1.07), (0, 1.07)], paint, 64, "x", (0, 1.13 * math.cos(a), 1.13 * math.sin(a))))
    cal.append(lathe("cap", [(0, 1.07), (.1, 1.07), (.1, 1.1), (0, 1.1)], steel, 6, "x", (0, 1.13 * math.cos(a), 1.13 * math.sin(a))))
grp("caliper", cal)

# wheel: rim barrel, lip, five split spokes, tyre
W = 1.98
wh = [lathe("rim", [(1.66, -.62), (W, -.66), (W, -.6), (1.74, -.54), (1.74, 1.0), (W, 1.06), (W, 1.14), (1.9, 1.15), (1.68, 1.02), (1.66, .9)], alloy, 160, "x", closed=True),
      lathe("centre", [(.17, .7), (.62, .7), (.62, .96), (.5, 1.02), (.17, 1.0)], alloy, 96, "x", closed=True), lathe("cap", [(0, .86), (.165, .86), (.165, 1.0), (.13, 1.03), (0, 1.03)], paint, 64, "x")]
for i in range(5):
    a = 2 * math.pi * i / 5 + math.pi / 2
    for d in (-1, 1):
        o = [( .46, d * .05), (.46, d * .24), (1.0, d * .30), (1.74, d * .46), (1.74, d * .25), (1.0, d * .13)]
        pts = [(r * math.cos(a) - t * math.sin(a), r * math.sin(a) + t * math.cos(a)) for r, t in o]
        s = extrude("spoke", pts if d > 0 else pts[::-1], .2, alloy, at=(.92, 0, 0), bevel=.035)
        wh.append(s)
wh += bolts(.36, 1.0, .06, .1, 5, dark, math.pi / 2 + math.pi / 5)
wh.append(lathe("tyre", [(1.9, -.62), (2.3, -.74), (2.52, -.62), (2.6, -.3), (2.6, .8), (2.52, 1.1), (2.3, 1.24), (1.92, 1.12)], rubber, 200, "x", closed=True))
for x in (-.12, .25, .62):
    g = lathe("groove", [(2.52, x - .035), (2.7, x - .035), (2.7, x + .035), (2.52, x + .035)], rubber, 200, "x", closed=True)
    cut(wh[-1], g)
wh_c = []
grp("wheel", wh)
recalc()

d = Vector((math.cos(math.radians(38)), -math.sin(math.radians(38)), .36)).normalized()
camera(d * 20, (.25, 0, 0), ortho=5.9)
area((9, -5, 7), (0, 0, 0), 5, 900)
area((3, -9, -1), (0, 0, 0), 4, 260, (.7, .95, 1))
area((2, 7, 6), (0, 0, 0), 4, 520)
area((8, 1.5, 1.5), (0, 0, 0), 1.6, 520)          # the hard strip that makes metal read as metal
area((6, -4, -6), (0, 0, 0), 3, 240, (.5, 1, .8))
allobj = [o for g in parts.values() for o in g]
p0, p1 = project((0, 0, 0)), project((1, 0, 0))
info = {"axis": [round(p1[0] - p0[0], 4), round(p1[1] - p0[1], 4)], "order": list(parts), "size": S}
cutters = [o for o in bpy.data.objects if o.name.startswith(("holes", "groove"))]
for name, objs in parts.items():
    for o in allobj:
        o.hide_render = o not in objs
    for c in cutters:
        c.hide_render = True
    render(f"{out}/brake_{name}.png")
json.dump(info, open(f"{out}/brake.json", "w"))
