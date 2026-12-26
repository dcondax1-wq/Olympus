"""step 5: ATLAS with its own live rules put back (one position at a time, at most 2 a day)"""
import json, pickle, collections
from step1_rules import *
L = pickle.load(open(os.path.join(CACHE, "L.pkl"), "rb"))
A = sorted([q for q in L if q["bot"] == "atlas" and not ("2026-10-14" <= q["day"] <= "2026-10-25")], key=lambda q: (q["t0"], q["t1"]))
SP = [("2021-25", "2021-10-18", "2025-12-31"), ("2021-24", "2021-10-18", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("2026 Jul1-Oct13", "2026-07-01", "2026-10-13"),
      ("after 10-25", "2026-10-26", "2026-12-22"), ("2026", "2026-01-01", "2026-12-22")]
def usd(q, extra=0): return (q["usd"] - extra * 0.5) * min(40, max(1, int(250 / (q["risk"] * 2))))
def rule(A, one=True, two=True):
    out, busy, c = [], 0, collections.Counter()
    for q in A:
        if one and q["t0"] < busy: continue
        if two and c[q["day"]] >= 2: continue
        out.append(q); busy = max(busy, q["t1"]); c[q["day"]] += 1
    return out
def tab(X, extra=0):
    r = {}
    for nm, a, z in SP:
        v = np.array([usd(q, extra) for q in X if a <= q["day"] <= z]); mo = (dn(z) - dn(a) + 1) / 30.44
        r[nm] = {"n": len(v), "net": round(float(v.sum())), "mo": round(float(v.sum() / mo)), "pf": pf(v), "dd": round(dd(v))}
    return r
out = {}
for nm, X in (("as stored", A), ("one position", rule(A, True, False)), ("one position + 2 a day (live rule)", rule(A))):
    out[nm] = tab(X); print(nm, len(X)); [print("   ", k, v) for k, v in out[nm].items()]
X = rule(A)
gone = [q for q in A if q not in X]; g = np.array([usd(q) for q in gone]); print("trades the live bot could not take:", len(gone), round(g.sum()), pf(g), collections.Counter(q["yr"] for q in gone), {y: round(sum(usd(q) for q in gone if q["yr"] == y)) for y in sorted({q["yr"] for q in gone})})
out["impossible"] = {"n": len(gone), "net": round(float(g.sum())), "by_year": {y: round(sum(usd(q) for q in gone if q["yr"] == y)) for y in sorted({q["yr"] for q in gone})}}
for ex in (1, 2, 4, 6): out[f"+{ex} ticks round trip"] = tab(X, ex); print("extra ticks", ex, {k: (v["mo"], v["pf"]) for k, v in out[f"+{ex} ticks round trip"].items()})
print("members"); out["members"] = {}
for mem in sorted({q["mem"] for q in X}):
    out["members"][mem] = tab([q for q in X if q["mem"] == mem]); print("  ", mem, {k: (v["n"], v["mo"], v["pf"]) for k, v in out["members"][mem].items()})
yr = {y: round(sum(usd(q) for q in X if q["yr"] == y)) for y in ("2021", "2022", "2023", "2024", "2025", "2026")}; out["years"] = yr; print(yr)
for a, z, nm in (("2021-10-18", "2025-12-31", "A"), ("2026-10-26", "2026-12-22", "F")):
    v = sorted(usd(q) for q in X if a <= q["day"] <= z); out["drop_" + nm] = [round(sum(v[:len(v) - k])) for k in (0, 1, 3, 5)]; print("drop best 0/1/3/5", nm, out["drop_" + nm])
# range of the honest monthly number, 2021-25 and 2021-24: 5-session blocks
rng = np.random.default_rng(5); D = {int(m.days[k]): 0.0 for k in m.rt}
for q in X: D[dn(q["day"])] = D.get(dn(q["day"]), 0.0) + usd(q)
ks = np.array(sorted(D)); xs = np.array([D[k] for k in ks])
for nm, a, z in SP:
    v = xs[(ks >= dn(a)) & (ks <= dn(z))]; n = len(v); st = rng.integers(0, n, (5000, n // 5 + 1)); ix = ((st[:, :, None] + np.arange(5)).reshape(5000, -1)[:, :n]) % n
    b = v[ix].sum(1) / n * 21; out["range " + nm] = [round(float(np.quantile(b, p))) for p in (.05, .5, .95)] + [round(float((b <= 0).mean()), 3)]; print("$ a month 5% / middle / 95%, chance <= 0:", nm, out["range " + nm])
pickle.dump(X, open(os.path.join(CACHE, "X.pkl"), "wb"))
json.dump(out, open("step5.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
