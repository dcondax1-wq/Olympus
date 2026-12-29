"""Every published rule already coded in this repo, on any NQ 5-minute file, one common result per trade (LIBRARY.md). Paper research only.

    python -X utf8 library.py trades NQ_5m.csv NQ_rolls.json OUT      # OUT/trades.pkl: rule, entry, exit, side, gross points, reason, session
The rules' own code is called as it stands (research/foundry/<lane>), main setting only. Rules that need S&P bars, 1-minute bars or VIX before 2021 are left out and listed in OUT/left_out.json."""
import contextlib, importlib.util, io, json, os, shutil, sys, traceback
from multiprocessing import get_context
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); F = os.path.join(REPO, "research", "foundry")
T, REF = .25, 266.0
LANES = "auction ict orb revert xmarket s-vwap calendar s-calendar2 s-events s-london s-momentum s-overnight s-tod s-trend s-volume s-volbreak trend s-dailyrev s-raschke".split()


def bars(src, rolls, out):
    """the folder tools/quant/harness.py reads: 5m as given, 15m / 1h / 1d made from it, the daily context files, the news days of both spans"""
    import pandas as pd
    d = os.path.join(out, "libdata"); shutil.rmtree(d, ignore_errors=True); os.makedirs(f"{d}/news"); x = pd.read_csv(src); x.to_csv(f"{d}/NQ_5m.csv", index=False); shutil.copyfile(rolls, f"{d}/NQ_rolls.json")
    agg = dict(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), volume=("volume", "sum"))
    for n, s in (("15m", 900), ("1h", 3600)): x.groupby(x.time // s * s).agg(**agg).rename_axis("time").reset_index().to_csv(f"{d}/NQ_{n}.csv", index=False)
    day = (pd.to_datetime(x.time, unit="s", utc=True).dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize(); x.groupby(day.astype("datetime64[s]").astype("int64")).agg(**agg).rename_axis("time").reset_index().to_csv(f"{d}/NQ_1d.csv", index=False)
    for f in ("VIX_1d", "VXN_1d", "GEX_1d", "CBOE_vol_1d"): shutil.copyfile(f"{REPO}/data/{f}.csv", f"{d}/{f}.csv")
    a, b = pd.read_csv(f"{REPO}/research/night1228/oldyears/events_2010_2021.csv"), pd.read_csv(f"{REPO}/data/news/events.csv"); pd.concat([a[a.date < "2021-10-18"], b[b.date >= "2021-10-18"]], ignore_index=True).to_csv(f"{d}/news/events.csv", index=False); return d


def mod(lane, f):
    d = os.path.join(F, lane); sys.path.insert(0, d); sp = importlib.util.spec_from_file_location("lib_" + lane.replace("-", "_"), os.path.join(d, f)); m = importlib.util.module_from_spec(sp); sys.modules[sp.name] = m; sp.loader.exec_module(m); return m


def rules(lane, H, pd, data):
    """{rule: function -> trades frame} for one lane, NQ, main setting"""
    S = lambda s, **k: H.simulate(s, "NQ", **k)
    if lane == "auction": A = mod(lane, "run.py"); q = A.sessions("NQ"); return {k: (lambda k=k: S(pd.DataFrame(A.build("NQ", k, A.ROW_MAIN["NQ"] if A.RULES[k][1] == "ROW" else A.RULES[k][1], q, A.ROW_MAIN["NQ"])))) for k in A.RULES}
    if lane == "ict": R = mod(lane, "run.py"); B = R.bars("NQ"); return {k: (lambda v=v: R.sim(v[1](B, **{v[2]: v[3]}, E=None), "NQ")) for k, v in R.I.STRATS.items() if k != "S6"}
    if lane == "orb": O = mod(lane, "orb_run.py"); m = O.Mkt("NQ", "5m"); O.PV_CUR = m.pv; return {k: (lambda v=v: O.frame(v[3](m, v[4]), m)) for k, v in O.STRATS.items()}
    if lane == "revert": R = mod(lane, "strats.py"); return {s[0]: (lambda s=s: S(s[3]("NQ", **s[4]), eod_mod=955, one_at_a_time=True)) for s in R.STRATS}
    if lane == "xmarket": X = mod(lane, "run.py"); return {k: (lambda v=v: X.sim(v[2]("NQ", **v[3]), "NQ", v[6])) for k, v in X.STRATS.items()}
    if lane == "s-vwap": V = mod(lane, "strats.py"); c = V.context("NQ", "5m"); return {s[0]: (lambda s=s: S(s[3](c, **s[4]), eod_mod=955, one_at_a_time=True)) for s in V.STRATS}
    if lane in ("calendar", "s-calendar2"): m = mod(lane, "run.py"); g = m.frame("NQ"); return {r[0]: (lambda r=r: S(r[3](g, "NQ", **r[4]))) for r in m.RULES if r[0] not in ("C1", "C2", "C3")}
    if lane == "s-events":
        m = mod(lane, "run.py"); ev = pd.read_csv(f"{data}/news/events.csv"); fo = set(ev.loc[ev.event.str.contains("FOMC rate decision|Fed", case=False, regex=True), "date"]); other = set(ev.loc[ev.event.str.contains("CPI|payroll|jobs|employment", case=False, regex=True), "date"]); b, g, q = m.build("NQ", (other, fo, set()))
        return {r[0]: (lambda r=r: S(m.signals(r[3], r[4], "NQ", b, g, q))) for r in m.RULES if r[0] in ("E2", "E3")}
    if lane == "s-london": m = mod(lane, "run.py"); g = m.frame("NQ"); return {r[0]: (lambda r=r: S(m.make(r[3], g, r[4]))) for r in m.RULES if r[6] is None}
    if lane in ("s-momentum", "s-tod"): m = mod(lane, "run.py"); g = m.Grid("NQ"); return {r[0]: (lambda r=r: S(r[3](g, **r[4]))) for r in m.RULES}
    if lane == "s-overnight": m = mod(lane, "run.py"); g = m.frame("NQ"); b = H.load_bars("NQ", "5m"); return {r[0]: (lambda r=r: S(m.make(r[3], g, "NQ", r[4], b))) for r in m.RULES}
    if lane == "s-trend": m = mod(lane, "run_strend.py"); k = m.Mkt("NQ"); return {i + "s": (lambda i=i: m.session_form(k, m.finish(k, m.STRATS[i]["fn"](k, m.STRATS[i]["main"])))[0]) for i in m.STRATS}
    if lane == "s-volume": m = mod(lane, "run.py"); fr = {("NQ", "5m"): m.feats(m.rth_frame("NQ")), ("NQ", "1d"): m.feats(m.daily_frame("NQ"))}; return {i: (lambda i=i: m.sim(m.build("NQ", i, m.RULES[i][2], fr), "NQ")) for i in m.RULES}
    if lane == "s-volbreak": m = mod(lane, "run.py"); return {r[0]: (lambda r=r: m.SIM(r[3]("NQ", **r[4]), "NQ")) for r in m.STRATS2}
    if lane == "trend": m = mod(lane, "run_trend.py"); return {r[0]: (lambda r=r: S(r[3]("NQ", **r[4]), one_at_a_time=True, eod_mod=m.FLAT)) for r in m.STRATS}
    if lane == "s-dailyrev": m = mod(lane, "run.py"); return {r[0]: (lambda r=r: S(m.signals("NQ", r[0], r[3]), **m.SIM)) for r in m.STRATS}
    if lane == "s-raschke": m = mod(lane, "run.py"); return {r[0]: (lambda r=r: S(m.resize(r[3]("NQ", r[4]), "NQ"), **m.SIM)) for r in m.STRATS if not r[6]}


def lane_job(a):
    lane, data = a; os.environ["QUANT_DATA"] = data; sys.argv = [lane]; sys.path[:0] = [REPO, os.path.join(REPO, "tools", "quant")]
    import warnings; warnings.simplefilter("ignore"); import numpy as np, pandas as pd, harness as H
    keep = H.load_bars
    def only_nq(sym="NQ", tf="5m"):
        if H.data_sym(sym) != "NQ": raise LookupError("needs S&P bars")
        return keep(sym, tf)
    H.load_bars = only_nq; out, bad = [], []; ep = lambda s: pd.to_datetime(s, utc=True).map(lambda x: int(x.timestamp())).to_numpy(np.int64)
    with contextlib.redirect_stdout(io.StringIO()):
        try: R = rules(lane, H, pd, data)
        except Exception as e: return [], [(lane, traceback.format_exc()[-300:])]
        for k, f in R.items():
            try:
                t = f()
                if t is None or not len(t): bad.append((f"{lane}/{k}", "no trades")); continue
                if lane == "s-trend": o = pd.DataFrame(dict(entry_t=ep(t.entry_et), exit_t=ep(t.exit_et) + 3600, side=t.side, gross=t.gross_pts, stop=0, pieces=t.pieces))
                else: o = pd.DataFrame(dict(entry_t=t.entry_t, exit_t=t.exit_t, side=t.side, gross=(t.exit - t.entry) * t.side + 2 * T, stop=(t["reason" if "reason" in t else "exit_kind" if "exit_kind" in t else "why"].astype(str).str.upper().str.contains("STOP")).astype(int), pieces=1, target=(t["reason" if "reason" in t else "exit_kind" if "exit_kind" in t else "why"].astype(str).str.upper().str.contains("TARG|TGT|TP")).astype(int)))
                out.append(o.assign(rule=f"{lane}/{k}"))
            except Exception as e: bad.append((f"{lane}/{k}", repr(e)[:200]))
    return out, bad


def trades(src, rolls, out):
    import numpy as np, pandas as pd
    os.makedirs(out, exist_ok=True); d = bars(src, rolls, out)
    with get_context("spawn").Pool(4, maxtasksperchild=1) as p: R = p.map(lane_job, [(l, d) for l in LANES], chunksize=1)
    t = pd.concat([x for o, _ in R for x in o], ignore_index=True); t["target"] = t.target.fillna(0).astype(int); g = lambda s: (pd.to_datetime(s, unit="s", utc=True).dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d"); t["day"], t["out_day"] = g(t.entry_t), g(t.exit_t - 1)
    x = pd.read_csv(src); et = pd.to_datetime(x.time, unit="s", utc=True).dt.tz_convert("America/New_York"); m = et.dt.hour * 60 + et.dt.minute; q = x[(m >= 570) & (m < 960)].assign(day=et.dt.strftime("%Y-%m-%d")).groupby("day").agg(h=("high", "max"), l=("low", "min"), n=("time", "size")); s = pd.DataFrame(dict(day=q.index, scale=((q.h - q.l).rolling(20).mean().shift(1) / REF).to_numpy(), full=(q.n == 78).to_numpy()))
    # drift: what the same side at the same hours earns on an ordinary day (mean move of each 5-minute slot over all days, in today's size), so a rule is not paid for a rising market
    f = pd.Series(s.scale.bfill().ffill().to_numpy(), index=s.day); day_of = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d"); k = day_of.map(f).ffill().bfill().to_numpy(); inc = x.close.diff().fillna(0).to_numpy() / k; D = np.r_[0.0, np.cumsum(pd.Series(inc).groupby(m.to_numpy()).transform("mean").to_numpy())]; at = lambda q: D[np.searchsorted(x.time.to_numpy(), q.to_numpy())]; t["drift"] = t.side * (at(t.exit_t) - at(t.entry_t))
    t.to_pickle(f"{out}/trades.pkl"); s.to_pickle(f"{out}/days.pkl"); left = [b for _, r in R for b in r]; json.dump(left, open(f"{out}/left_out.json", "w"), indent=0); shutil.rmtree(d); return t, s, left


if __name__ == "__main__":
    t, s, left = trades(*sys.argv[2:5]); print(t.rule.nunique(), "rules", len(t), "trades"); print("LEFT OUT", *left, sep="\n  ")
