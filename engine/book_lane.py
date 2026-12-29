"""Book B practice (night-1229): three published day-trading rules traded with FAKE money on ONE NinjaTrader SIMULATION account, to check
the fills and the code before anything else is decided. OFF until switched on. Its own process, switch, KILL file, adapter state, order log.

THE RULES (frozen: research/night1228/book, REPORT.md "Exact rules"; tests/test_book_lane.py holds this file to its engine.py trade for
trade). NQ 5-minute bars, full regular sessions only, 1 MNQ a signal, everything flat at 15:55 ET.
  O5    big gap: the 09:30 open is at least half an ATR (14 sessions) from yesterday's close. At 10:00: price above the open = long, below
        = short. Stop 1 tick beyond the other end of 09:30-10:00. No target.
  IBX   first-hour break with the gap: the open is at least 10% of the 20-session average range from yesterday's close, and it is no Fed /
        CPI / jobs day. The first 5m close beyond the 09:30-10:30 range in the gap's direction, up to the 15:00 bar. Stop = the middle of
        that range, target = 2x the distance from the signal close to the stop.
  NOISE the noise area: engine/noise_lane.py's own functions.
ONE ACCOUNT: same-side trades add up (each with its own stop at the broker, 3 MNQ at most); a signal against an open trade is skipped.
NEWS LIST: research/night1228/book/news_days.csv. A month without its CPI and jobs days in it = IBX stands aside and says so.
NOISE ONLY ONCE: while "Noise band practice" is on (or still holds a trade) it trades that rule; this lane then runs O5 and IBX only.

TWO SIZE PLANS, NUMBERS ONLY (never an order): beside each practice trade stands what 1. the MFFU size (research/oldyears29/SIZE.md) and 2. a
paper $25,000 account (LIVE.md, graded risk) would have traded, and their $. Worked out after the orders of a tick; nothing reads it back.

SIMULATION ONLY, THE PAUSE, KEEP-ALIVE (15:25-15:52 ET) and the PC's odd moments: as engine/noise_lane.py, whose adapter, bars, levels
and guards are used here by import. It stops on: --sim off, data/book_lane_kill (or the noise lane's KILL file), the owner's KILL SWITCH, the
phone FLATTEN. Stricter than there: every entry needs NinjaTrader's own fresh account list to name the Sim account.
Files (gitignored): data/book_lane*, logs/book_lane_orders.log.

    python -X utf8 -m engine.book_lane --sim on --account Sim104      switch on (off | status)
    python -X utf8 -m engine.book_lane loop                           the runner (engine/ops_checks starts it on weekdays from 09:25 ET)
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import functools
import json
import os
import sys
import time

from . import blitz_lane as _B, noise_lane as L
from .blitz_lane import OPEN, ROOT, _et, _p, _rj, _wj, et_day

NAME = "Book B practice"
RULES = ("O5", "IBX", "NOISE")
WORDS = {"O5": "big gap", "IBX": "first-hour break", "NOISE": "noise area"}
CFG_NAME, STATE_NAME, KILL_NAME = "book_lane.json", "book_lane_state.json", "book_lane_kill"
NT_STATE_NAME = "book_lane_nt.json"     # not ninjatrader_state_*: see engine/noise_lane.NT_STATE_NAME
BOOK_NAME, KEEP = "book_lane_trades.jsonl", 60
RUN_NAME, LOCK_NAME, START_NAME = "book_lane_run.json", "book_lane_run.lock", "book_lane_start.json"
NEWS = os.path.join(ROOT, "research", "night1228", "book", "news_days.csv")
DEFAULT_ACCOUNT = "Sim104"
T_, NB, LATE = L.TICK, L.NB, L.MAX_LATE_S
O5_J, IB_N, IB_LAST = 5, 12, 66         # the bar closing 10:00; the first hour's 12 bars; the 15:00 bar (closes 15:05)
O5_GAP, IB_GAP, IB_TR, N_ATR, N_ADR = 0.5, 0.10, 2.0, 14, 20
STORED = os.path.join(ROOT, "data", "NQ_5m.csv")     # the repo's recorded bars: only older days' ranges, for the 250-day middle
SIZE_K, SIZE_REF = 3, 266.0             # SIZE.md: micros = 3 x 266 / 20-session range
START_USD, RISK, PER_MICRO, SCALE = 25000.0, 0.01, 1000, 0.947          # LIVE.md; the weights are live.py weights() of book B on 2016-21
WEIGHT, YES, NO, W_MIN, W_MAX = {"IBX": 1.4377, "NOISE": 1.0028, "O5": 0.5}, 1.25, 0.75, 0.25, 2.0
N_MID, N_TREND = 250, 50
FACT_WORDS = {"range": "average range", "wild": "wild market", "trend": "50-day trend"}
ONE_CLOSE_PTS, ONE_CLOSE_S = 20.0, 30   # one trade out of several is closed by its own target order pulled through the price


# ------------------------------------------------------------------------------------------------ the switch: simulation only
def _say(text):
    return text.replace(L.NAME, NAME) if text else text


def sim_problem(account) -> str | None:
    return _say(L.sim_problem(account))


def load_cfg(root: str = ROOT) -> dict:
    c = _rj(_p(root, "data", CFG_NAME))
    out = {k: c[k] for k in L.KEYS if k in c} if isinstance(c, dict) else {}
    out["account"] = str(out.get("account") or DEFAULT_ACCOUNT).strip()
    out["refused"] = sim_problem(out["account"])
    out["on"] = out.get("on") is True and not out["refused"]
    return out


def noise_elsewhere(root: str = ROOT) -> bool:
    """Noise band practice is on, or still holds a trade: the noise rule is its job, never both."""
    return bool(L.load_cfg(root)["on"] or L._nt_account(root) or L._open_trades(L.load_state(root)))


def busy(account, folder: str, root: str = ROOT) -> str | None:
    a = str(account).strip().lower()
    c = L.load_cfg(root)
    out = [w for w in (L.busy(account, folder, root),) if w]
    if (c["on"] and c["account"].lower() == a) or str(L._nt_account(root) or "").strip().lower() == a:
        out.append(f"{L.NAME} uses {account}")
    return "; ".join(out) or None


def unlisted(account, folder: str, now) -> str | None:
    """None only when NinjaTrader's own FRESH account list names it (a missing or old list = no entry)."""
    from . import broker_balance as BB
    r = BB.read(folder, now=now)
    a = str(account).strip().lower()
    if any(str(n).strip().lower() == a and x.get("fresh") for n, x in (r.get("rows") or {}).items()):
        return None
    return f"NinjaTrader does not list {account} right now" + ("" if r.get("ok") else " (its account list is missing or old)")


def set_switch(on: bool, account: str | None = None, root: str = ROOT, now=None) -> tuple[bool, str]:
    cfg = load_cfg(root)
    acct = str(account or cfg["account"]).strip()
    if on:
        nd = L._folder(cfg)
        bad = sim_problem(acct)
        who = None if bad else busy(acct, nd, root)
        bad = bad or (f"{acct} is busy: {who}" if who else unlisted(acct, nd, now))
        if bad:
            return False, f"NOT switched on: {bad}."
    keep = {k: cfg[k] for k in ("nt_folder",) if cfg.get(k)}
    _wj(_p(root, "data", CFG_NAME), {"on": bool(on), "account": acct if not sim_problem(acct) else DEFAULT_ACCOUNT, **keep,
                                     "set_at": _et(time.time()).strftime("%Y-%m-%d %H:%M ET")}, indent=1)
    if on:
        return True, (f"{NAME} is ON for {acct} (fake money, 1 MNQ a signal). It starts by itself on weekdays at 9:25 AM ET, trades from "
                      "10:00 AM to 3:05 PM ET and is flat at 3:55 PM ET."
                      + (f" The noise area stays with {L.NAME} while that is on." if noise_elsewhere(root) else ""))
    return True, f"{NAME} is OFF: no new trades. Open practice trades keep their stops and still close at 3:55 PM ET."


def killed(root: str = ROOT) -> str | None:
    """Its own KILL file, or whatever stops the noise lane (its KILL file, the owner's KILL SWITCH)."""
    return "KILL file" if os.path.exists(_p(root, "data", KILL_NAME)) else L.killed(root)


# ------------------------------------------------------------------------------------------------ the order gate
@functools.lru_cache(maxsize=1)
def _adapter_class():
    from .ninjatrader import OPEN_STATUSES, _tick, change_line

    class BookAdapter(L._adapter_class()):
        """The noise lane's Sim-only adapter, holding up to three brackets of one side. The bot's adapter knows one trade an account: while
        a further one is placed, the held ones are put aside (_held) and taken off the position it sees; they are in every state save. Its
        CLOSEPOSITION empties the account, so a close always means all of them (close_one is the way to close a single trade)."""
        _held: list = []
        lane_root = ROOT

        def _write_oif(self, lines, label):
            if any(str(x).startswith("PLACE") and ";MARKET;" in str(x) for x in lines) and killed(self.lane_root):
                return {"ok": False, "error": f"REFUSED: the {killed(self.lane_root)} is on"}
            r = super()._write_oif(lines, label)
            return r if r.get("ok") else {**r, "error": _say(str(r.get("error")))}

        def _open_legs(self):
            return [x for x in self.legs if x["status"] in OPEN_STATUSES]

        def _rejoin(self):
            held, self._held = self._held, []
            self.legs = held + self.legs

        def _save(self):
            mine = self.legs
            self.legs = self._held + mine
            try:
                super()._save()
            finally:
                self.legs = mine

        def positions(self):
            r = super().positions()
            if not self._held:
                return r
            from .ninjatrader import same_instrument
            for p in r["positions"]:
                n = sum(int(x["filled"]) for x in self._held if same_instrument(p["instrument"], x["instrument"]))
                if n and p["side"] != "FLAT":
                    p["qty"] = max(0, int(p["qty"]) - n)
                    p["side"] = p["side"] if p["qty"] else "FLAT"
            return r

        def place_bracket(self, action):
            held = self._open_legs()
            if held:
                d = 1 if action.get("side") == "buy" else -1
                if any(x["dir"] != d for x in held):
                    return {"ok": False, "error": "REFUSED: against an open trade of the book"}
                if any(x["status"] != "protected" for x in held):
                    return {"ok": False, "error": "REFUSED: another trade of the book is still being placed or closed"}
                if sum(x["qty"] for x in held) + int(action.get("qty") or 0) > self.max_micros:
                    return {"ok": False, "error": f"REFUSED: more than {self.max_micros} MNQ together"}
                fam = self._nq_family()
                if sum(f["micros"] for f in fam) != sum(int(x["filled"]) for x in held) or any(f["side"] != ("LONG" if d == 1 else "SHORT") for f in fam):
                    return {"ok": False, "error": "REFUSED: NinjaTrader's position is not the book's own open trades: not adding to it"}
            self._held, self.legs = held, [x for x in self.legs if x not in held]
            try:
                return super().place_bracket(action)
            finally:
                self._rejoin()

        def _tick_leg(self, lg, now):
            for x in self.legs:                          # every fill known first: one trade's stop never reads another's entry as its rest
                self._note_fill(x, self.read_order(x["entry_id"]))
            if lg in self.legs:
                super()._tick_leg(lg, now)

        def _close(self, legs, why):
            self._rejoin()
            if legs:
                legs = self._open_legs()
                if not legs:
                    return {"ok": True, "note": "already closed"}
                if all(x["status"] == "closing" and x.get("close_sent") and self.clock() - float(x["close_sent"]) <= 30 for x in legs):
                    return {"ok": False, "error": "a close is already on its way"}
            return super()._close(legs, why)

        def close_one(self, entry_t, px, why):
            """Close one of several trades: its own target order pulled through the price (its stop goes with it, OCO)."""
            with self.lock:
                lg = next((x for x in self._open_legs() if x["entry_t"] == int(entry_t)), None)
                if lg is None or lg["status"] != "protected" or px is None or len(self._open_legs()) == 1:
                    return self.flatten({"reason": why, "entry_t": entry_t})
                bad = self._gate("modify")
                return bad or self._send_lines([change_line(lg["target_id"], limit=_tick(float(px) - lg["dir"] * ONE_CLOSE_PTS))], "CLOSE ONE")
    return BookAdapter


def make_adapter(cfg: dict, root: str = ROOT, nd: str | None = None, clock=None):
    bad = sim_problem(cfg.get("account"))
    if bad:
        raise ValueError(bad)                            # before the constructor: that already takes the account's lock
    ad = _adapter_class()({"adapter": "ninjatrader", "sym": "NQ", "nt_account": cfg["account"], "nt_contract": "micro",
                           "params": {"max_micros": len(RULES), "flat_mod": 955}, "nt_session_from": 600, "nt_all_hours": False,
                           "nt_max_entries_day": 14, "nt_file_tag": "booklane", "nt_state_path": _p(root, "data", NT_STATE_NAME),
                           "nt_reset_ok_path": _p(root, "data", "book_lane_reset_ok.json"),
                           "nt_audit_log": _p(root, "logs", "book_lane_orders.log"), "nt_folder": nd or L._folder(cfg)}, clock=clock)
    ad._alert_fn, ad.lane_root = ad._alert, root
    return ad


# ------------------------------------------------------------------------------------------------ the day's numbers
def news(day: str, path: str | None = None) -> tuple[bool | None, str | None]:
    """(is it a news day, why IBX stands aside). (None, why) = the list does not cover this month: never guessed."""
    try:
        with open(path or NEWS, encoding="utf-8") as f:
            rows = [(r["date"].strip(), r["kind"].strip()) for r in csv.DictReader(f) if r["date"].strip()[:7] == day[:7]]
    except (OSError, KeyError, AttributeError, ValueError, csv.Error) as e:
        return None, f"the first-hour break stands aside: the news-day list cannot be read ({e.__class__.__name__})"
    if not {"CPI", "JOBS"} <= {k for _d, k in rows}:
        return None, f"the first-hour break stands aside: the news-day list has no CPI and jobs days for {day[:7]}. Add them to news_days.csv"
    kinds = sorted({k for d, k in rows if d == day})
    return (True, f"the first-hour break does not trade today: news day ({', '.join(kinds)})") if kinds else (False, None)


def _back(d):
    """The session before d: any weekday with regular hours, half days included (as the frozen rules count them)."""
    from . import cme_calendar as CAL
    d -= dt.timedelta(days=1)
    while d.weekday() >= 5 or CAL.full_closure(d) or (CAL.early_close(d) or 960) <= 570:
        d -= dt.timedelta(days=1)
    return d


def _join(df, extra):
    """The PC's own bar archive in front of the feed's 30 days, only when both agree (one constant offset) where they overlap."""
    import pandas as pd
    if extra is None or not len(extra):
        return df
    m = df.merge(extra, on="time", suffixes=("", "_x"))
    off = m["close"].astype(float) - m["close_x"].astype(float)
    if len(m) < NB or off.max() - off.min() > 1e-6:
        return df
    x = extra[extra["time"] < df["time"].min()].copy()
    for c in ("open", "high", "low", "close"):
        x[c] = x[c].astype(float) + float(off.iloc[0])
    return pd.concat([x[["time", "open", "high", "low", "close"]], df[["time", "open", "high", "low", "close"]]], ignore_index=True)


def _sessions(df) -> dict:
    """{day: (regular-hours high, low, last close, last column, without a hole from 09:30 on)}."""
    import numpy as np
    import pandas as pd
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    d = pd.DataFrame({"c": (et.dt.hour * 60 + et.dt.minute - 570) // 5, "d": et.dt.strftime("%Y-%m-%d"), "h": df["high"].astype(float),
                      "l": df["low"].astype(float), "x": df["close"].astype(float)})
    d = d[(d["c"] >= 0) & (d["c"] < NB)]
    return {str(k): (float(g["h"].max()), float(g["l"].min()), float(g["x"].iloc[-1]), int(g["c"].iloc[-1]),
                     bool(np.array_equal(g["c"].to_numpy(), np.arange(len(g))))) for k, g in d.groupby("d")}


def averages(day: str, df, contract, extra=None) -> dict:
    """{"ok", "pc": yesterday's close, "atr": 14 sessions, "adr": 20 sessions, "gaps"} or {"ok": False, "why"} for O5 and IBX."""
    import numpy as np
    from . import cme_calendar as CAL, contracts, pcbars

    def no(why, final=False):
        return {"day": day, "ok": False, "why": why, "final": final}
    d0 = dt.date.fromisoformat(day)
    if d0.weekday() >= 5 or CAL.full_closure(d0):
        return no("no session today", True)
    if CAL.early_close(d0) is not None:
        return no("half day: the rules trade full sessions only", True)
    if df is None or not len(df):
        return no("no NinjaTrader bars")
    prev = _back(d0)
    df, _info = pcbars.roll_repair(df, "NQ", contract)
    if contracts.guard(df, "NQ", contract, since=L._ts(prev.isoformat(), 570)).get("clean") is not True:
        return no("yesterday and today are on two contracts' prices")
    st = _sessions(_join(df, extra))

    def last(d):                                         # its close, only when its last bar is there
        v = st.get(d.isoformat())
        return v[2] if v and v[3] == ((CAL.early_close(d) or 960) - 570) // 5 - 1 else None
    pc = last(prev)
    if pc is None:
        return no(f"the close of {prev.isoformat()} is missing")
    rg, tr, gaps, d = [], [], [], prev
    while (len(rg) < N_ADR or len(tr) < N_ATR) and (d0 - d).days < 60:
        v, b = st.get(d.isoformat()), last(_back(d))
        if v and v[4] and last(d) is not None:
            rg.append(v[0] - v[1])
            if b is not None:
                tr.append(max(v[0], b) - min(v[1], b))
        else:
            gaps.append(d.isoformat())
        d = _back(d)
    if len(rg) < N_ADR or len(tr) < N_ATR or len(gaps) > L.MAX_GAPS:
        return no(f"only {len(rg)} of the last {N_ADR} sessions held, {len(gaps)} missing")
    return {"day": day, "ok": True, "pc": pc, "gaps": gaps, "atr": float(np.array(tr[:N_ATR][::-1]).mean()), "adr": float(np.array(rg[:N_ADR][::-1]).mean())}


# ------------------------------------------------------------------------------------------------ two size plans: numbers only
def mffu_micros(rng: float) -> int:
    return max(1, round(SIZE_K * SIZE_REF / rng))


def plan_weight(rule: str, agree, wild, trend) -> float:
    """The graded risk of live.py. A fact that is not known (None) counts 1."""
    w = WEIGHT[rule]
    for f in (agree, wild, trend):
        w *= 1.0 if f is None else YES if f else NO
    return min(max(w, W_MIN), W_MAX) * SCALE


def plan_risk(dist: float) -> float:
    """$ at risk on 1 micro: the way to the first stop, 4 ticks worse in and 2 on the stop, the round trip."""
    return (dist + sum(L.COSTS) * T_) * _B.PV + _B.COMM


def plan_micros(balance: float, weight: float, dist: float) -> int:
    """balance = that morning's; under 1 micro = 0 = the trade is skipped."""
    b = max(balance, 0.0)
    return int(min(b * RISK * weight / plan_risk(dist), b / PER_MICRO))


@functools.lru_cache(maxsize=2)
def _stored(path, _mtime) -> dict:
    import pandas as pd
    return _sessions(pd.read_csv(path, usecols=["time", "high", "low", "close"]))


def day_facts(day: str, df, contract, extra=None, stored: str | None = None) -> dict:
    """{"range": 20-session average range, "wild": it is above its own 250-day middle, "up": yesterday's close is above the 50-day average}.
    None = too few sessions held (3 or 1 in 20 may be missing). Older ranges may come from the repo's bars, closes only from the PC's, and only
    when feed and archive agree on the price level (not in the weeks after a contract roll that pcbars.roll_repair lifts)."""
    import numpy as np
    from . import cme_calendar as CAL, pcbars
    own = {}
    if df is not None and len(df):
        own = _sessions(_join(pcbars.roll_repair(df, "NQ", contract)[0], extra))
    path = stored or STORED
    old = _stored(path, os.path.getmtime(path)) if os.path.exists(path) else {}

    def last(st, n, f):
        out, gaps, d = [], 0, _back(dt.date.fromisoformat(day))
        while len(out) < n and gaps <= max(L.MAX_GAPS, n // 20):
            v = st.get(d.isoformat())
            if v and v[4] and v[3] == ((CAL.early_close(d) or 960) - 570) // 5 - 1:
                out.append(f(v))
            elif not out:
                break                                    # yesterday itself is missing
            else:
                gaps += 1
            d = _back(d)
        return np.array(out)
    rg = last({**old, **own}, N_MID + N_ADR - 1, lambda v: v[0] - v[1])
    c = last(own, N_TREND, lambda v: v[2])
    now20 = float(rg[:N_ADR].mean()) if len(rg) >= N_ADR else None
    wild = None
    if len(rg) == N_MID + N_ADR - 1:
        wild = bool(now20 > np.median(np.convolve(rg, np.ones(N_ADR) / N_ADR, "valid")))
    return {"day": day, "range": now20, "wild": wild, "up": bool(c[0] > c.mean()) if len(c) == N_TREND else None}


def _usd(trades, plan) -> float:
    return sum(t["size"][plan] * t["pnl"] for t in trades if t.get("pnl") is not None and (t.get("size") or {}).get(plan) is not None)


def sizes(S, root, now, df, contract, archive):
    """Beside each of today's filled trades: the micros of both plans, fixed once; their $ follow the trade's own result."""
    today = [t for t in S["trades"] if t["day"] == S["day"] and (t.get("filled") or t["status"] in OPEN)]
    z = S.get("size") or {}
    if z.get("day") != S["day"] or (z.get("range") is None and now - z["t"] >= 600):
        if df is None:
            return
        z = S["size"] = {**day_facts(S["day"], df, contract, archive()), "t": int(now),
                         "balance": round(START_USD + _usd([t for t in all_trades(root) if t["day"] < S["day"]], "live"), 2)}
    for i, t in enumerate(today):
        if t.get("filled") and t.get("size") is None:
            ref = t["open_next"] if t.get("open_next") is not None else t["signal_px"]
            f = {"agree": any(x["d"] == t["d"] for x in today[:i]), "wild": z["wild"], "trend": None if z["up"] is None else z["up"] == (t["d"] > 0)}
            w = plan_weight(t["rule"], **f)
            t["size"] = {**f, "weight": round(w, 4), "balance": z["balance"], "mffu": mffu_micros(z["range"]) if z["range"] else None,
                         "live": plan_micros(z["balance"], w, abs(ref - t["stop_raw0"]))}
    for t in S["trades"]:
        if t.get("pnl") is not None and t.get("size"):
            t["size"].update({f"{k}_usd": None if t["size"][k] is None else round(t["size"][k] * t["pnl"], 2) for k in ("mffu", "live")})


def session(df, now, t0) -> dict:
    T = L.session(df, now, t0)
    d = df[(df["time"] >= t0) & (df["time"] < t0 + 300 * T["n"])]
    return {**T, "H": d["high"].to_numpy(float), "L": d["low"].to_numpy(float)}


# ------------------------------------------------------------------------------------------------ the rules
def o5(av, T, j):
    """(side, stop, None) at the close of bar j, else None."""
    if j != O5_J:
        return None
    o, c = float(T["O"][0]), float(T["C"][j])
    if abs(o - av["pc"]) < O5_GAP * av["atr"] or c == o:
        return None
    d = 1 if c > o else -1
    return d, float(T["L"][:j + 1].min()) - T_ if d == 1 else float(T["H"][:j + 1].max()) + T_, None


def ibx(av, T, j):
    """(side, stop, target) when bar j is the day's FIRST close beyond the first hour in the gap's direction, else None."""
    if not IB_N <= j <= IB_LAST:
        return None
    g = (float(T["O"][0]) - av["pc"]) / av["adr"]
    if abs(g) < IB_GAP:
        return None
    hi, lo = float(T["H"][:IB_N].max()), float(T["L"][:IB_N].min())
    d = 1 if g > 0 else -1
    out = [bool(c > hi if d == 1 else c < lo) for c in T["C"][IB_N:j + 1]]
    if not out[-1] or any(out[:-1]):
        return None
    c, mid = float(T["C"][j]), (hi + lo) / 2
    return d, mid, c + d * IB_TR * abs(c - mid)


def _trade(S, cfg, rule, sg, T, j, now, t0, feed) -> dict:
    d, raw, tg = sg
    t_chk = t0 + 300 * (j + 1)
    fo = feed.open_now(now)
    nxt = float(fo[1]) if fo and int(fo[0]) == t_chk else None
    c = float(T["C"][j])
    est = (nxt if nxt is not None else c) + d * T_
    tr = {"signal_t": t_chk, "signal_px": c, "decided_t": round(now, 2), "open_next": nxt, "est": est, "stop_raw0": raw, "stop_raw": raw,
          "stop": L.grid(raw, d), "stop_now": L.grid(raw, d), "target": round((tg if tg is not None else est * (1 + d * L.FAR)) / T_) * T_}
    ref = nxt if nxt is not None else c                  # the frozen rules take no trade when the next bar opens past the stop or the target
    if (ref - raw) * d <= 0 or (tg is not None and (tg - ref) * d <= 0):
        tr["void"] = "the next bar opened past its stop or target: the rule takes no trade"
    return {**tr, "day": S["day"], "d": d, "j": j, "qty": 1, "account": cfg["account"]}


def _noise(S) -> dict:
    """The state as engine/noise_lane.py's functions want it: the noise trades only (the log is shared)."""
    return {"day": S["day"], "trades": [t for t in S["trades"] if t["rule"] == "NOISE"], "log": S["log"]}


def _shadow(S, T, j):
    """A skipped noise signal is still "in" its trade for the rule (the frozen book draws the noise trades first, then skips): no new
    noise signal until that trade would have been out. Followed on paper with its own stop."""
    for t in S["trades"]:
        if t.get("shadow") and t["day"] == S["day"] and t["j"] < j:
            if (T["L"][j] <= t["stop_raw"]) if t["d"] == 1 else (T["H"][j] >= t["stop_raw"]):
                t["shadow"], t["exit_j"] = False, j
            elif j in L.CHECKS and S["ctx"].get("ok"):
                lv = L.levels(S["ctx"], T, j)[3 if t["d"] == 1 else 4]
                if (T["C"][j] - lv) * t["d"] > 0 and (lv - t["stop_raw"]) * t["d"] > 0:
                    t["stop_raw"] = float(lv)


def signals(S, cfg, T, j, now, t0, feed, noise_here: bool) -> list:
    """The trades the three rules want at the close of bar j, in the book's order."""
    day, out, av = S["day"], [], S["avg"]
    seen = {t["rule"] for t in S["trades"] if t["day"] == day}
    if av.get("ok"):
        for rule, f in (("O5", o5), ("IBX", ibx)):
            sg = None if rule in seen or (rule == "IBX" and S.get("ibx")) else f(av, T, j)
            if sg:
                out.append({"rule": rule, **_trade(S, cfg, rule, sg, T, j, now, t0, feed)})
    if noise_here and j in L.CHECKS and j <= L.LAST_J and S["ctx"].get("ok") and not any(
            t["rule"] == "NOISE" and (t["status"] in OPEN or t.get("shadow") or (t["day"] == day and t.get("exit_j", -1) >= j)) for t in S["trades"]):
        tr = L._signal(S, cfg, S["ctx"], T, j, now, t0, feed)
        if tr:
            out.append({**tr, "rule": "NOISE"})
    for tr in out:                                       # its own number a rule: the adapter takes one entry a signal time, once
        tr["entry_t"] = tr["signal_t"] + RULES.index(tr["rule"])
        tr["id"] = f"{tr['rule']}|{tr['signal_t']}"
        tr["status"] = "new"
    return out


# ------------------------------------------------------------------------------------------------ the book
def load_state(root: str = ROOT) -> dict:
    s = _rj(_p(root, "data", STATE_NAME))
    s = s if isinstance(s, dict) and isinstance(s.get("trades"), list) else {"day": None, "trades": [], "log": []}
    s.setdefault("log", [])
    return s


def save_state(S: dict, root: str = ROOT):
    old, S["trades"], S["log"] = S["trades"][:-KEEP], S["trades"][-KEEP:], S["log"][-100:]
    if old:
        with open(_p(root, "data", BOOK_NAME), "a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(t, default=float) + "\n" for t in old)
    _wj(_p(root, "data", STATE_NAME), S)


def all_trades(root: str = ROOT) -> list:
    out = {}
    try:
        with open(_p(root, "data", BOOK_NAME), encoding="utf-8") as fh:
            for ln in fh:
                try:
                    t = json.loads(ln)
                    out[t["id"]] = t
                except (ValueError, KeyError, TypeError):
                    continue                             # a torn line of a power cut
    except OSError:
        pass
    out.update({t["id"]: t for t in load_state(root)["trades"]})
    return list(out.values())


def _book(S, ad, now, t0, last_px):
    was = L._open_trades(S)
    L._book(S, ad, now, t0, last_px)
    for tr in was:
        if tr["status"] == "closed" and tr.get("kind") == "FAR TARGET":
            tr["kind"] = "CLOSED" if tr.get("close") else "TARGET" if tr["rule"] == "IBX" else tr["kind"]


def _against(S, root, d) -> str | None:
    """An open trade on the other side (this lane's, or the noise lane's while that one runs the noise rule)."""
    if any(t["d"] != d for t in L._open_trades(S)):
        return "against an open trade: skipped (one account, one side)"
    if any(t.get("d") != d for t in L._open_trades(L.load_state(root))):
        return f"against {L.NAME}'s open trade: skipped (one book, one side)"
    return None


def _close_due(S, ad, now, t0, last_px):
    """Trades marked to close: all of them = the account is emptied; one of several = that one only (all, when it does not go in 30 s)."""
    op = L._open_trades(S)
    due = [t for t in op if t.get("close") and t.get("filled")]
    stuck = [t for t in due if t.get("one") and now - t["close_t"] > ONE_CLOSE_S]
    new = [t for t in due if not t.get("close_t")]
    if not new and not stuck or L.quiet(now):
        return
    if stuck or all(t.get("close") for t in op):
        for t in op:
            t.update(close=t.get("close") or "closed together with a trade that would not close alone", close_t=int(now), one=False)
        _B._note(S, now, f"closing everything ({(stuck or new)[0]['close']})")
        ad.flatten({"reason": (stuck or new)[0]["close"], "entry_t": (stuck or new)[0]["entry_t"]})
    else:
        for t in new:
            t.update(close_t=int(now), one=True)
            _B._note(S, now, f"{t['id']}: closing ({t['close']})")
            ad.close_one(t["entry_t"], last_px, t["close"])
    _book(S, ad, now, t0, last_px)


def tick(now: float | None = None, root: str = ROOT, ad=None, feed=None, clock=None, wire=None) -> dict:
    """One run. Returns {"S", "ad", "feed", "routed"}; the runner hands ad and feed back in. OFF and flat = it touches nothing."""
    out = {"ad": ad}
    try:
        return _tick(now, root, ad, feed, clock, wire, out)
    except BaseException:
        if out["ad"] is not None and out["ad"] is not ad:
            out["ad"].release_lock()                     # made in this run: nobody else knows it, the next run restores it from its file
        raise


def _tick(now, root, ad, feed, clock, wire, out) -> dict:
    cur = clock or (time.time if now is None else lambda: float(now))
    now = float(now or time.time())
    cfg, S, day = load_cfg(root), load_state(root), et_day(now)
    was = json.dumps(S, default=float)
    held = next((t.get("account") for t in L._open_trades(S)), None) or L._nt_account(root, NT_STATE_NAME)
    out.update(S=S, feed=feed, routed=[])
    if not cfg["on"] and not held and ad is None:
        return {**out, "off": cfg["refused"] or "switched off"}
    if feed is None:
        feed = out["feed"] = L.Feed(L._folder(cfg))
    if S["day"] != day:
        S.update(day=day, done_j=-1, late_j=-1, ctx={}, avg={}, size={}, ibx=news(day)[1])
        if S["ibx"]:
            _B._note(S, now, S["ibx"])
    t0 = L._ts(day, 570)

    def adapter(acct):
        a = make_adapter({**cfg, "account": acct}, root, feed.nd, clock)
        if wire:
            wire(a)
        if a.disabled:                                   # its lock is taken: this copy stays dead, so drop it and look again later
            why = str(a.disabled)
            a.release_lock()
            return None, why
        return a, None
    if ad is None and held:
        ad, why = adapter(held)
        if ad is None:
            _B._note(S, now, f"the open practice trades cannot be managed now: {why}")
            save_state(S, root)
            return {**out, "ad": None}
    out["ad"] = ad
    # ---- today's bars (read only when a new one is due) and the day's numbers
    due, df = min(NB, int((now - t0) // 300)), None
    T = {"n": 0, "O": [], "H": [], "L": [], "C": [], "VW": []}
    ready = all(S[k].get("ok") or S[k].get("final") for k in ("ctx", "avg"))
    if due > S["done_j"] + 1 or not ready or L._open_trades(S):
        df, _why = feed.bars(now)
        if df is not None:
            T = session(df, now, t0)
        if not ready and now - (S["avg"].get("t") or 0) >= 60:
            con, arch = feed.contract(now), None
            for k, f in (("ctx", L.context), ("avg", averages)):
                r = f(day, df, con)
                if not r["ok"] and not r["final"] and df is not None:
                    arch = feed.archive(root) if arch is None else arch
                    r = f(day, df, con, arch)
                S[k] = {**r, "t": int(now)}
    # ---- the open trades: NinjaTrader's reports, the KILL file / FLATTEN, then every bar that closed since
    fo = feed.open_now(now) if ad is not None else None
    last_px = float(fo[1]) if fo else float(T["C"][-1]) if T["n"] else None
    fp = _B.flatten_press(root)
    pressed = bool(fp and fp["day"] == day)
    if ad is not None:
        ad.tick()
        _book(S, ad, now, t0, last_px)
        for tr in L._open_trades(S):
            if killed(root) or (pressed and fp["t"] >= tr["decided_t"]):
                tr["close"] = tr.get("close") or killed(root) or "phone FLATTEN"
    for j in range(S["done_j"] + 1, T["n"]):
        S["done_j"] = j
        _shadow(S, T, j)
        if j in L.CHECKS and S["ctx"].get("ok"):
            L._trail(_noise(S), S["ctx"], T, j)
        if not cfg["on"]:
            continue
        noise_here = not noise_elsewhere(root)
        if j == O5_J and not noise_here:
            _B._note(S, now, f"the noise area is {L.NAME}'s today: not traded twice")
        for tr in signals(S, cfg, T, j, now, t0, feed, noise_here):
            t_now = float(cur())                         # the trade before it at the same bar may have taken seconds
            late = t_now - tr["signal_t"]
            skip = tr.pop("void", None) or _against(S, root, tr["d"])
            why = (f"its bar came {late:.0f} s after the close (max {LATE} s): not chased" if late > LATE or j != T["n"] - 1 else
                   f"the {killed(root)} is on" if killed(root) else "flattened from the phone today" if pressed else
                   "a trade is being closed" if any(t.get("close") for t in L._open_trades(S)) else
                   None if skip else unlisted(cfg["account"], feed.nd, t_now))
            if not why and not skip:
                if ad is None:
                    why = busy(cfg["account"], feed.nd, root)
                    if not why:
                        ad, why = adapter(cfg["account"])
                        out["ad"] = ad
                        if ad is not None:
                            ad.tick()
                elif ad.account != cfg["account"]:
                    why = f"still finishing on {ad.account}"
            S["trades"].append(tr)
            if why or skip:
                tr.update(status="refused" if why else "skipped", why=why or skip)
                if not why and tr["rule"] == "NOISE":
                    tr["shadow"] = True
                _B._note(S, now, f"{tr['id']} not sent: {why or skip}")
            else:
                _send(S, ad, tr, t_now, root)
                _book(S, ad, float(cur()), t0, last_px)
                if tr["status"] in OPEN:
                    out["routed"].append(tr)
    miss = S["done_j"] + 1
    if ready and O5_J <= due - 1 <= IB_LAST and miss <= due - 1 and S["late_j"] != miss and now - (t0 + 300 * (miss + 1)) > LATE \
            and any(S[k].get("ok") for k in ("ctx", "avg")):
        S["late_j"] = miss
        _B._note(S, now, f"the {_et(t0 + 300 * miss):%H:%M} bar is missing: no new trade until it comes, open ones keep their stops")
    if ad is not None:
        L._push_stop(_noise(S), ad, now, T)
        _close_due(S, ad, now, t0, last_px)
        for text in ad.__dict__.pop("lane_alerts", []):
            _B._note(S, now, "NinjaTrader: " + text)
        if not ad.legs and not ad.watch and not L._open_trades(S) and not L._nt_account(root, NT_STATE_NAME):
            ad.release_lock()                            # flat: the Sim account is free for the others
            out["ad"] = None
    L._measure(S, T)
    _B._broker_exits(S, feed.nd, now)                    # a 15:55 close's real price from the Sim account's realized $ (trades held alone only)
    if cfg["on"] or any(t["day"] == day for t in S["trades"]):    # last, after every order: a mistake here can cost a number, never a trade
        try:
            sizes(S, root, now, df, feed.contract(now) if df is not None else None, lambda: feed.archive(root))
            if (S.get("size") or {}).get("day") == day:
                S.pop("size_err", None)
        except Exception as e:  # noqa: BLE001
            S["size_err"] = f"{e.__class__.__name__}: {str(e)[:120]}"
    if json.dumps(S, default=float) != was:
        save_state(S, root)
    return out


def _send(S, ad, tr, now, root):
    """One market order with its resting stop and target; the trade is on disk before the order file goes out."""
    together = L._open_trades(S)
    tr["status"] = "sending"
    if together:                                         # the account's realized $ cannot tell trades held together apart
        for t in together + [tr]:
            t["rz_skip"] = "held together with another trade"
    else:
        rz = _B._rz_before(S, tr["account"], ad.folder, now)
        if rz:
            tr["rz0"] = rz
    save_state(S, root)
    r = ad.send({"side": "buy" if tr["d"] == 1 else "sell", "qty": 1, "stop": tr["stop"], "target": tr["target"], "entry": tr["est"], "sym": "NQ",
                 "entry_t": tr["entry_t"]})
    if any(int(x.get("entry_t") or 0) == tr["entry_t"] for x in list(ad.legs) + list(ad.history)):
        tr["status"] = "open"
        _B._note(S, now, f"{tr['id']} ({WORDS[tr['rule']]}): {'BUY' if tr['d'] == 1 else 'SELL'} 1 MNQ on {tr['account']}, stop {tr['stop']:,.2f}")
    else:
        tr.update(status="refused", why=str(r.get("error") or "not placed"))
        _B._note(S, now, f"{tr['id']} not sent: {tr['why']}")


# ------------------------------------------------------------------------------------------------ words
def status_text(root: str = ROOT, now=None) -> str:
    cfg, S = load_cfg(root), load_state(root)
    beat = _rj(_p(root, "data", RUN_NAME)) or {}
    done = [t for t in all_trades(root) if t.get("filled")]
    out = [f"{NAME}: {'ON' if cfg['on'] else 'OFF'}, account {cfg['account']} (fake money, 1 MNQ a signal)" + (f". REFUSED: {cfg['refused']}" if cfg["refused"] else "")]
    if killed(root):
        out.append(f"The {killed(root)} is on: nothing new is traded.")
    if noise_elsewhere(root):
        out.append(f"The noise area is traded by {L.NAME}: only the big gap and the first-hour break run here.")
    aside = news(et_day(now or time.time()))[1]
    if aside:
        out.append(aside[0].upper() + aside[1:] + ".")
    for words, key, paper in (("Entry", "slip_ticks", L.COSTS[0]), ("Stop", "stop_slip_ticks", L.COSTS[1])):
        v = [t[key] for t in done if t.get(key) is not None]
        if v:
            out.append(f"{words} cost: {sum(v) / len(v):+.1f} ticks on average, worst {max(v):+.1f} ({len(v)} fills; the paper log assumes {paper}).")
    for r in RULES:
        v = [t["pnl"] for t in done if t["rule"] == r and t.get("pnl") is not None]
        if v:
            out.append(f"{WORDS[r].capitalize()}: {len(v)} practice trades closed, ${sum(v):+,.0f} after costs.")
    z, sized = S.get("size") or {}, [t for t in done if t.get("size") and t.get("pnl") is not None]
    if sized:
        live, none = _usd(sized, "live"), sum(t["size"]["mffu"] is None for t in sized)
        out.append(f"Same {len(sized)} trades in three sizes (numbers only, no order): 1 micro ${sum(t['pnl'] for t in sized):+,.0f}; MFFU size "
                   f"${_usd(sized, 'mffu'):+,.0f}" + (f" ({none} not counted: no average range)" if none else "") + f"; paper $25,000 account ${live:+,.0f} = "
                   f"${START_USD + live:,.0f} now, {sum(t['size']['live'] == 0 for t in sized)} skipped as too small.")
    short = [w for k, w in (("range", FACT_WORDS["range"]), ("wild", FACT_WORDS["wild"]), ("up", FACT_WORDS["trend"])) if z and z.get(k) is None]
    if short:
        out.append(f"Size plans, {z['day']}: the PC's bars cannot tell the {', '.join(short)}: counted as neutral.")
    if S.get("size_err"):
        out.append(f"Size plans stopped: {S['size_err']}")
    for k, words in (("avg", "Big gap and first-hour break"), ("ctx", "Noise area")):
        c = S.get(k) or {}
        if c and not c.get("ok"):
            out.append(f"{words}, {c['day']}: no trading ({c['why']}).")
    if beat.get("err"):
        out.append(f"Last error: {beat['err']}")
    return "\n".join(out + [f"  {_et(n['t']):%m-%d %H:%M} {n['text']}" for n in S["log"][-5:]])


def tiny(root: str = ROOT, now=None) -> dict | None:
    """The practice run in ~150 B for the PC's own post (key "bk"), numbers only: as noise_lane.tiny, plus r = trades filled a rule
    (O5, IBX, noise) and nl = 1 when the first-hour break stands aside because the news list does not cover this month. mf / lv = the
    $ of the same trades at the MFFU size / on the paper $25,000 account; ft = facts today's bars cannot tell (9 = the sums failed)."""
    if not isinstance(_rj(_p(root, "data", CFG_NAME)), dict):
        return None
    done, S = [t for t in all_trades(root) if t.get("filled")], load_state(root)
    e, s = ([t[k] for t in done if t.get(k) is not None] for k in ("slip_ticks", "stop_slip_ticks"))
    return {"on": int(load_cfg(root)["on"]), "n": len(done), "e": round(sum(e) / len(e), 1) if e else None, "w": max(e) if e else None,
            "s": round(sum(s) / len(s), 1) if s else None, "u": round(sum(t.get("pnl") or 0 for t in done)),
            "x": sum(t.get("status") == "refused" for t in S["trades"]), "d": (S.get("day") or "")[5:],
            "er": int(bool((_rj(_p(root, "data", RUN_NAME)) or {}).get("err"))), "r": [sum(t["rule"] == r for t in done) for r in RULES],
            "nl": int(news(et_day(now or time.time()))[0] is None),
            "mf": round(_usd(done, "mffu")), "lv": round(_usd(done, "live")),
            "ft": 9 if S.get("size_err") else sum((S.get("size") or {}).get(k, 0) is None for k in ("range", "wild", "up"))}


# ------------------------------------------------------------------------------------------------ the runner
def loop_should_stop(root: str, ad, now) -> str | None:
    S = load_state(root)
    if ad is not None or L._open_trades(S) or L._nt_account(root, NT_STATE_NAME):
        return None
    e = _et(now)
    mod = e.hour * 60 + e.minute
    if not load_cfg(root)["on"] or killed(root):
        return "off"
    if e.weekday() >= 5 or mod >= 970 or (mod >= 910 and not any(now - (t.get("exit_t") or 0) < 660 for t in S["trades"])):
        return "done for today"                          # 15:10 when flat (the last entry is 15:05); 11 min after a later exit
    return None


def _nap(now) -> float:
    """1 s around every 5-minute close, else 5 s."""
    return 1.0 if (int(now) + 6) % 300 <= 6 + LATE + 5 else 5.0


def run_lock(root: str = ROOT):
    """One runner per repo: an OS lock for the life of the process. None = another one runs."""
    os.makedirs(_p(root, "data"), exist_ok=True)
    fh = open(_p(root, "data", LOCK_NAME), "a+")
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    return fh


def loop(root: str = ROOT, clock=time.time, sleep=time.sleep, tick_fn=None, max_runs=None) -> str | None:
    lk = run_lock(root)
    if lk is None:
        return "already running"
    ad = feed = None
    beat, n = {"pid": os.getpid(), "started": int(clock())}, 0
    try:
        while True:
            now = clock()
            try:
                r = tick_fn(now=now, root=root, ad=ad, feed=feed) if tick_fn else tick(now=now, root=root, ad=ad, feed=feed, clock=clock)
                ad, feed = r["ad"], r["feed"]
            except Exception as e:  # noqa: BLE001
                beat.update(err=f"{e.__class__.__name__}: {str(e)[:160]}", err_t=int(now))
            try:
                _wj(_p(root, "data", RUN_NAME), {**beat, "t": int(now)})
                why = loop_should_stop(root, ad, now)
            except Exception:  # noqa: BLE001
                why = None
            n += 1
            if why or (max_runs and n >= max_runs):
                return why
            sleep(_nap(clock()))
    finally:
        if ad is not None:
            ad.release_lock()
        lk.close()


def kick(now, root: str = ROOT, popen=None) -> str | None:
    """Start the runner when it is due (engine/ops_checks.book_lane_kick, every 5 min): weekdays 09:25-15:05 ET while switched on, any
    time until 16:55 ET while a practice trade is open; never twice, never switched on by itself. None / a word = what it did."""
    e = _et(now)
    mod = e.hour * 60 + e.minute
    if e.weekday() >= 5 or not 565 <= mod < 1015:
        return None
    if not (L._nt_account(root, NT_STATE_NAME) or L._open_trades(load_state(root))):
        cfg = load_cfg(root)
        if cfg["refused"] or not cfg["on"] or killed(root):
            return cfg["refused"] or ("off" if not cfg["on"] else "kill")
        if mod >= 905:
            return "too late today"
    if now - float((_rj(_p(root, "data", RUN_NAME)) or {}).get("t") or 0) < 120:
        return "running"
    if now - float((_rj(_p(root, "data", START_NAME)) or {}).get("t") or 0) < 180:
        return "starting"
    _wj(_p(root, "data", START_NAME), {"t": int(now)})
    import subprocess
    kw = {"cwd": root, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kw["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000 | 0x00004000   # DETACHED | NEW_GROUP | NO_WINDOW | BELOW_NORMAL
    (popen or subprocess.Popen)([sys.executable, "-X", "utf8", "-m", "engine.book_lane", "loop"], **kw)
    return "started"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="engine.book_lane", description=f"{NAME}: a NinjaTrader SIMULATION account only, OFF until switched on")
    ap.add_argument("cmd", nargs="?", choices=("status", "loop"), default="status")
    ap.add_argument("--sim", choices=("on", "off", "status"))
    ap.add_argument("--account")
    a = ap.parse_args(argv)
    if a.sim in ("on", "off"):
        ok, msg = set_switch(a.sim == "on", a.account)
        print(msg)
        return 0 if ok else 1
    if a.cmd == "loop" and not a.sim:
        print(loop() or "")
    else:
        print(status_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
