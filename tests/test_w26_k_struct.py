"""k-struct: the set finder must find a planted gap, find none in clean prices, and never trust strikes that lie. No network."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "research", "kalshi26", "k-struct"))
import structlib as s
import match


def test_clean_ladder_has_no_gap():
    legs = [("a", (10, 1), "HI", .60, .62, 1), ("b", (20, 1), "HI", .40, .42, 1), ("r", (10, 1), (20, 1), .19, .21, 1)]
    assert s.cycles(legs) is None


def test_range_against_steps():
    # range 10-20 for sale at 10c, but the two steps say it is worth 18c at the worst prices: buy the range, sell the difference
    legs = [("a", (10, 1), "HI", .60, .62, 1), ("b", (20, 1), "HI", .40, .42, 1), ("r", (10, 1), (20, 1), .08, .10, 1)]
    edge, L = s.cycles(legs)
    assert sorted(L) == [("a", "NO"), ("b", "YES"), ("r", "YES")]
    want = 1 - (.40 + .42 + .10) - s.fee1(.60) - s.fee1(.42) - s.fee1(.10)
    assert abs(edge - want) < 1e-9
    # whatever the number is, the set pays at least $1
    for x in (5, 15, 25):
        pay = (not x > 10) + (x > 20) + (10 < x <= 20)
        assert pay == 1


def test_wrong_order_steps():
    edge, L = s.cycles([("easy", (10, 1), "HI", .30, .32, 1), ("hard", (20, 1), "HI", .40, .42, 1)])
    assert sorted(L) == [("easy", "YES"), ("hard", "NO")] and edge > 0


def test_grid_closes_the_hole_between_ranges():
    ms = [{"strike_type": "less", "cap_strike": 50}, {"strike_type": "between", "floor_strike": 50, "cap_strike": 51}, {"strike_type": "between", "floor_strike": 52, "cap_strike": 53}, {"strike_type": "greater", "floor_strike": 53}]
    legs = [(str(i), *s.cut(m), None, .2, 1) for i, m in enumerate(ms)]
    assert s.bucket_grid(ms) == 1
    edge, L = s.cycles(legs, 1)
    assert len(L) == 4 and abs(edge - (1 - 4 * (.2 + s.fee1(.2)))) < 1e-9
    assert s.cycles(legs, 0) is None          # without proof that results are whole numbers nothing is claimed


def test_strikes_that_lie_are_dropped():
    assert s.cut({"strike_type": "less", "floor_strike": 9, "cap_strike": 10}) is None


def test_fee_and_size_walk_the_book():
    a, b = s.Leg([(.40, 10), (.60, 100)], .07), s.Leg([(.50, 30)], .07)
    n, profit, cost, fees, one = s.size([a, b], 1)
    assert n == 10 and abs(cost + profit - 10) < 1e-9 and fees > 0
    assert abs(profit - (10 - 4 - 5 - .168 - .175)) < 2e-4
    assert s.size([a, s.Leg([], .07)], 1)[0] == 0


def test_yes_ask_comes_from_the_no_bids():
    b = {"orderbook_fp": {"no_dollars": [["0.30", "5"], ["0.35", "0.4"]], "yes_dollars": [["0.60", "7"]]}}
    assert s.kalshi_asks(b, "YES") == [(.70, 5)] and s.kalshi_asks(b, "NO") == [(.40, 7)]


def test_deadlines_on_two_venues():
    d = match.end_day
    assert d("Before Jan 1, 2028") == d("by December 31, 2027?") == d("before 2028") == d("in 2027")
    assert d("before Jul 1, 2027") != d("by December 31, 2027")
    k = s.deadline({"rules_primary": "If X happens before Jan 1, 2027, then the market resolves to Yes."})
    assert k[1] == (2027, 1, 1)
    assert s.deadline({"rules_primary": "If X is above 5 on Jan 1, 2027, then Yes."}) is None      # a day, not a deadline


def test_paper_strategy_loads_and_finds_a_linked_gap():
    from datetime import datetime, timezone
    from kalshilab import base, config
    found, bad = base.load_strategies()
    st = {x.id: x for x in found}["k_struct_linked"]
    assert not bad

    def m(t, kind, bid, ask, **k):
        return {"ticker": t, "strike_type": kind, "yes_bid_dollars": str(bid), "yes_ask_dollars": str(ask), "yes_bid_size_fp": "50", "yes_ask_size_fp": "50", "status": "active",
                "market_type": "binary", "close_time": "2027-01-05T23:00:00Z", **k}
    game = {"event_ticker": "KXNBAGAME-27JAN05AAABBB", "series_ticker": "KXNBAGAME", "category": "Sports", "markets": [m("KXNBAGAME-27JAN05AAABBB-AAA", "structured", .50, .52), m("KXNBAGAME-27JAN05AAABBB-BBB", "structured", .48, .50)]}
    spread = {"event_ticker": "KXNBASPREAD-27JAN05AAABBB", "series_ticker": "KXNBASPREAD", "category": "Sports", "markets": [m("KXNBASPREAD-27JAN05AAABBB-AAA3", "greater", .60, .62, floor_strike=3.5)]}
    ctx = base.Ctx(None, None, config.load(), now=datetime(2027, 1, 5, tzinfo=timezone.utc), events=[game, spread])
    got = st.scan(ctx)
    assert len(got) == 1 and got[0]["payout"] == 1 and {"ticker": "KXNBASPREAD-27JAN05AAABBB-AAA3", "side": "NO"} in got[0]["legs"]
    spread["markets"][0].update(yes_bid_dollars="0.38", yes_ask_dollars="0.40")
    assert st.scan(ctx) == []



def test_a_ticker_without_a_dash_does_not_stop_the_rule():
    from types import SimpleNamespace
    from kalshilab.strategies.k_struct_linked import Linked
    ev = [{"event_ticker": "ODD", "series_ticker": "ODD", "markets": [{"ticker": "ODD", "strike_type": "custom"}]}]
    ctx = SimpleNamespace(events=ev, cfg={"paper": {"basket_haircut": .01}}, tradable=lambda m: True, quote=lambda m: (None, 0, None, 0))
    assert Linked().scan(ctx) == []


if __name__ == "__main__":                              # the area runner starts suites as modules: without this nothing would run
    import pytest
    sys.exit(pytest.main(["-q", __file__]))
