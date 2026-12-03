"""News-window probe for tools/update_gate.py (WORKLIST #15): what a FUNDED Rapid EOD 25K does around real Tier-1 releases.

The bars replay (replay_harness.py) stubs news.guard and rarely has a trade near 08:30, so a news-rule regression read SAME.
This probe builds the real engine.live.LiveBot (paper adapter, frozen clock, nothing armed, a temp state folder) with a
funded Rapid 25K (data/rapid.json shape, account "Sim" placeholder) and, on each given day, asks the CODE UNDER TEST:
  dense  every 30 s 08:20-08:40 and 13:50-14:40 ET: LIT lane entry_block / in_news, ATLAS lane guard / news_at
  route  a few points per window: a LIT entry handed to _route_signals (was it routed to the Rapid lane?), an ATLAS
         position held at that second (did tick() flatten it?) and a LIT trade held on the Rapid lane (NEWS FLAT?)
The release times come from the checkout's own calendar (engine/multi_account.tier1_releases -> data/news/events.csv), so
a candidate that drops a release from the calendar shows too. Run from a worktree root:
    python -X utf8 research/speed/news_probe.py --days 2026-11-13,2026-12-04 --out probe.json
Output: {"points": {"<unix>": {...}}, "releases": {day: [unix]}, "errors": n}. Never routes a real order (paper adapter).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import traceback
from zoneinfo import ZoneInfo

ROOT = os.getcwd()
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")
WINDOWS = ((8, 20, 8, 40), (13, 50, 14, 40))           # CPI / jobs 08:30; FOMC 14:00 + press 14:30, minutes 14:00
ROUTE_OFFSETS = (-300, -181, -179, -121, -119, -60, 0, 60, 119, 121, 149, 151, 300)
ROUTE_ANCHORS = ((8, 30), (14, 0), (14, 30))
PLAN = "mffu_rapid_eod_25k"


def et_at(day: str, hh: int, mm: int, ss: int = 0) -> int:
    d = dt.date.fromisoformat(day)
    return int(dt.datetime(d.year, d.month, d.day, hh, mm, ss, tzinfo=ET).timestamp())


def dense_times(day: str) -> list:
    out = []
    for h0, m0, h1, m1 in WINDOWS:
        t, end = et_at(day, h0, m0), et_at(day, h1, m1)
        while t <= end:
            out.append(t)
            t += 30
    return out


def route_times(day: str) -> list:
    return sorted({et_at(day, h, m) + o for h, m in ROUTE_ANCHORS for o in ROUTE_OFFSETS})


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def make_bot(tmp, clock, day, stage="funded"):
    from engine import multi_account as MA
    from engine.live import LiveBot
    os.makedirs(tmp, exist_ok=True)
    MA.ADAPTER_FACTORY = None
    b = LiveBot()
    b.clock = clock
    b.state_path = os.path.join(tmp, "live_state.json")
    first = (dt.date.fromisoformat(day) - dt.timedelta(days=40)).isoformat()
    funded = (dt.date.fromisoformat(day) - dt.timedelta(days=20)).isoformat()
    blk = {"account": "Sim", "eval_start": first, "armed": False, "plan": PLAN}
    if stage == "funded":
        blk.update(stage="funded", funded_start=funded, payouts={})
    cfg = {"sym": "NQ", "tf": "5m", "adapter": "paper", "model": "lit", "params": {"max_micros": 40, "flat_mod": 955},
           "accounts_parallel": False, "account_b": None, "account_c": None, "fleet": None, "rapid": blk}
    r = b.start(cfg, spawn=False)
    if not r.get("ok"):
        raise RuntimeError(f"bot start: {r}")
    with open(os.path.join(ROOT, "live_model.json"), encoding="utf-8") as fh:
        ls = json.load(fh).get("lit_sizing") or {}
    b._lit_sizing = {**ls, "mode": "normal"}
    return b


def lane(b):
    return next(a for a in b.accts.accounts if a.spec.get("lane") == "rapid")


def _act(t):
    return {"sym": "NQ", "side": "buy", "qty": 1, "stop": 24990.0, "target": 25030.0, "entry": 25000.0, "entry_t": t}


def _safe(fn):
    try:
        v = fn()
        return v if v is None or isinstance(v, (bool, int, float, str)) else str(v)
    except Exception as e:                                      # noqa: BLE001
        return f"RAISED {e.__class__.__name__}"


def _news_word(s):
    return bool(s) and isinstance(s, str) and "news" in s.lower()


def probe_dense(b, clock, t) -> dict:
    L, A = lane(b), b.acct_r
    clock.t = t
    eb = _safe(lambda: L.entry_block(t))
    g = _safe(lambda: A.guard(_act(t), t, t))
    return {"lit_in_news": _safe(lambda: L.in_news(t)), "lit_news_block": _news_word(eb),
            "atlas_news_at": _safe(lambda: A.news_at(t)), "atlas_news_guard": _news_word(g)}


HOLDS = {"long_loss": (1, 25000.0), "long_win": (1, 25100.0), "short_win": (-1, 24950.0)}   # (dir, mark price), entry 25020


def _lit_hold(tmp, day, t, d, px, stage="funded") -> bool:
    """A LIT trade (dir d, entry 25020, marked at px) held on the Rapid lane, entered 15 min before t: flat after one route at t?"""
    b = make_bot(tmp, Clock(t), day, stage=stage)
    try:
        L = lane(b)
        tl = t - 900
        stop, tgt = (24990.0, 25220.0) if d == 1 else (25050.0, 24820.0)
        p = {"entry_t": tl, "dir": d, "qty": 2, "entry": 25020.0, "stop": stop, "stop0": stop, "target": tgt, "risk_pts": 30.0,
             "be": False}
        b.state = {"model": "lit", "position": p, "price": px, "lit": {}}
        L.open_t, L.open_qty = tl, 2
        L.seen.add(("entry", tl))
        _safe(lambda: b._route_signals({"trades": [], "events": []}, "NQ", int(t), 300))
        return bool(L.open_t is None and tl in getattr(L, "flattened", ()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def probe_route(tmp, day, t) -> dict:
    """A fresh bot: LIT's 5m entry bar closes at t (entry_t = t - 300) -> routed to the Rapid lane?; ATLAS holds at t -> flat?"""
    clock = Clock(t - 5)
    b = make_bot(tmp, clock, day)
    try:
        L, A = lane(b), b.acct_r
        et0 = t - 300
        pos = {"entry_t": et0, "dir": 1, "qty": 2, "entry": 25020.0, "stop": 24990.0, "stop0": 24990.0, "target": 25220.0,
               "risk_pts": 30.0, "be": False}
        clock.t = t
        b.state = {"model": "lit", "position": pos, "lit": {}}
        _safe(lambda: b._route_signals({"trades": [], "events": []}, "NQ", int(t), 300))
        lit_routed = any(r.get("side") in ("buy", "sell") and (r.get("result") or {}).get("ok") is not False
                         for r in L.ledger)
        # ATLAS holding through t (opened 10 min earlier, LIT flat): does its tick flatten it?
        b2 = make_bot(tmp + "_a", Clock(t), day)
        A = b2.acct_r
        ta = t - 600
        A.open_t = ta
        A.prov[ta] = {"key": "macd_sweep", "short": "MACD", "qty": 2, "dir": 1, "entry": 25000.0, "stop": 24990.0,
                      "target": 25030.0, "t": ta, "risk_pts": 10.0, "day": day}
        A.ledger.append({"t": ta, "sym": "NQ", "side": "buy", "qty": 2, "entry_t": ta, "result": {"ok": True}})
        b2.state = {"model": "lit", "position": None, "lit": {}}
        _safe(lambda: A.tick(None, None, "NQ", int(t)))
        atlas_news_flat = any(r.get("side") == "exit" and r.get("reason") == "NEWS FLAT" for r in A.ledger)
        # red team 2026-12-03: LIT trades HELD on the Rapid lane through t (entered 15 min earlier): does the lane flatten them?
        # (D9: a losing long, a winning long and a winning short, so "hold winners through news" cannot read SAME)
        holds = {k: _lit_hold(tmp + "_" + k, day, t, d, px) for k, (d, px) in HOLDS.items()}
        out = {"lit_routed": lit_routed, "atlas_news_flat": atlas_news_flat, "lit_news_flat": all(holds.values()),
               **{f"lit_flat_{k}": v for k, v in holds.items()}}
        # eval stage (MFFU allows news in the eval; multi_account.news_on): compared base vs candidate, no absolute rule
        ev = make_bot(tmp + "_e", Clock(t - 5), day, stage="eval")
        Le = lane(ev)
        ev.clock.t = t
        ev.state = {"model": "lit", "position": dict(pos), "lit": {}}
        _safe(lambda: ev._route_signals({"trades": [], "events": []}, "NQ", int(t), 300))
        out["eval_lit_routed"] = any(r.get("side") in ("buy", "sell") and (r.get("result") or {}).get("ok") is not False
                                     for r in Le.ledger)
        out["eval_lit_flat"] = _lit_hold(tmp + "_ef", day, t, 1, 25100.0, stage="eval")
        return out
    finally:
        for f in [tmp, tmp + "_a", tmp + "_e"] + [tmp + "_" + k for k in HOLDS] + [tmp + "_ef"]:
            shutil.rmtree(f, ignore_errors=True)


def run(days: list) -> dict:
    from engine import multi_account as MA
    root_tmp = tempfile.mkdtemp(prefix="news_probe_")
    out, errors = {"points": {}, "releases": {}, "route": {}}, 0
    try:
        for day in days:
            out["releases"][day] = [int(x) for x in MA.tier1_releases(day)]
            clock = Clock(et_at(day, 8, 0))
            b = make_bot(os.path.join(root_tmp, f"d_{day}"), clock, day)
            for t in dense_times(day):
                p = probe_dense(b, clock, t)
                errors += sum(1 for v in p.values() if isinstance(v, str) and v.startswith("RAISED"))
                out["points"][str(t)] = p
            for t in route_times(day):
                try:
                    out["route"][str(t)] = probe_route(os.path.join(root_tmp, f"r_{t}"), day, t)
                except Exception as e:                          # noqa: BLE001
                    errors += 1
                    out["route"][str(t)] = {"error": f"{e.__class__.__name__}: {e}"}
    finally:
        shutil.rmtree(root_tmp, ignore_errors=True)
    out["errors"] = errors
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    os.environ.setdefault("LE_NO_ALERTS", "1")
    try:
        res = run([d for d in a.days.split(",") if d])
    except Exception:                                           # noqa: BLE001
        res = {"fatal": traceback.format_exc()[-1500:], "errors": 1}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh)
    return 0 if "fatal" not in res else 1


if __name__ == "__main__":
    raise SystemExit(main())
