"""Reads whatever price files the owner drops: TradingView CSVs (any name, UNIX / ms / ISO time, with or without volume, extra columns, many
files, zips) and NinjaTrader minute text files. Recognises the market by name AND by price, repairs what is safe to repair, refuses what is
not, and says everything in plain words. Nothing is ever guessed silently. load(paths, work) -> dict(daily, minute, notes)."""
import contextlib
import io
import json
import os
import re
import zipfile

import numpy as np
import pandas as pd

import db
from specs import ALIAS, BY

HERE = os.path.dirname(os.path.abspath(__file__))
REF = {k: pd.Series({int(y): p for y, p in v.items()}) for k, v in json.load(open(os.path.join(HERE, "ref_levels.json"))).items()}
# how far a RAW file may sit from the public yearly averages, and from where on it must be an adjusted one (grains: export prices, noisy)
RAW, ADJ = {"ZC": .10, "ZS": .10, "ZN": .045, "ES": .03, "NQ": .03}, {"ZC": .16, "ZS": .16, "ZN": .08, "ES": .05, "NQ": .05}
FX = ("6E", "6J", "6B")
MONTHS = "FGHJKMNQUVXZ"


class Bad(ValueError):
    pass


def files(paths):
    """[(name, bytes)] of every csv / txt under the paths (folders and zips opened)."""
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += files([os.path.join(p, f) for f in sorted(os.listdir(p)) if not f.startswith((".", "_"))])
        elif p.lower().endswith(".zip"):
            with zipfile.ZipFile(p) as z:
                out += [(os.path.basename(i.filename), z.read(i)) for i in z.infolist() if i.filename.lower().endswith((".csv", ".txt")) and "__MACOSX" not in i.filename
                        and i.file_size < 2e9]
        elif p.lower().endswith((".csv", ".txt")):
            with open(p, "rb") as fh: out.append((os.path.basename(p), fh.read()))
        elif p.lower().endswith(".zst"): out.append((os.path.basename(p), b"ZST"))
        elif p.lower().endswith((".sig", ".tmp")): pass                       # the export's own marks beside its files
        elif os.path.exists(p): out.append((os.path.basename(p), None))
        else: out.append((os.path.basename(p), b""))
    return out


def root_of(name):
    """(market or None, contract code or None, words when the name is a market we do not test)."""
    s = re.sub(r"\.(csv|txt)$", "", name, flags=re.I).upper()
    m = re.search(r"(?<![A-Z0-9])([A-Z0-9]{1,4})\s+(\d\d|##)-(\d\d|##)", s)                      # NinjaTrader: MGC 02-27 / GC ##-##
    if m: return ALIAS.get(m[1]), (None if "#" in m[2] + m[3] else (m[2], m[3])), None if m[1] in ALIAS else m[1]
    keys = "|".join(sorted(ALIAS, key=len, reverse=True))
    m = re.search(rf"(?<![A-Z0-9])({keys})([12])!?(?![0-9A-Z])", s)                              # COMEX_DL_GC1!, 1D
    if m: return (ALIAS[m[1]], None, None) if m[2] == "1" else (None, None, f"{m[1]}2! (the SECOND contract; {m[1]}1! is needed)")
    m = re.search(rf"(?<![A-Z0-9])({keys})([{MONTHS}])(20)?(\d\d)(?![0-9A-Z])", s)                # one single contract
    if m: return None, None, f"{m[1]}{m[2]}{m[4]} (one single contract; the endless one, {m[1]}1!, is needed)"
    m = re.search(r"(?<![A-Z0-9])([A-Z0-9]{1,4})1!", s)
    if m: return None, None, m[1] + "1!"
    m = re.search(rf"(?<![A-Z0-9])({keys})(?![A-Z0-9])", s)
    return (ALIAS[m[1]] if m else None), None, None


def read(name, raw):
    """-> (kind 'tv' | 'nt' | 'ntday', frame) ; Bad with a plain reason."""
    if raw is None: raise Bad("is not a .csv or .txt file (a picture or another kind)")
    if raw == b"ZST": raise Bad("is packed as .zst: download it again with compression 'none' or 'zip'")
    if not raw.strip(): raise Bad("is empty or was not found")
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    txt = raw.decode(enc, errors="replace"); first = txt.lstrip().split("\n", 1)[0].strip()
    if re.match(r"^\d{8}( \d{6})?;", first):
        try: f = pd.read_csv(io.StringIO(txt), sep=";", header=None, names=["dt", "open", "high", "low", "close", "volume"], dtype={"dt": str})
        except pd.errors.ParserError: raise Bad("is damaged (rows of different length)")
        for c in f.columns[1:]: f[c] = pd.to_numeric(f[c], errors="coerce")
        if len(first.split(";")[0]) == 8:
            f["time"] = pd.to_datetime(f.pop("dt"), format="%Y%m%d", errors="coerce"); return "ntday", f
        return "nt", f
    if first.startswith("<"): raise Bad("is a web page, not price data")
    sep = ";" if first.count(";") > first.count(",") else "\t" if first.count("\t") > first.count(",") else ","
    try: f = pd.read_csv(io.StringIO(txt), sep=sep)
    except (pd.errors.ParserError, pd.errors.EmptyDataError): raise Bad("is damaged (cannot be read as a table)")
    f.columns = [str(c).strip().lower() for c in f.columns]; f = f.loc[:, ~f.columns.duplicated()]
    if db.is_db(f.columns): return "db", f
    t = next((c for c in ("time", "date", "datetime", "timestamp") if c in f), None)
    miss = [c for c in ("open", "high", "low", "close") if c not in f]
    if t is None or miss: raise Bad("has no " + ", ".join((["time"] if t is None else []) + miss) + " column: in TradingView the chart must be plain candles, then export again")
    out = pd.DataFrame({c: pd.to_numeric(f[c], errors="coerce") if f[c].dtype != object and not isinstance(f[c].dtype, pd.StringDtype) else pd.to_numeric(f[c].astype(str).str.replace(",", ""), errors="coerce")
                        for c in ("open", "high", "low", "close")})
    out["volume"] = pd.to_numeric(f["volume"], errors="coerce").fillna(0) if "volume" in f else 0.
    x = pd.to_numeric(f[t], errors="coerce")
    if x.notna().mean() > .9:                                              # seconds or milliseconds since 1970
        out["time"] = pd.to_datetime(x / (1000 if x.abs().median() > 1e11 else 1), unit="s", errors="coerce")
    else: out["time"] = pd.to_datetime(f[t].astype(str), utc=True, format="ISO8601", errors="coerce").dt.tz_localize(None)
    if out["time"].isna().mean() > .1: raise Bad("has dates that cannot be read: in the export window choose UNIX timestamp or ISO time")
    return "tv", out


def fit(close_by_year, k):
    """File price / public yearly average in the newest shared year (older years of an adjusted file are allowed to be far off)."""
    r = (close_by_year / REF[k]).dropna(); return float(r.iloc[-1]) if len(r) else None


def off(r, k):
    """Too far from the public price to be this market (gas moves far within a year, and its adjusted prices with it)."""
    return r <= 0 or abs(np.log(r)) > {"NG": .75, "CL": .40}.get(k, .30)


def is_adjusted(f, k):
    """'raw' | 'adjusted' | 'unclear': old years against the public averages (PREREG addendum 1 d)."""
    y = f["close"].groupby(f.index.year); y = y.mean()[y.size() > 120]; r = (y / REF[k]).dropna(); old = r[r.index <= f.index[-1].year - 3]
    if len(old) < 2: return "unclear"
    x = float((old / r.iloc[-2:].median() - 1).abs().median()) if k in ("ZC", "ZS") else float((old - 1).abs().median())
    return "raw" if x < RAW.get(k, .025) else "adjusted" if x > ADJ.get(k, .045) else "unclear"


def daily(name, f, k, say):
    """Clean one daily table -> frame by trading date (18:00 New York starts the next day)."""
    m = BY[k]; n0 = len(f); f = f.dropna(subset=["time", "open", "high", "low", "close"])
    if len(f) < n0: say(f"{n0 - len(f)} rows without a full price left out")
    if not f["time"].is_monotonic_increasing: say("rows were not in time order: sorted"); f = f.sort_values("time", kind="stable")
    et = f["time"].dt.tz_localize("UTC").dt.tz_convert("America/New_York") + pd.Timedelta(hours=6); f = f.assign(d=et.dt.normalize().dt.tz_localize(None))
    dup = f.duplicated("d", keep=False)
    if dup.any():
        g = f[dup].groupby("d")["close"]; off = int(((g.max() - g.min()) > 1.5 * m.tick).sum())
        if off > 5: raise Bad(f"has {off} days that appear twice with different prices: two different charts are mixed in it. Export it again")
        say(f"{int(f.duplicated('d').sum())} days appeared twice: kept once"); f = f.drop_duplicates("d", keep="last")
    f = f.set_index("d")[["open", "high", "low", "close", "volume"]].astype(float); f.index.name = "date"
    wk = f.index.dayofweek >= 5
    if wk.any():
        if wk.mean() > .02: raise Bad(f"has {int(wk.sum())} weekend days: this is not a futures day chart")
        say(f"{int(wk.sum())} weekend rows left out"); f = f[~wk]
    today = (pd.Timestamp.now(tz="America/New_York") + pd.Timedelta(hours=6)).normalize().tz_localize(None); now = pd.Timestamp.now(tz="America/New_York")
    if len(f) and f.index[-1] >= today and now.hour != 17: f = f[f.index < today]                  # today's candle is not finished
    bad = (f["high"] + 1e-9 < f[["open", "close"]].max(axis=1)) | (f["low"] - 1e-9 > f[["open", "close"]].min(axis=1))
    if bad.mean() > .01: raise Bad(f"has {int(bad.sum())} candles with the high below the close or the low above it: damaged file")
    if bad.any(): say(f"{int(bad.sum())} candles with impossible highs / lows (only open and close are used)")
    return f


def health(f, k, say):
    m = BY[k]; days = pd.bdate_range(f.index[0], f.index[-1]); cover = len(f) / max(1, len(days)); gap = pd.Series(np.busday_count(f.index[:-1].values.astype("M8[D]"), f.index[1:].values.astype("M8[D]")), index=f.index[1:])
    big = gap[gap > 5]
    if len(big): say(f"holes: " + ", ".join(f"{int(g) - 1} trading days before {d.date()}" for d, g in big.nlargest(3).items()) + (f" and {len(big) - 3} more" if len(big) > 3 else ""))
    if cover < .93: say(f"only {100 * cover:.0f} of 100 weekdays are there")
    dc = f["close"].diff(); z = (dc.abs() / dc.rolling(60).std().shift(1)).iloc[61:]; j = z[z > 12]
    if len(j): say(f"{len(j)} very big one-day jumps, kept, worth a look: " + ", ".join(str(d.date()) for d in j.nlargest(3).index))
    flat = float((dc == 0).mean())
    if flat > .15: say(f"{100 * flat:.0f} of 100 days did not move at all: thin or wrong chart")
    late = np.busday_count(f.index[-1].date(), pd.Timestamp.now().date())
    if late > 7: say(f"ends {f.index[-1].date()}: old export")
    yrs = (f.index[-1] - f.index[0]).days / 365.25
    if yrs < 13.3: say(f"only {yrs:.1f} years: scroll the chart further left before the export (14 or more wanted)")


def by_price(f):
    """The one market whose public prices fit (for files without a usable name), else None."""
    y = f["close"].groupby(f.index.year).mean(); s = []
    for k in REF:
        r = (y / REF[k]).dropna().iloc[-1:]
        if len(r): s.append((float(np.abs(np.log(r.clip(lower=1e-9))).median()), k))
    s.sort(); return s[0][1] if s and s[0][0] < (.12 if s[0][1] in ("ZC", "ZS") else .05) and (len(s) < 2 or s[1][0] > .2) else None


def load(paths, work, log=print):
    """Everything dropped -> daily frames (one per market, best file wins), 5-minute frames for the day test, and the notes."""
    from importlib.util import module_from_spec, spec_from_file_location
    notes, day, mins, nt, dbs, one = [], {}, {}, {}, [], []

    def note(name, text, ok=True): notes.append((ok, name, text))
    seen = set()
    for name, raw in files(paths):
        key = hash(raw)
        if raw and key in seen: note(name, "is the same file twice: used once"); continue
        seen.add(key); k, contract, other = root_of(name)
        try:
            kind, f = read(name, raw)
            if other and kind != "db": raise Bad(f"is {other}: not one of the 12 markets of this test")
            if kind == "db": dbs.append((name, f)); continue
            m = re.match(r"([A-Z0-9]{1,4})_(\d\d)-(\d\d)_1M\b", name.upper())      # the PC's one-click export (tools/export_all.py): one raw contract per file, GC_02-27_1m.csv
            if m and k and 1 <= int(m[2]) <= 12:
                f = f.dropna(subset=["time"]); one.append((name, f.assign(ts_event=f["time"].astype("datetime64[ns]").astype("int64"), symbol=f"{k}{MONTHS[int(m[2]) - 1]}{m[3]}"))); continue
            if kind == "nt":
                if k is None: raise Bad("is a NinjaTrader file, but its name does not say the market (keep the name NinjaTrader gives, like MGC ##-##.Last.txt)")
                nt.setdefault(k, []).append((name, contract, raw)); continue
            t = f["time"].dropna().drop_duplicates().sort_values(); step = t.diff().dt.total_seconds().median() if len(t) > 2 else np.nan
            if not step == step: raise Bad("has almost no rows")
            if step < 80000:
                if k is None: raise Bad("is an intraday chart and its name does not say the market")
                if step > 301: raise Bad(f"is a {step / 60:.0f}-minute chart: set the chart to 1D for the slow test")
                mins.setdefault(k, []).append((name, f)); continue
            if step > 100000: raise Bad("is a weekly or monthly chart: set the chart to 1D and export again")
            my = []; f2 = daily(name, f, k or "NQ", my.append)
            if k is None:
                k = by_price(f2)
                if k is None: raise Bad("does not say which market it is, and the prices fit none of the 12 clearly: rename it to the symbol, like GC1!.csv")
                my.append(f"no market in the name: the prices say {BY[k].name}")
            day.setdefault(k, []).append((name, f2, my))
        except Bad as e: note(name, str(e), False)
    out, adjusted = {}, {}
    for k, L in day.items():
        W = []
        for name, f2, my in _parts(k, L):                                  # parts of one chart are one chart BEFORE its prices are judged
            try:
                r = fit(f2["close"].groupby(f2.index.year).mean(), k)
                if r is not None:
                    s = 10. ** round(np.log10(r)) if r > 0 else 1.
                    if s != 1 and abs(np.log(r / s)) < .2: f2 = f2.assign(**{c: f2[c] / s for c in ("open", "high", "low", "close")}); my.append(f"prices were in another unit: divided by {s:g}"); r /= s
                    if off(r, k) and f2.index[-1].year < pd.Timestamp.now().year - 1: raise Bad(f"is only an old part of {BY[k].name} (ends {f2.index[-1].date()}) and does not join the other files: export once more with today on the chart")
                    if off(r, k): raise Bad(f"says {BY[k].name}, but its prices do not fit {BY[k].name} (about {r:.2f} times the public price): wrong chart?")
                if len(f2) < 60: raise Bad(f"has only {len(f2)} days")
                W.append((name, f2, is_adjusted(f2, k), my))
            except Bad as e: note(name, str(e), False)
        if not W: continue
        L = W; best, state, my = _join(k, L); out[k], adjusted[k] = best, state
        health(best, k, my.append)
        note(", ".join(n for n, *_ in L), f"{BY[k].name}: {len(best):,} days, {best.index[0].date()} to {best.index[-1].date()}, " +
             {"adjusted": "rolls already taken out (B-ADJ on)", "raw": "B-ADJ was OFF: turn it on (blue) and export again", "unclear": "cannot see whether B-ADJ was on"}[state] + ("; " + "; ".join(my) if my else ""), state != "raw")
    if dbs: _databento(dbs, out, adjusted, mins, note)
    if one: _databento(one, out, adjusted, mins, note, "NinjaTrader")
    known = [s for s in adjusted.values() if s != "unclear"]
    for k, s in adjusted.items():
        if s == "unclear" and (k in FX or known and all(x == "adjusted" for x in known) and len(known) >= 3):
            adjusted[k] = "assumed adjusted"
    if nt:
        root = os.path.dirname(os.path.dirname(HERE)); sp = spec_from_file_location("nt_import", os.path.join(root, "tools", "nt_import.py")); NI = module_from_spec(sp); sp.loader.exec_module(NI)
        for k, L in nt.items():
            d = os.path.join(work, "nt", k); os.makedirs(d, exist_ok=True); ps = []
            for f in os.listdir(d):
                if f.endswith((".txt", ".csv", ".json")): os.remove(os.path.join(d, f))
            for name, c, raw in L:
                p = os.path.join(d, f"{k} {c[0]}-{c[1]}.Last.txt" if c else f"{k} ##-##.Last.txt"); open(p, "wb").write(raw); ps.append(p)
            try:
                w = []
                with contextlib.redirect_stdout(io.StringIO()): info = NI.build(k, sorted(set(ps)), d, log=lambda s: w.append(s.strip()) if "NOTE" in s or "WARNING" in s else None)
                f5 = pd.read_csv(os.path.join(d, f"{k}_5m.csv"))
                if info["source_interval_s"] > 300: raise Bad("is not a minute file")
                hol = pd.bdate_range(info["first_day"], info["last_day"]); mins.setdefault(k, []).insert(0, ("NinjaTrader", f5))
                px = f5["close"].groupby(pd.to_datetime(f5["time"], unit="s").dt.year).mean(); r = fit(px, k)
                if r is not None and off(r, k): mins.pop(k); raise Bad(f"says {BY[k].name}, but its prices do not fit {BY[k].name}: wrong instrument?")
                note(", ".join(n for n, *_ in L), f"{BY[k].name} by the minute: {info['sessions']:,} days, {info['first_day']} to {info['last_day']}, {info['kind']}" +
                     (f"; {len(hol) - info['sessions']} weekdays missing" if len(hol) - info["sessions"] > len(hol) * .06 else "") + ("; " + " ".join(w) if w else ""))
            except (Bad, ValueError, KeyError, FileNotFoundError) as e: note(", ".join(n for n, *_ in L), str(e) if isinstance(e, Bad) else f"could not be read as a NinjaTrader minute file ({e})", False)
    M5 = {}
    for k, L in mins.items():
        P = []
        for name, f in L:
            if name not in ("NinjaTrader", "Databento"):
                f = f.dropna(subset=["time", "close"]).copy(); f["time"] = (f["time"] - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)
                y = f["close"].groupby(pd.to_datetime(f["time"], unit="s").dt.year).mean(); r = fit(y, k)
                if r is not None and off(r, k): note(name, f"says {BY[k].name}, but its prices do not fit {BY[k].name}: wrong chart?", False); continue
                note(name, f"{BY[k].name} by the minute from TradingView: {pd.to_datetime(f['time'].min(), unit='s').date()} to {pd.to_datetime(f['time'].max(), unit='s').date()}")
            P.append(f[["time", "open", "high", "low", "close", "volume"]])
            if name in ("NinjaTrader", "Databento"): break                                 # the long file wins; no mixing of two price levels
        if not P: continue
        f = pd.concat(P).sort_values("time").drop_duplicates("time", keep="last"); f["b"] = f["time"] // 300 * 300; g = f.groupby("b")
        M5[k] = pd.DataFrame({"time": g["b"].first(), "open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(), "close": g["close"].last(), "volume": g["volume"].sum()}).reset_index(drop=True)
    return dict(daily=out, adjusted=adjusted, minute=M5, notes=notes, private=bool(dbs))


def _databento(dbs, out, adjusted, mins, note, who="Databento"):
    """Databento tables (raw prices): day and minute bars per market, rolled and adjusted here (db.py). A good TradingView day file stays first."""
    D, M_, skip = [], [], set()
    for name, f in dbs:
        o, s = db.table(f); skip |= set(s)
        if not len(o): note(name, "is a file without any of the 12 markets (is the symbol column there?)", False); continue
        for (k, sym), g in o.groupby(["root", "sym"]):
            st = g["time"].sort_values().diff().dt.total_seconds().median()
            (D if not st < 80000 else M_).append(g)
            if 61 < st < 80000: note(name, f"{sym}: {st / 60:.0f}-minute bars, 1-minute bars are needed", False); M_.pop()
    if skip: note(who, f"{len(skip)} other symbols left out (spreads or markets we do not test), like {sorted(skip)[0]}")
    D, M_ = (pd.concat(x).drop_duplicates(["time", "sym"], keep="last") if x else pd.DataFrame(columns=["root"]) for x in (D, M_))
    for k in BY:
        d, m = D[D["root"] == k], M_[M_["root"] == k]
        try:
            if len(d):
                f, raw, g, miss = db.daily(d); r = fit(raw.groupby(raw.index.year).mean(), k); my = []; s = 1.
                if r is not None:
                    s = 10. ** round(np.log10(r)) if r > 0 else 1.; s = s if s != 1 and abs(np.log(r / s)) < .2 else 1.
                    if s != 1: f[["open", "high", "low", "close"]] /= s; my.append(f"prices were in another unit: divided by {s:g}")
                    if off(r / s, k): raise Bad(f"{BY[k].name}: the prices do not fit {BY[k].name}")
                if miss > max(1, .1 * len(g)): raise Bad(f"{BY[k].name}: {miss} of {len(g)} rolls have no price of the next contract the day before. The second symbol ({k}.n.1) is needed too")
                if miss: my.append(f"{miss} roll measured from the open")
                health(f, k, my.append)
                if adjusted.get(k) == "adjusted": note(who, f"{BY[k].name}: day bars there too, the TradingView file is used")
                else: out[k], adjusted[k] = f, "adjusted"; note(who, f"{BY[k].name}: {len(f):,} days, {f.index[0].date()} to {f.index[-1].date()}, raw prices, {len(g)} rolls taken out here" + ("; " + "; ".join(my) if my else ""))
            if len(m):
                f, g, miss = db.minute(m, d if len(d) else None); y = f["close"].groupby(pd.to_datetime(f["time"], unit="s").dt.year).mean(); r = fit(y, k)
                if r is not None and off(r, k): raise Bad(f"{BY[k].name} by the minute: the prices do not fit {BY[k].name}")
                mins.setdefault(k, []).insert(0, (who, f)); note(who, f"{BY[k].name} by the minute: {pd.to_datetime(f['time'].iloc[0], unit='s').date()} to {pd.to_datetime(f['time'].iloc[-1], unit='s').date()}, {len(g)} rolls taken out here" + (f" ({miss} measured from the open)" if miss else ""))
        except Bad as e: note(who, str(e), False)


def _parts(k, L):
    """Files of one market that carry the same prices where they overlap are parts of one chart: joined, longest first."""
    out = []
    for name, f, my in sorted(L, key=lambda x: -len(x[1])):
        for g in out:
            i = g[1].index.intersection(f.index); d = (g[1]["close"].loc[i] - f["close"].loc[i]).abs() > 2.5 * BY[k].tick
            if len(i) >= 5 and d.mean() < .02:
                more = f.index.difference(g[1].index); g[1] = pd.concat([g[1], f.loc[more]]).sort_index(); g[0] += ", " + name; g[2] += my; break
        else: out.append([name, f, list(my)])
    return out


def _join(k, L):
    """Several charts of one market on different price levels: adjusted beats raw, then the longest; the others are named."""
    rank = {"adjusted": 0, "unclear": 1, "raw": 2}; L = sorted(L, key=lambda x: (rank[x[2]], -len(x[1]))); name, best, state, my = L[0]; my = list(my)
    for n, f, s, m in L[1:]:
        i = best.index.intersection(f.index); d = (best["close"].loc[i] - f["close"].loc[i])
        if s != state and len(i) and abs(float(d.iloc[-1])) <= 2.5 * BY[k].tick:
            my.append(f"{n} is the same market without B-ADJ (used as a check: {int((d.round(6).diff().abs() > 2.5 * BY[k].tick).sum())} rolls seen)")
        else: my.append(f"{n} is on another price level and was left out")
    return best, state, my
