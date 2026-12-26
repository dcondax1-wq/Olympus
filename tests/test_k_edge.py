"""k-edge: the plugins, the models and the published research files. No network."""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kalshilab import base, config  # noqa: E402
from kalshilab.models import clock, weather  # noqa: E402
from kalshilab.strategies import metals_clock as mc, weather_forecast as wf  # noqa: E402

UTC = dt.timezone.utc


class Api:
    deadline = None

    def __init__(self):
        self.slept = 0

    def clock(self):
        return 0

    def sleep(self, s):
        self.slept += s

    def market(self, t):
        return {"ticker": t, "event_ticker": t.rsplit("-", 1)[0], "title": "Gold up?"}


def ctx(now, events=()):
    return base.Ctx(Api(), None, config.load(), now=now, events=list(events))


def test_clock_only_in_its_minute():
    s = mc.MetalsClock()
    day = dt.datetime(2027, 1, 5, 21, 45, tzinfo=UTC)                       # Tue 16:45 ET
    r = s.scan(ctx(day + dt.timedelta(seconds=20)))
    assert [(x["ticker"], x["side"]) for x in r] == [("KXGOLD15M-27JAN051700-00", "YES"), ("KXSILVER15M-27JAN051700-00", "YES")]
    assert s.scan(ctx(day + dt.timedelta(seconds=61))) == [] and s.scan(ctx(day - dt.timedelta(seconds=151))) == []
    am = s.scan(ctx(dt.datetime(2027, 1, 5, 10, 15, 20, tzinfo=UTC)))
    assert [(x["ticker"], x["side"]) for x in am] == [("KXGOLD15M-27JAN050530-30", "NO")]
    assert s.scan(ctx(dt.datetime(2027, 1, 1, 21, 45, 20, tzinfo=UTC))) == []   # holiday
    assert s.scan(ctx(dt.datetime(2027, 1, 3, 21, 45, 20, tzinfo=UTC))) == []   # Sunday


def test_clock_waits_for_the_open_but_not_past_the_deadline():
    t = dt.datetime(2027, 1, 5, 21, 44, 0, tzinfo=UTC)
    c = ctx(t)
    assert len(mc.MetalsClock().scan(c)) == 2 and c.api.slept == 80
    c = ctx(t)
    c.api.deadline = 60
    assert mc.MetalsClock().scan(c) == [] and c.api.slept == 0


def test_clock_model_is_pulled_back():
    f, lo, hi = clock.prob()
    assert clock.PRICE < f < clock.WON / clock.N and lo < f < hi


def test_weather_model():
    ms = [dict(strike_type="less", cap_strike=40), dict(strike_type="between", floor_strike=40, cap_strike=41), dict(strike_type="greater", floor_strike=41)]
    p = [weather.prob(41, 2.6, *weather.bounds(m)) for m in ms]
    assert abs(sum(p) - 1) < 1e-9 and weather.fair(.3, .9) == .3


def test_weather_strategy_cannot_claim_an_edge():
    m = lambda t, b, a, **k: dict(ticker=t, status="active", market_type="binary", close_time="2027-01-07T04:59:00Z", yes_bid_dollars=str(b), yes_ask_dollars=str(a), yes_bid_size_fp="50", yes_ask_size_fp="50", **k)
    e = dict(event_ticker="KXHIGHNY-27JAN06", series_ticker="KXHIGHNY", markets=[m("A", .1, .12, strike_type="between", floor_strike=40, cap_strike=41), m("B", .5, .52, strike_type="less", cap_strike=40)])
    s = wf.WeatherForecast()
    s.highs = lambda a, b: {"2027-01-06": 41.0}
    r = s.scan(ctx(dt.datetime(2027, 1, 5, 23, tzinfo=UTC), [e]))
    assert r and all(x["lo"] <= x["fair"] <= x["hi"] for x in r)
    for x in r:                                                              # fair is the market's own middle: under every ask, so never a trade
        ask = {("A", "YES"): .12, ("A", "NO"): .9, ("B", "YES"): .52, ("B", "NO"): .5}[(x["ticker"], x["side"])]
        assert x["fair"] < ask


def test_plugins_load():
    got, bad = base.load_strategies()
    assert not bad and {"ladder", "metals_clock", "weather_forecast"} <= {s.id for s in got}


def test_research_files():
    d = os.path.join(ROOT, "research", "kalshilab")
    st = json.load(open(os.path.join(d, "strategies.json"), encoding="utf-8"))["strategies"]
    assert len(st) >= 10 and sorted(x["rank"] for x in st) == list(range(1, len(st) + 1))
    for x in st:
        assert all(x.get(k) for k in ("id", "name", "hypothesis", "edge", "evidence", "data", "risk", "capital", "scale", "competition", "fails", "verdict")) and 0 <= x["level"] <= 5
        assert x["numbers"] or x["level"] <= 1
    c = json.load(open(os.path.join(d, "calib.json"), encoding="utf-8"))
    for b in c["bins"] + [b for v in c["byCategory"].values() for b in v]:
        assert 0 <= b["won"] <= b["n"] and b["lo"] <= b["won"] / b["n"] <= b["hi"]
    res = json.load(open(os.path.join(d, "results.json"), encoding="utf-8"))
    for fam in (res["weather"], res["broad"]):
        for k in ("taker_cells", "maker_cells"):
            assert fam[k]["cells_counted"] == len(fam[k]["cells"])           # every variant is in the file


if __name__ == "__main__":   # python -m tests.test_k_edge (run_area) must really run them: these are pytest functions
    import sys
    import pytest
    sys.exit(pytest.main(["-q", __file__]))
