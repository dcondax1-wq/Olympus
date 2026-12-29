"""The nightly looks as TEMPLATES, so the finished site a client gets is the very draft they said yes to (dress rehearsal, 2026-12-27).

    python -m agency.nightly.export           writes tools/web_public/agency/live/looks/<look>-<trade>.json + words.json
    python -m agency.nightly.export --check   exit 1 when they no longer match agency/nightly/looks.py

tools/web_public/agency/live/sitecore.js fills them: on his phone (live/) and here through node (agency/golive). Change a look in looks.py only."""
from __future__ import annotations

import json
import os
import re
import sys

from agency import ROOT
from agency.nightly import looks as LK
from agency.nightly import flag as FL
from agency.nightly import words as W

OUT = os.path.join(ROOT, "tools", "web_public", "agency", "live", "looks")
B = {"name": "[[name]]", "town": "[[town]]", "state": "[[state]]", "phone10": "[[phone10]]", "phone": "[[phone]]", "week": None, "towns": [], "seed": 0}
SLOT = re.compile(r'<p class="slot"(?: style="([^"]*)")?>(.*?)</p>')
# words that are only right on a draft without the client's own photos: shown in a preview until photos come, never on a live site
DRAFT = {"storm": r'<section><div class="w"><h2>Your roofs go here</h2>.*?</section>', "pencil": r'<section style="padding-top:0"><div class="w"><h2 style="margin-bottom:36px">Bare walls.*?</section>'}


def one(look: str, trade: str) -> dict:
    t = {**W.TRADES[trade], "one": "[[one]]", "services": "[[services]]"}
    d = {"look": look, "trade": trade, "css": "", "roots": [], "bodies": [], "bv": [], "js": ""}
    for v in range(6):
        css, body, js = LK.MAKE[look]({**B, "trade": trade, "seed": v}, t, v)
        root = re.search(r":root\{[^}]*\}", css).group(0)
        css, d["js"] = css.replace(root, "[[root]]", 1), js
        assert not d["css"] or d["css"] == css, f"{look}: more than the colours changes with the seed"
        d["css"] = css
        if look in DRAFT:
            body, n = re.subn(DRAFT[look], lambda m: "[[if:nophoto]]" + m.group(0) + "[[/if]]", body, flags=re.S)
            assert n == 1, look
        body = SLOT.sub(lambda m: f"[[slot:{m.group(1) or ''}|{m.group(2)}]]", body)
        if look != "poster":
            body, n = re.subn(r"<h1>(.*?)</h1>", r'<h1 data-f="headline">[[h1|\1]]</h1>', body)
            assert n == 1, look
        body = re.sub(r'<section([^>]*)id="prices"', r'[[gallery]]<section\1id="prices"', body, count=1)
        assert "[[gallery]]" in body and "[[services]]" in body, look
        if body not in d["bodies"]:
            d["bodies"].append(body)
        d["roots"].append(root)
        d["bv"].append(d["bodies"].index(body))
    d["fonts"] = sorted(set(re.findall(r"kit/fonts/([\w-]+)\.woff2", d["css"])))
    return d


def cut(s, pat, new, n=1):
    s, k = re.subn(pat, lambda m: new(m) if callable(new) else new, s, flags=re.S)
    assert k == n, (k, pat[:60])
    return s


def flag(look: str, trade: str) -> dict:
    """a flagship look (flag.py) as a template for tools/web_public/agency/live/flagcore.js. Every open sentence of the draft is found here or the export stops."""
    sc, var = look.split("-")
    v, T = FL.SCENES[sc][1][var], {**W.TRADES[trade], "one": "[[one]]", "services": [("[[svc]]", "")]}
    b = {**B, "name": "[[name]]", "trade": trade, "makes": ["x"], "week": [[[480, 1020]]] * 7 if sc == "flood" else None}
    css, hero, body, js, d, t, pre, bg = FL.SCENES[sc][0](b, T, var)
    kit = lambda s: re.sub(r"\.\./kit/([\w/.-]+)", r"[[k:\1]]", s)  # noqa: E731
    hero = cut(hero, r"<h1>.*?</h1>", "[[h1]]")
    hero = cut(hero, r'(<a class="(?:logo|brand)"[^>]*>)\[\[name\]\]', lambda m: m[1] + "[[brand]]")
    if sc == "flood":
        hero = cut(hero, r"--nl:\d+", "--nl:[[nl]]")
        css = cut(css, r":root\{--h1w:[^}]*\}$", "")
    if sc == "house":
        hero = cut(cut(hero, 'data-season="heat"', 'data-season="[[season]]"'), 'aria-valuemax="100"', 'aria-valuemax="[[max]]"')
    body = cut(body, r'<section class="ways">.*?</section>', "[[ways]]")
    body = cut(body, r"<li><h3>\[\[svc\]\]</h3><p></p></li>", "[[services]]")
    body = cut(body, r'<section class="(?:said|revs)">.*?</section>', "[[said]]")
    body = cut(body, r"<h2>Before you call</h2>.*?</section>", "<h2>Before you call</h2>[[faq]]</section>")
    body = cut(body, r'(id="call"><h2>).*?(</h2>)', lambda m: m[1] + "[[last]]" + m[2])
    body = cut(body, r"<p>\[\[name\]\], \[\[town\]\], \[\[state\]\]\.<br>.*?</p>", "[[adr]]")
    if "pick" in v["order"]:
        body = cut(body, r"(<h3>([^<]*)</h3><p>[^<]*</p>)<b>Your price goes here</b>", lambda m: f"{m[1]}[[price:{m[2]}]]", 3)
        body = cut(body, r"<p>This is how a page can show them, with your own numbers\.</p>", "[[open:<p>This is how a page can show them, with your own numbers.</p>]]")
    if "week" in v["order"]:
        body = cut(body, r'<section class="week">.*?</section>', "[[week]]")
    if "swap" in v["order"]:
        body = cut(body, r" (How long the change takes and what it costs goes here\.)", r"[[open: How long the change takes and what it costs goes here.]]")
    if "yr" in v["order"]:
        body = cut(cut(body, r"<p>Your yearly check goes here: what is in it and what it costs\.</p>", "<p>[[yrp]]</p>"), 'data-v="9"', 'data-v="[[mo]]"')
    if "makes" in v["order"]:
        body = cut(body, r'<section class="makes">.*?</section>', "[[makes]]")
        body = cut(body, r'<section class="bay">.*?</section>', "[[bay]]")
        body = cut(body, r"An example\. (Your own jobs and prices go here\.)", "An example.[[open: Your own jobs and prices go here.]]")
    if "msgs" in v["order"]:
        body = cut(body, r"An example\. (Pictures from your own shop go here\.)", "An example.[[open: Pictures from your own shop go here.]]")
    left = [x for x in re.findall(r"[^<>\]]*\bgo(?:es)? here\b[^<>\[]*", re.sub(r"\[\[open:[^\]]*\]\]", "", body))]
    assert not left, (look, left)
    body = cut(body, r'(<section class="(?:call-us|book)")', lambda m: "[[gallery]]" + m[1])
    ink, bgv, hot, on, w = {"flood": ("--ink", "--pale", "--hot", "--on", "--dw"), "house": ("--ink", "--snow", "--amber", "", "--hw"), "dash": ("--ink", "--day", "--hot", "--on", "--hw")}[sc]
    val = lambda n, z: (re.search(re.escape(n) + r":([^;}]+)", css) or [0, z])[1] if n else z  # noqa: E731
    root = (f":root{{--bg:{val(bgv, '#fff')};--ink:{val(ink, '#111')};--hot:{val(hot, '#333')};--on:{val(on, '#2a1503')};--d:{val('--d', 'serif')};--t:{val('--t', 'sans-serif')};--pw:{val(w, '400')};--r:{val('--r', '30px')}}}")
    names = {"flood": lambda: ["flood.css", "water.js", "page.js", "valve.webp", v["wimg"] + ".webp", v.get("things", "float") + ".webp", *(f"{x}-{a}.webp" for x in (v["room"], v["depth"]) for a in ("tall", "wide"))],
             "house": lambda: ["house.css", "house.js", "page.js", "frost.webp", *(f"{x}-{a}.webp" for x in ("cold", "warm") for a in ("tall", "wide"))],
             "dash": lambda: ["dash.css", "dash.js", "page.js", *(f"{var}{x}-{a}" for x, a in (("", "p.webp"), ("", "w.webp"), ("-on", "p.webp"), ("-on", "w.webp"), ("", "p.bin"), ("", "w.bin")))]}[sc]()
    return {"look": look, "trade": trade, "scene": sc, "variant": var, "roots": [root], "bodies": [kit(body)], "bv": [0] * 6, "hero_html": kit(hero), "style": kit(css), "faces": kit("".join(FL.face(k) for k in dict.fromkeys((d, t)))),
            "head": f'<meta name="theme-color" content="{bg}">' + kit(pre) + f'<link rel="stylesheet" href="[[k:{sc}/{sc}.css]]">' + kit(js), "fonts": sorted({FL.FONT[k][0] for k in (d, t)}),
            "files": [f"{sc}/{n}" for n in names], "hero": v["hero"], "per": v.get("per", 0), "ways": {"flood": FL.WAYS, "house": FL.WAYS, "dash": FL.CAR_WAYS}[sc], "faq": {"flood": FL.PLUMB_Q, "house": FL.HEAT_Q, "dash": FL.CAR_Q}[sc],
            "last": {"flood": "Tell us what the water is doing.", "house": "Cold house? Call.", "dash": "Tell us which light is on."}[sc], "said": "revs" if sc == "house" else "said",
            "promises": [p for k, p in (("floor", "The cloth goes down first."), ("msgs", "We send you a picture of what we found."), ("ticket", "You say yes to every line.")) if k in v["order"]]}


FLAGS = {t: [lk for lk in FL.looks_for(t) if lk.split("-")[0] in ("flood", "house", "dash")] for t in ("plumbing", "hvac", "auto")}


def files() -> dict:
    LK.TPL = True
    try:
        out = {f"{lk}-{t}.json": one(lk, t) for t, w in W.TRADES.items() for lk in w["looks"]}
        out.update({f"{lk}-{t}.json": flag(lk, t) for t, x in FLAGS.items() for lk in x})
    finally:
        LK.TPL = False
    out["words.json"] = {"trades": {t: {"one": w["one"], "looks": list(w["looks"]), **({"flags": FLAGS[t]} if FLAGS.get(t) else {}), "faq": w["faq"], "services": w["services"], **({"visit": True, "price": w["price"]} if w.get("visit") else {})} for t, w in W.TRADES.items()}}
    return {k: json.dumps(v, ensure_ascii=False, separators=(",", ":")) + "\n" for k, v in out.items()}


def main(argv) -> int:
    fs, bad = files(), []
    os.makedirs(OUT, exist_ok=True)
    for f, t in fs.items():
        p = os.path.join(OUT, f)
        old = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        if old != t:
            bad.append(f)
            if "--check" not in argv:
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(t)
    print(f"{len(fs)} files, {len(bad)} " + ("out of date" if "--check" in argv else "written"))
    return 1 if bad and "--check" in argv else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
