"""The Order Flow LANE: of_paper's lane A decisions routed to a NinjaTrader SIMULATION account (night-of-lane 2026-11-27).

OFF by default. Built so "next week on Sim102" is one switch (its OWN simulation account, red team 2026-11-27: never fights
atlas_exec's Sim101 week or START's Sim101 test for the account lock; Sim102 must exist in NinjaTrader); an eval / funded account is NOT possible from this file: any
account that is not a NinjaTrader simulation account (Sim101, SimNNN, PlaybackNNN) is refused, whatever the switch says. A
future owner switch + phrase for a real account is deliberately not built (owner's yes + the forward gate first).

Decisions: the SAME code as the paper bot. Each run feeds the live tick file (Documents\\NinjaTrader 8\\le_ticks\\NQ_<day>.csv)
through engine.of_paper (read_live -> summary_of -> step), into the lane's own copy of the paper state
(data/of_lane_state.json "paper"; of_paper's own data/of_paper.json is never touched). Every lane A row of_paper marks
"taken" is a routing candidate; nothing else ever is. No second implementation of the rule.

Guards, in order (any one = not routed, logged in plain words; the paper row is unchanged):
  switch        data/of_lane.json {"on": true}; absent / unreadable = OFF
  sim only      the account must be a NinjaTrader simulation account (engine.ninjatrader.is_sim); the adapter config never
                carries the arming keys or the live phrase, so its own live gate refuses a real account a second time
  kill          data/live_state.json "kill" (the owner's kill) or data/of_lane_kill: no new entry, an open trade is flattened
  calendar      CME full closure, weekend, and the half-day cut (engine.cme_calendar.entry_cut: 15 min before an early close)
  late          the decision is acted on only within MAX_LATE_S of the signal bar's close (a stale signal is never chased)
  news          no entry within news_min (2) minutes of a Tier-1 release (engine.guards.news_hit)
  one position  the lane's own open trade, or ANY position NinjaTrader shows on the account's NQ instruments
  day cap       max_per_day entries a trading day (data/of_lane.json, default 1 = the tested book: the FIRST absorbed signal of
                the day; night-of-daycap 2026-11-27, later trades lost after the Monday fix). Counted from today's lane trade log
                (+ the adapter's saved history), never from memory, so a runner restart cannot reset it. Exits are never capped.
  hedge         another account (any account in NinjaTrader's outgoing folder) holds the opposite NQ side (engine.firms)
  size          engine.sizing.second_qty at a fixed $ risk (risk_usd, default $200; 1 micro's stop-out above it = skip)
  firm rules    engine.firms.check with the plan the lane is held to (default the MFFU Builder 50K eval): the soft daily
                loss (DLL), the EOD trailing max-loss floor, contracts, flat time; the lane's own closed trades are its book
Entry = E5 (night-of-exec 2026-11-27: market at the real delay gives away ~18 ticks; a limit at the level keeps lane A): price
already at / beyond the swept level -> market; else a resting LIMIT at the level for 300 s (the adapter's opt-in entry_limit),
cancelled when the stop trades first (no trade), else at 300 s a market entry (guards checked again, never chased past the stop).
Exits: the adapter's OCO bracket (stop 1 tick beyond the signal bar = the paper stop, target 2R from the ACTUAL fill), its
flat-time close (15:55 ET, or 5 min before a CME early close), a kill flatten. One position at a time.

Files: data/of_lane.json (switch), data/of_lane_state.json (lane book), data/ninjatrader_state_oflane.json (the adapter's
write-ahead state: an open bracket survives a restart; engine.fill_audit reads every ninjatrader_state_*.json as a lane),
logs/ninjatrader_oif_oflane.log (every order line; engine.datapipe.day_fills reads it as lane "oflane" into the unified fill
log). All gitignored.

    python -X utf8 -m engine.of_lane --sim on|off|status     the switch (plain words)
    python -X utf8 -m engine.of_lane tick                     one run (nothing happens while OFF and flat)
    python -X utf8 -m engine.of_lane loop                     every 15 s until 16:10 ET (the PC: a detached child)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np

from . import of_paper as OP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
CFG_NAME, STATE_NAME, NT_STATE_NAME, KILL_NAME = "of_lane.json", "of_lane_state.json", "ninjatrader_state_oflane.json", "of_lane_kill"
FLATTEN_NAME = "of_lane_flatten.json"   # day-oflane-kill: the phone FLATTEN (engine/live.Bot.flatten_now) asks the lane to close today
AUDIT_NAME = "ninjatrader_oif_oflane.log"           # engine.datapipe._lane_of -> lane "oflane"
LANE = "oflane"
ACCOUNT_HOWTO = "Accounts tab > Add Sim account"
RUN_NAME, STOP_NAME = "of_lane_run.json", "of_lane_stop"   # the loop's heartbeat / the 16:15 stop flag (engine/ops_checks.of_lane_kick)
FALLBACK = "Sim101"
DEFAULT_CFG = {"on": False, "account": "Sim102", "auto_account": True, "risk_usd": 200.0, "max_micros": 10, "plan": "mffu_builder_50k",
               "stage": "eval", "news_min": 2, "max_per_day": 1, "hd_on": False, "hd_risk_usd": 410.0}
# w1211 of-live: the lane ALSO practises POSEIDON's eval rules on the same Sim account (engine/of_hc.py = engine/of_candidates,
# FROZEN, bar-for-bar parity tests/test_of_hc.py): HC (first-hour CVD continuation, 10:30 entry) first, DF (delta flip after a
# sweep) second, ONE of them a day, market at the bar open, stop 1 tick beyond the rule's structure, 2R, flat 15:55. Its own day
# count (lane A's max_per_day / first-signal rank are lane A's tested book and never see these rows). hd_risk_usd $410 = 1 micro
# fits every HC stop (<= 200 pts); hd_on false = lane A only. Same switch, same Sim account, same guards (one position, news,
# kill, pause, hedge, firm rules). Closes carry "rule" so the lane A graduation counts only lane A (engine/of_grad).
# hd_on is False by default (every existing switch file = lane A only, byte for byte); the one-time w1211 switch-on
# (engine/ops_checks.of_lane_seed) writes hd_on true; `--hd on|off` sets it.
HD_LATE_S = 60              # an HC / DF decision acted on only within 60 s of the signal bar's close (the rule enters at the open)
E5_WAIT_S = 300             # E5 entry (research/writeups/ofexec-2026-11-27.md, engine/of_paper._fill_e5 on night-of-paperv2):
E5_RR = 2.0                 # a resting limit AT the swept level for 300 s, cancelled if the stop trades first, else market; 2R from the fill
MAX_LATE_S = 120            # act on a decision only within 2 min of the signal bar's close
STEP_EVERY = 20             # s between two paper steps inside a 5m bar (a new bar close always steps)
FLAT_MOD = 955
SESSION_FROM = 9 * 60 + 45  # of_paper lane A: 09:45-15:00 bar opens
PV, COMM = 2.0, 1.90        # MNQ $ a point, the live commission a micro round trip (engine.sizing.LIVE_COMM)
MAX_ROWS = 400


def _p(root, *a):
    return os.path.join(root, *a)


def _rj(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _wj(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, default=float)
    from . import fsutil
    fsutil.replace(tmp, p)


def _et(t) -> dt.datetime:
    return dt.datetime.fromtimestamp(int(t), ET)


# ------------------------------------------------------------------------------------------------ the switch
def load_cfg(root: str = ROOT) -> dict:
    c = _rj(_p(root, "data", CFG_NAME))
    out = dict(DEFAULT_CFG)
    if isinstance(c, dict):
        out.update({k: v for k, v in c.items() if k in DEFAULT_CFG or k in ("set_at", "nt_folder", "account_note")})
    else:
        out["on"] = False                       # absent / unreadable = OFF
    out["on"] = out.get("on") is True
    return out


def sim_problem(account) -> str | None:
    """None when the account is a NinjaTrader simulation account, else why it is refused (no switch can change that here)."""
    from .ninjatrader import is_sim
    a = str(account or "").strip()
    if not a:
        return "no account named"
    if not is_sim(a):
        return (f"account '{a}' is not a NinjaTrader simulation account (Sim101 / SimNNN / PlaybackNNN): the order-flow lane "
                "trades simulation only until the forward test passes and the owner says yes")
    return None


def account_seen(account, folder: str | None = None, now=None) -> bool | None:
    """True = NinjaTrader lists the account (a fresh le_feed\\accounts.csv row, or a position file of it in outgoing\\);
    False = accounts.csv is fresh and the account is not in it (it does not exist / is not connected); None = cannot tell."""
    a = str(account or "").strip().lower()
    try:
        from . import broker_balance as BB
        from .ninjatrader import default_folder
        folder = folder or default_folder()
        r = BB.read(folder, now=now)
        if r.get("ok"):
            return any(n.lower() == a for n in (r.get("rows") or {}))
        out = os.path.join(folder, "outgoing")
        if os.path.isdir(out) and any(n.lower().endswith(f"_{a}_position.txt") for n in os.listdir(out)):
            return True
    except Exception:  # noqa: BLE001
        pass
    return None


def account_words(account, folder: str | None = None, now=None) -> str | None:
    """Plain words when the lane's account is missing / unverified in NinjaTrader, else None."""
    seen = account_seen(account, folder, now)
    if seen is False:
        return f"{account} must exist in NinjaTrader ({ACCOUNT_HOWTO}): NinjaTrader does not list it now"
    if seen is None:
        return f"could not check that {account} exists (no fresh le_feed accounts list): {account} must exist in NinjaTrader ({ACCOUNT_HOWTO})"
    return None


def sim101_holders(folder: str | None = None) -> list:
    """Who else uses Sim101 now (then the lane never falls back to it): ATLAS's Sim101 week (engine/atlas_exec), an ATLAS / Rapid /
    combo lane configured on Sim101, or a running process holding NinjaTrader's Sim101 account lock (START's Sim test, a bot)."""
    out = []
    try:
        from . import atlas_exec as AX
        if AX.is_on():
            out.append("ATLAS's Sim101 week is on")
        out += [f"{w} trades {n}" for w, n in AX.lanes() if str(n or "").strip().lower() == FALLBACK.lower()]
    except Exception as e:  # noqa: BLE001
        out.append(f"the ATLAS lanes are unreadable ({e.__class__.__name__})")
    bl = _rj(_p(ROOT, "data", "blitz_lane.json")) or {}        # day-blitz-sim: BLITZ's Sim practice lane (engine/blitz_lane.py)
    if isinstance(bl, dict) and bl.get("on") is True and str(bl.get("account") or "Sim101").strip().lower() == FALLBACK.lower():
        out.append(f"the BLITZ practice lane trades {FALLBACK}")
    try:
        from .ninjatrader import LOCK_DIR, default_folder
        lp = os.path.join(folder or default_folder(), LOCK_DIR, f"{FALLBACK}.lock")
        if os.path.exists(lp):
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
                out.append("another bot process holds the Sim101 account lock")
            finally:
                fh.close()
    except Exception:  # noqa: BLE001
        pass
    return out


def pick_account(folder: str | None = None, now=None) -> tuple[str, str | None]:
    """(account, plain words or None). Sim102 when NinjaTrader lists it; when NinjaTrader's fresh account list has NO Sim102 and
    nothing else uses Sim101: Sim101 (said so), so the owner need not create an account first; else Sim102 + the how-to."""
    seen = account_seen("Sim102", folder, now)
    if seen is True:
        return "Sim102", None
    if seen is False:
        busy = sim101_holders(folder)
        if not busy:
            return FALLBACK, (f"Sim102 is not in NinjaTrader, so the lane uses {FALLBACK} (nothing else uses it now). Its own account "
                              f"later: NinjaTrader {ACCOUNT_HOWTO} > Sim102")
        return "Sim102", f"Sim102 must exist in NinjaTrader ({ACCOUNT_HOWTO}); {FALLBACK} is busy ({'; '.join(busy)})"
    return "Sim102", account_words("Sim102", folder, now)


def refresh_account(root: str = ROOT, now=None) -> dict:
    """Re-pick the automatic account (once a day before the runner starts) while the lane holds no trade. Returns the cfg."""
    c = load_cfg(root)
    if not c.get("auto_account") or not c.get("on"):
        return c
    S = load_state(root)
    if any(t["status"] in ("sending", "open", "fallback") for t in S["trades"]) or _nt_open(root):
        return c
    acct, note = pick_account(c.get("nt_folder"), now)
    if acct != c["account"] or note != c.get("account_note"):
        c.update(account=acct, account_note=note)
        _wj(_p(root, "data", CFG_NAME), {k: c[k] for k in list(DEFAULT_CFG) + ["set_at", "nt_folder", "account_note"] if k in c})
    return c


def set_switch(on: bool, account: str | None = None, root: str = ROOT) -> tuple[bool, str]:
    c = load_cfg(root)
    note = None
    if account:
        c["account"] = str(account).strip()
        c["auto_account"] = False
    elif on and c.get("auto_account", True):
        c["account"], note = pick_account(c.get("nt_folder"))
    c["account_note"] = note
    if on:
        bad = sim_problem(c["account"])
        if bad:
            return False, "NOT switched on: " + bad + "."
    c["on"] = bool(on)
    c["set_at"] = _et(time.time()).strftime("%Y-%m-%d %H:%M ET")
    _wj(_p(root, "data", CFG_NAME), {k: c[k] for k in list(DEFAULT_CFG) + ["set_at", "nt_folder", "account_note"] if k in c})
    if on:
        aw = note or account_words(c["account"], c.get("nt_folder"))
        return True, (f"Order-flow lane ON for {c['account']} (simulation money)." + (f" Note: {aw}." if aw else "") + f" It trades the paper bot's absorbed level fades, "
                      f"${c['risk_usd']:,.0f} risk a trade, max {c['max_micros']} micros, one trade at a time, flat by 15:55 ET.")
    return True, "Order-flow lane OFF: no new trades. An open simulation trade keeps its stop and target and the 15:55 close."


def set_hd(on: bool, root: str = ROOT) -> str:
    """w1211: POSEIDON's HC / DF practice rows on the lane's Sim account on / off (the lane's own switch is unchanged)."""
    c = _rj(_p(root, "data", CFG_NAME))
    c = c if isinstance(c, dict) else {}
    c["hd_on"] = bool(on)
    _wj(_p(root, "data", CFG_NAME), c)
    return (f"HC / DF practice {'ON' if on else 'OFF'} on the order-flow lane's Sim account"
            + ("" if load_cfg(root)["on"] else " (the lane itself is OFF: python -X utf8 -m engine.of_lane --sim on)") + ".")


# ------------------------------------------------------------------------------------------------ the book
def new_state(day=None) -> dict:
    return {"v": 1, "lane": LANE, "day": day, "paper": OP.new_state(day), "last_step": 0, "trades": [], "closes": [],
            "log": [], "killed_day": None}


def load_state(root: str = ROOT) -> dict:
    s = _rj(_p(root, "data", STATE_NAME))
    return s if isinstance(s, dict) and isinstance(s.get("trades"), list) else new_state()


def save_state(S: dict, root: str = ROOT):
    S["trades"] = S["trades"][-MAX_ROWS:]
    S["closes"] = S["closes"][-MAX_ROWS:]
    S["log"] = S["log"][-MAX_ROWS:]
    _wj(_p(root, "data", STATE_NAME), S)


def _note(S, now, text, **kw):
    S["log"].append({"t": int(now), "text": text, **kw})


def make_adapter(cfg: dict, root: str = ROOT, nd: str | None = None, clock=None):
    """The existing NinjaTrader adapter on the lane's (simulation) account, its own state + audit files. Never armed."""
    from .ninjatrader import NinjaTraderAdapter
    acfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_account": cfg["account"], "nt_contract": "micro",
            "params": {"max_micros": int(cfg.get("max_micros") or 10), "flat_mod": FLAT_MOD},
            "nt_session_from": SESSION_FROM, "nt_all_hours": False, "nt_max_entries_day": 6, "nt_file_tag": LANE,
            "nt_state_path": _p(root, "data", NT_STATE_NAME), "nt_audit_log": _p(root, "logs", AUDIT_NAME)}
    if nd or cfg.get("nt_folder"):
        acfg["nt_folder"] = nd or cfg["nt_folder"]
    return NinjaTraderAdapter(acfg, clock=clock)


def _nt_open(root) -> bool:
    """The adapter's write-ahead state holds an open bracket (then the lane keeps managing it even while OFF)."""
    from .ninjatrader import OPEN_STATUSES
    s = _rj(_p(root, "data", NT_STATE_NAME), {}) or {}
    return any(isinstance(lg, dict) and lg.get("status") in OPEN_STATUSES for lg in s.get("legs") or [])


def _nt_open_account(root) -> str | None:
    """The account of an open bracket in the adapter's write-ahead state (it saves its own account name), else None."""
    s = _rj(_p(root, "data", NT_STATE_NAME), {}) or {}
    return str(s["account"]) if _nt_open(root) and s.get("account") else None


def book(S: dict, P: dict, today: str, open_pnl: float = 0.0, open_micros: int = 0) -> dict:
    from . import firms
    return firms.book(float(P.get("start") or 0.0), [(c["day"], c["t"], c["pnl"]) for c in S["closes"]], today,
                      open_pnl=open_pnl, open_micros=open_micros)


def other_positions(ad) -> list:
    """Every NQ position NinjaTrader reports in its outgoing folder, ANY account: [{"account", "sym", "dir", "qty"}]. An
    unreadable folder raises (the caller refuses the entry: the hedge guard fails closed)."""
    out = []
    for n in os.listdir(ad.outgoing):
        if not n.lower().endswith("_position.txt"):
            continue
        stem = n[:-len("_position.txt")]
        if "_" not in stem:
            continue
        inst, acct = stem.split("_", 1)
        from .ninjatrader import _read_text, parse_position
        pos = parse_position(_read_text(os.path.join(ad.outgoing, n)))
        if not pos or pos["side"] == "FLAT":
            continue
        out.append({"account": acct, "sym": inst.split(" ")[0], "dir": 1 if pos["side"] == "LONG" else -1, "qty": pos["qty"],
                    "instrument": inst})
    return out


# ------------------------------------------------------------------------------------------------ guards
def paused(root: str = ROOT, now=None) -> str | None:
    """The owner's entry pause (engine/entry_pause: data/entry_pause.json, the same file LIT / ATLAS / BLITZ honour), else None."""
    try:
        from . import entry_pause as EP
        d = EP.load(_p(root, "data", EP.NAME))
        if d and float(now or time.time()) < float(d["until"]):
            return f"new entries paused by you until {d.get('label') or 'later'} (resume_entries lifts it)"
    except Exception:  # noqa: BLE001
        pass
    return None


def flatten_day(root: str = ROOT) -> str | None:
    """The trading day the phone FLATTEN was pressed for (data/of_lane_flatten.json), else None."""
    d = _rj(_p(root, "data", FLATTEN_NAME))
    return str(d.get("day")) if isinstance(d, dict) and d.get("day") else None


def entry_guards(S, cfg, ad, row, now, est, killed, news_events=None, skip_late: bool = False, self_entry_t=None,
                 rule: str | None = None) -> tuple[list, int, dict]:
    """(reasons not to route, micros, the firm check) for one taken paper row (rule = "HC" / "DF": POSEIDON's practice row: its
    own one-a-day count instead of lane A's cap / rank, its own lateness, hd_risk_usd). Pure reads."""
    from . import cme_calendar as CAL, firms, guards, sizing
    why = []
    d = int(row["d"])
    stop = float(row["stop"])
    day = row["day"]
    e = _et(now)
    mod = e.hour * 60 + e.minute
    if not cfg.get("on"):
        why.append("lane is OFF")
    bad = sim_problem(cfg.get("account"))
    if bad:
        why.append(bad)
    if killed:
        why.append("kill switch on")
    root = cfg.get("_root") or ROOT
    pz = paused(root, now)                     # day-oflane-kill: the owner's PAUSE (phone / Telegram / PC) stops lane entries too
    if pz:
        why.append(pz)
    if flatten_day(root) == day:
        why.append("flattened by you today (phone FLATTEN): no new lane entry until the next trading day")
    if account_seen(cfg.get("account"), getattr(ad, "folder", None), now=now) is False:
        why.append(f"{cfg.get('account')} must exist in NinjaTrader ({ACCOUNT_HOWTO})")
    if e.weekday() >= 5 or CAL.full_closure(day):
        why.append("no CME session today")
    cut = CAL.entry_cut(day, FLAT_MOD)
    if mod >= cut:
        why.append(f"after the entry cut {cut // 60:02d}:{cut % 60:02d} ET" + (" (CME early close)" if cut < FLAT_MOD else ""))
    late = now - (int(row["t_sig"]) + 300)
    if late > (HD_LATE_S if rule else MAX_LATE_S) and not skip_late:
        why.append(f"decision {late:.0f} s after the signal bar closed (max {HD_LATE_S if rule else MAX_LATE_S} s): not chased")
    nm = cfg.get("news_min")
    if nm:
        hit = guards.news_hit(int(now), int(nm), events=news_events)
        if hit:
            why.append(f"news blackout: {hit}")
    open_tr = [t for t in S["trades"] if t["status"] in ("sending", "open")]
    if open_tr:
        why.append("the lane already has an open trade")
    cap = day_cap(cfg)
    used = day_entries(S, day, ad, exclude=self_entry_t)
    rank = signal_rank(S, row, day)
    if rule:
        pass                                       # POSEIDON's HC / DF: one a day by of_hc.day_pick + S["hd_done"]
    elif used >= cap:
        why.insert(0, f"skipped: day cap ({used} of {cap} entr{'y' if cap == 1 else 'ies'} today; data/of_lane.json max_per_day)")
    elif rank >= cap:
        # red team #37: the tested book is the paper bot's FIRST taken signal of the day, whatever happened to it. A first signal
        # the lane refused (news / size / late / hedge) or whose E5 limit was cancelled (stop traded first) gives that day NO
        # trade there; trading a later signal instead would add exactly the later-in-the-day trades that lost.
        why.insert(0, f"skipped: day cap (paper signal {rank + 1} of the day; the tested book takes only the first "
                      f"{cap}; data/of_lane.json max_per_day)")
    try:
        pos = other_positions(ad)
    except Exception as ex:  # noqa: BLE001
        pos = None
        why.append(f"NinjaTrader positions unreadable ({ex.__class__.__name__}): hedge check fails closed")
    if pos is not None:
        mine = [p for p in pos if p["account"].lower() == str(cfg["account"]).lower()]
        if mine:
            why.append(f"{cfg['account']} already holds {'LONG' if mine[0]['dir'] == 1 else 'SHORT'} {mine[0]['qty']} "
                       f"{mine[0]['instrument']}: one position per account")
    risk = (est - stop) * d
    if risk <= 0:
        why.append("price is already through the stop")
        return why, 0, {}
    usd_r = float((cfg.get("hd_risk_usd") or DEFAULT_CFG["hd_risk_usd"]) if rule else (cfg.get("risk_usd") or 200.0))
    sz = sizing.second_qty(risk, usd=usd_r, cfg={"mode": "normal"},
                           max_micros=int(cfg.get("max_micros") or 10))
    q = int(sz.get("qty") or 0)
    if q < 1:
        why.append("; ".join(sz.get("reasons") or ["size 0"]))
    P = firms.profile(cfg.get("plan") or DEFAULT_CFG["plan"], cfg.get("stage") or "eval") or {"kind": "prop"}
    st = book(S, P, day)
    order = {"side": "buy" if d == 1 else "sell", "dir": d, "qty": max(1, q), "sym": "MNQ", "entry": est, "stop": stop,
             "target": est + OP.RR * risk * d}
    others = [p for p in (pos or []) if p["account"].lower() != str(cfg["account"]).lower()]
    fc = firms.check(P, st, order, positions=others, now=int(now), releases=[])
    why += list(fc.get("block") or [])
    if q >= 1 and fc.get("ok"):
        q = min(q, int(fc.get("max_qty") or 0))
        if q < 1:
            why.append("the firm rules leave no size")
    return why, q, fc


def signal_rank(S: dict, row: dict, day: str) -> int:
    """0 for the paper bot's first taken lane A signal of `day` (the tested book), 1 for the second, ... (by signal time)."""
    rows = [r for r in ((S.get("paper") or {}).get("rows") or [])
            if r.get("lane") == "A" and r.get("day") == day and r.get("taken")]
    ts = sorted({int(r.get("t_sig") or 0) for r in rows})
    t = int(row.get("t_sig") or 0)
    return sum(1 for x in ts if x < t)


def day_cap(cfg: dict) -> int:
    """max_per_day from data/of_lane.json: a whole number >= 1; missing / unreadable / below 1 = 1 (the tested book)."""
    try:
        v = cfg.get("max_per_day", 1)
        if isinstance(v, bool):
            return 1
        n = int(v)
        return n if n >= 1 and float(v) == n else 1
    except (TypeError, ValueError):
        return 1


ENTRY_STATUSES = ("sending", "open", "fallback", "unknown")   # live / pending / unclear = an entry used (fail closed)


def _ekey(entry_t) -> int:
    return int(entry_t) // 300                     # the signal's 5m slot: a market fallback (entry_t + 1) is the same entry


def day_entries(S: dict, day: str, ad=None, exclude=None) -> int:
    """Entries the lane used on `day`: today's trades that filled, or are still live / pending / unclear (a cancelled limit
    that never filled is no entry), plus the adapter's saved legs / history that filled that day. exclude = one trade's
    entry_t (its own market fallback is not a second entry)."""
    keys = set()
    hd = {_ekey(t["entry_t"]) for t in S.get("trades") or [] if t.get("rule") and t.get("entry_t") is not None}
    for t in S.get("trades") or []:
        if t.get("rule"):
            continue                               # w1211: POSEIDON's HC / DF rows have their own one-a-day count
        if t.get("day") == day and (t.get("filled") or t.get("status") in ENTRY_STATUSES) and t.get("entry_t") is not None:
            keys.add(_ekey(t["entry_t"]))
    for lg in list(getattr(ad, "legs", None) or []) + list(getattr(ad, "history", None) or []):
        try:
            et_ = int(lg.get("entry_t") or 0)
        except (TypeError, ValueError):
            continue
        if et_ and OP.et_day(et_) == day and (lg.get("filled") or lg in (getattr(ad, "legs", None) or [])):
            keys.add(_ekey(et_))
    if exclude is not None:
        keys.discard(_ekey(exclude))
    return len(keys - hd)


# ------------------------------------------------------------------------------------------------ one run
def _last_px(x) -> float | None:
    return float(x.price.iloc[-1]) if x is not None and len(x) else None


def _sync_trades(S, ad, now, last_px):
    """Open lane trades vs the adapter: the real fill, and once the bracket is gone, the exit (stop / target fill, else the
    last trade for a flat-time / kill close, marked est) and $ after costs."""
    live = {int(lg["entry_t"]): lg for lg in ad.legs}
    for tr in S["trades"]:
        if tr["status"] not in ("sending", "open"):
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
            if tr.get("how") == "limit" and not tr.get("stop_first"):
                tr.update(status="fallback", why=f"limit at {tr.get('limit')} not filled in {E5_WAIT_S} s: market entry next")
                _note(S, now, f"{tr['id']}: limit not filled in {E5_WAIT_S} s -> market entry")
                continue
            tr.update(status="closed", why="no fill: stopped before entry" if tr.get("stop_first")
                      else (h or {}).get("closed") or "entry never filled", pnl=0.0, exit_t=int(now))
            continue
        ex, why, est = None, (h or {}).get("closed") or "closed", False
        for k, nm in (("stop_id", "stop"), ("target_id", "target")):
            o = ad.read_order(tr[k]) if tr.get(k) else None
            if o and o["state"] == "FILLED" and o.get("avg"):
                ex, why = float(o["avg"]), nm
        if ex is None:
            ex, est = (last_px if last_px is not None else float(tr["fill_px"])), True
        q = int(tr["filled"])
        pnl = round((ex - float(tr["fill_px"])) * tr["d"] * q * PV - COMM * q, 2)
        tr.update(status="closed", exit_px=round(ex, 2), exit_est=est, why=why, pnl=pnl, exit_t=int(now),
                  R=round((ex - float(tr["fill_px"])) * tr["d"] / max(1e-9, abs(float(tr["fill_px"]) - float(tr["stop"]))), 3))
        S["closes"].append({"day": tr["day"], "t": int(now), "pnl": pnl, "id": tr["id"], "R": tr["R"], "q": q,
                            "gap": _model_gap(S, tr), **({"rule": tr["rule"]} if tr.get("rule") else {})})   # day-of-ready: the graduation tracker's R + fill vs model (engine/of_grad)
        _note(S, now, f"closed {tr['id']} ({why}{', price est.' if est else ''}): {'+' if pnl >= 0 else '-'}${abs(pnl):,.0f}")


def _model_gap(S: dict, tr: dict):
    """The Sim fill vs the paper bot's E5 model fill (else its original fill) in ticks, + = worse; None when unknown."""
    try:
        if tr.get("rule"):                         # w1211: POSEIDON's rows: vs the rule's model entry (the bar open at the decision)
            if tr.get("model_px") is None or tr.get("fill_px") is None:
                return None
            return round((float(tr["fill_px"]) - float(tr["model_px"])) * int(tr["d"]) / OP.TICK, 1)
        row = next((r for r in ((S.get("paper") or {}).get("rows") or []) if r.get("id") == tr.get("row_id")), None) or {}
        mf = row.get("fill_e5") if row.get("fill_e5") is not None else row.get("fill")
        if mf is None or tr.get("fill_px") is None:
            return None
        return round((float(tr["fill_px"]) - float(mf)) * int(tr["d"]) / OP.TICK, 1)
    except Exception:  # noqa: BLE001
        return None


def tick(now: float | None = None, root: str = ROOT, nd: str | None = None, ad=None, force_step: bool = False,
         news_events=None, clock=None) -> dict:
    """One lane run. Returns {"S", "routed": [...], "ad"}. While OFF and flat it touches nothing (no adapter, no lock)."""
    now = float(now or time.time())
    cfg = load_cfg(root)
    cfg["_root"] = root
    S = load_state(root)
    day = OP.et_day(now)
    if S.get("day") != day:
        keep = {k: S.get(k) for k in ("closes",)}
        S = new_state(day)
        S.update({k: v for k, v in keep.items() if v is not None})
    open_tr = [t for t in S["trades"] if t["status"] in ("sending", "open")]
    if not cfg["on"] and not open_tr and ad is None and not _nt_open(root):
        return {"off": True, "S": S, "routed": []}
    nd = nd or cfg.get("nt_folder") or OP.nt_dir()
    # red team 2026-11-27: an open trade is always managed on ITS account (remembered on the trade / the adapter's state), never on
    # whatever data/of_lane.json says now: an edit mid-trade cannot orphan the Sim trade's stop / target / 15:55 close
    held = next((t.get("account") for t in open_tr if t.get("account")), None) or _nt_open_account(root)
    acct = held or cfg.get("account")
    if sim_problem(acct):
        if ad is not None:
            ad.release_lock()
        return {"refused": sim_problem(acct), "S": S, "routed": []}
    if ad is not None and str(ad.account) != str(acct):
        ad.release_lock()
        ad = None
    if ad is None:
        ad = make_adapter({**cfg, "account": acct}, root, nd, clock=clock)
    out = {"S": S, "routed": [], "ad": ad}
    killed = OP._kill(root) or os.path.exists(_p(root, "data", KILL_NAME))
    ad.tick()
    x = OP._read_live(day, nd) if nd else None
    if x is not None and len(x):
        x = x[x.t_ns <= int(now * 1e9)]
    last_px = _last_px(x)
    _sync_trades(S, ad, now, last_px)
    fl = _rj(_p(root, "data", FLATTEN_NAME))          # day-oflane-kill: the phone FLATTEN, once per press
    if isinstance(fl, dict) and fl.get("day") == day and int(fl.get("t") or 0) > int(S.get("flattened_t") or 0):
        S["flattened_t"] = int(fl.get("t") or 0)
        if ad.legs or any(t["status"] in ("open", "sending", "fallback") for t in S["trades"]):
            r = ad.kill(scope="account")
            _note(S, now, f"phone FLATTEN: lane closed on {cfg['account']} ({'confirmed' if r.get('ok') else r.get('error')}); "
                          "no new lane entry today")
            for t in S["trades"]:
                if t["status"] == "fallback":
                    t.update(status="refused", why="flattened by you (phone FLATTEN)")
            _sync_trades(S, ad, now, last_px)
    if killed and (ad.legs or any(t["status"] == "open" for t in S["trades"])) and S.get("killed_day") != day:
        r = ad.kill(scope="account")
        S["killed_day"] = day
        _note(S, now, f"kill switch: lane flattened on {cfg['account']} ({'confirmed' if r.get('ok') else r.get('error')})")
        _sync_trades(S, ad, now, last_px)
    slot = int(now) // 300
    stepped = False
    if x is not None and len(x) and OP.in_window(now) and (force_step or slot != int(S.get("last_step") or 0) // 300
                                                           or now - float(S.get("last_step") or 0) >= STEP_EVERY):
        pday, Rp = OP._prev_summary(day, nd, root)
        R = OP.summary_of(x, day)
        if R:
            P = S["paper"] if (S.get("paper") or {}).get("day") == day else OP.new_state(day)
            P["live"] = True
            tt = x.t_ns.to_numpy(np.int64) // 1_000_000
            S["paper"] = OP.step(P, day, R, Rp, pday, tt, x.price.to_numpy(float), now, kill=killed)
            S["last_step"] = int(now)
            stepped = True
    if stepped:
        done = {t.get("row_id") for t in S["trades"]}
        for row in S["paper"]["rows"]:
            if row.get("lane") != "A" or row.get("day") != day or not row.get("taken") or row["id"] in done:
                continue
            d = int(row["d"])
            lv = float(row["level_px"])
            limit = (float(last_px) - lv) * d > 0          # not yet back at the level: rest a limit there (E5)
            est = lv if limit else round(float(last_px) + OP.SLIP * d, 2)
            why, q, fc = entry_guards(S, cfg, ad, row, now, est, killed, news_events)
            risk = (est - float(row["stop"])) * d
            tr = {"id": f"L|{row['id']}", "row_id": row["id"], "day": day, "d": d, "t_sig": row["t_sig"],
                  "entry_t": int(row["t_sig"]) + 300, "level": row["level"], "stop": row["stop"], "est": est,
                  "how": "limit" if limit else "market", "limit": lv if limit else None,
                  "target": round(est + OP.RR * risk * d, 2) if risk > 0 else None, "qty": q, "decided_t": int(now)}
            if why:
                tr.update(status="refused", why="; ".join(why))
                S["trades"].append(tr)
                _note(S, now, f"not routed {row['id']}: {tr['why']}")
                continue
            S["trades"].append(tr)                          # _send saves it "sending" first: a restart never sends it twice
            _send(S, ad, tr, cfg, now, out)
            _sync_trades(S, ad, now, last_px)
        if cfg.get("hd_on") is True:
            try:
                hd_step(S, cfg, ad, R, Rp, day, now, last_px, killed, news_events, out)
            except Exception as e:  # noqa: BLE001        never costs lane A its run
                _note(S, now, f"HC / DF practice step failed ({e.__class__.__name__}: {str(e)[:80]}): no HC / DF entry this bar")
    # E5: the stop traded before the resting limit filled -> cancel it (no trade); a timed-out limit -> one market entry
    if x is not None and len(x):
        tt_ms = x.t_ns.to_numpy(np.int64) // 1_000_000
        pp = x.price.to_numpy(float)
        for tr in S["trades"]:
            if tr["status"] != "open" or tr.get("how") != "limit" or tr.get("filled") or tr.get("stop_first"):
                continue
            m = tt_ms >= int(tr["decided_t"]) * 1000
            hit = (pp[m] >= float(tr["stop"])) if tr["d"] == -1 else (pp[m] <= float(tr["stop"]))
            if hit.any():
                tr["stop_first"] = True
                r = ad.cancel_entry(tr["entry_t"], "stop traded before the limit filled")
                _note(S, now, f"{tr['id']}: the stop traded before the limit at {tr['limit']} filled: cancelled "
                              f"({'sent' if r.get('ok') else r.get('error')})")
        _sync_trades(S, ad, now, last_px)
    for tr in [t for t in S["trades"] if t["status"] == "fallback"]:
        row = next((r for r in S["paper"]["rows"] if r["id"] == tr["row_id"]), None)
        if row is None or last_px is None:
            continue
        est = round(float(last_px) + OP.SLIP * tr["d"], 2)
        why, q, _fc = entry_guards(S, cfg, ad, row, now, est, killed, news_events, skip_late=True, self_entry_t=tr["entry_t"])
        risk = (est - float(tr["stop"])) * tr["d"]
        if why:
            tr.update(status="refused", why="market fallback not sent: " + "; ".join(why))
            _note(S, now, f"{tr['id']}: {tr['why']}")
            continue
        for k in ("entry_id", "stop_id", "target_id", "filled", "fill_px"):
            tr.pop(k, None)
        tr.update(how="market after limit", entry_t=int(tr["entry_t"]) + 1, est=est, qty=q, limit=None,
                  target=round(est + OP.RR * risk * tr["d"], 2), status="sending")
        _send(S, ad, tr, cfg, now, out)
        _sync_trades(S, ad, now, last_px)
    S["t"] = int(now)
    S["line"] = line(S, cfg)
    export_day(S, cfg, root)
    save_state(S, root)
    return out


def hd_frames(R, Rp) -> list:
    """The 5m bar frames for engine/of_hc.session: the Globex-only days before the previous RTH day, that day, today."""
    fr = [x[1].get("bars") for x in ((Rp or {}).get("extra") or []) if isinstance(x, (list, tuple)) and len(x) > 1 and x[1]]
    return fr + [(Rp or {}).get("bars"), (R or {}).get("bars")]


def hd_step(S, cfg, ad, R, Rp, day, now, last_px, killed, news_events, out):
    """w1211 of-live: POSEIDON's HC / DF practice decision right after a 5m bar close (engine/of_hc.day_pick on the bars CLOSED
    by now; the entry = the market at the next bar's open, never chased: HD_LATE_S). Decided once per rule a day (S["hd_done"]),
    traded or not; one trade a day across both rules (HC first)."""
    from . import of_hc
    if not R or R.get("bars") is None or last_px is None:
        return
    import pandas as pd
    b = R["bars"]
    b = b[pd.to_numeric(b["t"], errors="coerce") + 300 <= int(now)]
    s = of_hc.session(hd_frames({"bars": b}, Rp), day)
    if s is None:
        return
    k = len(s["o"]) - 1
    t_k = int(b["t"].max())
    hdd = S.setdefault("hd_done", {})
    done = set(hdd.get(day) or [])
    r = of_hc.day_pick(s, k, float(last_px), done)
    if r is None:
        return
    rule = r["rule"]
    hdd.clear()
    hdd[day] = sorted(done | {rule})
    d = int(r.get("d") or 0)
    tid = f"H|{day}|{rule}"
    if "skip" in r:
        S["trades"].append({"id": tid, "rule": rule, "row_id": None, "day": day, "d": d, "t_sig": t_k, "entry_t": t_k + 300,
                            "level": rule, "how": "market", "qty": 0, "status": "refused",
                            "why": r["skip"], "decided_t": int(now)})
        _note(S, now, f"not routed {tid}: {r['skip']}")
        return
    try:                                           # engine/poseidon_eval (the eval lane, OFF unless the owner's phrase) reads it
        from . import poseidon_eval as PE
        PE.write_signal(cfg.get("_root") or ROOT, {"day": day, "rule": rule, "d": d, "stop": r["stop"], "t_sig": t_k,
                                                   "entry_t": t_k + 300, "decided_t": int(now), "model_px": float(last_px),
                                                   "risk_pts": r["risk_pts"]})
    except Exception:  # noqa: BLE001
        pass
    est = round(float(last_px) + OP.SLIP * d, 2)
    row = {"d": d, "stop": r["stop"], "day": day, "t_sig": t_k}
    why, q, _fc = entry_guards(S, cfg, ad, row, now, est, killed, news_events, rule=rule)
    risk = (est - float(r["stop"])) * d
    tr = {"id": tid, "rule": rule, "row_id": None, "day": day, "d": d, "t_sig": t_k, "entry_t": t_k + 300, "level": rule,
          "stop": r["stop"], "est": est, "model_px": float(last_px), "how": "market", "limit": None,
          "target": round(est + OP.RR * risk * d, 2) if risk > 0 else None, "qty": q, "decided_t": int(now)}
    if why:
        tr.update(status="refused", why="; ".join(why))
        S["trades"].append(tr)
        _note(S, now, f"not routed {tid}: {tr['why']}")
        return
    hdd[day] = sorted(set(hdd[day]) | {rule + "+"})
    S["trades"].append(tr)
    _send(S, ad, tr, cfg, now, out)
    _sync_trades(S, ad, now, last_px)


def _send(S, ad, tr, cfg, now, out):
    """One bracket through the adapter (write-ahead: the trade is saved 'sending' before the order file goes out)."""
    d = tr["d"]
    tr["status"] = "sending"
    tr["account"] = str(ad.account)                   # the account this trade lives on (managed there until it is closed)
    save_state(S, cfg.get("_root") or ROOT)
    act = {"side": "buy" if d == 1 else "sell", "qty": tr["qty"], "stop": tr["stop"], "target": tr["target"], "entry": tr["est"],
           "sym": "NQ", "entry_t": tr["entry_t"], "target_rr": E5_RR}
    if tr.get("how") == "limit":
        act.update(entry_limit=tr["limit"], entry_wait_s=E5_WAIT_S)
    res = ad.send(act)
    tr["send"] = {"ok": bool(res.get("ok")), "error": res.get("error")}
    if not any(int(lg["entry_t"]) == tr["entry_t"] for lg in ad.legs) and not any(
            int(h.get("entry_t") or 0) == tr["entry_t"] for h in ad.history):
        tr.update(status="refused", why="adapter: " + str(res.get("error") or "not placed"))
        _note(S, now, f"adapter refused {tr['id']}: {res.get('error')}")
        return
    tr["status"] = "open"
    _note(S, now, f"routed {tr['id']}: {'BUY' if d == 1 else 'SELL'} {tr['qty']} MNQ "
                  + (f"LIMIT {tr['limit']} ({E5_WAIT_S} s)" if tr.get("how") == "limit" else "market")
                  + f", stop {tr['stop']}, target 2R from the fill ({cfg['account']})")
    out["routed"].append(tr)


# ------------------------------------------------------------------------------------------------ words
def line(S: dict, cfg: dict | None = None) -> str:
    cfg = cfg or {}
    day = S.get("day")
    tr = [t for t in S.get("trades") or [] if t.get("day") == day]
    done = [t for t in tr if t["status"] == "closed" and t.get("pnl") is not None and t.get("filled")]
    opn = [t for t in tr if t["status"] in ("sending", "open")]
    ref = [t for t in tr if t["status"] == "refused"]
    usd = sum(t["pnl"] for t in done)
    s = f"OF lane ({cfg.get('account') or DEFAULT_CFG['account']}, {'ON' if cfg.get('on') else 'OFF'}): {len(done)} closed today " \
        f"{'+' if usd >= 0 else '-'}${abs(usd):,.0f}"
    if opn:
        s += f", 1 open ({'LONG' if opn[0]['d'] == 1 else 'SHORT'} {opn[0].get('qty')} MNQ)"
    if ref:
        s += f", {len(ref)} not routed (last: {ref[-1]['why'][:80]})"
    return s


EXPORT_NAME = "NQ_lane.json.gz"


def _oflive_why(w):
    from .oflive import _short_why          # one wording for the room, the status ext block and this file
    return _short_why(w)


def public_view(S: dict, cfg: dict) -> dict:
    """The lane for a dashboard (day-ofready2): switch, Sim account, today's Sim trades in R (no $, no real account: the site is
    public; it is simulation money anyway), one plain line. Never raises."""
    try:
        day = S.get("day")
        tr = [t for t in S.get("trades") or [] if t.get("day") == day]
        filled = [t for t in tr if t.get("filled")]
        done = [t for t in filled if t["status"] == "closed" and t.get("R") is not None]
        rr = round(sum(t["R"] for t in done), 2)
        acct = str(cfg.get("account") or "")
        rows = [{"t": _et(t["t_sig"]).strftime("%H:%M") if t.get("t_sig") else None, "level": t.get("level"),
                 "dir": "long" if t.get("d") == 1 else "short", "how": t.get("how"), "status": t["status"],
                 "R": t.get("R"), "why": _oflive_why(t.get("why"))} for t in tr]
        if not cfg.get("on") and not tr:
            ln = "Order flow on the practice account: OFF"
        else:
            ln = (f"Order flow on the practice account ({acct}): {len(filled)} trade{'s' if len(filled) != 1 else ''} today"
                  + (f", {rr:+.1f}R" if done else "") + (", 1 open" if any(t["status"] in ("sending", "open") for t in tr) else ""))
        return {"on": bool(cfg.get("on")), "account": acct if not sim_problem(acct) else "refused (not Sim)",
                "sim": not sim_problem(acct), "day": day, "t": S.get("t"), "line": ln,
                "today": {"signals": len(tr), "filled": len(filled), "closed": len(done), "won": sum(1 for t in done if t["R"] > 0),
                          "R": rr, "open": sum(1 for t in tr if t["status"] in ("sending", "open"))}, "trades": rows[-12:],
                "sim_rows": sim_rows(S, day),
                "hd": [{"rule": t["rule"], "dir": "long" if t.get("d") == 1 else "short", "status": t["status"], "R": t.get("R"),
                        "gap": _model_gap(S, t) if t.get("filled") else None, "why": _oflive_why(t.get("why"))}
                       for t in tr if t.get("rule")][-4:]}
    except Exception as e:  # noqa: BLE001
        return {"on": bool(cfg.get("on")), "line": f"order-flow lane: unreadable ({e.__class__.__name__})"}


def sim_rows(S: dict, day: str) -> list:
    """The forward ladder's step-1 rows (tools/of_ladder.gate1): each CLOSED Sim trade of `day` (R, $ at 1 micro after $1.90,
    the fill vs the paper bot's fill in ticks, + = worse) and each refusal by the hedge / one-position guard (flagged *_refused;
    the guard prevented it, so it is not the ladder's conflict = two opposite positions at once, which the guards make impossible)."""
    paper = {r["id"]: r for r in ((S.get("paper") or {}).get("rows") or [])}
    out = []
    for t in S.get("trades") or []:
        if t.get("day") != day or t.get("rule"):
            continue                               # w1211: the ladder is lane A's; POSEIDON's rows ride public_view "hd"
        why = str(t.get("why") or "")
        if t["status"] == "refused" and ("hedging" in why or "one position per account" in why):
            # a guard REFUSAL (the conflict was prevented): logged, not the ladder's "conflict" (an actual opposite position)
            out.append({"id": t["id"], "day": day, "hedge_refused": "hedging" in why,
                        "one_position_refused": "one position per account" in why})
            continue
        if t["status"] != "closed" or not t.get("filled") or t.get("R") is None or t.get("exit_px") is None:
            continue
        pf = (paper.get(t["row_id"]) or {}).get("fill")
        gap = None if pf is None else round((float(t["fill_px"]) - float(pf)) * t["d"] / OP.TICK, 1)
        out.append({"id": t["id"], "day": day, "R": t["R"], "how": t.get("how"),
                    "usd_1": round((float(t["exit_px"]) - float(t["fill_px"])) * t["d"] * PV - COMM, 2), "fill_gap_ticks": gap,
                    # day-of-ready-rt: the graduation gate's inputs (engine/of_grad, DESIGN_graduation.md): micros filled (the Sim $ after
                    # costs = usd_1 x q) and the fill vs the E5 model fill (the ladder's fill_gap_ticks above stays vs the original fill)
                    "q": int(t.get("filled") or 0) or None, "gap_e5": _model_gap(S, t)})
    return out


def export_day(S: dict, cfg: dict, root: str = ROOT) -> str | None:
    """The day's public lane view, gzip'd, next to the order-flow summary (logs/datapipe/days/<day>/of/NQ_lane.json.gz): the
    nightly signed 'of' answer (engine/datafeed.build_of) carries it to the cloud's dashboard. Never raises."""
    try:
        if not S.get("day"):
            return None
        import gzip
        d = os.path.join(root, "logs", "datapipe", "days", S["day"], "of")
        os.makedirs(d, exist_ok=True)
        raw = json.dumps(public_view(S, cfg), separators=(",", ":"), default=float).encode("utf-8")
        p = os.path.join(d, EXPORT_NAME)
        with open(p + ".tmp", "wb") as f0, gzip.GzipFile(fileobj=f0, mode="wb", compresslevel=9, mtime=0) as fh:
            fh.write(raw)
        from . import fsutil
        fsutil.replace(p + ".tmp", p)
        return p
    except Exception:  # noqa: BLE001
        return None


def status_text(root: str = ROOT) -> str:
    cfg = load_cfg(root)
    S = load_state(root)
    allc = S.get("closes") or []
    tot = sum(c["pnl"] for c in allc)
    bad = sim_problem(cfg["account"])
    lines = [f"Order-flow lane: {'ON' if cfg['on'] else 'OFF'} | account {cfg['account']}"
             + (" (simulation)" if not bad else " (REFUSED: not a simulation account)"),
             f"Risk ${float(cfg['risk_usd']):,.0f} a trade, max {cfg['max_micros']} micros, held to {cfg['plan']} {cfg['stage']} rules, "
             f"news blackout {cfg['news_min']} min, day cap {day_cap(cfg)} entr{'y' if day_cap(cfg) == 1 else 'ies'} a day"
             + (f" ({day_entries(S, S['day'])} used today)." if S.get("day") else "."),
             f"All lane trades so far: {len(allc)}, {'+' if tot >= 0 else '-'}${abs(tot):,.0f} (simulation money)."]
    if S.get("day"):
        lines.append(line(S, cfg))
    aw = cfg.get("account_note") or account_words(cfg["account"], cfg.get("nt_folder"))
    if aw and not bad:
        lines.append(aw[0].upper() + aw[1:] + ".")
    for n in (S.get("log") or [])[-3:]:
        lines.append(f"  {_et(n['t']):%m-%d %H:%M} {n['text']}")
    return "\n".join(lines)


def _flat(root, ad) -> bool:
    S = load_state(root)
    return not (ad is not None and ad.legs) and not any(t["status"] in ("sending", "open", "fallback") for t in S["trades"])


def loop_should_stop(root: str = ROOT, ad=None, now=None) -> str | None:
    """Why the runner exits now (only ever when the lane holds nothing): after 16:10 ET, the 16:15 stop flag, the switch OFF,
    the kill switch (after its flatten). None = keep going."""
    if not _flat(root, ad):
        return None
    e = _et(now or time.time())
    if e.hour * 60 + e.minute > 16 * 60 + 10:
        return "after 16:10 ET"
    if os.path.exists(_p(root, "data", STOP_NAME)):
        return "stop flag (16:15)"
    if not load_cfg(root)["on"]:
        return "switched OFF"
    if OP._kill(root) or os.path.exists(_p(root, "data", KILL_NAME)):
        return "kill switch"
    return None


def heartbeat(root: str = ROOT, now=None, started=None):
    try:
        _wj(_p(root, "data", RUN_NAME), {"pid": os.getpid(), "t": int(now or time.time()), "started": int(started or now or time.time())})
    except Exception:  # noqa: BLE001
        pass


RUN_LOCK_NAME = "of_lane_run.lock"


def run_lock(root: str = ROOT):
    """red team #34: ONE lane runner per repo: an OS lock on data/of_lane_run.lock held for the runner's life (released by the OS
    if it crashes, so never stale). Returns the open handle, or None when another runner holds it."""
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


def loop(root: str = ROOT, every: float = 15.0, clock=time.time, sleep=time.sleep, tick_fn=None, max_runs=None):
    """The runner (started detached by engine/ops_checks.of_lane_kick at 09:20 ET): one tick every 15 s, a heartbeat in
    data/of_lane_run.json, exits only while flat (16:10 / the 16:15 flag / OFF / kill)."""
    lk = run_lock(root)
    if lk is None:                                    # red team #34: a 2nd runner (a slow tick let the 2-min heartbeat age) exits
        return "already running"                      # at once and touches nothing (not the 1st one's heartbeat / stop flag)
    ad = None
    t0 = clock()
    n = 0
    try:
        refresh_account(root, t0)                     # the morning re-pick (Sim102 once it exists), only while flat
    except Exception:  # noqa: BLE001
        pass
    try:
        while True:
            now = clock()
            heartbeat(root, now, t0)
            try:
                r = (tick_fn or tick)(now=now, root=root, ad=ad)
                ad = r.get("ad") or ad
                for tr in r.get("routed") or []:
                    print(_et(now).strftime("%H:%M:%S"), "routed", tr["id"], flush=True)
            except Exception as e:  # noqa: BLE001
                print("of_lane tick error:", e.__class__.__name__, str(e)[:200], flush=True)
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
        lk.close()                                    # the OS lock goes with the handle (and with the process if it dies)


# ------------------------------------------------------------------------------------------------ Telegram /oflane
def _today_paper(root, now) -> str:
    S = _rj(_p(root, "data", OP.STATE_NAME))
    if S and S.get("day") == OP.et_day(now) and S.get("line"):
        return S["line"]
    return "the order-flow paper bot has no trade yet today"


def _ladder(root) -> str:
    d = _rj(_p(root, "research", "evalplan", "ladder.json"))
    return d["line"] if isinstance(d, dict) and d.get("line") else "the forward ladder has not been scored yet (tools/of_ladder.py, nightly)"


def _grad(root) -> str:
    """The POSEIDON graduation line (engine/of_grad: research/orderflow/DESIGN_graduation.md), plain words."""
    try:
        from . import of_grad
        og = of_grad.tiny(root) or {}
        yr = {"p": "pending", "y": "passed", "n": "failed"}.get(og.get("y"), "pending")
        st = {"g": "GRADUATED - your yes on the Decide card", "f": "failed, stays on practice"}.get(og.get("st"), "watching")
        usd = og.get("usd") or 0
        return (f"Graduation ({st}): {og.get('n', 0)} of {og.get('need', of_grad.N_JUDGE)} practice trades"
                + (f", PF {og['pf']:.2f}" if isinstance(og.get("pf"), (int, float)) and og["pf"] < 99 else "")
                + f", {'+' if usd >= 0 else '-'}${abs(usd):,.0f}; full-year check {yr}")
    except Exception as e:  # noqa: BLE001
        return f"Graduation: unreadable ({e.__class__.__name__})"


def _today_words(S: dict, cfg: dict) -> str:
    """Today's Sim trades in a few plain words (Telegram)."""
    day = S.get("day")
    tr = [t for t in S.get("trades") or [] if t.get("day") == day]
    filled = [t for t in tr if t.get("filled")]
    opn = [t for t in tr if t["status"] in ("sending", "open")]
    done = [t for t in filled if t["status"] == "closed" and t.get("pnl") is not None]
    bits = []
    for t in done:
        r = t.get("R")
        bits.append(("✅ won" if (t["pnl"] or 0) > 0 else "❌ lost") + (f" {r:+.1f}R" if r is not None else "")
                    + f" ({'+' if t['pnl'] >= 0 else '-'}${abs(t['pnl']):,.0f} practice)")
    for t in opn:
        bits.append(f"⏳ 1 open ({'LONG' if t['d'] == 1 else 'SHORT'} {t.get('qty')} micros"
                    + (f", limit at {t['limit']}" if t.get("how") == "limit" and not t.get("filled") else "") + ")")
    if not bits:
        sk = [t for t in tr if t["status"] == "refused"]
        bits.append("no trade yet" + (f" (1 signal skipped: {sk[-1]['why'].split(':')[0][:50]})" if sk else ""))
    return "; ".join(bits)


def tg_text(arg: str, root: str = ROOT, now=None) -> str:
    """Telegram /oflane on|off|status (engine/tg_cmd, the owner's private chat only). Simulation accounts only, always. Plain words +
    emojis (owner 2026-11-27: keep it simple)."""
    now = now or time.time()
    if arg == "on":
        ok, msg = set_switch(True, root=root)
        if not ok:
            return "⛔ " + msg.replace("NOT switched on: ", "Not switched on: ") + " Real accounts are never used."
        c = load_cfg(root)
        out = [f"✅ Order flow is ON - practice account {c['account']} (no real money).",
               f"🎯 It fades a sweep of yesterday's / overnight / opening-range high or low, only when the sweep was absorbed. "
               f"Max {day_cap(c)} trade a day, ${float(c['risk_usd']):,.0f} risk, flat by 15:55 ET.",
               "⏰ Starts by itself at 9:20 AM ET on weekdays. Stays ON (also after updates and restarts) until /oflane off."]
        if c.get("account_note"):
            out.append("ℹ️ " + c["account_note"] + ".")
        if c["account"] == FALLBACK:
            out.append("ℹ️ On Sim101: if ATLAS's Sim week or START's Sim test takes Sim101 later today, the lane just waits "
                       "until tomorrow (safe).")
        out += [f"📊 Paper bot today: {_today_paper(root, now)}.", f"🪜 {_ladder(root)}", f"🎓 {_grad(root)}", "🛑 To stop: /oflane off"]
        return "\n".join(out)
    if arg == "off":
        set_switch(False, root=root)
        return ("⏸️ Order flow is OFF. No new practice trades. An open one keeps its stop and target and still closes by "
                "15:55 ET.\n▶️ To start again: /oflane on")
    c = load_cfg(root)
    S = load_state(root)
    bad = sim_problem(c["account"])
    allc = S.get("closes") or []
    tot = sum(x["pnl"] for x in allc)
    head = (f"🟢 Order flow: ON - {c['account']} (practice, no real money)" if c["on"] and not bad else
            f"⛔ Order flow: account {c['account']} is not a practice account - it will not trade" if bad else
            f"⚪ Order flow: OFF ({c['account']}, practice)")
    out = [head]
    if S.get("day") == OP.et_day(now):
        out.append(f"📅 Today: {_today_words(S, c)}")
    else:
        out.append("📅 Today: no practice trade yet" + (" (starts 9:20 AM ET on weekdays)" if c["on"] else ""))
    out.append(f"🗓️ All practice trades: {len(allc)}, {'+' if tot >= 0 else '-'}${abs(tot):,.0f} (practice money)")
    if c.get("account_note") and not bad:
        out.append("ℹ️ " + c["account_note"] + ".")
    out += [f"📊 Paper bot today: {_today_paper(root, now)}.", f"🪜 {_ladder(root)}", f"🎓 {_grad(root)}",
            "🛑 To stop: /oflane off" if c["on"] else "▶️ To start: /oflane on"]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="engine.of_lane", description="Order-flow lane on a NinjaTrader SIMULATION account (OFF by default)")
    ap.add_argument("cmd", nargs="?", choices=("tick", "loop", "status"), default="status")
    ap.add_argument("--sim", choices=("on", "off", "status"))
    ap.add_argument("--account")
    ap.add_argument("--hd", choices=("on", "off"), help="POSEIDON's HC / DF practice on the same Sim account (w1211)")
    a = ap.parse_args(argv)
    if a.hd:
        print(set_hd(a.hd == "on"))
        return 0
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
    loop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
