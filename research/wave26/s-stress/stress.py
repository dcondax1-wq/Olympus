"""s-stress: the 20 worst ATLAS weeks on today's five accounts, and 7 brakes. PREREG.md. Paper research only; accounts and sizes come from x-team/run.py.
    python3 -X utf8 research/wave26/s-stress/stress.py      # writes results.json"""
import datetime as dt, importlib.util, json, os, sys, collections
from multiprocessing import Pool
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
s = importlib.util.spec_from_file_location("xteam", os.path.join(ROOT, "research", "quant", "x-team", "run.py"))
X = importlib.util.module_from_spec(s); sys.modules["xteam"] = X; s.loader.exec_module(X)
import numpy as np  # noqa: E402
RULES = ["A", "D1", "S2", "W3", "R2", "T3", "V30", "P2"]
LAST = "2026-12-22"


def data():
    t, sess, medw = X.R.load(True)
    X.SPLITS["ALL"] = ("2021-10-18", LAST)
    days, _, info = X.table("ALL", True)
    ss = X.R.day_table(t, sess, *X.SPLITS["ALL"], medw)[1]
    v = [r.split(",") for r in open(os.path.join(ROOT, "data", "VIX_1d.csv")).read().split()[1:]]
    vd = [r[0][:10] for r in v]; vc = [float(r[4]) for r in v]
    import bisect
    hot = [(lambda j: j >= 0 and vc[j] > 30)(bisect.bisect_left(vd, d) - 1) for d in ss]
    wk = [dt.date.fromisoformat(d).isocalendar()[:2] for d in ss]
    D = [[(raw[0], raw[1], raw[2] - X.SLIP, *raw[3:7], raw[7] - X.SLIP, raw[8]) for raw in d] for d in days]
    return ss, wk, hot, D, info


SS, WK, HOT, D, INFO = data()


class Brake:
    """what a rule knows: closed trades only. on(k) -> is this trade allowed; who(F) -> which accounts"""
    def __init__(self, rule): self.r, self.week, self.off = rule, None, 0; self.run = 0
    def day(self, i, week):
        if week != self.week: self.week, self.wl, self.wr, self.ws, self.wstop = week, 0, 0.0, 0, False
        self.dstop = self.off > 0
        if self.off: self.off -= 1
        if self.r == "V30" and HOT[i]: self.dstop = True
    def ok(self): return not (self.dstop or self.wstop)
    def closed(self, R):
        lose = R < 0
        self.wr += R; self.wl += lose; self.ws = self.ws + 1 if lose else 0; self.run = self.run + 1 if lose else 0
        if self.r == "D1" and lose: self.dstop = True
        if self.r == "S2" and self.ws >= 2: self.wstop = True
        if self.r == "W3" and self.wl >= 3: self.wstop = True
        if self.r == "R2" and self.wr <= -2: self.wstop = True
        if self.r == "P2" and self.run >= 3: self.dstop, self.off, self.run = True, 2, 0


def allowed(rule, idx, weeks=None):
    """day indices in order -> which trades the rule lets through (T3 lets all through, it picks accounts)"""
    b, out = Brake(rule), []
    for k, i in enumerate(idx):
        b.day(i, weeks[k] if weeks else WK[i]); o = []
        for tr in D[i]:
            go = b.ok(); o.append((go, rule == "T3" and b.wl >= 2))
            if go: b.closed(tr[2] / tr[1])
        out.append(o)
    return out


def walk(idx, al, h5=5):
    """five accounts through the days; state after h5 days and at the end"""
    F = [X.Account(m, False) for m in X.NAMES]; b0 = [(x.e or x.f).bal for x in F]; snap = None; died = {}
    last = list(b0)
    def money():
        o = 0.0
        for j, x in enumerate(F):
            c = x.e or x.f
            if c is not None: last[j] = c.bal
            o += x.cash - X.PRICE[x.name] * x.lost
            if x.passed: o += X.R.ES.ACCTS[x.acc]["target"] - b0[j] + (x.f.bal if x.f is not None else 0.0)      # eval passed, then the funded account from $0
            else: o += last[j] - b0[j]
        return o
    for k, i in enumerate(idx):
        for x in F: x.begin(k, 0)
        for tr, (go, top3) in zip(D[i], al[k]):
            if not go: continue
            risk, rr = INFO[tr[8]][:2]
            G = F if not top3 else sorted([x for x in F if not (x.lost or x.done) and (x.e or x.f)], key=lambda x: -((x.e or x.f).bal + (x.e or x.f).dp - (x.e or x.f).floor))[:3]
            for x in G: x.book(tr, x.want(tr, risk, rr))
        for x in F:
            x.end()
            if x.lost and x.name not in died: died[x.name] = k + 1
        if k + 1 == h5: snap = (money(), sum(x.lost for x in F), sum(x.good for x in F))
    return snap or (money(), sum(x.lost for x in F), sum(x.good for x in F)), (money(), sum(x.lost for x in F), sum(x.good for x in F)), died


def weeks():
    W = collections.OrderedDict()
    for i, w in enumerate(WK): W.setdefault(w, []).append(i)
    return W


def replay(rule):
    out = []
    for w, ix in weeks().items():
        a = ix[0]; idx = list(range(a, min(a + 20, len(SS)))); s5, s20, died = walk(idx, allowed(rule, idx), len(ix))
        out.append((SS[a], *s5, *s20, died))
    return rule, out


def boot(a):
    split, rule = a; lo, hi = X.R.SPLITS[split]; pool = [i for i, d in enumerate(SS) if lo <= d <= hi]; rng = np.random.default_rng(X.SEED); r = []
    for _ in range(2000):
        idx = [pool[j] for j in X.R.block_indices(126, len(pool), rng, 5)]
        F = walk(idx, allowed(rule, idx, [k // 5 for k in range(126)]))[1:]; r.append((F[0][0], F[0][1], F[0][2]))
    z = np.array(r, float); return split, rule, [round(float(z[:, 0].mean())), round(float(z[:, 1].mean()), 2), round(float(z[:, 2].mean()), 2)]


def rand(a):
    """placebo: skip the same number of trades, whole day tails at random"""
    rule, seed = a; rng = np.random.default_rng(seed); W = weeks(); n = [sum(1 for o in allowed(rule, ix) for g, t in o if not g or t) for ix in W.values()]
    perm = rng.permutation(len(n)); tot = 0.0; pool = list(W.values()); need = sum(n); sizes = [sum(len(D[i]) for i in ix) for ix in pool]; skip = [0] * len(n)
    for c in sorted([x for x in n if x], reverse=True):          # each week's skips land on a random other week that has room for them, at its end
        q = next((p for p in perm if skip[p] == 0 and sizes[p] >= c), None)
        if q is not None: skip[q] = c; perm = perm[perm != q]
    for j, ix in enumerate(pool):
        m = sizes[j] - skip[j]; al = []; c = 0
        for i in ix:
            o = []
            for _ in D[i]: o.append((c < m or rule == "T3", rule == "T3" and c >= m)); c += 1
            al.append(o)
        tot += walk(ix, al, len(ix))[0][0]
    return rule, tot


if __name__ == "__main__":
    W = weeks(); score = {SS[ix[0]]: sum(tr[2] / tr[1] for i in ix for tr in D[i]) for ix in W.values()}
    worst = sorted(score, key=lambda d: score[d])[:20]; first = list(score)
    with Pool(3) as p:
        rep = dict(p.map(replay, RULES)); base = {r[0]: r for r in rep["A"]}; res = {}
        for ru, rows in rep.items():
            g = lambda f, c: [r[c] for r in rows if f(r[0])]
            bad, ok = (lambda d: d in worst), (lambda d: d not in worst)
            res[ru] = {"worst20": {"usd_week": round(sum(g(bad, 1))), "dead_week": sum(g(bad, 2)), "usd_20d": round(sum(g(bad, 4))), "dead_20d": sum(g(bad, 5))},
                       "normal": {"weeks": len(g(ok, 1)), "usd_week": round(sum(g(ok, 1))), "dead_week": sum(g(ok, 2)), "dead_20d": sum(g(ok, 5)), "usd_20d_avg": round(float(np.mean(g(ok, 4))))},
                       "all_2021_23": round(sum(g(lambda d: d < "2024", 1))), "all_2024_26": round(sum(g(lambda d: d >= "2024", 1))), "all": round(sum(g(lambda d: True, 1))),
                       "all_2026": round(sum(g(lambda d: d >= "2026", 1))), "trades_skipped": sum(1 for ix in W.values() for o in allowed(ru, ix) for x, t in o if not x or t)}
        for sp, ru, v in p.imap(boot, [(sp, ru) for sp in X.R.SPLITS for ru in RULES]): res[ru][f"126 {sp}"] = v
        N = 500; z = collections.defaultdict(list)
        for ru, v in p.imap(rand, [(ru, sd) for ru in RULES[1:] for sd in range(N)], chunksize=25): z[ru].append(v)
        for ru in RULES[1:]: res[ru]["placebo"] = {"mean": round(float(np.mean(z[ru]))), "p": (1 + sum(x >= res[ru]["all"] for x in z[ru])) / (N + 1)}
    wk = [{"week_of": d, "R": round(score[d], 1), "trades": sum(len(D[i]) for i in W[dt.date.fromisoformat(d).isocalendar()[:2]]), "usd_week": round(base[d][1]), "dead_week": base[d][2], "dead_20d": base[d][5], "when": base[d][7]} for d in worst]
    for x in wk: print(x)
    for ru, v in res.items(): print(ru, json.dumps(v))
    json.dump({"weeks": wk, "n_weeks": len(first), "rules": res, "score_all": score}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
