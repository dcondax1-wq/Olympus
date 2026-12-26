"""k-weather: the pieces that decide whether a number is honest (no network).  python -m pytest -q tests/test_w26_k_weather.py"""
import json, os, sys
import numpy as np
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "research", "kalshi26", "k-weather")
sys.path.insert(0, D)
import lib  # noqa: E402


def mk(lo, hi, y=False, st="between"):
    return dict(t=f"T{lo}", e="E", s="KXHIGHNY", lo=lo, hi=hi, y=y, day="2026-10-01", q=[(1000, .40, .44)])


def test_bets_pay_the_ask_and_the_fee():
    m = mk(60, 61, True)
    y, n = lib.bet(m, "yes", (.40, .44), 0, "x"), lib.bet(m, "no", (.40, .44), 0, "x")
    assert y["price"] == .44 and n["price"] == .60                       # never the middle
    assert y["fee"] == .0173 and abs(y["pnl"] - (1 - .44 - .0173)) < 1e-9 and abs(n["pnl"] + .60 + .0168) < 1e-9
    assert lib.bet(m, "yes", (.30, .40), 0, "x") is None                 # spread over 6c
    assert lib.bet(m, "yes", (.97, .99), 0, "x") is None


def test_no_look_ahead():
    m = mk(60, 61)
    assert lib.quote(m, 999) is None and lib.quote(m, 1000) == (.40, .44) and lib.quote(m, 1000 + 7201) is None
    s = lib.Station.__new__(lib.Station); s.st = "KNYC"; a = lib.day0("KNYC", "2026-10-01")
    s.o = [(a + 3600 * i + 60, 50. + i, None, None) for i in range(20)]; s.ot = [x[0] for x in s.o]
    assert s.seen("x", "2026-10-01", a + 10 * 3600 + 60 + 299)[0] == 59   # the 10:01 report is not usable before 10:06
    assert s.seen("x", "2026-10-01", a + 10 * 3600 + 60 + 300)[0] == 60
    s.nb = {("x", "2026-10-01"): [(a, 60., 1.), (a + 6 * 3600, 70., 1.)]}
    assert s.blend("x", "2026-10-01", a + 7 * 3600) == (60., 1.) and s.blend("x", "2026-10-01", a + 8 * 3600) == (70., 1.)


def test_climate_day_is_standard_time():
    assert lib.day0("KNYC", "2026-07-01") == lib.mid(2026, 7, 1) + 5 * 3600 and lib.day0("KLAX", "2026-12-01") == lib.mid(2026, 12, 1) + 8 * 3600


def test_buckets_add_up_and_centre_comes_back():
    ms = [mk(-999, 59)] + [mk(a, a + 1) for a in range(60, 68, 2)] + [mk(68, 999)]
    p = lib.buckets(ms, 63.4, 1.8); assert abs(p.sum() - 1) < 1e-9
    mu, sd, _ = lib.centre(ms, [(x - .005, x + .005) for x in p]); assert abs(mu - 63.4) < .3 and abs(sd - 1.8) < .3


def test_bets_file_rechecks():
    f = os.path.join(D, "bets.json")
    if not os.path.exists(f): return
    B = json.load(open(f)); assert 0 < len(B) <= 1500
    for b in B:
        assert set(b) >= {"ticker", "side", "decided", "price", "fee", "result", "day"} and .02 <= b["price"] <= .98 and b["fee"] == lib.fee(b["price"])


def test_calm_favourite_only_on_calm_evenings():
    import datetime as dt
    sys.path.insert(0, os.path.join(D, "..", "..", ".."))
    from kalshilab.strategies.k_weather_calm import CalmFavourite

    class Ctx:
        def __init__(s, hour): s.now = dt.datetime(2026, 12, 27, (hour + 5) % 24, 5, tzinfo=dt.timezone.utc) if hour < 19 else dt.datetime(2026, 12, 28, hour - 19, 5, tzinfo=dt.timezone.utc); s.no = []
        events = [{"series_ticker": "KXHIGHNY", "event_ticker": "KXHIGHNY-26DEC28", "markets": [{"ticker": f"M{i}", "b": b} for i, b in enumerate((.05, .20, .50, .10, .02))]}]
        def tradable(s, m): return True
        def quote(s, m): return m["b"], 9, m["b"] + .02, 9
        def reject(s, w, n=1): s.no.append(w)
    strat = CalmFavourite(); strat.blend = lambda st, day, now: (48.0, 1.0)
    r = strat.scan(Ctx(17)); assert [x["ticker"] for x in r] == ["M2"] and r[0]["lo"] < r[0]["fair"] < r[0]["hi"] and strat.level == 0
    assert strat.scan(Ctx(9)) == []                                       # too early in the day
    strat.blend = lambda st, day, now: (48.0, 2.0); assert strat.scan(Ctx(17)) == []
    strat.blend = lambda st, day, now: None; c = Ctx(17); assert strat.scan(c) == [] and c.no == ["no ensemble spread"]


if __name__ == "__main__":                              # the area runner starts suites as modules: without this nothing would run
    import pytest
    sys.exit(pytest.main(["-q", __file__]))
