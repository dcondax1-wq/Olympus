"""CHARON, the one money truth (ASC-001, 2026-12-07): ONE file with four buckets that are NEVER added together.

  realized     money that reached the owner's bank = research/business/payouts.csv received_usd. Nothing else counts as paid.
  open         open account profit on the MFFU sim / eval accounts (balance - start, from the PC's report): NOT money until paid
  spent        eval purchases: research/business/expenses.csv (confirmed). research/business/expenses_draft.csv rows are listed as
               "draft: owner to confirm" with their own total and are never in the confirmed total (ASC-002 backfill, owner confirms)
  projections  ESTIMATES only: each one has a label that starts with "ESTIMATE", its source file and its asof date; never summed

  net (real money) = realized - spent (confirmed). Open profit and projections are never in it.

    python tools/money/truth_build.py                    -> tools/web_public/money/truth.json (open = "waiting for data")
    python tools/money/truth_build.py --live             + the PC's account numbers as the cloud board sees them (tools/board.py:
                                                           heartbeat branch + the signed ntfy status post; ~10 s, network)
    python tools/money/truth_build.py --site <dir>       write <dir>/money/truth.json (the site build; tools/web_public/money/ is
                                                           gitignored, so the published file always comes from a build)
    python tools/money/truth_build.py --accounts f.json  the open bucket from a file: [{name, plan, stage, balance, src, src_t}]
    python tools/money/truth_build.py --print            the four buckets as plain lines; writes nothing

Pages read it through tools/web_public/olympus/moneytruth.js (window.OlyMoneyTruth). Public file: names and plans only, never an
account id, never BLITZ. Stdlib only; trades nothing, sends nothing, reads no key. Test: python -X utf8 -m tests.test_money_truth
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import hold as H  # noqa: E402  (the one rule for forecasts while trading is on hold)
BIZ = os.path.join(ROOT, "research", "business")
EXPENSES = os.path.join(BIZ, "expenses.csv")
DRAFT = os.path.join(BIZ, "expenses_draft.csv")
PAYOUTS = os.path.join(BIZ, "payouts.csv")
PAYOUT1 = os.path.join(ROOT, "research", "handoff", "2026-12-07", "payout1", "payout1.json")
PAYOUT_PLAN = os.path.join(ROOT, "research", "lab", "payout_plan.json")
OUT = os.path.join(ROOT, "tools", "web_public", "money", "truth.json")
ET = ZoneInfo("America/New_York")
STALE_H = 36                       # the page greys the line when the file is older than this
SIZES = (("150k", 150000.0), ("100k", 100000.0), ("50k", 50000.0), ("25k", 25000.0))
HIDDEN = re.compile(r"blitz", re.I)                     # never public (tests/test_no_blitz_public.py)
# owner 2026-12-07 21:50 ET: Rapid EOD 50K #3 was never bought (its PC slot exists, no account behind it): never a money row
NOT_BOUGHT = re.compile(r"rapid\s*eod\s*50k\s*\(?#\s*3|^rapid3$", re.I)


def _rel(p: str) -> str:
    return os.path.relpath(p, ROOT).replace("\\", "/")


def _f(x):
    try:
        v = float(str(x).replace("$", "").replace(",", "").strip())
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def _rows(path: str) -> list:
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            return [r for r in csv.DictReader(fh) if any((v or "").strip() for v in r.values())]
    except OSError:
        return []


def _iso(t: float) -> str:
    return dt.datetime.fromtimestamp(t, ET).isoformat(timespec="seconds")


def _mtime_date(p: str) -> str | None:
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(p), ET).strftime("%Y-%m-%d")
    except OSError:
        return None


# ------------------------------------------------------------------------------------------------ 1. realized (paid to you)
def realized(path: str = PAYOUTS) -> dict:
    """every row of payouts.csv with a received amount; the total is exactly their sum (cents)"""
    have = os.path.isfile(path)
    items = []
    for r in _rows(path):
        got = _f(r.get("received_usd"))
        if got is None:
            continue
        items.append({"date": (r.get("date") or "").strip(), "firm": (r.get("firm") or "").strip(), "requested": _f(r.get("requested_usd")),
                      "received": round(got, 2), "method": (r.get("method") or "").strip()})
    return {"label": "Paid to you: money that reached your bank", "state": "ok" if have else "waiting",
            "total": round(sum(i["received"] for i in items), 2), "n": len(items), "items": items, "source": _rel(path),
            "asof": _mtime_date(path)}


# ------------------------------------------------------------------------------------------------ 2. spent (eval purchases)
def _key(r) -> tuple:
    return ((r.get("date") or "").strip(), (r.get("account") or "").strip(), round(_f(r.get("amount_usd")) or 0.0, 2))


def spent(path: str = EXPENSES, draft_path: str = DRAFT) -> dict:
    have = os.path.isfile(path)
    conf = []
    seen = set()
    for r in _rows(path):
        usd = _f(r.get("amount_usd"))
        if usd is None:
            continue
        seen.add(_key(r))
        conf.append({"date": (r.get("date") or "").strip(), "what": (r.get("description") or r.get("type") or "").strip(),
                     "type": (r.get("type") or "").strip(), "usd": round(usd, 2), "status": "confirmed"})
    drafts, asks = [], []
    for r in _rows(draft_path):
        usd = _f(r.get("amount_usd"))
        st = (r.get("status") or "").strip().lower()
        if usd is None or st.startswith("confirmed") or _key(r) in seen:
            continue                                     # already in expenses.csv: never counted twice ('confirmed 2026-12-21 (in expenses.csv)' too)
        if st.startswith("not bought"):
            continue                                     # the owner answered (12-21: 'not bought (owner confirmed ...)'): never asked again, never spent
        row = {"date": (r.get("date") or "").strip() or None, "what": (r.get("description") or "").strip(), "type": (r.get("type") or "").strip(),
               "usd": round(usd, 2), "status": "draft: owner to confirm" if st.startswith("draft") else "unknown: owner to say if bought",
               "note": (r.get("note") or "").strip()}
        (drafts if st.startswith("draft") else asks).append(row)
    tot = round(sum(i["usd"] for i in conf), 2)
    return {"label": "Spent on evals: purchases you made", "state": "ok" if have else "waiting", "total": tot, "confirmed_total": tot,
            "n": len(conf), "items": conf, "draft_total": round(sum(i["usd"] for i in drafts), 2), "drafts": drafts, "questions": asks,
            "source": _rel(path), "draft_source": _rel(draft_path) if os.path.isfile(draft_path) else None, "asof": _mtime_date(path),
            "note": "Only confirmed purchases are in the total. Drafts wait for your yes (research/business/expenses_draft.csv)."}


# ------------------------------------------------------------------------------------------------ 3. open (sim / eval profit)
def _size(*texts) -> float | None:
    t = " ".join(str(x or "") for x in texts).lower().replace(" ", "")
    for k, v in SIZES:
        if k in t:
            return v
    return None


def open_profit(rows: list | None, now: float | None = None) -> dict:
    """rows = board-style accounts [{name, plan, stage, balance, src, src_t}]: only numbers the PC reported (src 'PC ...'), eval /
    funded / passed stages, no BLITZ, no paper. profit = balance - start (25K / 50K from the plan or name); a funded account that
    MFFU shows from $0 (balance under $10,000) is its profit as is. Each row keeps its plan + the time of the PC report."""
    base = {"label": "Open account profit (sim / eval): NOT money until a payout reaches your bank", "sim": True}
    if not rows:
        return {**base, "state": "waiting", "total": None, "items": [], "asof": None, "source": None,
                "note": "waiting for data: no PC report in this build"}
    items, ts = [], []
    for a in rows:
        if not isinstance(a, dict):
            continue
        name, plan, stage = str(a.get("name") or ""), str(a.get("plan") or ""), str(a.get("stage") or "").lower()
        bal = _f(a.get("balance"))
        if bal is None or HIDDEN.search(name + " " + plan + " " + str(a.get("key") or "")) or stage not in ("eval", "funded", "passed"):
            continue
        if NOT_BOUGHT.search(name) or NOT_BOUGHT.search(str(a.get("key") or "")):
            continue
        if not str(a.get("src") or "PC").startswith("PC"):
            continue                                     # a plan / typed / cloud-paper number is not the account
        size = _size(plan, name)
        if size is None:
            continue
        start = 0.0 if (stage == "funded" and bal < 10000) else size
        t = _f(a.get("src_t")) or _f(a.get("t"))
        if t:
            ts.append(t)
        items.append({"name": name, "plan": plan or None, "stage": stage, "start": start, "balance": round(bal, 2),
                      "profit": round(bal - start, 2), "asof": _iso(t) if t else None})
    if not items:
        return {**base, "state": "waiting", "total": None, "items": [], "asof": None, "source": None,
                "note": "waiting for data: the PC report had no live account numbers"}
    return {**base, "state": "ok", "total": round(sum(i["profit"] for i in items)), "items": items,
            "asof": _iso(min(ts)) if ts else None, "source": "the PC's status report (tools/board.py: heartbeat + signed ntfy post)",
            "note": "Balances on MFFU's sim and eval accounts. A payout turns part of it into real money; a lost account turns it into $0."}


def live_rows() -> list | None:
    """the PC's account numbers as the cloud board sees them now (network; None when unreachable)"""
    try:
        sys.path.insert(0, ROOT)
        from tools import board as BD
        b = BD.gather()
        return [a for a in (b.get("accounts") or []) if isinstance(a, dict)]
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------------------------------------ 4. projections (ESTIMATES)
def _load(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def atlas_only(path: str = H.ATLAS) -> list:
    """the ATLAS-only run (tools/money/atlas_only.py) as the one monthly estimate: the average, with the typical (middle) run next to it"""
    a = _load(path) or {}
    R = a.get("rows") or {}
    h, g, b = (R.get(k) or {} for k in ("H2", "H1", "REF"))
    if h.get("usd_month") is None or not a.get("made"):
        return []
    return [{"id": "atlas_month", "label": f"ESTIMATE: $ a month if ATLAS alone trades your {len(h.get('accounts') or {})} accounts from {H.words(a['from'])}",
             "usd": h["usd_month"], "typical": round(h["p50_6m"] / 6) if h.get("p50_6m") is not None else None,
             "range": {"bad_market": b.get("usd_month"), "good_market": g.get("usd_month")}, "from": a["from"],
             "basis": f"Monte Carlo, {a.get('n')} runs over 6 months in a market like {(dict(a.get('markets') or []).get('H2') or 'late 2026').split(' (')[0]} "
                      "(bad market = 2021-25, good = 2026 Jan-Jun), after MFFU's split, before taxes. The average; most runs pay less. Not a promise.",
             "source": _rel(path), "asof": str(a["made"])[:10]}]


def projections(payout1: str = PAYOUT1, payout_plan: str = PAYOUT_PLAN, only: str = H.ATLAS, goals: dict | None = None, day: str | None = None) -> list:
    """a few labelled estimates the pages may quote; every one = ESTIMATE label + source + asof + basis. Never a total.
    12-26: a run made before the hold (tools/hold.py) is left out; the ATLAS-only run stands in for it until a newer one exists."""
    out, goals = [], H.load() if goals is None else goals
    p1 = _load(payout1)
    if isinstance(p1, dict) and H.old(str(p1.get("made") or "")[:10] or _mtime_date(payout1), goals, day):
        p1 = None
    if isinstance(p1, dict) and isinstance(p1.get("rows"), dict):
        made = str(p1.get("made") or "")[:10] or _mtime_date(payout1)
        for key, rows in p1["rows"].items():
            h2, h1, ref = (rows.get(s) or {} for s in ("H2", "H1", "REF"))
            if h2.get("cash_6m_mean") is None:
                continue
            short = key.split(":")[0].strip()
            what = "$1,350 (today's rule)" if short == "A" else "$1,600" if short == "B" else key
            out.append({"id": f"atlas_6m_{short.lower()}", "label": f"ESTIMATE: ATLAS paid to you in the next 6 months, first payout at {what}",
                        "usd": h2["cash_6m_mean"], "range": {"bad_market": ref.get("cash_6m_mean"), "good_market": h1.get("cash_6m_mean")},
                        "basis": f"Monte Carlo, {p1.get('n')} paths of real 2026 Jul-Oct days (bad market = 2021-25, good = 2026 Jan-Jun), "
                                 "after MFFU's 80% split, before taxes. Not a promise.",
                        "source": _rel(payout1), "asof": made})
    pp = _load(payout_plan)
    if H.old(str((pp or {}).get("built") or "")[:10] or _mtime_date(payout_plan), goals, day):
        return out + atlas_only(only)
    at = (pp or {}).get("atlas") if isinstance(pp, dict) else None
    if isinstance(at, dict) and isinstance(at.get("usd_month"), dict) and at["usd_month"].get("H2") is not None:
        out.append({"id": "atlas_month", "label": "ESTIMATE: ATLAS $ a month once it pays (Jul-Oct-like market)", "usd": at["usd_month"]["H2"],
                    "range": {"bad_market": at["usd_month"].get("REF"), "good_market": at["usd_month"].get("H1")},
                    "basis": "money plan Monte Carlo (tools/money/payout_plan.py), after fees and MFFU's cut. Not a promise.",
                    "source": _rel(payout_plan), "asof": str(pp.get("built") or "")[:10] or _mtime_date(payout_plan)})
    return out


# ------------------------------------------------------------------------------------------------ the file
def build(rows: list | None = None, now: float | None = None, **paths) -> dict:
    now = float(now or time.time())
    rz = realized(paths.get("payouts", PAYOUTS))
    sp = spent(paths.get("expenses", EXPENSES), paths.get("draft", DRAFT))
    op = open_profit(rows, now)
    pj = projections(paths.get("payout1", PAYOUT1), paths.get("payout_plan", PAYOUT_PLAN), paths.get("atlas_only", H.ATLAS), paths.get("goals"), H.et_day(now))
    known = rz["state"] == "ok" and sp["state"] == "ok"
    return {"v": 1, "kind": "olympus-money-truth", "built": int(now), "asof": _iso(now), "stale_after_h": STALE_H,
            "rule": "Four buckets, never added together: paid (realized), spent (purchases), open (sim, not money), projections (ESTIMATES).",
            "realized": rz, "spent": sp, "open": op, "projections": pj,
            "net": {"label": "Net real money = paid - spent (confirmed). Open profit and estimates are not in it.",
                    "state": "ok" if known else "waiting", "usd": round(rz["total"] - sp["confirmed_total"], 2) if known else None}}


def lines(T: dict) -> list:
    def m(x):
        return "waiting for data" if x is None else ("-" if x < 0 else "") + f"${abs(x):,.2f}"
    o = T["open"]
    out = [f"Paid      {m(T['realized']['total'] if T['realized']['state'] == 'ok' else None)}  ({T['realized']['n']} payouts, {T['realized']['source']})",
           f"Spent     {m(T['spent']['confirmed_total'] if T['spent']['state'] == 'ok' else None)}  confirmed ({T['spent']['n']} rows)"
           f" + {m(T['spent']['draft_total'])} draft to confirm, {len(T['spent']['questions'])} question(s)",
           f"Net       {m(T['net']['usd'])}  (paid - spent confirmed)",
           f"Open sim  {m(o['total']) if o['state'] == 'ok' else 'waiting for data'}  ({len(o['items'])} accounts, as of {o.get('asof') or '-'}): NOT money"]
    out += [f"Estimate  {p['label']}: ${p['usd']:,.0f} (source {p['source']}, asof {p['asof']})" for p in T["projections"]]
    return out


def write(T: dict, out: str = OUT) -> str:
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(T, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, out)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", action="store_true", help="open bucket from the PC's report (tools/board.py, network)")
    ap.add_argument("--accounts", help="open bucket from this JSON file (a list, or {accounts: [...]})")
    ap.add_argument("--site", help="write <site>/money/truth.json")
    ap.add_argument("--out", default=None)
    ap.add_argument("--print", action="store_true", dest="show")
    a = ap.parse_args(argv)
    rows = None
    if a.accounts:
        j = _load(a.accounts)
        rows = j.get("accounts") if isinstance(j, dict) else j
    elif a.live:
        rows = live_rows()
    T = build(rows)
    if a.show:
        print("\n".join(lines(T)))
        return 0
    out = a.out or (os.path.join(a.site, "money", "truth.json") if a.site else OUT)
    write(T, out)
    print(f"[OK] money truth -> {out}: " + " | ".join(lines(T)[:4]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
