"""AEGIS lane `regime`, round 2 (PREREG2.md, committed before this ran). PAPER RESEARCH ONLY; writes results2.json here.

    python -X utf8 research/aegis/regime/run_round2.py [--no25k]

1. News-day rules A (no entries on a CPI / NFP / FOMC date) and B (no entries in [release - 30, release + 30) min) for each
   ATLAS member (EMA, MD, SR), ATLAS combined and LIT; 2. ATLAS rule C (no entries 09:30-09:35 ET), per member;
3. R01 on 5m-only LIT (descriptive). ATLAS = the identity-checked live copies of research/dol-targets-2026-12-01/atlas_run.py
at $500 a trade; LIT = round 1's machinery (run_regime.py).
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import json
import os
import pickle
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import run_regime as RG  # noqa: E402  (round 1: LIT market, lit_run, R01, Mode A, stats)
import atlas_run as AR  # noqa: E402

import numpy as np  # noqa: E402

from tools import runlib as rl  # noqa: E402

NY = ZoneInfo("America/New_York")
LR, F, E = RG.LR, RG.F, RG.E
LIVE = RG.LIVE
H2_END = "2026-12-31"
AR.SPANS.clear()
AR.SPANS.update({"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", H2_END), "2021-25": ("2021-11-01", "2025-12-31")})
SPN = ("H1", "H2", "2021-25")
YEARS = ("2021", "2022", "2023", "2024", "2025", "2026")


# ================================================================================================ calendar
def calendar():
    """{date: [release minute ET]} from data/news/events.csv: CPI, Non-Farm Payrolls (08:30), FOMC rate decision (14:00).
    Listed rows only, nothing derived."""
    ev, kinds = collections.defaultdict(set), collections.defaultdict(set)
    for r in csv.DictReader(open(os.path.join(REPO, "data", "news", "events.csv"), encoding="utf-8")):
        e = r["event"]
        k = "CPI" if e.startswith("CPI") else "NFP" if e.startswith("Non-Farm Payrolls") else \
            "FOMC" if e.startswith("FOMC rate decision") else None
        if not k:
            continue
        h, m = map(int, r["time_et"].split(":"))
        ev[r["date"]].add(h * 60 + m)
        kinds[r["date"]].add(k)
    cov = collections.Counter()
    for d, ks in kinds.items():
        for k in ks:
            cov[(d[:4], k)] += 1
    return {d: sorted(v) for d, v in ev.items()}, kinds, {f"{y} {k}": n for (y, k), n in sorted(cov.items())}


EV, KINDS, COVER = calendar()


def et(ts):
    x = dt.datetime.fromtimestamp(int(ts), NY)
    return x.date().isoformat(), x.hour * 60 + x.minute + x.second / 60.0


def rule_A(t):
    d, _ = et(t["entry_t"])
    return str(t["day"]) in EV or d in EV


def rule_B(t):
    d, mod = et(t["entry_t"])
    return any(r - 30 <= mod < r + 30 for r in EV.get(d, ()))


def rule_C(t):
    _, mod = et(t["entry_t"])
    return 570 <= mod < 575


RULES = {"A": rule_A, "B": rule_B, "C": rule_C}


# ================================================================================================ ATLAS money
def q500(t):
    q = int(AR.USD / (t["risk"] * AR.PV))
    return max(1, min(40, q)) if t["src"] == "EMA" else max(0, min(40, q))


def low500(t, pnl):
    q = q500(t)
    return min(0.0, pnl, AR.PV * q * (float(t["worst"]) - AR.ENTRY_X) - q * AR.COMM)


def atlas_stats(T, sess):
    m = AR.money(T, sess)
    st = AR.money(T, sess, stress=True)
    out = {}
    for sp in SPN:
        a, b = AR.SPANS[sp]
        S = [x for x in sess if a <= x <= b]
        tr = []
        for t in T:
            if a <= t["day"] <= b:
                u = AR.usd500(t)
                if u is not None:
                    tr.append({"day": t["day"], "pnl": u, "low": low500(t, u)})
        ev = rl.eval_speed(rl.days_of(tr, S))
        out[sp] = {"n": m[sp]["trades"], "tpw": m[sp]["tpw"], "win": m[sp]["win"], "pf": m[sp]["pf"], "net": m[sp]["net"],
                   "per_month": m[sp]["per_month"], "dd": m[sp]["max_dd"], "stress_net": st[sp]["net"],
                   "p10": ev["p10"], "f10": ev["f10"], "pass_med": ev["pass_med"]}
    return out


def removed_by_year(gone):
    out = {}
    for y in YEARS:
        g = [(t, AR.usd500(t)) for t in gone if t["day"][:4] == y]
        g = [(t, u) for t, u in g if u is not None]
        if g:
            out[y] = {"n": len(g), "win": sum(1 for _, u in g if u > 0), "usd": round(sum(u for _, u in g))}
    return out


def removed_spans(gone):
    out = {}
    for sp in SPN:
        a, b = AR.SPANS[sp]
        g = [AR.usd500(t) for t in gone if a <= t["day"] <= b]
        g = [u for u in g if u is not None]
        out[sp] = {"n": len(g), "win": sum(1 for u in g if u > 0), "usd": round(sum(g))}
    return out


def gates_atlas(s, s0, combined):
    g = {"1_net_up_H1_H2": all(s[sp]["net"] > s0[sp]["net"] and s[sp]["stress_net"] > s0[sp]["stress_net"] for sp in ("H1", "H2")),
         "2_pf_not_lower": all((s[sp]["pf"] or 0) >= (s0[sp]["pf"] or 0) for sp in ("H1", "H2")),
         "3_2021_25_not_hurt": s["2021-25"]["net"] >= s0["2021-25"]["net"] and s["2021-25"]["dd"] >= 1.10 * s0["2021-25"]["dd"],
         "4_frequency": all(s[sp]["tpw"] >= 2.0 for sp in ("H1", "H2")) if combined else True,
         "5_eval_50k": all(s[sp]["p10"] >= s0[sp]["p10"] - 2.0 and s[sp]["f10"] <= s0[sp]["f10"] + 2.0 for sp in ("H1", "H2"))}
    return g


def per_year(T):
    rows = {}
    for nm, (a, b) in (("2021", ("2021-01-01", "2021-12-31")), ("2022", ("2022-01-01", "2022-12-31")),
                       ("2023", ("2023-01-01", "2023-12-31")), ("2024", ("2024-01-01", "2024-12-31")),
                       ("2025", ("2025-01-01", "2025-12-31")), ("2026 H1", ("2026-01-01", "2026-06-30")),
                       ("2026 H2", ("2026-07-01", H2_END))):
        p = np.array([u for u in (AR.usd500(t) for t in T if a <= t["day"] <= b) if u is not None])
        gl = -p[p < 0].sum() if len(p) else 0.0
        rows[nm] = {"n": int(len(p)), "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
                    "per_trade": round(float(p.mean()), 1) if len(p) else None, "win": round(100.0 * float((p > 0).mean()), 1) if len(p) else None}
    return rows


# ================================================================================================ ATLAS build
def atlas_trades(say):
    from engine import lit
    SE, SM, SR = AR.SE, AR.SM, AR.SR
    d = SE.load()
    E20e = SM.ema(np.asarray(d["c"], float), 20)
    rows = AR.ema_rows()
    bad = 0
    for row in rows:
        a, b = AR.ema_sim(row, d, E20e, None), SE.simulate(row, AR.EMA_X, d)
        bad += abs(a["run_pts"] - (b[0] * float(row["risk"]) + SE.CPTS)) > 1e-6 or a["kind"] != b[2] or a["xi"] != b[1]
    dS = SR.data()
    E20s = SM.ema(np.asarray(dS["c"], float), 20)
    T_live = SR.run_key(AR.SR_KEY)
    for x, r in T_live:
        a = AR.sr_walk(*AR.sr_seg(dS, x, E20s), x["e"], x["stop"], x["risk"], x["e"] + 2.0 * x["risk"], None)
        bad += abs(a[0] - r[0]) > 1e-6 or a[1] != r[1] or a[2] != r[2]
    M = RG.M
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **AR.MD_CFG["gen"])
    E20m = SM.ema(X.c, 20)
    for z in C:
        a, b = AR.md_sim(X, z, None, E20m), SM.sim_x(X, z, AR.MD_CFG["sim"])
        bad += (a is None) != (b is None) or bool(a and (any(abs(a[k] - b[k]) > 1e-9 for k in ("x0", "x1", "e", "ex", "pts"))
                                                    or a["kind"] != b["kind"]))
    say(f"ATLAS identity mismatches (EMA+SR+MD): {bad}")
    assert bad == 0
    AR.INFO = {}
    TV = {"EMA": AR.ema_trades(rows, E20e, "live", []), "MD": AR.md_trades(X, C, "live", E20m, []),
          "SR": AR.sr_trades(T_live, E20s, "live", [])}
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = [str(x) for x in base_s + [x for x in d["days"] if x > base_s[-1] and dt.date.fromisoformat(str(x)).weekday() < 5]]
    return TV, sess, bad


# ================================================================================================ LIT helpers
def lit_rule(fn):
    return lambda t: {"reject": bool(fn(t))}


def lit_unit(fn, U0, L0, S0, chk):
    T0 = RG.T0
    UB = [u for t, u in zip(T0, U0) if not fn(t)]
    LB, SB = RG.stats_full(UB)
    TA, skip, log = RG.mode_a(lit_rule(fn))
    UA = RG.units_of(TA)
    LA, SA = RG.stats_full(UA)
    out = {}
    for md, L, S in (("A", LA, SA), ("B", LB, SB)):
        p, dsum, nch = RG.perm_p(L, L0, chk)
        out[md] = {"stats": S, "changes": RG.removed_added(L, L0), "gates": RG.gates(S, S0), "perm_p": p, "chk_diff_usd": dsum}
    lb = {int(x["entry_t"]): x for x in L0}
    gone = [lb[int(t["entry_t"])] for t in T0 if fn(t)]
    out["removed_by_year"] = {y: {"n": len(g), "win": sum(1 for x in g if x["pnl"] > 0), "usd": round(sum(x["pnl"] for x in g))}
                              for y in YEARS for g in [[x for x in gone if x["day"][:4] == y]] if g}
    out["A"]["iterations"] = log
    return out


def mode_a_P(fn, P, max_iter=25):
    skip, it = set(), 0
    while True:
        T = F.run({**P, "skip_keys": [list(x) for x in sorted(skip)]})
        new = {RG.key(t) for t in T if fn(t)["reject"] is True}
        if not new or it >= max_iter:
            return T
        skip |= new
        it += 1


# ================================================================================================ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no25k", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    res = {"meta": {"run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "calendar_coverage": COVER,
                    "event_dates": len(EV), "spans": AR.SPANS, "data_end": RG.DAYS[-1]}}

    # ---------------- LIT
    U0 = LR.units(None)
    L0, S0 = RG.stats_full(U0)
    chk = [d for d in F.SESS if d >= "2026-07-01" or d <= "2025-12-31"]
    res["lit"] = {"base": S0, "rules": {}}
    ps = {}
    for rn in ("A", "B"):
        o = lit_unit(RULES[rn], U0, L0, S0, chk)
        res["lit"]["rules"][rn] = o
        ps[f"LIT {rn}"] = o["A"]["perm_p"]
        say(f"LIT {rn}: " + json.dumps({md: {sp: (o[md]['stats']['lit'][sp]['n'], o[md]['stats']['lit'][sp]['net']) for sp in RG.SP_ORDER}
                                        for md in ("A", "B")}) + f" p {o['A']['perm_p']} removed/yr {o['removed_by_year']}")

    # ---------------- ATLAS
    TV, sess, bad = atlas_trades(say)
    res["meta"]["atlas_identity_mismatches"] = bad
    res["meta"]["atlas_sessions_last"] = sess[-1]
    chkA = [x for x in sess if x >= "2026-07-01" or "2021-11-01" <= x <= "2025-12-31"]
    units = dict(TV)
    units["ATLAS"] = sum(TV.values(), [])
    res["atlas"] = {"base": {}, "per_year": {}, "rules": {}}
    for nm, T in units.items():
        res["atlas"]["base"][nm] = atlas_stats(T, sess)
        res["atlas"]["per_year"][nm] = per_year(T)
        d0 = AR.daily500(T, chkA)
        res["atlas"]["rules"][nm] = {}
        for rn in ("A", "B", "C"):
            fn = RULES[rn]
            keep = [t for t in T if not fn(t)]
            gone = [t for t in T if fn(t)]
            s = atlas_stats(keep, sess)
            p = round(AR.perm_p(AR.daily500(keep, chkA) - d0), 4)
            ps[f"{nm} {rn}"] = p
            res["atlas"]["rules"][nm][rn] = {"stats": s, "removed": removed_spans(gone), "removed_by_year": removed_by_year(gone),
                                             "gates": gates_atlas(s, res["atlas"]["base"][nm], nm == "ATLAS"), "perm_p": p,
                                             "removed_trades_2026": [{"day": t["day"], "src": t["src"], "entry_et": "%02d:%02d" % divmod(int(et(t["entry_t"])[1]), 60),
                                                                      "usd": round(AR.usd500(t) or 0), "exit": t["exit_kind"]}
                                                                     for t in gone if t["day"] >= "2026-01-01"]}
            say(f"ATLAS {nm} {rn}: " + " | ".join(f"{sp} {s[sp]['n']} tr PF {s[sp]['pf']} ${s[sp]['net']:,} (base ${res['atlas']['base'][nm][sp]['net']:,})"
                                                 for sp in SPN) + f" p {p} removed {removed_spans(gone)}")
    hp = RG.holm(ps)
    res["holm"] = hp
    res["perm_p"] = ps
    say(f"holm {hp}")

    # ---------------- ATLAS 25K combined scorer (secondary)
    if not a.no25k:
        try:
            LU = pickle.load(open(os.path.join(REPO, "research", "night-2026-11-30", "exits-atlas", "cache", "lit_units.pkl"), "rb"))["LIT"]
            books = {"live": {m: AR.units(TV[m], m) for m in TV}}
            for rn in ("A", "B", "C"):
                books[rn] = {m: AR.units([t for t in TV[m] if not RULES[rn](t)], m) for m in TV}
            AR.SPANS["Jan-Jun 2026"], AR.SPANS["Jul-Nov 2026"] = AR.SPANS["H1"], AR.SPANS["H2"]
            res["atlas_25k"] = AR.atlas25(books, sess, LU)
        except Exception as ex:  # secondary only; report, do not fail the run
            res["atlas_25k_error"] = repr(ex)
            say(f"25K scorer failed: {ex!r}")
        finally:
            AR.SPANS.pop("Jan-Jun 2026", None)
            AR.SPANS.pop("Jul-Nov 2026", None)

    # ---------------- R01 on 5m-only LIT (descriptive)
    P5 = {**LIVE, "tf": "5m"}
    T5 = F.run(P5)
    U5 = RG.units_of(T5)
    bad5 = sum(1 for t, u in zip(T5, U5) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    L5, S5 = RG.stats_full(U5)
    f01 = lambda t: RG.r01(t)  # noqa: E731
    U5B = [u for t, u in zip(T5, U5) if f01(t)["reject"] is not True]
    L5B, S5B = RG.stats_full(U5B)
    l5 = {int(x["entry_t"]): x for x in L5}
    T5A = mode_a_P(f01, P5)
    U5A = RG.units_of(T5A)
    L5A, S5A = RG.stats_full(U5A)
    res["r01_5m"] = {"identity_mismatches": bad5, "base_1m": S0, "base_5m": S5, "A": {"stats": S5A, "changes": RG.removed_added(L5A, L5)},
                     "B": {"stats": S5B, "changes": RG.removed_added(L5B, L5)},
                     "removed_by_year": {y: {"n": len(g), "usd": round(sum(x["pnl"] for x in g))}
                                         for y in YEARS for g in [[l5[int(t["entry_t"])] for t in T5 if f01(t)["reject"] is True and t["day"][:4] == y]] if g}}
    say("R01 5m-only: base5 " + json.dumps({sp: (S5["lit"][sp]["n"], S5["lit"][sp]["pf"], S5["lit"][sp]["net"]) for sp in RG.SP_ORDER})
        + " A " + json.dumps({sp: (S5A["lit"][sp]["n"], S5A["lit"][sp]["pf"], S5A["lit"][sp]["net"]) for sp in RG.SP_ORDER})
        + " B " + json.dumps({sp: (S5B["lit"][sp]["n"], S5B["lit"][sp]["pf"], S5B["lit"][sp]["net"]) for sp in RG.SP_ORDER}) + f" id {bad5}")

    res["meta"]["secs"] = round(time.time() - t0)
    with open(os.path.join(HERE, "results2.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    say("-> results2.json")


if __name__ == "__main__":
    main()
