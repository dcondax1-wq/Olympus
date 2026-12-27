"""What stands inside the shops: thin glass bottles and jars with a level of liquid, caps and blank labels, planks, a counter, stools, framed pictures, drops on the window.
Everything goes into the batches of set.py (B); far shops get the same things with fewer corners. No word, no brand."""
import math, os, numpy as np
TAU = 2 * math.pi; DEMO = os.environ.get('DEMOS') or os.path.dirname(os.path.abspath(__file__)) + '/../../web_public/agency/demos/'
PHOTOS = ['landscaping/winter.webp', 'roofer/slate.webp', 'cafe/cup.webp', 'landscaping/summer.webp', 'hvac/house-cold.webp', 'gym/rig.webp']
def lathe(bat, fr, c, prof, col, n=24, p=2.0, a=(0, TAU), rot=0.0):     # turns a profile [(r, z)]; the same point twice = a sharp edge; p > 2 = square with round corners
    P = np.array(prof, float); full = a[1] - a[0] > 6.28; k = np.linspace(a[0], a[1], n + 1)[:n if full else n + 1]; m = len(k); co, si = np.cos(k), np.sin(k); s = (abs(co)**p + abs(si)**p)**(-1 / p); x, y = co * s, si * s; x, y = x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot)
    L = np.stack([P[:, :1] * x, P[:, :1] * y, np.repeat(P[:, 1:], m, 1)], 2).reshape(-1, 3) + np.array(c); r = np.array([j for j in range(len(P) - 1) if tuple(P[j]) != tuple(P[j + 1])]); i = np.arange(m if full else m - 1); j, i = np.meshgrid(r, i, indexing='ij'); i2 = (i + 1) % m
    F = np.stack([j * m + i, j * m + i2, (j + 1) * m + i2, (j + 1) * m + i], 2).reshape(-1, 4); bat.quads(fr(L), F, col, np.zeros((F.size, 2)), True)
def arc(r0, z0, r1, z1, bulge, n=6):                    # a rounded shoulder
    t = np.linspace(0, 1, n); return [(r0 + (r1 - r0) * u + bulge * math.sin(math.pi * u), z0 + (z1 - z0) * u) for u in t]
# name: (radius, height of the body, outline of the glass, liquid goes up to, closing part, label from-to, squareness)
def shape(k):
    if k == 'tall': r, h = .037, .20; g = [(0, .004), (r * .9, 0), (r, .006), (r, h)] + arc(r, h, .0135, h + .045, .004) + [(.0135, .305)]; return r, g, h, [(.0165, .275), (.0165, .32), (.0165, .32), (0, .32)], (.05, .15), 2
    if k == 'wine': r, h = .038, .185; g = [(0, .006), (r * .9, 0), (r, .006), (r, h)] + arc(r, h, .0135, h + .065, -.004) + [(.0135, .31)]; return r, g, h + .02, [(.0148, .245), (.0148, .315), (.0148, .315), (0, .315)], (.045, .125), 2
    if k == 'round': r, h = .056, .10; g = [(0, .004), (r * .7, 0)] + arc(r * .7, 0, .02, .135, .036, 12) + [(.017, .15), (.017, .185), (.021, .19)]; return r, g, .085, arc(.013, .19, .001, .232, .017, 9), None, 2
    if k == 'jar': r, h = .050, .145; g = [(0, .005), (r * .92, 0), (r, .008), (r, h - .012), (r * .9, h)]; return r, g, h * .8, [(r * .97, h), (r * .97, h), (r * .97, h + .022), (r * .93, h + .026), (0, h + .026)], (.04, .095), 2
    if k == 'flask': r, h = .031, .085; g = [(0, .003), (r * .9, 0), (r, .005), (r, h)] + arc(r, h, .012, h + .018, .003) + [(.012, h + .03)]; return r, g, h * .85, [(.0145, h + .024), (.0145, h + .05), (.0145, h + .05), (.008, h + .055), (.007, h + .085), (0, h + .09)], (.018, .066), 2
    r, h = .040, .165; g = [(0, .006), (r * .92, 0), (r, .008), (r, h)] + arc(r, h, .015, h + .025, .006) + [(.015, h + .055)]; return r, g, h * .9, [(.021, h + .045), (.021, h + .045), (.021, h + .082), (.019, h + .085), (0, h + .085)], (.035, .125), 7
CLEAR_, SMOKE, GREEN, NAVY = (.90, .94, .95), (.42, .44, .48), (.16, .30, .24), (.16, .24, .42)
def bottle(B, fr, x, y, z, k, tint, liq, cap, lab, fill, n, g, s=1.0):
    r, gl, up, cp, lb, p = shape(k); f = lambda q: [(a * s, b * s) for a, b in q]; rot = g.uniform(-.12, .12) if p > 2 else 0; lathe(B['tint'], fr, (x, y, z), f(gl), tint, n, p, rot=rot)
    if liq is not None and fill > .05:                  # the liquid: the inside of the outline, cut off at its level
        t = up * fill; q = [(a, b) for a, b in gl if 0 < b < t and a > 0]; q = [(0, .008), (q[0][0] * .93 if q else r * .9, .008)] + [(a * .94, b) for a, b in q if b > .009]; e = np.interp(t, [b for _, b in gl[1:]], [a for a, _ in gl[1:]]) * .94; q += [(e, t), (e, t), (0, t)]; lathe(B['liq' if k != 'jar' else 'dry'], fr, (x, y, z), f(q), liq, n, p, rot=rot)
    lathe(B['cap'], fr, (x, y, z), f(cp), cap, n, 2)
    if lb and lab is not None: w = 1.05; lathe(B['paper'], fr, (x, y, z), f([(r * 1.012, lb[0]), (r * 1.012, lb[1])]), lab, max(6, n // 2), p, (math.pi / 2 - w, math.pi / 2 + w), rot)
LIQ = [(.93, .95, .97), (.50, .06, .08), (.24, .04, .06), (.80, .86, .90), (.30, .10, .07), (.55, .30, .30), (.12, .22, .24)]
DRY = [(.05, .03, .025), (.20, .16, .15), (.30, .29, .28), (.09, .10, .08), (.15, .05, .04)]
CAP = [(.02, .02, .024), (.45, .46, .48), (.02, .02, .024), (.20, .03, .035), (.06, .05, .05)]
LAB = [(.62, .62, .62), (.52, .53, .55), (.05, .055, .07), (.60, .57, .57), (.30, .05, .055)]
def family(g):                                          # one product, as it stands several times side by side
    k = ['tall', 'wine', 'round', 'jar', 'flask', 'square'][g.choice(6, p=[.22, .2, .1, .18, .14, .16])]; c = lambda L, *p: L[g.choice(len(L), p=p or None)]
    tint = {'wine': c([GREEN, SMOKE, NAVY]), 'flask': c([SMOKE, NAVY, GREEN])}.get(k) or c([CLEAR_, SMOKE, NAVY, GREEN], .7, .14, .08, .08); return k, tint, c(DRY) if k == 'jar' else c(LIQ), c(CAP), None if g.random() < .15 else c(LAB, .34, .24, .16, .16, .1), g.uniform(.92, 1.12)
def row(B, fr, g, x0, x1, y0, y1, z, n, dens=1.0, top=.40, close=1.0):
    x = x0 + g.uniform(.03, .10)
    while x < x1 - .1:
        F = family(g); r = shape(F[0])[0] * F[5]; m = int(g.integers(2, 7)) if g.random() < .85 else 1; full = g.uniform(.72, 1); sp = g.uniform(.006, .022) * close
        for j in range(m):
            if x + 2 * r > x1 - .02: break
            if g.random() < dens * .94: bottle(B, fr, x + r, y1 - r - .025 + g.uniform(-.012, .008), z, *F[:5], full if g.random() < .8 else g.uniform(.2, .7), n, g, F[5])
            if y1 - y0 > .2 and g.random() < dens * .7 and y1 - 3 * r - .05 > y0: bottle(B, fr, x + r + g.uniform(-.008, .008), y1 - 3 * r - .045, z, *F[:5], full, max(8, n * 2 // 3), g, F[5])
            x += 2 * r + sp + (g.uniform(0, .02) if g.random() < .3 else 0)
        x += g.uniform(.02, .07) if g.random() < .7 else g.uniform(.10, .24)
def shelves(B, fr, g, x0, x1, y0, y1, zs, n, dens=1.0):  # a case of planks: back, sides, uprights, a small lip in front
    w = (.075, .048, .042); d = (.040, .027, .025); b = B['wood']; top = zs[-1] + .46; b.box(fr, x0, x1, y0, y0 + .012, zs[0] - .5, zs[0] - .03, d); B['plaster'].box(fr, x0, x1, y0, y0 + .015, zs[0] - .03, top, (.30, .31, .33)); m = max(2, round((x1 - x0) / 1.05))
    for q in range(m + 1): x = x0 + (x1 - x0) * q / m; b.box(fr, x - .016, x + .016, y0, y1 + .008, zs[0] - .5, top, w)
    b.box(fr, x0 - .03, x1 + .03, y0, y1 + .04, top, top + .05, w)
    for z in zs:
        b.box(fr, x0, x1, y0, y1, z - .026, z, w); b.box(fr, x0, x1, y1 - .004, y1 + .010, z - .036, z + .006, w)
        for q in range(m): row(B, fr, g, x0 + (x1 - x0) * q / m + .02, x0 + (x1 - x0) * (q + 1) / m - .02, y0 + .02, y1, z, n, dens)
def frame(B, fr, e, X, y, z, w, h, k):                  # on a side wall: four bars, a mat, a photograph, glass
    s = lambda a, b: (min(X - e * a, X - e * b), max(X - e * a, X - e * b)); t = .022; c = (.018, .018, .021)
    for a, b, u, v in ((y - w / 2, y + w / 2, z, z + t), (y - w / 2, y + w / 2, z + h - t, z + h), (y - w / 2, y - w / 2 + t, z + t, z + h - t), (y + w / 2 - t, y + w / 2, z + t, z + h - t)): B['wood'].box(fr, *s(0, .032), a, b, u, v, c)
    B['paper'].box(fr, *s(0, .010), y - w / 2 + t, y + w / 2 - t, z + t, z + h - t, (.56, .56, .57)); m = w * .17; x = X - e * .0115; a, b, u, v = y - w / 2 + m, y + w / 2 - m, z + m * 1.1, z + h - m
    L = np.array([[x, a, u], [x, b, u], [x, b, v], [x, a, v]]); U = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float); U[:, 0] = U[:, 0] if e < 0 else 1 - U[:, 0]; B[f'photo{k % len(PHOTOS)}'].quads(fr(L), np.array([[0, 1, 2, 3]]), (1, 1, 1), U)
    x = X - e * .022; L = np.array([[x, y - w / 2 + t, z + t], [x, y + w / 2 - t, z + t], [x, y + w / 2 - t, z + h - t], [x, y - w / 2 + t, z + h - t]]); B['glass'].quads(fr(L), np.array([[0, 1, 2, 3]]), (1, 1, 1), np.zeros((4, 2)))
STEEL = (.55, .56, .58)
def stool(B, fr, x, y, n, h=.74, col=(.10, .018, .020)):
    c = (x, y, 0); lathe(B['steel'], fr, c, [(.205, 0), (.205, .006), (.19, .014), (.05, .030), (.026, .05), (.024, h - .05), (.024, h - .05), (.11, h - .04), (.17, h - .03), (.17, h - .03), (.178, h - .028), (.178, h - .008), (.172, h - .004)], STEEL, n)
    lathe(B['hide'], fr, c, [(.168, h - .006), (.180, h + .008), (.184, h + .026), (.178, h + .044), (.158, h + .056), (.150, h + .054), (.145, h + .058), (.08, h + .063), (0, h + .064)], col, n)
    t = np.linspace(0, TAU, 9); lathe(B['steel'], fr, c, [(.15 + .009 * math.cos(a), .27 + .009 * math.sin(a)) for a in t], STEEL, n); [B['steel'].tube(fr, (x, y, .27), (x + .15 * math.cos(a), y + .15 * math.sin(a), .27), .006, None, STEEL, 6) for a in (.4, 2.5, 4.6)]
def counter(B, fr, x0, x1, n, dark):
    w = (.060, .040, .036); b = B['wood']; b.box(fr, x0, x1, -2.6, -1.94, .10, 1.02, w); b.box(fr, x0 + .03, x1 - .03, -2.55, -1.99, 0, .10, (.01, .01, .012)); m = max(3, round((x1 - x0) / .55))
    for q in range(m):                                  # a frame and a set-in panel
        a, e = x0 + (x1 - x0) * q / m, x0 + (x1 - x0) * (q + 1) / m
        for u in ((a, a + .05, .10, 1.02), (e - .05, e, .10, 1.02), (a + .05, e - .05, .10, .19), (a + .05, e - .05, .93, 1.02)): b.box(fr, u[0], u[1], -1.942, -1.915, u[2], u[3], w)
        b.box(fr, a + .085, e - .085, -1.942, -1.928, .225, .895, w)
    (B['top'] if not dark else B['paint']).box(fr, x0 - .08, x1 + .08, -2.68, -1.82, 1.02, 1.07, (.085, .088, .095) if not dark else (.012, .013, .016)); B['steel'].tube(fr, (x0, -1.80, .20), (x1, -1.80, .20), .019, None, STEEL, 12); [B['steel'].tube(fr, (x, -1.80, .20), (x, -1.93, .16), .010, None, STEEL, 8) for x in np.linspace(x0 + .2, x1 - .2, m)]
def glassware(B, fr, g, x0, x1, y, z, n):               # a tray of clean tumblers, a few loose ones
    c = g.uniform(x0 + .3, x1 - .3); B['steel'].box(fr, c - .20, c + .20, y - .13, y + .13, z, z + .012, STEEL)
    for i in range(4):
        for j in range(3): lathe(B['tint'], fr, (c - .145 + i * .097, y - .085 + j * .085, z + .012), [(.0, .004), (.030, 0), (.034, .10), (.034, .10), (.032, .10), (.028, .010), (0, .010)], (.92, .95, .96), n)
    for x in (c - .5, c + .55):
        if x0 + .1 < x < x1 - .1: bottle(B, fr, x, y, z, 'jar', CLEAR_, DRY[1], CAP[1], None, .8, n, g, 1.35)
def table(B, fr, g, x, y, n):
    lathe(B['steel'], fr, (x, y, 0), [(.22, 0), (.22, .008), (.05, .03), (.026, .06), (.026, .73)], (.10, .105, .11), n); lathe(B['top'], fr, (x, y, 0), [(.36, .73), (.375, .735), (.38, .745), (.378, .757), (.37, .762), (.37, .762), (0, .762)], (.10, .102, .11), n * 2)
    lathe(B['tint'], fr, (x + .05, y + .04, .762), [(0, .004), (.028, 0), (.032, .09), (.032, .09), (.030, .09), (.027, .01), (0, .01)], (.92, .95, .96), n); lathe(B['dry'], fr, (x - .1, y - .05, .762), [(0, 0), (.03, 0), (.045, .06), (.045, .06), (.042, .06), (.03, .05), (0, .05)], (.35, .35, .36), n)
    for e in (-1, 1):                                   # chairs of bent steel tube with a thin seat
        X = x + e * .58; lathe(B['wood'], fr, (X, y, 0), [(0, .445), (.19, .445), (.20, .452), (.20, .462), (.192, .468), (.192, .468), (0, .464)], (.075, .048, .042), n, 4)
        for a in (-1, 1): B['steel'].tube(fr, (X - e * .15, y + a * .15, .45), (X - e * .19, y + a * .19, 0), .011, None, (.06, .063, .068), 8); B['steel'].tube(fr, (X + e * .16, y + a * .15, .82), (X + e * .19, y + a * .19, 0), .011, None, (.06, .063, .068), 8)
        for z in (.66, .74, .82): B['wood'].box(fr, *sorted((X + e * .155, X + e * .172)), y - .17, y + .17, z - .022, z + .022, (.075, .048, .042))
def wet(B, fr, g, x0, x1, z0, z1, m):                   # rain on the pane: many tiny drops, few big ones
    for _ in range(m):
        r = .0015 + .0080 * g.random()**4; x, z = g.uniform(x0, x1), g.uniform(z0, z1); B['water'].ball(lambda L: fr(L * [1, .5, 1.2] + [x, -.045, z]), (0, 0, 0), r, n=8, m=5)
