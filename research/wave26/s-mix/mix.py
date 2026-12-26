"""s-mix: ATLAS + the gap opening-range rule on five accounts (PREREG.md). Paper research only; changes nothing live.

    python3 -X utf8 research/wave26/s-mix/mix.py sizes | gate | main | after | redraw M2 M7
"""
import importlib.util, json, os, sys, time
from multiprocessing import Pool

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import ibx  # noqa: E402
_s = importlib.util.spec_from_file_location("xteam", os.path.join(ROOT, "research", "quant", "x-team", "run.py"))
T = importlib.util.module_from_spec(_s); sys.modules["xteam"] = T; _s.loader.exec_module(T)
import numpy as np  # noqa: E402

H, SLIP = 126, 2.0


def faster():
    """the bot's size functions copy their settings on every call; keep one copy per setting (here only). check_sizes() proves the sizes are identical"""
    from engine import account_b as AB, combo50k as CB, multi_account as MA, second as SE
    old = (MA.sizing_cfg, AB.funded_cfg, SE.load_cfg, CB.ab_spec)
    def keep(fn):
        mem = {}
        def g(*a, **k):
            key = repr((a, k))
            if key not in mem:
                mem[key] = fn(*a, **k)
            return mem[key]
        return g
    def keep_id(fn):                                              # same long-lived settings objects every call: key = who they are
        mem, hold = {}, []
        def g(*a, **k):
            key = tuple(id(x) if isinstance(x, dict) else x for x in a) + tuple((n, id(v) if isinstance(v, dict) else v) for n, v in sorted(k.items()))
            if key not in mem:
                hold.append((a, k)); mem[key] = fn(*a, **k)
            return mem[key]
        return g
    CB.ab_spec, SE.load_cfg, AB.funded_cfg = keep_id(CB.ab_spec), keep(SE.load_cfg), keep_id(AB.funded_cfg)
    AB.sizing_cfg = keep_id(AB.sizing_cfg)
    return old


def check_sizes(n=2500):
    """same 4 size functions, same random questions, before and after faster()"""
    rng = np.random.default_rng(3)
    Q = [(rng.choice(["B25", "B50"]), float(rng.integers(8, 1200) / 4), int(rng.integers(20, 420) * 5), int(rng.integers(-120, 120) * 5), int(rng.integers(-40, 600) * 5), int(rng.integers(0, 4))) for _ in range(n)]
    raw = lambda: [(T.P1.liveq.__wrapped__(r, 2 * r, room, cum, ls), T.EV.liveq.__wrapped__(str(a), r, 2 * r, room, cum, pr, 30), T.builder_fundedq.__wrapped__(str(a), r, 2 * r, room, cum, ls),
                    T.rapidq.__wrapped__(bool(ls % 2), r, 2 * r, room, cum, pr, max(pr, 0) // 2)) for a, r, room, cum, pr, ls in Q]
    a = raw(); t = time.time(); faster(); b = raw()
    return a == b, len({x for x in a}), round(time.time() - t, 1)
SPL = {"2021-25": ("2021-10-18", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-22")}
WAYS = ["A0", "M1", "M2", "M3", "M4", "M5", "M6", "M7"]
IBX_ON = {"Rapid EOD 25K #2", "Zlarior 25K #2"}


def load(split, gap=False, noedge=False):
    """-> per session: trades (entry, exit, dir, name, tuple for the account, risk points, goal / risk)"""
    t, sess, medw = T.R.load(True)
    ss = T.R.day_table(t, sess, *SPL[split], medw)[1]
    days, _, info = T.table(split, True)
    side = {int(r.Index): int(r.dir) for r in t.itertuples()}
    X = [x for x in ibx.trades() if SPL[split][0] <= x["day"] <= SPL[split][1]]
    hole = lambda d: T.R.ATLAS_GAP[0] <= d <= T.R.ATLAS_GAP[1]
    R = [(x["usd1"] - SLIP) / (x["risk"] * 2 + 1.9) for x in X if not hole(x["day"])]
    cut = float(np.mean(R)) if noedge else 0.0
    by = {}
    for n, x in enumerate(X):
        su = x["risk"] * 2 + 1.9
        u = x["usd1"] - SLIP - cut * su
        by.setdefault(x["day"], []).append((x["entry_t"], x["exit_t"], x["dir"], "ibx", ("ibx", su, u, 1, 1.9, u / su, 0, min(x["mae"] - SLIP, u), -1 - n), x["risk"], x["goal"] / x["risk"]))
    out = []
    for d, tr in zip(ss, days):
        if hole(d) and not gap:
            continue
        a = [(info[r[8]][2], info[r[8]][3], side[r[8]], "atlas", (r[0], r[1], r[2] - SLIP, *r[3:7], r[7] - SLIP, r[8]), info[r[8]][0], info[r[8]][1]) for r in tr]
        out.append(sorted(a + by.get(d, []), key=lambda e: (e[0], e[3])))
    return out


def fresh(name):
    a = T.Account(name, False)
    c = a.e or a.f
    c.bal = c.peak = 0.0
    if a.e is not None:
        c.best, c.days_traded = 0.0, 0
    else:
        c.cyc_pnl = c.cyc_best = c.since = 0.0
        c.cyc_days, a.streak, c.first_k, c.k = 0, 0, None, 0
    return a


def path(days, idx, way, new):
    F = [fresh(m) if new else T.Account(m, False) for m in T.NAMES]
    last = []                                                      # M8 (after the fact): ATLAS's own last 20 signals, traded or not
    for k, i in enumerate(idx):
        for x in F:
            x.begin(k, 0)
        busy, held, atl = [0] * 5, [], False
        weak = way == "M8" and len(last) >= 20 and sum(last[-20:]) < 0
        for en, ex, sd, nm, tr, risk, rr in days[i]:
            ib = nm == "ibx"
            if way == "M8" and ib != weak or way == "A0" and ib or way == "M7" and not ib or way == "M4" and ib != (k % 2 == 1) or way == "M5" and ib and atl:
                continue
            atl |= not ib
            if any(e > en and s != sd for e, s in held):          # MFFU: never opposite sides at once
                continue
            took = False
            for j, x in enumerate(F):
                if busy[j] > en or (way == "M6" and ib != (x.name in IBX_ON)):
                    continue
                n0 = getattr(x, "nt", 0)
                if way == "M3" and ib:
                    x.nt = 0
                q = x.want(tr, risk, rr)
                if way == "M2" and ib:
                    q = min(q, 1)
                x.book(tr, q)
                if way == "M3" and ib:
                    x.nt = n0
                if q > 0:
                    busy[j], took = ex, True
            if took:
                held.append((ex, sd))
        last += [e[4][5] for e in days[i] if e[3] == "atlas"]
        for x in F:
            x.end()
    cash = sum(x.cash for x in F)
    lost = [x for x in F if x.lost]
    return cash > 0, cash - sum(T.PRICE[x.name] for x in lost), len(lost), cash, sum(x.passed for x in F)


def job(a):
    split, way, new, noedge, n = a
    days = load(split, noedge=noedge)
    rng = np.random.default_rng(26)
    return a, np.array([path(days, T.R.block_indices(H, len(days), rng, 5), way, new) for _ in range(n)], float)


def redraw(a):
    """the history itself redrawn: 100 other histories of the same length (5-session blocks), 150 paths each"""
    split, ways, lo, hi = a
    days, out = load(split), []
    for h in range(lo, hi):
        rng = np.random.default_rng(1000 + h)
        hist = T.R.block_indices(len(days), len(days), rng, 5)
        P = [[int(hist[i]) for i in T.R.block_indices(H, len(days), rng, 5)] for _ in range(150)]
        out.append([float(np.mean([path(days, p, w, False)[1] for p in P])) for w in ways])
    return split, out


def summ(z):
    return {"payout": round(100 * float(z[:, 0].mean()), 1), "net": round(z[:, 1].mean()), "lost": round(z[:, 2].mean(), 2), "lost2": round(100 * (z[:, 2] >= 2).mean(), 1),
            "median": round(float(np.median(z[:, 1]))), "bad10": round(float(np.quantile(z[:, 1], .1))), "passes": round(z[:, 4].mean(), 2)}


def save(k, v):
    p = os.path.join(HERE, "results.json")
    d = json.load(open(p)) if os.path.exists(p) else {}
    d[k] = v; json.dump(d, open(p, "w"), indent=1)


def gate_job(split):
    days, rng = load(split, gap=True), np.random.default_rng(T.SEED)
    z = np.array([path(days, T.R.block_indices(H, len(days), rng, 5), "A0", False) for _ in range(2000)], float)
    return split, round(z[:, 3].mean())


if __name__ == "__main__":
    t0, what = time.time(), sys.argv[1]
    if what == "sizes":
        ok = check_sizes(); print("sizes identical, different answers, seconds:", ok); save("sizes", ok); sys.exit(not ok[0])
    faster()
    with Pool(3) as p:
        if what == "gate":
            g = dict(p.map(gate_job, SPL)); print(g, "want 287 / 15818 / 5564"); save("gate", g)
        if what == "main":
            J = [(s, w, new, False, 1500) for s in SPL for new in (False, True) for w in WAYS] + [(s, w, False, True, 1500) for s in SPL for w in WAYS[1:]]
            Z = dict(p.imap_unordered(job, J)); R = {}
            for (s, w, new, ne, n), z in sorted(Z.items(), key=str):
                b = Z[(s, "A0", new, False, n)]; d = z[:, 1] - b[:, 1]
                R[f"{s}|{w}|{'fresh' if new else 'today'}{'|no edge' if ne else ''}"] = {**summ(z), "diff": round(d.mean()), "se": round(d.std() / n ** .5)}
            save("main", R)
            for k, v in R.items():
                print(k, v)
        if what == "after":
            Z = dict(p.imap_unordered(job, [(s, w, new, False, 1500) for s in SPL for new in (False, True) for w in ("A0", "M8")] + [(s, "M8", False, True, 1500) for s in SPL])); R = {}
            for (s, w, new, ne, n), z in sorted(Z.items(), key=str):
                d = z[:, 1] - Z[(s, "A0", new, False, n)][:, 1]
                R[f"{s}|{w}|{'fresh' if new else 'today'}{'|no edge' if ne else ''}"] = {**summ(z), "diff": round(d.mean()), "se": round(d.std() / n ** .5)}
            save("after_the_fact", R)
            for k, v in R.items():
                print(k, v)
        if what == "redraw":
            ways = ["A0"] + sys.argv[2:]
            res = {}
            for s, o in p.imap_unordered(redraw, [(s, ways, i, i + 10) for s in SPL for i in range(0, 100, 10)]):
                res.setdefault(s, []).extend(o)
            out = {}
            for s, o in res.items():
                o = np.array(o)
                for j, w in enumerate(ways[1:], 1):
                    d = o[:, j] - o[:, 0]; out[f"{s}|{w}"] = {"better_in_100": int((d > 0).sum()), "p5": round(float(np.quantile(d, .05))), "middle": round(float(np.median(d))), "p95": round(float(np.quantile(d, .95)))}
            save("redraw", out); print(json.dumps(out, indent=0))
    print(round(time.time() - t0), "s")
