"""HAND-CLOSE TRUTH (day-handclose-truth, owner 2026-12-01: "make sure your numbers are correct"). The owner closed three ATLAS EMA longs by
hand at ~09:35 ET; NinjaTrader's own realized $ was +$662 / +$333 / +$335, the bot booked "BE" +$0.21 / +$0.10 / +$0.10. A hand close is
now booked at NinjaTrader's number when the bot can prove it, else at the market when seen (an estimate, flagged as such).

Sources, best first (pnl_src on the ledger row; pnl_est stays True only for "mark"):
  "fill"         the closing fill's price, when the adapter put it on the retired leg (h["exit_fill_px"]). NinjaTrader's file bridge
                 (ATI) reports only the orders the bot placed: the owner's own Close order is never in outgoing\\, and the position
                 file just goes FLAT;0;0. So today no adapter gives it; the hook is here for one that does.
  "nt_realized"  NinjaTrader's realized $ today for that account (le_feed/accounts.csv, engine/broker_balance) NOW minus the same
                 number read while this position was open (the baseline, taken once per position by watch()). Used only when:
                 the baseline is from the same trading day and older than the close; NinjaTrader wrote accounts.csv after the
                 position went flat; no other bot position on that NinjaTrader account (any lane in this process) was open from a
                 minute before the baseline to now (exactly one bot close explains the change); and it is within
                 max($100, 25 points x $2 x qty) of the market estimate (a NinjaTrader reset or the owner's own extra trade fails
                 that). NinjaTrader writes accounts.csv within ~5 s of an account change, so the booking waits up to WAIT_S for it.
  "mark"         the market price when the close was seen (the old rule), minus commissions; pnl_est True.

Cost: watch() is dict work every poll; it reads accounts.csv (mtime-cached) only while an open position has no baseline yet, at
most once a minute. resolve() reads the position file and accounts.csv only while a hand close is being booked. Never raises.
"""
from __future__ import annotations

WAIT_S = 20.0          # after the first booking attempt, wait this long for NinjaTrader's accounts.csv to show the close
RETRY_S = 60.0         # baseline read retry while accounts.csv is missing / stale
MARGIN_S = 60.0        # another bot position on the account still open this close to the baseline: its close may not be in it
TOL_MIN = 100.0        # nt_realized must be within max(TOL_MIN, TOL_PTS * $2 * qty) of the market estimate
TOL_PTS = 25.0
PV = 2.0               # MNQ $ per point

NOTE = {"fill": "closed by hand at the broker: no order sent, $ from the closing fill",
        "nt_realized": "closed by hand at the broker: no order sent, $ = NinjaTrader's realized today (its change)",
        "mark": "closed by hand at the broker: no order sent, $ estimated from the market"}

# {NinjaTrader account: {(lane, entry_t): [first poll seen open, last poll seen open]}}: every bot position in this process
_SEEN: dict = {}


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def _day(t) -> str | None:
    try:
        from .live import trading_day
        return trading_day(int(t))
    except Exception:
        return None


def broker_for(bot):
    """The process's engine.broker_balance.Broker (one per LiveBot, shared by account B and the extras), None when off."""
    try:
        from . import broker_balance as BB
        return BB.for_bot(bot)
    except Exception:
        return None


def _row(broker, acct, now) -> dict | None:
    """This NinjaTrader account's fresh accounts.csv row (never a Sim / Playback one), None otherwise. Only its realized $ is
    used, so no plan-range check on the cash (Broker.row's default rules are the 50K's)."""
    from .broker_balance import SIM
    a = str(acct or "").strip()
    if not a or SIM.match(a):
        return None
    r = (broker.snap(int(now)).get("rows") or {}).get(a)
    return r if isinstance(r, dict) and r.get("fresh") else None


def flat_time(adapter, h) -> float | None:
    """When NinjaTrader's position file of the retired leg went FLAT (its mtime), None when unknown. One file read."""
    try:
        inst = (h or {}).get("instrument")
        pf = getattr(adapter, "position_for", None)
        if not inst or not callable(pf):
            return None
        p = pf(inst)
        if p and p.get("side") == "FLAT":
            return _num(p.get("mtime"))
    except Exception:
        pass
    return None


def describe(src, pnl, px=None) -> str:
    """'$+662 (NinjaTrader's realized)' / '$+650 (filled at 21,000.25)' / '~$+650 (estimated at 21,000.25)' for the log line."""
    if src == "nt_realized":
        return f"${pnl:+,.0f} (NinjaTrader's realized $)"
    if src == "fill":
        return f"${pnl:+,.0f} (filled at {px:,.2f})" if px is not None else f"${pnl:+,.0f} (closing fill)"
    return f"~${pnl:+,.0f} (estimated at {'?' if px is None else f'{px:,.2f}'})"


class Truth:
    """One per lane (LiveBot, AccountB, each extra Account). In memory only: after a restart the baseline is read again on the
    first poll that sees the position open (the adapter's history, which a hand close needs, is this process's only too)."""

    def __init__(self, lane: str):
        self.lane = str(lane)
        self.base: dict = {}           # entry_t -> {"r": realized $, "t": row time, "day"}
        self._try: dict = {}           # entry_t -> last baseline read attempt
        self._wait: dict = {}          # entry_t -> first booking attempt (waiting for accounts.csv)

    def watch(self, broker, acct, et_, now):
        """Every poll while this lane holds a bot position (et_). Never raises."""
        try:
            if not acct or et_ is None:
                return
            et_, now = int(et_), float(now)
            rec = _SEEN.setdefault(str(acct).strip(), {})
            k = (self.lane, et_)
            if k in rec:
                rec[k][1] = now
            else:
                rec[k] = [now, now]
                for kk in [kk for kk, v in rec.items() if now - v[1] > 2 * 86400]:
                    rec.pop(kk, None)
            if et_ in self.base or broker is None or now - self._try.get(et_, -1e18) < RETRY_S:
                return
            self._try[et_] = now
            row = _row(broker, acct, now)
            r = _num((row or {}).get("realized"))
            if r is not None and row.get("t") is not None:
                self.base[et_] = {"r": r, "t": int(row["t"]), "day": _day(row["t"])}
                for old in sorted(self.base)[:-4]:
                    self.base.pop(old, None)
        except Exception:
            pass

    def _others(self, acct, et_, since) -> list:
        rec = _SEEN.get(str(acct).strip()) or {}
        return [k for k, v in rec.items() if k != (self.lane, int(et_)) and v[1] >= since - MARGIN_S]

    def resolve(self, broker, acct, et_, h, q, d, entry, px, adapter, now, comm=None) -> dict:
        """The $ of a hand close: {"wait": True} (accounts.csv not written since the close yet: try again next poll) or
        {"pnl", "src", "px", "why"}. Never raises (any error = the market estimate)."""
        if comm is None:
            from .sizing import LIVE_COMM as comm
        q, d = int(q or 0), (1 if int(d or 1) == 1 else -1)
        ent, mk = _num(entry), _num(px)
        est = round(q * (d * (mk - ent) * PV - float(comm)), 2) if mk is not None and ent is not None else None
        mark = {"pnl": est if est is not None else 0.0, "src": "mark", "px": mk, "why": ""}
        try:
            et_ = int(et_)
            fx = _num((h or {}).get("exit_fill_px"))
            if fx is not None and ent is not None:
                self._done(et_)
                return {"pnl": round(q * (d * (fx - ent) * PV - float(comm)), 2), "src": "fill", "px": fx, "why": ""}
            b = self.base.get(et_)
            if b is None or broker is None or not acct:
                self._done(et_)
                return {**mark, "why": "no NinjaTrader baseline"}
            ft = flat_time(adapter, h)
            if ft is not None and b["t"] > ft:
                self._done(et_)
                return {**mark, "why": "baseline read after the close"}
            oth = self._others(acct, et_, b["t"])
            if oth:
                self._done(et_)
                return {**mark, "why": f"{len(oth)} other bot position(s) on the account in the window"}
            row = _row(broker, acct, now)
            r = _num((row or {}).get("realized"))
            rt = int(row["t"]) if row and row.get("t") is not None else None
            ready = r is not None and rt is not None and ((rt >= int(ft)) if ft is not None else (rt > b["t"] and abs(r - b["r"]) > 1e-9))
            if not ready:
                w0 = self._wait.setdefault(et_, float(now))
                if float(now) - w0 < WAIT_S:
                    return {"wait": True}
                self._done(et_)
                return {**mark, "why": "NinjaTrader's realized $ did not update"}
            self._done(et_)
            if _day(rt) != b["day"]:
                return {**mark, "why": "NinjaTrader's day changed since the baseline"}
            pnl = round(r - b["r"], 2)
            tol = max(TOL_MIN, TOL_PTS * PV * max(q, 1))
            if est is not None and abs(pnl - est) > tol:
                return {**mark, "why": f"NinjaTrader's change ${pnl:+,.2f} is ${abs(pnl - est):,.0f} from the market estimate"}
            return {"pnl": pnl, "src": "nt_realized", "px": mk, "why": ""}
        except Exception as e:  # noqa: BLE001
            return {**mark, "why": f"{e.__class__.__name__}"}

    def _done(self, et_):
        self._wait.pop(et_, None)
        self.base.pop(et_, None)
        self._try.pop(et_, None)
