"""NINJATRADER MONEY ON THE BOARD (day-autotruth 2026-12-01; owner, angry: "These should be fixed automatically"). REPORTING ONLY.

The phone said ATLAS funded profit $319.58 while MFFU / NinjaTrader showed ~$880, and the 50K $50,401 while NinjaTrader's realized
today was +$662: the board's balance / profit / today were the BOT's own book, re-anchored to NinjaTrader's cash only at the 18:00
roll (engine/broker_balance). Now the PC's status post (tools/pc_report.full) lays NinjaTrader's own numbers over the board cards
(board.lit / board.atlas / board.blitz) and the accounts block whenever NinjaTrader's row for that account is fresh:

  balance    NinjaTrader's cash (MFFU sim-funded zero-based cash, < half the start, = start + cash: the red-team rule of
             engine/broker_balance.funded_adjust; the card keeps the book's start-based form, the pages' mffu_view shows it from $0)
  profit     balance - start (funded: the profit from $0)
  today_pnl  NinjaTrader's realized today (its RealizedProfitLoss)
  room       NinjaTrader's cash - the card's floor (closed balance, like the book: risk_alarm / the phone add the open $ themselves;
             the same EOD trailing floor, anchored to the real close by engine/broker_balance); never below 0; room_frac, to_target follow
  src        "nt" (NinjaTrader's numbers) | "bot" (no fresh / sane NinjaTrader row for this account: the bot's book, as before)

Sizing is NOT touched: this only rewrites the public post's copy of the numbers. Read only, never raises.
"""
from __future__ import annotations

import os
import re
import time

FRESH_S = 300                        # a row older than 5 minutes is not today's truth (LE_BarFeed writes it once a minute)
PLANS = {"lit": (50000.0, 2000.0, 3000.0), "atlas": (25000.0, 1000.0, 1500.0), "blitz": (25000.0, 1000.0, 1500.0)}


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def _l4(name) -> str | None:
    m = re.findall(r"\d", str(name or ""))
    return "".join(m[-4:]) if len(m) >= 4 else None


def rows(folder=None, now=None) -> dict:
    """{NinjaTrader account name: accounts.csv row with age_s / fresh} (engine/broker_balance.read), Sim / Playback left out. {}"""
    try:
        from . import broker_balance as bb
        if folder is None:
            from .ninjatrader import default_folder
            folder = default_folder()
        if not folder or not os.path.isdir(folder):
            return {}
        r = bb.read(folder=folder, now=now, max_age=FRESH_S).get("rows") or {}
        return {n: x for n, x in r.items() if not bb.SIM.match(str(n).strip())}
    except Exception:  # noqa: BLE001
        return {}


def find(rws: dict, name) -> dict | None:
    """The row of this NinjaTrader account: the exact name, else the ONE row with the same last 4 digits."""
    if not name:
        return None
    n = str(name).strip()
    if n in rws:
        return rws[n]
    l4 = _l4(n)
    hits = [r for k, r in rws.items() if l4 and _l4(k) == l4]
    return hits[0] if len(hits) == 1 else None


def money(row: dict | None, start: float, mll: float, target: float, floor=None, target_balance=None) -> dict | None:
    """NinjaTrader's numbers for one account, or None (row stale / insane). Pure."""
    if not row or not row.get("fresh"):
        return None
    cash, start = _f(row.get("cash")), float(start)
    if cash is None or cash <= 0:
        return None
    if cash < start * 0.5:                           # MFFU sim-funded: NinjaTrader / MFFU show the profit as the balance
        cash += start
    if not (start - mll - 1000.0 <= cash <= start + target + 10000.0):
        return None                                  # another account / a Sim at $100,000: never laid over this card
    u = _f(row.get("unrealized")) or 0.0
    if abs(u) > 25000:
        return None
    out = {"balance": round(cash, 2), "profit": round(cash - start, 2), "today_pnl": _f(row.get("realized"))}
    if out["today_pnl"] is not None:
        out["today_pnl"] = round(out["today_pnl"], 2)
    fl = _f(floor)
    if fl is not None:
        if fl < start * 0.5:                         # a zero-based floor (funded) next to a start-based balance
            fl += start
        out["room"] = round(max(0.0, cash - fl), 2)       # red team: the book's room is closed balance - floor (risk_alarm and
                                                          # the phone add the open $ themselves): never the open $ twice
    tb = _f(target_balance)
    if tb is not None:
        out["to_target"] = round(max(0.0, tb - cash), 2)
    return out


def _lay(card: dict, m: dict | None, keys: dict, start: float, mll=None) -> str:
    """Write m into card under keys {money key: card key}, in the card's own balance form (a book that keeps a funded balance
    zero-based stays zero-based); -> the src flag ("nt" | "bot")."""
    if not m:
        card["src"] = "bot"
        return "bot"
    m = dict(m)
    b0 = _f(card.get(keys.get("balance", "balance")))
    if b0 is not None and b0 < start * 0.5:
        m["balance"] = round(m["balance"] - start, 2)
    for k, ck in keys.items():
        if m.get(k) is not None and (k != "to_target" or card.get(ck) is not None):
            card[ck] = m[k]
    if "room" in m and _f(mll):
        card["room_frac"] = round(max(0.0, min(1.0, m["room"] / float(mll))), 4)
    card["src"] = "nt"
    return "nt"


CARD_MAP = {"balance": "balance", "profit": "profit", "today_pnl": "today_pnl", "room": "room", "to_target": "to_target"}
EVAL_MAP = {"balance": "balance", "profit": "profit", "today_pnl": "today", "room": "room", "to_target": "to_target"}


def overlay(out: dict, L: dict | None, folder=None, now=None, rws: dict | None = None) -> dict:
    """Lay NinjaTrader's fresh numbers over out["board"][lit / atlas / blitz] and out["accounts"][i]["eval"] in place.
    L = the PC's full live.json (before the privacy pass: the broker names are only there). -> {card / account id: "nt" | "bot"}."""
    done: dict = {}
    try:
        L = _d(L)
        now = int(now if now is not None else time.time())
        rws = rows(folder, now) if rws is None else rws
        if not rws:
            return done
        bd_full = _d(L.get("board"))
        bd = _d(_d(out).get("board"))
        for key in ("lit", "atlas", "blitz"):
            card = bd.get(key)
            src = _d(bd_full.get(key))
            if not isinstance(card, dict) or card.get("balance") is None or src.get("source") == "cloud paper":
                continue                             # no book number (or the cloud's paper twin): nothing to correct
            start, mll, target = PLANS[key]
            mll = _f(card.get("mll")) or mll
            m = money(find(rws, src.get("broker")), start, mll, target, card.get("floor"), card.get("target_balance"))
            done[key] = _lay(card, m, CARD_MAP, start, mll)
        full_acc = {str(_d(a).get("id")): _d(a) for a in L.get("accounts") or [] if isinstance(a, dict) and a.get("id")}
        for a in _d(out).get("accounts") or []:
            if not isinstance(a, dict) or a.get("source") in ("cloud", "pc_blitz"):
                continue
            fa = full_acc.get(str(a.get("id"))) or {}
            ev = a.get("eval") if isinstance(a.get("eval"), dict) else None
            if ev is None or ev.get("balance") is None or not fa.get("broker_account"):
                continue
            b0 = _f(ev.get("balance")) or 0.0
            start = _f(ev.get("start_balance")) or (50000.0 if b0 > 40000 or "50" in str(a.get("plan") or "") else 25000.0)
            big = start >= 40000
            mll = _f(ev.get("mll")) or (2000.0 if big else 1000.0)
            m = money(find(rws, fa.get("broker_account")), start, mll, 3000.0 if big else 1500.0, ev.get("floor"), ev.get("target_balance"))
            st = _lay(ev, m, EVAL_MAP, start)
            ev.pop("src", None)
            if m and m.get("today_pnl") is not None and isinstance(a.get("pnl"), dict):
                a["pnl"] = {**a["pnl"], "today": m["today_pnl"]}
            a["src"] = st
            done[str(a.get("id"))] = st
    except Exception:  # noqa: BLE001
        pass
    return done
