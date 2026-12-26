"""step 2: Power of Three taken apart, look-ahead by scrambling the future, best-of-many test, same trade counted twice, the book"""
import gzip, io, json, pickle
from rt import *
import step1_rules as S
m, es = S.m, S.es
rng = np.random.default_rng(26)
out = {}
# ---------------------------------------------------------------- Power of Three
sg = signals(m, po3); tr = run(m, sg)
def size(tr, cap=None, whole=True, pv=2.0):
    o = []
    for t in tr:
        if cap and t["risk"] > cap: continue
        q = 250 / (t["risk"] * pv); q = min(40, max(1, int(q)) if whole else q)
        o.append({**t, "usd": t["usd1"] * q})
    return o
P = {}
for nm, cap, wh in (("as written: cap 125, part micros", 125, False), ("cap 125, whole micros", 125, True), ("no cap, whole micros", None, True),
                    ("no cap, part micros", None, False), ("cap 75", 75, False), ("cap 100", 100, False), ("cap 150", 150, False), ("cap 200", 200, False), ("cap 125, 1 micro each", 125, "1")):
    x = size(tr, cap, wh is True)
    if wh == "1": x = [{**t, "usd": t["usd1"]} for t in x]
    P[nm] = table(x)
    print(nm, {k: (v["n"], v["net"], v["pf"]) for k, v in P[nm].items()})
only = [t for t in size(tr, None, False) if t["risk"] > 125]
P["only the trades the cap throws away (part micros)"] = table(only); print("thrown away", {k: (v["n"], v["net"], v["pf"]) for k, v in table(only).items()})
base = size(tr, 125, False)
a = {t["e"]: t for t in run(m, sg, side=1)}; b = {t["e"]: t for t in run(m, sg, side=-1)}
u = np.array([[a[t["e"]]["usd1"], b[t["e"]]["usd1"]] for t in base]) * np.array([[t["usd"] / t["usd1"]] for t in base])
d = np.array([t["d"] for t in base]); act = np.array([t["usd"] for t in base])
for per, z in (("A", "2025-12-31"), ("ALL", "2026-12-17")):
    q = d <= dn(z); tot = np.where(rng.integers(0, 2, (10000, q.sum())) == 0, u[q, 0], u[q, 1]).sum(1)
    P["p_side_" + per] = round(float((1 + (tot >= act[q].sum()).sum()) / 10001), 4); print("p side", per, P["p_side_" + per])
P["late_one_bar"] = table(size(run(m, sg, delay=1), 125, False)); print("late", {k: (v["n"], v["net"]) for k, v in P["late_one_bar"].items()})
P["drop_A"] = [drop(base, n, "2021-10-18", "2025-12-31") for n in (1, 3, 5)]; P["drop_2026"] = [drop(base, n, "2026-01-01", "2026-12-17") for n in (1, 3, 5)]
P["slip2"] = table(size(run(m, sg, slip=2), 125, False)); P["ES"] = table(size(run(es, signals(es, po3)), 50, False, 5.0))
print("drop", P["drop_A"], P["drop_2026"], "slip2", P["slip2"]["A"], P["slip2"]["2026"], "ES", P["ES"]["ALL"], P["ES"]["2026"])
out["C5"] = P
# ---------------------------------------------------------------- look-ahead: everything after the decision bar replaced by noise
bad, tested = {}, {}
for nm, fn in S.R.items():
    s = [x for x in signals(m, fn)]
    pick = [s[i] for i in rng.choice(len(s), 12, replace=False)]
    for x in pick:
        arr = m.raw.copy(); i = x[1]
        nz = arr[i + 1:, 1:5]; lev = arr[i, 4]
        c = lev + np.cumsum(rng.normal(0, 25, len(nz))); arr[i + 1:, 1] = c; arr[i + 1:, 4] = c + rng.normal(0, 10, len(nz))
        arr[i + 1:, 2] = np.maximum(arr[i + 1:, 1], arr[i + 1:, 4]) + 5; arr[i + 1:, 3] = np.minimum(arr[i + 1:, 1], arr[i + 1:, 4]) - 5
        keep = arr[max(0, m.a[max(0, x[0] - 45)]):m.z[min(len(m.a) - 1, x[0] + 1)]]
        mm = Mkt("NQ", arr=keep); k = int(np.flatnonzero(mm.days == m.days[x[0]])[0])
        got = [y for y in fn(mm, k)]
        off = m.a[max(0, x[0] - 45)]
        ok = any(y[1] + off == i and y[2] == x[2] and abs(y[3] - x[3]) < 1e-9 for y in got)
        tested[nm] = tested.get(nm, 0) + 1; bad[nm] = bad.get(nm, 0) + (not ok)
out["lookahead"] = {"tested": tested, "changed": bad}; print("look-ahead", tested, bad)
# ---------------------------------------------------------------- same trade counted twice
T = {k: run(m, signals(m, f)) for k, f in S.R.items()}
def same(x, y):
    X = {t["d"]: t for t in x}; n = 0
    for t in y:
        o = X.get(t["d"])
        n += o is not None and o["s"] == t["s"] and abs(int(m.T[o["e"]]) - int(m.T[t["e"]])) <= 3600
    return n
nm = list(T); out["same_trade"] = {a: {b: f"{same(T[a], T[b])}/{len(T[b])}" for b in nm if b != a} for a in nm}
for a_ in nm: print(a_, out["same_trade"][a_])
for a_ in nm:                                                        # daily correlation of $
    pass
days = sorted({t["d"] for k in T for t in T[k]}); ix = {d: i for i, d in enumerate(days)}
D = np.zeros((len(nm), len(m.rt))); rix = {int(m.days[k]): i for i, k in enumerate(m.rt)}
for i, k in enumerate(nm):
    for t in T[k]: D[i, rix[t["d"]]] += t["usd"]
out["corr"] = {"names": nm, "m": np.round(np.corrcoef(D), 2).tolist()}; print(np.round(np.corrcoef(D), 2))
# ---------------------------------------------------------------- best of many (playbook trades, 9 setups x contexts)
pb = os.path.join(ROOT, "research", "discretion", "d-playbook", "trades.csv.gz")
rows = list(csv.DictReader(io.TextIOWrapper(gzip.open(pb), encoding="utf-8")))
out["_pbcols"] = list(rows[0]); print(out["_pbcols"]); print(rows[0])
json.dump(out, open("step2.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
