"""What ATLAS is worth on his Builder 25K: the eval, the funded account from $0, and the whole chain for one $63 buy, sized by the bot's own functions
(s-size-live's loops), at C1 / CM / CH fills. -> account.json     python3 -X utf8 account.py [paths] [processes]"""
import importlib.util, json, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
import lib as L


def mod(name, *p):
    s = importlib.util.spec_from_file_location(name, os.path.join(L.ROOT, *p)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


EV = mod("size_live_evals", "research", "foundry", "s-size-live", "evals.py")     # the eval's size: engine.combo50k.atlas_qty
SL = mod("size_live", "research", "foundry", "s-size-live", "run.py")             # the funded size: engine.account_b.qty
sys.modules.pop("run", None)
sys.path.insert(0, os.path.join(L.ROOT, "research", "foundry", "atlas-levels"))
R = SL.R
A = R.ES.ACCTS["B25"]
H, GAP, FEE = 126, 5, 63.0
HALF = [("2021-10-18", "2022-06-30"), ("2022-07-01", "2022-12-31"), ("2023-01-01", "2023-06-30"), ("2023-07-01", "2023-12-31"), ("2024-01-01", "2024-06-30"), ("2024-07-01", "2024-12-31"),
        ("2025-01-01", "2025-06-30"), ("2025-07-01", "2025-12-31"), ("2026-07-01", "2026-10-16"), ("2026-10-17", L.END)]
POOLS = {"2021-25": [("2021-10-18", "2025-12-31")], "2026 Jan-Jun (picked on)": [("2026-01-01", "2026-06-30")], "2026 Jul-Dec": [("2026-07-01", L.END)], "MIX (one half-year a path)": HALF}
_C = {}


def days_of(cost):
    if cost not in _C:
        W = L.world()
        S = json.load(open(os.path.join(L.ROOT, "research/foundry/s-live-cg1/runs/atlas_NQ_1.0.json")))
        T = json.load(open(os.path.join(os.environ["ATL_TMP"], "T.json")))
        for m in L.MEM:
            w = {t["entry_t"]: t["w1"] for t in S[m]}
            for u in T[m]:
                u["w1"] = w[u["entry_t"]]
        by = {}
        a = L.COSTS[cost][0]
        for u in L.book(T, W):
            by.setdefault(u["day"], []).append((u["risk"], round(u["tgt"], 1) if u["tgt"] else None, L.one(u, cost), min(u["w1"] * 2 - 1.9 - (a - 1) * 0.5, L.one(u, cost), 0.0), u["risk"] * 2 + 1.9))
        _C[cost] = (by, W.sessions)
    return _C[cost]


def job(a):
    pool, cost, n, seed = a
    by, sess = days_of(cost)
    D = [[by.get(s, []) for s in sess if x <= s <= z] for x, z in POOLS[pool]]
    rng = np.random.default_rng(seed)
    out = []
    for kind in ("eval", "funded", "chain"):
        res = []
        for _ in range(n):
            days = D[rng.integers(0, len(D))]
            idx = R.block_indices(H, len(days), rng, 5)
            stage, wait, cash, end, when, pay1 = ("funded" if kind == "funded" else "eval"), 0, 0.0, "open", None, None
            f = R.Funded(A, R.vparams("LIVE"), R.Gate(), "B25") if stage == "funded" else R.Eval("B25", R.vparams("LIVE"), R.Gate())
            streak = 0
            for k, i in enumerate(idx):
                if wait:
                    wait -= 1
                    continue
                f.begin(k // 5)
                nt = 0
                for risk, tgt, u1, mu, su in days[i]:
                    room = f.bal + f.dp - f.floor
                    if nt >= 2 or f.stop:
                        break
                    if stage == "eval":
                        q = 0 if room < 200 else EV.liveq("B25", risk, tgt, round(room / 5) * 5, round(f.dp / 5) * 5, round(f.bal / 5) * 5, min(k, 79))
                    else:
                        q = 0 if room < 100 else min(SL.liveq(risk, tgt, round(room / 5) * 5, round(f.dp / 5) * 5, min(streak, 3)), int((room - 1) / su))
                    if q > 0:
                        nt += 1
                        streak = 0 if u1 > 0 else streak + 1
                    f.book(("atlas", su, u1, 20, 2.0, 0.0, 0, mu, 0), q)
                e = f.end()
                if stage == "eval":
                    if e is None and f.bal - min(f.peak - A["mll"], 100.0) < 200:
                        e = "stuck"
                    if e in ("fail", "stuck"):
                        end = "eval lost"; when = k + 1; break
                    if e == "pass":
                        when = k + 1
                        if kind == "eval":
                            end = "passed"; break
                        stage, wait, streak, f = "funded", GAP, 0, R.Funded(A, R.vparams("LIVE"), R.Gate(), "B25")
                        end = "funded"
                else:
                    ev, x = e
                    cash += x
                    if x and pay1 is None:
                        pay1 = k + 1
                    if ev is None and f.bal - min(f.peak - A["mll"], 100.0) < 100:
                        ev = "lost"
                    if ev == "lost":
                        end = "funded lost"; break
                    if ev == "grad":
                        end = "4 payouts"; break
            res.append((end, when, pay1, cash))
        out.append((kind, res))
    return pool, cost, out


if __name__ == "__main__":
    N, P = int(sys.argv[1]) if len(sys.argv) > 1 else 2000, int(sys.argv[2]) if len(sys.argv) > 2 else 2
    J = [(p, c, N // 4, 24 + s) for c in ("C1", "CM", "CH") for p in POOLS for s in range(4)]
    acc = {}
    with Pool(P) as po:
        for pool, cost, o in po.imap_unordered(job, J):
            for kind, res in o:
                acc.setdefault((pool, cost, kind), []).extend(res)
    out = {}
    for (pool, cost, kind), r in sorted(acc.items()):
        n = len(r)
        pct = lambda f: round(100 * sum(map(f, r)) / n, 1)
        cash = np.array([x[3] for x in r])
        d = {"paths": n}
        if kind == "eval":
            w = [x[1] for x in r if x[0] == "passed"]
            d |= {"passed": pct(lambda x: x[0] == "passed"), "lost": pct(lambda x: x[0] == "eval lost"), "days_to_pass_median": int(np.median(w)) if w else None}
        else:
            fee = FEE if kind == "chain" else 0.0
            w = [x[2] for x in r if x[2]]
            d |= {"first_payout": pct(lambda x: x[2] is not None), "days_to_payout_median": int(np.median(w)) if w else None, "account_lost": pct(lambda x: "lost" in x[0]), "to_him_6mo_mean": round(float(cash.mean() - fee)),
                  "to_him_p5_50_95": [round(float(q - fee)) for q in np.percentile(cash, [5, 50, 95])], "se": round(float(cash.std() / n ** .5))}
        out.setdefault(cost, {}).setdefault(pool, {})[kind] = d
    json.dump(out, open(os.path.join(L.HERE, "account.json"), "w"), indent=1)
    for c in out:
        for p in out[c]:
            print(c, p, json.dumps(out[c][p]))
