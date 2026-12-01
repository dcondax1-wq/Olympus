"""'Your call' alert (day-tpalert 2026-12-01): ONE phone line per open trade when it is far in profit and turning.

Owner (discretionary ICT trader, phone only) closed by hand on 11-30 and 12-01 and beat the bot both times (ATLAS reached +2.6R /
+6R, then went back to the stop). Research says the far targets win on average, so the bot keeps them (no exit, no size, no
strategy change here). This only TELLS him at the right moment, so his own discretion gets used:

  rule (pre-defined, look-ahead free, per open position on ANY account / lane)
    best excursion since the entry >= +2.5R (from the entry and the INITIAL stop; 1m highs / lows from the entry bar on + the mark)
    AND a turn: the last CLOSED 5m bar closed back below the 5m EMA20 (long; above for a short) and closed after +2.5R was first
        reached, OR the open profit fell back by >= 40% of the best excursion
    -> ONE alert per trade (never twice, also after a restart: the log is the memory), quiet during the -2/+2 min Tier-1 news
       windows (it goes after them if the turn still holds), never while the trade is already closing (our own close in flight).
  "📣 ATLAS 25K long is +2.6R (+$330) and turning: your call, target 27,456."

Every alert is logged to data/tp_alerts.jsonl (time, account name, R and $ at the alert, price); when the trade closes (bot or
hand) its outcome (final $, R) is appended, so after a month: does taking the alert beat holding? (week_tiny -> the status post).
Lanes: LiveBot's own LIT trade / its combo ATLAS trade, account B / Rapid / combo25 ATLAS lanes (engine/account_b.AccountB and
subclasses), the multi_account extras' LIT copies. Read-only: this module never routes, modifies or closes anything.
Off: LE_TP_ALERT=0. Test harnesses: off unless their cfg says "tp_alert": true. Tests: python -X utf8 -m tests.test_tpalert
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_PATH = os.path.join(ROOT, "data", "tp_alerts.jsonl")
R_MIN = 2.5                    # best excursion that arms the alert
GIVEBACK = 0.40                # open profit fell back by >= 40% of the best excursion
EMA_N = 20                     # 5m EMA20
NEWS_S = 120                   # MFFU's -2 / +2 min Tier-1 window: no alert inside it
PV = 2.0                       # MNQ $ per point
PENDING_MAX_S = 4 * 86400      # an alert whose outcome is never found is closed "unknown" after this
EMOJI = "\U0001F4E3"           # 📣 (engine/msg_style E["call"])


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def _comm() -> float:
    try:
        from .sizing import LIVE_COMM
        return float(LIVE_COMM)
    except Exception:
        return 1.90


def slug(*parts) -> str:
    """A short hash for keys: an account id never reaches the log or the phone."""
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:8]


# ------------------------------------------------------------------------------------------------ the rule (pure)
def ema_turn(df5, d: int, now: int, since: int | None = None, n: int = EMA_N):
    """(bar_t, close, ema) of the last CLOSED 5m bar when it closed on the wrong side of the EMA20 (below for a long, above for a
    short) and closed after `since`; else None. Pure."""
    try:
        if df5 is None or len(df5) < n:
            return None
        tail = df5.iloc[-(n * 6):]
        closed = tail[tail["time"].astype("int64") + 300 <= int(now)]
        if len(closed) < n:
            return None
        ema = closed["close"].astype(float).ewm(span=n, adjust=False).mean()
        bt, c, e = int(closed["time"].iloc[-1]), float(closed["close"].iloc[-1]), float(ema.iloc[-1])
        if since is not None and bt + 300 <= int(since):
            return None                      # that bar closed before +2.5R was reached: not a turn from there
        return (bt, c, e) if (c < e if d == 1 else c > e) else None
    except Exception:
        return None


def best_excursion(bars, d: int, entry: float, entry_t: int, mark=None, r_pts: float | None = None):
    """(best points in the trade's favour, first time it reached R_MIN * r_pts or None). Bars from the entry bar on (time >=
    entry_t: nothing before the fill), plus the mark. Pure."""
    best, t_reach = None, None
    try:
        if bars is not None and len(bars):
            b = bars[bars["time"].astype("int64") >= int(entry_t)]
            if len(b):
                fav = (b["high"].astype(float) - entry) if d == 1 else (entry - b["low"].astype(float))
                best = float(fav.max())
                if r_pts:
                    hit = b["time"][fav >= R_MIN * r_pts - 1e-9]
                    if len(hit):
                        t_reach = int(hit.iloc[0])
    except Exception:
        pass
    m = _f(mark)
    if m is not None:
        cur = d * (m - entry)
        if best is None or cur > best:
            best = cur
    return best, t_reach


def decide(pos: dict, mark, df5, df1, now: int) -> dict | None:
    """The rule for one open position -> {"r", "best_r", "usd", "why", "price"} when it fires now, else None. Pure (no news,
    no memory: the Watch adds those)."""
    d = 1 if int(pos.get("dir") or 1) == 1 else -1
    entry, stop0, m = _f(pos.get("entry")), _f(pos.get("stop0")), _f(mark)
    if entry is None or stop0 is None or m is None:
        return None
    r_pts = abs(entry - stop0)
    if r_pts <= 0:
        return None
    best, t_reach = best_excursion(df1 if df1 is not None and len(df1) else df5, d, entry, int(pos["entry_t"]), m, r_pts)
    if best is None or best < R_MIN * r_pts - 1e-9:
        return None
    if t_reach is None:
        t_reach = int(now)                   # reached on the mark only (this poll)
    cur = d * (m - entry)
    why = None
    if best > 0 and best - cur >= GIVEBACK * best - 1e-9:
        why = "giveback"
    elif ema_turn(df5, d, now, since=t_reach) is not None:
        why = "ema"
    if why is None:
        return None
    q = int(pos.get("qty") or 0) or 1
    pv = _f(pos.get("pv")) or PV
    usd = round(q * (cur * pv - _comm()), 2)
    return {"r": round(cur / r_pts, 2), "best_r": round(best / r_pts, 2), "usd": usd, "why": why, "price": m, "r_pts": r_pts}


def message(name: str, d: int, r: float, usd: float, target=None) -> str:
    """One sentence <= 110 chars, emoji first, $, no ids: '📣 ATLAS 25K long is +2.6R (+$330) and turning: your call, target 27,456.'"""
    from . import msg_style as M
    who = M.scrub(name or "Your account", 40) or "Your account"
    side = "long" if d == 1 else "short"
    base = f"{EMOJI} {who} {side} is {r:+.1f}R ({M.usd(usd)}) and turning: your call"
    tg = M.px(target) if _f(target) is not None else ""
    s = f"{base}, target {tg}." if tg else f"{base}."
    if len(s) > M.CAP:
        s = f"{base}."
    return M.one(s)


def in_news(now: int) -> bool:
    """Inside a Tier-1 release's -2 / +2 min window (CPI, jobs, FOMC, minutes; engine/multi_account.tier1_releases). Never raises."""
    try:
        from . import multi_account as MA
        for r in MA.tier1_releases(MA.trading_day(now)):
            if r - NEWS_S <= int(now) < r + NEWS_S:
                return True
    except Exception:
        pass
    return False


# ------------------------------------------------------------------------------------------------ memory + log
class Watch:
    """The alert memory (data/tp_alerts.jsonl: alert rows, then outcome rows) and the sender. One per bot."""

    def __init__(self, path: str | None = None, send=None, clock=None, news=None):
        self.path = path or LOG_PATH
        self._send = send
        self.clock = clock or time.time
        self.news = news or in_news
        self.alerts: dict = {}               # key -> its alert row
        self.done: set = set()               # keys with an outcome row
        self.loaded = False
        self.last = None
        self.mx = threading.RLock()

    def load(self):
        if self.loaded:
            return
        self.loaded = True
        try:
            with open(self.path, encoding="utf-8") as fh:
                for ln in fh:
                    try:
                        r = json.loads(ln)
                    except ValueError:
                        continue
                    k = r.get("key")
                    if not k:
                        continue
                    if r.get("kind") == "alert":
                        self.alerts[k] = r
                    elif r.get("kind") == "outcome":
                        self.done.add(k)
        except OSError:
            pass

    def _append(self, row: dict):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, separators=(",", ":"), default=str) + "\n")
        except OSError:
            pass

    def send(self, ev: dict) -> str:
        try:
            if self._send is not None:
                return str(self._send(ev))
            from . import alert_bus
            return str(alert_bus.send_critical(ev))
        except Exception as e:  # noqa: BLE001
            return f"failed: {e.__class__.__name__}"

    def check(self, pos: dict, mark, df5, df1, now: int) -> dict | None:
        """One open position -> the alert row when it fired now (sent once), else None. Never raises."""
        with self.mx:
            try:
                self.load()
                k = pos["key"]
                if k in self.alerts or pos.get("closing"):
                    return None
                hit = decide(pos, mark, df5, df1, int(now))
                if hit is None:
                    return None
                if self.news(int(now)):
                    self.last = {"t": int(now), "key": k, "held": "news window"}
                    return None              # quiet now; the next poll after the window decides again
                d = 1 if int(pos.get("dir") or 1) == 1 else -1
                text = message(pos.get("name"), d, hit["r"], hit["usd"], pos.get("target"))
                row = {"kind": "alert", "t": int(now), "key": k, "acct": pos.get("name"), "lane": pos.get("lane"),
                       "side": "long" if d == 1 else "short", "entry_t": int(pos["entry_t"]), "entry": _f(pos.get("entry")),
                       "stop0": _f(pos.get("stop0")), "target": _f(pos.get("target")), "qty": int(pos.get("qty") or 0),
                       "price": hit["price"], "r": hit["r"], "best_r": hit["best_r"], "usd": hit["usd"], "why": hit["why"],
                       "text": text}
                if pos.get("paper"):
                    row["sent"] = "paper: not sent"
                else:
                    row["sent"] = self.send({"kind": "tp_alert", "key": f"tp:{k}", "title": text, "body": "",
                                             "notify_type": "trade_closed", "need": 1})
                self.alerts[k] = row
                self._append(row)
                self.last = {"t": int(now), "key": k, "sent": row["sent"]}
                return row
            except Exception as e:  # noqa: BLE001
                self.last = {"t": int(now), "error": f"{e.__class__.__name__}: {e}"}
                return None

    def pending(self) -> list:
        self.load()
        return [r for k, r in self.alerts.items() if k not in self.done]

    def outcome(self, key: str, usd, exit_t=None, reason=None, now=None) -> dict | None:
        """Append the trade's final $ / R once (bot or hand close). Never raises."""
        with self.mx:
            try:
                self.load()
                a = self.alerts.get(key)
                if a is None or key in self.done:
                    return None
                u = _f(usd)
                rp = abs((_f(a.get("entry")) or 0) - (_f(a.get("stop0")) or 0))
                q = int(a.get("qty") or 0) or 1
                fr = round((u / q + _comm()) / PV / rp, 2) if (u is not None and rp) else None
                row = {"kind": "outcome", "t": int(now if now is not None else self.clock()), "key": key, "acct": a.get("acct"),
                       "exit_t": int(exit_t) if exit_t else None, "reason": reason, "final_usd": u, "final_r": fr,
                       "alert_usd": a.get("usd"), "alert_r": a.get("r"),
                       "taking_beat_holding_by": round(float(a.get("usd") or 0) - u, 2) if u is not None else None}
                self.done.add(key)
                self._append(row)
                return row
            except Exception:  # noqa: BLE001
                return None


# ------------------------------------------------------------------------------------------------ the bot's open positions
def _name(acct: str, atlas: bool = False, key_sfx: str = "") -> str:
    try:
        from . import notify
        return notify.display_name({"account": acct, "body": "ATLAS" if atlas else "", "key": key_sfx}, lane=False)
    except Exception:
        return str(acct or "Your account")


def _ledger_entry(ledger, et_):
    return next((r for r in reversed(ledger or []) if r.get("side") in ("buy", "sell") and r.get("entry_t") is not None
                 and int(r["entry_t"]) == int(et_)), None) or {}


def _ledger_exit(ledger, et_, src=None):
    for r in ledger or []:
        if r.get("side") == "exit" and r.get("entry_t") is not None and int(r["entry_t"]) == int(et_) and r.get("pnl") is not None:
            if src is None or r.get("src") in (None, src):
                return r
    return None


def positions(bot) -> list:
    """Every open position of the bot's accounts / lanes, as {"key", "name", "lane", "entry_t", "dir", "entry", "stop0",
    "target", "qty", "closing", "paper"}. getattr only; never raises (a lane that fails is left out)."""
    out = []
    # LiveBot's own account: LIT's routed trade, or the combo's ATLAS trade (_open_src)
    try:
        et_ = getattr(bot, "_open_routed", None)
        paper = str((getattr(bot, "cfg", None) or {}).get("adapter") or "paper") == "paper"
        if et_ is not None:
            et_ = int(et_)
            fl = set(getattr(bot, "_flattened", None) or ())
            acct = bot._push_account() if hasattr(bot, "_push_account") else "Your account"
            src = getattr(bot, "_open_src", None)
            if src:
                pv = (getattr(bot, "_second_prov", None) or {}).get(et_) or {}
                p = {"entry": pv.get("fill") or pv.get("entry"), "stop0": pv.get("stop"), "target": pv.get("target"),
                     "dir": pv.get("dir"), "qty": getattr(bot, "_open_qty", None) or pv.get("qty"), "lane": "combo"}
                name = _name(acct, atlas=True)
                closing = et_ in fl or bool(pv.get("final")) or bool(pv.get("flat"))
            else:
                pos = (getattr(bot, "state", None) or {}).get("position") or {}
                if not pos or int(pos.get("entry_t") or -1) != et_:
                    pos = {}
                row = _ledger_entry(getattr(bot, "ledger", None), et_)
                p = {"entry": row.get("fill") or pos.get("entry") or row.get("entry"), "stop0": pos.get("stop0") or row.get("stop"),
                     "target": pos.get("target") or row.get("target"), "dir": pos.get("dir") or (1 if row.get("side") == "buy" else -1),
                     "qty": getattr(bot, "_open_qty", None) or pos.get("qty") or row.get("qty"), "lane": "lit"}
                name = _name(acct)
                closing = et_ in fl
            out.append({**p, "key": f"main:{slug(acct)}:{et_}", "name": name, "entry_t": et_, "closing": closing, "paper": paper})
    except Exception:
        pass
    # ATLAS lanes: account B (incl. the 25K SharedAtlas), each Rapid's ATLAS, the combo25 lanes on the extra Builders
    lanes = []
    try:
        lanes = [x for x in [getattr(bot, "acct_b", None)] if x is not None]
        lanes += list(bot._rapid_atlases()) if hasattr(bot, "_rapid_atlases") else []
        lanes += [x for x in (getattr(bot, "acct_x", None) or {}).values() if x is not None and x not in lanes]   # RT #57: combo25 lanes (25K #2's ATLAS)
    except Exception:
        pass
    for ab in lanes:
        try:
            et_ = getattr(ab, "open_t", None)
            if et_ is None:
                continue
            et_ = int(et_)
            pv = (getattr(ab, "prov", None) or {}).get(et_) or {}
            cl = pv.get("closing") or {}
            label = str(getattr(ab, "label", "") or "ATLAS")
            try:
                paper = ab.kind() == "PAPER"
            except Exception:
                paper = False
            out.append({"key": f"ab:{slug(label, getattr(ab, 'name', ''))}:{et_}", "name": _name(label, atlas=True),
                        "lane": "atlas", "entry_t": et_, "dir": pv.get("dir"), "entry": pv.get("fill") or pv.get("entry"),
                        "stop0": pv.get("stop"), "target": pv.get("target"), "qty": pv.get("qty"),
                        "closing": bool(cl and not cl.get("done")) or bool(pv.get("final")), "paper": paper})
        except Exception:
            continue
    # the extra accounts' LIT copies (engine/multi_account.Account)
    accs = []
    try:
        accs = list(getattr(getattr(bot, "accts", None), "accounts", None) or [])
    except Exception:
        pass
    for a in accs:
        try:
            et_ = getattr(a, "open_t", None)
            if et_ is None:
                continue
            et_ = int(et_)
            row = _ledger_entry(getattr(a, "ledger", None), et_)
            if not row:
                continue
            try:
                paper = a.label() == "PAPER"
            except Exception:
                paper = False
            nm = str(getattr(a, "name", "") or "extra account")
            out.append({"key": f"x:{slug(getattr(a, 'id', ''), nm)}:{et_}", "name": _name(nm), "lane": "extra", "entry_t": et_,
                        "dir": 1 if row.get("side") == "buy" else -1, "entry": row.get("fill") or row.get("entry"),
                        "stop0": row.get("stop"), "target": row.get("target"), "qty": getattr(a, "open_qty", None) or row.get("qty"),
                        "closing": et_ in set(getattr(a, "flattened", None) or ()), "paper": paper})
        except Exception:
            continue
    return out


def enabled(bot) -> bool:
    if os.environ.get("LE_TP_ALERT", "1") == "0":
        return False
    try:
        from .live import STATE_PATH
        if getattr(bot, "state_path", None) == STATE_PATH:
            return True
    except Exception:
        pass
    return bool((getattr(bot, "cfg", None) or {}).get("tp_alert"))


def watch_of(bot) -> Watch:
    w = getattr(bot, "_tp_watch", None)
    if w is None:
        cfg = getattr(bot, "cfg", None) or {}
        w = Watch(path=cfg.get("tp_alert_path") or LOG_PATH, clock=getattr(bot, "clock", None))
        bot._tp_watch = w
    return w


def tick(bot, df5, df1, sym, now) -> list:
    """LiveBot.poll_once, after every lane's poll (read-only): check each open position once, then append the outcome of any
    alerted trade that is now closed. -> the alert rows sent this poll. Never raises."""
    fired = []
    try:
        if not enabled(bot):
            return fired
        w = watch_of(bot)
        pos = positions(bot)
        mark = None
        try:
            mark = bot._second_mark(sym, int(now))[0]
        except Exception:
            mark = (getattr(bot, "state", None) or {}).get("price")
        if mark is not None:
            for p in pos:
                r = w.check(p, mark, df5, df1, int(now))
                if r:
                    fired.append(r)
        pend = w.pending()
        if pend:
            open_keys = {p["key"] for p in pos}
            by_lane = _closed_finders(bot)
            for a in pend:
                k = a["key"]
                if k in open_keys:
                    continue                 # still open (or its close is in flight): the outcome comes once it is closed
                res = None
                f = by_lane.get(k)
                if f is not None:
                    res = f()
                if res is not None:
                    w.outcome(k, res[0], res[1], res[2], now=now)
                elif int(now) - int(a.get("t") or now) > PENDING_MAX_S:
                    w.outcome(k, None, None, "unknown (no close found)", now=now)
    except Exception as e:  # noqa: BLE001
        try:
            bot._note_error(f"tp alert failed: {e.__class__.__name__}: {e}")
        except Exception:
            pass
    return fired


def _closed_finders(bot) -> dict:
    """key -> outcome finder for trades that are no longer open (the lane's closes / ledger still know them)."""
    out = {}
    try:
        acct = bot._push_account() if hasattr(bot, "_push_account") else "Your account"
        led = getattr(bot, "ledger", None) or []
        for r in led:
            if r.get("side") == "exit" and r.get("entry_t") is not None and r.get("pnl") is not None:
                et_ = int(r["entry_t"])
                out.setdefault(f"main:{slug(acct)}:{et_}", (lambda r=r: (r.get("pnl"), r.get("exit_t") or r.get("t"), r.get("reason"))))
    except Exception:
        pass
    lanes = []
    try:
        lanes = [x for x in [getattr(bot, "acct_b", None)] if x is not None]
        lanes += list(bot._rapid_atlases()) if hasattr(bot, "_rapid_atlases") else []
        lanes += [x for x in (getattr(bot, "acct_x", None) or {}).values() if x is not None and x not in lanes]   # RT #57: combo25 lanes (25K #2's ATLAS)
    except Exception:
        pass
    for ab in lanes:
        try:
            label = str(getattr(ab, "label", "") or "ATLAS")
            for c in getattr(ab, "closes", None) or []:
                if len(c) > 3:
                    et_ = int(c[3])
                    r = _ledger_exit(getattr(ab, "ledger", None), et_)
                    out.setdefault(f"ab:{slug(label, getattr(ab, 'name', ''))}:{et_}",
                                   (lambda c=c, r=r: (c[2], c[1], (r or {}).get("reason"))))
        except Exception:
            continue
    try:
        for a in list(getattr(getattr(bot, "accts", None), "accounts", None) or []):
            nm = str(getattr(a, "name", "") or "extra account")
            for c in getattr(a, "closes", None) or []:
                if len(c) > 3:
                    et_ = int(c[3])
                    r = _ledger_exit(getattr(a, "ledger", None), et_)
                    out.setdefault(f"x:{slug(getattr(a, 'id', ''), nm)}:{et_}", (lambda c=c, r=r: (c[2], c[1], (r or {}).get("reason"))))
    except Exception:
        pass
    return out


# ------------------------------------------------------------------------------------------------ the status post's block
def week_tiny(path: str | None = None, now=None) -> dict | None:
    """This ET week's alerts (Monday on): {"n" alerts, "c" closed, "hyp" $ if taken at the alert, "act" $ held} for the closed
    ones, "o" still open. None = no alert this week. ~50 bytes. Never raises."""
    try:
        import datetime as _dt
        from zoneinfo import ZoneInfo
        now = int(now if now is not None else time.time())
        et = _dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York"))
        mon = (et - _dt.timedelta(days=et.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        t0 = int(mon.timestamp())
        al, oc = {}, {}
        with open(path or LOG_PATH, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if r.get("kind") == "alert" and int(r.get("t") or 0) >= t0:
                    al[r.get("key")] = r
                elif r.get("kind") == "outcome":
                    oc[r.get("key")] = r
        if not al:
            return None
        closed = [k for k in al if k in oc and _f(oc[k].get("final_usd")) is not None]
        return {"n": len(al), "c": len(closed), "o": sum(1 for k in al if k not in oc),
                "hyp": round(sum(float(al[k].get("usd") or 0) for k in closed)),
                "act": round(sum(float(oc[k]["final_usd"]) for k in closed))}
    except Exception:
        return None
