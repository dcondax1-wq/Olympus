"""EVAL ECONOMICS data (day-evalroi 2026-11-27, lead: "per account type: expected $ per $1, months to break even, best next buy").
PAPER / READ ONLY: reads the stored eval simulations and writes tools/web_public/nq/roi.json for nq/roi.html (and the Accounts card).

Sources (no new simulation here):
  research/plans/results.json        the real-engine plan ranking (rank.py: today's eval sizing, ATLAS's lane, every MFFU rule, re-buys),
                                     1,000 paths: eval pass / fail % in 60 sessions + median sessions to pass; the 6-month slot: owner $,
                                     fees, net, owner $ per $1 of fees, first payout (median sessions), funded lost %
  research/badcase/results.json      the same engine on a 2025-like market (Builder 50K / 25K, Rapid EOD 25K)
  research/evalroi/rapid50_y25.json  the Rapid EOD 50K in a 2025-like market (the one plan badcase did not run)
Prices = the OWNER's real prices (CLAUDE.md: Builder 50K $91.80, 25K $63 / $43; Rapid EOD 25K $97.20; Rapid EOD 50K $165), never list.
Slots = MFFU's limits (docs/ACCOUNT_RULES.md: funded Builder 50K x1, Builder 25K x2, Rapid EOD 25K x3, Rapid EOD 50K x3, 5 in all) minus
today's accounts (Zlarior 50K eval, Zlarior 25K #2 eval, ATLAS 25K funded, Rapid EOD 25K eval).
Note: the stored Builder runs predate big-consfix (a Builder pass from a loss was not counted): their pass % / $ are 0.1-2.2 points / $4-145
a slot low (research/writeups/consfix-2026-11-26.md); said on the page.

    python -X utf8 tools/roi_build.py          -> tools/web_public/nq/roi.json

CHECKED (2026-12-27): the page led with "$54 back per $1 of fees" from the November runs (a market exactly like Jul-Oct 2026, 1 tick a fill).
The strategy night of 12-26 re-tested the Builders at the fills the bot really gets (research/wave26/s-cap/prop_fills.py): $0.72 to $1.06 per $1
on the 50K and $0.38 to $0.60 on the 25K in a market like 2021-25. The pages show THESE numbers; the November rows stay in the file as history.
"""
from __future__ import annotations

import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "roi.json")
LEDGER = os.path.join(ROOT, "tools", "web_public", "nq", "roi_ledger.json")   # every account bought, with its stage (eval / funded)
PLAN_OF = {"Builder 50K": "mffu_builder_50k", "Builder 25K": "mffu_builder_25k", "Rapid EOD 25K": "mffu_rapid_eod_25k", "Rapid EOD 50K": "mffu_rapid_eod_50k"}


def held(path: str = LEDGER) -> tuple[int, dict]:
    """(accounts held, {plan key: how many are SIM-FUNDED}) from the ledger's stages. e6-walk (lead 12-03): an EVAL uses no sim-funded slot;
    only a funded account does (MFFU's own pages conflict on the funded limit: docs/ACCOUNT_RULES.md 'Open conflict')."""
    try:
        with open(path, encoding="utf-8") as fh:
            acc = [a for a in (json.load(fh).get("accounts") or []) if isinstance(a, dict)]
    except (OSError, ValueError):
        return 0, {}
    funded = {}
    for a in acc:
        if str(a.get("stage") or "").lower() == "funded" and PLAN_OF.get(a.get("plan")):
            funded[PLAN_OF[a["plan"]]] = funded.get(PLAN_OF[a["plan"]], 0) + 1
    return len(acc), funded


HELD, FUNDED = held()


PLANS = [  # key, name, owner's real price, MFFU sim-funded cap, how many of today's accounts are FUNDED on it (the ledger's stages)
    ("mffu_builder_50k", "Builder 50K", 91.80, 1, FUNDED.get("mffu_builder_50k", 0)),
    ("mffu_builder_25k", "Builder 25K", 63.00, 2, FUNDED.get("mffu_builder_25k", 0)),
    ("mffu_rapid_eod_25k", "Rapid EOD 25K", 97.20, 3, FUNDED.get("mffu_rapid_eod_25k", 0)),
    ("mffu_rapid_eod_50k", "Rapid EOD 50K", 165.00, 3, FUNDED.get("mffu_rapid_eod_50k", 0)),
]
TOTAL_CAP, USED_TOTAL = 5, sum(FUNDED.values())     # MFFU: 5 sim-funded in all; used = funded accounts only (evals use none)
SESSIONS_A_MONTH = 21
# "ever pays" in 100 evals (like 2021-25) and the Rapids' $ back per $1: research/wave26/s-prop/REPORT.md, both at 1 tick
# a fill, so the truth is LOWER: the page says "at most" / "less than". The Builders' $ come from prop_fills.json (real fills, a range).
EVER_PAYS = {"mffu_builder_50k": 7, "mffu_builder_25k": 7}
RAPID_CAP = {"mffu_rapid_eod_25k": (1.01, 1.63), "mffu_rapid_eod_50k": (1.63, 2.84)}   # like 2021-25, 1 week in 10 like 2026
REAL_FILLS = (2.0, 3.85)   # the two measured fill costs, $ a micro on top of 1 tick (s-fillcost: 4 to 8 ticks); $5.00 is only a stress row
FILLS_PLAN = {"mffu_builder_50k": "B50", "mffu_builder_25k": "B25"}


def checked(key: str, fills: list) -> dict:
    """{old: [lo, hi], mix: [lo, hi], pays: n | None}: $ back per $1 of fees; lo None = only an upper limit is known"""
    if key in RAPID_CAP:
        o, m = RAPID_CAP[key]
        return {"old": [None, o], "mix": [None, m], "pays": None}

    def at(market):
        v = sorted(r["back_per_fee"] for r in fills if r["plan"] == FILLS_PLAN[key] and r["market"] == market and r["extra_usd_a_micro"] in REAL_FILLS)
        return [v[0], v[-1]]
    return {"old": at("2021-25"), "mix": at("+10% 2026"), "pays": EVER_PAYS[key]}


SPENT = [  # what the owner paid for today's accounts (docs/ACCOUNT_RULES.md, STATE.md); earlier failed evals are not recorded anywhere
    {"name": "Zlarior Builder 50K eval", "usd": 91.80, "src": "docs/ACCOUNT_RULES.md"},
    {"name": "Zlarior Builder 25K #2 eval", "usd": 63.00, "src": "docs/ACCOUNT_RULES.md"},
    {"name": "Rapid EOD 25K eval", "usd": 97.20, "src": "docs/ACCOUNT_RULES.md"},
    {"name": "Rapid EOD 25K #2 eval", "usd": 97.20, "src": "bought 2026-12-03 (the lead: the same $97.20 as the 1st)"},
    {"name": "ATLAS's Builder 25K eval (now funded)", "usd": 43.00, "src": "the owner confirmed it on 2026-12-21 (business/decisions.json confirm-purchases)"},
]


def _j(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as fh:
        return json.load(fh)


def market(row: dict | None) -> dict | None:
    if not isinstance(row, dict):
        return None
    e, s = row.get("eval") or {}, row.get("slot") or {}
    fees = s.get("fees_6m") or 0
    per = s.get("per_dollar")
    if per is None and fees:
        per = round((s.get("owner_6m") or 0) / fees, 2)
    fp = s.get("first_pay_med")
    return {"pass": e.get("pass"), "blow": e.get("fail"), "days": e.get("med_days"), "net6": s.get("net_6m"), "per_dollar": per,
            "owner6": s.get("owner_6m"), "fees6": round(fees, 1) if fees else fees, "first_pay_days": fp,
            "first_pay_months": round(fp / SESSIONS_A_MONTH, 1) if fp else None, "lost": s.get("p_lost"), "no_pay": s.get("no_pay", s.get("no_pay_pct"))}


def build() -> dict:
    rank = _j("research", "plans", "results.json")["rows"]
    bad = _j("research", "badcase", "results.json")["plans"]
    r50 = _j("research", "evalroi", "rapid50_y25.json")
    fills = _j("research", "wave26", "s-cap", "prop_fills.json")
    rows = []
    for key, name, price, cap, used in PLANS:
        R = rank[key]
        M = {m: market(R.get(m)) for m in ("H2", "H1", "REF")}
        y = (bad.get(key) or {}).get("Y25") or (r50["Y25"] if key == "mffu_rapid_eod_50k" else None)
        M["Y25"] = market(y)
        free = max(0, min(cap - used, TOTAL_CAP - USED_TOTAL))
        g = M["H2"]
        rows.append({"key": key, "name": name, "price": price, "cap": cap, "used": used, "free": free,
                     "markets": M, "checked": checked(key, fills), "break_even_months": g["first_pay_months"] if g and (g["net6"] or 0) > 0 else None})
    spent_lo = round(sum(x["usd"] for x in SPENT), 2)
    spent_hi = round(sum(x.get("usd_hi", x["usd"]) for x in SPENT), 2)
    out = {"v": 1, "made": dt.date.today().isoformat(), "rows": rows, "spent": SPENT, "spent_lo": spent_lo, "spent_hi": spent_hi,
           "slots": {"used": USED_TOTAL, "cap": TOTAL_CAP}, "held": HELD, "funded": USED_TOTAL,
           "markets": {"H2": "2026 Jul-Oct-like (the fair test)", "H1": "2026 Jan-Jun-like (good)", "REF": "2021-25 mix", "Y25": "2025-like"},
           "src": "research/plans/results.json + research/badcase/results.json + research/evalroi/rapid50_y25.json (1,000 runs each, real engine)",
           "consfix": "Builder runs predate the 2026-11-26 pass-count fix: their pass % / $ are slightly low (0.1-2.2 points, $4-145 a slot)"}
    c = {r["key"]: r["checked"] for r in rows}
    b50, b25 = c["mffu_builder_50k"], c["mffu_builder_25k"]

    def d(v):
        return f"${v[0]:.2f} to ${v[1]:.2f}"
    out["checked"] = {"asof": "2026-12-26", "src": "research/wave26/s-prop + s-cap/prop_fills.py"}
    out["best"] = {"key": None, "head": "Buy no eval now",   # owner 12-21: "No more evals until we blow one"
                   "short": f"If the market is like 2021-25, $1 of fees brings back about {d(b50['old'])} on a 50K and {d(b25['old'])} on a 25K.",
                   "line": (f"Your rule: no new eval until one is lost. If the market is like 2021-25, every $1 of fees brings back about {d(b50['old'])} on a "
                            f"Builder 50K and {d(b25['old'])} on a Builder 25K. If 1 week in 10 is like 2026, about {d(b50['mix'])} and {d(b25['mix'])}. "
                            "If you do lose one, the Builder 50K at $91.80 held up best.")}
    return out


def main() -> int:
    d = build()
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1)
    print(d.get("best", {}).get("line", "no free slot"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
