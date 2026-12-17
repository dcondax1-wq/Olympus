"""Extra accounts obey the bot-wide stops + an account-scoped kill lasts its trading day (night-1217 audit, engine/multi_account.py
AccountRouter.bot_block, engine/ninjatrader.py NinjaTraderAdapter._kill_lapsed).

  a. a LIT copy on an extra account (the 25K #2, the Rapids) is NOT routed while the owner's phone pause runs or after his remote
     flatten today ("no new entries until the next trading day"); before, only Zlarior's own account stopped
  b. a 1m LIT entry first seen more than LIT_MAX_LATE_S (90 s) after its fill bar opened is not chased on an extra account either
     (the bot's own account already refused it; the copy was sent at MARKET with the model's old stop); 60 s late still routes
  c. the NinjaTrader adapter: an ACCOUNT-scoped kill (what the remote flatten sends to the extra accounts, ATLAS's account B and the
     Rapid ATLAS lanes) refuses entries for the rest of its trading day (18:00 ET roll) and lapses on the next one (it used to last
     until the next process restart); it stays while the bot's own kill switch is on, and a global kill never lapses
  d. (lead red-team) AccountRouter._hedge_first, which closes ATLAS / BLITZ at market BEFORE the accounts run, skips an entry no
     account may take (feed stale, the owner's pause, the remote flatten's day, LIT's 1m late limit, the engine's 5m late rule);
     end to end: ATLAS short on the Rapid, an extra account wants LIT long: paused / 120 s late -> ATLAS untouched, no HEDGE row;
     on time -> ATLAS closed (HEDGE) as before. The extra accounts take the owner's pause only, not presence / ai_watch.
  f. (owner YES 2026-12-17) the copies skip a LIT signal the bot's own order check refuses for its shape (stop over 100 pts, target
     under 1.5R, stop on the wrong side), AccountRouter.trade_check; a normal signal still routes; guards copy_order_sanity false =
     the old behavior; such a signal never closes ATLAS / BLITZ at market first either.
Paper adapters and a simulated NinjaTrader folder (engine/ninjatrader._FakeNT) only; nothing reaches a real NinjaTrader.
    python -X utf8 -m tests.test_extra_guards
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import threading
import types
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import entry_pause, multi_account as MA  # noqa: E402
from engine import live as LV  # noqa: E402
from engine.live import LiveBot, trading_day  # noqa: E402
from engine.ninjatrader import LIVE_ENV, NinjaTraderAdapter, _FakeNT  # noqa: E402

ET = ZoneInfo("America/New_York")
RES: list = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:600]}"), flush=True)


def ts(*a) -> int:
    return int(dt.datetime(*a, tzinfo=ET).timestamp())


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


ENT = ts(2026, 10, 21, 6, 25)        # a Wednesday: the LIT 1m fill bar opened 06:25 ET


def run_case(tmp, case, late=5, pos_over=None, guards_over=None):
    """One poll: the model holds a 1m LIT long (entry_t = its fill bar open), seen `late` s after it. -> (primary routed,
    extra routed, the extra account's NOT-routed reason)"""
    d = tempfile.mkdtemp(prefix=f"xg_{case}_", dir=tmp)
    now = ENT + late
    MA.ADAPTER_FACTORY = None
    b = LiveBot()
    b.clock = Clock(now)
    b.state_path = os.path.join(d, "live_state.json")
    cfg = {"sym": "NQ", "tf": "5m", "adapter": "paper", "model": "lit", "params": {"max_micros": 40, "flat_mod": 955},
           "accounts_parallel": False,
           "accounts": [{"id": "x1", "name": "Extra paper", "adapter": "paper", "preset": "mffu_builder_50k", "mode": "normal"}],
           "guards": {"clock": False, "startup_reconcile": False, **(guards_over or {})}}
    r = b.start(cfg, spawn=False)
    assert r.get("ok"), r
    b.started_at = ENT - 3 * 3600                 # the bot ran since 03:25 ET (or restored its start after a restart)
    b._lit_sizing = {"mode": "normal"}
    b._equity_qty = lambda entry_t, qty, pos=None: qty
    if case == "pause":
        p = entry_pause.set_pause("tomorrow", now=now, path=entry_pause.path_for(b))
        assert p.get("ok"), p
    elif case == "remote_flatten":
        b._no_entries_day = trading_day(now)
    pos = {"entry_t": ENT, "dir": 1, "qty": 10, "entry": 25020.0, "stop": 25000.0, "stop0": 25000.0, "target": 25100.0,
           "risk_pts": 20.0, "be": False, "tf": "1m", **(pos_over or {})}
    b.state = {"model": "lit", "position": pos, "lit": {}, "strategy": {"params": {"max_per_day": 1}}}
    b._route_signals({"trades": [], "events": []}, "NQ", now, 300)
    prim = [x for x in b.ledger if x.get("side") in ("buy", "sell")]
    acc = b.accts.accounts[0]
    extra = [x for x in acc.ledger if x.get("side") in ("buy", "sell")]
    why = next((str(x.get("text") or "") for x in list(b.log) if "NOT routed on this account" in str(x.get("text") or "")), "")
    try:
        entry_pause.clear(path=entry_pause.path_for(b))
    except Exception:  # noqa: BLE001
        pass
    return len(prim), len(extra), why


def part_ab(tmp):
    n = run_case(tmp, "none")
    check("a. no pause, on time: the bot's own account and the extra account both route the LIT entry", n[:2] == (1, 1), n)
    p = run_case(tmp, "pause")
    check("a. the owner's phone pause: the extra account's LIT copy is NOT routed either (was: routed while Zlarior stopped)",
          p[:2] == (0, 0) and "paused by you" in p[2], p)
    f = run_case(tmp, "remote_flatten")
    check("a. after the owner's remote flatten today: the extra account takes no new entry until the next trading day",
          f[:2] == (0, 0) and "flattened remotely today" in f[2], f)
    ok60 = run_case(tmp, "none", late=60)
    check("b. a 1m LIT entry seen 60 s after its fill bar opened still routes on both", ok60[:2] == (1, 1), ok60)
    rows = {late: run_case(tmp, "none", late=late) for late in (120, 600)}
    check("b. seen 120 s / 600 s late: neither the bot's own account nor the extra account chases it (was: the extra sent BUY 10)",
          all(v[:2] == (0, 0) for v in rows.values()) and all("not chasing" in v[2] for v in rows.values()), rows)
    acc_bot = LiveBot()
    acc_bot.clock = Clock(ENT + 5)
    rt = MA.AccountRouter(acc_bot, [])
    ent5 = {"entry_t": ENT, "dir": 1, "tf": "5m"}
    check("b. the late rule is LIT's 1m one only: a 5m-timeframe entry and a non-LIT model are left to the old rule",
          rt.bot_block(ent5, ENT + 600, {"model": "lit"}) is None
          and rt.bot_block({"entry_t": ENT, "dir": 1, "tf": "1m"}, ENT + 600, {"model": "engine"}) is None
          and "not chasing" in str(rt.bot_block({"entry_t": ENT, "dir": 1, "tf": "1m"}, ENT + 600, {"model": "lit"})))
    ok_sig = {"entry_t": ENT, "dir": 1, "tf": "1m", "entry": 25020.0, "stop": 25000.0, "target": 25100.0}
    wide = dict(ok_sig, stop=24870.0, target=25400.0)            # a 150-pt stop (the bot's own account refuses it: max 100)
    thin = dict(ok_sig, target=25030.0)                           # 0.5R
    got = {k: rt.bot_block(v, ENT + 5, {"model": "lit"}) for k, v in (("ok", ok_sig), ("wide", wide), ("thin", thin))}
    check("f. owner YES 12-17: the bot's own order check (max stop 100 pts, min 1.5R) now covers the copies too: a 150-pt stop and a "
          "0.5R target are refused, a 20-pt / 4R signal is not",
          got["ok"] is None and "stop 150.0 pts away (max 100)" in str(got["wide"]) and "0.50R (min 1.5R)" in str(got["thin"])
          and all("LIT's own order check refuses it" in str(got[k]) for k in ("wide", "thin")), got)
    edge = {k: rt.bot_block(dict(ok_sig, **v), ENT + 5, {"model": "lit"})
            for k, v in (("100 pts", {"stop": 24920.0, "target": 25270.0}), ("1.5R", {"target": 25050.0}),
                         ("100.25 pts", {"stop": 24919.75, "target": 25300.0}), ("wrong side", {"stop": 25030.0}))}
    check("f. the limits are the bot's own to the tick: a 100-pt stop and an exact 1.5R pass, 100.25 pts and a stop on the wrong side "
          "are refused", edge["100 pts"] is None and edge["1.5R"] is None and "100.2 pts away" in str(edge["100.25 pts"])
          and "wrong side" in str(edge["wrong side"]), edge)
    short = dict(ok_sig, dir=-1, entry=25020.0, stop=25170.0, target=24700.0)    # a short with a 150-pt stop
    check("f. a SHORT with a 150-pt stop is refused the same way", "stop 150.0 pts away" in str(rt.bot_block(short, ENT + 5, {"model": "lit"})))
    acc_bot.cfg = {"guards": {"copy_order_sanity": False}}
    off = {k: rt.bot_block(v, ENT + 5, {"model": "lit"}) for k, v in (("wide", wide), ("thin", thin))}
    acc_bot.cfg = {"guards": {"order_sanity": False}}
    own_off = rt.bot_block(wide, ENT + 5, {"model": "lit"})
    acc_bot.cfg = {}
    check("f. the switch: guards copy_order_sanity false = the old behavior (copies take them); the bot's own order_sanity off = "
          "no copy check either", off == {"wide": None, "thin": None} and own_off is None, (off, own_off))


def make_adapter(tmp, clock):
    fake = _FakeNT(os.path.join(tmp, "NinjaTrader 8"))
    cfg = {"nt_account": "Sim102", "nt_folder": os.path.dirname(fake.inc), "nt_state_path": os.path.join(tmp, "st.json"),
           "nt_audit_log": os.path.join(tmp, "oif.log"), "params": {"max_micros": 40, "flat_mod": 955}, "model": "lit",
           "nt_session_from": 120}
    ad = NinjaTraderAdapter(cfg, clock=clock)
    ad._sleep = lambda s: fake.process()
    ad._alert_fn = lambda text: None
    return ad


def part_c(tmp):
    keep_bot = getattr(LV, "BOT", None)
    try:
        LV.BOT = None
        clock = Clock(ts(2026, 10, 21, 10, 0))
        ad = make_adapter(tempfile.mkdtemp(prefix="xg_nt_", dir=tmp), clock)
        r = ad.send({"sym": "NQ", "side": "exit", "reason": "KILL SWITCH", "entry_t": None})   # Account.kill / AccountB.kill's route
        g1 = ad._gate("entry")
        clock.t = ts(2026, 10, 21, 17, 30)                       # same trading day (before the 18:00 ET roll)
        g2 = ad._gate("entry")
        check("c. an account-scoped kill (the remote flatten's close of an extra account / account B) refuses entries for the rest "
              "of that trading day", r.get("ok") is not False and ad.killed and "kill switch" in str((g1 or {}).get("error"))
              and "kill switch" in str((g2 or {}).get("error")), (r, g1, g2, ad.killed_day))
        clock.t = ts(2026, 10, 21, 18, 5)                        # 18:05 ET = the next trading day
        g3 = ad._gate("entry")
        check("c. ...and lapses on the next trading day (18:00 ET roll): was refused until the next process restart",
              not ad.killed and "kill switch" not in str((g3 or {}).get("error")), (g3, ad.killed, ad.killed_day))
        # the bot's own kill switch on (LiveBot.kill): the account-scoped kill stays
        clock.t = ts(2026, 10, 22, 10, 0)
        ad2 = make_adapter(tempfile.mkdtemp(prefix="xg_nt2_", dir=tmp), clock)
        ad2.send({"sym": "NQ", "side": "exit", "reason": "KILL SWITCH", "entry_t": None})

        class _B:
            kill = True
        LV.BOT = _B()
        clock.t = ts(2026, 10, 23, 10, 0)
        g4 = ad2._gate("entry")
        LV.BOT = None
        check("c. the bot's own kill switch on (the owner's HOLD TO KILL): the account kill never lapses",
              ad2.killed and "kill switch" in str((g4 or {}).get("error")), (g4, ad2.killed))
        # a global kill (the owner's own kill on the primary) never lapses here
        clock.t = ts(2026, 10, 22, 10, 0)
        ad3 = make_adapter(tempfile.mkdtemp(prefix="xg_nt3_", dir=tmp), clock)
        ad3.send({"sym": "NQ", "side": "exit", "reason": "KILL SWITCH", "scope": "global", "entry_t": None})
        clock.t = ts(2026, 10, 26, 10, 0)
        g5 = ad3._gate("entry")
        check("c. a global kill (FLATTENEVERYTHING) never lapses", ad3.killed and ad3.killed_day is None
              and "kill switch" in str((g5 or {}).get("error")), (g5, ad3.killed, ad3.killed_day))
        # lead red-team nit: only a LATER trading day lifts it; a clock stepping back across 18:00 ET (a kill at 18:00:05, then
        # 17:59:55) is an EARLIER trading day and keeps the kill
        clock.t = ts(2026, 10, 22, 18, 0) + 5
        ad5 = make_adapter(tempfile.mkdtemp(prefix="xg_nt5_", dir=tmp), clock)
        ad5.send({"sym": "NQ", "side": "exit", "reason": "KILL SWITCH", "entry_t": None})
        clock.t = ts(2026, 10, 22, 18, 0) - 5
        g6 = ad5._gate("entry")
        check("c. a clock stepping back across 18:00 ET (kill 18:00:05, then 17:59:55) keeps the account kill (only a LATER day lifts it)",
              ad5.killed and ad5.killed_day == "2026-10-23" and "kill switch" in str((g6 or {}).get("error")), (g6, ad5.killed, ad5.killed_day))
        # the adapter's own poll tick lifts a lapsed account kill too (status / readers stop showing 'killed')
        clock.t = ts(2026, 10, 22, 11, 0)
        ad4 = make_adapter(tempfile.mkdtemp(prefix="xg_nt4_", dir=tmp), clock)
        ad4.send({"sym": "NQ", "side": "exit", "reason": "KILL SWITCH", "entry_t": None})
        clock.t = ts(2026, 10, 23, 9, 0)
        ad4.tick()
        check("c. the adapter's poll tick lifts an account kill of an earlier trading day", not ad4.killed and ad4.killed_day is None,
              (ad4.killed, ad4.killed_day))
    finally:
        LV.BOT = keep_bot


def part_d(tmp):
    """d. _hedge_first alone (a recorder in place of LiveBot._hedge_clear): only an entry some account may take starts the close"""
    d0 = tempfile.mkdtemp(prefix="xg_hf_", dir=tmp)
    calls = []
    bot = types.SimpleNamespace(cfg={"guards": {"clock": False}}, state={}, kill=False, _no_entries_day=None, ledger=[], accts=None,
                                state_path=os.path.join(d0, "live_state.json"), _note_error=lambda t: None, _log=lambda k, t: None,
                                _hedge_clear=lambda ent, sym, now: calls.append(int(now)) or True)
    r = MA.AccountRouter.__new__(MA.AccountRouter)
    r.bot, r.accounts, r._kill, r.state_path, r.mx, r.parallel, r.adapter_factory = bot, [], False, None, threading.RLock(), False, None
    r.others_opposite = lambda d, a: "ATLAS holds SHORT on another account"
    acc = types.SimpleNamespace(seen=set(), entry_block=lambda now: None)

    def run(now, entry_block=None, tf="1m", over=None):
        calls.clear()
        ent = {"entry_t": ENT, "dir": 1, "tf": tf, "entry": 25020.0, "stop": 25000.0, "target": 25100.0, "qty": 2, **(over or {})}
        r._hedge_first([acc], {"state": {"model": "lit", "position": ent}, "sym": "NQ", "now": int(now), "secs": 300,
                               "start": ENT - 3600, "entry_block": entry_block})
        return len(calls)
    got = {"on time": run(ENT + 5)}
    entry_pause.set_pause("tomorrow", now=ENT + 5, path=entry_pause.path_for(bot))
    got["paused"] = run(ENT + 5)
    entry_pause.clear(path=entry_pause.path_for(bot))
    bot._no_entries_day = trading_day(ENT + 5)
    got["remote flatten day"] = run(ENT + 5)
    bot._no_entries_day = None
    got["1m 120 s late"] = run(ENT + 120)
    got["feed stale"] = run(ENT + 5, entry_block="feed stale")
    got["5m 12 min late"] = run(ENT + 300 + 720, tf="5m")
    got["5m on time"] = run(ENT + 300 + 30, tf="5m")
    got["150-pt stop"] = run(ENT + 5, over={"stop": 24870.0, "target": 25400.0})
    got["0.5R target"] = run(ENT + 5, over={"target": 25030.0})
    check("d. _hedge_first: an entry no account may take (paused, remote-flatten day, 1m 120 s late, feed stale, 5m 12 min late, and "
          "since 12-17 a 150-pt stop / a 0.5R target) never starts the ATLAS / BLITZ close; on time it does, as before",
          got == {"on time": 1, "paused": 0, "remote flatten day": 0, "1m 120 s late": 0, "feed stale": 0, "5m 12 min late": 0,
                  "5m on time": 1, "150-pt stop": 0, "0.5R target": 0}, got)
    pres = types.SimpleNamespace(cfg={"guards": {"clock": False, "presence_required": True, "combined_loss": True}}, state={},
                                 kill=False, _no_entries_day=None, ledger=[], state_path=os.path.join(d0, "p", "live_state.json"),
                                 _note_error=lambda t: None, acct_b=None, day_pnl_routed=lambda: -1600.0)   # the 50K lost $1,600 today
    rp = MA.AccountRouter.__new__(MA.AccountRouter)
    rp.bot, rp._kill = pres, False
    os.makedirs(os.path.dirname(pres.state_path), exist_ok=True)
    from engine import guards as G
    own = G._owner_blocks(pres, G.config(pres), ENT + 5)          # what the 50K's own entry guard sees with these switches ON
    b0 = rp.bot_block({"entry_t": ENT, "dir": 1, "tf": "1m"}, ENT + 5, {"model": "lit"})
    entry_pause.set_pause("tomorrow", now=ENT + 5, path=entry_pause.path_for(pres))
    b1 = rp.bot_block({"entry_t": ENT, "dir": 1, "tf": "1m"}, ENT + 5, {"model": "lit"})
    entry_pause.clear(path=entry_pause.path_for(pres))
    check("d. combined_loss ON + the 50K down $1,600 (and presence ON): the 50K's own guard blocks, the extra accounts do NOT (that cap "
          "covers LIT's account + account B only); they still take the owner's pause",
          any("combined daily cap" in x for x in own) and any("check-in" in x for x in own) and b0 is None and "paused by you" in str(b1),
          (own, b0, b1))


def part_e(tmp):
    """e. end to end: ATLAS short on the Rapid EOD 25K, an extra paper account (+ the Rapid's own LIT lane) wants LIT long"""
    from engine import rapid
    from tests.test_rapid25 import blk25

    def world(case, late, over=None):
        d0 = tempfile.mkdtemp(prefix=f"xg_e_{case}_", dir=tmp)
        now = ENT + late
        MA.ADAPTER_FACTORY = None
        b = LiveBot()
        b.clock = Clock(now)
        b.state_path = os.path.join(d0, "live_state.json")
        cfg = {"sym": "NQ", "tf": "5m", "adapter": "paper", "model": "lit", "params": {"max_micros": 40, "flat_mod": 955},
               "accounts_parallel": False, "account_b": None, "account_c": None, "fleet": None, "rapid": blk25(),
               "accounts": [{"id": "x1", "name": "Extra paper", "adapter": "paper", "preset": "mffu_builder_50k", "mode": "normal"}],
               "guards": {"clock": False, "startup_reconcile": False}}
        r = b.start(cfg, spawn=False)
        assert r.get("ok"), r
        ls = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8")).get("lit_sizing") or {}
        b._lit_sizing = {**ls, "mode": "normal"}
        b.started_at = ENT - 3 * 3600
        A = b.acct_r
        assert isinstance(A, rapid.RapidAtlas), A
        tb = ENT - 900                      # ATLAS went SHORT 15 min before LIT's long
        A.open_t = tb
        A.prov[tb] = {"key": "macd_sweep", "short": "MACD", "qty": 3, "dir": -1, "entry": 25040.0, "stop": 25050.0,
                      "target": 25010.0, "t": tb, "risk_pts": 10.0, "day": "2026-10-21"}
        A.ledger.append({"t": tb, "sym": "NQ", "side": "sell", "qty": 3, "entry_t": tb, "result": {"ok": True}})
        if case == "pause":
            entry_pause.set_pause("tomorrow", now=now, path=entry_pause.path_for(b))
        pos = {"entry_t": ENT, "dir": 1, "qty": 4, "entry": 25020.0, "stop": 24990.0, "stop0": 24990.0, "target": 25120.0,
               "risk_pts": 30.0, "be": False, "tf": "1m", **(over or {})}
        b.state = {"model": "lit", "position": pos, "lit": {}, "strategy": {"params": {"max_per_day": 1}}}
        b._route_signals({"trades": [], "events": []}, "NQ", now, 300)
        ex = [x.get("reason") for x in A.ledger if x.get("side") == "exit"]
        alarms = [str(x.get("text") or "") for x in list(b.log) if "HEDGE BLOCKED" in str(x.get("text") or "")]
        try:
            entry_pause.clear(path=entry_pause.path_for(b))
        except Exception:  # noqa: BLE001
            pass
        return {"atlas_open": A.open_t == tb, "exits": ex, "alarms": len(alarms)}
    on = world("none", 5)
    check("e. on time: ATLAS's short on the Rapid is closed at market first (HEDGE), as before", not on["atlas_open"] and "HEDGE" in on["exits"], on)
    pz = world("pause", 5)
    lt = world("none", 120)
    check("e. the owner's pause / a 1m entry 120 s late: ATLAS's short is NOT closed (no HEDGE row, no 'HEDGE BLOCKED' alarm) for an "
          "entry no account takes", pz == {"atlas_open": True, "exits": [], "alarms": 0} and lt == {"atlas_open": True, "exits": [], "alarms": 0},
          (pz, lt))
    wd = world("none", 5, over={"stop": 24870.0, "stop0": 24870.0, "target": 25400.0, "risk_pts": 150.0})
    check("e. a 150-pt-stop LIT long (refused on the 50K and, since 12-17, on every copy): ATLAS's short on the Rapid is NOT closed",
          wd == {"atlas_open": True, "exits": [], "alarms": 0}, wd)


def part_f(tmp):
    """f. end to end (owner YES 12-17): LIT signals the bot's own account refuses for their stop / reward are skipped on the copies"""
    wide = {"stop": 24870.0, "stop0": 24870.0, "target": 25400.0, "risk_pts": 150.0}
    thin = {"target": 25030.0}
    w = run_case(tmp, "none", pos_over=wide)
    t = run_case(tmp, "none", pos_over=thin)
    check("f. a 150-pt stop: the 50K refuses it and the extra account skips it too (was: the copy took it, sized on its own stop)",
          w[:2] == (0, 0) and "stop 150.0 pts away" in w[2] and "LIT's own order check" in w[2], w)
    check("f. a 0.5R target: refused on the 50K and skipped on the extra account", t[:2] == (0, 0) and "0.50R" in t[2], t)
    ok = run_case(tmp, "none")
    check("f. a normal 20-pt / 4R LIT signal still routes on both", ok[:2] == (1, 1), ok)
    old = run_case(tmp, "none", pos_over=wide, guards_over={"copy_order_sanity": False})
    check("f. guards copy_order_sanity false: the old behavior (the 50K refuses, the extra account takes it)", old[:2] == (0, 1), old)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_xguards_")
    saved = {k: os.environ.get(k) for k in (LIVE_ENV, "LE_LIT_LEARNING", "NINJATRADER_ACCOUNT", "NINJATRADER_FOLDER")}
    try:
        for k in (LIVE_ENV, "NINJATRADER_ACCOUNT", "NINJATRADER_FOLDER"):
            os.environ.pop(k, None)
        os.environ["LE_LIT_LEARNING"] = os.path.join(tmp, "no_learning.json")
        for f in (part_ab, part_c, part_d, part_e, part_f):
            try:
                f(tmp)
            except Exception as e:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                check(f"{f.__name__} raised", False, f"{e.__class__.__name__}: {e}")
    finally:
        MA.ADAPTER_FACTORY = None
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nextra guards: {sum(RES)}/{len(RES)}", "ALL PASS" if all(RES) else "FAILED")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
