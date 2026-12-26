"""Wave 12-26, lane d-crypto: the cryptopulse and dollar hubs (nq/hubs/cryptopulse.json, dollar.json).

    python -m tests.test_w26_d_crypto            # the little statistics by hand, both builders offline, the pages, a quick look in a browser
    python -m tests.test_w26_d_crypto --static   # without the browser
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
import cross_core as cc  # noqa: E402
import cryptopulse_build as cp  # noqa: E402
import dollar_build as dl  # noqa: E402

BAD = []


def check(name, ok, why=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(why)[:300]))
    if not ok:
        BAD.append(name)


def load(h):
    return json.load(open(os.path.join(WEB, "nq", "hubs", h + ".json"), encoding="utf-8"))


def builders():
    s = cc.same_way([1, 1, -1, 0, 1], [2, -1, -3, 5, 1])
    check("same way: flat days are left out, luck comes from how often each rises", s["n"] == 4 and s["hit"] == 0.75 and s["base"] == 0.5, s)
    a = cc.after([True, True, False, True], [0.01, -0.02, 0.03, float("nan")])
    check("after: a day with no next day is not counted", a["n"] == 2 and a["up"] == 0.5 and a["avg"] == -0.5 and a["bn"] == 3, a)
    h = {int(pd.Timestamp("2026-07-01 15:00", tz="America/New_York").timestamp()): 7.0, int(pd.Timestamp("2026-01-05 15:00", tz="America/New_York").timestamp()): 9.0}
    check("4 PM New York is the close of the 3 PM hour, summer and winter", cp.at(h, "2026-07-01", 16) == 7 and cp.at(h, "2026-01-05", 16) == 9)
    b = cc.bars()
    q = cc.nq_marks(b, 960)
    raw = b[(b["day"] == q.index[-1]) & (b["m"] == 955)]
    check("NQ at 4 PM is the close of the 3:55 bar; the newest price needs no roll gap", q["c"].iat[-1] == raw["close"].iat[0] and q["p"].iat[-1] == q["c"].iat[-1] and q["p"].iat[0] != q["c"].iat[0])
    w, r2 = dl.fit(np.array([[1., 0.], [2., 1.], [3., 5.], [4., 2.]]), np.array([3., 4., 2., 7.]) * 0 + np.array([1., 2., 3., 4.]) * 2 + 1)
    check("the fit finds a straight line", abs(w[0] - 2) < 1e-9 and abs(w[1]) < 1e-9 and r2 > 0.999999, (w, r2))

    d = load("cryptopulse")
    f = cp.build({r[0]: r[1:] for r in d["marks"]}, d["read"])
    check("cryptopulse: saved prices give the same file", json.loads(json.dumps(f))["days"] == d["days"] and f["now"] == d["now"] and f["weekend"] == d["weekend"])
    m = pd.DataFrame(d["marks"]).set_index(0)
    j = q.join(m[[1]], how="inner")
    j = j[j[1].notna()]
    r = pd.DataFrame({"n": j["c"].diff() / j["p"].shift(1), "b": j[1].pct_change()}).loc[:d["asof"]].tail(30)
    check("cryptopulse: today's match, worked out a second way", abs(np.corrcoef(r["n"], r["b"])[0, 1] - d["now"]["btc"]) < 0.006, np.corrcoef(r["n"], r["b"])[0, 1])
    check("cryptopulse: a weekend ends on a Sunday and both halves add up", all(pd.Timestamp(x[0]).weekday() == 6 for x in d["weekend"]["pts"]) and sum(x[2] for x in d["weekend"]["half"]) == d["weekend"]["n"])

    t0 = int(pd.Timestamp("2026-06-01 09:00", tz="America/New_York").timestamp())
    x = np.random.default_rng(1).normal(0, 0.004, 1200)
    fake = pd.DataFrame({"time": [t0 + 3600 * i + 3300 for i in range(1200)], "close": 20000 * np.cumprod(1 + np.r_[0, x[:-1]]), "off": 0.0})
    coin = {t0 + 3600 * i: float(v) for i, v in enumerate(50000 * np.cumprod(1 + x))}
    ld = cp.lead({"btc": coin, "eth": coin}, fake)
    check("who moves first: a made-up market that copies bitcoin an hour late is caught, the right way round", ld["btc"] > 0.99 and abs(ld["nq"]) < 0.1 and abs(ld["same"]) < 0.1, ld)
    check("cryptopulse: the published hours hold no lead either way", max(abs(d["lead"]["btc"]), abs(d["lead"]["nq"])) < 0.05, d["lead"])

    e = load("dollar")
    g = dl.build(*dl.levels(e, True))
    check("dollar: saved prices give the same file", json.loads(json.dumps(g))["days"] == e["days"] and g["f"] == e["f"])
    L = e["days"][-1]
    p = pd.DataFrame(e["px"]).set_index(0)
    n = cc.nq_marks(b, 720).join(p, how="inner").loc[:L[0]].tail(21)
    check("dollar: the 20-day moves are the real ones", abs((n[1].iat[-1] / n[1].iat[0] - 1) * 100 - L[9]) < 0.1 and abs((n["c"].iat[-1] - n["c"].iat[0]) / n["p"].iat[0] * 100 - L[8]) < 0.5, (L, n[1].iat[-1] / n[1].iat[0]))
    check("dollar: the sentence names the hardest pull", ["dollar", "yen", "oil"][int(np.argmax(np.abs(L[4:7])))] in e["one"].split(".")[0].lower(), e["one"])


def static():
    for h, src in (("cryptopulse", "Coinbase"), ("dollar", "Federal Reserve")):
        p = os.path.join(WEB, "nq", "hubs", h + ".json")
        d = load(h)
        check(h + ".json: id, date, source, under 200 KB", d["id"] == h and re.match(r"\d{4}-\d\d-\d\d$", d["asof"]) and src in d["src"] and os.path.getsize(p) < 200_000)
        html = open(os.path.join(WEB, "renaissance", "hubs", h + ".html"), encoding="utf-8").read()
        js = open(os.path.join(WEB, "renaissance", "hubs", "s_%s.js" % h), encoding="utf-8").read()
        check(h + ": theme button before the CSS, back link, own scene, poster", html.find("theme.js") < html.find("stylesheet") and 'href="../data.html"' in html and "s_%s.js" % h in html
              and os.path.isfile(os.path.join(WEB, "renaissance", "hubs", "poster-%s.jpg" % h)))
        check(h + ": says what it means, what it cannot tell, and the source", all(x in html for x in ("What it means for NQ", "What it cannot tell you", "Source")))
        check(h + ": no web address and no unseeded chance in the scene", "Math.random" not in js and not re.search(r"https?://", js))
        check(h + ": no money, account or bot word", not re.search(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bfunded\b|\baccount|\b(LIT|ATLAS|Zlarior)\b", html + json.dumps(d), re.I))


def browser():
    """tests/test_w26_d_crypto.mjs: node's playwright (the one that comes with the cloud machine)."""
    r = subprocess.run(["node", os.path.join(HERE, "tests", "test_w26_d_crypto.mjs")], capture_output=True, text=True, timeout=90)
    print(r.stdout.strip())
    check("browser part (tests/test_w26_d_crypto.mjs)", r.returncode == 0, r.stderr)


if __name__ == "__main__":
    builders()
    static()
    if "--static" not in sys.argv:
        browser()
    print("ALL PASS" if not BAD else "%d FAILED" % len(BAD))
    sys.exit(1 if BAD else 0)
