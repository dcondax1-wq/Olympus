"""v-paper (12-26): the Kalshi and meme coin pages and code stay paper only and never read as advice. No network, no browser, under 10 s.

    python -X utf8 tests/test_w26_v-paper.py
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
W = os.path.join(ROOT, "tools", "web_public")


def rd(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as fh:
        return fh.read()


def files(top, ext):
    for d, _, fs in os.walk(os.path.join(ROOT, top)):
        for f in fs:
            if f.endswith(ext) and "__pycache__" not in d and os.sep + "tests" not in d:
                yield os.path.relpath(os.path.join(d, f), ROOT)


def node(code):
    r = subprocess.run(["node", "--input-type=module", "-e", code], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=40)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_no_path_to_an_order():
    bad = re.compile(r"KALSHI-ACCESS|/portfolio|PRIVATE KEY|private_key|engine\.kalshi_live|kalshi_live import|eth_send|signTransaction|sendTransaction|secretKey|"
                     r"window\.(solana|ethereum)|wallet-adapter|quote-api\.jup|sendRawTransaction", re.I)
    hits = []
    for top in ("kalshilab", "memelab", "research/kalshi26", "research/memelab", "tools/web_public/kalshilab", "tools/web_public/memelab"):
        hits += [f for f in files(top, (".py", ".js", ".mjs", ".html")) if bad.search(rd(f))]
    assert not hits, hits
    from kalshilab.execution import Executor
    assert Executor(env={"KALSHILAB_LIVE": "1"}, cfg={"live": True, "policy": {}}, folder=os.devnull + "x").why_off().startswith("no order transport")
    for f in files("kalshilab", ".py"):                       # nobody hands the executor a transport
        assert not re.search(r"Executor\([^)]*transport", rd(f)), f


def test_pages_send_nothing():
    for app in ("kalshilab", "kalshi", "kalshicity", "dionysus", "sibyl", "memelab"):
        for f in files("tools/web_public/" + app, (".js", ".html")):
            s = rd(f)
            assert not re.search(r"method:\s*['\"](POST|PUT|DELETE)|sendBeacon|new WebSocket", s), f


def test_no_words_that_tell_somebody_to_bet():
    app, city, jarvis = rd("tools/web_public/kalshilab/js/app.js"), rd("tools/web_public/kalshicity/kalshicity.js"), rd("tools/web_public/jarvis/kalshi-brain.js")
    assert "'Buy the set'" not in app and "Price to buy now" not in app and "TRADE: 'Trade'" not in app and "Not advice to bet" in app
    assert "worth a stake" not in city and "deserve a stake" not in city
    assert "quarter-Kelly stake" not in jarvis and "best proven edge" not in jarvis and "right real bet today is $0" in jarvis
    assert "Next live bet<" not in rd("tools/web_public/kalshi/index.html") and "Real-money legs" not in rd("tools/web_public/kalshi/kcloud.js")
    assert "not advice to bet" in rd("tools/web_public/kalshi/index.html")
    assert "look proven" not in rd("tools/web_public/dionysus/dionysus.js")       # that count was only "30 or more bets"
    out = node("const C = await import('./tools/web_public/kalshicity/cityfeed.js'); console.log(JSON.stringify([C.plainWord('x: DO MORE'), C.ADVICE.do_more.word]))")
    assert out == ["x: looked good, not proven", "LOOKED GOOD"], out


def test_the_clock_is_judged_on_days_after_it_was_found():
    """k8.json's `since` = the recorded tape after Nov 18, and the red team's own count of the same days."""
    from tools import kalshi_k8_feed as F
    j = json.loads(rd("tools/web_public/kalshi/k8.json"))
    rows = [r for r in F.bets() if r["day"] >= F.FOUND]
    live = {x["id"] for x in j["legs"] if x["live"]}
    s, mine = j["pool"]["since"], [r for r in rows if r["leg"] in live and str(r["day"]) <= j["through"]]
    assert (s["n"], s["won"]) == (len(mine), sum(r["won"] for r in mine))
    p = os.path.join("research", "kalshi26", "k-red", "clock_tape.json")
    if j["through"] == "2026-12-18" and os.path.exists(os.path.join(ROOT, p)):
        red = json.loads(rd(p))["base"]["after Nov 19-Dec 18"]
        assert (red["n"], red["won"], red["days"]) == (s["n"], round(s["rate"], 3), s["days"])
    for x in j["legs"]:
        assert x["since"]["rate_lo"] < x["since"]["rate"] < x["since"]["rate_hi"]
    k = node("const C = await import('./tools/web_public/dionysus/dionysuscore.js'); const fs = await import('node:fs');"
             "const j = JSON.parse(fs.readFileSync('tools/web_public/kalshi/k8.json', 'utf8')); console.log(JSON.stringify(C.k8Panel(j, 1798300000000)))")
    assert [L["fair"] for L in k["legs"]] == [round(x["since"]["fair_c"]) for x in j["legs"] if x["live"]]
    assert ("can still be luck" in k["luck"]) == (100 * s["rate_lo"] <= s["avg_c"] + 100 * s["rate"] - s["fair_c"])


def test_a_range_that_touches_zero_is_not_level_3():
    out = node("const K = await import('./tools/web_public/kalshilab/js/desks.js'); const s = { id: 'a', level: 3 }, r = (lo) => ({ cents: 8, lo, hi: 20, price: .54, check: '' });"
               "console.log(JSON.stringify([K.rebuilt(s, r(-2)).level, K.rebuilt(s, r(1)).level]))")
    assert out == [2, 3], out
    from kalshilab.strategies.metals_clock import MetalsClock
    assert MetalsClock.level == 2


def test_no_sale_tested_is_never_a_clean_answer():
    if not os.path.exists(os.path.join(ROOT, "memelab", "safe", "score.py")):
        return
    from memelab.safe import score as S
    r = S.rules()
    clean = {x["fact"]: (not x["tiers"][0]["v"]) if x["tiers"][0]["op"] == "is" else (0 if x["tiers"][0]["op"] == "gte" else 1e9) for x in r["rules"]}
    assert S.score(clean, r)["level"] == "none"
    clean.pop("cannot_sell")
    assert S.score(clean, r)["level"] == r["thin"]["id"]
    page = os.path.join(W, "memelab", "js", "score.js")
    if os.path.exists(page):
        assert rd("memelab/safe/score.js") == rd("tools/web_public/memelab/js/score.js"), "the page carries an old copy of the score"
    out = node("const { score } = await import('./memelab/safe/score.js'); const fs = await import('node:fs'); const r = JSON.parse(fs.readFileSync('memelab/safe/rules.json', 'utf8'));"
               f"console.log(JSON.stringify(score({json.dumps(clean)}, r).level))")
    assert out == r["thin"]["id"]


def test_the_meme_page_headline_recounted_from_raw_rows():
    """Base: every coin with $100 or more in the pool at one minute old; nothing left a day later = $0. Counted here without the lane's own code."""
    p, m = os.path.join(ROOT, "memelab", "odds", "cohorts", "base.jsonl"), os.path.join(W, "memelab", "data", "money.json")
    if not (os.path.exists(p) and os.path.exists(m)):
        return
    robot = re.search(r'ROBOT = "(\w+)"', rd("memelab", "desk_build.py")).group(1)
    n = zero = 0
    for line in open(p, encoding="utf-8"):
        r = json.loads(line)
        looks = {x["t"] - r["pool"]["created"]: x for x in r["looks"] if x.get("t")}
        a = looks.get(60)
        if r.get("hook") == robot or not a or not a.get("price") or (a.get("liq") or 0) < 100:
            continue
        n, day = n + 1, looks[min(k for k in looks if k >= 86400)]
        zero += day.get("found") is False or (day.get("liq") or 0) < 100
    shown = next(r for k in json.loads(rd("tools/web_public/memelab/data/money.json"))["kinds"] if k["id"] == "base" for r in k["rows"] if r["after_s"] == 86400)
    assert n == shown["n"] and abs(zero - shown["zero"]) <= 2 and shown["median"] == 0, (n, zero, shown)


if __name__ == "__main__":
    bad = 0
    for n, f in list(globals().items()):
        if n.startswith("test_") and callable(f):
            try:
                f()
                print("[PASS]", n)
            except Exception as e:  # noqa: BLE001
                bad += 1
                print("[FAIL]", n, type(e).__name__, str(e)[:400])
    sys.exit(1 if bad else 0)
