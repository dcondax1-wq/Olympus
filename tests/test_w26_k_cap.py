"""k-cap: the whole Kalshi agency together after the 12-26 merge: every strategy loads, nothing can send an order, the ledger is untouched, the ranking adds up. No network."""
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path[:0] = [os.path.join(ROOT, "research", "kalshi26", "k-cap"), os.path.join(ROOT, "tests")]
from kalshilab import base, execution, store  # noqa: E402
import kx  # noqa: E402

RANK = os.path.join(ROOT, "research", "kalshi26", "ranking.json")


def test_every_strategy_loads_with_its_own_id():
    s, bad = base.load_strategies()
    assert bad == [], bad
    ids = [x.id for x in s]
    assert len(ids) == len(set(ids)) and "metals_clock" in ids and "ladder" in ids
    for x in s:
        assert 0 <= x.level <= 5 and x.name


def test_real_orders_are_still_off(tmp_path):
    e = execution.Executor(folder=str(tmp_path))
    assert e.why_off().startswith("no order transport")
    e.authorize(execution.PHRASE)
    assert e.why_off()
    pat = re.compile(r"portfolio/orders|KALSHI-ACCESS|method\s*=\s*[\"'](POST|PUT|DELETE)", re.I)
    files = glob.glob(ROOT + "/kalshilab/**/*.py", recursive=True) + glob.glob(ROOT + "/research/kalshi26/**/*.py", recursive=True)
    hit = [os.path.relpath(f, ROOT) for f in files if pat.search(open(f, encoding="utf-8").read())]
    assert hit == [], hit


def test_the_shared_ledger_is_whole():
    f = os.path.join(ROOT, "kalshilab", "ledger", "signals-2026-12.jsonl")
    rows = [json.loads(x) for x in open(f, encoding="utf-8") if x.strip()]
    assert rows and [r["i"] for r in rows] == list(range(len(rows)))
    assert all(a["hash"] == b["prev"] for a, b in zip(rows, rows[1:]))
    # tonight's lanes add nothing to it: compared with the branch point when git knows it
    r = subprocess.run(["git", "diff", "--name-only", "23cfd2dd", "HEAD", "--", "kalshilab/ledger", "kalshilab/execution.py"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode == 0:
        assert r.stdout.strip() == ""


def test_every_lane_file_is_real_json_with_items():
    for f in glob.glob(os.path.join(ROOT, "research", "wave1226", "k-*.json")):
        d = json.load(open(f, encoding="utf-8"))
        assert d["lane"] and d["summary"] and isinstance(d["items"], list), f
        assert all(i.get("t") and i.get("k") in ("new", "fix", "found", "test", "result") for i in d["items"]), f


def test_the_check_kit():
    assert kx.fee(.5, 1) == .0175 and kx.fee(.52, 1) == .0175 and kx.fee(.5, 100) == 1.75
    p, lo, hi, z = kx.boot([.5, -.5] * 50, [.5] * 100, [i // 2 for i in range(100)], B=500)
    assert p == lo == hi == 0 and z == 1
    d, n = kx.weekly(100, .10, .53, 1000, 14)
    assert n == 3 and abs(d - 4.2) < 1e-9
    assert kx.weekly(1000, .10, .53, 5, 14)[1] == 5


def test_the_ranking_adds_up():
    r = json.load(open(RANK, encoding="utf-8"))
    rows = r["strategies"]
    assert rows and [x["rank"] for x in rows] == list(range(1, len(rows) + 1))
    for x in rows:
        assert x["verdict"] in ("paper", "watch", "dead", "guard") and x["n"] is not None and x["why"]
        for b in ("100", "1000"):
            w = x["perWeek"][b]
            assert w["low"] <= w["mid"], x["id"]
        if x["verdict"] == "dead":
            assert x["perWeek"]["100"]["mid"] <= 0, x["id"]
    mids = [x["perWeek"]["1000"]["mid"] for x in rows if x["verdict"] == "paper"]
    assert mids == sorted(mids, reverse=True)


# ------------------------------------------------------------------ the wire lines, applied (12-26)
from kalshilab import config, export, risk  # noqa: E402
from kalshilab.models import clock  # noqa: E402
POL = config.load()["policy"]


def test_the_clock_range_is_halved_like_its_estimate():
    f, lo, hi = clock.prob()
    raw, se = clock.WON / clock.N, ((clock.WON / clock.N) * (1 - clock.WON / clock.N) / (clock.N * 2 / 3)) ** .5
    assert abs(f - (raw + clock.PRICE) / 2) < 1e-4 and abs((hi - lo) - 1.96 * se) < 2e-4 and config.load()["versions"]["metals_clock"] == clock.VERSION


def test_a_drawdown_alone_never_silences_a_bet():
    s = dict(fair=.65, lo=.62, cost=.55, level=3, event="e", group="g", category="c")
    dd = lambda e: risk.size(s, risk.Portfolio(e, e, 100.0), POL)  # noqa: E731
    assert dd(100)["count"] == 1 and dd(88)["count"] == 1 and dd(82)["count"] == 1 and dd(82)["limit"] == "one contract"
    assert dd(79)["count"] == 0 and "drawdown stop" in dd(79)["limit"]
    assert risk.size(s, risk.Portfolio(30, 30, 30), POL)["count"] == 0                       # too small an account is still never rounded up
    assert risk.size({**s, "fair": .5, "lo": .45}, risk.Portfolio(88, 88, 100), POL)["count"] == 0      # no edge, no bet


def _clock_lab(tmp_path, ask):
    """the real strategy on a fake exchange at 16:45:20 New York"""
    import datetime as dt
    from test_kalshilab import CFG, Fake
    from kalshilab.strategies.metals_clock import MetalsClock
    now = dt.datetime(2027, 1, 5, 21, 45, 20, tzinfo=dt.timezone.utc)
    ev = []
    for s in ("KXGOLD15M", "KXSILVER15M"):
        t = f"{s}-27JAN051700-00"
        ev.append({"event_ticker": t[:-3], "series_ticker": s, "category": "Commodities", "title": s, "markets": [
            {"ticker": t, "event_ticker": t[:-3], "title": s, "status": "active", "market_type": "binary", "close_time": "2027-01-05T22:00:00Z", "yes_bid_dollars": f"{ask - .02:.4f}",
             "yes_ask_dollars": f"{ask:.4f}", "yes_bid_size_fp": "500", "yes_ask_size_fp": "500"}]})
    fk = Fake(ev)
    fk.market = lambda t: next(m for e in ev for m in e["markets"] if m["ticker"] == t)
    return fk, MetalsClock, now, CFG


def test_the_paper_clock_follows_the_tested_rule_to_70c(tmp_path):
    from kalshilab.base import Ctx
    from kalshilab.pricing import Book, FeeModel
    from kalshilab.scanner import complete
    for ask, want in ((.50, "PAPER"), (.62, "PAPER"), (.70, "PAPER"), (.71, "PASS")):
        fk, MC, now, cfg = _clock_lab(tmp_path, ask)
        import time
        c = Ctx(fk, None, cfg, now=now, events=fk.ev)
        c.fees = lambda e: FeeModel()
        for t in c.by_market:
            c.books[t] = Book.parse({"orderbook_fp": {"yes_dollars": [[f"{ask - .02:.4f}", "500"]], "no_dollars": [[f"{1 - ask:.4f}", "500"]]}}, t, time.time())
        rows = MC().scan(c)
        assert len(rows) == 2 and all(r["version"] == "clock-2" and r["test"]["cap"] == .70 for r in rows)
        s = complete(rows[0], MC(), c, risk.Portfolio(100, 100, 100), cfg)
        assert s["decision"] == want, (ask, s["reason"])
        assert s["qty"] == (1 if want == "PAPER" else 0)
        big = complete(rows[0], MC(), c, risk.Portfolio(1000, 1000, 1000), cfg)
        assert big["qty"] == (10 if want == "PAPER" else 0)
        assert complete(rows[0], MC(), c, risk.Portfolio(79, 79, 100), cfg)["qty"] == 0          # the -20% stop beats the test


def test_skipped_windows_are_written_down_before_the_result(tmp_path):
    """over 70c, no quote, or no answer from the market: the window is in the ledger as skipped, its result follows, and it never becomes a bet"""
    import time
    from kalshilab.base import Ctx
    from kalshilab.paper import Paper
    from kalshilab.pricing import Book, FeeModel
    from kalshilab.scanner import complete
    for how, want in (("dear", "over 70c"), ("empty", ""), ("silent", "did not answer")):
        fk, MC, now, cfg = _clock_lab(tmp_path, .74)
        if how == "silent":
            from kalshilab.api import ApiError

            def gone(t):
                raise ApiError(503, "no answer")
            fk.market = gone
        c = Ctx(fk, None, cfg, now=now, events=fk.ev)
        c.fees = lambda e: FeeModel()
        for t in c.by_market:
            c.books[t] = Book.parse({"orderbook_fp": {"yes_dollars": [], "no_dollars": []} if how == "empty" else {"yes_dollars": [["0.7200", "500"]], "no_dollars": [["0.2600", "500"]]}}, t, time.time())
        sig = [complete(r, MC(), c, risk.Portfolio(100, 100, 100), cfg) for r in MC().scan(c)]
        assert len(sig) == 2 and all(s["decision"] == "PASS" and s["qty"] == 0 and s["reason"].startswith("skipped: ") and want in s["reason"] for s in sig), (how, sig)
        assert all((s.get("price") is None) == (how != "dear") for s in sig)
        p = Paper(store.Ledger(str(tmp_path / how)), cfg)
        at = "2027-01-05T21:45:21+00:00"
        assert p.record(sig, at) == 2 and p.record(sig, at) == 0                       # once, however often the scanner looks
        assert p.enter(sig, c)[0] == 0 and not p.state()["open"]

        class Api:
            @staticmethod
            def markets(ts):
                return [{"ticker": t, "status": "finalized", "result": "yes"} for t in ts]
        p.settle(Api, "2027-01-05T22:10:00+00:00")
        done = p.led.kind("outcome")
        assert len(done) == 2 and all(r["won"] == 1 and r["version"] == "clock-2" for r in done)
        assert p.state()["equity"] == 100
        export.calib_json(p, at), export.paper_json(p, at), export.state(p, cfg, at, [], [])       # the page files still build


def test_the_page_copies_are_the_same_as_their_sources():
    for a, b in (("research/kalshi26/ranking.json", "ranking.json"), ("research/kalshi26/k-econ/calendar.json", "econ_calendar.json"), ("docs/kalshilab/EXECUTIVE_SUMMARY.md", "summary.md")):
        assert open(os.path.join(ROOT, a), encoding="utf-8").read() == open(os.path.join(ROOT, "tools/web_public/kalshilab/data", b), encoding="utf-8").read(), b


def test_one_stop_line_everywhere():
    old = re.compile(r"moves over 58c|58% won over 60")
    for f in glob.glob(ROOT + "/docs/kalshilab/*.md") + glob.glob(ROOT + "/research/kalshilab/*.json") + glob.glob(ROOT + "/tools/web_public/kalshilab/data/*.json") + glob.glob(ROOT + "/tools/web_public/kalshilab/js/*.js"):
        assert not old.search(open(f, encoding="utf-8").read()), f
    sim = json.load(open(os.path.join(ROOT, "research", "kalshi26", "k-cap", "stopline.json"), encoding="utf-8"))
    assert sim
    card = next(s for s in json.load(open(ROOT + "/tools/web_public/kalshilab/data/strategies.json", encoding="utf-8"))["strategies"] if s["id"] == "metals_clock")
    assert "45 or fewer of 100" in card["fails"] and "45 of 100" in open(ROOT + "/docs/kalshilab/VALIDATION_PLAN.md", encoding="utf-8").read()


def test_older_versions_keep_their_own_record():
    row = lambda v, pnl: dict(pos="P", sid="s", strategy="metals_clock", event="e" + str(v), group="g" + str(v), category="C", qty=1, cost=.5, fee=.01, ev=.01, slip=0, pnl=pnl, paid=0,  # noqa: E731
                              closedAt="2026-12-28T00:00:00+00:00", results=[1], **({"version": v} if v else {}))

    class P:
        cfg, marks = config.load(), {}

        class led:  # noqa: N801
            kind = staticmethod(lambda k: [])

        def state(self):
            return dict(open={}, closed=[row(None, 1), row("clock-2", -1)], equity=100, curve=[], fees=0, start=100)
    by = export.paper_json(P(), "2026-12-28T00:00:00+00:00")["byStrategy"]
    assert by["metals_clock"]["net"] == -1 and by["metals_clock (before clock-2)"]["net"] == 1


if __name__ == "__main__":                              # the area runner starts suites as modules: without this nothing would run
    import pytest
    sys.exit(pytest.main(["-q", __file__]))
