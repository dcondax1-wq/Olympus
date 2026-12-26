"""Deep Field: the experiment, in Python. The browser runs the same maths in tools/web_public/deepfield/core/exp.js.
data/golden_exp_browser.json pins both: `python -m deepfield.exp_ref golden` writes it, tests/test_a_analyst.py and .mjs check it.

A table is {cols: [ids], rows: [[...]]}, date ("YYYY-MM-DD") first, one row a session, null = not known.
Spec   {id, q, where: [{f, op, v}], outcome: {f, stat: mean|median|prob, op?, v?}, by?, from?, to?}
Result {n, base: {n, val}, val, diff, ci, p, pShift, years, groups?, pBy?, verdict}
  base     every session in the range where the outcome and every condition are known (the chosen ones included)
  val      the outcome on the chosen sessions; diff = val - base.val
  ci       95% of 2,000 bootstrap draws of val (seed 7)
  p        2,000 shuffles: how often a random pick of n sessions lies at least this far from base
  pShift   the chosen pattern slid along the calendar by every possible number of sessions: keeps streaks together, so a
           calm or wild month cannot pass for a finding. The verdict uses the worse of p and pShift.
  verdict  too few (under 30 on either side) | holds up (worse p < 0.01 and the same direction in 2 of 3 years, 3+ years)
           | weak (worse p < 0.05) | no edge | describe (nothing was compared)
Condition on a value the outcome already contains = look-ahead: see leaks()."""
import json, sys
import numpy as np

SEED, DRAWS, MIN_N, C = 7, 2000, 30, 0x6D2B79F5
DERIVED = ("_year", "_month", "_dow")


def rnd(seed, first, count):
    """mulberry32 outputs number first..first+count-1 of a seed, in [0,1): the same stream the browser draws one by one."""
    i = np.arange(first + 1, first + count + 1, dtype=np.uint64)
    a = ((np.uint64(seed) + i * np.uint64(C)) & np.uint64(0xFFFFFFFF)).astype(np.uint32)
    with np.errstate(over="ignore"):
        t = (a ^ (a >> np.uint32(15))) * (a | np.uint32(1))
        t = (t + (t ^ (t >> np.uint32(7))) * (t | np.uint32(61))) ^ t
    return (t ^ (t >> np.uint32(14))).astype(np.float64) / 4294967296.0


def num(v):
    if v is True: return 1.0
    if v is False: return 0.0
    return v


def getter(table, f):
    if f in DERIVED:
        import datetime as dt
        if f == "_year": return lambda r: int(r[0][:4])
        if f == "_month": return lambda r: int(r[0][5:7])
        return lambda r: dt.date.fromisoformat(r[0]).isoweekday()
    if f not in table["cols"]: raise ValueError("unknown feature " + f)
    i = table["cols"].index(f)
    return lambda r: num(r[i])


def holds(x, op, v):
    if op == "in": return x in [num(k) for k in v]
    v = num(v)
    if op == "==": return x == v
    if isinstance(x, str) or isinstance(v, str): return False
    return {">": x > v, "<": x < v, ">=": x >= v, "<=": x <= v}[op]


def stat_of(a, stat, axis=None):
    return np.median(a, axis=axis) if stat == "median" else np.mean(a, axis=axis)


def r6(x):
    return None if x is None else float(np.floor(float(x) * 1e6 + 0.5) / 1e6)


def boot(x, stat, draws, seed):
    n = len(x)
    out = np.empty(draws)
    step = max(1, 2_000_000 // n)
    for d in range(0, draws, step):
        k = min(step, draws - d)
        out[d:d + k] = stat_of(x[(rnd(seed, d * n, k * n) * n).astype(np.int64)].reshape(k, n), stat, 1)
    out.sort()
    return [r6(out[int(draws * 0.025)]), r6(out[int(draws * 0.975) - 1])]


def picks(N, n, draws, seed):
    """draws random orders of 0..N-1, the first n placed (partial Fisher-Yates)."""
    a = np.tile(np.arange(N), (draws, 1))
    u = rnd(seed, 0, draws * n).reshape(draws, n)
    rows = np.arange(draws)
    for i in range(n):
        j = i + (u[:, i] * (N - i)).astype(np.int64)
        t = a[rows, j].copy(); a[rows, j] = a[:, i]; a[:, i] = t
    return a


def groups_of(vals):
    """[(label, test)]: a value each, or five equal groups when there are more than 12 different numbers."""
    u = sorted(set(vals), key=lambda k: (isinstance(k, str), k))
    if len(u) <= 12 or any(isinstance(k, str) for k in u):
        idx = {k: i for i, k in enumerate(u)}
        return [{"v": k} for k in u], [idx[v] for v in vals]
    s = sorted(vals); n = len(s)
    e = [s[n * k // 5] for k in range(1, 5)]
    lab = [{"v": k, "lo": s[0] if k == 0 else e[k - 1], "hi": s[-1] if k == 4 else e[k]} for k in range(5)]
    return lab, [sum(v >= c for c in e) for v in vals]


def spread(x, g, k, stat, base):
    return sum((g == i).sum() * (stat_of(x[g == i], stat) - base) ** 2 for i in range(k) if (g == i).any())


def run(table, spec, draws=DRAWS):
    o = spec["outcome"]; stat = o["stat"]; W = spec.get("where") or []
    go = getter(table, o["f"]); gw = [(getter(table, w["f"]), w) for w in W]
    gb = getter(table, spec["by"]) if spec.get("by") else None
    lo, hi = spec.get("from") or "", spec.get("to") or "9999"
    X, S, D, B = [], [], [], []
    for r in table["rows"]:
        if r[0] < lo or r[0] > hi: continue
        y = go(r); c = [g(r) for g, _ in gw]; b = gb(r) if gb else 0
        if y is None or b is None or any(k is None for k in c): continue
        if stat != "prob" and isinstance(y, str): raise ValueError("outcome is not a number")
        X.append((1.0 if holds(y, o["op"], o["v"]) else 0.0) if stat == "prob" else float(y))
        S.append(all(holds(k, w["op"], w["v"]) for k, (_, w) in zip(c, gw))); D.append(r[0]); B.append(b)
    x, s = np.array(X, float), np.array(S, bool)
    N, n = len(x), int(s.sum())
    out = {"id": spec.get("id"), "n": n, "base": {"n": N, "val": r6(stat_of(x, stat)) if N else None}, "val": None, "diff": None,
           "ci": None, "p": None, "pShift": None, "years": [], "verdict": "too few"}
    if not n: return out
    base, sel = stat_of(x, stat), x[s]
    val = stat_of(sel, stat); diff = val - base; eps = 1e-9 * max(1.0, abs(base))
    out.update(val=r6(val), diff=r6(diff), ci=boot(sel, stat, draws, SEED))
    ys = np.array([d[:4] for d in D])
    same = tot = 0
    for y in sorted(set(ys)):
        m = (ys == y) & s
        if not m.any(): continue
        v, b0 = stat_of(x[m], stat), stat_of(x[ys == y], stat)
        out["years"].append({"y": int(y), "n": int(m.sum()), "val": r6(v), "base": r6(b0)})
        if m.sum() >= 5 and m.sum() < (ys == y).sum():
            tot += 1; same += (v - b0) * diff > 0
    if n < N:
        if n * N * 1.0 > 0:
            hit = 0
            idx = picks(N, n, draws, SEED + 1)[:, :n]
            hit = int((np.abs(stat_of(x[idx], stat, 1) - base) >= abs(diff) - eps).sum())
            out["p"] = r6((hit + 1) / (draws + 1))
        at = np.flatnonzero(s)
        h = sum(abs(stat_of(x[(at + k) % N], stat) - base) >= abs(diff) - eps for k in range(1, N))
        out["pShift"] = r6((int(h) + 1) / N)
    gsame = gtot = 0
    if gb:
        xb = x[s]; yb = ys[s]
        lab, g = groups_of([b for b, k in zip(B, S) if k]); g = np.array(g); K = len(lab)
        for i, l in enumerate(lab):
            a = xb[g == i]
            l["n"] = int(len(a)); l["val"] = r6(stat_of(a, stat)) if len(a) else None
            l["ci"] = boot(a, stat, draws, SEED) if len(a) else None
        out["groups"] = lab
        obs = spread(xb, g, K, stat, val)
        order = picks(n, n, draws, SEED + 2)
        hit = sum(spread(xb[order[d]], g, K, stat, val) >= obs * (1 - 1e-9) for d in range(draws))
        out["pBy"] = r6((int(hit) + 1) / (draws + 1))
        full = [i for i in range(K) if lab[i]["n"] >= 10]
        if len(full) > 1:
            top = max(full, key=lambda i: (lab[i]["val"], -i)); low = min(full, key=lambda i: (lab[i]["val"], i))
            for y in sorted(set(yb)):
                a, b0 = xb[(yb == y) & (g == top)], xb[(yb == y) & (g == low)]
                if len(a) >= 3 and len(b0) >= 3: gtot += 1; gsame += stat_of(a, stat) > stat_of(b0, stat)
    out["verdict"] = verdict(out, bool(W), n, N, same, tot, gsame, gtot)
    return out


def verdict(r, cond, n, N, same, tot, gsame, gtot):
    if n < MIN_N: return "too few"
    if cond and n == N: return "describe"
    if cond:
        if N - n < MIN_N: return "too few"
        p = max(r["p"], r["pShift"])
    elif r.get("pBy") is not None:
        if sum(g["n"] >= 10 for g in r["groups"]) < 2: return "too few"
        p, same, tot = r["pBy"], gsame, gtot
    else: return "describe"
    if p < 0.01 and tot >= 3 and same * 3 >= tot * 2: return "holds up"
    return "weak" if p < 0.05 else "no edge"


GOLD = "tools/web_public/deepfield/data/golden_exp_browser.json"


def golden():
    """A made-up table (clearly not market data), so the pin never moves when the real table grows."""
    import datetime as dt
    u = rnd(99, 0, 6 * 420).reshape(420, 6); rows = []; d = dt.date(2023, 1, 2)
    for i in range(420):
        while d.weekday() > 4: d += dt.timedelta(1)
        a, b = round(u[i, 0] * 200 - 100, 2), round(u[i, 1] * 300 + 50, 2)
        rows.append([d.isoformat(), a, b, bool(u[i, 2] > 0.5), ["calm", "mixed", "wild"][int(u[i, 3] * 3)],
                     None if u[i, 4] < 0.05 else round((u[i, 5] - 0.5) * 400 + 0.6 * a, 2)])
        d += dt.timedelta(3)
    t = {"cols": ["date", "gap", "range", "up", "mood", "move"], "rows": rows}
    S = [dict(where=[dict(f="gap", op=">", v=20)], outcome=dict(f="move", stat="mean")),
         dict(where=[dict(f="up", op="==", v=True)], outcome=dict(f="move", stat="median")),
         dict(where=[dict(f="gap", op="<", v=0), dict(f="mood", op="in", v=["calm", "wild"])], outcome=dict(f="move", stat="prob", op=">", v=0)),
         dict(where=[], outcome=dict(f="range", stat="mean"), by="mood"),
         dict(where=[], outcome=dict(f="move", stat="mean"), by="gap"),
         dict(where=[], outcome=dict(f="range", stat="median")),
         dict(where=[dict(f="gap", op=">", v=95)], outcome=dict(f="move", stat="mean")),
         dict(where=[dict(f="mood", op="==", v="calm")], outcome=dict(f="up", stat="prob", op="==", v=True), by="_dow"),
         dict(where=[dict(f="range", op=">=", v=200)], outcome=dict(f="move", stat="median"), **{"from": "2024-01-01", "to": "2025-06-30"}),
         dict(where=[dict(f="_month", op="in", v=[1, 2, 3])], outcome=dict(f="range", stat="mean"), by="_year"),
         dict(where=[dict(f="gap", op=">", v=500)], outcome=dict(f="move", stat="mean"))]
    for i, s in enumerate(S): s["id"] = "g%d" % i; s["q"] = "golden %d" % i
    json.dump({"note": "Made-up numbers that pin the maths of exp.js to deepfield/exp_ref.py. Not market data.", "table": t,
               "cases": [{"spec": s, "result": run(t, s)} for s in S]}, open(GOLD, "w"), separators=(",", ":"))


if __name__ == "__main__":
    if sys.argv[1:] == ["golden"]: golden(); print("wrote", GOLD)
    else:
        t = json.load(open("tools/web_public/deepfield/data/sessions.json"))
        print(json.dumps(run(t, json.loads(sys.argv[1])), indent=1))
