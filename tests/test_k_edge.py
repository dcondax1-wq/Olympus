"""k-edge: the plugins, the models and the published research files. No network."""
import datetime as dt
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kalshilab import base, config, pricing  # noqa: E402
from kalshilab.api import ApiError  # noqa: E402
from kalshilab.clocktest import ClockTest  # noqa: E402
from kalshilab.paper import Paper  # noqa: E402
from kalshilab.store import Ledger, Store  # noqa: E402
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


# ------------------------------------------------------------------ the rule on trial: one row for every scheduled window (kalshilab/clocktest.py)
class Ex(Api):
    """A fake exchange: `ask` is what the side the rule buys costs, a ticker."""

    def __init__(self, ask, size=1000, final=None, mult=1, down=()):
        super().__init__()
        self.ask, self.size, self.final, self.mult, self.down = ask, size, final or {}, mult, down
        self.looks = 0

    def market(self, t):
        if t in self.down:
            raise ApiError(404, "not found")
        return {**super().market(t), "status": "active", "close_time": "2099-01-01T00:00:00Z"}

    def series(self, t):
        return {"ticker": t, "fee_type": "quadratic", "fee_multiplier": self.mult}

    def orderbooks(self, ts):
        self.looks += 1
        out = {}
        for t in ts:
            a = self.ask[t] if isinstance(self.ask, dict) else self.ask
            other = [] if a is None else [[f"{1 - a:.4f}", f"{self.size}.00"]]
            mine = [["0.3000", "50.00"]]
            down = t.endswith("-30")                                          # the morning leg buys NO: its sellers are the YES bids
            out[t] = {"ticker": t, "orderbook_fp": {"yes_dollars": other if down else mine, "no_dollars": mine if down else other}}
        return out

    def markets(self, tickers=None, **kw):
        return iter([{"ticker": t, "status": "finalized", "result": self.final[t]} for t in tickers if t in self.final])


PM = dt.datetime(2026, 12, 29, 21, 45, tzinfo=UTC)                            # Tue 16:45 ET
GOLD, SILVER, AM = "KXGOLD15M-26DEC291700-00", "KXSILVER15M-26DEC291700-00", "KXGOLD15M-26DEC290530-30"


def look(folder, ex, now, led=None):
    """One lab pass at `now`: the clock strategy, then the record. -> (ledger, the new rows)"""
    led = led or Ledger(str(folder))
    c = base.Ctx(ex, None, config.load(), now=now)
    mc.MetalsClock().scan(c)
    n = len(led.rows)
    ClockTest(led, config.load()).record(c)
    return led, led.rows[n:]


def test_every_window_gets_a_row_whatever_the_price(tmp_path):
    for i, (ask, state) in enumerate([(.45, "buy"), (.49, "buy"), (.52, "buy"), (.58, "buy"), (.59, "no_buy"), (.70, "no_buy"), (None, "no_buy")]):
        led, rows = look(tmp_path / str(i), Ex(ask), PM + dt.timedelta(seconds=20))
        rows = [r for r in rows if r["day"] == "2026-12-29" and r["leg"].endswith("pm")]
        assert [(r["ticker"], r["state"]) for r in rows] == [(GOLD, state), (SILVER, state)], ask
        assert all(r["kind"] == "clock" and r["ask"] == (ask if ask is None else round(ask, 4)) and r["after"] == 20 and r["cap"] == .58 for r in rows)
        assert Ledger(str(tmp_path / str(i))).verify() == len(led.rows)


def test_the_cap_is_the_written_one_and_the_paper_account_is_left_alone(tmp_path):
    text = open(os.path.join(ROOT, "docs", "kalshilab", "STRATEGIES.md"), encoding="utf-8").read()
    part = text[text.index("## 1. Gold and silver clock"):text.index("## 2.")]
    cfg = config.load()
    assert f"The price moves over {cfg['clocktest']['cap'] * 100:.0f}c" in part and "20 seconds after the open" in part and "05:15 ET" in part and "16:45 ET" in part
    led, _ = look(tmp_path, Ex(.52), PM + dt.timedelta(seconds=20))
    ex = Ex(.52, final={GOLD: "yes", SILVER: "no"})
    ClockTest(led, cfg).settle(ex, "2026-12-29T22:05:00+00:00")
    st = Paper(led, cfg).state()
    assert led.kind("clock_result") and st["cash"] == st["equity"] == st["book"] == 100 and not st["open"] and not st["closed"] and st["fees"] == 0
    pol = cfg["policy"]
    assert (pol["kelly_fraction"], pol["uncertainty"], pol["max_trade"], pol["max_group"]) == (.25, .5, .02, .06)      # the cautious rules did not move


def test_paper_result_with_exact_fees(tmp_path):
    led, rows = look(tmp_path, Ex(.52), PM + dt.timedelta(seconds=20))
    g = next(r for r in rows if r["ticker"] == GOLD)
    fee = float(pricing.FeeModel().order_fee([("0.52", 9)]))
    assert g["qty"] == 9 and g["cost"] == 4.68 and abs(g["fee"] - fee) < 1e-9 and g["cost"] <= g["stake"] == 5.0
    t, ex = ClockTest(led, config.load()), Ex(.52, final={GOLD: "yes", SILVER: "no"})
    assert t.settle(ex, "2026-12-29T21:50:00+00:00") == 0                       # the window is still open
    assert t.settle(ex, "2026-12-29T22:05:00+00:00") == 2 and t.settle(ex, "2026-12-29T22:06:00+00:00") == 0
    win, lose = (next(r for r in led.kind("clock_result") if r["ticker"] == k) for k in (GOLD, SILVER))
    assert abs(win["pnl"] - (9 - 4.68 - fee)) < 1e-6 and abs(lose["pnl"] - (-4.68 - fee)) < 1e-6
    r = t.report("x")
    assert r["settled"] == 2 and r["won"] == 1 and abs(r["net"] - (win["pnl"] + lose["pnl"])) < 1e-3 and r["winRate"] == .5


def test_a_window_left_alone_is_still_scored_with_no_money(tmp_path):
    led, _ = look(tmp_path, Ex(.62), PM + dt.timedelta(seconds=20))
    t = ClockTest(led, config.load())
    assert t.settle(Ex(.62, final={GOLD: "yes"}), "2026-12-29T22:05:00+00:00") == 1
    x = led.kind("clock_result")[0]
    r = t.report("x")
    assert x["won"] == 1 and x["pnl"] == 0 and r["settled"] == 0 and r["net"] == 0 and r["leftAlone"] == {"n": 1, "won": 1}


def test_thin_book_never_pays_over_the_cap_or_the_stake(tmp_path):
    ex = Ex(.50)
    ex.orderbooks = lambda ts: {t: {"ticker": t, "orderbook_fp": {"yes_dollars": [], "no_dollars": [["0.5000", "4.00"], ["0.4300", "4.00"], ["0.4100", "90.00"]]}} for t in ts}
    _, rows = look(tmp_path, ex, PM + dt.timedelta(seconds=20))
    g = next(r for r in rows if r["ticker"] == GOLD)                            # half of 4 at 50c, half of 4 at 57c, nothing at 59c
    assert g["state"] == "buy" and g["qty"] == 4 and abs(g["cost"] - 2.14) < 1e-9


def test_skipped_and_missed_windows_are_written_with_the_reason(tmp_path):
    led, rows = look(tmp_path, Ex(.52), dt.datetime(2026, 12, 28, 21, 45, 20, tzinfo=UTC))      # Mon Dec 28, the first run
    assert [(r["leg"], r["state"]) for r in rows] == [("gold_down_am", "skipped"), ("gold_up_pm", "buy"), ("silver_up_pm", "buy")]
    assert "London" in rows[0]["why"]
    _, rows = look(tmp_path, Ex(.52), dt.datetime(2026, 12, 30, 10, 15, 20, tzinfo=UTC), led)   # nobody ran on Tuesday
    assert [(r["day"], r["leg"], r["state"]) for r in rows] == [("2026-12-29", "gold_down_am", "missed"), ("2026-12-29", "gold_up_pm", "missed"),
                                                               ("2026-12-29", "silver_up_pm", "missed"), ("2026-12-30", "gold_down_am", "buy")]
    assert all("ask" not in r and "cost" not in r and r["why"] for r in rows[:3]) and rows[3]["ticker"] == "KXGOLD15M-26DEC300530-30" and rows[3]["side"] == "NO"
    before = len(led.rows)
    look(tmp_path, Ex(.52), dt.datetime(2026, 12, 30, 10, 15, 50, tzinfo=UTC), led)            # the second look of the same run adds nothing
    assert len(led.rows) == before == len({r["key"] for r in led.kind("clock")})
    look(tmp_path, Ex(.52), dt.datetime(2027, 1, 18, 21, 45, 20, tzinfo=UTC), led)             # Martin Luther King day: a full record up to here
    days = {(r["day"], r["leg"]): r["state"] for r in led.kind("clock")}
    assert days[("2027-01-18", "gold_up_pm")] == days[("2027-01-18", "silver_up_pm")] == days[("2027-01-01", "gold_down_am")] == "skipped"
    assert len(days) == 3 * 16 and Ledger(str(tmp_path)).verify() == len(led.rows)             # 16 weekdays, three windows each


def test_a_market_that_was_not_there_says_so(tmp_path):
    led, rows = look(tmp_path, Ex(.52, down=(GOLD,)), PM + dt.timedelta(seconds=20))
    assert not [r for r in rows if r["ticker"] == GOLD]                         # it may still come within the minute
    t = ClockTest(led, config.load())
    c = base.Ctx(Ex(.52), None, config.load(), now=PM + dt.timedelta(seconds=20))
    c.by_market.clear()
    t.record(c)
    c._now = PM + dt.timedelta(seconds=90)
    t.record(c)
    assert [(r["state"], r["why"]) for r in led.kind("clock") if r["ticker"] == GOLD] == [("missed", "Kalshi did not list this market in time")]


def test_the_committed_ledger_still_checks_out_with_new_rows_on_top(tmp_path):
    src = os.path.join(ROOT, "kalshilab", "ledger")
    for f in os.listdir(src):
        shutil.copy(os.path.join(src, f), tmp_path / f)
    n = Ledger(str(tmp_path)).verify()
    led, rows = look(tmp_path, Ex(.52), PM + dt.timedelta(seconds=20))
    assert rows and Ledger(str(tmp_path)).verify() == n + len(rows) and [r["hash"] for r in led.rows[:n]] == [r["hash"] for r in Ledger(src).rows[:n]]


def test_early_halts_are_on_the_skip_list():
    from engine import cme_calendar as cal
    d = dt.date(2026, 12, 28)
    while d < dt.date(2027, 4, 1):
        if d.weekday() < 5:
            assert (cal.full_closure(d) or cal.early_close(d) is not None) == (str(d) in mc.SKIP["pm"]), d
        d += dt.timedelta(days=1)
    assert {"2027-01-18", "2027-02-15"} <= mc.SKIP["pm"] and [w[1] for w in mc.windows(dt.date(2027, 1, 18))] == ["KXGOLD15M"]      # London still fixes gold that morning


def test_the_lab_writes_the_record_and_the_page_file(tmp_path, monkeypatch):
    from kalshilab.__main__ import Lab
    monkeypatch.setattr(base.Ctx, "now", property(lambda self: PM + dt.timedelta(seconds=20)))
    cfg = config.load()
    cfg["paper"]["delay_s"] = 0
    ex = Ex(.56)
    ex.stats = {"requests": 0, "throttled": 0}
    lb = Lab(cfg, api=ex, store=Store(":memory:"), ledger=Ledger(str(tmp_path / "led")), out=str(tmp_path / "out"), strategies=[mc.MetalsClock()], say=lambda *_: None)
    lb.no_list = True
    lb.scan()
    lb.trade()
    lb.export()
    rows = [r for r in lb.ledger.kind("clock") if r["day"] == "2026-12-29" and r["leg"].endswith("pm")]
    assert [r["state"] for r in rows] == ["buy", "buy"] and not lb.ledger.kind("open")          # 56c: the rule buys on paper, the careful account does not
    j = json.load(open(tmp_path / "out" / "clock.json", encoding="utf-8"))
    assert j["bought"] == 2 and j["cap"] == .58 and j["rows"][0]["leg"] == "silver_up_pm" and "paper only" in j["kind"]
    src = open(os.path.join(ROOT, "kalshilab", "clocktest.py"), encoding="utf-8").read()
    assert "execution" not in src and "Executor" not in src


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
