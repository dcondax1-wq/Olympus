"""python null.py <scratch> <first seed> <n>: the exact NQ test on made-up random-walk bars, many times (is the test itself honest?)"""
import sys, os, json, tempfile, io, contextlib, numpy as np, pandas as pd, transfer as T
S, s0, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); t0 = 1784779200
tt = pd.date_range(pd.Timestamp(t0, unit="s", tz="UTC"), periods=126 * 288, freq="5min").tz_convert("America/New_York"); k = (tt.hour != 17) & (tt.dayofweek != 5) & ~((tt.dayofweek == 6) & (tt.hour < 18)) & ~((tt.dayofweek == 4) & (tt.hour >= 17)); tt = tt[k]; n = len(tt)
for s in range(s0, s0 + N):
    g = np.random.default_rng(1000 + s); m = tt.hour * 60 + tt.minute; vol = np.where((m >= 570) & (m < 960), 1.0, .45) * 7e-4; r = g.standard_t(5, n) * .77 * vol; c = 28000 * np.exp(np.cumsum(r)); o = np.r_[28000, c[:-1]]; v = g.gamma(2, 500, n) * vol * 2000
    B = pd.DataFrame(dict(t=[int(x.timestamp()) for x in tt], o=o, h=np.maximum(o, c) * (1 + abs(g.normal(0, .3, n)) * vol), l=np.minimum(o, c) * (1 - abs(g.normal(0, .3, n)) * vol), c=c, vol=v, buy=v * np.clip(.5 + .04 * r / vol + g.normal(0, .06, n), 0, 1), day=tt.strftime("%Y-%m-%d")))
    d = tempfile.mkdtemp(); B.to_pickle(d + "/nq.pkl"); [os.symlink(f"{S}/{f}", f"{d}/{f}") for f in os.listdir(S) if f.startswith("frozen_T")]
    with contextlib.redirect_stdout(io.StringIO()): T.run_nq(d, out=d + "/f.json")
    R = json.load(open(d + "/f.json"))["tests"]; print(s, *[f"{R[q]['ic']:+.4f}/{R[q]['t']:+.1f}" for q in ("T_PF_5", "L_PF_5", "T_PF_15", "T_PF_60")], f"rth {R['T_PF_5']['day_session']['t']:+.1f}", flush=True)
