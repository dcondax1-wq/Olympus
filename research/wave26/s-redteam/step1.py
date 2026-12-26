"""step 1: data checks, rebuild of the trade rules, attacks 1-7"""
import json, sys, numpy as np
from rt import *
from step1_rules import *
out = {}
# ---- data
def data(m):
    r = {"bars": len(m.T), "dup": int((np.diff(m.T) <= 0).sum()), "in_break": int(((m.M >= 1020) & (m.M < 1080)).sum()),
         "bad_ohlc": int(((m.H < np.fmax(m.O, m.C)) | (m.L > np.fmin(m.O, m.C))).sum())}
    # the 09:30 volume jump, every month
    mon = np.array([ds(d)[:7] for d in m.D]); v = {}
    for x in np.unique(mon):
        q = mon == x
        med = {t: np.median(m.V[q & (m.M == t)]) for t in (510, 560, 565, 570, 575, 630) if (q & (m.M == t)).any()}
        v[x] = round(float(med[570] / med[565]), 1)
    r["open_jump_min"] = min(v.items(), key=lambda z: z[1]); r["open_jump_max"] = max(v.items(), key=lambda z: z[1])
    # weeks where US and EU clocks differ: same jump?
    q = np.array([(ds(d)[5:7] == "03" and 9 <= int(ds(d)[8:]) <= 28) or (ds(d)[5:7] == "11" and int(ds(d)[8:]) <= 7) for d in m.D])
    r["open_jump_clock_change_weeks"] = round(float(np.median(m.V[q & (m.M == 570)]) / np.median(m.V[q & (m.M == 565)])), 1)
    st = []
    for t in m.roll_t:
        i = int(np.searchsorted(m.T, t))
        if 0 < i < len(m.T):
            gaps = np.abs(m.O[m.a[1:]] - m.C[m.a[1:] - 1])
            near = np.median(gaps[(m.a[1:] > i - 27600) & (m.a[1:] < i + 27600)])
            st.append((ds(m.D[i]), round(float(m.O[i] - m.C[i - 1]), 2), round(float(near), 2)))
    r["switch_steps"] = st
    ks = [int(k) for k in m.rt]; short = [ds(m.days[k]) for k in ks if len(m.idx(k, 570, 960)) < 78]
    r["cash_days"] = len(ks); r["short_cash_days"] = short
    return r
out["data"] = {"NQ": data(m), "ES": data(es)}
for s in ("NQ", "ES"): print(s, {k: v for k, v in out["data"][s].items() if k != "short_cash_days"}, len(out["data"][s]["short_cash_days"]))
# ---- rules
CLAIM = {"C1_IBX": (367, 13263, 6308), "C2_IB1214": (None, 4803, 2413), "C3_ODflat": (None, 7525, 795), "C4_OD": (317, 11406, 754),
         "C5_PO3": (None, 11179, 5303), "C7_O5": (None, None, None), "C8_ACDA": (None, 22669, 2825), "ACDC": (None, 3937, 2765)}
rng = np.random.default_rng(1226)
T = {}
for nm, fn in R.items():
    sg = signals(m, fn); tr = run(m, sg); T[nm] = tr
    r = {"claim": CLAIM[nm], "main": table(tr), "one_micro": table(tr, "usd1")}
    r["late_one_bar"] = table(run(m, sg, delay=1))
    for sl in (2, 3): r[f"slip{sl}"] = table(run(m, sg, slip=sl))
    r["drop_A"] = [drop(tr, n, "2021-10-18", "2025-12-31") for n in (1, 3, 5)]
    r["drop_2026"] = [drop(tr, n, "2026-01-01", "2026-12-17") for n in (1, 3, 5)]
    rd = [int(m.D[min(len(m.T) - 1, int(np.searchsorted(m.T, t)))]) for t in m.roll_t]
    r["no_rolls"] = table([t for t in tr if min(abs(t["d"] - x) for x in rd) > 4])
    # random side, same entries
    up = {1: run(m, sg, side=1), -1: run(m, sg, side=-1)}
    U = np.array([[a["usd"], b["usd"]] for a, b in zip(up[1], up[-1])]); dd_ = np.array([t["d"] for t in up[1]])
    for per, a, z in (("A", "2021-10-18", "2025-12-31"), ("ALL", "2021-10-18", "2026-12-17")):
        q = (dd_ >= dn(a)) & (dd_ <= dn(z)); u = U[q]
        p = rng.integers(0, 2, (4000, len(u))); tot = np.where(p == 0, u[:, 0], u[:, 1]).sum(1)
        r["p_side_" + per] = round(float((1 + (tot >= r["main"][per]["net"]).sum()) / 4001), 4)
        r["always_long_" + per] = round(float(u[:, 0].sum()))
    et = signals(es, fn); r["ES"] = table(run(es, et))
    r["year"] = {y: round(sum(t["usd"] for t in tr if ds(t["d"])[:4] == y)) for y in ("2021", "2022", "2023", "2024", "2025", "2026")}
    out[nm] = r
    print(nm, "claim", CLAIM[nm]); [print("   ", k, v) for k, v in r.items() if k not in ("claim", "one_micro")]
json.dump(out, open("step1.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else o)
import pickle; pickle.dump(T, open(os.path.join(CACHE, "T.pkl"), "wb"))
