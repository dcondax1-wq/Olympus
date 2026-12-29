"""Noise band practice (night-1227): one published day-trading rule traded with FAKE money on a NinjaTrader SIMULATION account, to
measure what a real entry and a real stop cost. Switched on once by itself on a free Sim account (seed). Its own process, switch, KILL file, adapter state and order log.

THE RULE (frozen: rule P of research/noise27/forward.py = tools/div_search.run_na; tests/test_noise_lane.py holds this file to it
trade for trade). NQ 5-minute bars, full regular sessions only. sigma of a bar = the average over the last 14 full sessions of
|close - 09:30 open| at that bar. Upper = max(today's 09:30 open, yesterday's 16:00 close) + sigma, lower = min(the same two) - sigma.
At the bar closes on HH:00 / HH:30 from 10:00 to 15:00, when flat: close above upper = long, below lower = short, 1 MNQ at market at
once. Stop = max(upper, session VWAP) for a long, min(lower, VWAP) for a short, at least max(10 points, 0.25 sigma) from the entry,
resting at the broker; every later half-hour check moves it to the new level, only in the trade's favour. Flat at 15:55 ET.

SIMULATION ONLY: engine.ninjatrader.is_sim is asked when the switch file is read (load_cfg) and again inside the one function that hands
an order file to NinjaTrader (_adapter_class -> _write_oif). Nothing in the file, the command line or the code turns that off.
THE PAUSE: this lane trades on while the owner's entry pause (data/entry_pause.json) or trading_off.json holds, and never writes them. Those
stop the real accounts; this is fake money. That decision is made here and only here. Its stops: --sim off, the KILL file
data/noise_lane_kill (closes the trade), the owner's KILL SWITCH (data/live_state.json "kill", as the other practice lanes: closes the
trade, nothing new until he starts the bot again), and the phone FLATTEN (closes the trade, nothing new that day).
KEEP-ALIVE: 15:25-15:52 ET belongs to the real accounts' keep-alive orders. No entry after the 15:00 check; in that window only the
15:30 check's stop move goes out (until 15:32), everything else waits for 15:52 (_write_oif refuses it).
ONE LANE PER SIM ACCOUNT: refused while another practice lane is switched on for the same account (unless the owner's pause keeps that
lane from trading), has a trade open on it, or any process holds its lock.

Per trade it keeps (data/noise_lane_state.json, older ones data/noise_lane_trades.jsonl): the signal bar's close (time, price), decided_t, sent_t, ack_t, fill_t, fill_px,
open_next (the next 5m open = the price the paper log assumes), slip_ticks (+ = worse than it), every stop move, the stop's fill price
and time, stop_slip_ticks. A 15:55 close carries no fill price in NinjaTrader's order files: exit_est until its realized $ gives it.
Files (gitignored): data/noise_lane*, logs/noise_lane_orders.log.

    python -X utf8 -m engine.noise_lane --sim on --account Sim103     switch on (off | status)
    python -X utf8 -m engine.noise_lane loop                          the runner (engine/ops_checks starts it on weekdays from 09:25 ET)
"""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import glob
import json
import math
import os
import sys
import time

from . import blitz_lane as _B          # the practice lanes' shared plumbing (stdlib imports only)
from .blitz_lane import ET, OPEN, ROOT, _et, _p, _rj, _wj, et_day

NAME = "Noise band practice"
CFG_NAME, STATE_NAME, KILL_NAME = "noise_lane.json", "noise_lane_state.json", "noise_lane_kill"
# not data/ninjatrader_state_*.json on purpose: engine/hang_guard + autoupdate never restart a hung live bot while one of those holds an
# open trade; a fake-money trade must not cost the real accounts that restart (engine/argus/beats.read_legs knows this name)
NT_STATE_NAME = "noise_lane_nt.json"
BOOK_NAME, KEEP = "noise_lane_trades.jsonl", 40     # finished trades older than the last 40 move from the state to the book
RUN_NAME, LOCK_NAME, START_NAME = "noise_lane_run.json", "noise_lane_run.lock", "noise_lane_start.json"
KEYS = ("on", "account", "nt_folder", "set_at")
DEFAULT_ACCOUNT = "Sim101"
TICK, NB, LOOKBACK = 0.25, 78, 14
CHECKS = tuple(j for j in range(NB) if (570 + 5 * j + 5) % 30 == 0 and 5 <= j < NB - 1)     # bars closing 10:00 ... 15:30
LAST_J = 65                             # the 15:00 check: the last one that may open a trade
MIN_PTS, MIN_SIG = 10.0, 0.25
MAX_LATE_S = 30                         # a check whose bar arrives later is not chased (the same limit as the other lanes)
MAX_GAPS = 3                            # sessions the PC may have missed inside the 14-session average
MOVE_TRIES = 3
FAR = 0.15                              # the adapter wants a target with every stop: 15% away, never meant to fill
QUIET = (15 * 3600 + 25 * 60, 15 * 3600 + 32 * 60, 15 * 3600 + 52 * 60)     # from, last stop move, until (seconds of the ET day)
SEED_NAME, NO_SEED = "noise_lane_seed.json", "noise_lane_seed_off"     # switched on once by itself; the second file = never
OTHERS = (("of_lane.json", "the order-flow practice lane", "Sim102", "ninjatrader_state_oflane.json"),      # switch, words, its default account, its trades
          ("blitz_lane.json", "another practice lane", "Sim101", _B.NT_STATE_NAME))
COSTS = (4, 2)                          # ticks the paper log adds: entry vs the next 5m open, stop vs its price (forward.py usd)


# ------------------------------------------------------------------------------------------------ the switch: simulation only
def sim_problem(account) -> str | None:
    from .ninjatrader import is_sim
    a = str(account or "").strip()
    if a and is_sim(a):
        return None
    return f"'{a}' is not a NinjaTrader simulation account (Sim101 style): {NAME} trades fake money only" if a else "no account named"


def load_cfg(root: str = ROOT) -> dict:
    c = _rj(_p(root, "data", CFG_NAME))
    out = {k: c[k] for k in KEYS if k in c} if isinstance(c, dict) else {}
    out["account"] = str(out.get("account") or DEFAULT_ACCOUNT).strip()
    out["refused"] = sim_problem(out["account"])
    out["on"] = out.get("on") is True and not out["refused"]
    return out


def busy(account, folder: str, root: str = ROOT) -> str | None:
    """Who else uses this Sim account (plain words), else None. A check that cannot be made = busy. While the owner's entry pause holds,
    the other practice lanes open nothing (they obey it), so a lane that is only SET to the account does not count; one with a trade does."""
    a, out, held = str(account).strip().lower(), [], bool(_B.paused(root))
    for n, who, dflt, st in OTHERS:
        c = _rj(_p(root, "data", n))
        if isinstance(c, dict) and c.get("on") is True and str(c.get("account") or dflt).strip().lower() == a and not held:
            out.append(f"{who} is set to {account}")
        elif str(_nt_account(root, st) or "").strip().lower() == a:
            out.append(f"{who} has a trade open on {account}")
    try:
        out += _B._lock_held(account, folder)
    except Exception as e:  # noqa: BLE001
        out.append(f"its account lock cannot be read ({e.__class__.__name__})")
    return "; ".join(out) or None


def unlisted(account, folder: str, now) -> str | None:
    """The Sim account was removed in NinjaTrader after the switch went on: no order file for an account it does not have."""
    from .of_lane import account_seen
    return f"NinjaTrader does not list {account} any more" if account_seen(account, folder, now) is False else None


def _folder(cfg) -> str:
    from .ninjatrader import default_folder
    return cfg.get("nt_folder") or default_folder()


def set_switch(on: bool, account: str | None = None, root: str = ROOT) -> tuple[bool, str]:
    cfg = load_cfg(root)
    acct = str(account or cfg["account"]).strip()
    if on:
        from .of_lane import ACCOUNT_HOWTO, account_seen
        nd = _folder(cfg)
        bad = sim_problem(acct)
        who = None if bad else busy(acct, nd, root)
        if who:
            bad = f"{acct} is busy: {who}"
        if not bad and account_seen(acct, nd) is False:
            bad = f"NinjaTrader does not list {acct} (NinjaTrader > {ACCOUNT_HOWTO})"
        if bad:
            return False, f"NOT switched on: {bad}."
    keep = {k: cfg[k] for k in ("nt_folder",) if cfg.get(k)}
    _wj(_p(root, "data", CFG_NAME), {"on": bool(on), "account": acct if not sim_problem(acct) else DEFAULT_ACCOUNT, **keep,
                                     "set_at": _et(time.time()).strftime("%Y-%m-%d %H:%M ET")}, indent=1)
    if on:
        return True, (f"{NAME} is ON for {acct} (fake money, 1 MNQ). It starts by itself on weekdays at 9:25 AM ET, looks every half hour "
                      "from 10:00 to 15:00 ET and is flat at 15:55 ET.")
    return True, f"{NAME} is OFF: no new trades. An open practice trade keeps its stop and still closes at 15:55 ET."


def free_account(root: str = ROOT, nd: str | None = None, now=None) -> str | None:
    """A NinjaTrader Sim account that is listed right now and that nobody uses; one no other practice lane is set to comes first."""
    from . import broker_balance as BB
    nd = nd or _folder(load_cfg(root))
    r = BB.read(nd, now=now)
    names = [n for n, x in (r.get("rows") or {}).items() if x.get("fresh") and n.lower().startswith("sim") and not sim_problem(n)]
    set_to = {str(c.get("account") or d).strip().lower() for f, _w, d, _s in OTHERS for c in [_rj(_p(root, "data", f))] if isinstance(c, dict)}
    return next((n for n in sorted(names, key=lambda n: (n.lower() in set_to, n)) if not busy(n, nd, root)), None)


def seed(now, root: str = ROOT, nd: str | None = None) -> str | None:
    """Owner 2026-12-27 ("Have a strategy ready by tomorrow morning for each"; he never types commands): switched ON ONCE by itself, fake
    money only, when it was never set up. An OFF is never overridden (the switch file exists then); data/noise_lane_seed_off or
    LE_NOISELANE_SEED=0 = never. No free Sim account = nothing written, asked again 5 minutes later."""
    if os.environ.get("LE_NOISELANE_SEED") == "0" or any(os.path.exists(_p(root, "data", n)) for n in (NO_SEED, SEED_NAME, CFG_NAME, KILL_NAME)):
        return None
    acct = free_account(root, nd, now)
    if not acct:
        return None
    _wj(_p(root, "data", SEED_NAME), {"t": int(now), "account": acct})
    _wj(_p(root, "data", CFG_NAME), {"on": True, "account": acct, **({"nt_folder": nd} if nd else {}),
                                     "set_at": _et(now).strftime("%Y-%m-%d %H:%M ET") + " (by itself)"}, indent=1)
    return acct


def _sod(now) -> int:
    e = _et(now)
    return e.hour * 3600 + e.minute * 60 + e.second


# ------------------------------------------------------------------------------------------------ the order gate
@functools.lru_cache(maxsize=1)
def _adapter_class():
    from .ninjatrader import NinjaTraderAdapter

    class SimAdapter(NinjaTraderAdapter):
        """The bot's NinjaTrader adapter with the lane's own gate in the one place an order file leaves the bot."""

        def _write_oif(self, lines, label):
            s = _sod(self.clock())
            cmds = {str(ln).split(";")[0] for ln in lines}
            bad = sim_problem(self.account)
            if not bad and not cmds <= {"PLACE", "CHANGE", "CANCEL", "CLOSEPOSITION"}:
                bad = f"{'/'.join(sorted(cmds))} is never used by {NAME}"
            if not bad and QUIET[0] <= s < QUIET[2] and not (cmds == {"CHANGE"} and s < QUIET[1]):
                bad = "15:25-15:52 ET is kept free for the real accounts"
            if bad:
                return {"ok": False, "error": "REFUSED: " + bad}
            return super()._write_oif(lines, label)

        def _sweep_stale_oifs(self, max_age):            # only this lane's own leftovers, never another account's order file
            for p in glob.glob(os.path.join(glob.escape(self.incoming), f"oif_le_{self.file_tag}*")):
                try:
                    if time.time() - os.path.getmtime(p) >= max_age:
                        self._withdraw(p)
                except OSError:
                    continue

        def _alert(self, text):                          # fake money never rings the phone: kept for --sim status
            self.__dict__.setdefault("lane_alerts", []).append(str(text)[:200])
    return SimAdapter


def make_adapter(cfg: dict, root: str = ROOT, nd: str | None = None, clock=None):
    bad = sim_problem(cfg.get("account"))
    if bad:
        raise ValueError(bad)                            # before the constructor: that already takes the account's lock
    ad = _adapter_class()({"adapter": "ninjatrader", "sym": "NQ", "nt_account": cfg["account"], "nt_contract": "micro",
                           "params": {"max_micros": 1, "flat_mod": 955}, "nt_session_from": 600, "nt_all_hours": False,
                           "nt_max_entries_day": 12, "nt_file_tag": "noiselane", "nt_state_path": _p(root, "data", NT_STATE_NAME),
                           "nt_reset_ok_path": _p(root, "data", "noise_lane_reset_ok.json"),
                           "nt_audit_log": _p(root, "logs", "noise_lane_orders.log"), "nt_folder": nd or _folder(cfg)}, clock=clock)
    ad._alert_fn = ad._alert
    return ad


# ------------------------------------------------------------------------------------------------ bars and levels
class Feed:
    """The bot's own NinjaTrader bar files, read only."""

    def __init__(self, nd):
        from .ninjatrader import NinjaTraderBars
        self.nd, self.b = nd, NinjaTraderBars(nd)

    def bars(self, now):
        df, why, _full = self.b.recent_bars("NQ", "5m", "40d", now=now)
        return df, why

    def open_now(self, now):
        return self.b.forming_open("NQ", now)            # (minute, its first price): at a check this is the next 5m bar's open

    def contract(self, now):
        from .ninjatrader import nt_instrument
        return self.b.chart_instrument("NQ") or nt_instrument("MNQ", _et(now).date())

    def archive(self, root):
        from . import pcbars
        return pcbars.archive_read("NQ", "5m", _p(root, "data", "nt_bars"))


def _ts(day: str, mod: int) -> int:
    d = dt.date.fromisoformat(day)
    return int(dt.datetime(d.year, d.month, d.day, mod // 60, mod % 60, tzinfo=ET).timestamp())


def _by_day(df) -> dict:
    """{day: (|close - open 09:30| per bar of a full session else None, the last regular-hours column, its close)}."""
    import numpy as np
    import pandas as pd
    if df is None or not len(df):
        return {}
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    col = ((et.dt.hour * 60 + et.dt.minute - 570) // 5).to_numpy()
    day = et.dt.strftime("%Y-%m-%d").to_numpy()
    m = (col >= 0) & (col < NB)
    o, c, col, day = df["open"].to_numpy(float)[m], df["close"].to_numpy(float)[m], col[m], day[m]
    out = {}
    for d in np.unique(day):
        i = day == d
        k = col[i]
        full = len(k) == NB and bool((k == np.arange(NB)).all())
        out[str(d)] = (np.abs(c[i] - o[i][0]) if full else None, int(k[-1]), float(c[i][-1]))
    return out


def context(day: str, df, contract, extra=None) -> dict:
    """The day's fixed numbers: {"ok", "sig": sigma per bar, "pc": yesterday's close, "gaps"} or {"ok": False, "why"} (no trading)."""
    import numpy as np
    from . import cme_calendar as CAL, contracts, pcbars

    def no(why, final=False):
        return {"day": day, "ok": False, "why": why, "final": final}

    def back(d):
        d -= dt.timedelta(days=1)
        while d.weekday() >= 5 or CAL.full_closure(d) or (CAL.early_close(d) or 960) <= 570:
            d -= dt.timedelta(days=1)
        return d
    d0 = dt.date.fromisoformat(day)
    if d0.weekday() >= 5 or CAL.full_closure(d0):
        return no("no session today", True)
    if CAL.early_close(d0) is not None:
        return no("half day: the rule trades full sessions only", True)
    if df is None or not len(df):
        return no("no NinjaTrader bars")
    prev = back(d0)
    df, _info = pcbars.roll_repair(df, "NQ", contract)
    g = contracts.guard(df, "NQ", contract, since=_ts(prev.isoformat(), 570))
    if g.get("clean") is not True:
        return no("yesterday and today are on two contracts' prices")
    days = _by_day(df)
    pc, last = days.get(prev.isoformat()), ((CAL.early_close(prev) or 960) - 570) // 5 - 1
    if pc is None or pc[1] != last:
        return no(f"the close of {prev.isoformat()} is missing")
    have = {**{k: v for k, v in _by_day(extra).items() if v[0] is not None}, **{k: v for k, v in days.items() if v[0] is not None}}
    rows, gaps, d = [], [], prev
    while len(rows) < LOOKBACK and (d0 - d).days < 60:
        if CAL.early_close(d) is None:
            v = have.get(d.isoformat())
            rows.append(v[0]) if v else gaps.append(d.isoformat())
        d = back(d)
    if len(rows) < LOOKBACK or len(gaps) > MAX_GAPS:
        return no(f"only {len(rows)} of the last {LOOKBACK} full sessions held, {len(gaps)} missing")
    return {"day": day, "ok": True, "sig": [float(x) for x in np.array(rows[::-1]).mean(axis=0)], "pc": pc[2], "gaps": gaps}


def session(df, now, t0) -> dict:
    """Today's closed 5m bars from 09:30 on without a hole: {"n", "O", "C", "VW"}. A hole ends it there (it heals if the bar comes)."""
    import numpy as np
    d = df[(df["time"] >= t0) & (df["time"] < t0 + NB * 300) & (df["time"] + 300 <= now)]
    k = ((d["time"].to_numpy(np.int64) - t0) // 300)
    ok = k == np.arange(len(k))
    n = len(k) if ok.all() else int(np.argmin(ok))
    if d["volume"].iloc[:n].sum() <= 0:
        n = 0                                            # a feed without volume has no VWAP: no bar is better than a wrong stop
    O, H, L, C, V = (d[x].to_numpy(float)[:n] for x in ("open", "high", "low", "close", "volume"))
    return {"n": n, "O": O, "C": C, "VW": np.cumsum((H + L + C) / 3.0 * V) / np.maximum(np.cumsum(V), 1.0)}


def levels(ctx, T, j):
    """(upper, lower, sigma, long stop level, short stop level) at the close of bar j."""
    o, sg, vw = float(T["O"][0]), ctx["sig"][j], float(T["VW"][j])
    ub, lo = max(o, ctx["pc"]) + sg, min(o, ctx["pc"]) - sg
    return ub, lo, sg, max(ub, vw), min(lo, vw)


def grid(px, d) -> float:
    """A model price as a resting stop: the tick where the same trades touch it (long: at or below, short: at or above)."""
    return (math.floor(px / TICK + 1e-9) if d == 1 else math.ceil(px / TICK - 1e-9)) * TICK


# ------------------------------------------------------------------------------------------------ the book
def load_state(root: str = ROOT) -> dict:
    s = _rj(_p(root, "data", STATE_NAME))
    return s if isinstance(s, dict) and isinstance(s.get("trades"), list) else {"day": None, "trades": [], "log": []}


def save_state(S: dict, root: str = ROOT):
    old, S["trades"], S["log"] = S["trades"][:-KEEP], S["trades"][-KEEP:], S["log"][-100:]
    if old:                                              # the state stays small (read every run); every trade stays on file
        with open(_p(root, "data", BOOK_NAME), "a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(t, default=float) + "\n" for t in old)
    _wj(_p(root, "data", STATE_NAME), S)


def all_trades(root: str = ROOT) -> list:
    """Every practice trade ever taken, oldest first (the book file, then the state's last ones)."""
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


def _open_trades(S) -> list:
    return [t for t in S["trades"] if t["status"] in OPEN]


def _nt_account(root, name: str = NT_STATE_NAME) -> str | None:
    """The account of an open bracket in an adapter file (default: the lane's own, after a restart), else None."""
    from .ninjatrader import OPEN_STATUSES
    s = _rj(_p(root, "data", name)) or {}
    return s.get("account") if any(isinstance(x, dict) and x.get("status") in OPEN_STATUSES for x in s.get("legs") or []) else None


_LIVE: dict = {}                         # {path: (its mtime, "kill")}: read only when the bot wrote it, so its save never meets our open file


def killed(root: str = ROOT) -> str | None:
    """What stops this lane (plain words), else None: its own KILL file, or the owner's KILL SWITCH. That one flattens every account in
    NinjaTrader, this one too; the lane used to buy again at the next half hour. It stays on until he starts the bot again."""
    if os.path.exists(_p(root, "data", KILL_NAME)):
        return "KILL file"
    p = _p(root, "data", "live_state.json")
    try:
        m = os.stat(p).st_mtime_ns
    except OSError:
        return None
    if _LIVE.get(p, (None,))[0] != m:
        d = _rj(p)
        if not isinstance(d, dict):                      # caught in the middle of a save: the last answer, asked again at once
            return "KILL switch" if _LIVE.get(p, (0, False))[1] else None
        _LIVE[p] = (m, d.get("kill") is True)
    return "KILL switch" if _LIVE[p][1] else None


def quiet(now) -> bool:
    return QUIET[0] <= _sod(now) < QUIET[2]


def _book(S, ad, now, t0, last_px):
    """Fills and exits from NinjaTrader's reports (the shared booking), plus the times and ticks this practice run is for."""
    was = [t for t in _open_trades(S)]
    _B._sync(S, ad, now, last_px)
    for tr in was:
        lg = next((x for x in list(ad.legs) + list(ad.history)[::-1] if int(x.get("entry_t") or 0) == tr["entry_t"]), {})
        for k, src in (("sent_t", "send_at"), ("ack_t", "ack_at"), ("fill_seen_t", "fill_seen_at")):
            if lg.get(src):
                tr[k] = round(float(lg[src]), 2)
        if tr.get("filled"):                             # NinjaTrader's report file time, unless this PC's clock says it cannot be
            m = lg.get("fill_mtime")
            tr["fill_t"] = round(float(m), 2) if m and tr["decided_t"] - 1 <= m <= now + 1 else tr.get("fill_seen_t")
        if tr["status"] != "closed" or not tr.get("filled"):
            continue
        t, tr["kind"] = now, {"stop": "STOP", "target": "FAR TARGET"}.get(tr.get("why"), "FLAT" if _et(now).hour * 60 + _et(now).minute >= 955 else "CLOSED")
        if tr["kind"] == "STOP":
            m = (ad.read_order(tr["stop_id"]) or {}).get("mtime")
            t = float(m) if m and tr["entry_t"] <= m <= now + 1 else now
            tr["stop_fill_t"], tr["stop_fill_px"] = round(t, 2), tr["exit_px"]
            at = next((m[1] for m in tr.get("moves") or [] if m[0] > t), tr["stop_now"])     # it filled while a move was on its way
            tr["stop_slip_ticks"] = round((at - tr["exit_px"]) * tr["d"] / TICK, 1)
        tr["exit_t"], tr["exit_j"] = int(t), int(min(NB - 1, (t - t0) // 300))


def _measure(S, T):
    """The entry against the price the paper log assumes: the open of the 5m bar after the signal (its closed bar decides)."""
    for tr in S["trades"]:
        if tr["day"] == S["day"] and not tr.get("open_final") and T["n"] > tr["j"] + 1:
            tr["open_next"], tr["open_final"] = float(T["O"][tr["j"] + 1]), True
        if tr.get("fill_px") is not None and tr.get("open_next") is not None:
            tr["slip_ticks"] = round((tr["fill_px"] - tr["open_next"]) * tr["d"] / TICK, 1)


def _trail(S, ctx, T, j):
    """The half-hour check of an open trade: the model's stop to the new level, only in the trade's favour."""
    _ub, _lo, _sg, up, dn = levels(ctx, T, j)
    for tr in _open_trades(S):
        c, d = (up if tr["d"] == 1 else dn), tr["d"]
        if tr["day"] == S["day"] and tr["j"] < j and (T["C"][j] - c) * d > 0 and (c - tr["stop_raw"]) * d > 0:
            tr["stop_raw"], tr["move_j"], tr["tries"] = float(c), j, 0


def _push_stop(S, ad, now, T):
    """The broker's stop to the model's stop (after a restart: past the price already = close instead)."""
    if QUIET[1] <= _sod(now) < QUIET[2]:
        return                                           # missed at 15:30: tried again from 15:52
    for tr in _open_trades(S):
        d, px = tr["d"], grid(tr["stop_raw"], tr["d"])
        if not tr.get("filled") or (px - tr["stop_now"]) * d < TICK or tr.get("tries", 0) >= MOVE_TRIES or tr.get("close"):
            continue
        if T["n"] and (T["C"][-1] - px) * d <= 0:
            tr["close"] = "price is past the moved stop"
            continue
        tr["tries"] = tr.get("tries", 0) + 1
        r = ad.send({"side": "modify", "stop": px, "entry_t": tr["entry_t"]})
        if r.get("ok"):
            tr.setdefault("moves", []).append([int(now), tr["stop_now"], px])
            tr["stop_now"] = px
        else:
            _B._note(S, now, f"stop move to {px:,.2f} not accepted ({r.get('error')})")


def _signal(S, cfg, ctx, T, j, now, t0, feed) -> dict | None:
    """The trade the rule takes at the close of bar j (flat), else None."""
    ub, lo, sg, up, dn = levels(ctx, T, j)
    c = float(T["C"][j])
    d = 1 if c > ub else -1 if c < lo else 0
    if not d:
        return None
    t_chk = t0 + 300 * (j + 1)
    fo = feed.open_now(now)
    nxt = float(fo[1]) if fo and int(fo[0]) == t_chk else None
    est = (nxt if nxt is not None else c) + d * TICK
    mn = max(MIN_PTS, MIN_SIG * sg)
    raw = min(up, est - mn) if d == 1 else max(dn, est + mn)
    return {"id": f"N|{t_chk}", "day": S["day"], "d": d, "j": j, "signal_t": t_chk, "signal_px": c, "entry_t": t_chk, "decided_t": round(now, 2),
            "open_next": nxt, "est": est, "stop_raw0": raw, "stop_raw": raw, "stop": grid(raw, d), "stop_now": grid(raw, d),
            "target": round(est * (1 + d * FAR) / TICK) * TICK, "qty": 1, "sigma": round(sg, 2), "account": cfg["account"]}


def tick(now: float | None = None, root: str = ROOT, ad=None, feed=None, clock=None, wire=None) -> dict:
    """One run. Returns {"S", "ad", "feed", "routed"}; the runner hands ad and feed back in. OFF and flat = it touches nothing."""
    now = float(now or time.time())
    cfg, S, day = load_cfg(root), load_state(root), et_day(now)
    was = json.dumps(S, default=float)
    held = next((t.get("account") for t in _open_trades(S)), None) or _nt_account(root)
    out = {"S": S, "ad": ad, "feed": feed, "routed": []}
    if not cfg["on"] and not held and ad is None:
        return {**out, "off": cfg["refused"] or "switched off"}
    if feed is None:
        feed = out["feed"] = Feed(_folder(cfg))
    if S["day"] != day:
        S.update(day=day, done_j=-1, late_j=-1, ctx=None)
    t0 = _ts(day, 570)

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
            _B._note(S, now, f"the open practice trade cannot be managed now: {why}")
            save_state(S, root)
            return {**out, "ad": None}
    out["ad"] = ad
    # ---- today's bars (read only when a new one is due) and the day's numbers
    due = min(NB, int((now - t0) // 300))
    T, ctx = {"n": 0, "O": [], "C": [], "VW": []}, S.get("ctx") or {}
    if due > S["done_j"] + 1 or not (ctx.get("ok") or ctx.get("final")) or _open_trades(S):
        df, _why = feed.bars(now)
        if df is not None:
            T = session(df, now, t0)
        if not (ctx.get("ok") or ctx.get("final")) and now - (ctx.get("t") or 0) >= 60:
            con = feed.contract(now)
            ctx = context(day, df, con)
            if not ctx["ok"] and not ctx["final"] and df is not None:
                ctx = context(day, df, con, feed.archive(root))
            S["ctx"] = ctx = {**ctx, "t": int(now)}
    # ---- the open trade: NinjaTrader's reports, the KILL file / FLATTEN, the missed and the new checks
    fo = feed.open_now(now) if ad is not None else None
    last_px = float(fo[1]) if fo else float(T["C"][-1]) if T["n"] else None
    fp = _B.flatten_press(root)
    pressed = bool(fp and fp["day"] == day)
    if ad is not None:
        ad.tick()
        _book(S, ad, now, t0, last_px)
        for tr in _open_trades(S):
            if killed(root) or (pressed and fp["t"] >= tr["decided_t"]):
                tr["close"] = tr.get("close") or killed(root) or "phone FLATTEN"
    for j in range(S["done_j"] + 1, T["n"]):
        S["done_j"] = j
        if j not in CHECKS or not ctx.get("ok"):
            continue
        if _open_trades(S):
            _trail(S, ctx, T, j)
        elif j <= LAST_J and cfg["on"] and not any(t["day"] == day and t.get("exit_j", -1) >= j for t in S["trades"]):
            tr = _signal(S, cfg, ctx, T, j, now, t0, feed)
            late = now - (t0 + 300 * (j + 1))
            if tr is None:
                continue
            why = (f"its bar came {late:.0f} s after the close (max {MAX_LATE_S} s): not chased" if late > MAX_LATE_S or j != T["n"] - 1 else
                   f"the {killed(root)} is on" if killed(root) else "flattened from the phone today" if pressed else None)
            if not why and ad is None:
                why = busy(cfg["account"], feed.nd, root) or unlisted(cfg["account"], feed.nd, now)
                if not why:
                    ad, why = adapter(cfg["account"])
                    out["ad"] = ad
                    if ad is not None:
                        ad.tick()
            elif not why and ad.account != cfg["account"]:
                why = f"still finishing on {ad.account}"
            S["trades"].append(tr)
            if why:
                tr.update(status="refused", why=why)
                _B._note(S, now, f"{tr['id']} not sent: {why}")
            else:
                _send(S, ad, tr, now, root)
                _book(S, ad, float((clock or time.time)()), t0, last_px)
                if tr["status"] in OPEN:
                    out["routed"].append(tr)
    if ctx.get("ok") and due - 1 > S["done_j"] and due - 1 in CHECKS and S["late_j"] != due - 1 and now - (t0 + 300 * due) > MAX_LATE_S:
        S["late_j"] = due - 1
        _B._note(S, now, f"a 5-minute bar is missing at the {_et(t0 + 300 * due):%H:%M} check: no new trade, an open one keeps its stop")
    if ad is not None:
        _push_stop(S, ad, now, T)
        for tr in _open_trades(S):
            if tr.get("close") and tr.get("filled") and not tr.get("close_t") and not quiet(now):
                tr["close_t"] = int(now)                 # once: the adapter repeats a close NinjaTrader has not confirmed
                _B._note(S, now, f"{tr['id']}: closing ({tr['close']})")
                ad.flatten({"reason": tr["close"], "entry_t": tr["entry_t"]})
                _book(S, ad, now, t0, last_px)
        for text in ad.__dict__.pop("lane_alerts", []):
            _B._note(S, now, "NinjaTrader: " + text)
        if not ad.legs and not ad.watch and not _open_trades(S) and not _nt_account(root):
            ad.release_lock()                            # flat: the Sim account is free for the others
            out["ad"] = None
    _measure(S, T)
    _B._broker_exits(S, feed.nd, now)                    # the 15:55 close's real price from the Sim account's realized $
    if json.dumps(S, default=float) != was:
        save_state(S, root)
    return out


def _send(S, ad, tr, now, root):
    """One market order with its resting stop; the trade is on disk before the order file goes out (a restart never sends it twice)."""
    tr["status"] = "sending"
    rz = _B._rz_before(S, tr["account"], ad.folder, now)
    if rz:
        tr["rz0"] = rz
    save_state(S, root)
    r = ad.send({"side": "buy" if tr["d"] == 1 else "sell", "qty": 1, "stop": tr["stop"], "target": tr["target"], "entry": tr["est"], "sym": "NQ",
                 "entry_t": tr["entry_t"]})
    if any(int(x.get("entry_t") or 0) == tr["entry_t"] for x in list(ad.legs) + list(ad.history)):
        tr["status"] = "open"
        _B._note(S, now, f"{tr['id']}: {'BUY' if tr['d'] == 1 else 'SELL'} 1 MNQ on {tr['account']}, stop {tr['stop']:,.2f}")
    else:
        tr.update(status="refused", why=str(r.get("error") or "not placed"))
        _B._note(S, now, f"{tr['id']} not sent: {tr['why']}")


# ------------------------------------------------------------------------------------------------ words
def status_text(root: str = ROOT) -> str:
    cfg, S = load_cfg(root), load_state(root)
    beat = _rj(_p(root, "data", RUN_NAME)) or {}
    done = [t for t in all_trades(root) if t.get("filled")]
    out = [f"{NAME}: {'ON' if cfg['on'] else 'OFF'}, account {cfg['account']} (fake money, 1 MNQ)" + (f". REFUSED: {cfg['refused']}" if cfg["refused"] else "")]
    if killed(root):
        out.append(f"The {killed(root)} is on: nothing new is traded.")
    for words, key, paper in (("Entry", "slip_ticks", COSTS[0]), ("Stop", "stop_slip_ticks", COSTS[1])):
        v = [t[key] for t in done if t.get(key) is not None]
        if v:
            out.append(f"{words} cost: {sum(v) / len(v):+.1f} ticks on average, worst {max(v):+.1f} ({len(v)} fills; the paper log assumes {paper}).")
    closed = [t for t in done if t.get("pnl") is not None]
    if closed:
        out.append(f"{len(closed)} practice trades closed, ${sum(t['pnl'] for t in closed):+,.0f} after costs.")
    if S.get("ctx") and not S["ctx"].get("ok"):
        out.append(f"{S['ctx']['day']}: no trading ({S['ctx']['why']}).")
    if beat.get("err"):
        out.append(f"Last error: {beat['err']}")
    return "\n".join(out + [f"  {_et(n['t']):%m-%d %H:%M} {n['text']}" for n in S["log"][-5:]])


# ------------------------------------------------------------------------------------------------ the runner
def loop_should_stop(root: str, ad, now) -> str | None:
    S = load_state(root)
    if ad is not None or _open_trades(S) or _nt_account(root):
        return None
    e = _et(now)
    mod = e.hour * 60 + e.minute
    if not load_cfg(root)["on"] or killed(root):
        return "off"
    if e.weekday() >= 5 or mod >= 970 or (mod >= 910 and not any(now - (t.get("exit_t") or 0) < 660 for t in S["trades"])):
        return "done for today"                          # 15:10 when flat (the last check was 15:00); 11 min after a later exit
    return None


def _nap(now) -> float:
    """1 s around the half-hour checks and 15:55, else 5 s."""
    s = _sod(now)
    return 1.0 if any(-6 <= s - x <= MAX_LATE_S + 5 for x in (round(s / 1800) * 1800, 955 * 60)) else 5.0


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
                r = (tick_fn or tick)(now=now, root=root, ad=ad, feed=feed)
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


def tiny(root: str = ROOT) -> dict | None:
    """The practice run in ~90 B for the PC's own post (key "nb"): on, trades filled, entry ticks (average, worst), stop ticks, $, error."""
    if not isinstance(_rj(_p(root, "data", CFG_NAME)), dict):
        return None
    done, S = [t for t in all_trades(root) if t.get("filled")], load_state(root)
    e, s = ([t[k] for t in done if t.get(k) is not None] for k in ("slip_ticks", "stop_slip_ticks"))
    return {"on": int(load_cfg(root)["on"]), "n": len(done), "e": round(sum(e) / len(e), 1) if e else None, "w": max(e) if e else None,
            "s": round(sum(s) / len(s), 1) if s else None, "u": round(sum(t.get("pnl") or 0 for t in done)),
            "x": sum(t.get("status") == "refused" for t in S["trades"]), "d": (S.get("day") or "")[5:],
            "er": int(bool((_rj(_p(root, "data", RUN_NAME)) or {}).get("err")))}


def kick(now, root: str = ROOT, popen=None, nd: str | None = None) -> str | None:
    """Start the runner when it is due (engine/ops_checks.noise_lane_kick, every 5 min): weekdays 09:25-15:05 ET while switched on, any
    time until 16:55 ET while a practice trade is open; never twice. None / a word = what it did."""
    e = _et(now)
    mod = e.hour * 60 + e.minute
    if e.weekday() >= 5 or not 565 <= mod < 1015:
        return None
    if not isinstance(_rj(_p(root, "data", CFG_NAME)), dict) and (mod >= 905 or not seed(now, root, nd)):
        return "off"                                     # never set up, and no free Sim account to start on
    cfg = load_cfg(root)
    if not (_nt_account(root) or _open_trades(load_state(root))):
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
    (popen or subprocess.Popen)([sys.executable, "-X", "utf8", "-m", "engine.noise_lane", "loop"], **kw)
    return "started"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="engine.noise_lane", description=f"{NAME}: a NinjaTrader SIMULATION account only (switched on once by itself, --sim off stops it for good)")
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
