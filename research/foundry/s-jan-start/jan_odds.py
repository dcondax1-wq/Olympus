"""January payout odds: start Jan 5 (18 sessions) vs Mon Dec 28 (23 sessions); evals LIT+ATLAS vs ATLAS only. Scratch, research only."""
import sys, os, json
ROOT = "/home/user/olympus"
sys.path.insert(0, os.path.join(ROOT, "research/foundry/s-size")); sys.path.insert(0, ROOT)
os.chdir(ROOT)
import numpy as np
import run as R
from multiprocessing import Pool

def one(args):
    pool, n, jan_n, atlas_only, variants = args
    t, sess, medw = R.load(True)
    a, z = R.JAN_POOLS[pool]
    days, ss = R.day_table(t, sess, a, z, medw)
    rng = np.random.default_rng(R.SEED + 1)
    IJ = [R.block_indices(jan_n, len(ss), rng, 5) for _ in range(n)]
    out = {}
    for v in variants:
        V = R.vparams(v)
        for name, (acc, st) in R.NOW.items():
            pas = bl = 0
            for idx in IJ:
                g = R.Gate(); e = R.Eval(acc, V, g, bal=st["bal"], peak=st["peak"], best=st["best"], days=5)
                for k, i in enumerate(idx):
                    e.begin(k // 5)
                    for tr in days[i]:
                        if atlas_only and tr[0] != "atlas":
                            continue
                        e.book(tr, e.want(tr))
                    r = e.end()
                    if r == "pass": pas += 1; break
                    if r in ("fail", "stuck"): bl += 1; break
            out[f"{v}|{name}"] = (round(pas / n, 3), round(bl / n, 3))
        r1 = bl = 0; own = []
        for idx in IJ:
            g = R.Gate(); f = R.Funded(R.ES.ACCTS["B25"], V, g, "B25")
            f.bal, f.peak, f.k, f.first_k = 429.18, 882.96, 30, 1
            f.cyc_pnl, f.cyc_best, f.cyc_days, f.since = 429.18, 676.1, 20, 429.18
            got = 0.0
            for k, i in enumerate(idx):
                f.begin(k // 5)
                for tr in days[i]:
                    if tr[0] == "atlas": f.book(tr, f.want(tr))
                ev, x = f.end(); got += x
                if ev is None and f.bal - min(f.peak - 1000, 100.0) < 100: ev = "lost"
                if ev == "lost": bl += 1; break
            r1 += f.npay >= 1; own.append(got)
        out[f"{v}|ATLAS funded"] = (round(r1 / n, 3), round(bl / n, 3), round(float(np.mean(own))))
    return (pool, jan_n, atlas_only), out

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    jobs = [(pl, n, jn, ao, ["LIVE", "A20", "A30"]) for pl in R.JAN_POOLS for jn in (18, 23) for ao in (False, True)]
    with Pool(4) as p:
        res = p.map(one, jobs)
    json.dump({f"{k[0]}|{k[1]}|{'atlas_only' if k[2] else 'lit+atlas'}": v for k, v in res}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "jan_odds.json"), "w"), indent=1)
    for k, v in res:
        print(k, {kk: vv for kk, vv in v.items() if kk.startswith("A20") or kk.startswith("LIVE|ATLAS")})
