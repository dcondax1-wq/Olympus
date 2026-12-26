"""Sample client sites, part two (agency/demos: gym, law, contractor, groomer, medspa, bakery; wave 12-26, lane a-demos2).

    python -X utf8 -m tests.test_w26_a_demos2        static, no browser, no network, about a second

A client site must stand alone: nothing from the owner's app, nothing from another host, no invented reviews, one sample mark, light and
dark, a still picture for phones without WebGL, under 150 kB before the visitor touches anything, readable colours, links that exist.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "tools" / "web_public" / "agency" / "demos"
SITES = {"gym": ["index", "timetable", "prices"], "law": ["index", "letter", "fees"], "contractor": ["index", "budget"],
         "groomer": ["index", "prices"], "medspa": ["index", "treatments"], "bakery": ["index", "order"]}
LIMIT = 150_000
RES = []


def check(name, bad):
    RES.append(not bad)
    print(("[PASS] " if not bad else "[FAIL] ") + name + ("" if not bad else "\n    " + "\n    ".join(map(str, bad))[:1500]))


def read(p):
    return p.read_text(encoding="utf-8")


def lum(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def ratio(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + .05) / (b + .05)


def tokens(css, dark):
    out = {}
    for sel, body in re.findall(r"(:root|\[data-t=dark\])\{([^}]*)\}", css):
        if sel == ":root" or dark:
            for k, v in re.findall(r"--([\w]+(?:-[\w]+)*):\s*([^;}]+)", body):
                v = v.strip()
                out[k] = "#" + "".join(c * 2 for c in v[1:]) if re.fullmatch(r"#[0-9a-fA-F]{3}", v) else v
    return out


def main():
    pages = {f"{s}/{p}.html": D / s / f"{p}.html" for s, l in SITES.items() for p in l}
    check("all %d pages and the 6 thumbnails exist" % len(pages), [k for k, p in pages.items() if not p.is_file()] + [s for s in SITES if not (D / s / "thumb.webp").is_file()])
    html = {k: read(p) for k, p in pages.items() if p.is_file()}

    bad = []
    for k, t in html.items():
        if len(re.findall(r"<h1[\s>]", t)) != 1: bad.append(k + ": needs exactly one h1")
        if 'content="noindex"' not in t: bad.append(k + ": not marked noindex")
        if t.count("data-strip") != 1 or "Sample site:" not in t: bad.append(k + ": the sample strip must be there once")
        if "data-theme-slot" not in t or t.find("site.js") > t.find("<link rel=\"stylesheet\""): bad.append(k + ": light / dark set before the first stylesheet")
        if not re.search(r'<html lang="en">', t) or 'name="description"' not in t or 'class="skip"' not in t: bad.append(k + ": lang / description / skip link")
        if re.search(r"olympus|jarvis|trading|renaissance|\bbot\b", t, re.I): bad.append(k + ": a word from the owner's app")
        if re.search(r"testimonial|★|stars?\b.{0,12}(from|out of)|\d+ (happy|reviews)|years of experience", t, re.I): bad.append(k + ": an invented review or record")
        if any(not re.match(r"15550100\d{3}$", x) for x in re.findall(r'href="tel:\+(\d+)"', t)): bad.append(k + ": a phone number that is not a 555-01xx sample")
        ids = re.findall(r'\bid="([^"]+)"', t)
        if len(ids) != len(set(ids)): bad.append(k + ": the same id twice")
        for x in re.findall(r'<label class="sr" for="([^"]+)"', t):
            if x not in ids: bad.append(k + ": label for missing " + x)
    check("each page: one h1, noindex, sample marked once, theme first, own words only, no invented reviews, sample phone numbers", bad)

    bad = []
    for k, t in html.items():
        base = pages[k].parent
        for u in re.findall(r'(?:href|src|data-still)="([^"#\'+]+?)(?:[?#][^"]*)?"', t):
            if re.match(r"(https?:|tel:|data:)", u):
                if u.startswith("http") and "maps.apple.com" not in u: bad.append(f"{k}: outside link {u}")
                continue
            p = (base / u).resolve()
            if u != "../" and not (p.is_file() or (p / "index.html").is_file()): bad.append(f"{k}: missing {u}")
        if re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', t): bad.append(k + ": loads from another host")
        if 'data-book="' in t and '<dialog id="book"' not in t: bad.append(k + ": a booking button without the booking sheet")
        if '<dialog id="book"' in t and "nothing is sent" not in t: bad.append(k + ": the form must say nothing is sent")
        if '<dialog id="book"' in t and not re.search(r'data-days="[0-6]+"', t): bad.append(k + ": the booking does not know the days this place is open")
    for k in ("bakery/index.html", "bakery/order.html"):
        have = set(re.findall(r'<symbol id="(\w+)"', read(D / "bakery" / "bread.svg")))
        want = set(re.findall(r"bread\.svg#(\w+)\"", html[k])) or {n.split()[-1].lower() for n in re.findall(r"\['([A-Z][\w ]+)','[^']+',[\d.]+,[\d.]+\]", html[k])}
        if not want or want - have: bad.append(f"{k}: drawings missing {sorted(want - have)}")
    check("every file a page names exists, nothing comes from another host, the booking says nothing is sent", bad)

    bad, size = [], {}
    for k, t in html.items():
        base, seen = pages[k].parent, set()
        todo = [(base, u) for u in re.findall(r'<(?:script|link)[^>]+(?:src|href)="([^"?]+\.(?:js|css))', t)]
        while todo:
            b, u = todo.pop(); p = (b / u).resolve()
            if p in seen or not p.is_file(): continue
            seen.add(p); c = read(p)
            todo += [(p.parent, x) for x in re.findall(r"from '([^'?]+)", c)] + [(p.parent, x) for x in re.findall(r"url\(([^)\"']+\.woff2)\)", c) if (seen.add((p.parent / x).resolve()) or False)]
        size[k] = len(t.encode()) + sum(p.stat().st_size for p in seen)
        if size[k] > LIMIT: bad.append(f"{k}: {size[k]} bytes")
    check("first load under 150 kB raw on every page, fonts and 3D included (heaviest: %s, %d kB)" % (max(size, key=size.get), max(size.values()) // 1000), bad)

    bad = []
    for s in SITES:
        css = read(D / s / "site.css")
        for dark in (False, True):
            t = tokens(css, dark)
            for a, b in (("ink", "bg"), ("soft", "bg"), ("ink", "card"), ("soft", "card"), ("on-accent", "accent")):
                if ratio(t[a], t[b]) < 4.5: bad.append("%s %s: %s on %s = %.2f" % (s, "dark" if dark else "light", a, b, ratio(t[a], t[b])))
    check("text contrast 4.5 or better, light and dark, all six palettes", bad)

    bad = [f"{s}: {f}" for s, f in (("gym", "rig.webp"), ("contractor", "lot.webp"), ("medspa", "skin.webp"), ("bakery", "loaf.webp"), ("groomer", "dog.webp")) if not (D / s / f).is_file()]
    bad += [f"{s}: the scene has no way back to the still picture" for s, f in (("gym", "bar.js"), ("contractor", "build.js"), ("medspa", "skin.js"), ("bakery", "loaf.js")) if "site.still" not in read(D / s / f)]
    bad += [f"{p.parent.name}/{p.name} is {p.stat().st_size} bytes" for s in SITES for p in (D / s).glob("*.webp") if p.stat().st_size > 90_000]
    check("no WebGL: a still picture is there (under 90 kB) and every scene falls back to it", bad)
    print("%d/%d passed" % (sum(RES), len(RES)))
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
