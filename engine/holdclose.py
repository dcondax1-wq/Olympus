"""HOLD OR CLOSE (night-holdclose 2026-12-07). REPORTING ONLY: never trades, closes, arms, sizes or routes.

Owner 2026-12-04: 4 accounts closed by hand for +$111 while holding to the bot's target was worth ~+$1,790. Before the PC's private
Control page (/add-account/, engine/account_box.py) sends a Flatten, it shows this panel: per open bot trade the open P&L now, $ at the
target, $ at the stop, how often the 2026 backtest still reached the target from this open R, and what a hand close gives up on average;
plus this month's hand-close cost. The Python twin of tools/web_public/nq/hcmodel.js openTrades (tests run both on the same case).

  panel(at, price, table, month=None) -> {"open": [...], "month": {...} | None, "line": str, "lines": [str]}
    at     engine/feed_trades.compact block: a[].tr = [entry_t, exit_t, dir, qty, entry, stop, target, kind, usd, r]; exit_t None = open
    price  the bot's last NQ price (live.json "price")
    table  tools/web_public/nq/holdclose_table.json (research/holdclose/build_table.py)
    month  tools/handclose_cost totals["month"] (data/handclose.json)
  build(root=ROOT, live=None) -> panel(...) from the running bot's live.json + the two files. Never raises.
Tests: python -X utf8 -m tests.test_holdclose_cards
"""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "tools", "web_public", "nq", "holdclose_table.json")
PV = 2.0
NAMES = {"mffu50k_eval": "Zlarior 50K", "b25k_2": "Zlarior 25K #2", "atlas": "ATLAS 25K", "acct_b": "ATLAS 25K", "rapid": "Rapid EOD",
         "rapid2": "Rapid EOD 2", "rapid3": "Rapid EOD 3"}


def _f(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float("inf") else None


def usd(x) -> str:
    return ("-" if x < 0 else "") + "$" + format(abs(round(x)), ",")


def sgn(x) -> str:
    return ("+" if x > 0 else "") + usd(x)


def acct_name(aid) -> str | None:
    i = str(aid or "").strip().lower()
    if not i or "blitz" in i or i in ("acct_c", "acctc"):
        return None
    return NAMES.get(i) or ("ATLAS" if "atlas" in i else "Rapid EOD" if "rapid" in i else "Account")


def bot_of(aid) -> str:
    return "atlas" if str(aid or "").strip().lower() in ("atlas", "acct_b", "acctb") else "lit"


def rows(table, bot) -> list:
    b = ((table or {}).get("bots") or {}).get(bot) or {}
    out = [r for r in b.get((table or {}).get("use") or "y2026") or [] if isinstance(r, dict) and _f(r.get("x")) is not None and (r.get("n") or 0) > 0]
    return sorted(out, key=lambda r: r["x"])


def row_for(table, bot, x):
    """The table row for an open R (the same rule as hcmodel.js rowFor)."""
    R, v = rows(table, bot), _f(x)
    if not R or v is None:
        return None
    if v <= 0:
        neg = [r for r in R if r["x"] <= 0]
        ge = sorted([r for r in neg if r["x"] >= v], key=lambda r: r["x"])
        r = ge[0] if ge else (neg[0] if neg else None)
        return dict(r) if r else None
    pos = [r for r in R if r["x"] > 0]
    if not pos:
        return None
    if v <= pos[0]["x"]:
        return dict(pos[0])
    if v >= pos[-1]["x"]:
        return dict(pos[-1])
    for a, c in zip(pos, pos[1:]):
        if a["x"] <= v <= c["x"]:
            f = (v - a["x"]) / (c["x"] - a["x"])
            return {"x": v, "n": min(a["n"], c["n"]), **{k: round(a[k] + f * (c[k] - a[k]), 3) for k in ("p_tgt", "e_r", "give_r")}}
    return dict(pos[-1])


def open_trades(at, price, table) -> list:
    out, px = [], _f(price if not isinstance(price, dict) else price.get("px"))
    for a in (at or {}).get("a") or []:
        if not isinstance(a, dict):
            continue
        name = acct_name(a.get("id"))
        if not name:
            continue
        for tr in a.get("tr") or []:
            if not isinstance(tr, list) or len(tr) < 7 or tr[1] is not None:
                continue
            d = 1 if (_f(tr[2]) or 1) >= 0 else -1
            q, e, st, tg = max(1, int(_f(tr[3]) or 1)), _f(tr[4]), _f(tr[5]), _f(tr[6])
            if e is None:
                continue
            bot = bot_of(a.get("id"))
            b = ((table or {}).get("bots") or {}).get(bot) or {}
            dS = None if st is None else d * (st - e)
            dT = None if tg is None else d * (tg - e)
            risk = -dS if dS is not None and dS < -0.5 else None
            be = dS is not None and dS >= -0.5
            if risk is None and dT and dT > 0 and _f(b.get("rr_med")):
                risk = dT / _f(b.get("rr_med"))
            now = None if px is None else d * (px - e) * PV * q
            r_now = None if px is None or not risk else round(d * (px - e) / risk, 2)
            risk1 = round(risk * PV * q) if risk else None
            row = None if r_now is None else row_for(table, bot, r_now)
            give = round(row["give_r"] * risk1) if row and risk1 else None
            out.append({"name": name, "bot": bot, "side": "long" if d > 0 else "short", "qty": q, "entry": e, "stop": st, "target": tg,
                        "px": px, "be": be, "usd_now": None if now is None else round(now), "usd_tgt": None if dT is None else round(dT * PV * q),
                        "usd_stop": None if dS is None else round(dS * PV * q), "r_now": r_now, "row": row, "give": give})
    return out


def month_line(month) -> str:
    if not isinstance(month, dict) or month.get("cost") is None:
        return "Hand-close cost this month: no hand closes recorded yet."
    c = (_f(month.get("cost")) or 0.0) + (_f(month.get("open_cost")) or 0.0)
    n = int(_f(month.get("n")) or 0)
    return f"Hand-close cost this month: {'-' + usd(c) if c > 0 else '+' + usd(-c) + ' (your closes beat the bot)'} over {n} close{'s' if n != 1 else ''}."


def panel(at, price, table, month=None) -> dict:
    T = open_trades(at, price, table)
    lines = []
    for t in T:
        p = f"{round(t['row']['p_tgt'] * 100)}%" if t["row"] else "-"
        lines.append(f"{t['name']} {t['side']} {t['qty']}: now {sgn(t['usd_now']) if t['usd_now'] is not None else '?'}"
                     f" | target {sgn(t['usd_tgt']) if t['usd_tgt'] is not None else '?'} | stop {sgn(t['usd_stop']) if t['usd_stop'] is not None else '?'}"
                     f" | target hit from here {p} (2026 backtest)")
        if t["give"] is None:
            lines.append("  No live price: hold unless the bot itself says close.")
        elif t["give"] > 0:
            lines.append(f"  HOLD: closing now gives up about {usd(t['give'])} on average.")
        else:
            lines.append(f"  About even on average; the target still pays {sgn(t['usd_tgt'] or 0)} {p} of the time.")
    if not T:
        lines.append("No open bot trade the PC knows of: Flatten closes nothing of the bot's.")
    ml = month_line(month)
    return {"open": T, "month": month if isinstance(month, dict) else None, "line": ml, "lines": lines + [ml]}


def _read(p, dflt=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return dflt


def build(root: str = ROOT, live=None) -> dict:
    """The panel from the running bot's live.json (engine/live_site cache) + the table + data/handclose.json. Never raises."""
    try:
        L = live
        if L is None:
            from engine import live_site
            L = live_site._live()
        L = L if isinstance(L, dict) else {}
        from engine import feed_trades
        at = feed_trades.compact(L) or {}
        table = _read(os.path.join(root, "tools", "web_public", "nq", "holdclose_table.json"), {})
        month = ((_read(os.path.join(root, "data", "handclose.json"), {}) or {}).get("totals") or {}).get("month")
        return {"ok": True, **panel(at, L.get("price"), table, month)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "open": [], "lines": [f"Hold-or-close numbers not available ({e.__class__.__name__}): look at the trade in NinjaTrader first."]}
