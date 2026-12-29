"""Bars per contract (NinjaTrader through nt.py, or Databento's files) -> our own format, the same way our own bars were made, plus the check against our own Oct-Dec 2021 bars.

    python -X utf8 clean.py              # Databento: reads <OLDYEARS_DATA>/raw, writes <OLDYEARS_DATA>/root (a folder laid out like the repo, outside git)

What it does: 1-minute bars per contract -> New York session clock (18:00-17:00, nothing at 17:00-17:59) -> front contract until Monday 18:00 of expiry week -> the gap in POINTS, measured on the minutes both
contracts traded on that Monday's cash session -> older bars moved by the sum of later gaps (as data/NQ_5m.csv) -> 5-minute bars. The raw price is adjusted minus the later gaps, and is checked to come back exactly."""
import datetime as dt, io, json, os, shutil, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from rules import HERE, REPO, make_root, sha

OUT = os.environ.get("OLDYEARS_DATA", os.path.expanduser("~/oldyears_data")); NYT = "America/New_York"; COL = ["open", "high", "low", "close"]
OWN_FIRST, OVER = 1634508000, ("2021-10-18", "2021-12-31")                                          # our first bar: Sun 2021-10-17 18:00 NY


def tidy(x, bad=None):
    """one contract's minutes: broken, doubled and outside-session bars out, prices on the tick"""
    bad = {} if bad is None else bad; n = len(x)
    if (x.time % 60).any(): raise SystemExit("STOP: bar times off the minute")
    off = ((x[COL] / .25 - (x[COL] / .25).round()).abs() > 1e-6).any(axis=1); odd = (x.low <= 0) | (x.high < x[["open", "close", "low"]].max(axis=1)) | (x.low > x[["open", "close"]].min(axis=1)); bad["broken_bars"] = int((odd | off).sum()); x = x[~(odd | off)]
    dup = x.duplicated("time"); bad["double_minutes"] = int(dup.sum()); x = x[~dup].sort_values("time"); x[COL] = (x[COL] / .25).round() * .25
    et = pd.to_datetime(x.time, unit="s", utc=True).dt.tz_convert(NYT); mod = et.dt.hour * 60 + et.dt.minute; wd = et.dt.weekday; shut = ((mod >= 1020) & (mod < 1080)) | (wd == 5) | ((wd == 6) & (mod < 1080)) | ((wd == 4) & (mod >= 1080)); bad["outside_session"] = int(shut.sum())
    return x[~shut].reset_index(drop=True), dict(rows=n, **bad)


def read_file(p):
    """one Databento csv (.zst or plain; raw integers or pretty numbers) -> time (s), OHLCV, plus what was wrong with it"""
    if p.endswith(".zst"):
        import zstandard; raw = io.BytesIO(zstandard.ZstdDecompressor().stream_reader(open(p, "rb")).read())
    else: raw = p
    d = pd.read_csv(raw); t = d["ts_event"]; t = (t // 10 ** 9).astype("int64") if pd.api.types.is_integer_dtype(t) else pd.to_datetime(t, utc=True).astype("datetime64[s, UTC]").astype("int64")
    x = pd.DataFrame({"time": t}); x[COL] = d[COL].to_numpy(float) * (1e-9 if pd.api.types.is_integer_dtype(d["open"]) else 1.0); x["volume"] = d["volume"].to_numpy("int64")
    if "rtype" in d and not (d.rtype == 33).all(): raise SystemExit(f"STOP: {p} holds records that are not 1-minute bars")
    return tidy(x)


def one(a): return read_file(a)


def five(x):
    k = x.time // 300 * 300; g = x.groupby(k, sort=True); return pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), volume=g.volume.sum())).rename_axis("time").reset_index()


def build(sym, W, files, root):
    """stitch the contracts of one market, back-adjust in points, write data/<sym>_{1m,5m}.csv and <sym>_rolls.json"""
    sec = lambda s: int(pd.Timestamp(s, tz="UTC").timestamp()); parts, rolls, notes = [], [], []
    for i, w in enumerate(W):
        x = files[w["file"]][0]; a = sec(W[i - 1]["switch"]) if i else 0; z = sec(w["switch"]); parts.append(x[(x.time >= a) & (x.time < z)])
        if not len(parts[-1]): raise SystemExit(f"STOP: no bars for {w['contract']} while it was the front contract")
        if i + 1 < len(W):
            y = files[W[i + 1]["file"]][0]; b = x.merge(y, on="time", suffixes=("", "_n")); b = b[(b.time < z) & (b.time >= z - 86400)]; et = pd.to_datetime(b.time, unit="s", utc=True).dt.tz_convert(NYT); mod = et.dt.hour * 60 + et.dt.minute; c = b[(mod >= 570) & (mod < 960)]
            if len(c) < 60: c = b; notes.append(f"{w['contract']}: gap from {len(c)} shared minutes (few in the cash session)")
            if len(c) < 20: raise SystemExit(f"STOP: only {len(c)} shared minutes at the change {w['contract']} -> {W[i + 1]['contract']}")
            df = c.close_n - c.close; rolls.append({"from": w["contract"], "to": W[i + 1]["contract"], "switch_t": z, "switch_et": str(pd.Timestamp(z, unit="s", tz="UTC").tz_convert(NYT)), "gap": float(round(df.median() / .25) * .25), "method": "same_minutes", "shared_minutes": len(c), "spread_p10_p90": [float(df.quantile(.1)), float(df.quantile(.9))]})
    raw = pd.concat(parts, ignore_index=True); assert raw.time.is_monotonic_increasing and not raw.time.duplicated().any()
    st = np.array([r["switch_t"] for r in rolls]); later = np.r_[np.cumsum([r["gap"] for r in rolls][::-1])[::-1], 0.0]; add = later[np.searchsorted(st, raw.time.to_numpy(), side="right")]; adj = raw.copy(); adj[COL] = raw[COL].to_numpy() + add[:, None]
    f5 = five(adj); back = f5[COL].to_numpy() - later[np.searchsorted(st, f5.time.to_numpy(), side="right")][:, None]; assert np.array_equal(back, five(raw)[COL].to_numpy()), "raw prices do not come back"
    fm = lambda d, p: d.to_csv(p, index=False, lineterminator="\n"); D = os.path.join(root, "data"); fm(adj, f"{D}/{sym}_1m.csv"); fm(f5, f"{D}/{sym}_5m.csv")
    json.dump(dict(sym=sym, anchor=W[-1]["contract"], method="additive back-adjustment in points anchored to the newest contract here: bars before switch_t carry +gap (cumulative). Raw price = adjusted - sum(gap of rolls with switch_t later than the bar).", rolls=rolls), open(f"{D}/{sym}_rolls.json", "w"), indent=1)
    et = pd.to_datetime(f5.time, unit="s", utc=True).dt.tz_convert(NYT); mod = et.dt.hour * 60 + et.dt.minute; q = (mod >= 570) & (mod < 960); n = pd.Series(1, index=et[q].dt.date).groupby(level=0).sum(); yr = pd.to_datetime(n.index).year
    return dict(bars_1m=len(adj), bars_5m=len(f5), notes=notes, sum_of_gaps=float(later[0]), lowest_adjusted=float(adj.low.min()), sessions_by_year={int(y): dict(full=int((n[yr == y] == 78).sum()), other=int((n[yr == y] != 78).sum())) for y in sorted(set(yr))}, full=int((n == 78).sum()))


# ---------------------------------------------------------------- Oct-Dec 2021: their bars against ours
def unadjust(p5, prolls):
    d = pd.read_csv(p5); r = sorted(json.load(open(prolls))["rolls"], key=lambda r: r["switch_t"]); st = np.array([x["switch_t"] for x in r]); later = np.r_[np.cumsum([x["gap"] for x in r][::-1])[::-1], 0.0]; d[COL] = d[COL].to_numpy() - later[np.searchsorted(st, d.time.to_numpy(), side="right")][:, None]; return d


def overlap(root, own5=None, ownr=None):
    """bar by bar on raw prices, then the 12 rules on both sets of bars. Limits are in PREREG.md."""
    own5 = own5 or os.path.join(REPO, "data", "NQ_5m.csv"); ownr = ownr or os.path.join(REPO, "data", "NQ_rolls.json"); a = unadjust(own5, ownr); b = unadjust(f"{root}/data/NQ_5m.csv", f"{root}/data/NQ_rolls.json"); hi = int(pd.Timestamp("2021-12-31 17:00", tz=NYT).timestamp())
    a, b = (x[(x.time >= OWN_FIRST) & (x.time < hi)] for x in (a, b)); m = a.merge(b, on="time", how="outer", suffixes=("", "_d"), indicator=True); et = pd.to_datetime(m.time, unit="s", utc=True).dt.tz_convert(NYT); mod = et.dt.hour * 60 + et.dt.minute; out = {}
    for n, q in (("cash session", (mod >= 570) & (mod < 960)), ("all hours", mod >= 0)):
        x = m[q]; y = x[x._merge == "both"]; df = np.abs(y[COL].to_numpy() - y[[c + "_d" for c in COL]].to_numpy())
        out[n] = dict(bars_ours=int((x._merge != "right_only").sum()), bars_theirs=int((x._merge != "left_only").sum()), in_both_pct=round(100 * len(y) / max(1, len(x)), 2), same_to_the_tick_pct={c: round(100 * float((df[:, i] == 0).mean()), 2) for i, c in enumerate(COL)}, within_1_tick_pct={c: round(100 * float((df[:, i] <= .25).mean()), 2) for i, c in enumerate(COL)}, biggest_difference=float(df.max()) if len(df) else None, volume_ratio_median=round(float((y.volume_d / y.volume.clip(lower=1)).median()), 3))
    c = out["cash session"]; out["bars_ok"] = bool(c["in_both_pct"] >= 99.5 and min(c["within_1_tick_pct"].values()) >= 97 and .95 <= c["volume_ratio_median"] <= 1.05)
    # the rules on both sets, same days, same news file
    tmp = [os.path.join(root, "overlap", n) for n in ("ours", "theirs")]
    for d, x, sw in zip(tmp, (a, b), (ownr, f"{root}/data/NQ_rolls.json")):
        shutil.rmtree(d, ignore_errors=True); make_root(d); g = [r for r in json.load(open(sw))["rolls"] if OWN_FIRST < r["switch_t"] < hi]; s = np.array([r["switch_t"] for r in g]); later = np.r_[np.cumsum([r["gap"] for r in g][::-1])[::-1], 0.0]; x = x.copy()
        x[COL] = x[COL].to_numpy() + later[np.searchsorted(s, x.time.to_numpy(), side="right")][:, None]; x.to_csv(f"{d}/data/NQ_5m.csv", index=False); json.dump(dict(rolls=g), open(f"{d}/data/NQ_rolls.json", "w")); shutil.copyfile(os.path.join(REPO, "data", "news", "events.csv"), f"{d}/data/news/events.csv")
    import subprocess; code = "import sys,json;sys.path.insert(0,%r);from rules import *;R=Rules(sys.argv[1],ref=266.);T_=R.all(SINGLE);print(json.dumps([[r,t['day'],t['t_in'],t['side'],round(usd(t),2)] for r in SINGLE for t in T_[r]]))" % HERE
    A, B = ({(r, d, t, s): u for r, d, t, s, u in json.loads(p.communicate()[0].splitlines()[-1])} for p in [subprocess.Popen([sys.executable, "-X", "utf8", "-c", code, d], stdout=subprocess.PIPE, text=True) for d in tmp]); both = set(A) & set(B); big = max(1, len(set(A) | set(B)))
    out["trades"] = dict(ours=len(A), theirs=len(B), same=len(both), same_pct=round(100 * len(both) / big, 1), median_dollar_difference=round(float(np.median([abs(A[k] - B[k]) for k in both])), 2) if both else None, usd_ours=round(sum(A.values())), usd_theirs=round(sum(B.values())), by_rule={r: [sum(k[0] == r for k in A), sum(k[0] == r for k in B), sum(k[0] == r for k in both)] for r in sorted({k[0] for k in A})})
    out["trades_ok"] = bool(len(A) >= 50 and out["trades"]["same_pct"] >= 90); out["ok"] = out["bars_ok"] and out["trades_ok"]; return out


def finish(J, W, files, root, own5=None, ownr=None):
    """stitch, news days, the overlap check, meta.json"""
    J["input"] = {k: sum(v[1][k] for v in files.values()) for k in ("rows", "broken_bars", "double_minutes", "outside_session")}
    for s in sorted({w["sym"] for w in W}, reverse=True): J[s] = build(s, [w for w in W if w["sym"] == s], files, root)
    shutil.copyfile(os.path.join(HERE, "events_2010_2021.csv"), f"{root}/data/news/events.csv"); J["sha256_5m"] = sha(f"{root}/data/NQ_5m.csv")
    if J["input"]["broken_bars"] > 1e-4 * J["input"]["rows"]: raise SystemExit(f"STOP: {J['input']['broken_bars']} broken bars")
    days = len(pd.bdate_range(W[0]["start"][:10], "2021-12-31")); J["enough_sessions"] = J["NQ"]["full"] >= .93 * days; J["overlap"] = overlap(root, own5, ownr); J["overlap"]["ok"] = J["overlap"]["ok"] and J["enough_sessions"]; json.dump(J, open(f"{root}/data/meta.json", "w"), indent=1, default=float)
    o = J["overlap"]; c = o["cash session"]; print(f"CLEAN  {J['input']['rows']:,} minute bars in, NQ {J['NQ']['full']:,} full sessions, gaps add up to {J['NQ']['sum_of_gaps']:+.2f} points; dropped {J['input']['broken_bars']} broken, {J['input']['double_minutes']} double, {J['input']['outside_session']} outside the session")
    print(f"CHECK  Oct-Dec 2021 against our own bars: {c['in_both_pct']}% of cash-session bars in both, within 1 tick {c['within_1_tick_pct']}, volume x{c['volume_ratio_median']}; the rules give {o['trades']['same']} of {o['trades']['ours']} trades the same ({o['trades']['same_pct']}%) -> {'OK' if o['ok'] else 'STOP: no reading'}"); return J


def main(src=OUT, own5=None, ownr=None):
    raw, root = os.path.join(src, "raw"), os.path.join(src, "root"); M = json.load(open(os.path.join(raw, "manifest.json"))); shutil.rmtree(root, ignore_errors=True); make_root(root); L = json.load(open(os.path.join(raw, "ledger.json")))
    for w in M["windows"]:
        if sha(os.path.join(raw, w["file"])) != L[w["file"].split(".csv")[0]]["sha256"]: raise SystemExit(f"STOP: {w['file']} changed since the download")
    names = [w["file"] for w in M["windows"]]
    with ProcessPoolExecutor(4) as p: files = dict(zip(names, p.map(one, [os.path.join(raw, n) for n in names], chunksize=4)))
    return finish(dict(kind=M["kind"], plan=M["plan"], bad_days=M["bad_days"]), M["windows"], files, root, own5, ownr)


if __name__ == "__main__": main()
