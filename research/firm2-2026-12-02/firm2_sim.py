"""Firm 2 study (2026-12-02): LIT's real 2026 trades (costs in: $1.90 a micro round trip + 1 tick slippage) played end to end
under each candidate firm's rules as re-checked on the firms' official pages on 2026-12-02 (docs/FIRM2_RULES.md).
Reuses the rule engine of tools/lit_funded_firms.py (eval -> activation -> funded -> payouts, 6 months, Monte Carlo
1,500 paths in 5-session blocks; H1 = Jan-Jun 2026 picked, H2 = Jul-Oct 2026 check, 2021-25 reference).
Sizing = the owner's live presets for every firm (eval: two_week "one winner passes", room_f 0.4 to session 80; funded: 60% of
the room, <= $1,500 a trade, a winner <= $2,000), so the firms are compared on the same bot, not on a per-firm tuned bot.
Prices = discounted (promo seen 2026-12-02 or the owner's code), never list.

    python tools/lit_funded_firms.py units                   # once: rebuild the trade caches
    python research/firm2-2026-12-02/firm2_sim.py            # -> research/firm2-2026-12-02/results.json
Paper research only.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools import lit_funded_firms as L  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
LIVE_EVAL = {"base": "need", "until": 80, "room_f": 0.4, "max_usd": None, "margin": 0.95}
FUNDED = L.FUNDED_MODE if hasattr(L, "FUNDED_MODE") else None


def tier1_ids(window_min=5):
    """entry_t of trades OPENED inside +/- window_min of an 08:30 ET CPI / NFP / PPI release (Topstep / TPT style ban)."""
    import zoneinfo
    ny = zoneinfo.ZoneInfo("America/New_York")
    days = set()
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "news", "events.csv"), encoding="utf-8")):
        if r["time_et"] == "08:30" and r["event"].split(" ")[0] in ("CPI", "Non-Farm", "PPI"):
            days.add(r["date"])
    out = set()
    for t in L.data()["trades"]:
        e = dt.datetime.fromtimestamp(t["entry_t"], ny)
        if e.strftime("%Y-%m-%d") in days:
            k = e.replace(hour=8, minute=30, second=0, microsecond=0)
            if abs((e - k).total_seconds()) <= window_min * 60:
                out.add(t["entry_t"])
    return out


def plans():
    F, P = L.F, []

    def add(pid, firm, name, target, mll, price, *, trail="eod", lock=100.0, dll=None, cons=None, min_days=1, micros=40,
            monthly=False, act=0.0, funded=None, skip=None, note=""):
        P.append(dict(id=pid, firm=firm, plan=name, target=float(target), mll=float(mll), trail=trail, lock=lock, dll=dll,
                      cons=cons, min_days=min_days, max_micros=micros, price=price, list_price=None, monthly=monthly, act=act,
                      funded=funded, scale=float(mll) / 2000.0, skip=skip, note=note,
                      fixed_eval=LIVE_EVAL, fixed_funded=L.plans()[0]["fixed_funded"]))

    # baseline: the owner's MFFU Builder 50K (rules: research/lit/mffu_rules.json)
    add("mffu_builder_50k", "MyFundedFutures", "Builder 50K (baseline, owner's plan)", 3000, 2000, 91.80, dll=1000, min_days=2,
        funded=F(dll=1000, buffer=2100, pay_min=500, pay_max=2000, days=2, cons=0.5, split=0.8, max_payouts=5, first_wait=2),
        note="owner's price")
    # Lucid: support.lucidtrading.com (checked 2026-12-02)
    add("lucid_flex_50k", "Lucid Trading", "LucidFlex 50K (no DLL)", 3000, 2000, 124.0, cons=0.4, micros=40,
        funded=F(buffer=0.0, pay_min=500, pay_max=2000, pay_pct=0.5, win_days=5, win_min=150, split=0.9, max_payouts=5),
        note="$177 list -30% promo (SOPF, 2026-12-02); funded scaling plan 20 micros to +$1K, 30 to +$2K (not modelled: "
             "the funded preset already risks <= $1,500 ~ 20-30 micros on a 25-pt stop)")
    add("lucid_pro_50k", "Lucid Trading", "LucidPro 50K (DLL $1,200)", 3000, 2000, 126.0, dll=1200,
        funded=F(dll=1200, buffer=2100, pay_min=500, pay_max=[2000, 2500], cyc_min=500, cons=0.4, split=0.9, max_payouts=5),
        note="$180 list (with DLL) -30% promo")
    # Topstep: help.topstep.com (checked 2026-12-02). Needs the ProjectX API port (not NinjaTrader), $14.50/mo API.
    tsk = tier1_ids(5)
    add("topstep_50k_api", "Topstep", "Combine 50K -> XFA Standard (API port, Tier-1 entries skipped)", 3000, 2000, 49.0 + 14.5,
        lock=0.0, cons=0.55, min_days=2, micros=50, monthly=True, act=149.0,
        funded=F(lock=0.0, buffer=0.0, pay_min=125, pay_max=2000, pay_pct=0.5, win_days=5, win_min=150, split=0.9),
        skip=tsk, note="$49/mo + $14.50/mo API + $149 activation per XFA; 08:25-08:35 CPI/NFP/PPI entries skipped in eval + XFA")
    # Bulenox: bulenox.com (checked 2026-12-02); Option 2 (EOD) only; payout caps from a 2025 secondary source
    add("bulenox_opt2_50k", "Bulenox", "Qualification 50K Option 2 (EOD) -> Master", 3000, 2500, 175.0, dll=1100, micros=70,
        act=148.0, funded=F(dll=1100, buffer=2600, pay_min=1000, pay_max=[1500, 1500, 1500, L.BIG], every=5, days=10, cons=0.4,
                             split=0.9),
        note="needs written bot approval; Master caps / 10 days / $148 activation unconfirmed (secondary 2025)")
    return P


def fn_plans():
    """FundedNext Futures, filled from the 2026-12-02 check (see docs/FIRM2_RULES.md)."""
    F, P = L.F, []
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fn_rules.json")
    if not os.path.exists(path):
        return P
    for r in json.load(open(path, encoding="utf-8")):
        P.append(dict(id=r["id"], firm="FundedNext Futures", plan=r["plan"], target=r["target"], mll=r["mll"], trail=r.get("trail", "eod"),
                      lock=r.get("lock", 100.0), dll=r.get("dll"), cons=r.get("cons"), min_days=r.get("min_days", 1), max_micros=40,
                      price=r["price"], list_price=None, monthly=False, act=0.0, funded=F(**r["funded"]), scale=r["mll"] / 2000.0,
                      skip=None, note=r.get("note", ""), fixed_eval=LIVE_EVAL, fixed_funded=L.plans()[0]["fixed_funded"]))
    return P


def main():
    L.data()
    base_by = L._D["by"]
    out = {"built": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "rules_checked": "2026-12-02",
           "trades": "LIT live rules, 631 trades 2021-11..2026-10 (120 in 2026), $1.90/micro + 1 tick", "eval_cfg": LIVE_EVAL,
           "plans": []}
    for P in plans() + fn_plans():
        skip = P.pop("skip")
        L._D["by"] = [[t for t in day if t["entry_t"] not in skip] for day in base_by] if skip else base_by
        L._LIFE.clear()
        r = L.study_plan(P)
        row = {k: P[k] for k in ("id", "firm", "plan", "price", "monthly", "act", "note")}
        row["skipped_trades"] = len(skip or ())
        row["eval"] = {s: r["eval"][s] for s in ("H1", "H2")}
        row["funded"] = {s: {k: r["funded"][s].get(k) for k in ("per_month", "loss_6m", "first_med", "payouts_mean")} for s in ("H1", "H2", "2021-25")}
        row["life"] = r["life"]
        out["plans"].append(row)
    L._D["by"] = base_by
    L._LIFE.clear()
    allp = {q["id"]: q for q in plans() + fn_plans()}
    R = {i: {"eval_cfg": LIVE_EVAL, "funded_cfg": allp[i]["fixed_funded"]} for i in allp}
    out["combos"] = []
    for ids in (["mffu_builder_50k", "fn_rapid_daily_50k"], ["mffu_builder_50k", "lucid_pro_50k"],
                ["mffu_builder_50k", "fn_rapid_daily_50k", "lucid_pro_50k"]):
        for span in ("H1", "H2", "2021-25"):
            c = L.combo([allp[i] for i in ids], R, span)
            out["combos"].append(c)
            print("combo", "+".join(ids), span, "$/mo", c["net_per_month"], "m4-6", c["months4_6_per_month"], "neg", c["neg_6m"], "all lost", c["all_lost_one_funded"])
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, default=float)
    for p in out["plans"]:
        print(f"{p['id']:22s} eval2wk H1 {p['eval']['H1']['p10']:5} H2 {p['eval']['H2']['p10']:5} | life $/mo H1 {p['life']['H1']['net_per_month']:5} "
              f"H2 {p['life']['H2']['net_per_month']:5} m4-6 H2 {p['life']['H2']['months4_6_per_month']:5} neg H2 {p['life']['H2']['neg_6m']}% "
              f"| 21-25 {p['life']['2021-25']['net_per_month']}")


if __name__ == "__main__":
    main()
