"""Wave 12-26, lane d-profile: the skyline and magnets hubs (nq/hubs/skyline.json, magnets.json).

    python -m tests.test_w26_d_profile            # builders against hand-made bars, the published files, the pages, a quick look in a browser
    python -m tests.test_w26_d_profile --static   # without the browser
No network."""
import json
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(HERE, "tools", "web_public")
sys.path.insert(0, os.path.join(HERE, "tools", "hubs"))
import magnets_build as mg  # noqa: E402
import price_core as pc  # noqa: E402
import skyline_build as sk  # noqa: E402

BAD = []


def check(name, ok, why=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(why)[:300]))
    if not ok:
        BAD.append(name)


def builders():
    i, k, v = sk.spread(np.array([90.0, 150.0, 200.0]), np.array([210.0, 150.0, 300.0]), np.array([120.0, 7.0, 10.0]), 100)
    got = {}
    for a, b, c in zip(i, k, v):
        got[(int(a), int(b))] = round(float(c), 6)
    check("a bar's volume splits by how much of its range lies in each block", got[(0, 0)] == 10 and got[(0, 1)] == 100 and got[(0, 2)] == 10, got)
    check("a bar with no range keeps all its volume in one block", got[(1, 1)] == 7, got)
    check("no volume is lost", abs(v.sum() - 137) < 1e-9, v.sum())
    H, L = np.array([10., 12., 15., 11.]), np.array([8., 9., 13., 9.])
    check("came back = the first later session that trades at the price", mg.wait(H, L, 1, 10.0) == 1 and mg.wait(H, L, 2, 10.0) == 2 and mg.wait(H, L, 1, 20.0) is None)
    b = pc.load()
    r = json.load(open(os.path.join(HERE, "data", "NQ_rolls.json"), encoding="utf-8"))["rolls"]
    check("printed price: newest bar untouched, oldest bar minus every roll", b["off"].iat[-1] == 0 and abs(b["off"].iat[0] - sum(x["gap"] for x in r)) < 1e-6)
    fresh_s, fresh_m = sk.build(), mg.build()
    for nm, f in (("skyline", fresh_s), ("magnets", fresh_m)):
        again = json.loads(json.dumps(sk.build() if nm == "skyline" else mg.build()))
        check(nm + ": the same bars give the same file", again == json.loads(json.dumps(f)))
    s = fresh_s
    tot = sum(x[1] for x in s["total"])
    want = float(b["vol"].sum()) / 1e6
    check("skyline: the five-year row holds all the volume", abs(tot - want) / want < 0.002, (tot, want))
    check("skyline: the price now is a block that has traded", any(x[0] == int(s["now"] // 100) for x in s["total"]))
    m = fresh_m
    g = m["grid"]
    check("magnets: a farther price is never more likely, a longer wait never less", all(all(a[j] >= z[j] for j in range(3)) for q in ("up", "dn") for a, z in zip(g[q], g[q][1:]))
          and all(x[0] <= x[1] <= x[2] for q in ("up", "dn") for x in g[q]))
    d = pc.sessions(b)
    lv = [o for o in m["open"] if o["k"] in ("high", "low")]
    check("magnets: every listed level really is untouched", all(not ((d["l"].values[o["t"] + 1:] <= o["px"]) & (d["h"].values[o["t"] + 1:] >= o["px"])).any() for o in lv) and lv)
    same = abs(m["pool"][1][1] - m["pool"][1][2]) <= m["pm"]
    check("magnets: the headline says what the test found", ("no more often than" in m["one"]) == same, m["one"])


def static():
    for h in ("skyline", "magnets"):
        p = os.path.join(WEB, "nq", "hubs", h + ".json")
        d = json.load(open(p, encoding="utf-8"))
        check(h + ".json: id, date, source, under 200 KB", d["id"] == h and re.match(r"\d{4}-\d\d-\d\d$", d["asof"]) and d["src"] and os.path.getsize(p) < 200_000)
        html = open(os.path.join(WEB, "renaissance", "hubs", h + ".html"), encoding="utf-8").read()
        js = open(os.path.join(WEB, "renaissance", "hubs", "s_%s.js" % h), encoding="utf-8").read()
        check(h + ": theme button before the CSS, back link, own scene, poster", html.find("theme.js") < html.find("stylesheet") and 'href="../data.html"' in html and "s_%s.js" % h in html
              and os.path.isfile(os.path.join(WEB, "renaissance", "hubs", "poster-%s.jpg" % h)))
        check(h + ": says what it means, what it cannot tell, and the source", all(x in html for x in ("What it means for NQ", "What it cannot tell you", "Source")))
        check(h + ": no web address and no unseeded chance in the scene", "Math.random" not in js and not re.search(r"https?://", js))
        check(h + ": no money, account or bot word", not re.search(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bfunded\b|\baccount|\b(LIT|ATLAS|Zlarior)\b", html + json.dumps(d), re.I))


def browser():
    """tests/test_w26_d_profile.mjs: node's playwright (the one that comes with the cloud machine)."""
    r = subprocess.run(["node", os.path.join(HERE, "tests", "test_w26_d_profile.mjs")], capture_output=True, text=True, timeout=90)
    print(r.stdout.strip())
    check("browser part (tests/test_w26_d_profile.mjs)", r.returncode == 0, r.stderr)


if __name__ == "__main__":
    builders()
    static()
    if "--static" not in sys.argv:
        browser()
    print("ALL PASS" if not BAD else "%d FAILED" % len(BAD))
    sys.exit(1 if BAD else 0)
