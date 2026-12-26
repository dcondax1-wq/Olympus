"""Wave 12-26, lane d-bots: the trade sky and idea graveyard hubs (nq/hubs/tradesky.json, graveyard.json).

    python -m tests.test_w26_d_bots            # builders, the published files, the pages, a quick look in a browser
    python -m tests.test_w26_d_bots --static   # without the browser
No network."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(HERE, "tools", "web_public")
sys.path.insert(0, os.path.join(HERE, "tools", "hubs"))
import graveyard_build as gy  # noqa: E402
import tradesky_build as ts  # noqa: E402

BAD = []


def check(name, ok, why=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(why)[:300]))
    if not ok:
        BAD.append(name)


def builders():
    e = gy.entries("intro\n- **2026-12-01 First idea**: lost.\n  more words\n\nnote\n- Second (file `x.py`): 40 variants, luck")
    check("graveyard: one top bullet is one idea, indented lines belong to it", len(e) == 2 and "more words" in e[0], e)
    check("graveyard: the file name in brackets does not change the key", gy.key("An idea (a.py): it lost") == gy.key("An idea (b.py): it lost") != gy.key("Another idea (a.py): it lost"))
    f, c, t, _ = gy.guess("**2026-12-30 ATLAS $50 opening range (x.py)**: PF 0.9, no better than chance")
    check("graveyard: a new idea without a plain name gets a clean one and a cause", c == "L" and not gy.BAD.search(t) and "opening range" in t.lower(), (c, t))
    check("graveyard: versions are read, years are not", gy.versions("12 variants, 1,405 versions") == 1405 and gy.versions("in 2024 tests") == 1, gy.versions("in 2024 tests"))
    a, b = gy.build(), gy.build()
    check("graveyard: same list, same file; the causes add up; dates are dates", a == b and sum(x[2] for x in a["causes"]) == a["n"] == len(a["ideas"]) and all(re.match(r"2026-\d\d-\d\d$", r[3]) for r in a["ideas"]))
    check("graveyard: every idea has a name of its own", len({r[0] for r in a["ideas"]}) == a["n"], [r[0] for r in a["ideas"] if sum(q[0] == r[0] for q in a["ideas"]) > 1])
    d = ts.build()
    check("trade sky: the same replay gives the same file", json.dumps(d) == json.dumps(ts.build()))
    ld = ts.last_day()
    check("trade sky: replayed up to a finished day", re.match(r"20\d\d-\d\d-\d\d$", ld) and json.load(open(ts.OUT, encoding="utf-8"))["asof"] <= ld, ld)
    T = d["t"]
    by = {}
    for r in T:
        by.setdefault(r[0], []).append(r)
    check("trade sky: at most two tries a day and never two at once", all(len(v) <= 2 and all(x[1] + x[2] <= y[1] for x, y in zip(v, v[1:])) for v in by.values()))
    tot = sum(r[5] for r in T)
    best = sum(sorted((r[5] for r in T), reverse=True)[:63])
    check("trade sky: the headline numbers are the trades added up", f"{len(T):,}" in d["one"] and str(round(best)) in d["one"] and str(round(best - tot)) in d["one"], (len(T), tot, best, d["one"]))


def out_flag():
    p = os.path.join(tempfile.mkdtemp(), "x.json")
    for f, a in (("tradesky", ["--stored"]), ("graveyard", [])):
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "tools", "hubs", f + "_build.py"), "--out", p, *a], capture_output=True, timeout=60)
        check(f + ": writes where the nightly run tells it to", os.path.isfile(p) and json.load(open(p, encoding="utf-8"))["id"] == f)


def static():
    for h in ("tradesky", "graveyard"):
        p = os.path.join(WEB, "nq", "hubs", h + ".json")
        d = json.load(open(p, encoding="utf-8"))
        check(h + ".json: id, date, source, under 200 KB", d["id"] == h and re.match(r"\d{4}-\d\d-\d\d$", d["asof"]) and d["src"] and os.path.getsize(p) < 200_000)
        html = open(os.path.join(WEB, "renaissance", "hubs", h + ".html"), encoding="utf-8").read()
        js = open(os.path.join(WEB, "renaissance", "hubs", "s_%s.js" % h), encoding="utf-8").read()
        check(h + ": theme button before the CSS, back link, own scene, poster", html.find("theme.js") < html.find("stylesheet") and 'href="../data.html"' in html and "s_%s.js" % h in html
              and os.path.isfile(os.path.join(WEB, "renaissance", "hubs", "poster-%s.jpg" % h)))
        check(h + ": says what it means, what it cannot tell, the source and that it is simulated", all(x in html for x in ("What it means for NQ", "What it cannot tell you", "Source")) and "imulated" in html + js)
        check(h + ": no web address and no unseeded chance in the scene", "Math.random" not in js and not re.search(r"https?://", js))
        m = re.search(r"(?i:\$\s?\d|\bbalance|\bprofit|\bpayout|\bfunded\b|\baccount|\b(ATLAS|Zlarior|BLITZ|POSEIDON|AEGIS)\b)|\b(LIT|EMA)\b", html + js + json.dumps(d))
        check(h + ": no money, account or bot word", not m, m)


def browser():
    """tests/test_w26_d_bots.mjs: node's playwright (the one that comes with the cloud machine)."""
    r = subprocess.run(["node", os.path.join(HERE, "tests", "test_w26_d_bots.mjs")], capture_output=True, text=True, timeout=90)
    print(r.stdout.strip())
    check("browser part (tests/test_w26_d_bots.mjs)", r.returncode == 0, r.stderr)


if __name__ == "__main__":
    builders()
    out_flag()
    static()
    if "--static" not in sys.argv:
        browser()
    print("ALL PASS" if not BAD else "%d FAILED" % len(BAD))
    sys.exit(1 if BAD else 0)
