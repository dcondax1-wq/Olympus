"""GOALS page data (owner 2026-11-18: "Goals: next plans for me"). Writes tools/web_public/business/goals.json for
tools/web_public/business/goals.html: this week's steps with dates, the money ladder (milestones with done / next / later
chips), the rules that protect the accounts, and the decisions waiting on the owner.

  python tools/money/goals_build.py              rebuild from the files + the live board (git fetch + ntfy; offline if that fails)
  python tools/money/goals_build.py --offline    the same from the repo only
  python tools/money/goals_build.py --print      print the JSON instead of writing it

Sources (read only):
  research/lab/money_plan.json   tools/money/money_plan.py (2026-11-18 night-money): tonight's accounts on one Monte Carlo
                                 (the dates are its medians; the same numbers as the Money plan page, business/plan.html)
  research/lab/fleet_plan.json   tools/money/fleet_plan.py (2026-11-17): the fallback when money_plan.json is missing
  research/lab/rapid25.json      tools/money/rapid25.py: Rapid EOD 25K / 50K eval and funded numbers
  research/lab/payday_plan.json  tools/money/payday_plan.py (2026-11-20 night-payday): each account's FIRST PAYOUT date from
                                 today's balances (median + 80% range) and the chance one pays by Dec 31 / Jan 15: the ladder's
                                 payout milestones use it when present
  tools/web_public/business/accounts.json   the plan (stages, ATLAS funded payouts) and the "decisions"
  tools/board.py gather          the live board: which accounts the PC / owner say passed or are funded, and every account's
                                 numbers (day-1218-moneylive: "where you are now" and the milestones' "needs $X with $Y of room"
                                 are the board's, = python tools/board.py read and tools/money/acct_now.py, each with where + when
                                 it is from; never a typed-in balance: the 50K said Nov 17's "$3,807 with $1,025 of room" a month)
THE LEAD KEEPS IT CURRENT: edit WEEK below (mark "done": True when a step is finished) and re-run. Estimates only; the dates
are medians of a Jul-Oct 2026-like market. Never trades, arms or routes anything.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for p in (ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "money")):
    if p not in sys.path:
        sys.path.insert(0, p)

FLEET = os.path.join(ROOT, "research", "lab", "fleet_plan.json")
MONEY = os.path.join(ROOT, "research", "lab", "money_plan.json")
PAYDAY = os.path.join(ROOT, "research", "lab", "payday_plan.json")   # tools/money/payday_plan.py (2026-11-20): first payout dates
RAPID25 = os.path.join(ROOT, "research", "lab", "rapid25.json")
ACCOUNTS = os.path.join(ROOT, "tools", "web_public", "business", "accounts.json")
OUT = os.path.join(ROOT, "tools", "web_public", "business", "goals.json")

MKT = "H2"                        # the ladder's market: 2026 Jul-Oct-like (the honest middle; Jan-Jun was better)
BAD = "REF"                       # the bad case: 2021-25-like (no edge)
BUDGET = 150.0                    # the owner's budget for new evals out of pocket
PRICE = {"builder25k": 63.0, "builder50k": 91.8, "rapid25": 97.2, "rapid50": 165.0}   # CLUB prices (owner's real prices)
SPLIT = 0.8                       # Builder: you keep 80%
TAX = 0.3                         # the tax pot on every payout
ASK25 = 1000.0                    # funded 25K: the full $1,000 request at $2,100 profit (MFFU shows a sim-funded account from $0)
MIN25 = 250.0                     # owner 2026-11-23: the FIRST payout at MFFU's minimum, $250 at $1,350 (engine/mffu_view.money_view)

# This week. The lead edits this list (dates ET; "done": True once the owner did it). "status" is worked out from the date.
# "k7" marks a day of MFFU's 7-day rule, so every screen says the same thing with the PC off (renaissance/ren-live.js, jarvis/now.js):
#   names   the accounts, as the week file calls them (nq/week_review.json clock[].name)
#   before  the bot has to be on by then (the keep-alive trades 3:33 to 3:48 PM ET, engine/keepalive.py FULL_WINDOW)
#   if      the day only counts when this happened (the trade before it was missed)
#   act     the day the bot trades by itself, not a last day
# A row leaves the screens by itself once a PC report or the week file shows a later last day. Delete it here once the trades are confirmed.
_K7_2 = ["ATLAS 25K", "Rapid EOD 25K"]
_K7_3 = ["Zlarior 50K", "Zlarior 25K #2", "Rapid EOD 25K #2"]
_BY = "3:15 PM ET"
WEEK = [
    {"date": "2026-12-24", "what": "Christmas Eve: futures stop at 13:15 ET, closed Friday. The PC is off, nothing to do",
     "why": "No trades until Tue Jan 5 (your call). Every account is flat.", "done": False, "auto": True},
    {"date": "2026-12-28", "what": "Monday, before 3:15 PM ET: double-click START_BOT.bat on the PC, type your phrase",
     "why": "MFFU can close an account after 7 days without a trade. Last day Mon Dec 28: ATLAS 25K and Rapid EOD 25K. Last day Tue Dec 29: "
            "the 50K, 25K #2 and Rapid #2. Trading stays paused; the bot only places the 1-contract keep-alive. BOTS_BACK.bat is not enough: you stopped the bot, so it comes back unarmed.", "done": False,
     "k7": {"names": _K7_2, "before": _BY}},
    {"date": "2026-12-29", "what": "Only if Monday's trades were missed: bot on before 3:15 PM ET",
     "why": "If Monday's trades were missed, this is the last day for the 50K, 25K #2 and Rapid #2. If the bot traded on Monday, nothing to do.", "done": False,
     "k7": {"names": _K7_3, "before": _BY, "if": "Monday's trades were missed"}},
    {"date": "2026-12-31", "what": "Leave the PC and bot on until Thursday 4 PM ET",
     "why": "Monday's trades start a new 7 days. The bot sends the next keep-alive by itself Thu Dec 31 at 3:33 PM ET. "
            "If the PC is off then, the last day for all 5 accounts is Mon Jan 4, before 3:15 PM ET.", "done": False,
     "k7": {"names": _K7_2 + _K7_3, "before": _BY, "act": True}},
    {"date": "2027-01-04", "what": "Only if Thursday's trades were missed: bot on before 3:15 PM ET",
     "why": "If Thursday's trades were missed, this is the last day for all 5 accounts. If the bot traded on Thursday, nothing to do.", "done": False,
     "k7": {"names": _K7_2 + _K7_3, "before": _BY, "if": "Thursday's trades were missed"}},
    {"date": "2027-01-05", "what": "Decide: trading back on, ATLAS only?",
     "why": "The pause ends Tue Jan 5. Zlarior's strategy (LIT) stays off either way. Nothing starts without your words.", "done": False},
]

# 2026-12-24: trading is OFF (owner 12-22) and LIT is paused (owner 12-21), but the ladder still promised "50K passes ~Jan 6" and
# "$4,800 a month by spring" from a run with both on. While "on", undone milestones read "on hold" and carry last night's real odds.
# The lead edits this when the owner turns trading back on (then re-run payday_plan.py first).
HOLD = {"on": True, "until": "2027-01-05"}
HOLD_DROP = ("buy_r50", "r50_pass", "all5", "spring")   # owner 12-21: no new evals until one is lost, no Rapid 50K
# Chance by Jan 31 from a Jan 5 start, ATLAS alone, from the bot's OWN size functions: {name: {"2026": [reached, lost or stuck], "2021-25": ..}}
# in 100. 2026-12-24 evening: replaced the s-jan-start table, whose test skipped every trade too big for the account (the bot takes 1
# contract), so the 50K read 48 / 21 (really 36 / 6) and "lost" read 0. Rebuild: python3 -X utf8 research/foundry/s-size-live/evals.py
ODDS = os.path.join(ROOT, "research", "foundry", "s-size-live", "live_odds.json")

RULES = [
    ["Don't trade the accounts by hand",
     "The bot sizes every trade to the room left. A hand trade can break the max loss or the best-day rule and end the account. "
     "To stop, use STOP BOT."],
    ["The 7-day rule",
     "No trade for 7 calendar days and MFFU can close the account; on a funded account all its profit is lost. The bot pushes "
     "\"no trade for 5 days\". Then (and only then) place 1 MNQ in and out by hand. Watch holiday weeks."],
    ["30% of every payout to the tax pot",
     "The day a payout lands, move 30% to a separate savings account. A payout that lands January to March is due with the "
     "Apr 15, 2027 estimated tax payment (Jan 15 covers 2026 money; trading paid $0 in 2026)."],
    ["ZEUS changes: you say yes first",
     "Claude never changes how ZEUS trades (ZEUS Lab) without asking you. A pause / flatten button for the phone is coming."],
]


def _load(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default if default is not None else {}


def sessions(n: int, start: str) -> list:
    """n CME sessions from start (weekdays, full closures skipped), via tools/money/payout_plan.calendar."""
    try:
        import payout_plan as PP
        return PP.calendar(n, start)
    except Exception:  # noqa: BLE001
        out, d = [], dt.date.fromisoformat(start)
        while len(out) < n:
            if d.weekday() < 5 and d.strftime("%m-%d") not in ("12-25", "01-01"):
                out.append(d.isoformat())
            d += dt.timedelta(days=1)
        return out


def after(day: str, n: int) -> str:
    """The session n sessions after day (day itself = 0)."""
    nxt = (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
    return sessions(max(1, n), nxt)[max(1, n) - 1]


MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def when(day: str, approx: bool = True) -> str:
    d = dt.date.fromisoformat(day)
    return ("~" if approx else "") + f"{MN[d.month - 1]} {d.day}"


def usd(v) -> str:
    v = float(v)
    body = f"{abs(v):,.2f}" if abs(v - round(v)) >= 0.005 else f"{abs(round(v)):,}"
    return ("-$" if v < 0 else "$") + body


_BOARD = {}


def board_rows(offline: bool) -> tuple:
    """(accounts by key, pc dict) from tools/board.py gather; the plan rows when the board cannot be read."""
    try:
        import board as BD
        try:
            b = BD.gather(offline=offline)
        except Exception:  # noqa: BLE001
            b = BD.gather(offline=True)
        _BOARD["b"] = b
        return {r.get("key"): r for r in b.get("accounts") or [] if isinstance(r, dict)}, b.get("pc") or {}
    except Exception:  # noqa: BLE001
        return {}, {}


def label(r: dict) -> str:
    """Where + when a board row's numbers are from (tools/money/acct_now.py's words)."""
    try:
        import acct_now as AN
        return AN.row_label(r or {})
    except Exception:  # noqa: BLE001
        return str((r or {}).get("src") or "plan")


def hole_text(r: dict) -> str:
    """"$1,543.96 more with $1,376.94 of room (PC last report, Dec 17 19:55 ET)" from an eval's board row; "" when the board lacks
    either number (never made up)."""
    r = r or {}
    if r.get("to_pass") is None or r.get("room") is None:
        return ""
    return f"{usd(r['to_pass'])} more with {usd(r['room'])} of room ({label(r)})"


def funded_view(r: dict) -> dict:
    """A funded row in MFFU's terms (profit from $0) + the payout line, by the board's own function (engine/mffu_view)."""
    try:
        from engine.mffu_view import money_view, payout_line
    except Exception:  # noqa: BLE001
        return {}
    r = r or {}
    mv = money_view(r.get("balance"), r.get("floor"), r.get("room"), True, f"{r.get('plan') or ''} {r.get('name') or ''}",
                    first_at_min=r.get("first_at_min"), payouts_n=r.get("payouts_n"))
    return {**mv, "line": payout_line(mv)} if mv.get("balance") is not None else {}


def _plan_of(name: str):
    try:
        import board as BD
        return BD.plan_of(name)
    except Exception:  # noqa: BLE001
        return None


def payout_text(rows: dict) -> str:
    """ATLAS's payout rule as the board says it ("First payout: $250 at $1,350 ($818 to go). Then $1,000 at $2,100.")."""
    a = rows.get("atlas") or {}
    v = funded_view(a)
    if v.get("line"):
        return f"ATLAS's funded 25K ({label(a)}): {v['line']}"
    return (f"ATLAS's funded 25K: the first payout at MFFU's minimum, {usd(MIN25)} at {usd(1100 + MIN25)} of profit, then the full "
            f"{usd(ASK25)} at {usd(1100 + ASK25)} (MFFU counts a sim-funded account from $0).")


def stage(row: dict) -> str:
    s = str(row.get("chip") or row.get("stage") or "").lower()
    return s


def _ladder_money(M: dict, is_, payouts_n: int, has_plan, rows: dict | None = None) -> tuple:
    """(milestones, bad case, source) from research/lab/money_plan.json (the Money plan page's numbers) + the board's rows (rows:
    each account's numbers now, for the "needs $X with $Y of room" words)."""
    rows = rows or {}
    R = M["rows"][MKT]
    A, F4, F5 = R["accounts"], R["fleet"]["four"], R["fleet"]["five"]
    ev = lambda k: (A.get(k) or {}).get("eval") or {}                    # noqa: E731
    n25, z50, r25 = ev("N25"), ev("Z50"), ev("R25")
    wk = next((w for w in WEEK if w.get("id") == "buy_r25"), None)
    buy_r25 = wk["date"] if wk else "2026-11-20"      # bought that day
    names = M.get("names") or {}
    first = min(("A25", "N25", "Z50", "R25"), key=lambda k: (A.get(k) or {}).get("first_pay") or "9999")
    keep = ASK25 * SPLIT * (1 - TAX)
    keep1 = (MIN25 if payouts_n == 0 else ASK25) * SPLIT * (1 - TAX)
    r2 = A.get("R2") or {}
    h25, h50, rr = hole_text(rows.get("fresh25")), hole_text(rows.get("zlarior")), rows.get("rapid1") or {}
    odds = (f" Chances from the money plan of {when(M['date'], False)} ({M['asof']})." if M.get("asof") and M.get("date") else "")
    r25_now = (f"Now {usd(rr['balance'])}, {usd(rr['to_pass'])} to pass ({label(rr)}); the sim starts it at $25,000 (it takes no "
               f"balance), so this runs a little late. " if rr.get("balance") is not None and rr.get("to_pass") is not None else "")
    L = [
        {"id": "atlas_funded", "date": "2026-11-17", "what": "ATLAS passed the Builder 25K: now funded",
         "detail": "Passed at $26,946.10 (target $26,500). It trades the funded 25K by itself.",
         "done": is_("atlas", "passed", "funded")},
        {"id": "z25_pass", "date": n25.get("pass_date"), "what": "Zlarior 25K #2 passes",
         "detail": (f"Needs {h25}" if h25 else "Needs +$1,500 with at most $1,000 lost") + f": {n25.get('p60', 0):.0f} in 100 runs "
                   f"pass within 3 months ({n25.get('f60', 0):.0f} fail). Then it is funded: your 2nd funded 25K." + odds,
         "done": is_("fresh25", "passed", "funded")},
        {"id": "buy_r25", "date": buy_r25, "what": f"Buy the Rapid EOD 25K ({usd(PRICE['rapid25'])} with CLUB)",
         "detail": f"This week, from your own {usd(BUDGET)} budget (leaves {usd(BUDGET - PRICE['rapid25'])}). Zlarior + ATLAS trade it from "
                   f"day one. Add it with ADD_ACCOUNT.bat option 5 (engine.accounts add --plan rapideod25); it is added OFF.",
         "usd": -PRICE["rapid25"], "done": has_plan("rapid eod 25k")},
        {"id": "z50_pass", "date": z50.get("pass_date"), "what": "Zlarior 50K passes",
         "detail": (f"Needs {h50}: " if h50 else "") + f"{z50.get('p60', 0):.0f} in 100 runs pass within 3 months, "
                   f"{z50.get('f60', 0):.0f} fail (then a re-buy, {usd(PRICE['builder50k'])})." + odds,
         "done": is_("zlarior", "passed", "funded")},
        {"id": "pay1", "date": F4.get("first_any"), "what": f"First payout: {names.get(first, first)}",
         "detail": f"{payout_text(rows)} The bot tells you the day MFFU allows it: ask then. On {usd(ASK25)} you get "
                   f"{usd(ASK25 * SPLIT)} (80%), {usd(ASK25 * SPLIT * TAX)} to the tax pot, {usd(keep)} to keep.",
         "usd": keep1, "done": payouts_n > 0},
        {"id": "buy_r50", "date": r2.get("buy_med"), "what": f"Buy the Rapid EOD 50K ({usd(PRICE['rapid50'])} with CLUB), paid from payouts",
         "detail": f"Once the payouts you keep (after the tax pot) reach {usd(PRICE['rapid50'])}: {r2.get('p_bought', 0):.0f} in 100 runs get "
                   f"there. It fills your 5th funded slot (about {usd(r2.get('cash_m', 0))} a month); the bot runs one Rapid today, so it "
                   f"needs your yes.", "usd": -PRICE["rapid50"], "done": has_plan("rapid eod 50k")},
        {"id": "r25_pass", "date": r25.get("pass_date"), "what": "Rapid EOD 25K passes",
         "detail": r25_now + f"About {r25.get('pass_med') or 0:.0f} trading days from {when(M['start'], False)} "
                   f"({r25.get('p60', 0):.0f} in 100 runs within 3 months). Payouts then come daily (you keep 90%).", "done": False},
        {"id": "z50_pay", "date": (A.get("Z50") or {}).get("first_pay"), "what": "First payout: Zlarior's funded 50K",
         "detail": f"Middle case; half the time between {when(A['Z50']['first_pay_p25'])} and {when(A['Z50']['first_pay_p75'])}."
         if (A.get("Z50") or {}).get("first_pay_p25") else "Middle case.", "done": False},
        {"id": "r50_pass", "date": r2.get("funded_med"), "what": "Rapid EOD 50K is funded",
         "detail": "About 5-6 weeks after you buy it (4 days minimum and the 30% best-day rule).", "done": False},
        {"id": "all5", "date": (R.get("fill5") or {}).get("all5_med"), "what": "All 5 funded slots full",
         "detail": f"MFFU's limit: 1 Builder 50K + 2 Builder 25K + Rapids, 5 funded in all "
                   f"({(R.get('fill5') or {}).get('p_all5_6m', 0):.0f} in 100 runs get there in 6 months). Then only re-buys.", "done": False},
        {"id": "spring", "date": "2027-03-01", "what": f"About {usd(round(F5['spring_net_m'], -2))} a month to you by spring",
         "detail": f"Mar-Apr average with all 5 accounts, after fees, MFFU's cut and the 30% tax pot (about "
                   f"{usd(round(F5['spring_cash_m'], -2))} before the tax pot). Money plan page: every account and decision.",
         "usd": round(F5["spring_net_m"], -2), "done": False},
    ]
    L = [m for m in L if m.get("date")]
    _payday(L)
    ref = M["rows"][BAD]["fleet"]["five"]
    bad = (f"If the market is like 2021-25 (the bots had no edge): about $0 a month comes in (payouts barely cover the eval "
           f"fees; 6 months end near {usd(round(ref['net_6m'], -2))} after the tax pot) and {round(ref['p_no_pay_6m'])} in 100 runs get "
           f"no payout at all. Keep up to {usd(round(ref['pocket_p95'], -2))} ready for re-buys.")
    src = "research/lab/money_plan.json (" + str(M.get("date")) + ")"
    if os.path.exists(PAYDAY):
        src += " + research/lab/payday_plan.json (" + str(_load(PAYDAY).get("date")) + ")"
    return L, bad, src


def _range(a: dict) -> str:
    lo, hi = a.get("first_pay_p10"), a.get("first_pay_p90")
    if not lo:
        return ""
    if hi:
        return f"8 in 10 runs between {when(lo, False)} and {when(hi, False)}"
    return f"9 in 10 runs not before {when(lo, False)}, and more than 1 in 10 get none by mid-May"


def _payday(L: list, P: dict | None = None) -> None:
    """research/lab/payday_plan.json (tools/money/payday_plan.py, today's balances): the payout milestones' dates + chances."""
    P = P if P is not None else _load(PAYDAY)
    R = ((P.get("rows") or {}).get(MKT) or {})
    A, F = R.get("accounts") or {}, R.get("fleet") or {}
    if not A or not F.get("first_any_med"):
        return
    by = {m["id"]: m for m in L}
    a25 = A.get("A25") or {}
    if "pay1" in by:
        m = by["pay1"]
        m["date"] = F["first_any_med"]
        m["what"] = "First payout: most likely ATLAS's funded 25K"
        frm = (f"payday plan of {when(P['date'], False)}, from " + (P["asof"] if P["asof"] != "live" else "that night's board")
               if P.get("asof") and P.get("date") else "payday plan")
        m["detail"] = (f"{F['p_any_by_dec31']:.0f} in 100 runs at least one account pays by Dec 31, {F['p_any_by_jan15']:.0f} by Jan 15 "
                       f"({frm}). ATLAS alone: middle {when(a25['first_pay_med'], False)}, "
                       f"{_range(a25)}. " + m["detail"]) if a25.get("first_pay_med") else m["detail"]
    if "buy_r50" in by and "pay1" in by:                          # bought from payouts: the session after the first one at the earliest
        by["buy_r50"]["date"] = max(by["buy_r50"]["date"], after(by["pay1"]["date"], 1))
    # 2026-11-20 (lead finding): the pass dates came from money_plan.json and the payout dates from payday_plan.json, two
    # different runs - the passes read 9-14 days early. Pass = funded date of the SAME payday run as the payouts.
    for key, mid in (("N25", "z25_pass"), ("Z50", "z50_pass"), ("R25", "r25_pass")):
        a = A.get(key) or {}
        if a.get("funded_med") and mid in by:
            by[mid]["date"] = a["funded_med"]
            if a.get("p_funded_by_dec31") is not None:
                by[mid]["detail"] = (f"Middle case of the payday plan (the same runs as the payout dates): funded about "
                                     f"{when(a['funded_med'], False)}; {a['p_funded_by_dec31']:.0f} in 100 runs by Dec 31. " + by[mid]["detail"])
    if "all5" in by:
        last = max([by[m]["date"] for m in ("z25_pass", "z50_pass", "r25_pass", "r50_pass") if m in by and by[m].get("date")] or [by["all5"]["date"]])
        by["all5"]["date"] = max(by["all5"]["date"], last)
    for key, mid, what in (("Z50", "z50_pay", "First payout: Zlarior's funded 50K"), ("N25", "n25_pay", "First payout: Zlarior's 25K #2"),
                           ("R25", "r25_pay", "First payout: Rapid EOD 25K")):
        a = A.get(key) or {}
        if not a.get("first_pay_med"):
            continue
        det = (f"Middle case, {_range(a)}; about {usd(a['first_pay_usd'])} to you. {a['p_by_jan15']:.0f} in 100 runs pay by Jan 15; "
               f"{a['p_lost_before_pay']:.0f} in 100 lose the account first (a re-buy).")
        if mid in by:
            by[mid].update(date=a["first_pay_med"], detail=det)
        else:
            L.append({"id": mid, "date": a["first_pay_med"], "what": what, "detail": det, "done": False})


def build(offline: bool = False, today: str | None = None, fleet=None, r25=None, acc=None, rows=None, pc=None, money=None) -> dict:
    today = today or dt.date.today().isoformat()
    fleet = fleet if fleet is not None else _load(FLEET)
    r25 = r25 if r25 is not None else _load(RAPID25)
    acc = acc if acc is not None else _load(ACCOUNTS)
    money = money if money is not None else _load(MONEY)
    if rows is None:
        rows, pc = board_rows(offline)
    pc = pc or {}
    plan_by = {a.get("key"): a for a in acc.get("accounts") or []}

    def is_(key, *words):
        r = rows.get(key) or {}
        p = plan_by.get(key) or {}
        txt = " ".join([stage(r), str(p.get("stage") or "").lower()])
        return any(w in txt for w in words)

    atlas = plan_by.get("atlas") or {}
    payouts_n = int(((atlas.get("funded") or {}).get("payouts_n")) or 0)
    def has_plan(word):
        """An account of that plan is live: accounts.json says so, or the PC reports one (day-1218-moneylive: the Rapid EOD 25K
        traded since Nov 20 while accounts.json still said "buying", so its buy stayed the "next" milestone)."""
        return any(word in str(a.get("plan") or "").lower() and a.get("status") == "live" for a in acc.get("accounts") or []) \
            or any(word in str(r.get("plan") or "").lower() and str(r.get("src") or "").startswith("PC") and r.get("balance") is not None
                   for r in rows.values() if isinstance(r, dict))
    if ((money.get("rows") or {}).get(MKT) or {}).get("accounts"):
        L, bad, src = _ladder_money(money, is_, payouts_n, has_plan, rows)
        mkt_name = (money.get("markets") or {}).get(MKT, "2026 Jul-Oct-like")
        n_runs = money.get("n") or 1000
        return _finish(L, bad, src, mkt_name, n_runs, today, rows, plan_by, pc, acc)
    A = fleet["rows"][MKT]["accounts"]

    rp = (r25.get("rows") or {})
    r25k = rp.get("25K, keep $500", {}).get(MKT, {})
    r50k = rp.get("50K, keep $1,000 (live preset)", {}).get(MKT, {})
    pass25 = int((r25k.get("eval") or {}).get("pass_med") or 25)
    pass50 = int((r50k.get("eval") or {}).get("pass_med") or 21)
    m25 = float((r25k.get("funded") or {}).get("per_month") or 0)

    n25_pass = A["N25"]["funded_med"]
    z50_pass = A["Z50"]["funded_med"]
    a25_pay = A["A25"]["first_pay_med"]
    z50_pay = A["Z50"]["first_pay_med"]
    wk = next((w for w in WEEK if w.get("id") == "buy_r25"), None)
    buy_r25 = wk["date"] if wk else after(n25_pass, 1)  # owner 2026-11-18: buy it THIS WEEK from his own money
    buy_r50 = after(a25_pay, 1)                        # the session after the first payout lands
    r25_pass = after(buy_r25, pass25)
    r50_pass = after(buy_r50, pass50)
    all5 = max(fleet["rows"][MKT]["fill5"]["all5_med"], r25_pass, r50_pass)
    keep = ASK25 * SPLIT * (1 - TAX)

    four = fleet["rows"][MKT]["fleet"]["four"]["months"]
    spring = [m for m in four if m["month"] in ("2027-03", "2027-04")]
    sp_net = sum(m["net_mean"] for m in spring) / max(1, len(spring)) + m25 * (1 - TAX)
    sp_cash = sum(m["cash_mean"] for m in spring) / max(1, len(spring)) + m25

    L = [
        {"id": "atlas_funded", "date": "2026-11-17", "what": "ATLAS passed the Builder 25K: now funded",
         "detail": "Passed at $26,946.10 (target $26,500). It trades the funded 25K by itself.",
         "done": is_("atlas", "passed", "funded")},
        {"id": "z25_pass", "date": n25_pass, "what": "Zlarior 25K #2 passes",
         "detail": "Needs +$1,500 with at most $1,000 lost. Then it gets funded (a 2nd funded 25K).",
         "done": is_("fresh25", "passed", "funded")},
        {"id": "buy_r25", "date": buy_r25, "what": f"Buy the Rapid EOD 25K ({usd(PRICE['rapid25'])} with CLUB)",
         "detail": f"This week, from your own {usd(BUDGET)} budget (leaves {usd(BUDGET - PRICE['rapid25'])}). Zlarior + ATLAS trade it from "
                   f"day one. Add it with: engine.accounts add --plan rapideod25 (it is added OFF).",
         "usd": -PRICE["rapid25"], "done": has_plan("rapid eod 25k")},
        {"id": "z50_pass", "date": z50_pass, "what": "Zlarior 50K passes",
         "detail": (f"Needs {hole_text(rows.get('zlarior'))}; " if hole_text(rows.get("zlarior")) else "")
                   + f"it may take one re-buy ({usd(PRICE['builder50k'])}).",
         "done": is_("zlarior", "passed", "funded")},
        {"id": "pay1", "date": a25_pay, "what": "First payout: ATLAS's funded 25K",
         "detail": f"{payout_text(rows)} On {usd(ASK25)} you get {usd(ASK25 * SPLIT)} (80%), "
                   f"{usd(ASK25 * SPLIT * TAX)} to the tax pot, {usd(keep)} to keep.", "usd": keep, "done": payouts_n > 0},
        {"id": "buy_r50", "date": buy_r50, "what": f"Buy the Rapid EOD 50K ({usd(PRICE['rapid50'])} with CLUB), paid from that payout",
         "detail": f"The {usd(keep)} you keep covers it. The 50K makes about 3x the 25K a month.",
         "usd": -PRICE["rapid50"], "done": has_plan("rapid eod 50k")},
        {"id": "r25_pass", "date": r25_pass, "what": "Rapid EOD 25K passes",
         "detail": f"About {pass25} trading days after you buy it. Payouts then come daily (you keep 90%).", "done": False},
        {"id": "z50_pay", "date": z50_pay, "what": "First payout: Zlarior's funded 50K",
         "detail": f"Middle case; half the time between {when(A['Z50']['first_pay_p25'])} and {when(A['Z50']['first_pay_p75'])}.",
         "done": False},
        {"id": "r50_pass", "date": r50_pass, "what": "Rapid EOD 50K passes",
         "detail": f"About {pass50} trading days after you buy it.", "done": False},
        {"id": "all5", "date": all5, "what": "All 5 funded slots full",
         "detail": "MFFU's limit: 1 Builder 50K + 2 Builder 25K + Rapids, 5 funded in all. Nothing more to buy, only re-buys.",
         "done": False},
        {"id": "spring", "date": "2027-03-01", "what": f"About {usd(round(sp_net, -2))} a month to you by spring",
         "detail": f"Mar-Apr average after fees, splits and the 30% tax pot (about {usd(round(sp_cash, -2))} before the tax pot).",
         "usd": round(sp_net, -2), "done": False},
    ]
    ref = fleet["rows"][BAD]["fleet"]["five"]
    bad = (f"If the market is like 2021-25 (the bots had no edge): about {usd(round(ref['total_net_mean'], -2))} in 6 months, "
           f"{round(ref['p_no_pay_6m'])} in 100 get no payout at all. Keep up to {usd(round(ref['pocket_p95'], -2))} ready for re-buys.")
    return _finish(L, bad, "research/lab/fleet_plan.json (" + str(fleet.get("date")) + ")",
                   fleet.get("markets", {}).get(MKT, "2026 Jul-Oct-like"), 1000, today, rows, plan_by, pc, acc)


def _finish(L, bad, src, mkt_name, n_runs, today, rows, plan_by, pc, acc) -> dict:
    """Chips, this week, where you are now and the page document (both ladders)."""
    L.sort(key=lambda m: (m["date"], m["id"] != "spring"))
    nxt = False
    for m in L:
        m["when"] = when(m["date"], approx=not m["done"])
        if m.pop("done"):
            m["status"] = "done"
        elif not nxt:
            m["status"], nxt = "next", True
        else:
            m["status"] = "later"

    week = []
    t0 = dt.date.fromisoformat(today)
    sunday = (t0 + dt.timedelta(days=6 - t0.weekday())).isoformat()      # "this week" = up to this Sunday
    for w in sorted(WEEK, key=lambda w: (w["date"], not w.get("every"))):
        st = "done" if w.get("done") else ("next" if w["date"] <= sunday or w.get("every") else "later")
        week.append({"date": w["date"], "when": w.get("every") or when(w["date"], approx=False), "what": w["what"], "why": w["why"],
                     "status": st, **({"auto": True} if w.get("auto") else {}), **({"k7": w["k7"]} if w.get("k7") else {})})

    now, last_t = [], []
    for key in ("zlarior", "fresh25", "atlas", "rapid1", "rapid2"):
        r = rows.get(key) or {}
        p = plan_by.get(key) or {}
        if not (r or p) or (key == "rapid2" and r.get("balance") is None):
            continue
        bal = r.get("balance")
        tp = r.get("to_pass")
        fv = funded_view(r) if "funded" in (stage(r) or str(p.get("stage") or "")).lower() else {}
        if fv:                                   # MFFU sim-funded starts at $0 (CLAUDE.md): ATLAS "$532", not $25,532
            txt = f"{usd(round(fv['balance'], 2))} profit (MFFU counts from $0)"
            if fv.get("room") is not None:
                txt += f", {usd(fv['room'])} of room"
            txt += f". {fv['line']}" if fv.get("line") else ""
        else:
            txt = (usd(bal) if bal is not None else "balance not reported yet")
            if tp is not None and float(tp) > 0:
                txt += f", {usd(tp)} to pass"
            if bal is not None and r.get("room") is not None:
                txt += f", {usd(r['room'])} of room"
        if bal is not None:
            txt += f" [{label(r)}]"
            if str(r.get("src") or "").startswith("PC last report") and r.get("src_t"):
                last_t.append(float(r["src_t"]))
        nm = str(r.get("name") or p.get("name") or key)
        pl = str(p.get("plan") or r.get("plan") or _plan_of(nm) or "").replace("MFFU ", "").replace(" (funded)", "")
        now.append([nm + (f" ({pl})" if pl and pl.lower() not in nm.lower() else ""), txt, stage(r) or str(p.get("stage") or "")])
    if not pc.get("stale", True):
        pc_txt = "PC: reporting"
    elif last_t:
        from engine import board_events as BE
        try:                                                            # a planned PC-off day (the site's pc_off.json): his choice, no alarm
            with open(os.path.join(ROOT, "tools", "web_public", "pc_off.json"), encoding="utf-8") as f:
                planned = today in [str(d) for d in (json.load(f).get("days") or [])]
        except Exception:  # noqa: BLE001
            planned = False
        pc_txt = (f"PC: off by your choice ({today}). The numbers above are its last report ({BE.et_text(min(last_t))}), not live." if planned else
                  f"PC: silent since its last report ({BE.et_text(min(last_t))}): the numbers above are that report, not live. "
                  "Check the PC.")
    else:
        pc_txt = "PC: no report seen from the cloud (check the PC)"
    try:
        import acct_now as AN
        asof_b = AN.asof(AN.read(board={"accounts": [dict(r, key=k) for k, r in rows.items() if isinstance(r, dict)]}))
    except Exception:  # noqa: BLE001
        asof_b = ""

    return {
        "v": 1, "updated": today, "built_by": "tools/money/goals_build.py",
        "market": mkt_name,
        "note": f"Dates are ESTIMATES: the middle of {n_runs:,} runs of a market like Jul-Oct 2026 (Jan-Jun was better, 2021-25 much worse). "
                "Real dates move with real trades; this page is rebuilt when they do.",
        "now": now, "pc": pc_txt,
        "week": week, "ladder": L, "bad_case": bad, "rules": RULES,
        "decisions": [str(x) for x in acc.get("decisions") or []],
        "sources": [src, "research/lab/rapid25.json", "business/accounts.json (" + str(acc.get("updated")) + ")",
                    "tools/board.py gather" + (f" ({asof_b})" if asof_b and asof_b != "no account numbers" else "")],
    }


def hold_odds(name: str, odds: dict | None = None) -> tuple | None:
    """(reached, lost) by Jan 31 per 100, each (2026-like market, 2021-25-like), ATLAS alone from Jan 5; None = no row."""
    o = ((odds if odds is not None else _load(ODDS)).get("odds") or {}).get(name) or {}
    r = [o.get(m) for m in ("2026", "2021-25")]
    return None if None in r else tuple(tuple(round(x[i]) for x in r) for i in (0, 1))


def odds_text(o: tuple, lost: str) -> str:
    (a, b), (x, y) = o
    return (f"about {a} in 100 to {{do}} by Jan 31 in a 2026-like market, {b} in 100 in a 2021-25-like one"
            + (f"; {lost} first: {x} and {y} in 100" if max(x, y) >= 1 else ""))


def on_hold(doc: dict, rows: dict | None = None, hold: dict | None = None, odds: dict | None = None) -> dict:
    """The goals page while trading is off: no dates it can't keep, the honest January odds, no buys he said no to."""
    h = HOLD if hold is None else hold
    if not h.get("on"):
        return doc
    rows, back = rows or {}, when(h["until"], False)
    names = {"z50_pass": ("zlarior", "Zlarior B50"), "z25_pass": ("fresh25", "Zlarior 25K #2"), "r25_pass": ("rapid1", "Rapid EOD 25K")}
    L = []
    for m in doc["ladder"]:
        if m["status"] != "done":
            if m["id"] in HOLD_DROP:
                continue
            m = {k: v for k, v in m.items() if k != "usd"}
            m.update(when="on hold", status="later")
            if m["id"] == "pay1":
                o = hold_odds("ATLAS funded", odds)
                m.update(status="next", what="First payout: ATLAS's funded 25K", detail=payout_text(rows)
                         + (f" If ATLAS trades again from {back}: {odds_text(o, 'account lost').format(do='get there')}." if o else ""))
            elif m["id"] in names:
                key, nm = names[m["id"]]
                o, need = hold_odds(nm, odds), hole_text(rows.get(key))
                m["detail"] = ((f"Needs {need}. " if need else "")
                               + (f"With ATLAS alone from {back}: {odds_text(o, 'account lost or too low to trade').format(do='pass')}." if o else ""))
            else:
                m["detail"] = "Only after that account passes and is funded. No date until trading is back on."
        elif m["id"] == "buy_r25":
            m = {**m, "detail": "Bought Nov 20 for $97.20. It has traded since."}
        L.append(m)
    order = {"pay1": 0}
    bad = ("If the market is like 2021-25: about $0 a month comes in, and ATLAS alone rarely gets to a payout and can lose an account. Your rule caps the cost: "
           "no new eval until one is lost, and stop buying if the business falls $300 below its best.")
    L.sort(key=lambda m: (m["status"] != "done", order.get(m["id"], 1)))
    return {**doc, "ladder": L, "hold": {"until": h["until"]}, "bad_case": bad,
            "note": f"Trading is OFF until {back} at the earliest (your call) and Zlarior's strategy (LIT) is paused, so there are no dates here. "
                    "The odds come from 1,000 runs per market (research, not a promise)."}


PAYDAY_KEYS = {"Z50": "zlarior", "A25": "atlas", "R25": "rapid1", "N25": "fresh25"}


def payout_lines(P: dict | None = None) -> dict:
    """accounts.json 'payout' text per account, from the SAME payday run as the Goals ladder (2026-11-20: they disagreed)."""
    if P is None and HOLD.get("on"):                    # trading off: no payout dates on My Accounts either
        o = hold_odds("ATLAS funded")
        off = f"on hold: trading is off until {when(HOLD['until'], False)} at the earliest (your call)"
        return {k: off + (f"; then about {o[0][0]} in 100 for the first payout by Jan 31 in a 2026-like market, {o[0][1]} in 100 in a 2021-25-like one"
                          if k == "atlas" and o else "") for k in PAYDAY_KEYS.values()}
    P = P if P is not None else _load(PAYDAY)
    A = (((P.get("rows") or {}).get(MKT) or {}).get("accounts")) or {}
    out = {}
    for k, acct in PAYDAY_KEYS.items():
        a = A.get(k) or {}
        if not a.get("first_pay_med"):
            continue
        fund = f"funded {when(a['funded_med'])}, " if a.get("funded_med") else ""
        out[acct] = (f"{fund}1st payout {when(a['first_pay_med'])} (~{usd(a['first_pay_usd'])} to you; {_range(a)}) - payday plan "
                     f"{P.get('date')}, middle case")
    return out


def todo_lines() -> list | None:
    """decisions.json's open to-dos as one line each (tools/board.py todos), or None when it has no list."""
    import board as BD
    t = BD.todos()
    return None if t is None else [BD.todo_text(x) for x in t]


def next_lines(rows: dict | None = None) -> dict:
    """accounts.json 'next' text per account from the PC's newest numbers (12-26: they were typed by hand on Dec 17 and My Accounts
    said the 25K #2 had $457 of room when it had $274). An account without a PC number is left out: its line stays as it is."""
    from tools.money import acct_now as AN
    rows = AN.read(offline=True)["rows"] if rows is None else rows
    live = " The live card shows today's numbers whenever the PC is on"
    out = {}
    for k, r in rows.items():
        bal, room, to_go = r.get("balance"), r.get("room"), r.get("to_pass")
        if bal is None or room is None or r.get("kind") == "plan":
            continue
        src = r["label"]
        if k == "atlas":
            if r.get("stage") != "funded":
                continue
            p = AN.funded_profit(r)
            out[k] = (f"Funded since Nov 17 night. MFFU shows profit as the balance: {usd(p)} ({src}), {usd(room)} of room. Payouts: 1st = MFFU's "
                      + (f"minimum, $250 at $1,350 ({usd(1350 - p)} to go)" if p < 1350 else "minimum, $250 at $1,350 (reached)")
                      + ", then the full $1,000 at $2,100 (5 sim payouts)")
        elif to_go is None or r.get("stage") != "eval":
            continue
        elif k == "zlarior":
            out[k] = f"Balance {usd(bal)} ({src}): {usd(to_go)} to pass, {usd(room)} of room above the floor ({usd(r['floor'])})." + live
        elif k == "fresh25":
            out[k] = f"Pass: $1,500 profit, $1,000 max loss. Started Nov 18. {src}: {usd(to_go)} to pass, {usd(room)} of room"
        elif k in ("rapid1", "rapid2"):
            head = "Trading since Nov 20 (DLL version: $500 daily loss = a pause for the day)." if k == "rapid1" else "Bought Dec 3, started Dec 4."
            out[k] = (f"{head} {src}: {usd(to_go)} to pass, {usd(room)} of room. Pass: +$1,500 in 4+ days, no day over 30% ($450; the bot keeps "
                      "a day under $427), $1,000 EOD floor." + live)
    return out


def sync_accounts(path: str = ACCOUNTS, P: dict | None = None, rows: dict | None = None) -> int:
    """Write next_lines() (the 'next' text), payout_lines() (the 'payout' text of the 4 accounts) and the ONE to-do list (decisions.json "todo", for the older pages that
    read accounts.json "decisions") into business/accounts.json. Returns lines changed."""
    lines = payout_lines(P)
    if not os.path.exists(path):
        return 0
    doc = json.load(open(path, encoding="utf-8"))
    n = 0
    td = todo_lines()
    if td is not None and doc.get("decisions") != td:
        doc["decisions"] = td
        n += 1
    nx = next_lines(rows)
    for a in doc.get("accounts") or []:
        if nx.get(a.get("key")) and a.get("next") != nx[a["key"]]:
            a["next"] = nx[a["key"]]
            n += 1
        t = lines.get(a.get("key"))
        if t and a.get("payout") != t:
            a["payout"] = t
            n += 1
    if n:
        with open(path + ".tmp", "w", encoding="utf-8") as fh:
            fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
        os.replace(path + ".tmp", path)
    return n


def stamp_plan(path: str | None = None, hold: dict | None = None) -> str:
    """business/plan.json carries the hold, so the Money plan page says its $ a month assume both bots trading."""
    path, h = path or os.path.join(os.path.dirname(OUT), "plan.json"), HOLD if hold is None else hold
    d = _load(path)
    want = {"until": h["until"]} if h.get("on") else None
    if not d or d.get("hold") == want:
        return "unchanged"
    d.pop("hold", None)
    if want:
        d["hold"] = want
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    os.replace(path + ".tmp", path)
    return "on" if want else "off"


def write(doc: dict, path: str = OUT) -> str:
    try:
        from tools import site_privacy
        raw = site_privacy.clean_string(json.dumps(doc, ensure_ascii=False, indent=1))
        json.loads(raw)
    except Exception:  # noqa: BLE001
        raw = json.dumps(doc, ensure_ascii=False, indent=1)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(raw + "\n")
    os.replace(path + ".tmp", path)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Rebuild business/goals.json (the Goals page).")
    ap.add_argument("--offline", action="store_true", help="no git fetch / ntfy: repo files only")
    ap.add_argument("--print", action="store_true", help="print the JSON, do not write it")
    ap.add_argument("--today", default=None)
    a = ap.parse_args(argv)
    if not a.print:
        print("accounts.json payout lines synced:", sync_accounts())
    doc = build(offline=a.offline, today=a.today)
    doc = on_hold(doc, board_rows(a.offline)[0])
    if a.print:
        print(json.dumps(doc, ensure_ascii=False, indent=1))
        return 0
    print("wrote", write(doc))
    print("plan.json hold flag:", stamp_plan())
    if not a.offline and _BOARD.get("b"):            # the PC's numbers kept for its silent hours (newer only; research/lab/last_report.json)
        try:
            import board as BD
            print("last report:", BD.save_last_report(_BOARD["b"])["why"])
        except Exception as e:  # noqa: BLE001
            print(f"last report not kept: {e.__class__.__name__}: {e}")
    for m in doc["ladder"]:
        print(f"  {m['status']:5s} {m['when']:8s} {m['what']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
