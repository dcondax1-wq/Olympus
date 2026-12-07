"""K8 most-profitable-conditions study (night-kalshi9 2026-12-07). Pre-registered in PREREG.md (same folder).
Local data only (run fetch.py first). Reuses research/kalshi_k8_monday/k8m_data.py (+20 s walk, exact fees).

    python research/kalshi_k8_cond/study.py     -> research/kalshi_k8_cond/result.json + RESULT.md
"""
from __future__ import annotations

import bisect
import datetime as dt
import itertools
import json
import math
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "research", "kalshi_k8_monday"))
sys.path.insert(0, ROOT)
import k8m_data as D  # noqa: E402
from engine import kalshi_adapt as KA, kalshi_clock as KC  # noqa: E402

TAPE = os.path.join(HERE, "data", "tape.jsonl")
OLD_MK = "/home/user/kalshi_cache/kmetal/mk_{}.jsonl"
NEW_MK = os.path.join(HERE, "data", "mk_{}.jsonl")
FIRST, LAST = dt.date(2026, 8, 3), dt.date(2026, 12, 4)
PICK = (dt.date(2026, 8, 3), dt.date(2026, 10, 2))
CHECK = (dt.date(2026, 10, 5), dt.date(2026, 12, 4))
FWD = (dt.date(2026, 11, 19), dt.date(2026, 12, 4))
LEGS5 = [x["id"] for x in KC.LEGS]                        # executor order = time order (05:15, 05:15, 16:00, 16:45, 16:45)
LIVE3 = ("gold_0530_down", "gold_1700_up", "silver_1700_up")
CODE = KC.LEG_CODE
CAP_DAY = 3
WEEKS_MONTH = 52 / 12
# US market holidays / early closes in the record (CME), and bond-only holidays
US_HOL = {dt.date(2026, 9, 7), dt.date(2026, 11, 26)}
EARLY = {dt.date(2026, 11, 27)}
BOND_ONLY = {dt.date(2026, 10, 12), dt.date(2026, 11, 11)}


# ------------------------------------------------------------------ data
def load_tape():
    D._TAPE.clear()
    for t, r in KA.read_tape(TAPE).items():
        D._TAPE[t] = {"o": float(r["o"]), "res": r["res"], "tr": r.get("tr") or []}


def settles(series):
    """[(close epoch, settle)] sorted, old cache + new list."""
    out = {}
    for p in (OLD_MK.format(series), NEW_MK.format(series)):
        if not os.path.exists(p):
            continue
        for ln in open(p, encoding="utf-8"):
            try:
                r = json.loads(ln)
                c = dt.datetime.fromisoformat(r["close_time"].replace("Z", "+00:00")).timestamp()
                v = float(r["expiration_value"])
            except (ValueError, TypeError, KeyError):
                continue
            out[c] = v
    return sorted(out.items())


SER = {}


def regime(series, o):
    """vol24 (std of 15-min log changes over the 24 h before o), tr24 / tr5d (log move to the last settle before o)."""
    if series not in SER:
        s = settles(series)
        SER[series] = ([x[0] for x in s], [x[1] for x in s])
    ts, vs = SER[series]
    i = bisect.bisect_right(ts, o) - 1
    if i < 10:
        return None
    last = vs[i]
    j = bisect.bisect_left(ts, o - 86400)
    seg = vs[j:i + 1]
    ch = [math.log(b / a) for a, b in zip(seg, seg[1:]) if a > 0 and b > 0 and ts[j] > 0]
    vol = st.pstdev(ch) if len(ch) >= 20 else None
    a24 = vs[j] if j <= i else None
    k = bisect.bisect_left(ts, o - 7 * 86400)
    a5 = vs[k] if k <= i else None
    return {"vol24": vol, "tr24": math.log(last / a24) if a24 else None, "tr5d": math.log(last / a5) if a5 else None}


def all_rows(stake):
    rows = []
    for r in D.bets(stake=stake, legs=LEGS5, first=FIRST, last=LAST, cap=0.70):
        if not r.get("n"):
            continue
        L = KC.LEG[r["leg"]]
        r["reg"] = regime(L["series"], r["o"]) or {}
        r["sign"] = 1 if r["side"] == "yes" else -1         # +1 = our side gains when the metal rises
        rows.append(r)
    return rows


# ------------------------------------------------------------------ scoring
def apply_cap(rows):
    """3 bets a day in time order (the executor's max_bets_per_day)."""
    out, by = [], {}
    for r in sorted(rows, key=lambda r: (r["day"], r["o"], LEGS5.index(r["leg"]))):
        if by.get(r["day"], 0) >= CAP_DAY:
            continue
        by[r["day"]] = by.get(r["day"], 0) + 1
        out.append(r)
    return out


def in_(r, span):
    return span[0] <= r["day"] <= span[1]


def weeks(span):
    return ((span[1] - span[0]).days + 3) / 7.0     # Mon..Fri spans: (+3) makes 9 calendar weeks = 9.0


def score(rows, span):
    r = sorted([x for x in rows if in_(x, span)], key=lambda x: x["o"])
    w = weeks(span)
    if not r:
        return {"bets": 0, "bets_week": 0, "win": None, "usd_bet": None, "net": 0.0, "usd_month": 0.0, "streak": 0, "max_dd": 0.0}
    eq = peak = dd = 0.0
    streak = cur = 0
    for x in r:
        eq += x["pnl"]
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
        cur = 0 if x["won"] else cur + 1
        streak = max(streak, cur)
    net = sum(x["pnl"] for x in r)
    return {"bets": len(r), "bets_week": round(len(r) / w, 2), "win": round(sum(x["won"] for x in r) / len(r), 3),
            "usd_bet": round(net / len(r), 3), "net": round(net, 2), "usd_month": round(net / w * WEEKS_MONTH, 2),
            "streak": streak, "max_dd": round(dd, 2)}


# ------------------------------------------------------------------ variants: (family, name, keep(row, ctx) -> bool, legs)
def first_month_day(day, days):
    m = [d for d in days if d.year == day.year and d.month == day.month]
    return day == min(m) or day == max(m)


def variants(pick_rows):
    V = [("baseline", "live 3 legs, <=70c, every weekday", None, LIVE3)]
    for k in range(1, 6):
        for sub in itertools.combinations(LEGS5, k):
            if tuple(sub) == LIVE3:
                continue
            V.append(("legs", "+".join(CODE[x] for x in sub), None, tuple(sub)))
    WD = ("Mon", "Tue", "Wed", "Thu", "Fri")
    for d in range(5):
        V.append(("weekday", f"skip {WD[d]}", (lambda d: lambda r, c: r["day"].weekday() != d)(d), LIVE3))
    for leg in LIVE3:
        for d in range(5):
            V.append(("weekday", f"drop {CODE[leg]} on {WD[d]}", (lambda leg, d: lambda r, c: not (r["leg"] == leg and r["day"].weekday() == d))(leg, d), LIVE3))
    for cap in (0.50, 0.55, 0.60, 0.65):
        V.append(("price", f"ask <= {int(cap * 100)}c", (lambda cap: lambda r, c: (r["first"] or r["price"]) <= cap + 1e-9)(cap), LIVE3))
    for fl in (0.40, 0.45):
        V.append(("price", f"ask >= {int(fl * 100)}c", (lambda fl: lambda r, c: (r["first"] or r["price"]) >= fl - 1e-9)(fl), LIVE3))
    # volatility terciles from the PICK half, per metal
    terc = {}
    for s in ("KXGOLD15M", "KXSILVER15M"):
        v = sorted(x["reg"]["vol24"] for x in pick_rows if KC.LEG[x["leg"]]["series"] == s and x["reg"].get("vol24") is not None)
        terc[s] = (v[len(v) // 3], v[2 * len(v) // 3])

    def vol(r):
        return r["reg"].get("vol24")
    V.append(("vol", "skip top-third volatility", lambda r, c: vol(r) is None or vol(r) <= terc[KC.LEG[r["leg"]]["series"]][1], LIVE3))
    V.append(("vol", "skip bottom-third volatility", lambda r, c: vol(r) is None or vol(r) >= terc[KC.LEG[r["leg"]]["series"]][0], LIVE3))
    for k, nm in (("tr24", "24 h"), ("tr5d", "5-day")):
        V.append(("trend", f"skip {nm} trend WITH our side", (lambda k: lambda r, c: r["reg"].get(k) is None or r["sign"] * r["reg"][k] <= 0)(k), LIVE3))
        V.append(("trend", f"skip {nm} trend AGAINST our side", (lambda k: lambda r, c: r["reg"].get(k) is None or r["sign"] * r["reg"][k] >= 0)(k), LIVE3))
    near = set()
    for h in US_HOL | EARLY:
        for dd in (-1, 1):
            x = h + dt.timedelta(days=dd)
            while x.weekday() >= 5:
                x += dt.timedelta(days=dd)
            near.add(x)
    V.append(("calendar", "skip day before/after US holiday", lambda r, c: r["day"] not in near, LIVE3))
    V.append(("calendar", "skip first/last trading day of month", lambda r, c: not first_month_day(r["day"], c["days"]), LIVE3))
    V.append(("calendar", "skip bond-only holidays", lambda r, c: r["day"] not in BOND_ONLY, LIVE3))

    def cheaper(r, c):
        if r["leg"] not in ("gold_1700_up", "silver_1700_up"):
            return True
        o = c["pair"].get((r["day"], "silver_1700_up" if r["leg"] == "gold_1700_up" else "gold_1700_up"))
        return o is None or r["price"] < o["price"] or (r["price"] == o["price"] and r["leg"] == "gold_1700_up")
    V.append(("pair", "only the cheaper of gold/silver 16:45", cheaper, LIVE3))
    return V


def run_variant(rows, v, ctx):
    fam, name, keep, legs = v
    sel = [r for r in rows if r["leg"] in legs and (keep is None or keep(r, ctx))]
    return apply_cap(sel)


def changed(base, var, span):
    """bets dropped from / added to the baseline in the span: (n dropped, $ dropped, n added, $ added)."""
    kb = {(r["day"], r["leg"]) for r in base if in_(r, span)}
    kv = {(r["day"], r["leg"]) for r in var if in_(r, span)}
    b = {(r["day"], r["leg"]): r for r in base}
    v = {(r["day"], r["leg"]): r for r in var}
    drop, add = kb - kv, kv - kb
    return {"dropped": len(drop), "dropped_net": round(sum(b[k]["pnl"] for k in drop), 2),
            "added": len(add), "added_net": round(sum(v[k]["pnl"] for k in add), 2)}


def main():
    load_tape()
    R = {s: all_rows(s) for s in (2.5, 15.0)}
    days = sorted({r["day"] for r in R[2.5]})
    out = {"pick": [str(x) for x in PICK], "check": [str(x) for x in CHECK], "forward": [str(x) for x in FWD],
           "first": str(days[0]), "last": str(days[-1]), "families": {}, "variants": []}
    pick_rows = [r for r in R[2.5] if in_(r, PICK)]
    V = variants(pick_rows)
    out["n_variants"] = len(V) - 1
    ctx = {s: {"days": days, "pair": {(r["day"], r["leg"]): r for r in R[s]}} for s in R}
    base = {s: run_variant(R[s], V[0], ctx[s]) for s in R}
    res = []
    for v in V:
        rs = {s: run_variant(R[s], v, ctx[s]) for s in R}
        row = {"family": v[0], "name": v[1], "legs": [CODE[x] for x in v[3]]}
        for lab, span in (("pick", PICK), ("check", CHECK), ("fwd", FWD), ("all", (FIRST, LAST))):
            row[lab] = score(rs[2.5], span)
            row[lab + "_15"] = {k: score(rs[15.0], span)[k] for k in ("net", "usd_month", "max_dd", "usd_bet")}
            row[lab + "_chg"] = changed(base[2.5], rs[2.5], span)
        res.append(row)
    out["variants"] = res
    b = res[0]
    for fam in sorted({r["family"] for r in res if r["family"] != "baseline"}):
        cand = [r for r in res if r["family"] == fam]
        best = max(cand, key=lambda r: r["pick"]["net"])
        beats_pick = best["pick"]["net"] > b["pick"]["net"]
        win = False
        why = ""
        if not beats_pick:
            why = "no variant beat the live set in the pick half"
        else:
            c1, c2 = best["pick_chg"], best["check_chg"]
            more = best["check"]["net"] > b["check"]["net"]
            d_ok = all((c["dropped"] == 0 or c["dropped_net"] < 0) and (c["added"] == 0 or c["added_net"] > 0) for c in (c1, c2))
            n_ok = all(c["dropped"] + c["added"] >= 8 for c in (c1, c2))
            win = more and d_ok and n_ok
            why = ("WIN" if win else "fails: " + ", ".join(x for x, ok in (("check-half $ not above the live set", more),
                                                                       ("changed bets not losers/winners in both halves", d_ok),
                                                                       ("under 8 changed bets a half", n_ok)) if not ok))
        out["families"][fam] = {"n": len(cand), "chosen": best["name"], "beats_pick": beats_pick, "win": win, "why": why}
    json.dump(out, open(os.path.join(HERE, "result.json"), "w"), indent=1, default=str)
    write_md(out)
    print(json.dumps(out["families"], indent=1))


def fmt(s, s15=None):
    if not s["bets"]:
        return "0 bets"
    return (f"{s['bets']} ({s['bets_week']}/wk) | {100 * s['win']:.0f}% | ${s['usd_bet']:+.2f} | ${s['usd_month']:+.0f}"
            + (f" (${s15['usd_month']:+.0f})" if s15 else "") + f" | {s['streak']} | -${s['max_dd']:.2f}")


def write_md(out):
    res = out["variants"]
    b = res[0]
    L = ["# K8 conditions study (night-kalshi9, 2026-12-07)", "",
         f"Record {out['first']} - {out['last']}. PICK {out['pick'][0]} - {out['pick'][1]}, CHECK {out['check'][0]} - {out['check'][1]} "
         f"(FORWARD {out['forward'][0]} - {out['forward'][1]} inside it). {out['n_variants']} variants + the live set. $2.50 bets, "
         "+20 s walk, exact fees, 3 a day. Columns: bets (per week) | won | $ a bet | $ a month at $2.50 ($15) | worst losing streak | max drawdown at $2.50.", "",
         "## Family winners (chosen on PICK only)", "", "| Family | variants | chosen on PICK | PICK | CHECK | FORWARD | verdict |", "|---|---|---|---|---|---|---|"]
    L.append(f"| live set | 1 | {b['name']} | {fmt(b['pick'], b['pick_15'])} | {fmt(b['check'], b['check_15'])} | {fmt(b['fwd'], b['fwd_15'])} | baseline |")
    for fam, f in out["families"].items():
        r = next(x for x in res if x["family"] == fam and x["name"] == f["chosen"])
        L.append(f"| {fam} | {f['n']} | {f['chosen']} | {fmt(r['pick'], r['pick_15'])} | {fmt(r['check'], r['check_15'])} | {fmt(r['fwd'], r['fwd_15'])} | {f['why']} |")
    L += ["", "## Per leg on its own (no day cap)", "", "| Leg | PICK | CHECK | FORWARD |", "|---|---|---|---|"]
    for r in res:
        if r["family"] == "legs" and len(r["legs"]) == 1:
            L.append(f"| {r['name']} | {fmt(r['pick'])} | {fmt(r['check'])} | {fmt(r['fwd'])} |")
    L += ["", "## Every variant (PICK net $ / CHECK net $ / FORWARD net $ at $2.50)", "", "| Family | Variant | PICK | CHECK | FORWARD |", "|---|---|---|---|---|"]
    for r in res:
        L.append(f"| {r['family']} | {r['name']} | {r['pick']['net']:+.2f} ({r['pick']['bets']}) | {r['check']['net']:+.2f} ({r['check']['bets']}) | {r['fwd']['net']:+.2f} ({r['fwd']['bets']}) |")
    open(os.path.join(HERE, "RESULT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
