"""Checks: parity with the old lanes' stored trades, look-ahead (future bars scrambled), clash count, clock, a few trades by hand. python -X utf8 check.py"""
import pickle, random
import pandas as pd
from engine import *

m = Mkt(); R = pickle.load(open(os.path.join(HERE, "cache.pkl"), "rb"))
F = os.path.join(ROOT, "research", "foundry")
out = {}
print("== parity (entry time + side the same; exit bar and result at 1 tick a fill)")
for r, f in {"O5": "s-overnight/trades_O5_NQ.csv", "LON": "s-overnight/trades_O1_NQ.csv", "GAPF": "s-overnight/trades_O3_NQ.csv", "IBX": "s-ibext/trades_main.csv",
             "LUN": "s-tod/trades_T7_NQ.csv", "PM14": "s-tod/trades_T2_NQ.csv", "NIGHT": "calendar/trades_C4_NQ.csv"}.items():
    d = pd.read_csv(os.path.join(F, f))
    A = {(int(x.entry_t), int(x.side)): x for x in d.itertuples()}
    B = {(int(m.T[t["e"]]), t["s"]): t for t in R[r]}
    c = set(A) & set(B)
    dif = [abs((A[k].exit - A[k].entry) * k[1] - ((B[k]["px"] - B[k]["ref"]) * k[1] - (0.25 if B[k]["why"] == "TARGET" else 0.5))) for k in c]
    onlyA = [k for k in A if k not in B]
    half = sum(1 for k in onlyA if not m.full[np.searchsorted(m.day, m.D[m.tix[k[0]]])])
    print(f"{r:6s} lane {len(A)} ours {len(B)} same {len(c)}; lane-only {len(onlyA)} (half days {half}); points differ > 0.5 on {sum(x > 0.5 for x in dif)}")
    out[r] = dict(lane=len(A), ours=len(B), same=len(c), differ=int(sum(x > 0.5 for x in dif)))

print("== look-ahead: every bar after the decision replaced by junk; the signal must not move")
rnd = random.Random(1); rng = np.random.default_rng(1); bad = 0; n = 0
O, H, L, C = (x.copy() for x in (m.O, m.H, m.L, m.C)); keep = (m.rc.copy(), m.rh.copy(), m.rl.copy())
for r in RULES:
    for t in rnd.sample(R[r], 60):
        e, k = t["e"], t["k"]
        z = min(len(m.T), e + 600)
        for arr, src in ((m.O, O), (m.H, H), (m.L, L), (m.C, C)):
            arr[e:z] = src[e:z] + rng.normal(0, 300, z - e)
        m.O[e] = O[e]                                               # the entry price itself is known when we act
        for a in (m.rc, m.rh, m.rl):
            a[k] = np.nan                                           # today's close / high / low are not known yet
        same = [s for s in RULES[r](m, k) if s[0] == e and s[1] == t["s"] and abs(s[2] - t["st"]) < 1e-9]
        bad += not same; n += 1
        m.O[e:z], m.H[e:z], m.L[e:z], m.C[e:z] = O[e:z], H[e:z], L[e:z], C[e:z]
        m.rc[k], m.rh[k], m.rl[k] = keep[0][k], keep[1][k], keep[2][k]
print(f"{n} signals checked, {bad} moved")
out["lookahead"] = dict(checked=n, moved=bad)

print("== clashes: pairs of trades open at the same bar on opposite sides")
ids = ["O5", "IBX", "OD", "NOISE", "NIGHT", "ACDA"]
for i, a in enumerate(ids):
    for b in ids[i + 1:]:
        by = {}
        for t in R[b]: by.setdefault(t["d"], []).append(t)
        same = opp = 0
        for t in R[a]:
            for u in by.get(t["d"], []):
                if t["e"] < u["x"] and u["e"] < t["x"]:
                    same += t["s"] == u["s"]; opp += t["s"] != u["s"]
        print(f"   {a}-{b}: same side together {same}, opposite {opp}")
print("== clock: mean volume 09:25 bar vs 09:30 bar, summer / winter")
for nm, q in (("Jul", "07"), ("Jan", "01")):
    ks = [k for k in np.flatnonzero(m.full) if ds(m.day[k])[5:7] == q]
    print("  ", nm, round(np.mean([m.V[m.f[k] - 1] for k in ks])), round(np.mean([m.V[m.f[k]] for k in ks])))
print("== by hand")
for r in ("O5", "IBX", "OD"):
    t = R[r][len(R[r]) // 2]
    f = lambda i: pd.to_datetime(m.T[i], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M")
    print(r, f(t["e"]), "side", t["s"], "in", t["ref"], "stop", t["st"], "target", t["tg"], "->", f(t["x"]), t["why"], t["px"], "$", round(cost(m, t), 2))
json.dump(out, open(os.path.join(HERE, "check.json"), "w"), indent=1)
