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


def files() -> dict:
    LK.TPL = True
    try:
        out = {f"{lk}-{t}.json": one(lk, t) for t, w in W.TRADES.items() for lk in w["looks"]}
    finally:
        LK.TPL = False
    out["words.json"] = {"trades": {t: {"one": w["one"], "looks": list(w["looks"]), "faq": w["faq"], "services": w["services"], **({"visit": True, "price": w["price"]} if w.get("visit") else {})} for t, w in W.TRADES.items()}}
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
