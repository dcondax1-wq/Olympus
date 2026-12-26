"""s-book: every published rule's trades in one table (PREREG.md). NQ and ES. Writes cache/trades_<sym>.pkl + dropped.json.
Trade files come from the foundry lanes; lanes that kept none are re-run from their own unmodified code."""
import importlib.util, json, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
F = os.path.join(ROOT, "research", "foundry")
CACHE = os.path.join(HERE, "cache")
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools", "quant")]
import harness as H  # noqa: E402

FILES = []                                     # (rule, path pattern)
for lane, ids in {"calendar": "C1 C2 C3 C4 C5", "s-calendar2": "K1 K2 K3 T1 T2", "s-events": "E1 E2 E3 E4", "s-leadlag": "L1 L2 L4",
                  "s-london": "L1 L2 L3 L5", "s-momentum": "M1 M2 M3 M4 M5", "s-overnight": "O1 O2 O3 O4 O5 O6 O7",
                  "s-tod": "T1 T2 T3 T4 T5 T6 T7", "s-trend": "C1 C2 C3 C4 C5 C6 C7 C8", "s-volume": "W1 W2 W3D W4 W5D",
                  "s-volbreak": "WVBD NR7D NR4D IDNR4D KC10D ATRCD", "trend": "N1d N2 N3 N4 N5"}.items():
    FILES += [(f"{lane}/{i}", f"{lane}/trades_{i}_{{S}}.csv") for i in ids.split()]
FILES += [(f"s-dailyrev/{i}", {"NQ": f"s-dailyrev/trades_{i}_main.csv", "ES": f"s-dailyrev/trades_{i}_es.csv"}) for i in "D1 D2 D3 D4".split()]
FILES += [(f"s-raschke/{i}", {"NQ": f"s-raschke/trades_{i}_main.csv", "ES": f"s-raschke/trades_{i}_es.csv"}) for i in "F1 F2 H1 S1 S2 T1i".split()]
FILES += [(f"s-vix/{i}", {"NQ": f"s-vix/trades_{i}.csv"}) for i in "V1 V2 V3 V4 V5".split()]
FILES += [(f"s-atlasx/{i}", {"NQ": f"s-atlasx/trades_{i}.csv"}) for i in "X1 X2 X3".split()]
MINED = [("mined/IBEXT", {"NQ": "s-ibext/trades_main.csv"})] + [(f"mined/R{k}", {"NQ": f"s-freq/trades_R{k}-A_250.csv.gz"}) for k in range(1, 6)]
REGEN = [("auction", k) for k in "D80 VAA POC SPF PHL OD OTD ORR IBN IBW ONI".split()] + [("ict", f"S{k}") for k in range(1, 11)] + \
        [("orb", k) for k in "ZBA5 FIVE CRAB NR7 IDNR4 ACDA ACDC ASIA LOR DUAL".split()] + [("revert", f"S{k}") for k in range(1, 11)] + \
        [("xmarket", f"S{k}") for k in (2, 3, 5, 6, 7)] + [("s-vwap", k) for k in "V1 V2 A1 A2 A3 A4".split()]


def mod(name, rel):
    d = os.path.dirname(os.path.join(F, rel))
    sys.path.insert(0, d)
    sp = importlib.util.spec_from_file_location(name, os.path.join(F, rel))
    m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m)
    return m


def epoch(s):
    return pd.to_datetime(s, utc=True).map(lambda x: int(x.timestamp())).to_numpy(np.int64)


def norm(t, rule):
    if t is None or len(t) == 0:
        return None
    if "entry_t" not in t:
        t = t.assign(entry_t=epoch(t["entry_et"]), exit_t=epoch(t["exit_et"]), target=np.nan, reason=t["why"])
    if "reason" not in t:
        t = t.assign(reason=t["exit_kind"] if "exit_kind" in t else t["why"])
    if "target" not in t:
        t = t.assign(target=np.nan)
    o = pd.DataFrame({"rule": rule, "entry_t": t["entry_t"].astype(np.int64).to_numpy(), "exit_t": t["exit_t"].astype(np.int64).to_numpy(),
                      "side": t["side"].astype(int).to_numpy(), "entry": t["entry"].astype(float).to_numpy(), "exit": t["exit"].astype(float).to_numpy(),
                      "risk_pts": t["risk_pts"].astype(float).to_numpy(), "target": pd.to_numeric(t["target"]).to_numpy(float),
                      "reason": t["reason"].astype(str).str.upper().to_numpy()})
    return o


def regen_lane(a):
    lane, sym = a
    ids = [i for l, i in REGEN if l == lane]
    out, bad = [], []
    try:
        if lane == "auction":
            A = mod("bk_auction", "auction/run.py"); S = A.sessions(sym)
            def f(i):
                p = A.ROW_MAIN[sym] if A.RULES[i][1] == "ROW" else A.RULES[i][1]
                return H.simulate(pd.DataFrame(A.build(sym, i, p, S, A.ROW_MAIN[sym])), sym)
        elif lane == "ict":
            R = mod("bk_ict", "ict/run.py"); B = R.bars(sym); E = R.bars("ES") if sym == "NQ" else None
            def f(i):
                n, fn, pn, pm, *_ = R.I.STRATS[i]
                return R.sim(fn(B, **{pn: pm}, E=E), sym)
        elif lane == "orb":
            O = mod("bk_orb", "orb/orb_run.py"); m = O.Mkt(sym, "5m"); O.PV_CUR = m.pv
            f = lambda i: O.frame(O.STRATS[i][3](m, O.STRATS[i][4]), m)
        elif lane == "revert":
            R = mod("bk_rev", "revert/strats.py"); D = {s[0]: s for s in R.STRATS}
            f = lambda i: H.simulate(D[i][3](sym, **D[i][4]), sym, eod_mod=955, one_at_a_time=True)
        elif lane == "s-vwap":
            V = mod("bk_vwap", "s-vwap/strats.py"); D = {s[0]: s for s in V.STRATS}; c = V.context(sym, "5m")
            f = lambda i: H.simulate(D[i][3](c, **D[i][4]), sym, eod_mod=955, one_at_a_time=True)
        else:
            X = mod("bk_x", "xmarket/run.py")
            f = lambda i: X.sim(X.STRATS[i][2](sym, **X.STRATS[i][3]), sym, X.STRATS[i][6])
    except Exception as e:
        return out, [(f"{lane}/{i}", sym, repr(e)[:160]) for i in ids]
    for i in ids:
        try:
            t = norm(f(i), f"{lane}/{i}")
            (out.append(t) if t is not None else bad.append((f"{lane}/{i}", sym, "no trades")))
        except Exception as e:
            bad.append((f"{lane}/{i}", sym, repr(e)[:160]))
    return out, bad


if __name__ == "__main__":
    os.makedirs(CACHE, exist_ok=True)
    lanes = sorted({l for l, _ in REGEN})
    with Pool(4) as p:
        R = p.map(regen_lane, [(l, s) for s in ("NQ", "ES") for l in lanes], chunksize=1)
    bad = []
    for sym in ("NQ", "ES"):
        out = []
        for (l, s), (o, b) in zip([(l, s) for s in ("NQ", "ES") for l in lanes], R):
            if s == sym:
                out += o; bad += b
        for rule, pat in FILES + MINED:
            q = pat.get(sym) if isinstance(pat, dict) else pat.format(S=sym)
            q = q and os.path.join(F, q)
            if not q or not os.path.exists(q):
                bad.append((rule, sym, "no file")); continue
            t = norm(pd.read_csv(q), rule)
            (out.append(t) if t is not None else bad.append((rule, sym, "no trades")))
        T = pd.concat(out, ignore_index=True).sort_values(["entry_t", "rule"]).reset_index(drop=True)
        T.to_pickle(os.path.join(CACHE, f"trades_{sym}.pkl"))
        print(sym, T.rule.nunique(), "rules", len(T), "trades")
        print(T.groupby("rule").agg(n=("side", "size"), t0=("entry_t", "min"), risk=("risk_pts", "median"), rmin=("risk_pts", "min"), nan=("risk_pts", lambda x: x.isna().sum())).to_string())
    json.dump(bad, open(os.path.join(HERE, "dropped.json"), "w"), indent=0)
    print(bad)
