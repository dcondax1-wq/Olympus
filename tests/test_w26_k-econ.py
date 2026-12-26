"""k-econ: release study, calendar and the watched-only strategy. No network, a few seconds.   python -X utf8 "tests/test_w26_k-econ.py" """
import datetime as dt, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "research", "kalshi26", "k-econ")
sys.path[:0] = [ROOT, D]
import study, vintages  # noqa: E402
from kalshilab import base  # noqa: E402
from kalshilab.strategies import econ_nowcast as en  # noqa: E402
UTC = dt.timezone.utc
CHART = [{"chart": {"subcaption": "2026-10"}, "dataset": [{"seriesname": "CPI Inflation", "data": [{"value": "0.1", "tooltext": "CPI Inflation{br}10/14{br}0.1{br}"}, {"value": "0.2", "tooltext": "CPI Inflation{br}10/15{br}0.2{br}"}, {"value": ""}]},
          {"seriesname": "Actual CPI Inflation", "data": [{"value": ""}, {"value": "0.35", "tooltext": "x"}]}]}]


def test_nowcast_dates_come_from_the_point():
    """the older study counted the chart's release lines as days, so a value could be dated too early"""
    v = vintages.points(CHART)["2026-10"]["cpi"]
    assert v == {"d": [["2026-10-14", .1], ["2026-10-15", .2]], "a": .35}


def test_nothing_is_known_before_it_is_published():
    V = {"2026-10": {"d": [["2026-10-14", .1], ["2026-10-15", .2]]}}; at = lambda d, h: dt.datetime(2026, 10, d, h, tzinfo=study.NY).timestamp()
    assert study.known(V, "2026-10", at(15, 17))[1] == .1 and study.known(V, "2026-10", at(15, 18))[1] == .2 and study.known(V, "2026-10", at(14, 9)) is None


def test_price_is_the_ask_and_the_fee_is_in():
    r = {"t": "A", "e": "E", "s": "KXCPI", "q": {"12": [.40, .43, 5]}, "ct": 1790000000, "yes": True, "day": "2026-09-21"}
    y, n = study.bet(r, "yes", 12), study.bet(r, "no", 12)
    assert y["p"] == .43 and n["p"] == .60 and y["won"] and not n["won"] and y["fee"] >= .07 * .43 * .57 and abs(y["pnl"] - (1 - .43 - y["fee"])) < 1e-9
    assert study.quote({"q": {"12": [.40, .50, 5]}}, 12) is None and study.quote({"q": {"12": [0, .02, 5]}}, 12) is None


def test_files_agree():
    r = json.load(open(os.path.join(D, "results.json"))); b = json.load(open(os.path.join(D, "bets.json")))["bets"]
    assert r["variants"] == 40 == len(r["table"]) and not r["value_and_result_disagree"] and 0 < len(b) <= 1500
    assert sum(x["all"]["n"] for k, x in r["table"].items() if k[0] in "MN" or k == study.LEAD) == len(b)
    for x in b:
        lim = x["time_utc"][:10]
        assert x.get("nowcast", [""])[0] <= lim <= x["day"] and 0 < x["price"] < 1 and x["result"] in ("won", "lost")
    c = json.load(open(os.path.join(D, "calendar.json")))["releases"]
    assert len(c) >= 7 and all(x["release_ny"] and x["name"] and x["says"] for x in c)
    for x in c:
        L = [z for z in x.get("ladder", [])]
        assert all(p["bid"] <= q["ask"] + .05 for p, q in zip(L[1:], L))        # a higher bar is never clearly dearer


def test_strategy_only_watches():
    m = lambda t, b, a, k: dict(ticker=t, status="active", market_type="binary", strike_type="greater", floor_strike=k, close_time="2027-01-13T13:29:00Z", yes_bid_dollars=str(b), yes_ask_dollars=str(a), yes_bid_size_fp="50", yes_ask_size_fp="50")
    e = dict(event_ticker="KXCPI-26DEC", series_ticker="KXCPI", markets=[m("A", .43, .44, -.1), m("B", .10, .11, 0.0)])
    s = en.EconNowcast(); s.source = lambda k: {"2026-12": {"CPI Inflation": .02}}
    ctx = lambda now: base.Ctx(None, None, {"scan": {"min_close_min": 5, "max_days": 60, "max_book_age_s": 60}}, now=now, events=[e])
    r = s.scan(ctx(dt.datetime(2027, 1, 12, 23, tzinfo=UTC)))
    assert s.level == 0 and r and all(x["lo"] <= x["fair"] <= x["hi"] for x in r)
    assert all(x["fair"] < {("A", "YES"): .44, ("B", "YES"): .11}[(x["ticker"], x["side"])] for x in r)      # fair is under the ask: never a trade
    assert s.scan(ctx(dt.datetime(2026, 12, 26, tzinfo=UTC))) == [] and "PENDING" not in en.EVIDENCE
    s.source = lambda k: {}; assert s.scan(ctx(dt.datetime(2027, 1, 12, 23, tzinfo=UTC))) == []
    assert en.lines(CHART) == {"2026-10": {"CPI Inflation": .2}} and en.period("KXGDP", "KXGDP-27JAN28", dt.datetime(2027, 1, 28)) == "2026-Q4"


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main(["-q", __file__]))
