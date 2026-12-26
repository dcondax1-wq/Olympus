"""Red team: ways the paper record could have looked better than it is. Each test failed before its fix. No network.
   python -m pytest -q tests/test_w26_k_red.py"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
from kalshilab import metrics  # noqa: E402
from test_kalshilab import Fake, One, lab, ladder_event  # noqa: E402


def pos(event, group, pnl, i=0):
    return {"event": event, "group": group, "pnl": pnl, "cost": .5, "fee": .01, "ev": .02, "slip": 0}


def test_bets_that_win_and_lose_together_count_once():
    """Gold and silver at 16:45 end the same way 82% of the time and share one `group`: 20 such pairs are 20 draws, not 40."""
    rows = [pos(f"{m}{i}", f"g{i}", .5 if i % 2 else -.4) for i in range(20) for m in ("gold", "silver")]
    pair = metrics.trades(rows)
    one = metrics.trades([pos(f"gold{i}", f"g{i}", 1. if i % 2 else -.8) for i in range(20)])
    assert pair["events"] == 20 and pair["enough"] is False
    assert abs((pair["winHi"] - pair["winLo"]) - (one["winHi"] - one["winLo"])) < 1e-9      # the win rate's range too
    assert abs((pair["perEventHi"] - pair["perEventLo"]) - (one["perEventHi"] - one["perEventLo"])) < 1e-9


def test_a_fall_right_after_the_start_is_a_drawdown():
    """The first mark is written after the first bet, so the money lost before it was missing from the page's drawdown."""
    d = metrics.drawdown([["2026-12-26T00:00:00+00:00", 90.0], ["2026-12-27T00:00:00+00:00", 95.0]], start=100.0)
    assert abs(d["max"] - .10) < 1e-9 and abs(d["now"] - .05) < 1e-9


def test_repeating_the_market_earns_no_forecast_skill():
    """A forecast equal to the middle of the market knows nothing. Scored against the ask it looked skilled."""
    rows = [{"fair": .5, "price": .55, "mid": .5, "won": i % 2} for i in range(40)]
    assert abs(metrics.forecast(rows)["skill"]) < 1e-9


def test_the_middle_is_written_down_with_the_forecast(tmp_path):
    f = Fake([ladder_event(asks=(.10, .30, .40, .24))])
    L = lab(tmp_path, f, [One()])
    L.scan(); L.trade()
    f.final = {"EV-1": "yes"}
    for r in L.ledger.kind("signal"):
        assert abs(r["sig"]["mid"] - .29) < 1e-9 and abs(r["sig"]["price"] - .30) < 1e-9


def test_an_open_bet_is_worth_what_the_bids_would_pay(tmp_path):
    """Three contracts were valued at the best bid although only two were wanted there."""
    f = Fake([ladder_event(asks=(.10, .30, .40, .24))])
    L = lab(tmp_path, f, [One()])
    L.scan(); L.trade()
    q = next(iter(L.paper.state()["open"].values()))["qty"]
    f.over["EV-1"] = {"ticker": "EV-1", "orderbook_fp": {"yes_dollars": [["0.2000", "1.00"], ["0.2800", "2.00"]], "no_dollars": [["0.7000", "9.00"]]}}
    L.scan()
    L.paper.mark(L.last[1], "2026-12-26T00:00:00+00:00")
    st = L.paper.state()
    assert q == 3 and abs(st["equity"] - st["cash"] - (2 * .28 + .20)) < 1e-6       # 3 since the 1% cap for unproven ideas (k-cap)


class Two(One):
    id = "two"


def test_the_same_contracts_are_not_bought_twice(tmp_path):
    """Two strategies that like the same contract share the size on offer. Before: each got its own half of the same 4 contracts, a third would have had 6 of 4."""
    class Three(One):
        id = "three"
    ev = ladder_event(asks=(.10, .30, .40, .24), n=4)
    cfg = json.loads(json.dumps(__import__("kalshilab.config", fromlist=["x"]).load()))
    cfg["policy"].update(max_depth=1.0, max_trade=.5, max_event=.9, max_group=.9, max_category=.9, max_total=.9, min_cash=0.0, kelly_fraction=1.0)
    L = lab(tmp_path, Fake([ev]), [One(), Two(), Three()], cfg)
    L.scan(); L.trade()
    got = sum(p["qty"] for p in L.paper.state()["open"].values())
    assert 0 < got <= 3                                   # 2 of 4, then half of the 2 left, then nothing


def test_a_bet_with_a_time_limit_is_not_filled_late(tmp_path):
    """The clock bet exists for 60 seconds. A slow scan could fill it minutes later at a price that already knew the move."""
    L = lab(tmp_path, Fake([ladder_event(asks=(.10, .30, .40, .24))]), [One(until="2026-01-01T00:00:00+00:00")])
    L.scan(); L.trade()
    assert not L.paper.state()["open"] and L.ledger.kind("miss")[0]["why"] == "too late: the bet's time was over"


def test_a_half_filled_set_is_not_free(tmp_path):
    """One leg runs away, the others are bought: in real life they must be sold again at the bid. Paper called it a free miss."""
    from kalshilab.builtin.ladder import Ladder
    cfg = json.loads(json.dumps(__import__("kalshilab.config", fromlist=["x"]).load()))
    cfg["paper"]["start"] = 10000.0
    f = Fake([ladder_event((.10, .28, .38, .12))])
    L = lab(tmp_path, f, [Ladder()], cfg)
    assert L.scan()[0][0]["decision"] == "PAPER"
    f.over["EV-3"] = {"ticker": "EV-3", "orderbook_fp": {"yes_dollars": [], "no_dollars": []}}
    L.trade()
    assert L.ledger.kind("miss")[0]["stuck"] > .06        # three legs, 2c of spread each, plus two fees each


def test_forty_wins_without_a_loss_prove_nothing():
    """At 95c a rule with no edge often shows 40 wins in a row; a range made of wins alone sits above zero whatever the truth."""
    row = lambda i, won: {"pnl": .05 if won else -.95, "cost": .95, "fee": 0.0, "ev": 0.0, "event": f"E{i}"}  # noqa: E731
    assert not metrics.trades([row(i, True) for i in range(40)])["enough"]
    assert not metrics.trades([row(i, i > 1) for i in range(40)])["enough"]
    assert metrics.trades([row(i, i % 5 > 0) for i in range(40)])["enough"]


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main(["-q", __file__]))
