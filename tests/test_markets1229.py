"""research/markets1229 (new markets, slow trend, gold / oil by day): the import on MADE-UP files of every format, planted trends (must be
found), random walks (must be refused), our own NQ / ES files, and the day engine against research/noise27. No real new-market data needed.

    python -X utf8 -m tests.test_markets1229            # about 1 minute
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import zipfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "research", "markets1229")):
    if p not in sys.path: sys.path.insert(0, p)
import day as D  # noqa: E402
import db as DB  # noqa: E402
import imp as I  # noqa: E402
import run as RUN  # noqa: E402
import trend as T  # noqa: E402
from specs import ALL, BY, DAY  # noqa: E402
from tests import synth_nt as SN  # noqa: E402

R = []


def ok(c, t): R.append(bool(c)); print(f"[{'PASS' if c else 'FAIL'}] {t}", flush=True)


def walk(k, seed, years=22, trend=0., end="2026-12-24"):
    """Made-up ADJUSTED day chart: ends at the market's public price, swing 16% a year; trend = drift that flips every ~14 months."""
    r = np.random.default_rng([seed, sum(map(ord, k))]); d = pd.bdate_range(end=end, periods=261 * years); p = I.REF[k].iloc[-1]; s = .01 * p; mu = np.zeros(len(d)); i = 0
    while trend and i < len(d): L = int(r.exponential(300)) + 60; mu[i:i + L] = trend / 261 ** .5 * r.choice([-1, 1]); i += L
    x = np.cumsum(s * (r.standard_normal(len(d)) + mu)); x += p - x[-130:].mean(); return bars(d, x, s, BY[k].tick, r)


def bars(d, c, s, tick, r):
    q = lambda a: np.round(np.round(a / tick) * tick, 9)
    c = q(c); o = q(np.r_[c[0], c[:-1]] + r.standard_normal(len(c)) * .2 * s); h = q(np.maximum(o, c) + abs(r.standard_normal(len(c))) * s * .4); l = q(np.minimum(o, c) - abs(r.standard_normal(len(c))) * s * .4)
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "volume": r.integers(100, 9000, len(c))}, index=d)


def pair(k, seed=1, gap=.004):
    """(raw, adjusted): raw follows the public yearly averages, a roll every 21 days with a carry gap; adjusted = the gaps taken out."""
    r = np.random.default_rng([seed, 5]); d = pd.bdate_range("2005-01-03", "2026-12-24"); ref = I.REF[k]; mid = [pd.Timestamp(y, 7, 1).value for y in ref.index]
    base = np.exp(np.interp(d.asi8 * (1 if d.unit == "ns" else 1000 if d.unit == "us" else 1), mid, np.log(ref.to_numpy()))); n = np.zeros(len(d))
    for i in range(1, len(d)): n[i] = .97 * n[i - 1] + .008 * r.standard_normal()
    raw = base * (1 + n)
    for _ in range(4):                                                   # yearly averages exactly the public ones, no jump at New Year
        a_ = pd.Series(raw, index=d).groupby(d.year).mean(); u = (ref.reindex(a_.index) / a_).dropna(); raw = raw * np.interp(d.asi8, pd.DatetimeIndex([pd.Timestamp(y, 7, 1) for y in u.index]).as_unit(d.unit).asi8, u.to_numpy())
    f = bars(d, raw, .01 * base, BY[k].tick, r); g = np.zeros(len(d)); g[20::21] = np.round(gap * base[20::21] / BY[k].tick) * BY[k].tick
    add = g.sum() - np.cumsum(g); a = f.copy()
    for c in ("open", "high", "low", "close"): a[c] = np.round(f[c] + add, 9)
    return f, a


def tv(f, path, how="unix", vol=True, extra=False):
    t = f.index.tz_localize("America/New_York") - pd.Timedelta(hours=6); u = (t.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)
    x = f[["open", "high", "low", "close"]].copy(); x.insert(0, "time", {"unix": u, "ms": u * 1000, "iso": [v.isoformat() for v in t], "date": f.index.strftime("%Y-%m-%d")}[how])
    if extra: x["Plot"] = ""; x["Upper Band"] = 1.
    if vol: x["Volume"] = f["volume"]
    x.to_csv(path, index=False); return path


def dbento(k, how="cont", ints=False, seed=1, skip=0):
    """One Databento day CSV made from a raw / adjusted pair: (table, the adjusted closes it must give back)."""
    raw, adj = pair(k, seed); g = (adj["close"] - raw["close"]).round(9); step = g.shift(1) - g; seg = (step.fillna(0).abs() > 1e-9).cumsum().to_numpy(); n = seg.max() + 1
    lvl = g.groupby(seg).first().to_numpy(); d = raw.index; T_ = []; code = lambda s: f"{k}{DB.MONTHS[(s + 2) % 12]}{(2005 + (s + 2) // 12) % 10}"
    for s in range(n):                                                   # contract s trades from 60 days before it is held until 3 days after
        i = np.flatnonzero(seg == s); a = np.arange(max(0, i[0] - 60 * (how != "cont") - 1), min(len(d), i[-1] + 1 + 3 * (how != "cont"))); a = a if s % 40 or not skip or s == 0 else a[a >= i[0]]
        q = adj.iloc[a][["open", "high", "low", "close"]] - lvl[s]; q["volume"] = np.where(seg[a] == s, 9000, 500) if how == "cont" else np.where(a < i[0] - 1, 500, np.where(a <= i[-1] - 1, 9000, 1000)); q["iid"] = 1000 + s
        q["symbol"] = np.where(seg[a] == s, f"{k}.n.0", f"{k}.n.1") if how == "cont" else code(s); T_.append(q)
    x = pd.concat(T_).sort_index(kind="stable"); u = x.index.as_unit("ns"); y = pd.DataFrame({"ts_event": u.asi8 if ints else u.strftime("%Y-%m-%dT00:00:00.000000000Z"), "rtype": 35, "publisher_id": 1, "instrument_id": x["iid"].to_numpy()})
    for c in ("open", "high", "low", "close"): y[c] = (x[c].to_numpy() * 1e9).round().astype("int64") if ints else x[c].round(9).to_numpy()
    y["volume"] = x["volume"].to_numpy(); y["symbol"] = x["symbol"].to_numpy(); return y, adj["close"]


def main():
    tmp = tempfile.mkdtemp(prefix="mk1229-"); n = [0]

    def imp(*make, keep=None):
        n[0] += 1; d = os.path.join(tmp, str(n[0])); os.makedirs(d)
        for name, fn in make: fn(os.path.join(d, name))
        return I.load([d], os.path.join(tmp, "w" + str(n[0])))
    txt = lambda X: " | ".join(t for _, _, t in X["notes"])
    try:
        raw, adj = pair("GC"); same = lambda X, f, k="GC": k in X["daily"] and len(X["daily"][k]) == len(f) and np.allclose(X["daily"][k]["close"], f["close"]) and (X["daily"][k].index == f.index).all()
        for how in ("unix", "ms", "iso", "date"):
            X = imp(("COMEX_DL_GC1!, 1D.csv", lambda p: tv(adj, p, how, vol=how != "unix", extra=how == "iso"))); ok(same(X, adj) and X["adjusted"]["GC"] == "adjusted", f"TradingView day chart, {how} time, {'no volume' if how == 'unix' else 'volume' + (' + indicator columns' if how == 'iso' else '')}: every day back, B-ADJ seen")
        X = imp(("GC1! (2).csv", lambda p: open(p, "wb").write(("\ufeff" + open(tv(adj, p), encoding="utf-8").read().replace(",", ";").replace("\n", "\r\n")).encode("utf-8")))); ok(same(X, adj), "semicolons, Windows line ends, hidden first mark, '(2)' in the name")
        X = imp(("COMEX_DL_GC1!, 1D_ab12c.csv", lambda p: tv(raw, p))); ok(X["adjusted"]["GC"] == "raw" and "B-ADJ was OFF" in txt(X), "B-ADJ off is seen from the prices and said")
        X = imp(("a GC1!, 1D.csv", lambda p: tv(raw, p)), ("COMEX_GC1!, 1D (1).csv", lambda p: tv(adj, p))); ok(same(X, adj) and "rolls seen" in txt(X), "on and off together: the adjusted one is used, the other checks it")
        X = imp(("GC1!, 1D.csv", lambda p: tv(adj.iloc[:3500], p)), ("GC1!, 1D (1).csv", lambda p: tv(adj.iloc[3000:], p)), ("GC1!, 1D (2).csv", lambda p: tv(adj.iloc[3000:], p))); ok(same(X, adj) and "same file twice" in txt(X), "two overlapping parts joined, a double download used once")

        def zipped(p):
            tv(adj, p + ".csv"); z = zipfile.ZipFile(p, "w"); z.write(p + ".csv", "charts/COMEX_DL_GC1!, 1D.csv"); z.writestr("__MACOSX/charts/._x.csv", "junk"); z.close(); os.remove(p + ".csv")
        ok(same(imp(("Archive.zip", zipped)), adj), "a Mac zip works")
        X = imp(("export.csv", lambda p: tv(adj, p))); ok(same(X, adj) and "the prices say gold" in txt(X), "no market in the name: found from the prices and said")
        for k, name in (("CL", "NYMEX_DL_CL1!, 1D.csv"), ("NG", "NYMEX_NG1!, 1D.csv"), ("HG", "COMEX_DL_HG1!, 1D.csv"), ("6E", "CME_6E1!, 1D.csv"), ("6J", "CME_DL_6J1!, 1D.csv"), ("6B", "6B1!_1D.csv"), ("ZN", "CBOT_DL_ZN1!, 1D.csv"), ("ZC", "CBOT_ZC1!, 1D.csv"), ("ZS", "CBOT_DL_ZS1!, 1D.csv"), ("NQ", "CME_MINI_NQ1!, 1D.csv"), ("ES", "CME_MINI_DL_ES1!, 1D.csv")):
            a, b = pair(k); A, B = imp((name, lambda p: tv(a, p))), imp((name, lambda p: tv(b, p))); ok(same(A, a, k) and same(B, b, k) and A["adjusted"][k] == "raw" and B["adjusted"][k] == "adjusted", f"{BY[k].name}: name read, on / off told apart")
        j, _ = pair("6J"); ok(np.allclose(imp(("6J1!.csv", lambda p: tv(j.assign(**{c: j[c] * 100 for c in ("open", "high", "low", "close")}), p)))["daily"]["6J"]["close"], j["close"]), "yen in another unit is put right")
        c, _ = pair("CL"); wk = adj.resample("W-FRI").last()
        BAD = [("COMEX_GC1!, 1D.csv", lambda p: tv(c, p), "do not fit gold"), ("COMEX_GC2!, 1D.csv", lambda p: tv(adj, p), "SECOND contract"), ("COMEX_GCZ2026, 1D.csv", lambda p: tv(adj, p), "single contract"), ("NYMEX_RB1!, 1D.csv", lambda p: tv(adj, p), "not one of the 12"),
               ("GC1!, 1W.csv", lambda p: tv(wk, p), "weekly"), ("GC1!, 1D.csv", lambda p: tv(adj, p) and pd.read_csv(p).drop(columns="open").to_csv(p, index=False), "no open"), ("GC1!, 60.csv", lambda p: pd.DataFrame({"time": 1.7e9 + 3600 * np.arange(500), "open": 4000, "high": 4001, "low": 3999, "close": 4000}).to_csv(p, index=False), "60-minute"),
               ("GC1!, 1D.csv", lambda p: open(p, "w").write("<html>login</html>"), "web page"), ("GC1!, 1D.csv", lambda p: open(p, "w").write(""), "empty"), ("IMG_1.png", lambda p: open(p, "wb").write(b"\x89PNG"), "not a .csv"),
               ("GC1!, 1D.csv", lambda p: tv(pd.concat([adj, c]).sort_index(), p), "twice with different prices")]
        for name, fn, want in BAD: X = imp((name, fn)); ok(not X["daily"] and want in txt(X), f"refused in plain words: {want}")
        mess = pd.concat([adj.drop(adj.index[2000:2040]), adj.iloc[[50, 60]]]).sample(frac=1, random_state=1); X = imp(("GC1!, 1D.csv", lambda p: tv(mess, p))); t = txt(X)
        ok(len(X["daily"]["GC"]) == len(adj) - 40 and "sorted" in t and "kept once" in t and "40 trading days before" in t, "wrong order, double days, a hole: repaired or named")
        # NinjaTrader minutes: continuous (Chicago clock) and one file per contract; and our own files
        b = SN.base_bars("2026-02-02", "2026-04-30", 4400., .10, seed=3); X = imp(("MGC ##-##.Last.txt", lambda p: SN.write_nt(b, p, "America/Chicago", .10))); f = X["minute"].get("GC", pd.DataFrame())
        ok(len(f) and int(f["time"].iloc[0]) == int(b["time"].iloc[0]) and f["volume"].sum() == b["volume"].sum(), "NinjaTrader minutes: clock found, nothing lost")
        o, w, _ = SN.contracts(b, "2026-03-25", 25., .10); X = imp(("GC 04-26.Last.txt", lambda p: SN.write_nt(o, p, "America/New_York", .10)), ("GC 06-26.Last.txt", lambda p: SN.write_nt(w, p, "America/New_York", .10))); ok("per-contract" in txt(X) and "GC" in X["minute"], "NinjaTrader, one file per contract: stitched")
        X = imp(("GC ##-##.Last.txt", lambda p: open(p, "w").write("".join(f"{d:%Y%m%d};{r.open};{r.high};{r.low};{r.close};{int(r.volume)}\n" for d, r in adj.iterrows())))); ok(same(X, adj), "NinjaTrader DAY file (the way out without a TradingView plan): read like a day chart")
        X = imp(("MCL ##-##.Last.txt", lambda p: SN.write_nt(b, p, "America/Chicago", .10))); ok(not X["minute"] and "wrong instrument" in txt(X), "gold bars under crude's name are refused")
        X = imp(("CME_MINI_NQ1!, 1D.csv", lambda p: shutil.copy(os.path.join(ROOT, "data", "NQ_1d.csv"), p)), ("CME_MINI_ES1!, 1D.csv", lambda p: shutil.copy(os.path.join(ROOT, "data", "ES_1d.csv"), p)), ("CME_MINI_MNQ1!, 5.csv", lambda p: shutil.copy(os.path.join(ROOT, "data", "tv_mnq_5m_2026-10-16.csv"), p)))
        ok(X["adjusted"]["NQ"] == "adjusted" and len(X["daily"]["NQ"]) == len(RUN.own("NQ")) and "NQ" in X["minute"] and "ES" in X["daily"], "our own NQ / ES day files and the TradingView 5-minute file load")
        # Databento: raw prices, our own rolls
        def near(X, k, c): z = X["daily"].get(k); return z is not None and X["adjusted"][k] == "adjusted" and len(z) == len(c) and np.allclose(z["close"], c, atol=1.5 * BY[k].tick * 1e-3)
        A, B = [dbento(k) for k in ("GC", "ZS")], dbento("NG", ints=True); X = imp(("glbx-mdp3-20050103-20261224.ohlcv-1d.csv", lambda p: pd.concat([A[0][0], A[1][0]]).to_csv(p, index=False)), ("glbx-b.ohlcv-1d.csv", lambda p: B[0].to_csv(p, index=False)))
        ok(near(X, "GC", A[0][1]) and near(X, "ZS", A[1][1]) and near(X, "NG", B[1]) and X["private"], "Databento, endless symbols, several markets in a file, text and whole-number prices: rolls taken out to the cent")
        y, c = dbento("GC", "raw"); y = pd.concat([y, y.iloc[:50].assign(symbol="GCZ5-GCG6")]); X = imp(("db.csv", lambda p: y.to_csv(p, index=False))); z = X["daily"]["GC"]["close"]; i = z.index.intersection(c.index)
        ok("spreads" in txt(X) and len(i) == len(c) and float(np.abs(z.diff() - c.diff()).max()) < 1e-6, "Databento, single contracts: rolled by volume, every daily change right, spreads skipped")
        y, _ = dbento("GC"); X = imp(("db.csv", lambda p: y[y["symbol"] == "GC.n.0"].to_csv(p, index=False))); ok("GC" not in X["daily"] and "GC.n.1" in txt(X), "Databento without the second symbol: refused, says what is missing")
        X = imp(("x.csv.zst", lambda p: open(p, "wb").write(b"(\xb5/\xfd"))); ok("compression" in txt(X), "Databento packed file: says how to download it")
        n2 = b[b["time"] >= 1773500000].copy(); n1 = b[b["time"] < 1773500000 // 86400 * 86400 + 86400].copy(); cutd = 1773500000 // 86400 * 86400 + 86400; n2 = b[b["time"] >= cutd - 86400 * 2].assign(**{c: lambda q, c=c: q[c] + 30. for c in ("open", "high", "low", "close")})
        m = pd.concat([n1[n1["time"] < cutd].assign(symbol="GC.n.0", instrument_id=1), n2.assign(symbol=np.where(n2["time"] >= cutd, "GC.n.0", "GC.n.1"), instrument_id=2)]); m["ts_event"] = pd.to_datetime(m.pop("time"), unit="s").dt.strftime("%Y-%m-%dT%H:%M:%S.000000000Z")
        X = imp(("glbx.ohlcv-1m.csv", lambda p: m.to_csv(p, index=False))); f = X["minute"]["GC"]; ok(len(f) == len(b) // 5 and np.allclose(f["close"], b["close"].to_numpy()[4::5] + 30, atol=1e-6), "Databento minutes: one roll taken out, nothing lost")
        # the same as raw contracts (ts_event, open, high, low, close, volume, symbol only): both months trade every minute, the busier one is held from the day after it takes over
        t = pd.date_range("2026-01-05 14:00", periods=300, freq="min"); D_ = pd.bdate_range("2026-01-05", periods=8); T_ = pd.DatetimeIndex([d + (u - t[0].normalize()) for d in D_ for u in t]); w = np.cumsum(np.random.default_rng(5).normal(0, .3, len(T_))).round(1) + 4400.; day = np.repeat(np.arange(8), 300)
        leg = lambda sym, add, vol: pd.DataFrame({"ts_event": T_.strftime("%Y-%m-%dT%H:%M:%S.000000000Z"), "open": w + add, "high": w + add + .2, "low": w + add - .2, "close": w + add, "volume": vol, "symbol": sym})
        m = pd.concat([leg("GCG6", 0., np.where(day < 4, 90, 10)), leg("GCJ6", 30., np.where(day < 4, 10, 90)), leg("GCG6-GCJ6", -4370., np.full(len(T_), 5))]).sort_values("ts_event", kind="stable")
        X = imp(("glbx-parent.ohlcv-1m.csv", lambda p: m.to_csv(p, index=False))); f = X["minute"]["GC"]; ok(len(f) == len(T_) // 5 and np.allclose(f["close"], w[4::5] + 30, atol=1e-6), "Databento minutes, single contracts side by side: the busier month held, the 30-point roll gap gone, spreads skipped")
        # the files as the PC's one-click export leaves them: bulk answers -> export_all.hist_collect -> GC_02-26_1m.csv -> here (the .sig marks beside them are no price files)
        from types import SimpleNamespace; from tools import export_all as EX
        nt_, gd = os.path.join(tmp, "nt"), os.path.join(tmp, "nt_hist_gc"); bk = os.path.join(nt_, "le_chronos", "bulk"); os.makedirs(bk); sec_ = (T_ - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1); LN = ["GC 04-26,2026-01-01,2026-01-14", "GC 02-26,2026-01-01,2026-01-14"]
        for ln, add, vol in ((LN[0], 30., np.where(day < 4, 10, 90)), (LN[1], 0., np.where(day < 4, 90, 10))):
            pd.DataFrame({"time": sec_, "open": w + add, "high": w + add + .2, "low": w + add - .2, "close": w + add, "volume": vol}).to_csv(os.path.join(bk, EX.answer_base(ln) + ".csv"), index=False)
        rep_ = EX.hist_collect(SimpleNamespace(nt=nt_, hist_nq=gd, hist_es=gd), LN); X = I.load([gd], os.path.join(tmp, "wx")); f = X["minute"].get("GC")
        ok(rep_["GC 02-26"]["bars"] == len(T_) and f is not None and len(f) == len(T_) // 5 and np.allclose(f["close"], w[4::5] + 30, atol=1e-6) and not X["private"] and all(o_ for o_, *_ in X["notes"]), "the PC export's own gold files: read as they come out, one roll taken out to the cent")
        # rolls: ignoring them must hurt, taking them out must not (same true prices, gap 0.4% a month)
        d1, d2 = (T.Panel({"GC": x}, pv={"GC": 10.}) for x in pair("GC")); ok(abs(d2.cum[-1, 0] - d1.cum[-1, 0]) > 1000, "a file with the rolls inside shows a different profit from holding (that is why it gets no verdict)")
        x = adj["close"] - 9000.; y = T.Panel({"GC": adj}), T.Panel({"GC": adj.assign(open=adj["open"] - 9000, close=x)}); ok(np.allclose(T.targets(y[0]), T.targets(y[1])), "prices below zero change nothing: only price changes are used")
        cut = {k: walk(k, 1) for k in ("GC", "CL")}; P = T.Panel(cut); Q = T.targets(P); P2 = T.Panel({k: f.iloc[:-400] for k, f in cut.items()}); Q2 = T.targets(P2); m = P2.mend[-1]; ok(np.allclose(Q[:m], Q2[:m]), "no look-ahead: cutting the last 400 days off changes no earlier position")
        # the whole command
        quiet = []
        def whole(seed, trend):
            d = os.path.join(tmp, f"all{seed}{trend}"); os.makedirs(d)
            for m in ALL: tv(walk(m.key, seed, trend=trend), os.path.join(d, f"{m.tv.replace(':', '_DL_')}, 1D.csv"))
            return RUN.run([d], os.path.join(tmp, "o.json"), use_own=False, log=lambda s="": quiet.append(s))
        G, W = whole(1, 1.2), whole(2, 0.); ok(G["A1"]["verdict"] == "PASS", f"12 made-up files with a planted trend: {G['A1']['verdict']} (t {G['A1']['stats']['t']})"); ok(W["A1"]["verdict"] != "PASS", f"12 random walks: {W['A1']['verdict']} (t {W['A1']['stats']['t']})")
        ok(any("Smallest honest size" in s for s in quiet) and any(s.startswith("\nVERDICT") for s in quiet), "ends with the money table and a verdict")
        r = RUN.run([os.path.join(tmp, "nothing")], None, use_own=False, log=quiet.append); ok(not r["verdict"] and "NOTHING TO TEST" in quiet[-2], "nothing dropped: says so, no crash")
        s = 0
        for i in range(24):
            data = {m.key: walk(m.key, 100 + i) for m in ALL}; s += T.judge(T.Panel(data), n_twins=200)["verdict"] == "PASS"
        ok(s <= 3, f"24 more sets of random walks: {s} slipped through")
        # the day engine
        f = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")); f = f[f["time"] < 1798174800]; B = D.Days(f, 570, 960, .25, 10.); W = D.noise(B); t = D.table(B, W, 2., 1.9)
        ok(len(W) == 1449 and t["all"]["net"] == 17264 and D.table(B, W, 2., 1.9, 8, 4)["all"]["net"] == 13195, f"noise area on NQ = research/noise27: {len(W)} trades, ${t['all']['net']:,}")
        for tr in (0., 1.): 
            v = D.verdicts([D.one((daybars(tr, 4), DAY["GC"], 1., rule, 100)) for rule in ("noise", "orb")]); ok((v[0]["verdict"] == "ALIVE") == bool(tr), f"gold by day, {'planted day trends' if tr else 'random walk'}: noise area {v[0]['verdict']} (${v[0]['fills']['4/2']['all']['net']:,}), opening range {v[1]['verdict']}")
    finally: shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(R)}/{len(R)} passed"); return 0 if all(R) else 1


def daybars(trend, seed):
    """Made-up gold 5-minute day sessions 2021-2026; trend: one drift for the whole session."""
    r = np.random.default_rng(seed); d = pd.bdate_range("2021-01-04", "2026-12-23"); nb = 62; e = r.standard_normal((len(d), nb)) * 1.2 + trend * .5 * r.choice([-1, 1], (len(d), 1))
    c = 4000 + np.cumsum(e.ravel()).reshape(e.shape); c -= (c[:, -1:] - 4000) * 0; o = c - e; w = abs(r.standard_normal((2, *e.shape))) * .4
    t0 = np.array([int(x.timestamp()) for x in (d + pd.Timedelta(hours=8, minutes=20)).tz_localize("America/New_York")]); q = lambda a: np.round(a, 1).ravel()
    return pd.DataFrame({"time": (t0[:, None] + 300 * np.arange(nb)).ravel(), "open": q(o), "high": q(np.maximum(o, c) + w[0]), "low": q(np.minimum(o, c) - w[1]), "close": q(c), "volume": 100})


if __name__ == "__main__":
    sys.exit(main())
