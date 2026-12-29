"""stage D: LIT on the lane's ruler (1 MNQ, 4 ticks in, 2 out, $1.90), live and rebuilt piece by piece. Read-only use of the engine. -> lit.json, _cache/lit.pkl"""
import json, logging, os, pickle, sys
import numpy as np
import liq as E
sys.path.insert(0, os.path.join(E.ROOT, "research/foundry/s-litfilters")); logging.disable(logging.WARNING)
import run as SF                                               # the s-litfilters loader: LIVE settings, sessions, lit_final.run
CACHE = os.environ.get("LIQ_CACHE", os.path.join(E.HERE, "_cache")); os.makedirs(CACHE, exist_ok=True)
L = SF.LIVE
RAW = os.environ.get("LIQ_RAW", "1") != "0"                   # addendum 6: LIT's target = open x VIX, so it needs the raw price, not the back-adjusted one

def raw_target(M, sym="NQ"):
    """scale each day's VIX move from the back-adjusted open to the real contract price (once per market)"""
    if not RAW or getattr(M, "_raw", False): return M
    G = [(q["switch_t"], q["gap"]) for q in json.load(open(os.path.join(E.ROOT, "data", f"{sym}_rolls.json")))["rolls"]]
    for x in M.ctx:
        k = 1 - sum(g for t, g in G if t > M.t[x["s"]]) / x["open18"]; assert .6 < k <= 1.001, (x["date"], k)
        for v in ("vix_move", "vxn_move"):
            if v in x: x[v] *= k
    M._raw = True; return M
_mk = SF.F.market
def _market(ref="frac", extra=()): M, C = _mk(ref, extra); raw_target(M); return M, C
SF.F.market = _market
OFF = dict(depth=0., disp=0., idm_a=None, cisd1m=None, wait=12, min_stop=0., max_stop=1e4, min_rr=0., max_rr=None, monday=False, wk_stop=None, t_check=None, be_r=None, be_off=0.)
STEPS = [("bare sweep + turn (no filters)", []), ("+ deep enough sweep", ["depth"]), ("+ strong candle", ["disp"]), ("+ inducement first", ["idm_a"]), ("+ 1-minute confirmation", ["cisd1m", "wait"]),
         ("+ stop band, minimum reward", ["min_stop", "max_stop", "min_rr"]), ("+ exits, Monday and week rules = live LIT", ["max_rr", "monday", "wk_stop", "t_check", "be_r", "be_off"])]

def ruler(T, cost=E.MID):
    """the engine books $1.40 a micro and 1 tick on every exit but the target; put it on 1 MNQ and this lane's fills"""
    out = []
    for t in T:
        q = t["qty"]
        if not q: continue
        per = (t["pnl"] + 1.4 * q) / q; st = t["exit"] not in ("TARGET", "EOD", "TIME", "CUT", "FLAT"); x = cost[0] * .5 + (0 if t["exit"] == "TARGET" else (cost[1] - 1) * .5 if st else (cost[2] - 1) * .5) + E.COMM
        out.append(dict(day=t["day"], usd=per - x, low=min((t["low"] + 1.4 * q) / q, per) - x, why=t["exit"], t=t["entry_t"], tx=t["exit_t"], s=t["dir"], px0=t["entry_px"], stop=t["stop_px"], tp=t["target_px"], risk=t["risk_pts"]))
    return out

if __name__ == "__main__":
    M = E.Mkt("NQ"); ix = {d: k for k, d in enumerate(M.days)}; res, keep = {}, {}; cur = dict(OFF); runs = []
    for nm, ks in STEPS: cur = {**cur, **{k: L[k] for k in ks}}; runs.append((nm, dict(cur, tf="5m")))
    runs += [("live LIT (check)", dict(tf="5m")), ("extra line: live LIT with 1-minute fills in 2026", {})]
    for nm, P in runs:
        T = SF.F.run({**L, **P}, sessions=SF.ALL); W = [dict(w, k=ix[w["day"]]) for w in ruler(T) if w["day"] in ix]; keep[nm] = W
        res[nm] = E.table(M, W); f = res[nm]
        print(f"{nm:44s}", " | ".join(f"{s}: {f[s]['n']}t {f[s]['wk']}/wk PF {f[s]['pf']} {f[s]['mo']:+d}$/mo dd {f[s]['dd']}" for s in ("2021-25", "2026 Jan-Jun", "2026 Jul-Dec")))
    print({w["why"] for w in keep["live LIT (check)"]}); w8 = [dict(w, k=ix[w["day"]]) for w in ruler(SF.F.run({**L, "tf": "5m"}, sessions=SF.ALL), E.WORST) if w["day"] in ix]
    res["live LIT at worst fills"] = E.table(M, w8); print("worst fills", {s: v["net"] for s, v in res["live LIT at worst fills"].items()}); print("by year", {s: (v["net"], v["wk"]) for s, v in res["live LIT (check)"].items()})
    json.dump(res, open(os.path.join(E.HERE, "lit.json"), "w"), indent=0); pickle.dump(keep, open(f"{CACHE}/lit.pkl", "wb"))
