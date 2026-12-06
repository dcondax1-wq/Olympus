"""ATLAS FUNDED PAYOUT CARD (h2-payoutcard 2026-12-02, lead: "ATLAS funded payout autopilot from NinjaTrader-true balance").

READ-ONLY towards MFFU and the broker: it NEVER requests a payout (the owner does, in the MFFU dashboard), never arms, routes or
sizes. It adds what engine/payout_autopilot (the bot's book) cannot see: NinjaTrader's OWN cash for the funded account.

  1. THE PLAN   ATLAS's funded tracker (engine/account_b.funded_status -> engine/funded_life.track: 48 h after the first funded
                trade, >= 2 traded days in the cycle, best day <= 50%, $250-$1,000 a request, $1,100 buffer, payouts 1-4 only)
                with the balance taken from NinjaTrader's accounts.csv row (engine/nt_money: MFFU shows sim funded cash from $0).
                -> when the first payout may be requested (date), how much (whole $, the $1,100 buffer kept), which days
                (any CME trading day after the 16:10 ET close; the next one 2 traded days and $250 made later), a forecast date
                at the account's own pace when it is not there yet, and what blocks it now.
  2. ONE ALERT  the first close (after 16:10 ET) at which NinjaTrader's numbers make the payout eligible: ONE phone line, once per
                payout number. When the autopilot's own "REQUEST PAYOUT TODAY" already says the same $ (within $5), nothing more
                is sent. When the book and NinjaTrader disagree, ONE correction: "request $X, not $Y" or "HOLD: NinjaTrader shows
                $A, the book $B" (12-02: the owner's hand stop move made the book and NinjaTrader $680 apart).
  3. DECIDE     the same moment, ONE Decide card proposal (tools/web_public/business/decisions.json schema) in
                data/payout_card.json; the status post carries the small "pyc" block; the cloud adds the card once with
                `python -X utf8 -m engine.payout_card decide` (an id already on the list, any status, is never added again).

No NinjaTrader row (stale / not running): the card uses the book (src "bot") and sends no alert (the autopilot already does).

  python -X utf8 -m engine.payout_card                  the plan now (this PC's files)
  python -X utf8 -m engine.payout_card decide [--feed tools/web_public/status_feed.json] [--dry]
Tests: python -X utf8 -m tests.test_payout_card
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
STATE_NAME = "payout_card.json"                   # data/ (gitignored): the plan, the card once eligible, the alert keys sent
DECISIONS = os.path.join(ROOT, "tools", "web_public", "business", "decisions.json")
NAME = "ATLAS funded 25K"
START_25K = 25000.0
SAME_USD = 5.0                                     # the book's and NinjaTrader's request within $5 = the same alert
TYPICAL_DAY = 150.0                                # engine/funded_life builder25k typical_day (no cycle yet)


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


def _wd(day: str) -> str:
    return dt.date.fromisoformat(day).strftime("%a %b %-d") if os.name != "nt" else dt.date.fromisoformat(day).strftime("%a %b %d")


def trading_days(day: str, n: int, include: bool = True) -> list:
    """The next n CME trading days from day (day itself when include and it trades)."""
    from . import payout_autopilot as PA
    d = dt.date.fromisoformat(day)
    out = []
    if not include:
        d += dt.timedelta(days=1)
    guard = 0
    while len(out) < n and guard < 400:            # rt: 40 calendar days capped a slow forecast at ~28 trading days
        if PA.close_of(d) is not None:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
        guard += 1
    return out


# ------------------------------------------------------------------------------------------------ the pure plan
def plan(t: dict, nt_profit=None, today: str | None = None) -> dict:
    """ATLAS's funded tracker (account_b.compact_tracker keys) + NinjaTrader's profit (MFFU's $0-based view, None = not read)
    -> the payout plan. Pure (the calendar only)."""
    t = t if isinstance(t, dict) else {}
    today = today or str(t.get("today") or dt.date.today().isoformat())
    book = _f(t.get("profit"), 0.0) or 0.0
    ntp = _f(nt_profit)
    src = "nt" if ntp is not None else "bot"
    prof = round(ntp if ntp is not None else book, 2)
    gap = round(prof - book, 2)
    buf = _f(t.get("buffer"), 1100.0)
    pmin, pmax = _f(t.get("request_min"), 250.0), _f(t.get("request_max"), 1000.0)
    split = _f(t.get("split"), 0.8)
    n = int(_f(t.get("payouts_n"), 0) or 0)
    first_min = bool(t.get("first_at_min")) and n == 0
    ask_amt = pmin if first_min else _f(t.get("ask_amount"), pmax)
    above = round(prof - buf, 2)
    amount = float(min(pmax, math.floor(above))) if above >= pmin else 0.0
    # the cycle's profit moves with the book-vs-NinjaTrader gap (a hand close / a mis-booked exit belongs to a cycle day)
    cprof = round((_f(t.get("cycle_profit"), 0.0) or 0.0) + gap, 2)
    best = _f(t.get("best_day"), 0.0) or 0.0
    cdays, cneed = int(_f(t.get("cycle_days"), 0) or 0), int(_f(t.get("cycle_days_need"), 2) or 2)
    efrom = t.get("eligible_from")
    why = []
    lost = bool(t.get("lost")) or (src == "nt" and prof <= (_f(t.get("floor"), START_25K - 1000.0) - START_25K))
    if lost:
        why.append("the max-loss floor was reached: the funded account is gone")
    if n >= 4:
        why.append("4 payouts taken: do NOT take #5 (MFFU moves you to live, every sim account sleeps)")
    if not efrom:
        why.append("no funded trade yet (the first request comes 48 h after the first trade)")
    elif today < str(efrom):
        why.append(f"first request from {efrom} (48 h after the first funded trade)")
    if above < pmin:
        why.append(f"{usd(max(0.0, prof))} profit, MFFU pays from {usd(buf + pmin)} ({usd(buf + pmin - prof)} to go)")
    if cdays < cneed:
        why.append(f"{cdays} of {cneed} traded days in this cycle")
    if cprof > 0 and best > 0.5 * cprof + 1e-9:
        why.append(f"best day {usd(best)} is over 50% of the cycle's {usd(cprof)}: trade more days")
    if n and 0 < cprof < pmin:
        why.append(f"{usd(cprof)} made since the last payout, MFFU needs {usd(pmin)}")
    eligible = not why
    ready = eligible and above >= ask_amt
    pace = round(cprof / cdays, 2) if cdays and cprof > 0 else TYPICAL_DAY
    pace = max(25.0, pace)

    def when(need_profit):
        """The forecast day: the traded days the $ needs at this pace (and the cycle's 2 days), never before the 48 h day."""
        k = int(math.ceil(need_profit / pace)) if need_profit > 0 else 0
        k = max(k, cneed - cdays, 0)
        d = trading_days(today, k, include=False)[-1] if k else today
        if efrom and d < str(efrom):
            d = trading_days(str(efrom), 1)[0]
        return d
    eta_min = None if eligible or lost or n >= 4 else when(buf + pmin - prof)
    eta_plan = None if ready or lost or n >= 4 else when(buf + ask_amt - prof)
    days = trading_days(today, 3) if eligible else ([] if eta_min is None else trading_days(eta_min, 3))
    return {"v": 1, "name": NAME, "today": today, "src": src, "profit": prof, "book_profit": round(book, 2), "gap": gap,
            "buffer": buf, "pay_min": pmin, "pay_max": pmax, "split": split, "payouts_n": n, "next_n": n + 1,
            "first_at_min": first_min, "ask_amount": ask_amt, "ask_goal": round(buf + ask_amt, 2),
            "eligible_at": round(buf + pmin, 2), "above_buffer": above, "eligible": eligible, "ready": ready,
            "amount": amount if eligible else 0.0, "mffu_max_now": amount, "to_you": round((amount if eligible else 0.0) * split, 2),
            "keep": round(prof - (amount if eligible else 0.0), 2), "eligible_from": efrom, "cycle_profit": cprof,
            "cycle_days": cdays, "cycle_days_need": cneed, "best_day": best, "pace": pace, "eta_eligible": eta_min,
            "eta_plan": eta_plan, "days": days, "why": why[:4], "lost": lost, "stop4": n >= 4,
            "acct_start": str(t.get("start") or ""), "cycle_start": str(t.get("cycle_start") or t.get("start") or "")}


def line(p: dict) -> str:
    """One plain sentence for the phone."""
    if p.get("lost"):
        return f"{p['name']}: the funded account is gone (max-loss floor)."
    if p.get("stop4"):
        return f"{p['name']}: 4 payouts taken. Do NOT take #5: close the account."
    src = "NinjaTrader" if p.get("src") == "nt" else "the bot's book"
    if p.get("eligible"):
        return (f"{p['name']}: payout #{p['next_n']} allowed now: request {usd(p['amount'])} ({usd(p['to_you'])} to you), "
                f"{usd(p['keep'])} stays in (buffer {usd(p['buffer'])}); after any 16:10 ET close. ({src})")
    return (f"{p['name']}: {usd(p['profit'])} profit ({src}); payout from {usd(p['eligible_at'])}, about "
            f"{_wd(p['eta_eligible']) if p.get('eta_eligible') else '?'} at {usd(p['pace'])} a traded day; "
            f"{next((w for w in p.get('why') or [] if 'MFFU pays from' not in w), 'building')}.")


# ------------------------------------------------------------------------------------------------ the Decide card
def card_id(p: dict) -> str:
    st = str(p.get("acct_start") or "").replace("-", "")[:8] or "0"
    return f"atlas-payout{int(p.get('next_n') or 1)}-{st}"


def _hol(day) -> str:
    """WORKLIST #10: the holiday payout-timing line (payout_autopilot.holiday_note) with a leading space, or ''."""
    from . import payout_autopilot as PA
    h = PA.holiday_note(day) if day else ""
    return " " + h if h else ""


def card(p: dict) -> dict:
    """The Decide card item (business/decisions.json schema). Only for an eligible plan."""
    n, amt = int(p["next_n"]), float(p["amount"])
    small = amt < float(p["pay_max"]) - 0.5
    q = (f"ATLAS funded: request payout #{n} now, {usd(amt)} ({usd(p['to_you'])} to you)?" if not small else
         f"ATLAS funded: take payout #{n} now at {usd(amt)} ({usd(p['to_you'])} to you), or wait for the full "
         f"{usd(p['pay_max'])} at {usd(p['buffer'] + p['pay_max'])} profit?")
    rec = "yes" if (not small or p.get("first_at_min")) else "later"
    rwhy = ("It is the full request: nothing to wait for." if not small else
            "Your plan since 2026-11-23: the FIRST payout small and soon, so the money buys more accounts." if p.get("first_at_min")
            else "Each Builder gives only 4 payouts: a small one uses a slot. Wait for the full request.")
    return {"id": card_id(p), "question": q[:200],
            "why": (f"NinjaTrader shows {usd(p['profit'])} profit on the funded account (MFFU from $0); MFFU pays what sits "
                    f"above the {usd(p['buffer'])} buffer, {usd(p['pay_min'])}-{usd(p['pay_max'])} a request, after the 16:10 ET "
                    f"close; {usd(p['keep'])} stays in.")[:240] if p.get("src") == "nt" else
                   (f"The bot's book shows {usd(p['profit'])} profit (NinjaTrader not read); MFFU pays above the "
                    f"{usd(p['buffer'])} buffer.")[:240],
            "impact": (f"+{usd(p['to_you'])} to you now (80% of {usd(amt)}); payout {n} of 4 (never take #5). The bot never "
                       "requests it: you do, in MFFU -> Payouts, then TRADE_HOME -> P.")[:240],
            "impact_usd": int(round(p["to_you"])), "options": ["yes", "no", "later"], "status": "open",
            "recommend": rec, "recommend_why": rwhy,
            "source": "engine/payout_card.py on the PC (data/payout_card.json, status block pyc) + NinjaTrader's cash",
            "applies": "YES = you request it in the MFFU dashboard yourself (Payouts); nothing changes in the bot."
                       + _hol(p.get("today")),
            "risk": f"After it MFFU's floor sits at +$100; the {usd(p['buffer'])} buffer is what protects the account.",
            "added": p.get("today") or dt.date.today().isoformat(), "from": "payout_card"}


def add_card(item: dict, path: str = DECISIONS) -> dict:
    """Add a payout card to the Decide list once (an id already there, any status, is never added again)."""
    doc = _rj(path)
    if not isinstance(doc, dict) or not isinstance(doc.get("items"), list):
        return {"ok": False, "why": "decisions.json missing or not the Decide card"}
    if not isinstance(item, dict) or not str(item.get("id", "")).startswith("atlas-payout") or "$" not in str(item.get("question")):
        return {"ok": False, "why": "not a payout card"}
    if any(str(i.get("id")) == item["id"] for i in doc["items"] if isinstance(i, dict)):
        return {"ok": True, "added": False, "why": "already on the Decide card"}
    doc["items"] = doc["items"] + [dict(item, status="open")]
    doc["updated"] = dt.date.today().isoformat()
    _wj(path, doc)
    return {"ok": True, "added": True}


# ------------------------------------------------------------------------------------------------ the status block
def tiny(p: dict | None, card_on: bool = False) -> dict | None:
    """The "pyc" status block (no ids, < 260 bytes)."""
    if not isinstance(p, dict):
        return None
    out = {"s": src_state(p), "src": p.get("src"), "p": round(_f(p.get("profit"), 0.0)), "gap": round(_f(p.get("gap"), 0.0)),
           "n": p.get("next_n"), "amt": round(_f(p.get("amount"), 0.0)), "you": round(_f(p.get("to_you"), 0.0)),
           "keep": round(_f(p.get("keep"), 0.0)), "at": round(_f(p.get("eligible_at"), 0.0)), "from": p.get("eligible_from"),
           "eta": p.get("eta_eligible"), "etap": p.get("eta_plan"), "st": p.get("acct_start"), "fm": 1 if p.get("first_at_min") else 0,
           "max": round(_f(p.get("pay_max"), 1000.0)), "buf": round(_f(p.get("buffer"), 1100.0)), "day": p.get("today")}
    if card_on and p.get("eligible"):
        out["card"] = card_id(p)
    return out


def src_state(p: dict) -> str:
    return ("lost" if p.get("lost") else "stop" if p.get("stop4") else "ready" if p.get("ready") else
            "eligible" if p.get("eligible") else "building")


def card_from_feed(feed) -> dict | None:
    """The status post's "pyc" block -> the card (rebuilt from its numbers). None unless it carries a card id."""
    b = feed.get("pyc") if isinstance(feed, dict) else None
    if not isinstance(b, dict) or not b.get("card"):
        return None
    amt = _f(b.get("amt"), 0.0) or 0.0
    if amt <= 0:
        return None
    p = {"next_n": int(_f(b.get("n"), 1) or 1), "amount": amt, "to_you": _f(b.get("you"), amt * 0.8), "pay_max": _f(b.get("max"), 1000.0),
         "pay_min": 250.0, "buffer": _f(b.get("buf"), 1100.0), "profit": _f(b.get("p"), 0.0), "keep": _f(b.get("keep"), 0.0),
         "src": b.get("src"), "first_at_min": bool(b.get("fm")), "acct_start": b.get("st"), "today": b.get("day")}
    c = card(p)
    return c if c["id"] == b.get("card") else None


# ------------------------------------------------------------------------------------------------ alerts
def alerts(p: dict, view: dict | None, now, sent: dict | None = None) -> list:
    """The alerts due now ({key, title, body, covered}). view = the autopilot's view of ATLAS (payout_autopilot.builder) or None.
    covered = True: the autopilot already says the same, mark the key, send nothing. Pure."""
    from . import payout_autopilot as PA
    sent = sent or {}
    out = []
    day = PA.after_close(now)
    if not day or p.get("src") != "nt" or p.get("lost") or p.get("stop4"):
        return out
    st, n = p.get("acct_start") or "-", p.get("next_n")
    view = view or {}
    ap_ready, ap_amt = bool(view.get("ready")), _f(view.get("amount"), 0.0) or 0.0
    if p.get("eligible") and p.get("amount", 0) > 0:
        key = f"pcard:elig:{st}:{n}"
        if key in sent:
            return out
        if ap_ready and abs(ap_amt - p["amount"]) <= SAME_USD:
            return [{"key": key, "covered": True, "title": "", "body": ""}]
        steps = PA.STEPS.format(acct=p["name"], amt=usd(p["amount"]))
        if ap_ready:
            title = f"PAYOUT: request {usd(p['amount'])}, not {usd(ap_amt)} ({p['name']}, NinjaTrader)"
        else:
            title = f"PAYOUT ALLOWED: {p['name']} can request {usd(p['amount'])}"
        body = (f"NinjaTrader shows {usd(p['profit'])} profit (MFFU from $0). MFFU pays above the {usd(p['buffer'])} buffer: request "
                f"{usd(p['amount'])}, {usd(p['to_you'])} reaches you, {usd(p['keep'])} stays in. Payout {n} of 4."
                + ("" if p.get("ready") else f" Your plan waits for {usd(p['ask_amount'])} at {usd(p['ask_goal'])}: the Decide card asks.")
                + " " + steps)
        title, body = PA.with_holiday(title, body, day)             # WORKLIST #10: last, never cutting a step
        out.append({"key": key, "covered": False, "title": title[:120], "body": body[:600]})
    elif ap_ready and ap_amt > 0:
        key = f"pcard:hold:{st}:{n}"
        if key not in sent:
            out.append({"key": key, "covered": False,
                        "title": f"HOLD the payout: NinjaTrader shows {usd(p['profit'])}, the bot's book {usd(p['book_profit'])}"[:120],
                        "body": (f"{p['name']}: the bot said request {usd(ap_amt)}, but NinjaTrader's cash is {usd(p['gap'])} "
                                 f"{'below' if p['gap'] < 0 else 'off'} the bot's book ({(p.get('why') or ['not eligible'])[0]}). "
                                 "MFFU goes by its own numbers (= NinjaTrader's): do not request yet. The book corrects at the "
                                 "18:00 roll.")[:600]})
    return out


def _send(a: dict) -> bool:
    try:
        from . import alert_bus as AB
        r = AB.send_critical({"kind": "report", "key": a["key"], "title": a["title"], "body": a["body"],
                              "notify_type": "account_status", "report": True}, wait=True)
        return r in ("sent", "queued", "dup")
    except Exception:  # noqa: BLE001
        return False


# ------------------------------------------------------------------------------------------------ the PC's numbers
def nt_profit_for(account_name, rows: dict | None = None, folder=None, now=None):
    """NinjaTrader's profit for the funded 25K (MFFU's $0 view), or None (no fresh / sane row)."""
    try:
        from . import nt_money as M
        rws = M.rows(folder, now) if rows is None else rows
        m = M.money(M.find(rws, account_name), START_25K, 1000.0, 1500.0)
        return None if not m else round(float(m["profit"]), 2)
    except Exception:  # noqa: BLE001
        return None


def gather(today: str | None = None, rows: dict | None = None, folder=None, now=None):
    """(the plan, the autopilot's view) for ATLAS's funded account, or (None, None). Never raises."""
    try:
        from . import account_b as AB
        from . import payout_autopilot as PA
        s = AB.funded_status(today=today)
        if not s.get("ok"):
            return None, None
        t = s.get("tracker") or {}
        p = plan(t, nt_profit_for(s.get("account"), rows, folder, now), today=today or t.get("today"))
        return p, PA.builder(t, "atlas")
    except Exception:  # noqa: BLE001
        return None, None


def tick(now=None, root: str = ROOT, sender=None, pv=None) -> dict:
    """One run (tools/pc_report after_run, every 15 min): plan -> data/payout_card.json, the alert (once), the card (once).
    pv = (plan, view) for tests. Never raises."""
    now = time.time() if now is None else float(now)
    path = os.path.join(root, "data", STATE_NAME)
    try:
        from . import payout_autopilot as PA
        today = PA.in_session(now) or PA.after_close(now) or dt.datetime.fromtimestamp(now, ET).date().isoformat()
        p, view = pv if pv is not None else gather(today, now=now)
        st = _rj(path, {}) or {}
        sent = st.get("sent") if isinstance(st.get("sent"), dict) else {}
        res = []
        if p:
            for a in alerts(p, view, now, sent):
                ok = True if a["covered"] else bool((sender or _send)(a))
                if ok:
                    sent[a["key"]] = int(now)
                res.append({**a, "sent": ok})
            cards = st.get("cards") if isinstance(st.get("cards"), dict) else {}
            if p.get("eligible") and p.get("src") == "nt" and card_id(p) not in cards:
                cards[card_id(p)] = card(p)
            st.update(t=int(now), plan=p, cards=cards)
        st["sent"] = sent
        _wj(path, st)
        return {"plan": p, "alerts": res}
    except Exception as e:  # noqa: BLE001
        return {"error": e.__class__.__name__, "alerts": []}


def nt_best_day(root: str = ROOT, cycle_start: str | None = None, label: str = NAME) -> float | None:
    """e2-bestday 2026-12-03: NinjaTrader's OWN best day of this payout cycle (MFFU's 50% rule): the largest day $ of this account in
    data/nt_recon.json (engine/nt_recon: NinjaTrader's cash change close to close, a detected payout added back) from cycle_start on.
    None = no NinjaTrader day in the cycle yet. Never raises."""
    try:
        st = _rj(os.path.join(root, "data", "nt_recon.json"))
        best = None
        for h in (st or {}).get("hist") or []:
            if not isinstance(h, dict) or (cycle_start and str(h.get("day") or "") < str(cycle_start)):
                continue
            for r in h.get("rows") or []:
                v = _f(r.get("nt_day")) if isinstance(r, dict) and r.get("label") == label else None
                if v is not None and (best is None or v > best):
                    best = v
        return None if best is None else round(best, 2)
    except Exception:  # noqa: BLE001
        return None


def read_tiny(root: str = ROOT, now=None, max_age_s: int = 6 * 3600) -> dict | None:
    """The status post's "pyc" block from data/payout_card.json (None when missing, older than 6 h, or nothing to act on: still
    building with the book within $5 of NinjaTrader; red team 2026-12-02: the two ext posts have ~400 B left for pyc + pps + recon)."""
    st = _rj(os.path.join(root, "data", STATE_NAME))
    if not isinstance(st, dict) or not isinstance(st.get("plan"), dict):
        return None
    now = time.time() if now is None else float(now)
    if now - (_f(st.get("t"), 0.0) or 0.0) > max_age_s:
        return None
    p = st["plan"]
    bdn = nt_best_day(root, p.get("cycle_start") or None)
    bdb = _f(p.get("best_day"))
    # lead RT 2026-12-03 (D3): NinjaTrader's days are only the RECONCILED ones (after 18:05 ET), so today's big day can be missing: the
    # 50% rule takes the larger of NinjaTrader's and the book's best day (the conservative side), never NinjaTrader's alone
    bd = None if bdn is None else (bdn if bdb is None else max(bdn, bdb))
    half = 0.5 * (_f(p.get("cycle_profit"), 0.0) or 0.0)
    # news only when NinjaTrader's best day flips MFFU's 50% verdict against the book's (the ext posts are full: no post for a few $)
    bd_news = bd is not None and (bdb is None or (bd <= half) != (bdb <= half))
    if src_state(p) == "building" and abs(_f(p.get("gap"), 0.0) or 0.0) <= SAME_USD and not bd_news:
        return None                                # rt: the ext posts are full; "building" with no book gap tells nobody anything
    out = tiny(p, card_on=card_id(p) in (st.get("cards") or {}))
    if out is not None and bd is not None:
        out["bd"] = round(bd)                      # e2-bestday: max(NinjaTrader's best day this cycle, the book's): the phone's 50% rule
        if bdb is not None:
            out["bdb"] = round(bdb)                # the book's, for "NinjaTrader $X, the book $Y"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="engine.payout_card", description="ATLAS funded payout card (read-only)")
    ap.add_argument("cmd", nargs="?", choices=("show", "decide"), default="show")
    ap.add_argument("--feed", help="the merged status post (default tools/web_public/status_feed.json)")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "decide":
        f = _rj(a.feed or os.path.join(ROOT, "tools", "web_public", "status_feed.json"))
        if isinstance(f, dict) and not f.get("pyc") and isinstance(f.get("ext"), dict):
            f = f["ext"]
        c = card_from_feed(f)
        if c is None:
            print("No payout card in the PC's post (not eligible yet).")
            return 0
        print(json.dumps(c, indent=1) if a.dry else json.dumps(add_card(c)))
        return 0
    p, _v = gather()
    if not p:
        print("ATLAS's account is not funded on this PC (or its files are missing).")
        return 0
    print(line(p))
    print(json.dumps(p, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
