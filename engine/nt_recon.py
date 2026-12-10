"""NIGHTLY NINJATRADER-vs-BOT RECONCILIATION (h2-reconcile 2026-12-02; lead: "this would have caught 12-01's $1,330 hand-close
mis-booking and 12-02's funded mismatch"). REPORTING ONLY: it never trades, sizes, arms, routes or corrects a book.

Every report run (tools/pc_report after_run, every 15 min):
  1. SNAPSHOT  after the day's close (16:10 ET + 2 min; a CME half day: its halt + 2 min) and BEFORE the 18:00 roll (when the bot
               re-anchors its books to NinjaTrader's cash and the evidence is gone): per real account, the bot's booked day P&L and
               balance (the PC's own live.json, data/pc_report/live.json: board cards lit / atlas / blitz and the accounts block, the
               book BEFORE engine/nt_money lays NinjaTrader over the public post) next to NinjaTrader's realized today and cash
               (le_feed/accounts.csv, fresh rows only; MFFU sim-funded cash from $0 read as start + cash). The latest one wins.
  2. RECONCILE from 18:05 ET (or the first run after it, the next morning if the PC was off): per account
               day gap = the bot's day $ - NinjaTrader's day $ (its cash change since the previous close when that close is known,
               else its realized today), balance gap = the bot's balance - NinjaTrader's cash. Any gap > $5 = a mismatch.
               ONE alert a day (only when something is off) naming each account lane and its $ gap; the "recon" block in the
               status post; 30 days of results in data/nt_recon.json (gitignored).
Accounts are matched by their NinjaTrader Name inside the PC only; the post and the alert carry labels, never a Name or a number.
night-brieftruth 2026-12-10: NinjaTrader resets realized-today at about 17:30 ET (12-09: -$362 at 17:22, $0 at 17:33), inside the
snapshot window: a later snapshot keeps the earlier realized when its own reads exactly $0 with the cash unchanged ("rt" = when it was
read). The reconciled rows also keep the Name ("nm", this PC-only file) and NinjaTrader's realized ("nt_real", "real_t"), so
day_rows(day) gives the morning brief (tools/morning_brief) each account's real day $ (its balance change, a detected payout added back).

  python -X utf8 -m engine.nt_recon             the last results
Tests: python -X utf8 -m tests.test_nt_recon
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
STATE_NAME = "nt_recon.json"
LIVE_REL = os.path.join("data", "pc_report", "live.json")
TOL = 5.0                          # $: the lead's line
KEEP_DAYS = 30
SNAP_AFTER_CLOSE_MIN = 2
ROLL_MIN = 18 * 60
RECON_FROM_MIN = 18 * 60 + 5
CARD_LABEL = {"lit": "Zlarior 50K", "atlas": "ATLAS funded 25K", "blitz": "BLITZ"}
CARD_START = {"lit": 50000.0, "atlas": 25000.0, "blitz": 25000.0}


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def _f(x, d=None):
    try:
        v = float(x)
        return d if v != v or abs(v) == float("inf") else v
    except (TypeError, ValueError):
        return d


def usd(x, sign=False) -> str:
    v = _f(x, 0.0) or 0.0
    s = "-" if v < 0 else ("+" if sign and v > 0 else "")
    return f"{s}${abs(v):,.0f}"


def _rj(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _wj(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1)
    try:
        from . import fsutil
    except ImportError:
        import fsutil  # run from inside engine/ (no package)
    fsutil.replace(tmp, p)


def _norm(bal, start):
    """A start-based balance (MFFU sim-funded books / NinjaTrader cash from $0: + start)."""
    b = _f(bal)
    if b is None:
        return None
    return b + start if b < start * 0.5 else b


# ------------------------------------------------------------------------------------------------ the calendar
def window(now) -> tuple:
    """("snap" | "recon" | None, trading date). snap = after the close, before the roll; recon = from 18:05 ET that evening."""
    from . import payout_autopilot as PA
    e = dt.datetime.fromtimestamp(float(now), ET)
    m = e.hour * 60 + e.minute
    c = PA.close_of(e.date())
    if c is None:
        return None, None
    if c + SNAP_AFTER_CLOSE_MIN <= m < ROLL_MIN:
        return "snap", e.date().isoformat()
    if m >= RECON_FROM_MIN:
        return "recon", e.date().isoformat()
    return None, None


def prev_trading_day(day: str) -> str:
    """The CME trading date before day (weekends / full closures skipped)."""
    from . import payout_autopilot as PA
    d = dt.date.fromisoformat(day) - dt.timedelta(days=1)
    for _ in range(10):
        if PA.close_of(d) is not None:
            break
        d -= dt.timedelta(days=1)
    return d.isoformat()


# ------------------------------------------------------------------------------------------------ the bot's book (pure)
def bot_rows(L: dict | None) -> dict:
    """{NinjaTrader Name: {"label", "start", "bal", "day"}} from the PC's live.json: an account row (one book per account, every
    lane on it) wins over a board card. Paper / cloud / Sim rows are left out."""
    L = _d(L)
    out: dict = {}
    for a in L.get("accounts") or []:
        a = _d(a)
        nm = str(a.get("broker_account") or "").strip()
        if not nm or a.get("source") in ("cloud", "pc_blitz") or nm.lower().startswith(("sim", "playback")):
            continue
        ev = _d(a.get("eval"))
        bal = _f(ev.get("balance"))
        if bal is None:
            continue
        start = _f(ev.get("start_balance")) or (50000.0 if bal > 40000 or "50" in str(a.get("plan") or "") else 25000.0)
        lab = str(a.get("name") or a.get("label") or "account")
        if re.search(r"\d{4,}|MFFU", lab):                # never a Name / number in the post or the alert
            lab = ("Builder 50K" if start >= 40000 else "25K account")
        out[nm] = {"label": lab[:32], "start": start, "bal": _norm(bal, start),
                   "day": _f(_d(a.get("pnl")).get("today"), _f(ev.get("today")))}
    bd = _d(L.get("board"))
    for k in ("lit", "atlas", "blitz"):
        c = _d(bd.get(k))
        nm = str(c.get("broker") or "").strip()
        if not nm or nm in out or c.get("source") == "cloud paper" or nm.lower().startswith(("sim", "playback")):
            continue
        st = CARD_START[k]
        bal = _norm(c.get("balance"), st)
        if bal is None:
            continue
        out[nm] = {"label": CARD_LABEL[k], "start": st, "bal": bal, "day": _f(c.get("today_pnl"))}
    return out


def snapshot(L: dict | None, nt_rows: dict | None, now) -> dict:
    """{label: {bot_day, bot_bal, nt_real, nt_cash, nm}} for the accounts with a fresh NinjaTrader row (nm = the Name: PC-only file)."""
    from . import nt_money as M
    out = {}
    for nm, b in bot_rows(L).items():
        r = M.find(nt_rows or {}, nm)
        if not r or not r.get("fresh"):
            continue
        cash = _norm(r.get("cash"), b["start"])
        if cash is None or cash <= 0:
            continue
        lab = b["label"]
        while lab in out:
            lab += "'"
        out[lab] = {"bot_day": b["day"], "bot_bal": round(b["bal"], 2), "nt_real": _f(r.get("realized")),
                    "nt_cash": round(cash, 2), "nm": nm, "t": int(now)}
    return out


def keep_realized(new: dict, old: dict | None) -> dict:
    """new snapshot rows with each row's "rt" (when its realized was read); a row whose realized reads exactly $0 while the SAME
    account's earlier snapshot today had a non-zero realized and the cash did not move keeps the earlier realized + its "rt"
    (NinjaTrader's ~17:30 ET reset, not a $0 day). Pure."""
    by_nm = {str(v.get("nm")): v for v in _d(old).values() if isinstance(v, dict) and v.get("nm")}
    out = {}
    for lab, v in (new or {}).items():
        v = {**v, "rt": v.get("t")}
        o = by_nm.get(str(v.get("nm")))
        r0, r1 = _f(_d(o).get("nt_real")), _f(v.get("nt_real"))
        if o and r1 == 0.0 and r0 not in (None, 0.0) and abs((_f(o.get("nt_cash")) or 0.0) - (_f(v.get("nt_cash")) or 0.0)) < 0.5:
            v.update(nt_real=r0, rt=o.get("rt", o.get("t")))
        out[lab] = v
    return out


def reconcile(snap: dict, prev_close: dict | None = None, payouts: dict | None = None) -> list:
    """[{label, bot_day, nt_day, day_gap, bal_gap, src, off}] (pure). prev_close = {Name: NinjaTrader cash at the previous close}.
    payouts = {Name: $} a payout that left NinjaTrader's cash this day (engine/payout_detect.drops_on, e2-paydetect): added back, so a
    Rapid payout day is not a false "the bot booked it wrong" (the row carries "pay")."""
    rows = []
    for lab, s in sorted((snap or {}).items()):
        pay = _f(_d(payouts).get(s.get("nm")), 0.0) or 0.0
        cash = s["nt_cash"] + pay
        pc = _f(_d(prev_close).get(s.get("nm")))
        nt_day, src = (round(cash - pc, 2), "cash") if pc is not None else (s.get("nt_real"), "realized")
        bd = _f(s.get("bot_day"))
        day_gap = round(bd - nt_day, 2) if bd is not None and nt_day is not None else None
        bal_gap = round(s["bot_bal"] - cash, 2)
        off = (day_gap is not None and abs(day_gap) > TOL) or abs(bal_gap) > TOL
        r = {"label": lab, "bot_day": bd, "nt_day": nt_day, "day_gap": day_gap, "bot_bal": s["bot_bal"], "nt_bal": s["nt_cash"],
             "bal_gap": bal_gap, "src": src, "off": bool(off),
             # night-brieftruth: PC-only (this file; tiny() / alert_of never carry them): the Name + NinjaTrader's realized and when
             "nm": s.get("nm"), "nt_real": s.get("nt_real"), "real_t": s.get("rt", s.get("t"))}
        if pay:
            r["pay"] = round(pay, 2)
        rows.append(r)
    return rows


def alert_of(day: str, rows: list) -> dict | None:
    """ONE alert for the day, only when an account is off by more than $5."""
    bad = [r for r in rows if r.get("off")]
    if not bad:
        return None
    bad.sort(key=lambda r: -max(abs(_f(r.get("day_gap"), 0.0) or 0.0), abs(r["bal_gap"])))
    top = bad[0]
    g = top["day_gap"] if top.get("day_gap") is not None and abs(top["day_gap"]) > TOL else top["bal_gap"]
    # red team 2026-12-02: the phone shows ONE sentence (engine/msg_style, <= 110 chars) built from the title + the body's first
    # clause, so the title alone must say who, how much and which way ("RECON ...: ... bot vs NinjaTrader" read as a pause notice)
    md = dt.date.fromisoformat(day).strftime("%b ") + str(dt.date.fromisoformat(day).day)
    title = (f"{top['label']} {md}: the bot booked {usd(g, True)} vs NinjaTrader" + (f" (+{len(bad) - 1} more)" if len(bad) > 1 else ""))
    lines = []
    for r in bad:
        bits = []
        if r.get("day_gap") is not None and abs(r["day_gap"]) > TOL:
            bits.append(f"day: bot {usd(r['bot_day'], True)}, NinjaTrader {usd(r['nt_day'], True)} (gap {usd(r['day_gap'], True)})")
        if abs(r["bal_gap"]) > TOL:
            bits.append(f"balance: bot {usd(r['bot_bal'])}, NinjaTrader {usd(r['nt_bal'])} (gap {usd(r['bal_gap'], True)})")
        lines.append(f"{r['label']}: " + "; ".join(bits))
    body = ("Tell Claude, NinjaTrader is what MFFU sees. " + "; ".join(lines) + ". NinjaTrader is what MFFU sees. The bot re-anchors its balance to NinjaTrader at the roll; a day gap "
            "means a trade was booked wrong (a hand close, a moved stop, a missed fill): tell Claude.")
    return {"key": f"recon:{day}", "title": title[:120], "body": body[:600]}


# ------------------------------------------------------------------------------------------------ the PC
def _send(a: dict) -> bool:
    try:
        from . import alert_bus as AB
        r = AB.send_critical({"kind": "problem", "key": a["key"], "title": a["title"], "body": a["body"],
                              "notify_type": "problems", "report": True}, wait=True)
        return r in ("sent", "queued", "dup")
    except Exception:  # noqa: BLE001
        return False


def _inputs(root: str, now):
    L = _rj(os.path.join(root, LIVE_REL), {}) or {}
    try:
        from . import nt_money as M
        rows = M.rows(None, now)
    except Exception:  # noqa: BLE001
        rows = {}
    return L, rows


def tick(now=None, root: str = ROOT, sender=None, inputs=None) -> dict:
    """One run: the snapshot (after the close, before the roll) or the reconciliation (from 18:05 ET, once a day). Never raises."""
    now = time.time() if now is None else float(now)
    path = os.path.join(root, "data", STATE_NAME)
    try:
        st = _rj(path, {}) or {}
        st.setdefault("hist", [])
        st.setdefault("closes", {})
        phase, day = window(now)
        res = {"phase": phase, "day": day}
        today = day or dt.datetime.fromtimestamp(now, ET).date().isoformat()
        pend = _d(st.get("snap"))
        done = {h.get("day") for h in st["hist"]}
        just = None
        if pend.get("day") and pend["day"] not in done and (pend["day"] < today or phase == "recon"):
            d0 = just = pend["day"]
            cl = _d(st.get("closes"))
            prev = _d(cl.get("last")) if cl.get("day") == prev_trading_day(d0) else {}
            try:
                from . import payout_detect as _pd
                pays = _pd.drops_on(d0, root)
            except Exception:  # noqa: BLE001
                pays = {}
            rr = reconcile(pend.get("rows") or {}, prev, pays)
            a = alert_of(d0, rr)
            sent = bool((sender or _send)(a)) if a else False
            st["hist"] = (st["hist"] + [{"day": d0, "rows": rr, "alert": bool(a), "sent": sent}])[-KEEP_DAYS:]
            st["closes"] = {"day": d0, "last": {v["nm"]: v["nt_cash"] for v in (pend.get("rows") or {}).values() if v.get("nm")}}
            st["snap"] = {}
            res.update(rows=rr, alert=a, sent=sent)
        if phase == "snap":
            L, rows = inputs if inputs is not None else _inputs(root, now)
            s = snapshot(L, rows, now)
            if s and day not in done:
                st["snap"] = {"day": day, "rows": keep_realized(s, _d(st.get("snap")).get("rows") if _d(st.get("snap")).get("day") == day else None)}
            res["n"] = len(s)
        for h in st["hist"][-1:]:                  # the last day's failed alert send: tried again on the next runs (same key, once)
            if h.get("alert") and not h.get("sent") and h.get("day") != just:
                a = alert_of(h["day"], h.get("rows") or [])
                if a and (sender or _send)(a):
                    h["sent"] = True
        st["t"] = int(now)
        _wj(path, st)
        return res
    except Exception as e:  # noqa: BLE001
        return {"error": e.__class__.__name__}


def day_rows(day: str, root: str = ROOT) -> list:
    """night-brieftruth: the reconciled rows of one trading date (data/nt_recon.json "hist"), else that date's pending snapshot
    reconciled now with the same rules (the report's first run after a night off builds the morning brief BEFORE tick() runs).
    [] = no NinjaTrader day for that date (no snapshot: the PC was off from the close to the roll). Read only, never raises."""
    try:
        st = _rj(os.path.join(root, "data", STATE_NAME), {}) or {}
        for h in reversed(st.get("hist") or []):
            if isinstance(h, dict) and h.get("day") == day:
                return [r for r in h.get("rows") or [] if isinstance(r, dict)]
        pend = _d(st.get("snap"))
        if pend.get("day") == day and pend.get("rows"):
            cl = _d(st.get("closes"))
            prev = _d(cl.get("last")) if cl.get("day") == prev_trading_day(day) else {}
            try:
                from . import payout_detect as _pd
                pays = _pd.drops_on(day, root)
            except Exception:  # noqa: BLE001
                pays = {}
            return reconcile(pend["rows"], prev, pays)
    except Exception:  # noqa: BLE001
        pass
    return []


def tiny(st: dict | None) -> dict | None:
    """The status post's "recon" block: the last reconciled day, its mismatches [label, day gap, balance gap], mismatch days in 30.
    No Name, no number, <= ~300 bytes."""
    h = [x for x in _d(st).get("hist") or [] if isinstance(x, dict)]
    if not h:
        return None
    last = h[-1]
    bad = [r for r in last.get("rows") or [] if r.get("off")]
    return {"d": last.get("day"), "n": len(last.get("rows") or []),
            "off": [[str(r["label"])[:24], None if r.get("day_gap") is None else round(r["day_gap"]), round(r["bal_gap"])] for r in bad][:4],
            "bad30": sum(1 for x in h if any(r.get("off") for r in x.get("rows") or [])), "days": len(h)}


def read_tiny(root: str = ROOT, now=None, max_age_s: int = 4 * 86400) -> dict | None:
    st = _rj(os.path.join(root, "data", STATE_NAME))
    if not isinstance(st, dict):
        return None
    now = time.time() if now is None else float(now)
    if now - (_f(st.get("t"), 0.0) or 0.0) > max_age_s:
        return None
    return tiny(st)


def main(argv=None) -> int:
    st = _rj(os.path.join(ROOT, "data", STATE_NAME), {}) or {}
    h = st.get("hist") or []
    if not h:
        print("No reconciliation yet (the first one runs after today's close + the 18:00 roll).")
        return 0
    for x in h[-10:]:
        bad = [r for r in x.get("rows") or [] if r.get("off")]
        print(f"{x['day']}: {len(x.get('rows') or [])} accounts, " + ("all within $5" if not bad else
              "; ".join(f"{r['label']} day {usd(r.get('day_gap'), True)} bal {usd(r['bal_gap'], True)}" for r in bad)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
