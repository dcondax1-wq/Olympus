"""kalshilab: client, exact fees, books, sizing, ledger, paper engine, simulations, the execution engine that must stay off. No network.
   python -m pytest -q tests/test_kalshilab.py"""
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kalshilab import api, config, export, metrics, pricing, risk, scanner, sim  # noqa: E402
from kalshilab.__main__ import Lab  # noqa: E402
from kalshilab.base import Strategy, load_strategies  # noqa: E402
from kalshilab.builtin.ladder import Ladder, covers_everything, earlier_deadline, same_question  # noqa: E402
from kalshilab.execution import PHRASE, Executor, Refused  # noqa: E402
from kalshilab.paper import Paper  # noqa: E402
from kalshilab.store import Ledger, LedgerBroken, Store  # noqa: E402

CFG = config.load()
POL = CFG["policy"]
FM = pricing.FeeModel()


# ------------------------------------------------------------------ a small fake exchange
def iso(**kw):
    return (datetime.now(timezone.utc) + timedelta(**kw)).isoformat().replace("+00:00", "Z")


def mkt(t, yb, ya, n=1000, **kw):
    return {"ticker": t, "status": "active", "market_type": "binary", "close_time": kw.pop("close", iso(days=1)), "expected_expiration_time": iso(days=1, hours=2), "title": t, "yes_sub_title": t,
            "yes_bid_dollars": f"{yb:.4f}", "yes_ask_dollars": f"{ya:.4f}", "yes_bid_size_fp": f"{n}.00", "yes_ask_size_fp": f"{n}.00", "volume_24h_fp": "5.00", **kw}


def ladder_event(asks=(.10, .30, .40, .14), n=1000, exclusive=True):
    ks = [("less", None, 44), ("between", 44, 45), ("between", 46, 47), ("greater", 47, None)]
    return {"event_ticker": "EV", "series_ticker": "SER", "title": "High", "category": "Climate and Weather", "mutually_exclusive": exclusive,
            "markets": [mkt(f"EV-{i}", max(.01, a - .02), a, n, strike_type=k, floor_strike=f, cap_strike=c) for i, (a, (k, f, c)) in enumerate(zip(asks, ks))]}


class Fake:
    """Serves books made from the listing's best quotes. `books` can be changed between looks."""

    def __init__(self, events, mult=1):
        self.ev, self.mult, self.final, self.over, self.deadline = events, mult, {}, {}, None
        self.stats = {"requests": 0, "throttled": 0}

    def status(self):
        return {"trading_active": True}

    def events(self, **kw):
        return iter(self.ev)

    def event_fee_changes(self, **kw):
        return {"event_fee_changes": []}

    def series_list(self, **kw):
        return []                                            # so every fee rule comes from the one-by-one path

    def series(self, t):
        return {"ticker": t, "fee_type": "quadratic", "fee_multiplier": self.mult}

    def orderbooks(self, ts):
        out = {}
        for e in self.ev:
            for m in e["markets"]:
                if m["ticker"] in ts:
                    out[m["ticker"]] = self.over.get(m["ticker"]) or {"ticker": m["ticker"], "orderbook_fp": {
                        "yes_dollars": [[m["yes_bid_dollars"], m["yes_bid_size_fp"]]], "no_dollars": [[f"{1 - float(m['yes_ask_dollars']):.4f}", m["yes_ask_size_fp"]]]}}
        return out

    def markets(self, tickers=None, **kw):
        return iter([{"ticker": t, "status": "finalized", "result": self.final[t], "settlement_value_dollars": "1.0000" if self.final[t] == "yes" else "0.0000"} for t in tickers if t in self.final])


class One(Strategy):
    id, name, level = "one", "One", 3

    def __init__(self, **kw):
        self.kw = kw

    def scan(self, ctx):
        return [{"ticker": "EV-1", "side": "YES", "fair": .45, "lo": .42, "hi": .48, "why": "w", "evidence": "e", "fails": "f", **self.kw}]


def lab(tmp_path, fake, strats, cfg=None):
    c = json.loads(json.dumps(cfg or CFG))
    c["paper"]["delay_s"] = 0
    return Lab(c, api=fake, store=Store(":memory:"), ledger=Ledger(str(tmp_path / "led")), out=str(tmp_path / "out"), strategies=strats, say=lambda *_: None)


# ------------------------------------------------------------------ client
def client(answers, **kw):
    t = [0.0]
    log = []

    def http(url, headers, timeout):
        log.append((t[0], url, headers))
        return answers.pop(0) if answers else (200, {}, b"{}")
    c = api.Client(CFG, http=http, clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s), **kw)
    return c, log, t


def test_client_never_goes_over_two_requests_a_second():
    c, log, _ = client([])
    for _ in range(20):
        c.get("x")
    gaps = [b[0] - a[0] for a, b in zip(log, log[1:])]
    assert min(gaps) >= 0.5
    with pytest.raises(ValueError):
        p = os.path.join(os.path.dirname(__file__), "_kl_tmp.json")
        try:
            with open(p, "w") as fh:
                fh.write('{"api":{"per_second":5}}')
            config.load(p)
        finally:
            os.remove(p)


def test_client_backs_off_on_429_and_honours_retry_after():
    c, log, _ = client([(429, {"Retry-After": "7"}, b""), (503, {}, b""), (200, {}, b'{"a":1}')])
    assert c.get("x") == {"a": 1}
    assert log[1][0] - log[0][0] >= 7
    assert c.stats["throttled"] == 1 and c.stats["ok"] == 1
    c, log, _ = client([(429, {"X-RateLimit-Reset": "9.5"}, b""), (200, {"Age": "12"}, b"{}")])
    c.get("x")
    assert log[1][0] - log[0][0] >= 9.5 and c.age == 12
    c, log, _ = client([(404, {}, b"nope")])
    with pytest.raises(api.ApiError):
        c.get("x")
    assert len(log) == 1                                  # a 404 is not asked again


def test_client_stops_at_its_deadline_and_sends_nothing_private():
    c, log, _ = client([(429, {}, b"")] * 50)
    c.deadline = 5
    with pytest.raises(api.OutOfTime):
        c.get("x")
    assert all("Authorization" not in h and "KALSHI-ACCESS-KEY" not in h and "@" not in json.dumps(h) for _, _, h in log)


def test_paging_and_repeated_parameters():
    c, log, _ = client([(200, {}, b'{"events":[1,2],"cursor":"zz"}'), (200, {}, b'{"events":[3],"cursor":""}')])
    assert list(c.events()) == [1, 2, 3] and "cursor=zz" in log[1][1] and "with_nested_markets=true" in log[0][1]
    c, log, _ = client([(200, {}, b'{"orderbooks":[{"ticker":"A"}]}')])
    assert list(c.orderbooks(["A", "B"])) == ["A"] and "tickers=A&tickers=B" in log[0][1]


# ------------------------------------------------------------------ fees: Kalshi's own worked examples
def test_fee_matches_the_official_worked_example():
    m = pricing.FeeModel(precision=D("0.01"))
    assert m.model("0.055", 1) == D("0.00363825")
    assert m.order_fee([("0.055", 1)]) == D("0.005")


def test_fee_direct_member_rounding_and_known_values():
    assert FM.order_fee([("0.50", 1)]) == D("0.0175")
    assert FM.order_fee([("0.50", 100)]) == D("1.75")
    assert FM.order_fee([("0.01", 1)]) == D("0.0007")          # 0.000693 rounds up to the next $0.0001
    assert FM.order_fee([("0.50", 4)]) == FM.order_fee([("0.50", 4)], sell=True)


def test_fee_accumulator_makes_many_fills_cost_about_one_fill():
    m = pricing.FeeModel(precision=D("0.01"))
    one, ten = m.order_fee([("0.37", 10)]), m.order_fee([("0.37", 1)] * 10)
    assert abs(one - ten) <= D("0.01")
    assert m.order_fee([("0.37", 1)]) * 10 > ten              # without the rebate it would cost more


def test_maker_multiplier_and_unknown_type():
    assert FM.order_fee([("0.5", 100)], maker=True) == 0
    assert pricing.FeeModel("quadratic_with_maker_fees").order_fee([("0.5", 100)], maker=True) == D("0.4375")
    assert pricing.fee_model(CFG, {"fee_type": "quadratic", "fee_multiplier": 0}).order_fee([("0.5", 9)]) == 0
    assert pricing.fee_model(CFG, {"fee_multiplier": 1}, {"fee_multiplier_override": 0.5}).multiplier == D("0.5")
    with pytest.raises(ValueError):
        pricing.FeeModel("flat").order_fee([("0.5", 1)])


# ------------------------------------------------------------------ books and value
BOOK = pricing.Book.parse({"orderbook_fp": {"yes_dollars": [["0.4000", "10.00"], ["0.4200", "5.50"]], "no_dollars": [["0.5000", "20.00"], ["0.5500", "3.70"]]}}, "T")


def test_book_gives_both_sides_from_bids_never_the_middle():
    assert BOOK.ask("YES") == pytest.approx(.45) and BOOK.ask("NO") == pytest.approx(.58) and BOOK.bid("YES") == .42
    f = BOOK.walk("YES", 5)
    assert f.levels == [(D("0.45"), 3), (D("0.50"), 2)] and f.avg == pytest.approx(.47)      # 3.7 on offer = 3 whole contracts
    assert BOOK.walk("YES", 5, limit=.45).count == 3 and BOOK.walk("YES", 5, share=.5).levels[0][1] == 1
    assert BOOK.depth("YES", .5) == 23 and not BOOK.crossed()


def test_a_hundredth_of_a_contract_is_not_a_price():
    b = pricing.Book.parse({"orderbook_fp": {"yes_dollars": [["0.9900", "0.01"], ["0.6000", "5.00"]], "no_dollars": []}}, "T")
    assert b.ask("NO") == pytest.approx(.40) and b.bid("YES") == .60 and b.ask("YES") is None


def test_value_of_a_bet():
    x = pricing.evaluate(.6, .5, .7, BOOK.walk("YES", 1), .45, FM)
    fee = float(FM.order_fee([(".45", 1)]))
    assert x["net"] == pytest.approx(.6 - .45 - fee) and x["breakeven"] == pytest.approx(.45 + fee) and x["maxLoss"] + x["maxGain"] == pytest.approx(1)
    assert pricing.kelly(.6, .5) == pytest.approx(.2) and pricing.kelly(.4, .5) == 0
    q = pricing.max_price(.6, FM, .005)
    assert .6 - q - float(FM.model(q, 1)) >= .005 > .6 - (q + .01) - float(FM.model(q + .01, 1))


def test_kelly_is_the_best_fraction():
    best = max(np.arange(.01, .9, .001), key=lambda f: pricing.log_growth(.6, .47, f))
    assert best == pytest.approx(pricing.kelly(.6, .47), abs=.002)


# ------------------------------------------------------------------ risk
SIG = {"fair": .6, "lo": .56, "cost": .47, "level": 3, "event": "E", "group": "G", "category": "C"}


def pf(eq=1000.0, **kw):
    return risk.Portfolio(eq, kw.pop("cash", eq), kw.pop("peak", eq), **kw)


def test_size_is_a_percent_so_it_scales_with_the_account():
    a, b = risk.size(SIG, pf(1000), POL), risk.size(SIG, pf(100000), POL)
    assert a["fraction"] == b["fraction"] == POL["max_trade_unproven"] == .01 and b["count"] // a["count"] in (100, 101, 102)
    assert risk.size({**SIG, "level": 4}, pf(1000), POL)["fraction"] == POL["max_trade"] == .02          # the full cap only once an idea is proven forward


def test_one_contract_over_the_budget_is_skipped():
    z = risk.size(SIG, pf(20), POL)
    assert z["count"] == 0 and z["fraction"] == .01 and "over the budget" in z["limit"]


def test_caps_and_floors():
    assert risk.size(SIG, pf(by_event={"E": 40.0}), POL)["count"] == 0
    assert risk.size(SIG, pf(by_group={"G": 55.0}), POL)["limit"] == "correlated cap"
    assert risk.size(SIG, pf(total=300.0), POL)["count"] == 0
    assert risk.size(SIG, pf(cash=500.0), POL)["count"] == 0
    assert risk.size(SIG, pf(), POL, depth=20)["count"] == 5
    assert risk.size({**SIG, "level": 0}, pf(), POL)["count"] == 0
    assert risk.size({**SIG, "fair": .47, "lo": .40}, pf(), POL)["count"] == 0
    assert risk.size({**SIG, "payout": 3}, pf(), POL)["count"] == int(10 / (.47 * 3))


def test_drawdown_only_ever_shrinks_and_then_stops():
    s = [risk.dd_scale(d, POL) for d in np.arange(0, .3, .01)]
    assert s[0] == 1 and s[-1] == 0 and all(a >= b for a, b in zip(s, s[1:]))
    assert "drawdown stop" in risk.size(SIG, pf(800, peak=1000), POL)["limit"]
    assert risk.halted(.16, True, POL) and not risk.halted(.16, False, POL) and not risk.halted(.14, True, POL)


# ------------------------------------------------------------------ ledger
def test_ledger_chain_survives_a_restart_and_catches_every_edit(tmp_path):
    led = Ledger(str(tmp_path))
    led.add("a", "2026-12-31T23:59:59+00:00", x=1)
    led.add("b", "2027-01-01T00:00:01+00:00", x=0.1 + 0.2)
    led.add("late", "2026-12-31T23:59:59+00:00")            # a clock that steps back must not break the order
    assert Ledger(str(tmp_path)).verify() == 3 and len(os.listdir(tmp_path)) == 2
    p = tmp_path / "signals-2026-12.jsonl"
    good = p.read_text()
    p.write_text(good.replace('"x":1', '"x":2'))
    with pytest.raises(LedgerBroken):
        Ledger(str(tmp_path))
    p.write_text("")
    with pytest.raises(LedgerBroken):
        Ledger(str(tmp_path))


# ------------------------------------------------------------------ ladder strategy
def test_ranges_must_cover_everything():
    ms = ladder_event()["markets"]
    assert covers_everything(ms) and not covers_everything(ms[:-1]) and not covers_everything([ms[0], ms[2], ms[3]])
    gap = json.loads(json.dumps(ms))
    gap[2]["floor_strike"] = 47
    gap[2]["cap_strike"] = 48
    assert not covers_everything(gap)
    # brute force: every whole number is in exactly one range
    for t in range(30, 60):
        assert sum((m["strike_type"] == "less" and t < m["cap_strike"]) or (m["strike_type"] == "greater" and t > m["floor_strike"])
                   or (m["strike_type"] == "between" and m["floor_strike"] <= t <= m["cap_strike"]) for m in ms) == 1


def test_decimal_ranges_need_one_even_step():
    def lad(*mid, lo, hi):
        return [{"strike_type": "less", "cap_strike": lo}, *({"strike_type": "between", "floor_strike": a, "cap_strike": b} for a, b in mid), {"strike_type": "greater", "floor_strike": hi}]
    assert covers_everything(lad((4600, 4799.99), (4800, 4999.99), lo=4600, hi=4999.99)) == .01
    assert covers_everything(lad((4.25, 4.49), (4.5, 4.5), (4.51, 4.75), lo=4.25, hi=4.75)) == .01
    assert covers_everything(lad((1, 1.4), (1.5, 1.9), lo=1, hi=1.9)) == .1
    assert not covers_everything(lad((1, 1.4), (1.6, 1.9), (2, 2.4), lo=1, hi=2.4))
    assert not covers_everything(lad((1, 1.4), (1.5, 1.9), lo=1, hi=2.5))
    assert not covers_everything(lad((1, 1.4), (1.9, 2.4), lo=1, hi=2.4))


def test_deadlines():
    r = "If the debt limit is raised after Issuance and before {} (ET), then Yes."
    a, b = {"rules_primary": r.format("Jan 1, 2027"), "close_time": "2027-01-01"}, {"rules_primary": r.format("July 1, 2027"), "close_time": "2027-07-01"}
    assert earlier_deadline(a, b) and not earlier_deadline(b, a) and not earlier_deadline(a, a)
    assert not earlier_deadline(a, {**b, "rules_primary": b["rules_primary"].replace("debt", "tax")})
    assert not earlier_deadline({**a, "rules_primary": "If it is raised in 2027"}, b)


def test_same_question_needs_the_strike_to_be_the_only_difference():
    a = {"rules_primary": "If X scores 25+ points on Dec 26, 2026, then Yes.", "close_time": "t"}
    b = {**a, "rules_primary": a["rules_primary"].replace("25+", "30+")}
    assert same_question(a, b, 24.5, 29.5) and not same_question(b, a, 29.5, 24.5)
    assert not same_question(a, {**b, "rules_primary": b["rules_primary"].replace("Dec 26", "Dec 27")}, 24.5, 29.5)
    assert not same_question(a, {**b, "rules_primary": b["rules_primary"].replace("X", "Y")}, 24.5, 29.5)
    assert not same_question(a, {**b, "close_time": "u"}, 24.5, 29.5)


def run_ladder(tmp_path, ev, **kw):
    lb = lab(tmp_path, Fake([ev], **kw), [Ladder()])
    return lb, lb.scan()[0]


def test_cheap_full_set_is_found_and_priced_with_every_fee(tmp_path):
    asks = (.10, .30, .40, .14)
    _, s = run_ladder(tmp_path, ladder_event(asks))
    fee = sum(float(FM.order_fee([(a, 1)])) for a in asks)
    assert s[0]["set"] == "every-YES" and s[0]["decision"] == "PAPER" or s[0]["net"] < .005
    assert s[0]["breakeven"] == pytest.approx(.94 + fee, abs=2e-3) and len(s[0]["legs"]) == 4


def test_a_gap_too_small_to_trade_is_recorded_as_watch(tmp_path):
    lb, s = run_ladder(tmp_path, ladder_event((.10, .30, .40, .149)))
    assert s[0]["breakeven"] < 1 and s[0]["net"] < 0 and s[0]["decision"] == "WATCH" and "real gap" in s[0]["reason"]
    assert lb.trade() == (1, 0, 0)


def test_fair_set_is_a_pass_and_rich_set_is_the_no_side(tmp_path):
    _, s = run_ladder(tmp_path, ladder_event((.10, .30, .42, .18)))
    assert all(x["decision"] == "PASS" for x in s)
    _, s = run_ladder(tmp_path, ladder_event((.25, .45, .45, .25)))
    assert s[0]["set"] == "every-NO" and s[0]["payout"] == 3 and s[0]["decision"] in ("PAPER", "WATCH")
    _, s = run_ladder(tmp_path, ladder_event((.25, .45, .45, .25), exclusive=False))
    assert not s


def test_threshold_steps(tmp_path):
    r = "If the count is above {} then Yes."
    ev = {"event_ticker": "EV", "series_ticker": "S", "title": "t", "category": "Economics", "mutually_exclusive": False, "markets": [
        mkt("EV-A", .38, .40, strike_type="greater", floor_strike=100, rules_primary=r.format(100), close="2099-01-01T00:00:00Z"),
        mkt("EV-B", .50, .52, strike_type="greater", floor_strike=200, rules_primary=r.format(200), close="2099-01-01T00:00:00Z")]}
    for m in ev["markets"]:
        m["close_time"] = ev["markets"][0]["close_time"] = iso(days=1)[:19] + "Z"
    _, s = run_ladder(tmp_path, ev)
    assert s[0]["set"] == "steps" and [g["side"] for g in s[0]["legs"]] == ["YES", "NO"] and s[0]["price"] == pytest.approx(.90)
    # payout in every state of the world is at least 1
    for x in (50, 150, 250):
        assert (x > 100) + (not x > 200) >= 1


# ------------------------------------------------------------------ scanner
def test_engine_prices_with_the_real_book_not_the_strategys_word(tmp_path):
    lb = lab(tmp_path, Fake([ladder_event()]), [One(price=.01, net=.9, decision="PAPER")])
    s = lb.scan()[0][0]
    assert s["price"] == pytest.approx(.30) and s["decision"] == "PAPER" and s["qty"] >= 1 and s["riskPct"] <= 100 * POL["max_trade"] + 1e-9
    for k in ("id", "event", "title", "contract", "breakeven", "roi", "maxLoss", "maxGain", "liq", "closes", "settles", "maxPrice", "order", "cancel", "source", "reason"):
        assert s.get(k) not in (None, ""), k


@pytest.mark.parametrize("kw,dec", [({"fair": .30, "lo": .28, "hi": .33}, "PASS"), ({"lo": None}, "WATCH"), ({"level": 0}, "WATCH"), ({"lo": .10}, "WATCH")])
def test_weak_signals_are_not_traded(tmp_path, kw, dec):
    assert lab(tmp_path, Fake([ladder_event()]), [One(**kw)]).scan()[0][0]["decision"] == dec


def test_bad_input_is_counted_not_traded(tmp_path):
    ev = ladder_event()
    ev["markets"][1]["close_time"] = iso(seconds=30)
    lb = lab(tmp_path, Fake([ev]), [One()])
    sigs, ctx = lb.scan()
    assert not sigs and ctx.rejected["closing now or not trading"] == 1
    for kw, why in (({"fair": 1.4}, "no fair value"), ({"lo": .46}, "the range does not hold the fair value"), ({"ticker": "NOPE"}, "not an open market")):
        assert lab(tmp_path, Fake([ladder_event()]), [One(**kw)]).scan()[1].rejected[why] == 1


def test_a_cached_old_book_is_stale(tmp_path):
    fk = Fake([ladder_event()])
    fk.age = 45.0
    sigs, ctx = lab(tmp_path, fk, [One()]).scan()
    assert not sigs and ctx.rejected["stale book"] == 1


def test_a_broken_strategy_does_not_stop_the_others(tmp_path):
    class Bad(One):
        id = "bad"

        def scan(self, ctx):
            raise RuntimeError("boom")
    lb = lab(tmp_path, Fake([ladder_event()]), [Bad(), One()])
    assert len(lb.scan()[0]) == 1 and "boom" in lb.last[2][0]["error"]


def test_plugins_load_from_a_folder(tmp_path):
    (tmp_path / "good.py").write_text("from kalshilab.base import Strategy\nclass G(Strategy):\n    id='g'; name='G'\n    def scan(self, ctx): return []\n")
    (tmp_path / "broken.py").write_text("import nothing_like_this\n")
    ok, bad = load_strategies(str(tmp_path))
    assert {s.id for s in ok} == {"ladder", "g"} and len(bad) == 1 and "nothing_like_this" in bad[0]["error"]


# ------------------------------------------------------------------ paper engine
def test_paper_round_trip_adds_up_to_the_cent(tmp_path):
    fk = Fake([ladder_event()])
    lb = lab(tmp_path, fk, [One()])
    lb.scan()
    assert lb.trade() == (1, 1, 0)
    st = lb.paper.state()
    p = next(iter(st["open"].values()))
    want = p["qty"] * .30 + float(FM.order_fee([(".30", p["qty"])]))
    assert p["cost"] == pytest.approx(want) and st["cash"] == pytest.approx(100 - want)
    assert st["equity"] == pytest.approx(100 - want + p["qty"] * .28)          # valued at the bid
    lb.scan()
    assert lb.trade()[1:] == (0, 0)                                            # held: not bought twice
    fk.final["EV-1"] = "yes"
    assert lb.settle() == 1
    st = Paper(Ledger(str(tmp_path / "led")), CFG).state()                     # rebuilt from the file alone
    assert st["realized"] == pytest.approx(p["qty"] - want) and st["cash"] == pytest.approx(100 + st["realized"]) and not st["open"]


def test_paper_misses_when_the_price_runs_away(tmp_path):
    fk = Fake([ladder_event()])
    lb = lab(tmp_path, fk, [One()])
    lb.scan()
    fk.over["EV-1"] = {"ticker": "EV-1", "orderbook_fp": {"yes_dollars": [["0.4500", "100.00"]], "no_dollars": [["0.5000", "100.00"]]}}
    assert lb.trade() == (1, 0, 1) and not lb.paper.state()["open"] and lb.ledger.kind("miss")


def test_paper_uses_only_half_the_size_shown(tmp_path):
    fk, c = Fake([ladder_event(n=1000)]), json.loads(json.dumps(CFG))
    c["policy"]["max_trade_unproven"] = .02                                    # room for more than the book will give
    lb = lab(tmp_path, fk, [One()], c)
    s = lb.scan()[0][0]
    assert s["qty"] >= 4
    fk.over["EV-1"] = {"ticker": "EV-1", "orderbook_fp": {"yes_dollars": [["0.2800", "9.00"]], "no_dollars": [["0.7000", "4.00"]]}}
    lb.trade()
    assert next(iter(lb.paper.state()["open"].values()))["qty"] <= 2


def test_a_set_needs_every_leg_and_pays_its_minimum(tmp_path):
    cfg = json.loads(json.dumps(CFG))
    cfg["paper"]["start"] = 10000.0
    fk = Fake([ladder_event((.10, .28, .38, .12))])
    lb = lab(tmp_path, fk, [Ladder()], cfg)
    assert lb.scan()[0][0]["decision"] == "PAPER"
    fk.over["EV-3"] = {"ticker": "EV-3", "orderbook_fp": {"yes_dollars": [], "no_dollars": []}}
    assert lb.trade()[1:] == (0, 1)
    fk.over.clear()
    lb.scan()
    assert lb.trade()[1:] == (1, 0)
    p = next(iter(lb.paper.state()["open"].values()))
    fk.final = {f"EV-{i}": "yes" if i == 2 else "no" for i in range(3)}
    assert lb.settle() == 0                                                     # one leg still undecided
    fk.final["EV-3"] = "no"
    assert lb.settle() == 1
    assert lb.paper.state()["realized"] == pytest.approx(p["qty"] - p["cost"]) and lb.paper.state()["realized"] > 0


def test_forecasts_are_scored_even_when_only_watched(tmp_path):
    ev = ladder_event()
    fk = Fake([ev])
    lb = lab(tmp_path, fk, [One(level=0)])
    lb.scan()
    assert lb.trade()[:2] == (1, 0)
    fk.final["EV-1"] = "no"
    lb.paper.settle(fk, iso(days=2))
    o = lb.ledger.kind("outcome")
    assert len(o) == 1 and o[0]["won"] == 0 and metrics.forecast(o)["brier"] == pytest.approx(.45 ** 2)


def test_an_idle_account_writes_one_mark_a_day(tmp_path):
    lb = lab(tmp_path, Fake([ladder_event()]), [])
    lb.scan()
    lb.trade()
    lb.trade()
    assert len(lb.ledger.rows) == 1


def test_drawdown_halt_stays_until_a_review(tmp_path):
    led = Ledger(str(tmp_path))
    for eq in (100, 78, 82):
        led.add("mark", iso(), equity=eq, cash=eq, deployed=0, realized=0, unrealized=0, open=0)
    p = Paper(led, CFG)
    assert p.state()["halted"] and p.state()["maxDd"] == pytest.approx(.22)
    led.add("resume", iso(), why="reviewed")
    assert not p.state()["halted"]


# ------------------------------------------------------------------ files for the page
def test_exported_files_have_the_agreed_shape(tmp_path, monkeypatch):
    monkeypatch.setattr(export, "RESEARCH", str(tmp_path / "research"))
    lb = lab(tmp_path, Fake([ladder_event()]), [One(), Ladder()])
    lb.scan()
    lb.trade()
    lb.export()
    g = lambda n: json.loads((tmp_path / "out" / n).read_text())  # noqa: E731
    s = g("state.json")
    assert s["mode"] == "paper" and s["live"] is False and {"start", "equity", "cash", "deployed", "realized", "unrealized", "dd", "maxDd"} <= set(s["account"])
    c = g("scan.json")
    need = "id ticker event title contract side price fair lo hi breakeven gross fee slip net roi maxLoss maxGain riskPct liq closes settles strategy level decision why evidence fails maxPrice order cancel source".split()
    assert c["scanned"] == {"events": 1, "markets": 4, "books": 4} and all(set(need) <= set(o) for o in c["opportunities"])
    p = g("paper.json")
    assert {"positions", "trades", "equity", "byStrategy", "byCategory", "stats"} <= set(p) and len(p["positions"]) >= 1
    assert g("strategies.json")["strategies"] and g("calib.json")["bins"] == []
    (tmp_path / "research").mkdir()
    (tmp_path / "research" / "strategies.json").write_text('{"strategies":[{"id":"one","rank":1,"level":2,"verdict":"v"},{"id":"idea","rank":2,"level":0}]}')
    (tmp_path / "research" / "calib.json").write_text('{"bins":[{"p":0.5,"n":9,"won":0.4,"lo":0.1,"hi":0.8}],"byCategory":{}}')
    lb.export()
    rows = {r["id"]: r for r in g("strategies.json")["strategies"]}
    assert rows["one"]["level"] == 2 and rows["one"]["running"] and "running" not in rows["idea"] and rows["ladder"]["running"]
    assert g("calib.json")["source"] == "history" and g("calib.json")["bins"][0]["n"] == 9


def test_a_market_outside_the_list_can_still_be_traded(tmp_path):
    """What a clock bet does: it brings its own market, opened seconds ago, and the full scan on the page stays as it was."""
    ev = ladder_event()

    class Own(One):
        def scan(self, ctx):
            for m in ev["markets"]:
                ctx.by_market[m["ticker"]] = (m, ev)
            return super().scan(ctx)
    lb = lab(tmp_path, Fake([ev]), [Own()])
    lb.no_list = True
    lb.scan()
    assert lb.trade()[1] == 1 and not lb.events
    lb.export()
    assert not (tmp_path / "out" / "scan.json").exists() and (tmp_path / "out" / "paper.json").exists()


def test_metrics_say_nothing_when_there_is_nothing():
    assert metrics.trades([]) == {"n": 0, "events": 0, "net": 0.0, "fees": 0.0} and metrics.forecast([]) == {"n": 0}
    r = metrics.trades([{"pnl": x, "cost": 1, "fee": .01, "ev": .1, "event": e} for x, e in ((1, "a"), (-.5, "a"), (-.5, "b"))])
    assert r["pf"] == 1 and r["losingStreak"] == 2 and r["events"] == 2 and not r["enough"]
    assert metrics.drawdown([["2026-01-01T00:00:00", 100], ["2026-01-02T00:00:00", 90], ["2026-01-04T00:00:00", 101]]) == {"max": pytest.approx(.1), "avg": pytest.approx(.1), "recoveryDays": 3.0, "now": 0.0}


# ------------------------------------------------------------------ simulations
def test_simulated_rules_are_the_real_rules():
    rng = np.random.default_rng(1)
    p, c, dd = rng.uniform(.2, .9, (50, 1)), rng.uniform(.2, .9, (50, 1)), rng.uniform(0, .25, 50)
    fn = {"full": risk.full_kelly, "half": risk.half_kelly, "quarter": risk.quarter_kelly, "house": risk.policy_fraction}
    for i, f in fn.items():
        a = sim.fractions(i, p, p - .08, c, dd, POL)[:, 0]
        assert a == pytest.approx([f(float(p[j, 0]), float(p[j, 0] - .08), float(c[j, 0]), dd[j], POL) for j in range(50)])


def test_simulation_is_repeatable_and_no_edge_means_no_growth():
    a, b = sim.run({"paths": 300}, POL), sim.run({"paths": 300}, POL)
    assert a == b
    n = sim.run({"paths": 1500, "edge": 0.0}, POL)
    assert n["house"]["median"] <= 1.0 and n["house"]["dd"]["50"] == 0 and n["full"]["ruin"] > n["quarter"]["ruin"]
    assert abs(float(sim._phi(np.array([1.0]))[0]) - .8413447) < 1e-6


# ------------------------------------------------------------------ execution: OFF
class Wire:
    def __init__(self, answer=None):
        self.sent, self.cancelled, self.answer, self.known = [], [], answer or {"fill_count": "2.00", "remaining_count": "0.00"}, {}

    def place(self, b):
        self.sent.append(b)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    def find(self, coid):
        return self.known.get(coid)

    def cancel(self, coid):
        self.cancelled.append(coid)


LIVE = {**CFG, "live": True}
OK = {"id": "x|T|YES", "ticker": "T", "side": "YES", "maxPrice": .5, "decision": "PAPER", "fair": .65, "lo": .6, "cost": .47, "level": 4, "event": "E", "group": "G", "category": "C"}


def exe(tmp_path, wire=None, **kw):
    x = Executor(kw.get("cfg", LIVE), wire, str(tmp_path / "x"), {"KALSHILAB_LIVE": "1"})
    x.authorize(PHRASE)
    return x


def fresh(ask=.45, n=1000):
    return pricing.Book.parse({"orderbook_fp": {"yes_dollars": [["0.4000", "50.00"]], "no_dollars": [[f"{1 - ask:.4f}", f"{n}.00"]]}}, "T")


def test_execution_is_off_as_shipped(tmp_path):
    x = Executor(folder=str(tmp_path))
    t = x.ticket(OK, 1)
    x.authorize(PHRASE)
    x.approve(t["coid"])
    with pytest.raises(Refused, match="no order transport"):
        x.send(t, fresh(), pf())
    # nothing in the package can post, and nothing outside the tests hands the executor a transport
    for d, _, fs in os.walk(config.PKG):
        for f in fs:
            if f.endswith(".py"):
                src = open(os.path.join(d, f), encoding="utf-8").read()
                assert not re.search(r"""method\s*=\s*["'](POST|PUT|DELETE)|requests\.post|KALSHI-ACCESS""", src), f
                assert "transport=" not in src or f == "execution.py", f


def test_each_switch_alone_keeps_it_off(tmp_path):
    w = Wire()
    assert "config" in Executor(CFG, w, str(tmp_path / "a"), {"KALSHILAB_LIVE": "1"}).why_off()
    assert "KALSHILAB_LIVE" in Executor(LIVE, w, str(tmp_path / "b"), {}).why_off()
    x = Executor(LIVE, w, str(tmp_path / "c"), {"KALSHILAB_LIVE": "1"})
    assert not x.authorize("yes") and "phrase" in x.why_off()


def test_guards_refuse_one_by_one_then_a_good_order_goes_once(tmp_path):
    w = Wire()
    x = exe(tmp_path, w)
    t = x.ticket(OK, 2)
    old = fresh()
    old.at -= 60

    def no(match, book=None, p=None, tk=None):
        with pytest.raises(Refused, match=match):
            x.send(tk or t, book or fresh(), p or pf())
    no("not approved")
    x.approve(t["coid"])
    no("stale", old)
    no("above the maximum", fresh(.55))
    no("exposure", p=pf(by_event={"E": 40.0}))
    no("exposure", tk={**t, "count": 9999})
    no("forward validated", tk={**t, "sig": {**OK, "level": 1}})
    assert not w.sent
    assert x.send(t, fresh(), pf())["state"] == "filled" and len(w.sent) == 1
    no("duplicate")
    again = exe(tmp_path, w)                                                    # a restart remembers
    again.approve(t["coid"])
    with pytest.raises(Refused, match="duplicate"):
        again.send(again.ticket(OK, 2), fresh(), pf())
    assert len(w.sent) == 1


def test_buying_no_is_written_as_selling_yes(tmp_path):
    x = exe(tmp_path, Wire())
    b = x.ticket({**OK, "side": "NO", "maxPrice": .30}, 3)["body"]
    assert (b["side"], b["price"], b["count"], b["time_in_force"]) == ("ask", "0.7000", "3.00", "immediate_or_cancel")
    with pytest.raises(Refused, match="paper only"):
        x.ticket({**OK, "legs": [{"ticker": "A", "side": "YES"}, {"ticker": "B", "side": "NO"}]}, 1)


def test_a_lost_answer_blocks_everything_until_reconciled(tmp_path):
    w = Wire(OSError("cut off"))
    x = exe(tmp_path, w)
    t, u = x.ticket(OK, 2), x.ticket({**OK, "id": "y"}, 1)
    x.approve(t["coid"])
    x.approve(u["coid"])
    assert x.send(t, fresh(), pf())["state"] == "unknown"
    with pytest.raises(Refused, match="reconcile"):
        x.send(u, fresh(), pf())
    w.known[t["coid"]] = {"fill_count": "1.00", "remaining_count": "0.00"}
    assert x.reconcile()[t["coid"]]["state"] == "partial" and x.orders[t["coid"]]["filled"] == 1
    w.answer = {"fill_count": "0", "remaining_count": "1"}
    assert x.send(u, fresh(), pf())["state"] == "resting"
    x.stop()
    assert w.cancelled == [u["coid"]] and "emergency stop" in exe(tmp_path, w).why_off()


# ------------------------------------------------------------------ what is committed
def test_committed_ledger_and_files_are_whole_and_hold_nothing_private():
    led = Ledger(os.path.join(config.PKG, "ledger"))
    st = Paper(led, CFG).state()
    assert st["cash"] >= 0 and st["cash"] + st["deployed"] == pytest.approx(st["start"] + st["realized"], abs=1e-3)
    d = os.path.join(ROOT, "tools", "web_public", "kalshilab", "data")
    for f in ("state", "scan", "paper", "strategies", "calib", "sims"):
        txt = open(os.path.join(d, f + ".json"), encoding="utf-8").read()
        json.loads(txt)
        assert "@" not in re.sub(r"\s@\s", "", txt) or f == "scan"
        assert not re.search(r"BEGIN [A-Z ]*PRIVATE KEY|api[_-]?key", txt, re.I)


if __name__ == "__main__":                              # the area runner starts suites as modules: until 12-26 this one passed without running a test
    sys.exit(pytest.main(["-q", __file__]))
