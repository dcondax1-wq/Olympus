"""POSEIDON eval lane (w1211 of-live 2026-12-11): order flow's HC / DF on ONE MFFU eval account (research/evalplan/PLAN.md step 2:
Zlarior 25K #2), inside the bot server, on the SAME NinjaTrader account as its LIT (+ ATLAS combo) lane. BUILT, OFF BY DEFAULT.

ON / OFF: the owner's own switch file data/poseidon_eval.json, written ONLY by
    python -X utf8 -m engine.poseidon_eval --on --account "<the 25K #2's NinjaTrader Name>"   (he types I ACCEPT LIVE RISK)
    python -X utf8 -m engine.poseidon_eval --off
    python -X utf8 -m engine.poseidon_eval --status
Claude never writes it. No file (or on false) = OFF = no lane object exists = the bot is exactly today's. Test harnesses: the start
cfg's "poseidon" block, honoured only when the bot is not the real one (state_path != the real state file).

The signal: engine/of_lane.hd_step (the order-flow lane's runner, its own BELOW_NORMAL process, so the server never summarizes
ticks) decides HC / DF bar by bar (engine/of_hc = engine/of_candidates, FROZEN, bar-for-bar parity tests/test_of_hc.py) and leaves
data/poseidon_signal.json. This lane only READS that tiny file: a signal older than SIGNAL_MAX_S after its bar close, from
another day, or already seen is never traded (never chased). No runner (the Sim lane OFF) = no signal = no trade.

Guards (any one = not routed, logged in plain words): switch / account / kill / the owner's pause / the account disabled or locked
today | ONE position on the account: this lane, the account's LIT lane, its ATLAS combo lane, any NinjaTrader position or working
bracket on it, a LIT entry pending this poll | quiet days only (no entry once LIT or ATLAS entered on the account today; PLAN.md) |
no hedging: any NQ position on ANY account in the opposite direction (unreadable = refused) | Tier-1 news (the account's own news
window) | the CME entry cut (15:55, 15 min before an early close) | 1 a day, 3 a week | PLAN.md's stop rule: this lane's own sum on
the account <= -$300, or 10 eval trades with <= 2 won, or the account's room under $400 | size: risk_usd ($100 = PLAN.md step 2)
and at most 40% of the room (the owner's eval sizing room_f 0.4), 1 micro's stop-out above that = skip, max_micros.
Exits: the adapter's OCO bracket (stop = the rule's stop, ONE target 2R from the actual fill), the adapter's flat time (15:55 /
early close), kill / phone FLATTEN close it. Its closes join the account's book (engine/multi_account.Account.sharers): one
balance, one trailing floor, one day $.
Priority LIT > ATLAS > POSEIDON (it is the lowest): LIT entering ITS account (multi_account.sharers -> yield_to_lit any side),
LIT entering the other side on ANY account (live._hedge_clear), and ATLAS entering (account_b._c_yield: its account any side,
another account the other side) all close POSEIDON at market FIRST and route only once that close is confirmed;
multi_account.others_opposite sees it as a holder (prov). Not wired: BLITZ and fleet followers (both off today; POSEIDON's own
entry refuses when any account holds the other side).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
SWITCH, SIGNAL = "poseidon_eval.json", "poseidon_signal.json"
TAG = "p"                         # its NinjaTrader order-file tag: "<account id>p_"
SIGNAL_MAX_S = 75                 # act only within 75 s of the signal bar's close (the rule enters at the next bar's open)
DEFAULTS = {"risk_usd": 100.0, "max_micros": 3, "rules": ["HC", "DF"], "quiet_days": True, "max_per_day": 1, "max_per_week": 3,
            "room_f": 0.4, "stop_sum_usd": -300.0, "stop_n": 10, "stop_won_max": 2, "min_room_usd": 400.0}
PV, COMM, TICK = 2.0, 1.90, 0.25
LABEL = "POSEIDON"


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
    from .fsutil import replace as _fs_replace           # retried: Windows / OneDrive lock the target a moment
    _fs_replace(tmp, p)


def _day(t) -> str:
    return dt.datetime.fromtimestamp(int(t), ET).strftime("%Y-%m-%d")


def _week(day: str) -> str:
    y, w, _ = dt.date.fromisoformat(day).isocalendar()
    return f"{y}-W{w:02d}"


# ------------------------------------------------------------------------------------------------ the owner's switch
def read_switch(root: str | None = None) -> dict:
    d = _rj(os.path.join(root or ROOT, "data", SWITCH))
    return d if isinstance(d, dict) and d.get("on") is True and str(d.get("account") or "").strip() else {}


def set_on(account: str, phrase: str, root: str | None = None, risk_usd: float | None = None) -> dict:
    """The owner's switch ON for one NinjaTrader account Name. Refused without the exact typed live phrase."""
    from .go import LIVE_PHRASE, typed_phrase
    if typed_phrase(phrase) != LIVE_PHRASE:
        return {"ok": False, "error": "the live phrase was not typed: nothing switched on"}
    nm = str(account or "").strip()
    if not nm or any(c in nm for c in ";\r\n"):
        return {"ok": False, "error": "no account Name given"}
    day = dt.datetime.now(ET).strftime("%Y-%m-%d")
    blk = {"on": True, "account": nm, "set": day, "phrase_typed": day,
           "risk_usd": float(risk_usd) if risk_usd else DEFAULTS["risk_usd"]}
    _wj(os.path.join(root or ROOT, "data", SWITCH), blk)
    return {"ok": True, "text": f"POSEIDON ON for {nm}: HC / DF, ${blk['risk_usd']:,.0f} risk a trade (max 40% of the room), "
                                f"quiet days only, 1 a day / 3 a week. Off any time: python -X utf8 -m engine.poseidon_eval --off"}


def set_off(root: str | None = None) -> dict:
    p = os.path.join(root or ROOT, "data", SWITCH)
    d = _rj(p) or {}
    _wj(p, {**(d if isinstance(d, dict) else {}), "on": False, "off": dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M ET")})
    return {"ok": True, "text": "POSEIDON OFF: no new trades (an open one keeps its stop, target and the 15:55 close)."}


# ------------------------------------------------------------------------------------------------ the signal (of_lane writes it)
def write_signal(root: str, sig: dict):
    """engine/of_lane.hd_step: the day's HC / DF decision for the eval lane. Never raises."""
    try:
        _wj(os.path.join(root, "data", SIGNAL), sig)
    except Exception:  # noqa: BLE001
        pass


def read_signal(root: str, now: float) -> dict | None:
    s = _rj(os.path.join(root, "data", SIGNAL))
    if not isinstance(s, dict) or s.get("day") != _day(now):
        return None
    try:
        age = int(now) - (int(s["t_sig"]) + 300)
        if not (0 <= age <= SIGNAL_MAX_S) or int(s["d"]) not in (1, -1):    # never before its bar closed, never chased
            return None
        float(s["stop"])
    except (KeyError, TypeError, ValueError):
        return None
    return s


# ------------------------------------------------------------------------------------------------ the lane
class PoseidonLane:
    combo_lane = False

    def __init__(self, bot, acc, spec: dict, adapter_factory=None):
        self.bot, self.acc_id, self.name = bot, acc.id, acc.name
        self.spec = {**DEFAULTS, **{k: v for k, v in (spec or {}).items() if v is not None}}
        self.label = f"{LABEL} on {acc.name}"
        sp = getattr(bot, "state_path", None) or os.path.join(ROOT, "data", "live_state.json")
        self.root = getattr(bot, "_poseidon_root", None) or (ROOT if self._real() else os.path.dirname(sp))
        self.path = os.path.join(os.path.dirname(sp), f"poseidon_state_{acc.id}.json")
        S = _rj(self.path) or {}
        self.trades = list(S.get("trades") or [])
        self.closes = [list(c) for c in S.get("closes") or []]       # [day, t, pnl, "poseidon", rule] (the account's book)
        self.seen = set(S.get("seen") or [])
        self.problem = None
        self.adapter = None
        try:
            ln = self.lane()
            c = bot.accts.adapter_cfg(ln)
            t = f"{acc.id}{TAG}"
            cfg = {**c, "nt_file_tag": t + "_", "nt_state_path": os.path.join(os.path.dirname(c["nt_state_path"]), f"ninjatrader_state_{t}.json"),
                   "nt_audit_log": os.path.join(os.path.dirname(c["nt_audit_log"]), f"ninjatrader_oif_{t}.log")}
            cfg["params"] = {**(cfg.get("params") or {}), "max_micros": min(int(self.spec["max_micros"]),
                                                                            int((cfg.get("params") or {}).get("max_micros", 40) or 40))}
            from . import multi_account as _ma
            if adapter_factory is not None:
                self.adapter = adapter_factory(cfg)
            elif getattr(_ma, "ADAPTER_FACTORY", None) is not None:      # test harnesses only (the extra accounts' own hook)
                self.adapter = _ma.ADAPTER_FACTORY(self, cfg)
            else:
                from .live import ADAPTERS
                self.adapter = ADAPTERS[cfg.get("adapter") or "ninjatrader"](cfg)
            if getattr(self.adapter, "disabled", None):
                self.problem = str(self.adapter.disabled)
        except Exception as e:  # noqa: BLE001
            self.problem = f"adapter not built: {e.__class__.__name__}: {e}"

    # ---- plumbing
    def _real(self) -> bool:
        try:
            from .live import STATE_PATH
            return getattr(self.bot, "state_path", None) == STATE_PATH
        except Exception:  # noqa: BLE001
            return False

    def lane(self):
        ac = getattr(self.bot, "accts", None)
        return next((a for a in (getattr(ac, "accounts", None) or []) if a.id == self.acc_id), None)

    def log(self, kind, msg):
        try:
            self.bot._log(kind, f"{self.label}: {msg}")
        except Exception:  # noqa: BLE001
            pass

    def save(self):
        try:
            _wj(self.path, {"trades": self.trades[-200:], "closes": self.closes[-500:], "seen": sorted(self.seen)[-60:]})
        except Exception:  # noqa: BLE001
            pass

    @property
    def open_t(self):
        o = next((t for t in self.trades if t.get("status") in ("sending", "open")), None)
        return int(o["entry_t"]) if o else None

    def closing_open(self) -> bool:
        return False

    @property
    def prov(self) -> dict:
        """{entry_t: {"dir"}} of the open trade (engine/multi_account.others_opposite reads the side this way)."""
        o = next((t for t in self.trades if t.get("status") in ("sending", "open")), None)
        return {int(o["entry_t"]): {"dir": int(o["d"])}} if o else {}

    def yield_to_lit(self, d: int, sym: str, now: int, px=None, any_side: bool = False) -> bool:
        """engine/multi_account (LIT's entry on this account, LIT has priority): POSEIDON's position here is closed at market
        first; True = LIT may route now (flat, or the close confirmed). A close not confirmed yet = False (LIT waits and asks
        again next poll; the exit is re-sent at most every 20 s). Never raises."""
        try:
            from .ninjatrader import OPEN_STATUSES
            self._sync(now)
            o = next((t for t in self.trades if t.get("status") in ("sending", "open")), None)
            working = [lg for lg in (getattr(self.adapter, "legs", None) or []) if lg.get("status") in OPEN_STATUSES]
            if o is None and not working:
                return True
            if o is not None and not any_side and int(o.get("d") or 0) == int(d):
                return True                                  # the same side on another account: no hedge, nothing to close
            if o is not None and int(now) - int(o.get("yield_sent") or 0) >= 20:
                o["yield_sent"] = int(now)
                r = self.adapter.send({"side": "exit", "sym": sym or "NQ", "qty": int(o.get("filled") or o.get("qty") or 1),
                                       "reason": "LIT has priority on this account", "entry_t": int(o["entry_t"])})
                self.log("risk", f"Zlarior (LIT) enters this account: POSEIDON's {o.get('rule')} closed at market first "
                                 f"({'sent' if r.get('ok') else r.get('error')})")
                self._sync(now)
            self.save()
            return self.open_t is None and not [lg for lg in (getattr(self.adapter, "legs", None) or [])
                                                 if lg.get("status") in OPEN_STATUSES]
        except Exception as e:  # noqa: BLE001
            self.log("error", f"close for LIT failed: {e.__class__.__name__}: {e}")
            return False

    def entries_today(self, day: str) -> int:
        return sum(1 for t in self.trades if t.get("day") == day and t.get("status") in ("sending", "open", "closed", "unknown")
                   and (t.get("filled") or t.get("status") != "closed"))

    # ---- one tick a poll
    def tick(self, sym, now):
        if self.adapter is None:
            return
        try:
            if callable(getattr(self.adapter, "tick", None)):
                self.adapter.tick()
            self._sync(now)
            killed = bool(getattr(self.bot, "kill", False)) or bool(getattr(self.bot.accts, "killed", lambda: False)())
            if killed and self.open_t is not None:
                r = self.adapter.kill(scope="account")
                self.log("risk", f"kill switch: closed ({'confirmed' if r.get('ok') else r.get('error')})")
                self._sync(now)
            if (read_switch() if self._real() else None) or self._harness_on():
                self.entry(sym, now, killed)
        except Exception as e:  # noqa: BLE001
            self.log("error", f"failed this poll: {e.__class__.__name__}: {e} (LIT is not affected)")
        finally:
            self.save()

    def _harness_on(self) -> bool:
        return (not self._real()) and harness_ok(self.bot) and isinstance((getattr(self.bot, "cfg", None) or {}).get("poseidon"), dict) \
            and (self.bot.cfg["poseidon"].get("on") is True)

    def _sync(self, now):
        """Open trades vs the adapter: the real fill, then the exit (stop / target fill, else the last price) and $ after costs."""
        ad = self.adapter
        live = {int(lg["entry_t"]): lg for lg in (getattr(ad, "legs", None) or []) if lg.get("entry_t") is not None}
        hist = list(getattr(ad, "history", None) or [])
        for tr in self.trades:
            if tr.get("status") not in ("sending", "open"):
                continue
            lg = live.get(int(tr["entry_t"]))
            if lg is not None:
                tr["status"] = "open"
                for k in ("entry_id", "stop_id", "target_id"):
                    tr[k] = lg.get(k)
                if lg.get("filled"):
                    tr["filled"], tr["fill_px"] = int(lg["filled"]), lg.get("fill_px")
                continue
            h = next((x for x in reversed(hist) if int(x.get("entry_t") or 0) == int(tr["entry_t"])), None)
            if h is None and not tr.get("entry_id"):
                tr.update(status="unknown", why="the adapter holds no such order (never resent)")
                continue
            if h is not None and h.get("filled"):
                tr["filled"], tr["fill_px"] = int(h["filled"]), h.get("fill_px")
            if not tr.get("filled"):
                tr.update(status="closed", why=(h or {}).get("closed") or "entry never filled", pnl=0.0, exit_t=int(now))
                continue
            ex, why = None, (h or {}).get("closed") or "closed"
            for k, nm in (("stop_id", "stop"), ("target_id", "target")):
                o = ad.read_order(tr[k]) if tr.get(k) and callable(getattr(ad, "read_order", None)) else None
                if o and o.get("state") == "FILLED" and o.get("avg"):
                    ex, why = float(o["avg"]), nm
            est = False
            if ex is None:                           # a market close (15:55 / kill / LIT priority): the bot's last price, marked est
                try:
                    lp = (getattr(self.bot, "state", None) or {}).get("price")
                except Exception:  # noqa: BLE001
                    lp = None
                ex, est = float((h or {}).get("exit_px") or lp or tr["fill_px"]), True
            q = int(tr["filled"])
            pnl = round((ex - float(tr["fill_px"])) * tr["d"] * q * PV - COMM * q, 2)
            tr.update(status="closed", exit_px=ex, exit_est=est, why=why, pnl=pnl, exit_t=int(now))
            self.closes.append([tr["day"], int(now), pnl, "poseidon", tr.get("rule")])
            self.log("system", f"{tr.get('rule')} closed ({why}): {'+' if pnl >= 0 else '-'}${abs(pnl):,.0f}")

    # ---- the guards (pure reads; the first reason wins the log)
    def stop_rule(self, room) -> str | None:
        own = [c for c in self.closes]
        s = sum(float(c[2]) for c in own)
        if s <= float(self.spec["stop_sum_usd"]):
            lim = float(self.spec["stop_sum_usd"])
            return (f"PLAN.md stop rule: POSEIDON's sum on this account {'-' if s < 0 else ''}${abs(s):,.0f} <= "
                    f"{'-' if lim < 0 else ''}${abs(lim):,.0f}")
        done = [t for t in self.trades if t.get("status") == "closed" and t.get("filled")]
        if len(done) >= int(self.spec["stop_n"]) and sum(1 for t in done[:int(self.spec["stop_n"])] if (t.get("pnl") or 0) > 0) \
                <= int(self.spec["stop_won_max"]):
            return f"PLAN.md stop rule: {self.spec['stop_won_max']} or fewer won of the first {self.spec['stop_n']} eval trades"
        if room is not None and room < float(self.spec["min_room_usd"]):
            return f"PLAN.md stop rule: the account's room ${room:,.0f} is under ${float(self.spec['min_room_usd']):,.0f}"
        return None

    def account_busy(self, ln) -> str | None:
        """One position on the account: anything of LIT / ATLAS / this lane holding or working it. Unknown = busy."""
        from .ninjatrader import OPEN_STATUSES
        if self.open_t is not None:
            return "POSEIDON's earlier trade still holds the account"
        for lg in list(getattr(self.adapter, "legs", None) or []):
            if lg.get("status") in OPEN_STATUSES:
                return "a POSEIDON order is still working at NinjaTrader"
        if getattr(ln, "open_t", None) is not None:
            return "Zlarior (LIT) holds a position on this account"
        for lg in list(getattr(getattr(ln, "adapter", None), "legs", None) or []):
            if isinstance(lg, dict) and lg.get("status") in OPEN_STATUSES:
                return f"Zlarior's NinjaTrader bracket is {lg.get('status')}"
        for sh in (ln.sharers() if callable(getattr(ln, "sharers", None)) else []):
            if sh is self:
                continue
            if getattr(sh, "open_t", None) is not None:
                return f"{getattr(sh, 'label', 'ATLAS')} holds a position on this account"
            for lg in list(getattr(getattr(sh, "adapter", None), "legs", None) or []):
                if isinstance(lg, dict) and lg.get("status") in OPEN_STATUSES:
                    return f"{getattr(sh, 'label', 'ATLAS')}'s NinjaTrader bracket is {lg.get('status')}"
        st = getattr(self.bot, "state", None) or {}
        if st.get("enter_now") or st.get("position"):
            return "a Zlarior entry is pending / open on the bot this poll"
        return None

    def positions(self) -> list:
        from .of_lane import other_positions
        return other_positions(self.adapter)

    def entry(self, sym, now, killed=False):
        from . import cme_calendar as CAL
        sig = read_signal(self.root, now)
        if sig is None or sig.get("rule") not in self.spec["rules"]:
            return
        key = f"{sig['day']}|{sig['rule']}|{int(sig['t_sig'])}"
        if key in self.seen:
            return
        self.seen.add(key)
        d, stop, day = int(sig["d"]), float(sig["stop"]), sig["day"]
        head = f"{sig['rule']} {'LONG' if d == 1 else 'SHORT'} at the {dt.datetime.fromtimestamp(int(sig['t_sig']) + 300, ET):%H:%M} ET open"
        ln = self.lane()
        why = None
        if ln is None:
            why = "the account's LIT lane is not running"
        if not why and self.problem:
            why = self.problem
        if not why and killed:
            why = "kill switch"
        if not why:
            try:
                from .of_lane import paused
                why = paused(self.root, now)
            except Exception:  # noqa: BLE001
                why = None
        if not why and callable(getattr(ln, "disabled_reason", None)) and ln.disabled_reason():
            why = f"account disabled: {ln.disabled_reason()}"
        if not why and getattr(ln, "lock", None) and (ln.lock or {}).get("day") == day:
            why = f"the account is locked out today: {ln.lock.get('reason')}"
        e = dt.datetime.fromtimestamp(int(now), ET)
        if not why and (e.hour * 60 + e.minute) >= CAL.entry_cut(day, 955):
            why = "after the entry cut"
        if not why:
            why = self.account_busy(ln)
        if not why and self.spec.get("quiet_days"):
            n_l = ln.entries_today(day) if callable(getattr(ln, "entries_today", None)) else 0
            n_s = sum(sh.entries_today(day) for sh in (ln.sharers() if callable(getattr(ln, "sharers", None)) else [])
                      if sh is not self and callable(getattr(sh, "entries_today", None)))
            if n_l or n_s:
                why = f"quiet days only: {'LIT' if n_l else 'ATLAS'} already traded this account today"
        if not why and self.entries_today(day) >= int(self.spec["max_per_day"]):
            why = f"{self.entries_today(day)} POSEIDON entry today already (max {self.spec['max_per_day']})"
        if not why:
            wk = _week(day)
            n_w = sum(1 for t in self.trades if t.get("filled") and _week(t["day"]) == wk)
            if n_w >= int(self.spec["max_per_week"]):
                why = f"{n_w} POSEIDON trades this week already (max {self.spec['max_per_week']})"
        if not why:
            try:
                hit = ln.in_news(int(now)) if callable(getattr(ln, "in_news", None)) else None
            except Exception:  # noqa: BLE001
                hit = "news calendar unreadable"
            if hit:
                why = f"news blackout: {hit}"
        if not why:
            try:
                pos = self.positions()
                opp = [p for p in pos if p["dir"] == -d]
                mine = [p for p in pos if str(p["account"]).lower() == str(self.name).lower()]
                if mine:
                    why = f"NinjaTrader shows a position on {self.name}: one position per account"
                elif opp:
                    why = f"no hedging: {opp[0]['account']} holds the other side"
            except Exception as ex:  # noqa: BLE001
                why = f"NinjaTrader positions unreadable ({ex.__class__.__name__}): the hedge check fails closed"
        room = None
        if not why:
            try:
                st = ln.state(day, mode="two_week")
                room = None if st is None else float(st.get("room")) if st.get("room") is not None else None
            except Exception:  # noqa: BLE001
                room = None
            if room is None:
                why = "the account's room is unknown (eval start missing?): not traded"
        if not why:
            why = self.stop_rule(room)
        px = None
        q = 0
        if not why:
            try:                                     # the bot's own live price (as engine/account_b.mark), else the signal's
                px = (getattr(self.bot, "state", None) or {}).get("price")
                px = float(px) if px else None
            except Exception:  # noqa: BLE001
                px = None
            px = px if px is not None else (float(sig.get("model_px") or 0) or None)
            risk = None if px is None else (px - stop) * d
            if risk is None or risk <= 0:
                why = "price is already through the stop" if risk is not None else "no price"
            else:
                cap = min(float(self.spec["risk_usd"]), float(self.spec["room_f"]) * float(room))
                l1 = risk * PV + TICK * PV + COMM
                q = 0 if l1 > cap else min(int(self.spec["max_micros"]), int(cap // l1))
                if q < 1:
                    why = (f"size 0: 1 micro risks ${l1:,.0f} > ${cap:,.0f} (min of ${float(self.spec['risk_usd']):,.0f} and "
                           f"{float(self.spec['room_f']):.0%} of the ${room:,.0f} room)")
        tr = {"id": f"P|{key}", "rule": sig["rule"], "day": day, "d": d, "t_sig": int(sig["t_sig"]), "entry_t": int(sig["t_sig"]) + 300,
              "stop": stop, "est": px, "qty": q, "decided_t": int(now)}
        if why:
            tr.update(status="refused", why=why)
            self.trades.append(tr)
            self.log("risk", f"{head} NOT routed on {self.name}: {why}")
            return
        risk = (px - stop) * d
        tr.update(status="sending", target=round(px + 2.0 * risk * d, 2))
        self.trades.append(tr)
        self.save()                                                  # write-ahead: a restart never sends it twice
        act = {"side": "buy" if d == 1 else "sell", "qty": q, "stop": stop, "target": tr["target"], "entry": px, "sym": sym or "NQ",
               "entry_t": tr["entry_t"], "target_rr": 2.0, "strategy": f"{sig['rule']} ({self.label})", "who": self.label}
        res = self.adapter.send(act)
        tr["send"] = {"ok": bool(res.get("ok")), "error": res.get("error")}
        if not any(int(lg.get("entry_t") or 0) == tr["entry_t"] for lg in (getattr(self.adapter, "legs", None) or [])) and not any(
                int(h.get("entry_t") or 0) == tr["entry_t"] for h in (getattr(self.adapter, "history", None) or [])):
            tr.update(status="refused", why="adapter: " + str(res.get("error") or "not placed"))
            self.log("risk", f"{head}: the adapter refused it: {res.get('error')}")
            return
        tr["status"] = "open"
        self.log("system", f"{head}: ROUTED MARKET {q} MNQ on {self.name}, stop {stop:,.2f}, target 2R from the fill")

    def info(self) -> dict:
        done = [t for t in self.trades if t.get("status") == "closed" and t.get("filled")]
        return {"on": True, "label": self.label, "account": self.name, "trades": len(done),
                "usd": round(sum(float(c[2]) for c in self.closes), 2), "open": self.open_t is not None, "problem": self.problem}


# ------------------------------------------------------------------------------------------------ the bot's hook
def sync_and_tick(bot, sym, now):
    """engine/live: once a poll, after ATLAS's lanes. OFF (no switch, no harness block, no lane) = returns at once. Never raises."""
    try:
        lanes = getattr(bot, "poseidon", None)
        if lanes is None:
            lanes = bot.poseidon = {}
        try:
            from .live import STATE_PATH
            real = getattr(bot, "state_path", None) == STATE_PATH
        except Exception:  # noqa: BLE001
            real = False
        if real:
            sw = read_switch()
        else:
            blk = (getattr(bot, "cfg", None) or {}).get("poseidon") if harness_ok(bot) else None
            sw = blk if isinstance(blk, dict) and blk.get("on") is True else {}
        if not sw and not lanes:
            return
        accs = list(getattr(getattr(bot, "accts", None), "accounts", None) or [])
        want = next((a for a in accs if sw and str(a.name).strip() == str(sw.get("account")).strip()), None)
        for aid in list(lanes):
            x = lanes[aid]
            if (want is None or want.id != aid) and x.open_t is None:
                lanes.pop(aid, None)
                try:
                    if callable(getattr(x.adapter, "release_lock", None)):
                        x.adapter.release_lock()
                except Exception:  # noqa: BLE001
                    pass
                bot._log("system", f"{x.label}: OFF")
        if sw and want is None and getattr(bot, "_poseidon_warned", None) != sw.get("account"):
            bot._poseidon_warned = sw.get("account")
            bot._log("warn", f"POSEIDON: account '{sw.get('account')}' is not one of the bot's accounts: not started")
        if want is not None and want.id not in lanes:
            x = PoseidonLane(bot, want, {k: sw.get(k) for k in DEFAULTS if k in sw})
            lanes[want.id] = x
            bot._log("system", f"{x.label} ON: HC / DF, ${x.spec['risk_usd']:,.0f} a trade, quiet days only"
                               + (f": {x.problem}" if x.problem else ""))
        for x in list(lanes.values()):
            x.tick(sym, now)
    except Exception as e:  # noqa: BLE001
        try:
            bot._note_error(f"POSEIDON failed: {e.__class__.__name__}: {e}")
        except Exception:  # noqa: BLE001
            pass


def harness_ok(bot) -> bool:
    """w1211 botland red team: the start cfg's "poseidon" block (a test harness's switch) counts only for a bot whose state file is
    OUTSIDE this repo's data/ folder (a temp dir). A real-folder bot (the PC's, or a tool's copy) is switched only by the owner's
    data/poseidon_eval.json (set_on: the typed phrase), never by a cfg key. Never raises."""
    try:
        sp = os.path.normcase(os.path.realpath(os.path.dirname(str(getattr(bot, "state_path", "") or ""))))
        return bool(sp) and sp != os.path.normcase(os.path.realpath(os.path.join(ROOT, "data")))
    except Exception:  # noqa: BLE001
        return False


def lane_for(bot, acc_id):
    """The POSEIDON lane on this account, or None (engine/multi_account.Account.sharers)."""
    return (getattr(bot, "poseidon", None) or {}).get(acc_id)


def status(root: str | None = None) -> str:
    d = _rj(os.path.join(root or ROOT, "data", SWITCH)) or {}
    return (f"POSEIDON eval lane: {'ON for ' + str(d.get('account')) if d.get('on') is True else 'OFF'}"
            + (f", ${float(d.get('risk_usd') or DEFAULTS['risk_usd']):,.0f} a trade" if d.get("on") is True else "")
            + ". Signals come from the order-flow lane's runner (engine/of_lane, Sim lane ON).")


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="engine.poseidon_eval", description="POSEIDON (order flow HC / DF) on ONE eval account; OFF by default")
    ap.add_argument("--on", action="store_true")
    ap.add_argument("--off", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--account")
    ap.add_argument("--risk", type=float)
    a = ap.parse_args(argv)
    if a.on:
        try:
            phrase = input(" Type  I ACCEPT LIVE RISK  then Enter (anything else stops here, nothing switched on): ")
        except EOFError:
            phrase = ""
        r = set_on(a.account or "", phrase, risk_usd=a.risk)
        print(r.get("text") or r.get("error"))
        return 0 if r.get("ok") else 1
    if a.off:
        print(set_off()["text"])
        return 0
    print(status())
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
