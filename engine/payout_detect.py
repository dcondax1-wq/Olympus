"""RAPID FUNDED PAYOUT DETECT (e2-paydetect 2026-12-03, WORKLIST #13). Never records a payout without the owner's YES.

Rapid EOD funded accounts can be paid every day; until now each payout was recorded by hand (TRADE_HOME -> P). A missed record
leaves MFFU's "$250 net since the last payout" rule and the buffer wrong (a refused request, or a payout under the buffer). Now:

  1. DETECT  every report run (tools/pc_report, every 15 min), per FUNDED Rapid slot (engine/rapid SLOTS), NinjaTrader's own row
             (engine/nt_money.rows: le_feed/accounts.csv, fresh only). Trading moves cash and realized-today together, so
             cash change - realized change = money that is NOT trading P&L (a payout, a fee, a commission). NinjaTrader resets
             realized-today between the close and the 18:00 open (red team: a -$600 day reset to $0 is NOT a $600 payout), so
             drop() compares like with like: the same session = the realized change; a reset seen (realized exactly $0 after a
             non-zero) or a whole roll between the readings = the new day's realized; a reading inside the close-to-open window =
             the smaller of both. A drop >= MIN_DROP ($450: a Rapid payout is >= $500, MFFU's minimum) with the cash still >= $0
             (zero-based funded: not a blown account) and no more than the profit there was = a payout candidate. A commission /
             fee of a few $ never is.
  2. ASK     ONE alert per candidate (engine/alert_bus, key paydetect:<id>): "Was it a payout? Reply YES". Already recorded by hand
             (same slot, same $ +/- $5, within 3 days) = no ask. Unanswered for EXPIRE_DAYS = dropped (nothing recorded).
  3. RECORD  the owner's Telegram reply "YES P7" (the alert's own stable code; "YES P7 650" when MFFU paid another $; a plain
             "yes" is NEVER taken: zeus_lab asks "Reply yes" too) ->
             engine/payout_autopilot.record (the slot's
             own payouts + data/payout_ledger.json). "no" = forget it. engine/tg_cmd answers it, never through the control path.

State data/payout_detect.json (gitignored; NinjaTrader Names stay on the PC). The alert / reply carry labels, never a Name or number.
  python -X utf8 -m engine.payout_detect        what is waiting
Tests: python -X utf8 -m tests.test_payout_detect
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
STATE_NAME = "payout_detect.json"
MIN_DROP = 450.0              # $: a Rapid payout is >= $500 (engine/rapid.PAY_MIN); a fee / commission is a few $
SAME_TOL = 5.0                # $: a hand record this close = already recorded
SAME_DAYS = 3
EXPIRE_DAYS = 5
STALE_ANCHOR_S = 6 * 86400    # an anchor older than this is re-based, not compared (a long PC-off gap)
KEEP_DONE = 60


def _f(x, d=None):
    try:
        v = float(x)
        return d if v != v or abs(v) == float("inf") else v
    except (TypeError, ValueError):
        return d


def usd(x) -> str:
    v = _f(x, 0.0) or 0.0
    return f"{'-' if v < 0 else ''}${abs(v):,.0f}"


def _rj(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else default
    except Exception:  # noqa: BLE001
        return default


def _wj(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1)
    from . import fsutil
    fsutil.replace(tmp, p)


def _path(root):
    return os.path.join(root or ROOT, "data", STATE_NAME)


def trading_day(now) -> str:
    from . import payout_autopilot as PA
    return PA.in_session(now) or PA.after_close(now) or dt.datetime.fromtimestamp(float(now), ET).date().isoformat()


# ------------------------------------------------------------------------------------------------ the pure rules
def zero_cash(cash, start) -> float | None:
    """NinjaTrader's cash as MFFU shows a sim-funded account: from $0 (a start-based number minus the start)."""
    c = _f(cash)
    if c is None:
        return None
    return c - float(start) if c >= float(start) * 0.5 else c


def reading(row: dict | None, start: float, now) -> dict | None:
    """{c: zero-based cash, r: realized today, t, s: the session's trading date or None (close-to-open window)} or None (stale)."""
    if not isinstance(row, dict) or not row.get("fresh"):
        return None
    c, r = zero_cash(row.get("cash"), start), _f(row.get("realized"))
    if c is None or r is None:
        return None
    from . import payout_autopilot as PA
    return {"c": round(c, 2), "r": round(r, 2), "t": int(now), "s": PA.in_session(now)}


def drop(prev: dict | None, cur: dict) -> float | None:
    """The non-trading cash drop between two readings ($, + = money left), or None (no comparable previous reading). Pure."""
    if not isinstance(prev, dict) or _f(prev.get("c")) is None or _f(prev.get("r")) is None:
        return None
    if float(cur["t"]) - (_f(prev.get("t"), 0.0) or 0.0) > STALE_ANCHOR_S:
        return None
    dc = float(cur["c"]) - float(prev["c"])
    same_day = -(dc - (float(cur["r"]) - float(prev["r"])))      # realized not reset in between
    new_day = -(dc - float(cur["r"]))                              # realized reset in between (the new day's realized only)
    s0, s1 = prev.get("s"), cur.get("s")
    if float(cur["r"]) == 0.0 and float(prev["r"]) != 0.0:
        d = new_day                                                # a reset seen: realized exactly $0 after a non-zero
    elif s0 and s1 and s0 == s1:
        d = same_day                                               # the same session: no reset inside it
    elif s0 and s1:
        d = new_day                                                # a whole close-to-open window between: reset
    else:
        d = min(same_day, new_day)                                 # a reading inside the window: either, the smaller
    return round(d, 2)


def candidate(prev: dict | None, cur: dict) -> float | None:
    """The payout-sized non-trading cash drop since the previous reading, or None. Pure."""
    d = drop(prev, cur)
    if d is None or d < MIN_DROP or cur["c"] < 0 or d > (_f(prev.get("c"), 0.0) or 0.0) + 1.0:
        return None                     # not payout-sized / a blown account / more than the profit there was
    return d


def already_recorded(payouts: dict | None, amount: float, day: str) -> bool:
    d0 = dt.date.fromisoformat(day)
    for k, v in (payouts or {}).items():
        try:
            if abs(float(v) - amount) <= SAME_TOL and abs((dt.date.fromisoformat(str(k)[:10]) - d0).days) <= SAME_DAYS:
                return True
        except (TypeError, ValueError):
            continue
    return False


def code_of(x: dict) -> str:
    """The payout's STABLE code ("P7"): its own id, never a position (lead RT 2026-12-03: positions renumber when one expires)."""
    return f"P{int(x['id'])}"


def alert_of(p: dict) -> dict:
    from . import rapid as R
    lab, amt, c = p["label"], p["amount"], code_of(p)
    return {"key": f"paydetect:{p['id']}",
            "title": f"{lab}: {usd(amt)} left NinjaTrader cash, a payout? Reply YES {c} to record it"[:120],
            "body": (f"NinjaTrader's cash fell {usd(amt)} on {p['day']} with no trade behind it. If MFFU paid this payout, reply YES {c} "
                     f"here (or TRADE_HOME -> P) and Olympus records it ({usd(amt * R.SPLIT)} to you) so the $250-since-the-last rule "
                     f"and the buffer stay right. MFFU paid another amount: YES {c} <amount>, e.g. YES {c} 700. Not a payout: NO {c}. "
                     f"A plain yes is never taken; nothing is recorded without YES {c}.")[:600]}


# ------------------------------------------------------------------------------------------------ the PC
def funded_slots() -> dict:
    """{NinjaTrader Name: {key, label, start, payouts}} of the FUNDED Rapid slots. Never raises."""
    out = {}
    try:
        from . import rapid as R
        for slot in R.SLOTS:
            blk = R.read(R.slot_path(slot))
            if not blk or blk.get("stage") != "funded":
                continue
            P = R.plan_info(blk)
            out[str(blk["account"]).strip()] = {"key": slot, "label": P["label"] + (f" #{R.slot_no(slot)}" if slot != "rapid" else ""),
                                                "start": float(P["start"]), "payouts": dict(blk.get("payouts") or {})}
    except Exception:  # noqa: BLE001
        pass
    return out


def _nt_rows(now) -> dict:
    try:
        from . import nt_money as M
        return M.rows(None, now)
    except Exception:  # noqa: BLE001
        return {}


def _send(a: dict) -> bool:
    try:
        from . import alert_bus as AB
        r = AB.send_critical({"kind": "report", "key": a["key"], "title": a["title"], "body": a["body"],
                              "notify_type": "account_status", "report": True}, wait=True)
        return r in ("sent", "queued", "dup")
    except Exception:  # noqa: BLE001
        return False


def tick(now=None, root: str | None = None, rows: dict | None = None, slots: dict | None = None, sender=None) -> dict:
    """One run: new anchors, new candidates asked once (a failed send retried next run), old ones expired. Never raises."""
    now = time.time() if now is None else float(now)
    p = _path(root)
    try:
        from . import nt_money as M
        st = _rj(p, {}) or {}
        anc, pend, done = st.setdefault("anchor", {}), st.setdefault("pending", []), st.setdefault("done", [])
        slots = funded_slots() if slots is None else slots
        rows = _nt_rows(now) if rows is None and slots else (rows or {})
        day = trading_day(now)
        new = []
        for nm, s in slots.items():
            cur = reading(M.find(rows, nm), s["start"], now)
            if cur is None:
                continue
            amt = candidate(anc.get(nm), cur)
            anc[nm] = cur
            if amt is None or already_recorded(s.get("payouts"), amt, day):
                continue
            if any(x.get("nm") == nm and abs(x["amount"] - amt) <= SAME_TOL for x in pend):
                continue
            st["seq"] = int(st.get("seq") or 0) + 1
            x = {"id": st["seq"], "nm": nm, "key": s["key"], "label": s["label"], "amount": amt, "day": day, "t": int(now), "sent": False}
            pend.append(x)
            new.append(x)
        keep = []
        by_key = {s["key"]: s for s in slots.values()}
        for x in pend:                                   # unanswered too long: dropped, nothing recorded
            if now - x["t"] > EXPIRE_DAYS * 86400:
                done.append({**x, "end": "expired", "te": int(now)})
            elif x["key"] in by_key and already_recorded(by_key[x["key"]].get("payouts"), x["amount"], x["day"]):
                done.append({**x, "end": "by_hand", "te": int(now)})     # recorded by hand meanwhile: never asked / recorded twice
            else:
                keep.append(x)
        st["pending"] = pend = keep
        for x in pend:
            if not x.get("sent"):
                x["sent"] = bool((sender or _send)(alert_of(x)))
        st["done"] = done[-KEEP_DONE:]
        st["t"] = int(now)
        _wj(p, st)
        return {"new": [{k: x[k] for k in ("label", "amount", "day", "sent")} for x in new], "waiting": len(pend)}
    except Exception as e:  # noqa: BLE001
        return {"error": e.__class__.__name__}


def answer(word: str, code=None, root: str | None = None, now=None, recorder=None, amount=None) -> str:
    """The owner's Telegram "YES P7" / "NO P7" ("YES P7 650": MFFU's real $ instead of the cash drop). Only a stable code that is
    waiting records anything: no code, an unknown, expired or already answered one = a clear reply, nothing recorded (lead RT
    2026-12-03). yes -> engine/payout_autopilot.record (the slot + the ledger). Never raises."""
    now = time.time() if now is None else float(now)
    p = _path(root)
    try:
        st = _rj(p, {}) or {}
        pend = [x for x in st.get("pending") or [] if isinstance(x, dict)]
        if code is None:
            if not pend:
                return "No payout is waiting for a YES (Olympus asks when NinjaTrader's cash drops by a payout)."
            return ("Which payout? Reply with its code: " + "; ".join(f"YES {code_of(x)} = {x['label']} {usd(x['amount'])} on {x['day']}"
                                                                       for x in pend) + ". A plain yes is never taken.")[:600]
        m = re.fullmatch(r"[Pp]?(\d{1,6})", str(code).strip())
        cid = int(m.group(1)) if m else None
        c = f"P{cid}" if cid is not None else str(code)[:8]
        x = next((y for y in pend if int(y.get("id") or 0) == cid), None)
        if x is None:
            old = next((y for y in reversed(st.get("done") or []) if isinstance(y, dict) and int(y.get("id") or 0) == cid), None)
            why = {"expired": f"it expired after {EXPIRE_DAYS} days without an answer, nothing was recorded (TRADE_HOME -> P records it by hand)",
                   "by_hand": "it was already recorded by hand", "yes": "it was already recorded",
                   "no": "you said it was not a payout"}.get((old or {}).get("end"), "no payout has that code")
            return f"{c} is not waiting: {why}. Nothing recorded."
        if word == "no":
            say = f"OK: {x['label']} {usd(x['amount'])} on {x['day']} ({c}) is NOT recorded as a payout."
            end = "no"
        else:
            amt = round(float(amount), 2) if _f(amount) and float(amount) > 0 else x["amount"]
            if recorder is not None:
                r = recorder(x["key"], amt, x["day"])
            else:
                from . import payout_autopilot as PA
                r = PA.record(x["key"], amt, x["day"])
            if not (r or {}).get("ok"):
                return f"Could not record {c} ({(r or {}).get('error') or 'unknown'}); nothing changed. Use TRADE_HOME -> P."
            say, end = f"{x['label']} ({c}): " + str(r.get("say") or f"recorded {usd(amt)}."), "yes"
            x = {**x, "amount": amt}
        st["pending"] = [y for y in pend if y.get("id") != x.get("id")]
        st["done"] = ((st.get("done") or []) + [{**x, "end": end, "te": int(now)}])[-KEEP_DONE:]
        _wj(p, st)
        return say[:600]
    except Exception as e:  # noqa: BLE001
        return f"Payout reply failed ({e.__class__.__name__}); nothing recorded."


def drops_on(day: str, root: str | None = None) -> dict:
    """{NinjaTrader Name: $} of the payout drops of this day that are waiting or confirmed (nt_recon adds them back). Never raises."""
    out: dict = {}
    try:
        st = _rj(_path(root), {}) or {}
        for x in st.get("pending") or []:
            if x.get("day") == day and x.get("nm"):
                out[x["nm"]] = out.get(x["nm"], 0.0) + float(x["amount"])
        for x in st.get("done") or []:
            if x.get("day") == day and x.get("end") == "yes" and x.get("nm"):
                out[x["nm"]] = out.get(x["nm"], 0.0) + float(x["amount"])
    except Exception:  # noqa: BLE001
        pass
    return out


def main(argv=None) -> int:
    st = _rj(_path(None), {}) or {}
    pend = st.get("pending") or []
    if not pend:
        print("No payout waiting for a YES.")
    for x in pend:
        print(f"{code_of(x)}. {x['label']} {usd(x['amount'])} on {x['day']} ({'asked' if x.get('sent') else 'not sent yet'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
