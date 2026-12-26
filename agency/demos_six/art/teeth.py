"""Dentist: one upper arch of fourteen porcelain teeth, seen from below, and where each one sits in the picture."""
import json, math, random
from bl import *

out = outdir()
S = 500 if fast() else 1200
reset(S, S, 40 if fast() else 128, transparent=True)
bpy.context.scene.view_settings.look = "AgX - Medium High Contrast"
bpy.context.scene.view_settings.exposure = .95
world((.80, .93, .97), .5)
enamel = mat("enamel", "#f3f1ea", .2, 0, sss=.35, coat=.6)
rnd = random.Random(4)

# (name, width along the arch, depth across it, height, kind)
half = [("central incisor", .86, .60, .80, "i"), ("lateral incisor", .68, .56, .74, "i"), ("canine", .78, .74, .86, "c"), ("first premolar", .72, .92, .72, "p"),
        ("second premolar", .70, .92, .70, "p"), ("first molar", 1.04, 1.12, .70, "m"), ("second molar", .98, 1.08, .66, "m")]

def crown(w, d, h, kind, seed):
    """A closed crown: rounded outline, a bulge at the waist, then the biting surface with its real bumps and grooves."""
    n, rings = 72, 26
    v, f = [], []
    def outline(a):
        p = {"i": 2.7, "c": 2.2, "p": 2.3, "m": 3.1}[kind]
        c, s = math.cos(a), math.sin(a)
        r = (abs(c) ** p + abs(s) ** p) ** (-1 / p)
        x, y = r * c * w / 2, r * s * d / 2
        if kind == "i":
            x *= 1 + .10 * s                                             # wider at the lip side
        if kind == "p":
            x *= 1 + .06 * s
        return x, y
    def top(x, y):
        u, q = x / (w / 2), y / (d / 2)
        if kind == "i":                                                  # a blade near the front edge
            return .34 * math.exp(-((q - .38) / .34) ** 2) - .10 * math.exp(-((q + .25) / .4) ** 2) * (1 - .5 * u * u)
        if kind == "c":
            return .42 * math.exp(-((q - .22) / .42) ** 2 - (u / .55) ** 2) - .05 * abs(u)
        if kind == "p":
            z = .30 * math.exp(-((q - .5) / .34) ** 2 - (u / .72) ** 2) + .25 * math.exp(-((q + .5) / .34) ** 2 - (u / .72) ** 2)
            return z - .13 * math.exp(-((q + .02) / .1) ** 2) * (1 - .35 * u * u)
        z = 0
        for cx, cy, k in ((-.46, .48, .27), (.46, .5, .25), (-.48, -.48, .28), (.48, -.44, .20)):
            z += k * math.exp(-((u - cx) / .36) ** 2 - ((q - cy) / .36) ** 2)
        z -= .12 * math.exp(-((q - .03 + .10 * math.sin(u * 3)) / .085) ** 2) * (1 - .5 * u * u)
        z -= .10 * math.exp(-((u + .02 + .12 * q) / .085) ** 2) * (1 - .4 * q * q)
        z -= .05 * math.exp(-((u - .4 - .2 * q) / .06) ** 2 - ((q - .5) / .4) ** 2)
        return z
    side = [(.80, 0), (.90, .14), (.975, .32), (1, .5), (.99, .66), (.955, .79), (.90, .89), (.83, .955)]
    for sc, hh in side:
        for i in range(n):
            x, y = outline(2 * math.pi * i / n)
            v.append((x * sc, y * sc, hh * h + (top(x * sc, y * sc) if hh > .8 else 0) * max(0, (hh - .8) / .155)))
    for k in range(1, rings + 1):
        sc = .83 * (1 - k / rings) + .004
        for i in range(n):
            x, y = outline(2 * math.pi * i / n)
            x, y = x * sc, y * sc
            v.append((x, y, h * (.955 + .045 * math.sin(min(1, k / 8) * math.pi / 2)) + top(x, y)))
    m = len(side) + rings
    for k in range(m - 1):
        for i in range(n):
            j = (i + 1) % n
            f.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    f.append(tuple(range(n))[::-1])
    f.append(tuple((m - 1) * n + i for i in range(n)))
    return v, f

# the arch: walk a parabola-like curve and set the teeth side by side
def curve(t):
    a = t * math.pi / 2                                                # t from -1 to 1, 0 = the middle of the smile
    return Vector((2.62 * math.sin(a) * (1 + .05 * abs(math.sin(a))), 3.55 * math.cos(a) ** .92 if abs(t) < 1 else 0, 0))
pts = [curve(i / 4000) for i in range(0, 4001)]
L = [0]
for a, b in zip(pts, pts[1:]):
    L.append(L[-1] + (b - a).length)
def at(s):
    for i, l in enumerate(L):
        if l >= s:
            return pts[i], (pts[min(4000, i + 6)] - pts[max(0, i - 6)]).normalized()
    e = (pts[-1] - pts[-12]).normalized()
    return pts[-1] + e * (s - L[-1]), e
s, info = 0, []
for i, (name, w, d, h, kind) in enumerate(half):
    p, t = at(s + w / 2)
    s += w + .035
    for sg in (1, -1):
        v, f = crown(w, d, h, kind, i)
        if sg < 0:
            v = [(-x, y, z) for x, y, z in v]
            f = [tuple(reversed(q)) for q in f]
        o = mesh(name, v, f, enamel, sub=1)
        P = Vector((p.x * sg, p.y, 0))
        ang = math.atan2(t.y, t.x)
        o.location = P
        o.rotation_euler = (0, 0, ang if sg > 0 else -ang)
        n = Vector((-t.y, t.x, 0))
        info.append({"tooth": name, "side": "right" if sg > 0 else "left", "at": P + Vector((0, 0, h)), "w": w, "d": d})
recalc()
# a floor that only keeps the soft contact shadow
fl = mesh("floor", [(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [(0, 1, 2, 3)], mat("f", "#ffffff", 1))
fl.is_shadow_catcher = True
camera((0, -4.6, 15.5), (0, 1.55, .3), lens=78)
area((-6, 7, 8), (0, 1, 0), 4.5, 900, (1, .985, .96))
area((7, 2, 5), (0, 1, 0), 3.5, 240, (.62, .9, 1))
area((-1, -7, 5), (0, 1, .4), 3, 260, (1, .93, .9))
render(f"{out}/teeth.png")
for t in info:
    t["x"], t["y"] = project(t.pop("at"))
json.dump(info, open(f"{out}/teeth.json", "w"))
