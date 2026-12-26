"""Wave 12-26 lane s-allfive: the five-account simulation sees the right trades, can lose accounts, repeats itself, and the report quotes its files.

    python -X utf8 tests/test_w26_s_allfive.py        # a few seconds, no network
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANE = os.path.join(ROOT, "research", "wave26", "s-allfive")
sys.path.insert(0, LANE)
import five as F  # noqa: E402

RES = json.load(open(os.path.join(LANE, "results.json"), encoding="utf-8"))


def test_trades_and_one_position():
    sig = F.signals()
    assert sum(s[3] != "LIT" for s in sig) == 1439 and sum(s[3] == "LIT" for s in sig) == 656
    busy, kept = 0, 0
    for d, a, z, m, usd, risk in sig:                      # rebuilt here on its own: never two trades at once
        if a >= busy:
            busy, kept = z, kept + 1
    assert kept == sum(len(v) for v in F.by_day(sig, F.LA).values())


def test_size_never_over_the_limits():
    x = F.opened("Z50", {"Z50": (0.0, -2000.0)})
    q = [t[0] / -100.0 for t in F.sized(x, [(-100.0, -100.0, 100.0)], 500.0, 0.4)]
    assert q == [5]                                        # $500 plan risk at $100 a micro
    x.floor = x.bal - 150.0
    assert not list(F.sized(x, [(-100.0, -100.0, 100.0)], 500.0, 0.4)) and x.skips == 1   # $100 is over 60% of $150


def test_accounts_can_die_and_runs_repeat():
    """amendment 1: only losing days must lose all five; only flat days must lose none"""
    n, st = 3, F.state()
    idx = dict.fromkeys(F.ACC, [d % n for d in range(F.DAYS)])
    bad = {m: [((-60.0, -60.0, 60.0),)] * n for m in (F.L, F.LA, F.A3)}
    assert len(F.life(F.SPLITS["P0"], bad, st, idx)[2]) == 5
    a = F.life(F.SPLITS["P0"], bad, st, idx)
    assert a == F.life(F.SPLITS["P0"], bad, st, idx)
    assert F.life(F.SPLITS["P0"], {m: [()] * n for m in bad}, st, idx)[2] == []


def test_same_month():
    assert F.close_pair([5, 25]) and not F.close_pair([5, 26]) and not F.close_pair([5]) and not F.close_pair([1, 5, 40], 3)


def test_report_and_ledger_match_the_files():
    rep = open(os.path.join(LANE, "REPORT.md"), encoding="utf-8").read()
    for s in F.SPLITS:
        for w in F.WORLDS:
            q = RES["splits"][s][w]
            assert f"${q['score']:,}, {q['lost_mean']:.1f}" in rep, (s, w, q["score"], q["lost_mean"])
    red = json.load(open(os.path.join(LANE, "redraw.json")))["vs_P0"]["P6"]
    for w in F.WORLDS:
        assert f"+${red[w]['usd']} (" in rep
    real = json.load(open(os.path.join(LANE, "realsize.json")))
    assert not any(real["win"].values()) and "0 of 10 versions win" in rep
    for n, v, label in (("Zlarior B50", "CODED", "50K, today"), ("Zlarior B50", "ROOM30", "50K, 30% room share"), ("Zlarior 25K #2", "SKIP30", "25K #2, skip when 1 contract is over 30%")):
        q = [real["rows"][f"{s}|{n}|{v}"]["63"] for s in ("2026H1", "2026H2", "2021-25")]
        assert f"| {label} | " + " | ".join(f"{x['pass']} / {x['lost']}" for x in q) + " |" in rep
    led = json.load(open(os.path.join(ROOT, "research", "wave1226", "s-allfive.json"), encoding="utf-8"))
    assert led["done"] and all(os.path.exists(os.path.join(ROOT, i["p"])) for i in led["items"])


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
