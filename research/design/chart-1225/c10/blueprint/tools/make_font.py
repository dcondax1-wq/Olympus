"""Drafting: our own engineer's lettering (single-stroke, ISO 3098 proportions), drawn here as centre lines and swelled to outlines.
Out: ../draft.woff2 (regular) and ../draft-b.woff2 (bold). python tools/make_font.py  (needs fonttools, shapely, brotli)"""
import math, os, re
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from shapely.geometry import LineString, Point
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
# units: capital height 10, x height 7, baseline 0, y up. Path words: M L (absolute), A cx cy rx ry a0 a1 (degrees, joined to the pen)
G = {
 "0": (6.4, "A 3.2 6.8 3.2 3.2 0 180 L 0 3.2 A 3.2 3.2 3.2 3.2 180 360 Z"), "1": (3.4, "M 0 7.7 L 2.6 10 L 2.6 0"),
 "2": (6.2, "M 0.1 7.6 A 3.1 7 3 3 170 -35 L 0 0 L 6.2 0"), "3": (6.2, "M 0.4 8.4 A 3 7.5 2.7 2.5 150 -90 L 2.2 5 M 3 5 A 3.1 2.5 3.1 2.5 90 -160"),
 "4": (6.8, "M 4.6 0 L 4.6 10 L 0 3 L 6.8 3"), "5": (6.2, "M 5.6 10 L 1 10 L 0.5 5.4 A 3 3.2 3.2 3.2 128 -155"),
 "6": (6.4, "M 5 10 L 0.75 5.1 M 0.75 5.1 A 3.2 3.2 3.2 3.2 142 -218"), "7": (6, "M 0 10 L 6 10 L 1.8 0"),
 "8": (6.4, "A 3.2 7.5 2.6 2.5 -90 270 M 3.2 5 A 3.2 2.5 3.2 2.5 90 450"), "9": (6.4, "M 1.4 0 L 5.65 4.9 M 5.65 4.9 A 3.2 6.8 3.2 3.2 -38 322"),
 ",": (1.2, "M 0.9 0.5 L 0.1 -1.8"), ".": (.8, "M 0.4 0.1 L 0.4 0.25"), ":": (.8, "M 0.4 0.4 L 0.4 0.5 M 0.4 5 L 0.4 5.1"), ";": (1.2, "M 0.9 0.5 L 0.1 -1.8 M 0.9 5 L 0.9 5.1"),
 "-": (3.6, "M 0 4 L 3.6 4"), "–": (5, "M 0 4 L 5 4"), "+": (5.4, "M 2.7 1.3 L 2.7 6.7 M 0 4 L 5.4 4"), "−": (5.4, "M 0 4 L 5.4 4"), "=": (5.2, "M 0 5.4 L 5.2 5.4 M 0 2.8 L 5.2 2.8"),
 "$": (6, "M 5.6 7.6 A 3 7.2 2.8 2 20 240 M 1.6 5.47 L 4.4 4.53 M 4.4 4.53 A 3 2.8 2.8 2 60 -160 M 3 11.2 L 3 -1.2"),
 "%": (8, "A 1.8 8 1.8 1.9 0 360 M 8 2 A 6.2 2 1.8 1.9 0 360 M 6.8 10 L 1.2 0"), "/": (4.4, "M 0 -1 L 4.4 10.6"), "(": (2, "A 6.2 4.5 6 7.6 128 232"), ")": (2, "A -4.2 4.5 6 7.6 52 -52"),
 "'": (.8, "M 0.4 10 L 0.4 7.8"), '"': (2.6, "M 0.3 10 L 0.3 7.8 M 2.3 10 L 2.3 7.8"), "?": (5.4, "M 0 7.8 A 2.7 7.5 2.6 2.5 170 -50 L 2.7 4.2 L 2.7 2.8 M 2.7 0.1 L 2.7 0.2"), "!": (.8, "M 0.4 10 L 0.4 3 M 0.4 0.1 L 0.4 0.2"),
 "×": (4.6, "M 0 1.7 L 4.6 6.3 M 0 6.3 L 4.6 1.7"), "°": (2.8, "A 1.4 8.6 1.4 1.4 0 360"), "&": (7, "M 7 0 L 1.6 7 A 3 8.2 1.8 1.8 220 -40 L 1 4.4 A 2.8 2.6 2.7 2.6 135 300 L 6.8 4"),
 "A": (7.4, "M 0 0 L 3.7 10 L 7.4 0 M 1.25 3.4 L 6.15 3.4"), "B": (6.4, "M 0 0 L 0 10 L 3.4 10 A 3.4 7.6 2.5 2.4 90 -90 L 0 5.2 M 3.4 5.2 L 3.8 5.2 A 3.8 2.6 2.6 2.6 90 -90 L 0 0"),
 "C": (7, "M 6.8 7.8 A 3.8 6.2 3.8 3.8 38 180 L 0 3.8 A 3.8 3.8 3.8 3.8 180 322"), "D": (7, "M 0 0 L 0 10 L 3 10 A 3 6 4 4 90 0 L 7 4 A 3 4 4 4 0 -90 Z2"), "E": (5.8, "M 5.8 10 L 0 10 L 0 0 L 5.8 0 M 0 5.2 L 4.8 5.2"),
 "F": (5.6, "M 5.6 10 L 0 10 L 0 0 M 0 5.2 L 4.6 5.2"), "G": (7.2, "M 6.8 8 A 3.8 6.2 3.8 3.8 40 180 L 0 3.8 A 3.6 3.6 3.6 3.6 180 360 L 7.2 4.8 L 4 4.8"), "H": (7, "M 0 0 L 0 10 M 7 0 L 7 10 M 0 5.2 L 7 5.2"),
 "I": (.8, "M 0.4 0 L 0.4 10"), "J": (5, "M 5 10 L 5 2.6 A 2.5 2.6 2.5 2.6 0 -170"), "K": (6.6, "M 0 0 L 0 10 M 6.4 10 L 0 3.6 M 2.4 6 L 6.6 0"), "L": (5.6, "M 0 10 L 0 0 L 5.6 0"),
 "M": (8.4, "M 0 0 L 0 10 L 4.2 3.4 L 8.4 10 L 8.4 0"), "N": (7, "M 0 0 L 0 10 L 7 0 L 7 10"), "O": (7.6, "A 3.8 6.2 3.8 3.8 0 180 L 0 3.8 A 3.8 3.8 3.8 3.8 180 360 Z"), "P": (6.4, "M 0 0 L 0 10 L 3.6 10 A 3.6 7.2 2.8 2.8 90 -90 L 0 4.4"),
 "Q": (7.6, "A 3.8 6.2 3.8 3.8 0 180 L 0 3.8 A 3.8 3.8 3.8 3.8 180 360 Z M 4.6 2.6 L 7.6 -0.6"), "R": (6.6, "M 0 0 L 0 10 L 3.6 10 A 3.6 7.2 2.8 2.8 90 -90 L 0 4.4 M 3.4 4.4 L 6.6 0"),
 "S": (6.4, "M 6 8 A 3.2 7.5 3 2.5 25 240 M 1.7 5.33 L 4.7 4.8 M 4.7 4.8 A 3.2 2.6 3.2 2.6 60 -160"), "T": (6.8, "M 0 10 L 6.8 10 M 3.4 10 L 3.4 0"), "U": (7, "M 0 10 L 0 3.5 A 3.5 3.5 3.5 3.5 180 360 L 7 10"),
 "V": (7.2, "M 0 10 L 3.6 0 L 7.2 10"), "W": (10, "M 0 10 L 2.5 0 L 5 8.6 L 7.5 0 L 10 10"), "X": (6.8, "M 0 0 L 6.8 10 M 0 10 L 6.8 0"), "Y": (7, "M 0 10 L 3.5 4.8 L 7 10 M 3.5 4.8 L 3.5 0"), "Z": (6.4, "M 0 10 L 6.4 10 L 0 0 L 6.4 0"),
 "a": (5.4, "M 5.4 7 L 5.4 0 M 5.4 4.2 A 2.7 4.2 2.7 2.8 0 180 L 0 2.8 A 2.7 2.8 2.7 2.8 180 360"), "b": (5.4, "M 0 10 L 0 0 M 0 4.2 A 2.7 4.2 2.7 2.8 180 0 L 5.4 2.8 A 2.7 2.8 2.7 2.8 0 -180"),
 "c": (4.9, "M 4.9 5.6 A 2.7 4.2 2.7 2.8 32 180 L 0 2.8 A 2.7 2.8 2.7 2.8 180 328"), "d": (5.4, "M 5.4 10 L 5.4 0 M 5.4 4.2 A 2.7 4.2 2.7 2.8 0 180 L 0 2.8 A 2.7 2.8 2.7 2.8 180 360"),
 "e": (5.4, "M 0 3.6 L 5.4 3.6 L 5.4 4.2 A 2.7 4.2 2.7 2.8 0 180 L 0 2.8 A 2.7 2.8 2.7 2.8 180 325"), "f": (3.6, "M 3.6 9.8 A 3.2 8 2 2 80 180 L 1.2 0 M 0 6.6 L 3.4 6.6"),
 "g": (5.4, "M 5.4 7 L 5.4 -0.4 A 2.7 -0.4 2.7 2.6 0 -150 M 5.4 4.2 A 2.7 4.2 2.7 2.8 0 180 L 0 3 A 2.7 3 2.7 2.8 180 360"), "h": (5.2, "M 0 10 L 0 0 M 0 4.4 A 2.6 4.4 2.6 2.6 180 0 L 5.2 0"),
 "i": (.8, "M 0.4 0 L 0.4 7 M 0.4 9.6 L 0.4 9.7"), "j": (2, "M 1.6 7 L 1.6 -1 A -0.2 -1 1.8 1.8 0 -80 M 1.6 9.6 L 1.6 9.7"), "k": (4.8, "M 0 0 L 0 10 M 4.6 7 L 0 2.6 M 1.7 4.2 L 4.8 0"), "l": (2, "M 0 10 L 0 1.8 A 1.8 1.8 1.8 1.8 180 265"),
 "m": (8.8, "M 0 0 L 0 7 M 0 4.8 A 2.2 4.8 2.2 2.2 180 0 L 4.4 0 M 4.4 4.8 A 6.6 4.8 2.2 2.2 180 0 L 8.8 0"), "n": (5.2, "M 0 0 L 0 7 M 0 4.4 A 2.6 4.4 2.6 2.6 180 0 L 5.2 0"),
 "o": (5.6, "A 2.8 4.2 2.8 2.8 0 180 L 0 2.8 A 2.8 2.8 2.8 2.8 180 360 Z"), "p": (5.4, "M 0 7 L 0 -3 M 0 4.2 A 2.7 4.2 2.7 2.8 180 0 L 5.4 2.8 A 2.7 2.8 2.7 2.8 0 -180"), "q": (5.4, "M 5.4 7 L 5.4 -3 M 5.4 4.2 A 2.7 4.2 2.7 2.8 0 180 L 0 2.8 A 2.7 2.8 2.7 2.8 180 360"),
 "r": (3.2, "M 0 0 L 0 7 M 0 4.2 A 2.8 4.2 2.8 2.8 180 82"), "s": (4.6, "M 4.4 5.7 A 2.3 5.3 2.2 1.7 25 240 M 1.2 3.83 L 3.4 3.27 M 3.4 3.27 A 2.3 1.8 2.3 1.8 60 -160"), "t": (3.6, "M 1.3 9.4 L 1.3 1.9 A 3.2 1.9 1.9 1.9 180 285 M 0 6.8 L 3.5 6.8"),
 "u": (5.2, "M 5.2 7 L 5.2 0 M 0 7 L 0 2.6 A 2.6 2.6 2.6 2.6 180 360"), "v": (5.2, "M 0 7 L 2.6 0 L 5.2 7"), "w": (7.6, "M 0 7 L 1.9 0 L 3.8 6 L 5.7 0 L 7.6 7"), "x": (5, "M 0 0 L 5 7 M 0 7 L 5 0"), "y": (5.2, "M 0 7 L 2.65 0.2 M 5.2 7 L 1.5 -3"), "z": (4.8, "M 0 7 L 4.8 7 L 0 0 L 4.8 0"),
}
def strokes(s):
    t = s.split(); i = 0; out = []; cur = []; start = None
    while i < len(t):
        w = t[i]
        if w == "M": 
            if len(cur) > 1: out.append(cur)
            cur = [(float(t[i+1]), float(t[i+2]))]; i += 3
        elif w == "L": cur.append((float(t[i+1]), float(t[i+2]))); i += 3
        elif w == "A":
            cx, cy, rx, ry, a, b = map(float, t[i+1:i+7]); n = max(6, int(abs(b-a)/7)); arc = [(cx+rx*math.cos(math.radians(a+(b-a)*k/n)), cy+ry*math.sin(math.radians(a+(b-a)*k/n))) for k in range(n+1)]
            cur = cur + arc; i += 7
        else: cur.append(cur[0]); i += 1
    if len(cur) > 1: out.append(cur)
    return out
def build(name, w, side, fname):
    S = 70; order = [".notdef", "space"]; cmap = {32: "space", 160: "space"}; gl = {}; adv = {}
    e = TTGlyphPen(None); gl[".notdef"] = e.glyph(); gl["space"] = TTGlyphPen(None).glyph(); adv[".notdef"] = 400; adv["space"] = int(3.9*S)
    for ch, (wd, d) in G.items():
        shape = unary_union([LineString(k).buffer(w/2, quad_segs=5, join_style=1) for k in strokes(d)]).simplify(.018)
        n = "u%04X" % ord(ch); tab = ch.isdigit(); lead = (7.0 - wd)/2 if tab and ch != "1" else 1.3 if ch == "1" else 0
        pen = TTGlyphPen(None); x0 = side + lead
        for p in (shape.geoms if hasattr(shape, "geoms") else [shape]):
            p = orient(p, -1)
            for ring in [p.exterior, *p.interiors]:
                q = [(round((x+x0)*S), round(y*S)) for x, y in ring.coords[:-1]]; pen.moveTo(q[0]); [pen.lineTo(z) for z in q[1:]]; pen.closePath()
        gl[n] = pen.glyph(); order.append(n); cmap[ord(ch)] = n; adv[n] = round(((7.0 if tab else wd) + 2*side)*S)
    cmap[0x2019] = "u0027"
    fb = FontBuilder(1000, isTTF=True); fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap); fb.setupGlyf(gl)
    fb.setupHorizontalMetrics({k: (adv[k], getattr(gl[k], "xMin", 0) if gl[k].numberOfContours else 0) for k in order}); fb.setupHorizontalHeader(ascent=900, descent=-250)
    fb.setupNameTable({"familyName": "Drafting", "styleName": name}); fb.setupOS2(sTypoAscender=900, sTypoDescender=-250, usWinAscent=950, usWinDescent=300, sCapHeight=700, sxHeight=490); fb.setupPost()
    fb.font.flavor = "woff2"; fb.save(os.path.join(OUT, fname)); print(fname, os.path.getsize(os.path.join(OUT, fname)))
build("Regular", 1.02, .95, "draft.woff2"); build("Bold", 1.55, 1.0, "draft-b.woff2")
import base64
b = lambda f: base64.b64encode(open(os.path.join(OUT, f), "rb").read()).decode()
open(os.path.join(OUT, "draft.css"), "w").write("".join(f"@font-face{{font-family:Drafting;font-weight:{w};font-display:block;src:url(data:font/woff2;base64,{b(f)})}}\n" for w, f in ((400, "draft.woff2"), (700, "draft-b.woff2"))))
os.remove(os.path.join(OUT, "draft.woff2")); os.remove(os.path.join(OUT, "draft-b.woff2"))
