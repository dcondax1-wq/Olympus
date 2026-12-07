"""The BLITZ Sim practice LANE (day-blitz-sim 2026-12-01): BLITZ's own decisions sent as REAL orders to a NinjaTrader SIMULATION
account (default Sim101), so we get real fills and real slippage, and a graduation tracker (engine/blitz_grad.py) scores them.

OFF by default. Built like the order-flow lane (engine/of_lane.py): its own process, its own switch, its own adapter state and audit
log. A real (eval / funded) account is NOT possible from this file: any account that is not a NinjaTrader simulation account
(Sim101, SimNNN, PlaybackNNN) is refused at the switch, at every run and by the adapter's own live gate (its config never carries the
arming keys or the live phrase). Graduating only writes a Decide card; the owner's yes and the typed phrase are always the step after.

Decisions: the SAME code as the BLITZ paper lane (engine/blitz_paper.step -> engine/blitz.step: the Engine the research backtest is
held to, 330/330 parity), on the lane's own copy of the paper state (data/blitz_lane_state.json "paper"; data/blitz_paper/ is never
touched). A signal at a 1m check close (11:00, 11:30 ... 15:30 ET) leaves the Engine's pending entry: the lane sends a MARKET entry at
once (the model fills at the next bar's open + 1 tick) with the stop at the model's stop and an OCO limit at 20R (never reached). The
trailed stop (after +1R, 1.5R behind the best price) is moved at the broker when the model moves it (only ever tighter); when the
model exits (30 bars, the 15:54 flat bar, the stop) the Sim position is closed at market if the broker stop has not already done it.

Guards, in order (any one = not routed, logged in plain words; the paper trade still runs, as BLITZ's research eval does):
  switch        data/blitz_lane.json {"on": true}; absent / unreadable = OFF
  sim only      the account must be a NinjaTrader simulation account (engine.ninjatrader.is_sim)
  kill          data/live_state.json "kill" (the owner's kill) or data/blitz_lane_kill: no new entry, an open trade is closed
  pause         the owner's entry pause (data/entry_pause.json, engine/entry_pause: the same file LIT / ATLAS / the OF lane honour)
  flatten       the phone FLATTEN (engine/live.Bot.flatten_now writes data/of_lane_flatten.json; data/blitz_lane_flatten.json also
                counts): the lane's open trade is closed and no new entry until the next trading day
  calendar      weekend, CME full closure, the entry cut (15:55, or 15 min before a CME early close)
  late          the signal bar closed more than MAX_LATE_S ago (a stale signal is never chased)
  busy          the Sim account is used by something else (ATLAS's Sim101 week, an ATLAS lane / BLITZ account C / the OF lane on it,
                or another process holding its NinjaTrader account lock)
  one position  the lane's own open trade, or ANY NQ position NinjaTrader shows on the lane's account
  day cap       max_per_day entries a trading day (default 6 = BLITZ's own) counted from the lane's trade log, never from memory
  day loss      a runaway backstop only: no new entry once today's Sim $ <= -max_day_loss_usd (default $1,500). BLITZ's own -3R
                day stop is the rule (in the Engine: no signal is taken after it), so this never cuts a trade the model takes
  hedge         another account holds the opposite NQ side (MFFU's rule across your own accounts, kept on Sim too)
  size          $150 risk a trade (blitz._fixed_q: at least 1 micro, max_micros 10), the research's "$150 a trade"
Files (all gitignored): data/blitz_lane.json (switch), data/blitz_lane_state.json (book + paper copy), data/blitz_grad.json (the
tracker), data/ninjatrader_state_blitzlane.json (the adapter's write-ahead state), logs/ninjatrader_oif_blitzlane.log (every order
line: engine.datapipe reads it as lane "blitzlane"), data/blitz_lane_run.json (heartbeat).

    python -X utf8 -m engine.blitz_lane --sim on|off|status [--account Sim101]   the switch (plain words)
    python -X utf8 -m engine.blitz_lane tick                                     one run
    python -X utf8 -m engine.blitz_lane loop                                     every 5 s until 16:10 ET (engine/ops_checks.blitz_lane_kick)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
CFG_NAME, STATE_NAME, NT_STATE_NAME, KILL_NAME = "blitz_lane.json", "blitz_lane_state.json", "ninjatrader_state_blitzlane.json", "blitz_lane_kill"
FLATTEN_NAMES = ("of_lane_flatten.json", "blitz_lane_flatten.json")   # the phone FLATTEN (engine/live.Bot.flatten_now writes the first)
AUDIT_NAME = "ninjatrader_oif_blitzlane.log"
LANE = "blitzlane"
RUN_NAME, STOP_NAME, RUN_LOCK_NAME = "blitz_lane_run.json", "blitz_lane_stop", "blitz_lane_run.lock"
DEFAULT_CFG = {"on": False, "account": "Sim101", "risk_usd": 150.0, "max_micros": 10, "max_per_day": 6, "max_day_loss_usd": 1500.0,
               "grad_account": "the ATLAS funded 25K (next to ATLAS)", "grad_size": "$150 risk a trade (about 1-3 micros)"}
EXTRA_KEYS = ("set_at", "nt_folder", "grad_rule")   # grad_rule: engine/blitz_grad.rule_of ("g2" = the 2-look gate; owner decides)
TICK, PV, COMM = 0.25, 2.0, 1.90
TGT_R = 20.0                # BLITZ's OCO limit (blitz.TGT_R: never reached in practice)
MAX_LATE_S = 30             # the model fills at the next bar's open: act within 30 s of the signal bar's close, else not chased
SETTLE_S = 2                # a 1m bar counts as closed 2 s after its close (the feed file's last write)
FLAT_MOD = 955
SESSION_FROM = 10 * 60 + 30
LOOP_S = 5
MAX_ROWS = 800              # lane trades kept (the graduation needs every one; ~2 years at 7 a week)
LOG_ROWS = 300
OPEN = ("sending", "open")
ACCOUNT_HOWTO = "NinjaTrader > Accounts tab > Add Sim account"
# wave-blitz 2026-12-02: a market close (time exit, 15:54 flat, the model's exit, kill, FLATTEN) has no order id with a fill price
# (CLOSEPOSITION), so its exit was the last bar's close (est.). NinjaTrader's own realized $ for the account (le_feed/accounts.csv,
# LE_BarFeed once a minute) before the entry and after the close gives the REAL exit: gross = realized delta + commission (learned
# from the trades whose exit IS measured: a stop / target fill). Until one measured trade has calibrated it, exits stay estimated.
RZ_SETTLE_S = 3             # a row written >= 3 s after our fill / close carries it (NinjaTrader books realized $ at the fill)
RZ_WAIT_S = 600             # no usable row within 10 min of the close: that exit stays estimated
RZ_MAX_PTS = 10.0           # a broker exit > 10 points from the estimate = something else traded the account: not used
RZ_CPC_MIN, RZ_CPC_MAX = -1.0, 10.0   # commission a contract (round trip) learned from a measured trade; outside = not a clean pair


def _p(root, *a):
    return os.path.join(root, *a)


def _rj(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _wj(p, obj, indent=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=indent, separators=None if indent else (",", ":"), default=float)
    from . import fsutil
    fsutil.replace(tmp, p)


def _et(t) -> dt.datetime:
    return dt.datetime.fromtimestamp(int(t), ET)


def et_day(t) -> str:
    return _et(t).strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------------------------ the switch
def load_cfg(root: str = ROOT) -> dict:
    c = _rj(_p(root, "data", CFG_NAME))
    out = dict(DEFAULT_CFG)
    if isinstance(c, dict):
        out.update({k: v for k, v in c.items() if k in DEFAULT_CFG or k in EXTRA_KEYS})
    else:
        out["on"] = False
    out["on"] = out.get("on") is True
    return out


def _save_cfg(c: dict, root: str):
    _wj(_p(root, "data", CFG_NAME), {k: c[k] for k in list(DEFAULT_CFG) + list(EXTRA_KEYS) if k in c}, indent=1)


def sim_problem(account) -> str | None:
    """None when the account is a NinjaTrader simulation account, else why it is refused (no switch can change that here)."""
    from .ninjatrader import is_sim
    a = str(account or "").strip()
    if not a:
        return "no account named"
    if not is_sim(a):
        return (f"account '{a}' is not a NinjaTrader simulation account (Sim101 / SimNNN / PlaybackNNN): the BLITZ practice lane "
                "trades simulation only; real money needs its graduation, your yes and the typed phrase")
    return None


def set_switch(on: bool, account: str | None = None, root: str = ROOT) -> tuple[bool, str]:
    c = load_cfg(root)
    if account:
        c["account"] = str(account).strip()
    if on:
        bad = sim_problem(c["account"])
        if bad:
            return False, "NOT switched on: " + bad + "."
    c["on"] = bool(on)
    c["set_at"] = _et(time.time()).strftime("%Y-%m-%d %H:%M ET")
    _save_cfg(c, root)
    if on:
        return True, (f"BLITZ practice lane ON for {c['account']} (simulation money, real NinjaTrader fills). It sends BLITZ's own trades: "
                      f"${float(c['risk_usd']):,.0f} risk a trade, max {c['max_per_day']} a day, one at a time, flat by 15:55 ET. "
                      f"It graduates after {_gate_n()} trades with PF >= 1.30 and slippage within budget (then a Decide card).")
    return True, "BLITZ practice lane OFF: no new trades. An open Sim trade keeps its stop and still closes by 15:55 ET."


def _gate_n() -> int:
    from .blitz_grad import GATE
    return int(GATE["n"])


def busy_words(account: str, folder: str | None = None, root: str = ROOT) -> str | None:
    """Plain words when something else uses the lane's Sim account now (then the lane waits, it never fights for it), else None."""
    a = str(account or "").strip().lower()
    out = []
    try:
        if a == "sim101":
            from .of_lane import sim101_holders
            out += [w for w in sim101_holders(folder) if "BLITZ practice lane" not in w]
        else:
            out += _lock_held(account, folder)
    except Exception:  # noqa: BLE001
        pass
    try:
        oc = _rj(_p(root, "data", "of_lane.json")) or {}
        if oc.get("on") is True and str(oc.get("account") or "").strip().lower() == a:
            out.append(f"the order-flow lane trades {account}")
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import account_c as AC
        cc = AC.raw_cfg(root if root != ROOT else None)
        if isinstance(cc, dict) and str(cc.get("account") or "").strip().lower() == a:
            out.append(f"BLITZ account C trades {account}")
    except Exception:  # noqa: BLE001
        pass
    return "; ".join(dict.fromkeys(out)) or None


def _lock_held(account: str, folder: str | None) -> list:
    """Another process holds NinjaTrader's account lock for this account (le_locks\\<account>.lock)."""
    from .ninjatrader import LOCK_DIR, default_folder
    lp = os.path.join(folder or default_folder(), LOCK_DIR, f"{account}.lock")
    if not os.path.exists(lp):
        return []
    fh = open(lp, "a+")
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    except OSError:
        return [f"another bot process holds the {account} account lock"]
    finally:
        fh.close()
    return []


# ------------------------------------------------------------------------------------------------ the book
def new_state() -> dict:
    return {"v": 1, "lane": LANE, "day": None, "paper": None, "trades": [], "log": [], "killed_day": None, "flattened_t": 0}


def load_state(root: str = ROOT) -> dict:
    s = _rj(_p(root, "data", STATE_NAME))
    return s if isinstance(s, dict) and isinstance(s.get("trades"), list) else new_state()


def save_state(S: dict, root: str = ROOT):
    S["trades"] = S["trades"][-MAX_ROWS:]
    S["log"] = S["log"][-LOG_ROWS:]
    _wj(_p(root, "data", STATE_NAME), S)


def _note(S, now, text, **kw):
    S["log"].append({"t": int(now), "text": text, **kw})


def make_adapter(cfg: dict, root: str = ROOT, nd: str | None = None, clock=None):
    """The existing NinjaTrader adapter on the lane's (simulation) account, its own state + audit files. Never armed."""
    from .ninjatrader import NinjaTraderAdapter
    acfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_account": cfg["account"], "nt_contract": "micro",
            "params": {"max_micros": int(cfg.get("max_micros") or 10), "flat_mod": FLAT_MOD},
            "nt_session_from": SESSION_FROM, "nt_all_hours": False, "nt_max_entries_day": int(cfg.get("max_per_day") or 6) + 1,
            "nt_file_tag": LANE, "nt_state_path": _p(root, "data", NT_STATE_NAME), "nt_audit_log": _p(root, "logs", AUDIT_NAME)}
    if nd or cfg.get("nt_folder"):
        acfg["nt_folder"] = nd or cfg["nt_folder"]
    return NinjaTraderAdapter(acfg, clock=clock)


def _nt_open(root) -> bool:
    from .ninjatrader import OPEN_STATUSES
    s = _rj(_p(root, "data", NT_STATE_NAME), {}) or {}
    return any(isinstance(lg, dict) and lg.get("status") in OPEN_STATUSES for lg in s.get("legs") or [])


def _nt_open_account(root) -> str | None:
    s = _rj(_p(root, "data", NT_STATE_NAME), {}) or {}
    return str(s["account"]) if _nt_open(root) and s.get("account") else None


# ------------------------------------------------------------------------------------------------ bars
def read_feed(nd: str | None, since: int):
    """NinjaTrader's le_feed 1m bars (NQ, else MNQ) after `since` - 1 h: the light read every run once the lane is warm. None if
    unreadable."""
    import pandas as pd
    if not nd:
        return None
    cols = ["time", "open", "high", "low", "close"]
    for r in ("NQ", "MNQ"):
        f = os.path.join(nd, "le_feed", f"{r}_1m.csv")
        if not os.path.exists(f):
            continue
        try:
            d = pd.read_csv(f, on_bad_lines="skip")
            d.columns = [str(c).strip().lower() for c in d.columns]
            if not all(c in d.columns for c in cols):
                return None
            for c in cols:
                d[c] = pd.to_numeric(d[c], errors="coerce")
            d = d.dropna(subset=cols)
            d = d[d["time"] >= int(since) - 3600][cols]
            d["time"] = d["time"].astype("int64")
            return d.drop_duplicates("time", keep="last").sort_values("time").reset_index(drop=True)
        except Exception:  # noqa: BLE001
            return None
    return None


def bars_for(S: dict, root: str, nd: str | None, now: int):
    """The light le_feed read when the paper copy is warm and the feed reaches back to its last bar; else the full read
    (engine/blitz_paper.read_bars: data/NQ_1m.csv tail + the PC archive + le_feed)."""
    from . import blitz_paper as BP
    last = int((((S.get("paper") or {}).get("eng") or {}).get("last_t")) or 0)
    if last:
        d = read_feed(nd, last)
        if d is not None and len(d) and int(d["time"].iloc[0]) <= last + 60:
            return d
    return BP.read_bars(root, now, nt=nd)


# ------------------------------------------------------------------------------------------------ guards
def paused(root: str = ROOT, now=None) -> str | None:
    try:
        from . import entry_pause as EP
        d = EP.load(_p(root, "data", EP.NAME))
        if d and float(now or time.time()) < float(d["until"]):
            return f"new entries paused by you until {d.get('label') or 'later'} (resume_entries lifts it)"
    except Exception:  # noqa: BLE001
        pass
    return None


def killed(root: str = ROOT) -> bool:
    return bool((_rj(_p(root, "data", "live_state.json")) or {}).get("kill")) or os.path.exists(_p(root, "data", KILL_NAME))


def flatten_press(root: str = ROOT) -> dict | None:
    """The newest phone FLATTEN press ({"t", "day"}) of data/of_lane_flatten.json / data/blitz_lane_flatten.json, else None."""
    best = None
    for n in FLATTEN_NAMES:
        d = _rj(_p(root, "data", n))
        if isinstance(d, dict) and d.get("day") and (best is None or int(d.get("t") or 0) > int(best.get("t") or 0)):
            best = {"t": int(d.get("t") or 0), "day": str(d["day"])}
    return best


def today_trades(S: dict, day: str) -> list:
    return [t for t in S.get("trades") or [] if t.get("day") == day]


def day_entries(S: dict, day: str) -> int:
    """Entries used today: trades that filled or are still live / unclear (a refused decision is no entry)."""
    return sum(1 for t in today_trades(S, day) if t.get("filled") or t.get("status") in OPEN + ("unknown",))


def day_usd(S: dict, day: str) -> float:
    return round(sum(float(t.get("pnl") or 0) for t in today_trades(S, day) if t.get("status") == "closed"), 2)


def size(risk_pts: float, cfg: dict) -> int:
    from . import blitz as BZ
    risk_pm = (float(risk_pts) + TICK) * PV + COMM
    return BZ._fixed_q(risk_pm, float(cfg.get("risk_usd") or 150.0), int(cfg.get("max_micros") or 10))


def entry_guards(S, cfg, ad, pend, now, est, kill, root, have_adapter=True) -> list:
    """Reasons not to route this BLITZ signal (pure reads)."""
    from . import cme_calendar as CAL
    why = []
    d = int(pend["dir"])
    e = _et(now)
    day = et_day(now)
    mod = e.hour * 60 + e.minute
    if not cfg.get("on"):
        why.append("lane is OFF")
    bad = sim_problem(cfg.get("account"))
    if bad:
        why.append(bad)
    if kill:
        why.append("kill switch on")
    pz = paused(root, now)
    if pz:
        why.append(pz)
    fp = flatten_press(root)
    if fp and fp["day"] == day:
        why.append("flattened by you today (phone FLATTEN): no new practice entry until the next trading day")
    if e.weekday() >= 5 or CAL.full_closure(day):
        why.append("no CME session today")
    cut = CAL.entry_cut(day, FLAT_MOD)
    if mod >= cut:
        why.append(f"after the entry cut {cut // 60:02d}:{cut % 60:02d} ET")
    late = now - (int(pend["t"]) + 60)
    if late > MAX_LATE_S:
        why.append(f"signal bar closed {late:.0f} s ago (max {MAX_LATE_S} s): not chased")
    if any(t["status"] in OPEN for t in S["trades"]):
        why.append("the lane already has an open trade")
    cap = int(cfg.get("max_per_day") or 6)
    used = day_entries(S, day)
    if used >= cap:
        why.insert(0, f"day cap ({used} of {cap} entries today)")
    lim = float(cfg.get("max_day_loss_usd") or 1500.0)
    du = day_usd(S, day)
    if du <= -lim:
        why.append(f"day loss stop: ${du:,.0f} today (limit -${lim:,.0f})")
    if not have_adapter:
        bw = busy_words(cfg.get("account"), cfg.get("nt_folder"), root)
        if bw:
            why.append(f"{cfg.get('account')} is busy ({bw}): the practice lane waits")
    if ad is not None:
        if getattr(ad, "disabled", None):
            why.append(f"NinjaTrader adapter disabled: {ad.disabled}")
        try:
            from .of_lane import other_positions
            pos = other_positions(ad)
        except Exception as ex:  # noqa: BLE001
            pos = None
            why.append(f"NinjaTrader positions unreadable ({ex.__class__.__name__}): the hedge check fails closed")
        if pos is not None:
            acct = str(cfg["account"]).lower()
            mine = [p for p in pos if p["account"].lower() == acct and p["sym"] in ("NQ", "MNQ")]
            if mine:
                why.append(f"{cfg['account']} already holds {'LONG' if mine[0]['dir'] == 1 else 'SHORT'} {mine[0]['qty']} "
                           f"{mine[0]['instrument']}: one position per account")
            opp = [p for p in pos if p["account"].lower() != acct and p["sym"] in ("NQ", "MNQ") and p["dir"] == -d]
            if opp:
                why.append(f"hedging: another account holds {'LONG' if -d == 1 else 'SHORT'} NQ (never opposite your own accounts)")
    risk = (est - float(pend["stop"])) * d
    if risk <= 0:
        why.append("price is already through the stop")
    return why


# ------------------------------------------------------------------------------------------------ one run
def _paper_row(S, entry_t) -> dict | None:
    return next((r for r in reversed((S.get("paper") or {}).get("ledger") or []) if int(r.get("entry_t") or 0) == int(entry_t)), None)


def _sync(S, ad, now, last_px):
    """Open lane trades vs the adapter: the real fill, and once the bracket is gone, the exit (the stop / target fill, else the last
    price for a lane / flat-time / kill close, marked est) and $ after costs."""
    live = {int(lg["entry_t"]): lg for lg in ad.legs}
    for tr in S["trades"]:
        if tr["status"] not in OPEN:
            continue
        lg = live.get(int(tr["entry_t"]))
        if lg is not None:
            tr["status"] = "open"
            for k in ("entry_id", "stop_id", "target_id", "instrument"):
                tr[k] = lg.get(k)
            if lg.get("filled"):
                tr["filled"], tr["fill_px"] = int(lg["filled"]), lg.get("fill_px")
            continue
        if tr["status"] == "sending" and not tr.get("entry_id"):
            tr.update(status="unknown", why="restart while sending: the adapter holds no such order (not resent)")
            _note(S, now, "a send was interrupted by a restart; NinjaTrader shows no order of it: NOT resent")
            continue
        h = next((x for x in reversed(list(ad.history)) if int(x.get("entry_t") or 0) == int(tr["entry_t"])), None)
        if h is not None and h.get("filled"):
            tr["filled"], tr["fill_px"] = int(h["filled"]), h.get("fill_px")
        if not tr.get("filled"):
            ent = ad.read_order(tr["entry_id"]) if tr.get("entry_id") else None
            if ent and ent.get("filled"):
                tr["filled"], tr["fill_px"] = int(ent["filled"]), ent.get("avg")
        if not tr.get("filled"):
            tr.update(status="closed", why=(h or {}).get("closed") or "entry never filled", pnl=None, exit_t=int(now))
            continue
        ex, why, est = None, (h or {}).get("closed") or "closed", False
        for k, nm in (("stop_id", "stop"), ("target_id", "target")):
            o = ad.read_order(tr[k]) if tr.get(k) else None
            if o and o["state"] == "FILLED" and o.get("avg"):
                ex, why = float(o["avg"]), nm
        if ex is None:
            ex, est = (float(last_px) if last_px is not None else float(tr["fill_px"])), True
        q = int(tr["filled"])
        fill = float(tr["fill_px"])
        pnl = round((ex - fill) * tr["d"] * q * PV - COMM * q, 2)
        risk_pm = (abs(fill - float(tr["stop"])) + TICK) * PV + COMM
        tr.update(status="closed", exit_px=round(ex, 2), exit_est=est, why=why, pnl=pnl, exit_t=int(now),
                  R=round(pnl / max(1e-9, q * risk_pm), 3))
        _note(S, now, f"closed {tr['id']} ({why}{', price est.' if est else ''}): {'+' if pnl >= 0 else '-'}${abs(pnl):,.0f}")


def _score(S):
    """Each Sim trade vs its paper (model / backtest) twin: slip_in = ticks the real entry was worse than the model's fill; slip_out =
    the same for a measured exit (a stop / target fill; an estimated close price is never scored). + = worse."""
    for tr in S["trades"]:
        if not tr.get("filled") or tr.get("fill_px") is None:
            continue
        pr = _paper_row(S, tr["entry_t"])
        if pr is None:
            continue
        d = int(tr["d"])
        tr["p_entry"] = pr.get("entry")
        tr["slip_in"] = round((float(tr["fill_px"]) - float(pr["entry"])) * d / TICK, 1)
        if pr.get("exit_kind") not in (None, "OPEN"):
            tr.update(p_exit=pr.get("exit"), p_kind=pr.get("exit_kind"), p_r=pr.get("r"))
            if tr.get("status") == "closed" and tr.get("exit_px") is not None and not tr.get("exit_est"):
                tr["slip_out"] = round((float(pr["exit"]) - float(tr["exit_px"])) * d / TICK, 1)


def broker_realized(nd, account, now):
    """NinjaTrader's own realized $ today for `account` (le_feed/accounts.csv): (row time, $) from a fresh row, else None."""
    try:
        from . import broker_balance as BB
        r = BB.read(nd, now=int(now))
        a = str(account or "").strip().lower()
        row = next((v for k, v in (r.get("rows") or {}).items() if str(k).strip().lower() == a), None)
        if row and row.get("fresh") and row.get("realized") is not None:
            return int(row["t"]), float(row["realized"])
    except Exception:  # noqa: BLE001
        pass
    return None


def _rz_before(S, account, nd, now):
    """The realized $ row to measure a new trade from: written after the lane's previous trade on this account closed."""
    got = broker_realized(nd, account, now)
    if got is None:
        return None
    prev = [int(t.get("exit_t") or 0) for t in S["trades"] if t.get("account") == account and t.get("filled")]
    if prev and got[0] < max(prev) + RZ_SETTLE_S:
        return None
    return [got[0], round(got[1], 2)]


def _broker_exits(S, nd, now):
    """Real exit prices for market closes (see RZ_*): record NinjaTrader's realized $ after each close, learn the commission a
    contract from the measured exits, then turn an estimated exit into the broker's (exit_src "broker"). Never raises."""
    try:
        trades = S["trades"]
        for i, tr in enumerate(trades):
            if (tr.get("status") != "closed" or not tr.get("filled") or tr.get("fill_px") is None or tr.get("exit_px") is None
                    or not tr.get("rz0") or tr.get("rz1") or tr.get("rz_skip")):
                continue
            ex_t = int(tr.get("exit_t") or now)
            if now - ex_t > RZ_WAIT_S:
                tr["rz_skip"] = "no fresh NinjaTrader row in time"
                continue
            got = broker_realized(nd, tr.get("account"), now)
            if got is None or got[0] < ex_t + RZ_SETTLE_S:
                continue
            nxt = [int(t.get("decided_t") or 0) for t in trades[i + 1:] if t.get("account") == tr.get("account") and t.get("filled")]
            if nxt and got[0] >= min(nxt):
                tr["rz_skip"] = "the next trade started before NinjaTrader's row"
                continue
            tr["rz1"] = [got[0], round(got[1], 2)]
        cal = []
        for tr in trades:
            if tr.get("rz0") and tr.get("rz1") and not tr.get("exit_est") and tr.get("exit_src") != "broker":
                q = int(tr["filled"])
                gross = (float(tr["exit_px"]) - float(tr["fill_px"])) * int(tr["d"]) * q * PV
                c = (gross - (float(tr["rz1"][1]) - float(tr["rz0"][1]))) / q
                tr["rz_cpc"] = round(c, 2)
                if RZ_CPC_MIN <= c <= RZ_CPC_MAX:
                    cal.append(c)
        if not cal:
            return
        cal = sorted(cal[-10:])
        cpc = cal[len(cal) // 2]
        S["rz_cpc"] = round(cpc, 2)
        for tr in trades:
            if not (tr.get("exit_est") and tr.get("rz0") and tr.get("rz1")) or tr.get("rz_skip"):
                continue
            q, d, fill = int(tr["filled"]), int(tr["d"]), float(tr["fill_px"])
            gross = float(tr["rz1"][1]) - float(tr["rz0"][1]) + cpc * q
            ex = round(round((fill + gross / (d * q * PV)) / TICK) * TICK, 2)
            if abs(ex - float(tr["exit_px"])) > RZ_MAX_PTS:
                tr["rz_skip"] = f"broker exit {ex:,.2f} is {abs(ex - float(tr['exit_px'])):.1f} pts from the estimate: not used"
                continue
            pnl = round((ex - fill) * d * q * PV - COMM * q, 2)
            risk_pm = (abs(fill - float(tr["stop"])) + TICK) * PV + COMM
            tr.update(exit_est_px=tr["exit_px"], exit_px=ex, exit_est=False, exit_src="broker", pnl=pnl,
                      R=round(pnl / max(1e-9, q * risk_pm), 3))
            _note(S, now, f"{tr['id']}: real exit {ex:,.2f} from NinjaTrader's realized $ (was est. {tr['exit_est_px']:,.2f})")
    except Exception as e:  # noqa: BLE001
        S["rz_error"] = f"{e.__class__.__name__}: {str(e)[:80]}"


def _close_one(S, ad, tr, now, last_px, why):
    r = ad.flatten({"reason": why, "entry_t": tr["entry_t"]})
    _note(S, now, f"{tr['id']}: {why} -> closed at market ({'confirmed' if r.get('ok') else r.get('error')})")
    _sync(S, ad, now, last_px)


def _manage(S, ad, now, last_px):
    """Follow the model: move the broker stop when the model trails it; close the Sim trade once the model's trade is over (or the model
    never took it: the open gapped past the stop)."""
    eng = (S.get("paper") or {}).get("eng") or {}
    pos = eng.get("pos")
    for tr in [t for t in S["trades"] if t["status"] == "open" and t.get("filled")]:
        d = int(tr["d"])
        pr = _paper_row(S, tr["entry_t"])
        if pos and int(pos.get("entry_t") or 0) == int(tr["entry_t"]):
            new, cur = float(pos["stp"]), float(tr.get("stop_now") or tr["stop"])
            if (new - cur) * d >= TICK:
                r = ad.send({"side": "modify", "stop": new, "entry_t": tr["entry_t"]})
                if r.get("ok"):
                    tr["stop_now"] = round(new, 2)
                    _note(S, now, f"{tr['id']}: stop trailed to {new:,.2f} (the model's trail)")
                else:
                    _note(S, now, f"{tr['id']}: stop move to {new:,.2f} not accepted ({r.get('error')})")
            continue
        if pr is not None and pr.get("exit_kind") not in (None, "OPEN"):
            _close_one(S, ad, tr, now, last_px, f"BLITZ {str(pr['exit_kind']).lower()} exit")
            continue
        last_t = int(eng.get("last_t") or 0)
        if pr is None and last_t >= int(tr["entry_t"]):
            tr["exclude"] = True
            _close_one(S, ad, tr, now, last_px, "the model took no trade (the open gapped past the stop)")


def tick(now: float | None = None, root: str = ROOT, nd: str | None = None, ad=None, clock=None, df1=None, wire=None) -> dict:
    """One lane run. Returns {"S", "routed": [...], "ad"}. While OFF and flat it touches nothing (no adapter, no lock). wire = a
    callable applied to an adapter this run creates (tests: the fake NinjaTrader's clock)."""
    now = float(now or time.time())
    cfg = load_cfg(root)
    S = load_state(root)
    day = et_day(now)
    S["day"] = day
    open_tr = [t for t in S["trades"] if t["status"] in OPEN]
    if not cfg["on"] and not open_tr and ad is None and not _nt_open(root):
        return {"off": True, "S": S, "routed": []}
    if nd is None:
        nd = cfg.get("nt_folder")
        if not nd:
            from .ninjatrader import default_folder
            nd = default_folder()
    held = next((t.get("account") for t in open_tr if t.get("account")), None) or _nt_open_account(root)
    acct = held or cfg.get("account")
    if sim_problem(acct):
        if ad is not None:
            ad.release_lock()
        return {"refused": sim_problem(acct), "S": S, "routed": [], "ad": None}
    if ad is not None and str(ad.account) != str(acct):
        ad.release_lock()
        ad = None
    if ad is None and (open_tr or _nt_open(root)):
        ad = make_adapter({**cfg, "account": acct}, root, nd, clock=clock)
        if wire:
            wire(ad)
    out = {"S": S, "routed": [], "ad": ad}
    kill = killed(root)
    if ad is not None:
        ad.tick()
    # the model: the lane's own copy of the BLITZ paper state, one step on the closed bars
    df = df1 if df1 is not None else bars_for(S, root, nd, int(now))
    last_px = float(df["close"].iloc[-1]) if df is not None and len(df) else None
    cold = not (((S.get("paper") or {}).get("eng") or {}).get("last_t"))
    if df is not None and len(df):
        from . import blitz_paper as BP
        S["paper"] = BP.step(S.get("paper"), df, int(now) - SETTLE_S, root)
    if ad is not None:
        _sync(S, ad, now, last_px)
        fp = flatten_press(root)
        if fp and fp["day"] == day and fp["t"] > int(S.get("flattened_t") or 0):
            S["flattened_t"] = fp["t"]
            for tr in [t for t in S["trades"] if t["status"] == "open"]:
                _close_one(S, ad, tr, now, last_px, "phone FLATTEN")
        if kill:                         # red team: every open trade once (was once a DAY: a 2nd kill the same day closed nothing)
            for tr in [t for t in S["trades"] if t["status"] == "open" and not t.get("kill_sent")]:
                S["killed_day"] = day
                tr["kill_sent"] = int(now)
                _close_one(S, ad, tr, now, last_px, "kill switch")
        _manage(S, ad, now, last_px)
    # a new BLITZ signal: the Engine's pending entry (signal at the last closed bar, the model fills at the next bar's open)
    pend = ((S.get("paper") or {}).get("eng") or {}).get("pend")
    fr = int((S.get("paper") or {}).get("first_run") or 0)
    if pend and not cold and int(pend["t"]) + 60 >= fr:          # never a warm-up signal (its model trade is not on the paper ledger)
        tid = f"B|{int(pend['t'])}"
        if not any(t["id"] == tid for t in S["trades"]):
            d = int(pend["dir"])
            close = float(pend.get("close") or last_px or 0.0)
            est = round(close + d * TICK, 2)
            stop = round(float(pend["stop"]), 2)
            risk = (est - stop) * d
            q = size(risk, cfg) if risk > 0 else 0
            tr = {"id": tid, "day": day, "d": d, "t_sig": int(pend["t"]), "entry_t": int(pend["t"]) + 60, "est": est, "stop": stop,
                  "stop_now": stop, "target": round(est + d * TGT_R * risk, 2) if risk > 0 else None, "qty": q,
                  "risk_usd": round(q * ((risk + TICK) * PV + COMM), 2) if q else None, "decided_t": int(now)}
            why = entry_guards(S, cfg, ad, pend, now, est, kill, root, have_adapter=ad is not None)
            made = False
            if not why and ad is None:
                made = True
                ad = make_adapter(cfg, root, nd, clock=clock)
                if wire:
                    wire(ad)
                out["ad"] = ad
                ad.tick()
                why = entry_guards(S, cfg, ad, pend, now, est, kill, root, have_adapter=True)
            if why:
                tr.update(status="refused", why="; ".join(why))
                S["trades"].append(tr)
                _note(S, now, f"not routed {tid}: {tr['why']}")
                if made and not ad.legs:     # red team: an adapter made for a refused signal (e.g. its lock was busy, so it is
                    ad.release_lock()        # disabled for good) is dropped: the next signal re-checks with a fresh one
                    ad = out["ad"] = None
            else:
                S["trades"].append(tr)
                _send(S, ad, tr, cfg, now, out, root)
                _sync(S, ad, now, last_px)
    # red team: flat with nothing of ours working = give the Sim account back (its NinjaTrader lock), so ATLAS's Sim week / a Sim
    # check / the OF lane are not locked out until 16:10 after one practice trade; the next signal re-checks busy and makes a new one
    if (ad is not None and not ad.legs and not getattr(ad, "watch", None) and not any(t["status"] in OPEN for t in S["trades"])
            and not _nt_open(root)):
        ad.release_lock()
        out["ad"] = None
    _broker_exits(S, nd, now)
    _score(S)
    S["t"] = int(now)
    S["line"] = line(S, cfg)
    try:
        from . import blitz_grad as G
        g = G.evaluate(S["trades"], cfg, G.load(root), now, model=(S.get("paper") or {}).get("ledger"))
        G.save(root, g)
        S["grad_line"] = g["line"]
    except Exception as e:  # noqa: BLE001
        S["grad_line"] = f"graduation tracker error ({e.__class__.__name__})"
    save_state(S, root)
    return out


def _send(S, ad, tr, cfg, now, out, root):
    """One bracket through the adapter (write-ahead: the trade is saved 'sending' before the order file goes out)."""
    d = tr["d"]
    tr["status"] = "sending"
    tr["account"] = str(ad.account)
    try:                                   # wave-blitz-rt: a measurement must never stop or delay the order
        rz0 = _rz_before(S, tr["account"], getattr(ad, "folder", None), now)     # NinjaTrader's realized $ before it (real exit later)
    except Exception:  # noqa: BLE001
        rz0 = None
    if rz0:
        tr["rz0"] = rz0
    save_state(S, root)
    act = {"side": "buy" if d == 1 else "sell", "qty": tr["qty"], "stop": tr["stop"], "target": tr["target"], "entry": tr["est"],
           "sym": "NQ", "entry_t": tr["entry_t"], "who": "BLITZ practice"}
    res = ad.send(act)
    tr["send"] = {"ok": bool(res.get("ok")), "error": res.get("error")}
    if not any(int(lg["entry_t"]) == tr["entry_t"] for lg in ad.legs) and not any(
            int(h.get("entry_t") or 0) == tr["entry_t"] for h in ad.history):
        tr.update(status="refused", why="adapter: " + str(res.get("error") or "not placed"))
        _note(S, now, f"adapter refused {tr['id']}: {res.get('error')}")
        return
    tr["status"] = "open"
    _note(S, now, f"routed {tr['id']}: {'BUY' if d == 1 else 'SELL'} {tr['qty']} MNQ market, stop {tr['stop']}, ({cfg['account']})")
    out["routed"].append(tr)


# ------------------------------------------------------------------------------------------------ words
def line(S: dict, cfg: dict | None = None) -> str:
    cfg = cfg or {}
    day = S.get("day")
    tr = today_trades(S, day)
    done = [t for t in tr if t["status"] == "closed" and t.get("filled") and t.get("pnl") is not None]
    opn = [t for t in tr if t["status"] in OPEN]
    ref = [t for t in tr if t["status"] == "refused"]
    usd = sum(float(t["pnl"]) for t in done)
    s = (f"BLITZ practice ({cfg.get('account') or DEFAULT_CFG['account']}, {'ON' if cfg.get('on') else 'OFF'}): {len(done)} closed today "
         f"{'+' if usd >= 0 else '-'}${abs(usd):,.0f}")
    if opn:
        s += f", 1 open ({'LONG' if opn[0]['d'] == 1 else 'SHORT'} {opn[0].get('qty')} MNQ)"
    if ref:
        s += f", {len(ref)} not routed (last: {str(ref[-1].get('why'))[:80]})"
    return s


def lane_tiny(root: str = ROOT, now: float | None = None) -> dict | None:
    """The status post's "bzl" ext block (stdlib JSON reads, <= ~300 bytes): {"on", "account" (a Sim name only), "day", "n" (closed
    today), "usd" (Sim $ today), "o" (open), "sk" (not routed today), graduation: "f" (forward trades), "need", "pf", "net", "dd",
    "slip", "g" (collecting / graduated / shelved), and once graduated "card", "pm", "ga", "gs", "since"}. None when never set up."""
    import re
    try:
        cfg = _rj(_p(root, "data", CFG_NAME))
        S = _rj(_p(root, "data", STATE_NAME))
        if not isinstance(cfg, dict) and not isinstance(S, dict):
            return None
        cfg, S = cfg if isinstance(cfg, dict) else {}, S if isinstance(S, dict) else {}
        day = et_day(now or time.time())
        acct = str(cfg.get("account") or DEFAULT_CFG["account"]).strip()
        tr = [t for t in S.get("trades") or [] if isinstance(t, dict) and t.get("day") == day]
        done = [t for t in tr if t.get("status") == "closed" and t.get("filled") and t.get("pnl") is not None]
        out = {"on": cfg.get("on") is True, "account": acct if re.match(r"^(Sim|Playback)\d+$", acct) else "not Sim", "day": day,
               "n": len(done), "usd": round(sum(float(t["pnl"]) for t in done)), "o": sum(1 for t in tr if t.get("status") in OPEN),
               "sk": sum(1 for t in tr if t.get("status") == "refused")}
        # night-blitz2 2026-12-07: tell "0 trades" (the rule sat out) from "blocked" (the lane is silent or refusing). pr = today's day
        # filter ratio (yesterday's range / its 14-day mean; the rule trades only >= 0.8), m = the model's (paper twin's) trades today,
        # age = minutes since the lane last ran (None = never). 0 trades with pr < 0.8 is the rule working; m > n + o + sk = a miss.
        pap = S.get("paper") if isinstance(S.get("paper"), dict) else {}
        eng = pap.get("eng") if isinstance(pap.get("eng"), dict) else {}
        if eng.get("date") == day and isinstance(eng.get("prng"), (int, float)):
            out["pr"] = round(float(eng["prng"]), 2)
        out["m"] = sum(1 for r in pap.get("ledger") or [] if isinstance(r, dict) and r.get("day") == day)
        if isinstance(S.get("t"), (int, float)) and S["t"] > 0:
            out["age"] = max(0, int(((now or time.time()) - float(S["t"])) // 60))
        g = _rj(_p(root, "data", "blitz_grad.json"))
        if isinstance(g, dict):
            from . import blitz_grad as _G
            gt = _G.tiny(g) or {}
            out.update({"f": gt.get("n"), **{k: gt.get(k) for k in ("need", "pf", "net", "dd", "slip", "g")}})
            if gt.get("bt") == 0:
                out["bt"] = 0
            if gt.get("g") == "graduated":
                out.update({"card": gt.get("card"), "pm": (g.get("stats") or {}).get("per_month"), "since": g.get("since"),
                            # wave-blitz-rt: public post (bzl + ck.bzg): never an account id / email typed into grad_account
                            "ga": _G.public_text(cfg.get("grad_account"), DEFAULT_CFG["grad_account"]),
                            "gs": _G.public_text(cfg.get("grad_size"), DEFAULT_CFG["grad_size"])})
        return out
    except Exception:  # noqa: BLE001
        return None


def status_text(root: str = ROOT) -> str:
    cfg = load_cfg(root)
    S = load_state(root)
    bad = sim_problem(cfg["account"])
    lines = [f"BLITZ practice lane: {'ON' if cfg['on'] else 'OFF'} | account {cfg['account']}"
             + (" (simulation)" if not bad else " (REFUSED: not a simulation account)"),
             f"${float(cfg['risk_usd']):,.0f} risk a trade, max {cfg['max_micros']} micros, {cfg['max_per_day']} entries a day, "
             f"day loss stop -${float(cfg['max_day_loss_usd']):,.0f}, flat by 15:55 ET."]
    if S.get("day"):
        lines.append(line(S, cfg))
    from . import blitz_grad as G
    g = G.load(root) or G.evaluate(S.get("trades") or [], cfg, None)
    lines.append(g.get("line") or "")
    for n in (S.get("log") or [])[-3:]:
        lines.append(f"  {_et(n['t']):%m-%d %H:%M} {n['text']}")
    return "\n".join(lines)


def tg_text(arg: str, root: str = ROOT, now=None) -> str:
    """Telegram /blitzlane on|off|status (engine/tg_cmd, the owner's private chat only). Simulation accounts only, always: it takes no
    account name (the file's account, Sim101 by default). Plain words + emojis."""
    now = now or time.time()
    if arg == "on":
        ok, msg = set_switch(True, root=root)
        if not ok:
            return "⛔ " + msg.replace("NOT switched on: ", "Not switched on: ") + " Real accounts are never used."
        c = load_cfg(root)
        bw = busy_words(c["account"], c.get("nt_folder"), root)
        out = [f"✅ BLITZ practice is ON - {c['account']} (no real money, real NinjaTrader fills).",
               f"⚡ It trades BLITZ's own signals (11:00-15:30 ET checks): ${float(c['risk_usd']):,.0f} risk a trade, max "
               f"{c['max_per_day']} a day, flat by 15:55 ET.", "⏰ Starts by itself at 9:25 AM ET on weekdays."]
        if bw:
            out.append(f"ℹ️ {c['account']} is busy now ({bw}): BLITZ waits until it is free.")
        from . import blitz_grad as G
        g = G.load(root) or G.evaluate(load_state(root).get("trades") or [], c, None, now)
        out += [f"🎓 {g.get('line')}", "🛑 To stop: /blitzlane off"]
        return "\n".join(out)
    if arg == "off":
        set_switch(False, root=root)
        return ("⏸️ BLITZ practice is OFF. No new practice trades. An open one keeps its stop and still closes by 15:55 ET.\n"
                "▶️ To start again: /blitzlane on")
    c = load_cfg(root)
    S = load_state(root)
    bad = sim_problem(c["account"])
    head = (f"🟢 BLITZ practice: ON - {c['account']} (no real money)" if c["on"] and not bad else
            f"⛔ BLITZ practice: account {c['account']} is not a practice account - it will not trade" if bad else
            f"⚪ BLITZ practice: OFF ({c['account']})")
    day = et_day(now)
    tr = today_trades(S, day)
    done = [t for t in tr if t["status"] == "closed" and t.get("filled") and t.get("pnl") is not None]
    usd = sum(float(t["pnl"]) for t in done)
    today = (f"{len(done)} trade{'s' if len(done) != 1 else ''}, {'+' if usd >= 0 else '-'}${abs(usd):,.0f} (practice)" if done
             else "no trade yet")
    if any(t["status"] in OPEN for t in tr):
        today += ", 1 open"
    from . import blitz_grad as G
    g = G.load(root) or G.evaluate(S.get("trades") or [], c, None, now)
    return "\n".join([head, f"📅 Today: {today}", f"🎓 {g.get('line')}",
                      "🛑 To stop: /blitzlane off" if c["on"] else "▶️ To start: /blitzlane on"])


# ------------------------------------------------------------------------------------------------ the runner
def _flat(root, ad) -> bool:
    S = load_state(root)
    return not (ad is not None and ad.legs) and not any(t["status"] in OPEN for t in S["trades"])


def loop_should_stop(root: str = ROOT, ad=None, now=None) -> str | None:
    if not _flat(root, ad):
        return None
    e = _et(now or time.time())
    if e.weekday() >= 5:
        return "weekend"
    if e.hour * 60 + e.minute > 16 * 60 + 10:
        return "after 16:10 ET"
    if os.path.exists(_p(root, "data", STOP_NAME)):
        return "stop flag (16:15)"
    if not load_cfg(root)["on"]:
        return "switched OFF"
    if killed(root):
        return "kill switch"
    return None


def heartbeat(root: str = ROOT, now=None, started=None):
    try:
        _wj(_p(root, "data", RUN_NAME), {"pid": os.getpid(), "t": int(now or time.time()), "started": int(started or now or time.time())})
    except Exception:  # noqa: BLE001
        pass


def run_lock(root: str = ROOT):
    """ONE BLITZ lane runner per repo (an OS lock held for the runner's life, freed by the OS on a crash). None = another holds it."""
    d = _p(root, "data")
    os.makedirs(d, exist_ok=True)
    fh = open(os.path.join(d, RUN_LOCK_NAME), "a+")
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


def loop(root: str = ROOT, every: float = LOOP_S, clock=time.time, sleep=time.sleep, tick_fn=None, max_runs=None):
    """The runner (started detached by engine/ops_checks.blitz_lane_kick): one run every 5 s, a heartbeat in data/blitz_lane_run.json,
    exits only while flat (16:10 / the 16:15 flag / OFF / kill / weekend)."""
    lk = run_lock(root)
    if lk is None:
        return "already running"
    ad = None
    t0 = clock()
    n = 0
    try:
        while True:
            now = clock()
            heartbeat(root, now, t0)
            try:
                r = (tick_fn or tick)(now=now, root=root, ad=ad)
                ad = r["ad"] if "ad" in r else ad          # red team: None = the run gave the adapter (and its lock) back
                for tr in r.get("routed") or []:
                    print(_et(now).strftime("%H:%M:%S"), "routed", tr["id"], flush=True)
            except Exception as e:  # noqa: BLE001
                print("blitz_lane tick error:", e.__class__.__name__, str(e)[:200], flush=True)
            why = loop_should_stop(root, ad, now)
            n += 1
            if why or (max_runs and n >= max_runs):
                return why
            sleep(every)
    finally:
        if ad is not None:
            ad.release_lock()
        for nm in (RUN_NAME, STOP_NAME):
            try:
                os.remove(_p(root, "data", nm))
            except OSError:
                pass
        lk.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="engine.blitz_lane", description="BLITZ practice lane on a NinjaTrader SIMULATION account (OFF by default)")
    ap.add_argument("cmd", nargs="?", choices=("tick", "loop", "status"), default="status")
    ap.add_argument("--sim", choices=("on", "off", "status"))
    ap.add_argument("--account")
    a = ap.parse_args(argv)
    if a.sim in ("on", "off"):
        ok, msg = set_switch(a.sim == "on", a.account)
        print(msg)
        return 0 if ok else 1
    if a.sim == "status" or a.cmd == "status":
        print(status_text())
        return 0
    if a.cmd == "tick":
        r = tick()
        print(r.get("refused") or ("OFF: nothing to do" if r.get("off") else r["S"].get("line")))
        return 0
    if hasattr(os, "nice"):
        try:
            os.nice(5)
        except OSError:
            pass
    loop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
