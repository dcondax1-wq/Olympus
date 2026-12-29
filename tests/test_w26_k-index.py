"""k-index lane: nothing from after the decision leaks in, prices are real asks, the watcher never sizes. No network, a few seconds."""
import datetime as dt
import json
import math
import os
import sys
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LANE = os.path.join(ROOT, "research", "kalshi26", "k-index")
sys.path[:0] = [ROOT, LANE]
import model as M  # noqa: E402
import study as S  # noqa: E402
from kalshilab.strategies import k_index_moves as W  # noqa: E402

ET = ZoneInfo("America/New_York")


def test_width_uses_only_bars_before_the_decision():
    X, V, mv = M.feats("ES", 168, 192)
    days, P, _ = M.grid("ES")
    i = len(days) - 5
    P2 = P.copy(); P2[i, 169:] *= 1.05; P2[i + 1:] *= 1.2        # another future
    keep = M.grid
    M.feats.cache_clear(); M.grid = lambda s: (days, P2, keep(s)[2])
    try:
        assert np.allclose(M.feats("ES", 168, 192)[0][i], X[i], equal_nan=True)
    finally:
        M.grid = keep; M.feats.cache_clear()


def test_basis_only_from_earlier_prints():
    T, B = M._pr("NQ")
    j = len(T) // 2
    assert M.basis("NQ", T[j], "last") == B[j - 1]               # not the print of the settle itself


def test_fit_stops_before_2026():
    assert M.CUT == "2026-01-01" and all(len(M.fit("NQ", s, 192)[2]) <= sum(d < M.CUT for d in M.grid("NQ")[0]) for s in (168, 180))


def test_odds_add_to_one_and_ladder_falls():
    ct = int(dt.datetime(2026, 9, 16, 16, tzinfo=ET).timestamp()); t = ct - 7200; lv = M.level("ES", t)
    edge = [lv + 25 * i for i in range(-6, 7)]
    parts = [M.odds("ES", t, ct, None, edge[0])[0]] + [M.odds("ES", t, ct, a, b)[0] for a, b in zip(edge, edge[1:])] + [M.odds("ES", t, ct, edge[-1], None)[0]]
    assert abs(sum(parts) - 1) < 1e-9 and min(parts) >= 0
    up = [M.odds("ES", t, ct, k, None)[0] for k in edge]
    assert up == sorted(up, reverse=True)


def test_bets_pay_the_ask_and_the_fee():
    x = dict(bid=.30, ask=.34, z=0, y=1)
    assert S.bet(x, .45, .03) == ("YES", .34, S.fee(.34), 1) and S.bet(x, .20, .03) == ("NO", .70, S.fee(.70), 0) and S.bet(x, .33, .03) is None
    assert S.fee(.5) == .0175


def test_bet_file_is_honest():
    f = os.path.join(LANE, "bets.json")
    if not os.path.exists(f):
        return
    R = json.load(open(f)); R = R["bets"] if isinstance(R, dict) else R
    assert 0 < len(R) <= 1500
    for r in R:
        assert r["side"] in ("YES", "NO") and 0 < r["price"] < 1 and abs(r["fee"] - math.ceil(.07 * r["price"] * (1 - r["price"]) * 1e4 - 1e-9) / 1e4) < 2e-4 and r["won"] in (0, 1)


def test_watcher_lists_but_never_sizes(tmp_path):
    now = dt.datetime(2026, 12, 21, 14, 0, tzinfo=ET); close = dt.datetime(2026, 12, 21, 16, 0, tzinfo=ET).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    ps = [.02, .06, .20, .40, .20, .06, .02]
    ms = [dict(ticker=f"KXINX-X-B{i}", strike_type="between", floor_strike=7000 + 25 * i, cap_strike=7024.9999 + 25 * i, close_time=close, q=(max(.01, p - .01), 9, p + .01, 9)) for i, p in enumerate(ps)]
    ctx = SimpleNamespace(now=now, events=[dict(event_ticker="KXINX-X", series_ticker="KXINX", markets=ms)], tradable=lambda m: True, quote=lambda m: m["q"])
    got = W.IndexMoves().scan(ctx)
    assert got and all("lo" not in g and 0 < g["fair"] < 1 for g in got) and W.IndexMoves.level == 0
    ctx.now = now.replace(day=20)
    assert W.IndexMoves().scan(ctx) == []                        # not the settle day


def test_centre_of_both_kinds_of_ladder():
    assert abs(W.centre([(100, None, .9), (110, None, .8), (120, None, .6), (130, None, .4), (140, None, .2), (150, None, .1)]) - 125) < 1e-9
    assert abs(W.centre([(0, 10, .25), (10, 20, .5), (20, 30, .25)]) - 15) < 1e-9



def test_a_strike_nobody_quotes_does_not_move_the_centre():
    """12-29: a strike without any quote counted as a 0% chance, the centre landed there and the list said "58c cheap" on nothing"""
    now = dt.datetime(2026, 12, 29, 9, 39, tzinfo=ET); close = "2026-12-29T18:00:00Z"
    q = {27640: (.88, .92), 27650: (None, None), 27660: (.87, .91), 27700: (None, .97), 27770: (.77, .79), 27780: (.76, .78), 27790: (.73, .75), 27800: (.72, .74), 27850: (.56, .58), 27900: (.40, .42), 27950: (.25, .27), 28000: (.13, .15)}
    ms = [dict(ticker=f"KXNASDAQ100U-X-T{k}", strike_type="greater", floor_strike=k, cap_strike=None, close_time=close, q=(b, 9, a, 9)) for k, (b, a) in q.items()]
    ctx = SimpleNamespace(now=now, events=[dict(event_ticker="KXNASDAQ100U-X", series_ticker="KXNASDAQ100U", markets=ms)], tradable=lambda m: True, quote=lambda m: m["q"])
    keep = W.fear; W.fear = lambda *a, **k: 20.14
    try:
        got = W.IndexMoves().scan(ctx)
        assert all(abs(g["fair"] - (q[int(g["ticker"].rsplit("T", 1)[1])][1] if g["side"] == "YES" else 1 - q[int(g["ticker"].rsplit("T", 1)[1])][0])) < .25 for g in got), got
        for m in ms:
            m["q"] = (None, 9, .95, 9)                           # nobody has priced it: no centre, nothing listed
        assert W.IndexMoves().scan(ctx) == []
    finally:
        W.fear = keep


if __name__ == "__main__":                              # the area runner starts suites as modules: without this nothing would run
    import pytest
    sys.exit(pytest.main(["-q", __file__]))
