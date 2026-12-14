"""Capital Network data (dp-strategy, Data Port Infinity 2026-12-14): the owner's REAL money as a measured flow network, and the
simulated / evaluation balances in a separate block that is never added to it.

    python tools/dp/capital_build.py            -> tools/web_public/renaissance/dp/data/capital.json
    python tools/dp/capital_build.py --check    exit 1 when the file is stale (tools/ship.py BUILDERS)

Real money (the same authority as tools/money/truth_build.py, the site's Money Truth):
  paid      research/business/payouts.csv received_usd (money that reached the bank). Nothing else counts as paid.
  spent     research/business/expenses.csv (confirmed purchases).
  drafts    research/business/expenses_draft.csv rows "draft: owner to confirm": drawn apart (hatched), never in the confirmed total.
            A draft already in expenses.csv is never counted twice; the never-bought Rapid EOD 50K #3 slot (owner 2026-12-07) is listed
            under "excluded", never as a flow.
  prices    every purchase is checked against the owner's real prices (tools/web_public/business/plan.json prices + ledger/rules.json
            for the $43 ATLAS 25K): a different amount is flagged, never corrected.
  tools     money_machines/money_door.json costs.subscriptions (none recorded = "none recorded", never $0 spent).
  revenue / savings / tax pot / reinvestment: drawn as "not recorded" or "none yet" when no file records them, with the file that would.
Sim / eval (never money): tools/web_public/business/forecast.json account states (the board's PC report), MFFU-style (a sim-funded
account starts at $0: its balance IS its profit), plus labelled ESTIMATES from business/payday.json. The page may overlay the site's
newer money/truth.json "open" bucket at run time (renaissance/dp/capital.js).
Deterministic: no clock; "asof" = the newest input date. Public-safe: public account labels only, never an account key or id.
"""
from __future__ import annotations

import csv
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.dp import common  # noqa: E402

NAME = "capital"
BIZ = ROOT / "research" / "business"
F_PAY = BIZ / "payouts.csv"
F_EXP = BIZ / "expenses.csv"
F_DRAFT = BIZ / "expenses_draft.csv"
F_PLAN = ROOT / "tools" / "web_public" / "business" / "plan.json"
F_LRULES = ROOT / "tools" / "web_public" / "ledger" / "rules.json"
F_DOOR = ROOT / "money_machines" / "money_door.json"
F_FLEET = ROOT / "tools" / "web_public" / "business" / "fleet_plan.json"
F_FORECAST = ROOT / "tools" / "web_public" / "business" / "forecast.json"
F_PAYDAY = ROOT / "tools" / "web_public" / "business" / "payday.json"
F_RULES = ROOT / "research" / "lit" / "mffu_rules.json"
NOT_BOUGHT = re.compile(r"rapid\s*eod\s*50k\s*#\s*3|rapid50_3", re.I)   # owner 2026-12-07 21:50 ET: never bought (truth_build NOT_BOUGHT)
DATE = re.compile(r"(20\d\d-\d\d-\d\d)")
PLANS = (("rapid_eod50k", r"rapid\s*eod\s*50k"), ("rapid_eod25k", r"rapid\s*eod\s*25k"), ("builder50k", r"builder\s*50k"), ("builder25k", r"builder\s*25k"))
PLAN_NAMES = {"builder50k": "Builder 50K", "builder25k": "Builder 25K", "rapid_eod25k": "Rapid EOD 25K", "rapid_eod50k": "Rapid EOD 50K"}
KEY_PLAN = {"mffu_builder_50k": "builder50k", "mffu_builder_25k": "builder25k", "mffu_rapid_eod_25k": "rapid_eod25k", "mffu_rapid_eod_50k": "rapid_eod50k"}
SIZE = {"builder50k": 50000.0, "builder25k": 25000.0, "rapid_eod25k": 25000.0, "rapid_eod50k": 50000.0}


def rel(p: pathlib.Path) -> str:
    return p.relative_to(ROOT).as_posix()


def load(p: pathlib.Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def rows(p: pathlib.Path) -> list:
    """CSV rows with their 1-based file line (header = line 1)."""
    try:
        with p.open(encoding="utf-8", newline="") as fh:
            out = []
            for i, r in enumerate(csv.DictReader(fh), start=2):
                if any((v or "").strip() for v in r.values()):
                    r["_line"] = i
                    out.append(r)
            return out
    except OSError:
        return []


def num(x):
    try:
        v = float(str(x).replace("$", "").replace(",", "").strip())
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def plan_of(text: str):
    t = str(text or "")
    for k, rx in PLANS:
        if re.search(rx, t, re.I):
            return k
    return None


def canon(s: str) -> str:
    """'Zlarior: Builder 50K eval' / 'Zlarior' + 50K -> 'zlarior 50k'; '#1' dropped (the first of a kind)."""
    t = re.sub(r"\(.*?\)", " ", str(s or "").lower())
    t = re.sub(r"\b(builder|eval|one-time|mffu|funded|sim)\b", " ", t).replace("#1", " ").replace("#", " ")
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", t).split())


def label_of(desc: str, plan: str | None) -> str:
    """public label: 'Zlarior: Builder 50K eval' -> 'Zlarior 50K'; 'Rapid EOD 25K #2, one-time' -> 'Rapid EOD 25K #2'."""
    d = str(desc or "").strip()
    if ":" in d:
        who = d.split(":", 1)[0].strip()
        if plan and not re.search(r"\d+k", who, re.I):
            who = f"{who} {PLAN_NAMES[plan].split()[-1]}"
        return who
    d = re.sub(r"\(.*?\)", "", d).split(",")[0].strip()
    return re.sub(r"\s+eval$", "", d).replace(" #1", "").strip()


def owner_prices() -> dict:
    """the owner's real prices per plan (CLAUDE.md 'Prop prices'): business/plan.json prices + ledger/rules.json (the $43 ATLAS 25K)."""
    out = {}
    pl = load(F_PLAN) or {}
    for k, v in (pl.get("prices") or {}).items():
        if num(v) is not None:
            out.setdefault(k, set()).add(round(num(v), 2))
    lr = load(F_LRULES) or {}
    for k, p in (lr.get("plans") or {}).items():
        key = {"builder_50k": "builder50k", "builder_25k": "builder25k"}.get(k)
        if not key or not isinstance(p, dict):
            continue
        for f in ("price_owner", "price_owner_atlas"):
            if num(p.get(f)) is not None:
                out.setdefault(key, set()).add(round(num(p[f]), 2))
    return {k: sorted(v) for k, v in out.items()}


def purchases(prices: dict):
    """-> (records, excluded). Confirmed rows first (expenses.csv), then drafts not already confirmed."""
    recs, excluded, seen = [], [], set()
    draft_rows = rows(F_DRAFT)
    by_key = {((r.get("date") or "").strip(), (r.get("account") or "").strip()): r for r in draft_rows}

    def rec(r, status, src):
        usd = num(r.get("amount_usd"))
        desc = (r.get("description") or r.get("type") or "").strip()
        twin = by_key.get(((r.get("date") or "").strip(), (r.get("account") or "").strip()))
        if twin is not None and ":" in (twin.get("description") or "") and ":" not in desc:
            desc = twin["description"].strip()                      # the draft file carries the public name of a confirmed row
        plan = plan_of(desc)
        ok_prices = prices.get(plan or "", [])
        return {"id": f"p{len(recs) + 1}", "date": (r.get("date") or "").strip() or None, "what": desc, "account": label_of(desc, plan),
                "plan": PLAN_NAMES.get(plan or "", None), "type": (r.get("type") or "").strip(), "usd": round(usd, 2) if usd is not None else None,
                "status": status, "firm": (r.get("firm") or "").strip(), "code": (r.get("code") or "").strip() or None,
                "note": (r.get("note") or "").strip() or None, "src": {"file": rel(src), "line": r["_line"]},
                "owner_price": ok_prices or None, "price_ok": (round(usd, 2) in ok_prices) if (usd is not None and ok_prices) else None}

    for r in rows(F_EXP):
        if num(r.get("amount_usd")) is None:
            continue
        seen.add(((r.get("date") or "").strip(), (r.get("account") or "").strip(), round(num(r["amount_usd"]), 2)))
        recs.append(rec(r, "confirmed", F_EXP))
    for r in draft_rows:
        usd, st = num(r.get("amount_usd")), (r.get("status") or "").strip().lower()
        key = ((r.get("date") or "").strip(), (r.get("account") or "").strip(), round(usd or 0.0, 2))
        if usd is None or st == "confirmed" or key in seen:
            continue
        desc = (r.get("description") or "").strip()
        if NOT_BOUGHT.search(desc) or NOT_BOUGHT.search(r.get("account") or ""):
            excluded.append({"what": label_of(desc, plan_of(desc)), "usd": round(usd, 2), "src": {"file": rel(F_DRAFT), "line": r["_line"]},
                             "why": "Never bought (owner 2026-12-07): the PC slot had no account behind it. Not a money row."})
            continue
        if st.startswith("draft"):
            recs.append(rec(r, "draft", F_DRAFT))
        else:
            excluded.append({"what": label_of(desc, plan_of(desc)), "usd": round(usd, 2), "src": {"file": rel(F_DRAFT), "line": r["_line"]},
                             "why": "Not known whether it was bought: waiting for the owner's answer. Not a money row."})
    return recs, excluded


def payouts():
    out = []
    for r in rows(F_PAY):
        got = num(r.get("received_usd"))
        if got is None:
            continue
        out.append({"id": f"r{len(out) + 1}", "date": (r.get("date") or "").strip() or None, "firm": (r.get("firm") or "").strip(),
                    "requested": num(r.get("requested_usd")), "usd": round(got, 2), "method": (r.get("method") or "").strip() or None,
                    "note": (r.get("note") or "").strip() or None, "src": {"file": rel(F_PAY), "line": r["_line"]}})
    return out


def eval_target(rules: dict, plan: str):
    """the eval profit target from research/lit/mffu_rules.json (its blocks differ in shape: builder_50k.eval.profit_target,
    builder_25k.profit_target, rapid_eod_25k.eval.value.target). None when not found (shown as missing)."""
    b = rules.get(plan.replace("builder", "builder_").replace("rapid_eod", "rapid_eod_")) or {}
    for cand in ((b.get("eval") or {}).get("profit_target"), b.get("profit_target")):
        if isinstance(cand, dict) and num(cand.get("value")) is not None:
            return num(cand["value"])
    v = (b.get("eval") or {}).get("value")
    if isinstance(v, dict) and num(v.get("target")) is not None:
        return num(v["target"])
    return None


def sim_block(recs: list) -> dict:
    """the PC-reported sim / eval account states (business/forecast.json), MFFU-style, + the labelled first-payout ESTIMATES."""
    fc = load(F_FORECAST) or {}
    lr = (load(F_LRULES) or {}).get("plans") or {}
    rules = load(F_RULES) or {}
    pd = load(F_PAYDAY) or {}
    made = str(fc.get("made") or "")
    asof = (DATE.search(made) or [None])[0] if DATE.search(made) else None
    accts = []
    for key, a in sorted((fc.get("accounts") or {}).items()):
        if not isinstance(a, dict) or not isinstance(a.get("state"), dict):
            continue
        plan = KEY_PLAN.get(str(a.get("plan") or ""))
        stage = str(a.get("stage") or "").lower()
        st = a["state"]
        bal = num(st.get("balance"))
        if plan is None or stage not in ("eval", "funded", "passed"):
            continue
        size = SIZE[plan]
        start = size
        profit = round(bal - start, 2) if bal is not None else None
        target = None
        if stage == "eval":
            target = eval_target(rules, plan)
        first = None
        if stage == "funded":
            p = (lr.get(plan.replace("builder", "builder_")) or {}).get("payout") or {}
            if num(p.get("buffer")) is not None and num(p.get("min")) is not None:
                first = round(num(p["buffer"]) + num(p["min"]), 2)
        name = str(a.get("name") or "")
        if not re.search(r"\d+k", name, re.I):
            name = f"{name} {PLAN_NAMES[plan].split()[-1]}"          # public label: 'Zlarior' -> 'Zlarior 50K'
        accts.append({"name": name, "plan": PLAN_NAMES[plan], "stage": stage, "start": start, "balance": round(bal, 2) if bal is not None else None,
                      "mffu_balance": profit if stage == "funded" else None, "profit": profit, "target": target,
                      "to_target": round(target - profit, 2) if (target is not None and profit is not None) else None,
                      "first_payout_at": first, "room": num(st.get("room")), "floor": num(st.get("floor")),
                      "canon": canon(name)})
    have = {a["canon"] for a in accts}
    for r in recs:                                     # a bought account with no balance in this snapshot: said so, never $0
        c = canon(r["account"])
        if c and c not in have:
            have.add(c)
            accts.append({"name": r["account"], "plan": r["plan"], "stage": None, "start": None, "balance": None, "mffu_balance": None,
                          "profit": None, "target": None, "to_target": None, "first_payout_at": None, "room": None, "floor": None, "canon": c,
                          "missing": "No balance for it in this snapshot (bought, not in the PC report the forecast used)."})
    est = []
    h2 = ((pd.get("rows") or {}).get("H2") or {}).get("accounts") or {}
    for k, v in sorted(h2.items()):
        if not isinstance(v, dict) or not v.get("first_pay_med"):
            continue
        est.append({"name": str(v.get("name") or k), "first_pay_med": v.get("first_pay_med"), "first_pay_p10": v.get("first_pay_p10"),
                    "first_pay_p90": v.get("first_pay_p90"), "usd": num(v.get("first_pay_usd")), "p_no_pay_6m": num(v.get("p_no_pay_6m")),
                    "label": "ESTIMATE: first payout (middle of 1,000 runs of a Jul-Oct 2026-like market). Not a promise."})
    return {"asof": asof, "source": rel(F_FORECAST), "made": made or None, "state_source": fc.get("state_source"),
            "rule": "Simulated / evaluation accounts on MFFU. Not money until a payout reaches the bank. MFFU shows a sim-funded account from $0: "
                    "its balance IS its profit.",
            "accounts": accts, "estimates": est, "estimates_src": rel(F_PAYDAY), "estimates_asof": pd.get("date")}


def build() -> dict:
    prices = owner_prices()
    recs, excluded = purchases(prices)
    pays = payouts()
    door = load(F_DOOR) or {}
    fleet = load(F_FLEET) or {}
    costs = door.get("costs") or {}
    subs = costs.get("subscriptions")
    conf = [r for r in recs if r["status"] == "confirmed" and r["usd"] is not None]
    drafts = [r for r in recs if r["status"] == "draft" and r["usd"] is not None]
    paid = round(sum(p["usd"] for p in pays), 2)
    spent = round(sum(r["usd"] for r in conf), 2)
    dsum = round(sum(r["usd"] for r in drafts), 2)
    have_pay_file = F_PAY.exists()

    nodes = [
        {"id": "own", "col": 0, "label": "Your own money", "sub": "paid the evaluation fees", "state": "measured"},
        {"id": "payouts", "col": 0, "label": "MFFU payouts", "sub": f"{len(pays)} recorded" if pays else "none recorded yet", "state": "measured" if pays else "none"},
        {"id": "revenue", "col": 0, "label": "Business revenue", "sub": "agency, gigs, products", "state": "not_recorded"},
        {"id": "fees", "col": 1, "label": "Evaluation fees", "sub": "MFFU, owner's prices", "state": "measured"},
        {"id": "tools", "col": 1, "label": "Data & tools", "sub": "subscriptions", "state": "none" if subs == [] else "not_recorded"},
        {"id": "tax", "col": 1, "label": "Tax pot", "sub": "set aside from payouts", "state": "none"},
        {"id": "savings", "col": 1, "label": "Savings", "sub": "kept money", "state": "not_recorded"},
        {"id": "reinvest", "col": 1, "label": "Reinvestment", "sub": "new evals paid from payouts", "state": "none"},
    ]
    flows = []
    for r in recs:
        nodes.append({"id": r["id"], "col": 2, "label": r["account"], "sub": f"{r['plan'] or r['type']} · {r['date'] or 'no date'}", "state": r["status"]})
        flows.append({"id": f"f_{r['id']}", "from": "fees", "to": r["id"], "usd": r["usd"], "state": r["status"], "records": [r["id"]],
                      "label": f"{r['account']}: {r['plan'] or r['type']}"})
    if conf:
        flows.append({"id": "f_own_fees_c", "from": "own", "to": "fees", "usd": spent, "state": "confirmed", "records": [r["id"] for r in conf],
                      "label": "Evaluation fees you paid (confirmed)"})
    if drafts:
        flows.append({"id": "f_own_fees_d", "from": "own", "to": "fees", "usd": dsum, "state": "draft", "records": [r["id"] for r in drafts],
                      "label": "Evaluation fees waiting for your yes (drafts)"})
    tax = num(fleet.get("tax"))
    nb = fleet.get("next_buy") or {}
    flows += [
        {"id": "f_pay_tax", "from": "payouts", "to": "tax", "usd": None, "state": "none" if not pays else "not_recorded", "records": [],
         "label": "Tax set-aside from payouts",
         "note": (f"Plan rule: {round(tax * 100)}% of each payout goes to the tax pot ({rel(F_FLEET)}: {fleet.get('tax_note') or ''})." if tax is not None else "No tax rule found.")
                 + (" No payout recorded yet, so nothing has been set aside." if not pays else " The set-aside itself is not recorded in a file.")},
        {"id": "f_pay_reinvest", "from": "payouts", "to": "reinvest", "usd": None, "state": "none" if not pays else "not_recorded", "records": [],
         "label": "New evals paid from payouts",
         "note": (f"Plan: {nb.get('what')} (${num(nb.get('usd')):,.0f}, code {nb.get('code')}) from {nb.get('from')}." if nb.get("what") and num(nb.get("usd")) is not None else "No reinvestment plan found.")
                 + (" No payout recorded yet, so nothing has been reinvested." if not pays else "")},
        {"id": "f_pay_savings", "from": "payouts", "to": "savings", "usd": None, "state": "none" if not pays else "not_recorded", "records": [],
         "label": "Kept from payouts", "note": "No savings record in the repo." + (" No payout recorded yet." if not pays else "")},
        {"id": "f_rev", "from": "revenue", "to": "savings", "usd": None, "state": "not_recorded", "records": [],
         "label": "Business revenue", "note": "No revenue record in the repo: the agency's client payments live in the PC's private ledger (money_out/), which is never published."},
        {"id": "f_tools", "from": "own", "to": "tools", "usd": None, "state": "none" if subs == [] else "not_recorded", "records": [],
         "label": "Data and tool subscriptions",
         "note": (f"{rel(F_DOOR)} lists no subscription: {costs.get('note') or ''}" if subs == [] else "No subscription file found.")},
    ]
    if pays:
        flows.append({"id": "f_pay_in", "from": "payouts", "to": "savings", "usd": paid, "state": "confirmed", "records": [p["id"] for p in pays],
                      "label": "Payouts received", "note": "Where the money went after it landed is not recorded."})

    dates = [r["date"] for r in recs if r["date"]] + [p["date"] for p in pays if p["date"]]
    for v in ((load(F_FORECAST) or {}).get("made"), door.get("asof"), fleet.get("date"), (load(F_PAYDAY) or {}).get("date")):
        m = DATE.search(str(v or ""))
        if m:
            dates.append(m.group(1))
    doc = {
        "v": 1, "kind": "dp-capital", "asof": max(dates) if dates else None,
        "src": [rel(p) for p in (F_PAY, F_EXP, F_DRAFT, F_PLAN, F_LRULES, F_DOOR, F_FLEET, F_FORECAST, F_PAYDAY, F_RULES) if p.exists()],
        "rule": "Real money only in the network: payouts that reached the bank, purchases you made. Drafts are drawn apart and wait for your yes. "
                "A flow no file records is drawn as 'not recorded', never estimated. Sim and eval balances live in their own block and are never added in.",
        "totals": {
            "paid": {"usd": paid if have_pay_file else None, "n": len(pays), "state": "ok" if have_pay_file else "missing", "src": rel(F_PAY)},
            "spent": {"usd": spent, "n": len(conf), "src": rel(F_EXP)},
            "draft": {"usd": dsum, "n": len(drafts), "src": rel(F_DRAFT)},
            "net": {"usd": round(paid - spent, 2) if have_pay_file else None, "label": "Net real money = paid - spent (confirmed)"},
            "net_if_drafts": {"usd": round(paid - spent - dsum, 2) if have_pay_file else None, "label": "if every draft is confirmed"},
        },
        "prices": prices,
        "nodes": nodes, "flows": flows, "records": recs, "payouts": pays, "excluded": excluded,
        "sim": sim_block(recs),
    }
    for a in doc["sim"]["accounts"]:
        a.pop("canon", None)
    return doc


if __name__ == "__main__":
    sys.exit(common.main(NAME, build))
