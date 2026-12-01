"""day-tpalert (2026-12-01): the "your call" alert at >= +2.5R best excursion and a turn, one per trade, logged with its outcome.

Pure state + synthetic bars, nothing sent to any broker or phone (the sender is a list).

    python -X utf8 -m tests.test_tpalert
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pandas as pd  # noqa: E402

from engine import alert_bus, msg_style, tp_alert as T  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        FAILS.append(name)


ET0 = 1796050800                       # an entry at a 5m open (2026-11-30 ~10:00 ET; only differences matter)
ENTRY, STOP0 = 25000.0, 24990.0        # R = 10 points


def bars5(n_before=30, closes_after=(), base=24995.0):
    """30 flat 5m bars before the entry (EMA20 ~ base), then the given closes from the entry bar on."""
    rows = [{"time": ET0 - 300 * (n_before - i), "open": base, "high": base + 1, "low": base - 1, "close": base} for i in range(n_before)]
    for i, c in enumerate(closes_after):
        rows.append({"time": ET0 + 300 * i, "open": c, "high": c + 1, "low": c - 1, "close": c})
    return pd.DataFrame(rows)


def bars1(highs, d=1):
    rows = []
    for i, h in enumerate(highs):
        if d == 1:
            rows.append({"time": ET0 + 60 * i, "open": ENTRY, "high": h, "low": ENTRY - 1, "close": h - 1})
        else:
            rows.append({"time": ET0 + 60 * i, "open": ENTRY, "high": ENTRY + 1, "low": h, "close": h + 1})
    return pd.DataFrame(rows)


def pos(**kw):
    p = {"key": "ab:test:%d" % ET0, "name": "ATLAS 25K", "lane": "atlas", "entry_t": ET0, "dir": 1, "entry": ENTRY, "stop0": STOP0,
         "target": 27456.0, "qty": 2, "closing": False, "paper": False}
    p.update(kw)
    return p


def watch(news=False):
    sent = []
    path = os.path.join(tempfile.mkdtemp(), "tp_alerts.jsonl")
    w = T.Watch(path=path, send=lambda ev: sent.append(ev) or "queued", news=lambda now: news)
    return w, sent, path


def rows(path):
    try:
        return [json.loads(x) for x in open(path, encoding="utf-8")]
    except OSError:
        return []


# a long that ran to +2.6R (high 25026) by the 3rd 1m bar; 5m closes: up to 25022, then a closed 5m bar back at 24999 (< EMA20)
UP5 = bars5(closes_after=(25015.0, 25022.0, 25021.0, 25019.0, 24999.0))
NOW = ET0 + 300 * 5 + 2                # the 5th 5m bar after the entry has closed
UP1 = bars1([25008, 25018, 25026, 25020, 25012])


def t_fires_once():
    w, sent, path = watch()
    r = w.check(pos(), 25019.0, UP5, UP1, NOW)
    check("fires at +2.6R best + a closed 5m bar back below the EMA20", r is not None and r["why"] in ("ema", "giveback"), r)
    check("one push sent, kind tp_alert, never topic-gated", len(sent) == 1 and sent[0]["kind"] == "tp_alert"
          and alert_bus.topic_of(sent[0])[0] is None, sent)
    check("R at the alert is the open profit (+1.9R) and best 2.6R", r and r["r"] == 1.9 and r["best_r"] == 2.6, r)
    check("logged: time, account, R, price", rows(path) and {"t", "acct", "r", "price", "usd"} <= set(rows(path)[0]), rows(path))
    r2 = w.check(pos(), 25010.0, UP5, UP1, NOW + 60)
    check("never twice for the same trade", r2 is None and len(sent) == 1, (r2, sent))
    w2 = T.Watch(path=path, send=lambda ev: sent.append(ev) or "queued", news=lambda now: False)
    check("never twice after a restart (the log is the memory)", w2.check(pos(), 25010.0, UP5, UP1, NOW + 120) is None and len(sent) == 1)


def t_ema_turn_only():
    # best +2.6R, mark still +2.2R (only 15% given back): fires on the 5m EMA20 close only
    w, sent, _ = watch()
    r = w.check(pos(), 25022.0, UP5, UP1, NOW)
    check("EMA20 turn alone fires (giveback 15%)", r is not None and r["why"] == "ema", r)
    # the same bars but the last 5m bar closed ABOVE the EMA: no turn, no alert
    up = bars5(closes_after=(25015.0, 25022.0, 25021.0, 25019.0, 25021.0))
    w, sent, _ = watch()
    check("no turn (5m close above the EMA, 15% back): no alert", w.check(pos(), 25022.0, up, UP1, NOW) is None and not sent)


def t_not_at_24():
    w, sent, _ = watch()
    b1 = bars1([25008, 25018, 25024, 25020, 25012])          # best +2.4R
    check("not at +2.4R best (even with a turn and a 50% giveback)", w.check(pos(), 25012.0, UP5, b1, NOW) is None and not sent)


def t_giveback():
    w, sent, _ = watch()
    b1 = bars1([25010, 25030, 25025])                        # best +3.0R
    r = w.check(pos(), 25017.0, None, b1, ET0 + 200)          # 13 of 30 points given back = 43% (no 5m bars at all)
    check("giveback >= 40% of the best fires without the EMA", r is not None and r["why"] == "giveback", r)
    w, sent, _ = watch()
    check("giveback 33% alone does not", w.check(pos(), 25020.0, None, b1, ET0 + 200) is None)


def t_short():
    w, sent, _ = watch()
    b1 = bars1([24992, 24980, 24970, 24975], d=-1)           # short from 25000, stop 25010: best +3.0R
    r = w.check(pos(dir=-1, stop0=25010.0, target=24900.0), 24988.0, None, b1, ET0 + 250)
    check("a short: +3R best, 60% given back -> fires", r is not None and r["r"] == 1.2 and "short" in r["text"], r)


def t_news_quiet():
    w, sent, path = watch(news=True)
    check("quiet in the -2/+2 min news window", w.check(pos(), 25019.0, UP5, UP1, NOW) is None and not sent and not rows(path))
    w.news = lambda now: False
    check("goes after the window if the turn still holds", w.check(pos(), 25019.0, UP5, UP1, NOW + 180) is not None and len(sent) == 1)
    # the real window: a release at NOW + 60 holds NOW
    import engine.multi_account as MA
    keep = MA.tier1_releases
    MA.tier1_releases = lambda day: [NOW + 60]
    try:
        check("in_news: -2 min before a Tier-1 release", T.in_news(NOW) and not T.in_news(NOW + 60 + 120))
    finally:
        MA.tier1_releases = keep


def t_closing():
    w, sent, _ = watch()
    check("never while the trade is already closing", w.check(pos(closing=True), 25019.0, UP5, UP1, NOW) is None and not sent)


def t_lookahead():
    # the 2.5R high comes in a 1m bar AFTER `now`'s data? decide only sees what it is given: bars before the entry never count
    pre = pd.DataFrame([{"time": ET0 - 60, "open": ENTRY, "high": 25040.0, "low": ENTRY, "close": ENTRY}])
    b1 = pd.concat([pre, bars1([25005, 25008])], ignore_index=True)
    w, sent, _ = watch()
    check("a high before the entry bar never counts", w.check(pos(), 25001.0, UP5, b1, NOW) is None)


def t_message():
    for name in ("ATLAS 25K", "ATLAS 25K funded", "Zlarior 25K #2", "MFFUEVBLDR1234567 Zlarior 50K", "Rapid EOD 25K"):
        s = T.message(name, 1, 2.6, 330.0, 27456.0)
        check(f"message <= 110 chars, emoji first, $ and no id ({name})",
              len(s) <= 110 and s.startswith("\U0001F4E3") and "$" in s and "1234567" not in s, s)
    s = T.message("ATLAS 25K", 1, 2.6, 330.0, 27456.0)
    check("the example sentence", s == "\U0001F4E3 ATLAS 25K long is +2.6R (+$330) and turning: your call, target 27,456.", s)
    check("msg_style passes it unchanged (R kept, every channel)", msg_style.sentence({"kind": "tp_alert"}, s, "") == s,
          msg_style.sentence({"kind": "tp_alert"}, s, ""))
    long_nm = "A very long custom extra account label here"
    s2 = T.message(long_nm, -1, 3.1, 1234.5, 21234.25)
    check("a long name still fits 110", len(s2) <= 110 and s2.endswith("."), s2)


class FakeAd:
    name = "ninjatrader"
    reports_fills = True

    def __init__(self):
        self.sent = []

    def send(self, a):
        self.sent.append(a)
        return {"ok": True}


class Lane:
    """An account B / Rapid / combo25 ATLAS lane (AccountB's fields the alert reads)."""
    def __init__(self, label="ATLAS 25K"):
        self.label, self.name = label, "SIMLANE"
        self.open_t = ET0
        self.prov = {ET0: {"key": "ema_lon_vix", "short": "EMA", "dir": 1, "qty": 2, "entry": ENTRY, "fill": ENTRY, "stop": STOP0,
                           "target": 27456.0, "day": "2026-11-30"}}
        self.closes, self.ledger = [], []
        self.adapter = FakeAd()

    def kind(self):
        return "LIVE"


class Extra:
    def __init__(self):
        self.id, self.name = "x25k2", "Zlarior 25K #2"
        self.open_t, self.open_qty = ET0, 1
        self.flattened = set()
        self.ledger = [{"side": "buy", "entry_t": ET0, "qty": 1, "entry": ENTRY, "stop": STOP0, "target": 25100.0}]
        self.closes = []
        self.adapter = FakeAd()

    def label(self):
        return "LIVE"


def fake_bot(path, lanes=(), extras=()):
    routed = []
    b = types.SimpleNamespace(cfg={"tp_alert": True, "tp_alert_path": path, "adapter": "ninjatrader"}, state_path="x",
                              state={"price": 25019.0}, ledger=[], _open_routed=None, _open_src=None, _flattened=set(),
                              acct_b=lanes[0] if lanes else None, accts=types.SimpleNamespace(accounts=list(extras)),
                              clock=lambda: NOW, _push_account=lambda: "MFFU 50K", errors=[])
    b._rapid_atlases = lambda: list(lanes[1:])
    b._second_mark = lambda sym, now: (b.state["price"], True)
    b._note_error = lambda m: b.errors.append(m)
    b._route = lambda a: routed.append(a)
    return b, routed


def t_lanes_and_outcome():
    path = os.path.join(tempfile.mkdtemp(), "tp_alerts.jsonl")
    ln, ln2, ex = Lane(), Lane("Rapid EOD 25K"), Extra()
    b, routed = fake_bot(path, lanes=(ln, ln2), extras=(ex,))
    sent = []
    b._tp_watch = T.Watch(path=path, send=lambda ev: sent.append(ev) or "queued", news=lambda now: False)
    fired = T.tick(b, UP5, UP1, "NQ", NOW)
    check("every lane alerts once: account B, the Rapid's ATLAS, the extra LIT copy", len(fired) == 3 and len(sent) == 3,
          [f.get("acct") for f in fired])
    check("names, no ids", all("SIMLANE" not in s["title"] and "x25k2" not in s["title"] for s in sent), [s["title"] for s in sent])
    T.tick(b, UP5, UP1, "NQ", NOW + 60)
    check("the next poll sends nothing more", len(sent) == 3)
    check("no order route called, no adapter order", not routed and not ln.adapter.sent and not ex.adapter.sent and not b.errors,
          (routed, b.errors))
    # account B closed by its stop (bot), the extra closed by hand
    ln.open_t = None
    ln.closes.append(["2026-11-30", NOW + 600, -81.9, ET0])
    ln.ledger.append({"side": "exit", "entry_t": ET0, "pnl": -81.9, "reason": "STOP", "exit_t": NOW + 600})
    ex.open_t = None
    ex.closes.append(["2026-11-30", NOW + 300, 31.1, ET0])
    ex.ledger.append({"side": "exit", "entry_t": ET0, "pnl": 31.1, "reason": "HAND CLOSE", "exit_t": NOW + 300})
    T.tick(b, UP5, UP1, "NQ", NOW + 660)
    oc = [r for r in rows(path) if r["kind"] == "outcome"]
    check("outcomes appended for the two closed trades (bot stop + hand close)", len(oc) == 2
          and {r["reason"] for r in oc} == {"STOP", "HAND CLOSE"}, oc)
    st = next((r for r in oc if r["reason"] == "STOP"), {})
    check("outcome: final $ / R and taking-vs-holding $", st.get("final_usd") == -81.9 and st.get("final_r") == -1.95
          and st.get("taking_beat_holding_by") == round(st.get("alert_usd") + 81.9, 2), st)
    T.tick(b, UP5, UP1, "NQ", NOW + 720)
    check("an outcome is appended once", len([r for r in rows(path) if r["kind"] == "outcome"]) == 2)
    wk = T.week_tiny(path, now=NOW + 800)
    check("week block: 3 alerts, 2 closed, 1 open, hyp vs act $", wk and wk["n"] == 3 and wk["c"] == 2 and wk["o"] == 1
          and wk["act"] == round(-81.9 + 31.1), wk)


def t_livebot():
    from engine import live
    lb = live.LiveBot()
    lb.clock = lambda: NOW
    path = os.path.join(tempfile.mkdtemp(), "tp_alerts.jsonl")
    lb.cfg = {"sym": "NQ", "tf": "5m", "adapter": "ninjatrader", "tp_alert": True, "tp_alert_path": path}
    lb.state_path = os.path.join(tempfile.mkdtemp(), "le_tp_state.json")
    lb.adapter = FakeAd()
    lb.state = {"price": 25019.0, "position": {"entry_t": ET0, "dir": 1, "entry": ENTRY, "stop": 25000.0, "stop0": STOP0,
                                               "target": 25080.0, "qty": 3}}
    lb._open_routed, lb._open_qty, lb._open_src = ET0, 3, None
    sent = []
    lb._tp_watch = T.Watch(path=path, send=lambda ev: sent.append(ev) or "queued", news=lambda now: False)
    called = []
    lb._route = lambda a: called.append(a)
    lb._tp_alert_tick(UP5, UP1, "NQ", NOW)
    check("LiveBot's own LIT trade alerts (initial stop, not the moved BE stop)", len(sent) == 1 and "+1.9R" in sent[0]["title"], sent)
    check("LiveBot: no order", not called and not lb.adapter.sent)
    lb._open_routed = None
    lb.ledger.append({"side": "exit", "entry_t": ET0, "pnl": 474.3, "reason": "TARGET", "exit_t": NOW + 900})
    lb._tp_alert_tick(UP5, UP1, "NQ", NOW + 960)
    oc = [r for r in rows(path) if r["kind"] == "outcome"]
    check("LiveBot outcome (target) appended", len(oc) == 1 and oc[0]["final_usd"] == 474.3 and oc[0]["reason"] == "TARGET", oc)
    # a harness without the cfg key: off (the update gate's replays never write the PC's log)
    lb2 = live.LiveBot()
    lb2.cfg, lb2.state_path = {"adapter": "paper"}, "x"
    check("off in a harness without cfg tp_alert", not T.enabled(lb2))
    os.environ["LE_TP_ALERT"] = "0"
    try:
        check("LE_TP_ALERT=0 switches it off", not T.enabled(lb))
    finally:
        os.environ.pop("LE_TP_ALERT", None)
    lb.state = None                                           # a broken state never raises into the poll
    lb._tp_alert_tick(None, None, "NQ", NOW)
    check("never raises", True)


def t_paper():
    w, sent, path = watch()
    r = w.check(pos(paper=True), 25019.0, UP5, UP1, NOW)
    check("a paper account is logged, never pushed", r is not None and not sent and "paper" in r["sent"], r)


def main():
    for f in (t_fires_once, t_ema_turn_only, t_not_at_24, t_giveback, t_short, t_news_quiet, t_closing, t_lookahead, t_message,
              t_lanes_and_outcome, t_livebot, t_paper):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f.__name__, False, f"{e.__class__.__name__}: {e}")
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED: ' + ', '.join(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
