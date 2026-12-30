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
                 that) and, when NinjaTrader's cash moved too, within $10 + $5 x qty of the cash change (a realized $ reset
                 leaves the cash alone). The row must be written in a later second than the FLAT and show a changed realized $.
                 LE_BarFeed.cs writes accounts.csv at most every 5 s on an account change and else once a minute (an update
                 within 5 s of the last write is dropped; while a position is open the unrealized $ writes every ~5 s), so the
                 close can take up to ~60 s to show: the booking waits up to WAIT_S. While it waits (waiting()) the lanes send
                 no model exit / safety flatten for that entry (the account is already flat; a CLOSEPOSITION then could close
                 a trade the owner opened by hand in that minute) and book nothing else for it.
  "mark"         the market price when the close was seen (the old rule), minus commissions; pnl_est True.

Cost: watch() is dict work every poll; it reads accounts.csv (mtime-cached) only while an open position has no baseline yet, at
most once a minute. resolve() reads the position file and accounts.csv only while a hand close is being booked. Never raises.
"""
from __future__ import annotations

WAIT_S = 75.0          # after the first booking attempt, wait this long for NinjaTrader's accounts.csv to show the close
#                        (LE_BarFeed.cs: a change within 5 s of the last write waits for the 60 s timer; red team 12-01: was 20)
GUARD_S = WAIT_S + 30  # waiting() is True at most this long after the first attempt (never a stuck guard)
CASH_TOL = 10.0        # |cash change - realized change| allowed: commissions + rounding (+ CASH_TOL_Q x qty)
CASH_TOL_Q = 5.0
RETRY_S = 60.0         # baseline read retry while accounts.csv is missing / stale
MARGIN_S = 60.0        # another bot position on the account still open this close to the baseline: its close may not be in it
TOL_MIN = 100.0        # nt_realized must be within max(TOL_MIN, TOL_PTS * $2 * qty) of the market estimate
TOL_PTS = 25.0
PV = 2.0               # MNQ $ per point

NOTE = {"fill": "closed by hand at the broker: no order sent, $ from the closing fill",
        "nt_realized": "closed by hand at the broker: no order sent, $ = NinjaTrader's realized today (its change)",
        "mark": "closed by hand at the broker: no order sent, $ estimated from the market"}

NOTE_BRACKET = "closed at the broker by the stop / target while the model still had it open: $ from the exit fill"

HAND_CLOSED = "closed outside the bot"         # engine/ninjatrader.py _tick_leg: two flat polls, leftovers cancelled
BRACKET = ("stop filled", "target filled")     # engine/ninjatrader.py _tick_leg: the bracket closed the whole position
BRACKET_GRACE_S = 420.0  # a normal bracket exit is the model's exit too and is booked by it (next 5m close); only one the model
#                          has not booked this long after the fill (a stop moved by hand, a price the model never saw) is booked here


def _pv(inst) -> float:
    u = str(inst or "").upper()
    return 2.0 if u.startswith("MNQ") else 5.0 if u.startswith("MES") else 20.0 if u.startswith("NQ") else 50.0 if u.startswith("ES") else PV


def closed_leg(adapter, et_, now) -> tuple:
    """(h, reason) when the adapter retired every leg of entry et_ outside the model, else (None, None). Never raises.
      "HAND CLOSE"  the owner closed it in NinjaTrader / the Tradovate app (closed outside the bot), as before;
      "STOP (moved by hand)" / "BE" / "STOP" / "TARGET"  (day-atlasmiss, 2026-12-02) the broker's bracket closed it: the owner
                    dragged ATLAS funded's stop to breakeven at 02:30 ET, it filled there (NinjaTrader -$1), the model ran on to 8R
                    and account B kept the trade OPEN, blocking every ATLAS entry. h carries exit_fill_px, so resolve() books
                    the real fill. A stop moved by hand is booked at once; any other bracket fill only once the model has not
                    booked it BRACKET_GRACE_S after the fill (normally the model's own exit books it, unchanged).
    Several legs of one entry (minis + micros) are merged into one MNQ-equivalent leg."""
    try:
        et_ = int(et_)
        ei = lambda lg: int(lg.get("entry_t") or -1) if isinstance(lg, dict) else -1
        if any(ei(lg) == et_ for lg in list(getattr(adapter, "legs", None) or [])):
            return None, None                      # a leg of ours is still open for it
        mine = [lg for lg in list(getattr(adapter, "history", None) or []) if ei(lg) == et_]
        if not mine:
            return None, None
        h = next((lg for lg in reversed(mine) if lg.get("closed") == HAND_CLOSED), None)
        if h is not None:
            return h, "HAND CLOSE"
        if not all(lg.get("closed") in BRACKET and _num(lg.get("exit_fill_px")) is not None and _num(lg.get("fill_px")) is not None
                   and int(lg.get("filled") or 0) > 0 for lg in mine):
            return None, None
        moved = any(lg.get("stop_moved") for lg in mine)
        tmoved = any(lg.get("target_moved") for lg in mine)     # find-leak-handmove2: a target pulled in by hand, same at-once rule
        last = max(float(_num(lg.get("closed_at")) or 0) for lg in mine)
        if not (moved or tmoved) and float(now) - last < BRACKET_GRACE_S:
            return None, None
        if len(mine) == 1:
            h = dict(mine[0])
        else:
            w = [(int(lg.get("filled") or 0) * _pv(lg.get("instrument")) / PV, lg) for lg in mine]
            tot = sum(x for x, _ in w)
            h = {**mine[-1], "filled": int(round(tot)), "closed_at": int(last),
                 "fill_px": round(sum(x * float(lg["fill_px"]) for x, lg in w) / tot, 2),
                 "exit_fill_px": round(sum(x * float(lg["exit_fill_px"]) for x, lg in w) / tot, 2)}
        d = 1 if int(h.get("dir") or 1) == 1 else -1
        if moved:
            why = "STOP (moved by hand)"
        elif tmoved:
            why = "TARGET (moved by hand)"
        elif all(lg.get("exit_kind") == "TARGET" or lg.get("closed") == "target filled" for lg in mine):
            why = "TARGET"
        elif abs(float(h["exit_fill_px"]) - float(h["fill_px"])) <= 1.0:
            why = "BE"
        else:
            why = "STOP"
        h["dir"] = d
        return h, why
    except Exception:
        return None, None


def booked(adapter, et_, model, comm=None) -> tuple:
    """($, basis) of a trade its own stop / target closed: this account's real entry and exit fill, basis "fills"; the strategy's number
    (`model`), basis "model", when a leg is still open, a fill is missing or it was scaled. 2026-12-22 04:10 ET: the 50K filled MACD 13.5
    points worse than the strategy's entry, lost $112.38 and booked the strategy's -$85.90. Reads memory only, sends nothing. Never raises."""
    try:
        if comm is None:
            from .sizing import LIVE_COMM as comm
        et_ = int(et_)
        ei = lambda lg: int(lg.get("entry_t") or -1) if isinstance(lg, dict) else -1
        mine = [lg for lg in list(getattr(adapter, "history", None) or []) if ei(lg) == et_]
        if not mine or any(ei(lg) == et_ for lg in list(getattr(adapter, "legs", None) or [])):
            return model, "model"
        usd = 0.0
        for lg in mine:
            q, fill, out = int(lg.get("filled") or 0), _num(lg.get("fill_px")), _num(lg.get("exit_fill_px"))
            if lg.get("closed") not in BRACKET or lg.get("adds") or q <= 0 or fill is None or out is None or int(lg.get("exit_qty") or q) != q:
                return model, "model"
            pv = _pv(lg.get("instrument"))
            usd += q * ((1 if int(lg.get("dir") or 1) == 1 else -1) * (out - fill) * pv - float(comm) * pv / PV)
        return round(usd, 2), "fills"
    except Exception:
        return model, "model"


def note_for(reason, src) -> str:
    return NOTE[src] if reason == "HAND CLOSE" or src != "fill" else NOTE_BRACKET


def says(reason, side, q, et_hm, booked) -> str:
    """The lanes' one log line for a close the model did not make."""
    if reason == "HAND CLOSE":
        return f"you closed the {side} {q} MNQ from {et_hm} ET by hand: booked {booked}"
    return (f"the broker's {reason} closed the {side} {q} MNQ from {et_hm} ET while the model still had it open: booked {booked}")


# {NinjaTrader account (lower case): {(lane, entry_t): [first poll seen open, last poll seen open]}}: every bot position in this process
_SEEN: dict = {}


def _key(acct) -> str:
    return str(acct or "").strip().lower()


def mark_open(acct, lane, et_, now):
    """Every poll while a lane holds a bot position on that NinjaTrader account (Truth.watch does it; account C / BLITZ, which
    has no hand-close booking, calls it directly). Never raises."""
    try:
        if not acct or et_ is None:
            return
        et_, now = int(et_), float(now)
        rec = _SEEN.setdefault(_key(acct), {})
        k = (str(lane), et_)
        if k in rec:
            rec[k][1] = now
        else:
            rec[k] = [now, now]
            for kk in [kk for kk, v in rec.items() if now - v[1] > 2 * 86400]:
                rec.pop(kk, None)
    except Exception:
        pass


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


def waiting(lane, et_, now) -> bool:
    """True while that lane's (LiveBot / AccountB / Account) hand close of et_ waits for NinjaTrader's accounts.csv: the lane then
    sends no model exit / safety flatten for it and books nothing else for it. Bounded (GUARD_S). Never raises."""
    try:
        t = getattr(lane, "_hand_truth", None)
        return et_ is not None and isinstance(t, Truth) and t.waiting(et_, now)
    except Exception:
        return False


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
            mark_open(acct, self.lane, et_, now)
            if et_ in self.base or broker is None or now - self._try.get(et_, -1e18) < RETRY_S:
                return
            self._try[et_] = now
            row = _row(broker, acct, now)
            r = _num((row or {}).get("realized"))
            if r is not None and row.get("t") is not None:
                self.base[et_] = {"r": r, "t": int(row["t"]), "day": _day(row["t"]), "c": _num(row.get("cash"))}
                for old in sorted(self.base)[:-4]:
                    self.base.pop(old, None)
        except Exception:
            pass

    def _others(self, acct, et_, since) -> list:
        rec = _SEEN.get(_key(acct)) or {}
        return [k for k, v in rec.items() if k != (self.lane, int(et_)) and v[1] >= since - MARGIN_S]

    def waiting(self, et_, now) -> bool:
        """True while this entry's hand close waits for accounts.csv (bounded by GUARD_S). Never raises."""
        try:
            w0 = self._wait.get(int(et_))
            return w0 is not None and float(now) - w0 < GUARD_S
        except Exception:
            return False

    def resolve(self, broker, acct, et_, h, q, d, entry, px, adapter, now, comm=None) -> dict:
        """The $ of a hand close: {"wait": True} (accounts.csv not written since the close yet: try again next poll) or
        {"pnl", "src", "px", "why"}. Never raises (any error = the market estimate)."""
        mark = {"pnl": 0.0, "src": "mark", "px": _num(px), "why": ""}
        try:
            if comm is None:
                from .sizing import LIVE_COMM as comm
            q, d = int(_num(q) or 0), (1 if int(_num(d) or 1) == 1 else -1)
            ent, mk = _num(entry), _num(px)
            est = round(q * (d * (mk - ent) * PV - float(comm)), 2) if mk is not None and ent is not None else None
            mark["pnl"] = est if est is not None else 0.0
        except Exception as e:  # noqa: BLE001
            self._done(et_)
            return {**mark, "why": f"{e.__class__.__name__}"}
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
            # written in a LATER second than the FLAT (a row of the same second can still hold the old realized $: red team
            # 12-01, booked $0 as NinjaTrader's) and the realized $ moved (a close always moves it, by its commission at least)
            ready = r is not None and rt is not None and rt > (ft if ft is not None else b["t"]) and abs(r - b["r"]) > 1e-9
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
            c0, c1 = b.get("c"), _num((row or {}).get("cash"))
            if c0 is not None and c1 is not None and abs(c1 - c0) > 1e-9 \
                    and abs((c1 - c0) - pnl) > CASH_TOL + CASH_TOL_Q * max(q, 1):
                return {**mark, "why": f"NinjaTrader's cash moved ${c1 - c0:+,.2f}, its realized ${pnl:+,.2f} (a reset?)"}
            if est is None and not (c0 is not None and c1 is not None and abs(c1 - c0) > 1e-9):
                return {**mark, "why": "no market price to check NinjaTrader's change against"}   # never an unchecked number
            return {"pnl": pnl, "src": "nt_realized", "px": mk, "why": ""}
        except Exception as e:  # noqa: BLE001
            return {**mark, "why": f"{e.__class__.__name__}"}

    def _done(self, et_):
        try:
            et_ = int(et_)
        except Exception:
            return
        self._wait.pop(et_, None)
        self.base.pop(et_, None)
        self._try.pop(et_, None)
