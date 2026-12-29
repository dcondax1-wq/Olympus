"""New hubs of night 12-28: Money soon, Small accounts, Bitcoin clock, The pull (metals and oil).

    python -X utf8 -m tests.test_newhubs_1228             # builders on made-up data, the files, then each page in a browser
    python -X utf8 -m tests.test_newhubs_1228 --static    # no browser

Builders: a planted pattern is found, pure noise is not; an ended offer goes; no town, map point or private word leaves; a dead source keeps the last file.
Pages: the file's own numbers are on the page, a tap opens the thing under the finger, the slider moves, no file = the honest empty state."""
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import btcclock_build as B  # noqa: E402
import cash_build as C  # noqa: E402
import metals_build as M  # noqa: E402
import smallacct_build as S  # noqa: E402

IDS = [h for h in ("btcclock", "metals", "cash", "smallacct") if os.path.isfile(os.path.join(WEB, "nq", "hubs", h + ".json"))]
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(why)[:300]), flush=True)


def candles(days, lift=0.0, hour=17, seed=1):
    rng = np.random.default_rng(seed)
    t = np.arange(1514764800, 1514764800 + days * 86400, 3600)
    h = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York").hour
    r = rng.normal(0, 0.5, len(t)) + np.where(h == hour, lift, 0)
    return pd.DataFrame({"t": t, "c": 1000 * np.cumprod(1 + r / 100)})


def offer(**k):
    return {"id": "x", "name": "Shifts near Frederick (app)", "kind": "work", "usd30_likely": 100, "usd60_likely": 300, "days_to_cash": 10, "chance_pct": 50, "steps": ["Call the Frederick office"], "risk": "none",
            "source": [{"u": "https://a.example/jobs/frederick", "checked": "2026-12-28"}, {"u": "https://b.example/points/39.4143,-77.4105", "checked": "2026-12-28"}, {"u": "javascript:alert(1)"}], **k}


def static():
    B.REPS, B.SPLIT, keep = 400, "2019-07-01", (B.REPS, B.SPLIT)
    s, n = B.study(candles(1000, 0.12)), B.study(candles(1000))
    B.REPS, B.SPLIT = keep
    check("clock: a planted hour is found, and only that one", [q["h"] for q in s["hours"] if q["real"]] == [17], [q["h"] for q in s["hours"] if q["real"]])
    check("clock: pure noise beats luck nowhere", not any(q["real"] for q in n["hours"] + n["week"] + n["after"]))
    check("clock: 24 hours, 7 x 24 cells, all counted", len(s["hours"]) == 24 and [len(r) for r in s["cells"]] == [24] * 7 and sum(q["n"] for q in s["hours"]) == s["n_hours"])
    check("metals: rank uses only the past", M.ranks(list(range(200)))[-1] == 100 and M.ranks([5] * 155 + [1])[-1] == 1 and M.ranks([1] * 10)[-1] is None)
    check("metals: month sums over a new year", M.add("2026-11", 2) == "2027-01" and M.add("2026-01", -12) == "2025-01")
    d = C.build({"rows": [offer(), offer(id="old", deadline="2026-12-01"), offer(id="chase-175"), offer(id="chase-400", usd60_likely=500)]}, "2026-12-29")
    txt = json.dumps(d)
    check("cash: no town, map point or odd link leaves", not re.search(r"frederick|39\.41|javascript", txt, re.I), txt)
    check("cash: an ended offer is gone", [r["id"] for r in d["rows"]] == ["x", "chase-175", "chase-400"] and d["closed"])
    check("cash: weighed by chance, one bank counts once", d["w60"] == 150 + 250, d["w60"])
    w = {e: {"pass_pct": p, "first_payout_pct": 5.0, "back_per_dollar": b} for e, p, b in (("full", 40, 2.0), ("half", 20, 1.2), ("none", 10, 0.6))}
    acc = {"id": "a", "name": "A 25K", "kind": "futures prop", "price_usd": 50, "fees_note": "Once", "days_med": 9, "back_per_dollar": 1.2, "verdict": "best", "why": "w", "three_ways": {"all": w, "2025-26": w}, "source": [{"t": "Rules", "u": "https://a.example/x", "checked": "2026-12-28"}]}
    gift = {**{k: v for k, v in acc.items() if k != "three_ways"}, "id": "g", "name": "Bank gift", "fees_note": "No trade needed", "kind": "own money", "sure_usd": 100, "ends": "2027-01-08"}
    flip = {**gift, "id": "c", "kind": "crypto prop", "sure_usd": None, "ends": None, "back_per_dollar": 2.4}
    d = S.build({"rows": [flip, gift, acc]}, "2026-12-29")
    check("small: only our own tested trades become coins, coin flips stay apart", [r["id"] for r in d["rows"]] == ["a"] and d["more"][-1]["rows"][0]["v"] == "coin flips only")
    check("small: an ended offer leaves the sentence and the list", "Surer" in d["one"] and "Surer" not in S.build({"rows": [flip, gift, acc]}, "2027-01-09")["one"])
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, "o.json")
        open(out, "w").write("{}")
        check("cash, small: no input keeps the last file", C.main(["--src", os.path.join(t, "none"), "--out", out]) == 0 and S.main(["--src", os.path.join(t, "none"), "--out", out]) == 0 and open(out).read() == "{}")
    night = open(os.path.join(ROOT, "tools", "hubs", "nightly.py"), encoding="utf-8").read()
    for h in IDS:
        raw = open(os.path.join(WEB, "nq", "hubs", h + ".json"), encoding="utf-8").read()
        j = json.loads(raw)
        check(h + ": file has id, date, source, no sample rows, under 60 KB", j.get("id") == h and re.match(r"\d{4}-\d\d-\d\d", j["asof"]) and j["source"] and not j.get("sample") and len(raw) < 60000)
        check(h + ": nothing private in the file", not re.search(r"frederick|hagerstown|baltimore|@gmail|Zlarior|ATLAS|\bLIT\b", raw, re.I if h == "cash" else 0))
        check(h + ": nightly runs it, poster on disk", '"%s"' % h in night and os.path.isfile(os.path.join(WEB, "renaissance", "hubs", "poster-%s.jpg" % h)))
        js = open(os.path.join(WEB, "renaissance", "hubs", "s_%s.js" % h), encoding="utf-8").read()
        check(h + ": no unseeded random, no markup from data", "Math.random" not in js and "innerHTML" not in js)


def browser():
    """the pages, in the browser that is on the machine (node Playwright: every cloud box has it, not every Python does)"""
    r = subprocess.run(["node", os.path.join(ROOT, "tests", "newhubs_1228.cjs"), ",".join(IDS)], capture_output=True, text=True, encoding="utf-8", timeout=600)
    got = 0
    for ln in r.stdout.splitlines():
        m = re.match(r"\[(PASS|FAIL)\] (.*?)(?: :: (.*))?$", ln)
        if m:
            got += 1
            check(m[2], m[1] == "PASS", m[3] or "")
    check("browser: every page was checked", got == 7 * len(IDS), r.stderr or got)


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    print("%d of %d passed" % (sum(RES), len(RES)))
    sys.exit(0 if all(RES) else 1)
