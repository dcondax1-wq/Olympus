"""The 12-26 wave's data hubs together: every hub of tests/w26_hubs.json that is in this checkout is whole, honest and wired. Fast, no network.

    python -X utf8 -m tests.test_w26_d_all            (the pictures and the screens: node tests/w26_hub_look.cjs all)
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REN = os.path.join(ROOT, "tools", "web_public", "renaissance")
HUB, OUT = os.path.join(REN, "hubs"), os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
PHONE_ONLY = {"lifemap", "streaks", "closemath", "evals"}          # nothing to build at night: the phone's own numbers, or his sliders
RES = []


FILE = {"heartbeat": "nqbeat"}      # the data file has another name: heartbeat.json is the PC's private file


def check(name, ok, why=""):
    RES.append(bool(ok))
    print(("[ok] " if ok else "[FAIL] ") + name + ("" if ok else "  -> " + str(why)[:400]))


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


def main() -> int:
    rows = json.loads(read(ROOT, "tests", "w26_hubs.json"))
    here = [h["id"] for h in rows if os.path.isfile(os.path.join(HUB, h["id"] + ".html"))]
    left = [h["id"] for h in rows if h["id"] not in here]
    print(f"{len(here)} of {len(rows)} hubs here" + (f"; not here: {', '.join(left)}" if left else ""))
    # by its page, not its id: "economy" was already the name of a hub without a 3D page (its new one is economy-3d)
    reg = {h["href"][len("renaissance/hubs/"):-5]: h for h in json.loads(read(REN, "intel", "registry.json"))["hubs"] if h.get("href", "").startswith("renaissance/hubs/")}
    spec = importlib.util.spec_from_file_location("nightly", os.path.join(ROOT, "tools", "hubs", "nightly.py"))
    sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
    N = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(N)
    nightly = dict(N.DATA_HUBS)
    check("nothing half in: a hub that is not here is in no list", not [i for i in left if reg.get(i, {}).get("href", "").endswith(f"hubs/{i}.html")])
    for i in here:
        html, f = read(HUB, i + ".html"), []
        js = "".join(read(HUB, x) for x in os.listdir(HUB) if x == f"s_{i}.js" or re.match(rf"{i}[\w-]*\.js$", x))
        if not js:
            f.append("no scene file")
        poster = os.path.join(HUB, f"poster-{i}.jpg")
        if not os.path.isfile(poster) or not 4000 < os.path.getsize(poster) < 61440:
            f.append("poster missing or too big")
        if 'theme.js?v=' not in html:
            f.append("no light / dark switch")
        if re.search(r"""(?:src|href)=["']https?://""", html):
            f.append("something loads from outside")
        if re.search(r"blitz", html + js, re.I):
            f.append("the hidden bot is named")
        p = os.path.join(OUT, FILE.get(i, i) + ".json")
        if os.path.isfile(p):
            raw = read(p)
            try:
                d = json.loads(raw, parse_constant=lambda c: f.append("the data has " + c))
            except ValueError as e:
                d = {}
                f.append(f"data does not read: {e}")
            if os.path.getsize(p) > 200 * 1024:
                f.append(f"data {os.path.getsize(p) // 1024} KB, over 200")
            if not d:
                f.append("data is empty")
            if re.search(r"\bblitz\b|\b[a-z][\w.]+@[a-z][\w-]+\.(com|net|org|io|edu|gov)\b", raw, re.I):
                f.append("the data names the hidden bot or an address")
            if not re.search(r'"(source|sources|src)"', raw):
                f.append("the data says no source")
            if not N.valid_hub(p, FILE.get(i, i)):
                f.append("the nightly would refuse this data (its id must be its own)")
        elif i not in PHONE_ONLY:
            f.append("no data file")
        b = nightly.get(FILE.get(i, i))
        if os.path.isfile(os.path.join(ROOT, "tools", "hubs", i + "_build.py")) and not (b and os.path.isfile(os.path.join(ROOT, "tools", "hubs", b))):
            f.append("its builder is not in the nightly")
        r = reg.get(i)
        if not r:
            f.append("not in intel/registry.json")
        elif not (r["name"] and r["line"] and r.get("href") == f"renaissance/hubs/{i}.html" and r.get("img") == f"renaissance/hubs/poster-{i}.jpg"):
            f.append("its registry row is not whole")
        check(i, not f, "; ".join(f))
    posters = {}
    for i in here:
        p = os.path.join(HUB, f"poster-{i}.jpg")
        if os.path.isfile(p):
            with open(p, "rb") as fh:
                posters.setdefault(hash(fh.read()), []).append(i)
    check("no two hubs share a picture", not [v for v in posters.values() if len(v) > 1], [v for v in posters.values() if len(v) > 1])
    print(f"{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
