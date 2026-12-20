"""Import TradingView exports of NEW markets (GC1!, CL1!, ZN1!, 6E1!, RTY1!, YM1!; 1m / 5m / 1h) into data/ (paper research).

    python -X utf8 tools/quant/import_markets.py <folder>            # check every export in the folder, then build data/
    python -X utf8 tools/quant/import_markets.py <folder> --check    # only check and print; nothing is written
    python -X utf8 tools/quant/import_markets.py selftest            # the whole chain on a synthetic gold export (temp dir)
    options: --data DIR (default data/), --tz America/New_York (only for exports with time stamps that have no offset)

NQ1! / ES1! files are not handled here (tools/import_tv.py does them, with data/NQ_rolls.json / ES_rolls.json).

What one run does, per market found in the folder (file name -> market: "COMEX_GC1!, 5.csv", "NYMEX_CL1!, 1.csv",
"GC1_5m.csv", "MGC 5m.csv" ... ; bar size from the median spacing of the time stamps):
  1. archive: each export is copied to data/tv_exports/markets/<DATA>/ (the raw files are the truth: every run rebuilds the
     market from ALL archived exports, so a later export just adds history; the copy farther from its file's end wins on overlap)
  2. clean: weekend and 17:00-17:59 ET halt bars out (many of them = shifted time stamps = ERROR), high < low out, duplicates
  3. seams (contract rolls): TradingView's GC1! / CL1! ... are front-month UNADJUSTED (research/DATA_AUDIT.md: the NQ1! files
     were raw whatever B-ADJ showed), so each roll is a price jump at an 18:00 ET session open. The exact switch rule of
     TradingView for these markets is NOT confirmed, so the seam is FOUND: inside each calendar window of the market's roll
     cycle (tools/quant/instruments.json roll_rule) the session open with the biggest jump in normal-gap units plus the
     biggest volume step; accepted when the jump is >= 2 normal open gaps or the volume steps up >= 2x. Gap = that open jump
     (so the weekend / overnight move is inside it: uncertainty = the median normal open gap, written next to it). A big jump
     OUTSIDE every window is only reported (news gap or a roll the calendar missed: look at it).
  4. back-adjust: additive, anchored to the newest contract (bars before a seam + its gap, cumulative), same as NQ / ES:
     data/<DATA>_rolls.json in the NQ_rolls.json shape (switch_t, gap, method, uncertainty), then data/import_futures._finish
     writes data/<DATA>_{1m,5m,15m,1h}.csv (never a finer bar than the export), coarse first so finer exports win.
  5. data/<DATA>_rv_1d.csv (20-day realized vol: the target band of the LIT port, tools/nt_import.rv_frame) and
     data/SEAMS_MARKETS.md (one table of every seam per market, like data/SEAMS.md).
Prices of the micro = the full-size contract, so GC1! is stored as data/MGC_*.csv (instruments.json "data"), CL1! as MCL,
RTY1! as M2K, YM1! as MYM, 6E1! as 6E, ZN1! as ZN. Then: tools/other_markets.py (LIT proof), tools/other_markets_battery.py
(AMT / xmarket rules) and tools/quant/harness.py all read them.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "data"))
from tools.quant import instruments as I  # noqa: E402

ET = "America/New_York"
DATA = os.path.join(ROOT, "data")
TF_SECS = {60: "1m", 300: "5m", 900: "15m", 3600: "1h"}
COLS = ["time", "open", "high", "low", "close", "volume"]
NEW = ("MGC", "MCL", "10Y", "M6E", "M2K", "MYM")          # table keys this importer builds
JUMP_K, VOL_K, OUTSIDE_K = 2.0, 2.0, 6.0


# ------------------------------------------------------------------------------------------------ names / reading
NAME = re.compile(r"(?i)(?:^|[_\s:,(])(M?GC|M?CL|ZN|10Y|M?6E|RTY|M2K|YM|MYM)1?!?(?=[_\s,.)]|$)")


def name_key(path: str):
    """table key from a file name, or None. 'COMEX_GC1!, 5.csv' -> MGC; 'CBOT_MINI_YM1!, 1.csv' -> MYM; NQ / ES -> None."""
    base = os.path.basename(path)
    m = NAME.search(base)
    if not m:
        return None
    k = I.key_of(m.group(1))
    return k if k in NEW else None


def read_any(path: str, tz: str | None = None) -> pd.DataFrame:
    import import_tv as IT                            # tools/import_tv.read_export: TradingView CSV rules (unix / ISO times)
    return IT.read_export(path, tz)


def detect_secs(t) -> int | None:
    t = np.unique(np.asarray(t, dtype="int64"))
    if len(t) < 3:
        return None
    med = float(np.median(np.diff(t)))
    for s in TF_SECS:
        if abs(med - s) <= 0.2 * s:
            return s
    return None


def clean(df: pd.DataFrame, secs: int):
    """(clean frame, counts, errors): weekend / halt bars, bad bars and off-grid stamps out."""
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert(ET)
    mod = et.dt.hour * 60 + et.dt.minute
    wd = et.dt.weekday
    halt = (wd < 5) & (mod >= 17 * 60) & (mod < 18 * 60) if secs < 3600 else pd.Series(False, index=df.index)
    weekend = (wd == 5) | ((wd == 6) & (mod < 18 * 60)) | ((wd == 4) & (mod >= 17 * 60))
    bad = (df["high"] < df["low"]) | (df[["open", "close"]].max(axis=1) > df["high"] + 1e-9) | \
          (df[["open", "close"]].min(axis=1) < df["low"] - 1e-9)
    off = df["time"] % secs != 0
    err = []
    if halt.sum() > max(2, 0.002 * len(df)):
        err.append(f"{int(halt.sum())} bars stamped 17:00-17:59 ET when CME is closed: shifted time stamps (export with UNIX time)")
    drop = halt | weekend | bad | off
    n = {"halt": int(halt.sum()), "weekend": int(weekend.sum()), "bad": int(bad.sum()), "off_grid": int(off.sum())}
    return df[~drop].copy(), n, err


def combine(frames: list) -> pd.DataFrame:
    df = pd.concat(frames, ignore_index=True)
    df = df.sort_values(["time", "pos_from_end"], ascending=[True, False]).drop_duplicates("time", keep="first")
    return df.reset_index(drop=True)


# ------------------------------------------------------------------------------------------------ roll calendar (windows)
def _nth_weekday(y, m, wd, n):
    d = dt.date(y, m, 1)
    d += dt.timedelta(days=(wd - d.weekday()) % 7)
    return d + dt.timedelta(weeks=n - 1)


def _shift_month(y, m, k):
    m2 = m - 1 + k
    return y + m2 // 12, m2 % 12 + 1


MONTH_CODE = "FGHJKMNQUVXZ"


def windows(rule: str, months: str, y0: int, y1: int) -> list:
    """[(contract code like 'GCZ26', start date, end date)] where TradingView's switch to the NEXT contract is looked for.
    ESTIMATES (unconfirmed switch rules), wide on purpose; one window per expiring contract month."""
    out = []
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            c = MONTH_CODE[m - 1]
            if c not in months:
                continue
            if rule == "equity":                       # 3rd Friday expiry; NQ1!/ES1! switch 3 trading days before
                e = _nth_weekday(y, m, 4, 3)
                a, z = e - dt.timedelta(days=14), e - dt.timedelta(days=2)
            elif rule == "fx":                         # last trade 2 business days before the 3rd Wednesday
                e = _nth_weekday(y, m, 2, 3)
                a, z = e - dt.timedelta(days=16), e
            elif rule == "bond":                       # first notice end of the month before; last trade ~day 20 of m
                py, pm = _shift_month(y, m, -1)
                a, z = dt.date(py, pm, 15), dt.date(y, m, 23)
            elif rule == "gold":                       # active month expires 3rd-last business day of m; volume rolls a month before
                py, pm = _shift_month(y, m, -1)
                a, z = dt.date(py, pm, 10), dt.date(y, m, 28)
            elif rule == "crude":                      # delivery month m stops trading ~the 20th of m-1
                py, pm = _shift_month(y, m, -1)
                a, z = dt.date(py, pm, 8), dt.date(py, pm, 27)
            else:
                raise ValueError(rule)
            out.append((f"{c}{y % 100:02d}", a, z))
    return sorted(out, key=lambda w: w[1])


# ------------------------------------------------------------------------------------------------ seams
def day_table(df: pd.DataFrame) -> pd.DataFrame:
    """Per trading day (18:00 ET starts the next day): first bar time / open, last close, volume, the open jump vs the prior day."""
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert(ET)
    td = (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
    g = df.assign(td=td.values).groupby("td")
    t = pd.DataFrame({"t0": g["time"].first(), "open": g["open"].first(), "close": g["close"].last(),
                      "vol": g["volume"].sum(), "n": g["time"].size()})
    t["jump"] = t["open"] - t["close"].shift(1)
    t["vol_step"] = t["vol"] / t["vol"].shift(1).rolling(3, min_periods=1).median()
    return t.iloc[1:]


def find_seams(df: pd.DataFrame, inst, detect: bool | None = None) -> tuple:
    """(seams [{switch_t, gap, ...}], notes). df = raw unadjusted bars (one bar size, the longest-reaching export).
    Equity indices (RTY1!, YM1!): TradingView's NQ1! / ES1! rule (tools/import_tv.tv_switch_t: the session 3 full trading days
    before the last trading day; it reproduces every NQ and ES switch on file), gap = the open jump there. Other markets (or
    detect=True): FOUND per roll window (see the module doc). Checked on the real NQ1! / ES1! exports in detect mode: 17 of 19
    NQ and 5 of 6 ES switches found on the right session; the misses are a -2.5 pt gap (too small to see) and Sunday-open
    switches (the weekend's move hides the roll), so a Sunday-open seam is the weak spot: its uncertainty is the weekend gap."""
    t = day_table(df)
    notes = []
    if len(t) < 5:
        return [], ["too few sessions to look for rolls"]
    # a "normal" open gap: weekday opens (18:00 after the 17:00 halt) are tiny, Sunday opens carry the weekend's news, so the
    # jump is measured in units of its own kind (validated on the real ES1! exports: 6 of 6 ES rolls found, see tests)
    wk = pd.Series(t.index.weekday == 0, index=t.index)             # trading day Monday = the Sunday 18:00 open
    sc_wd = max(float(t.loc[~wk, "jump"].abs().median()) if (~wk).any() else inst.tick, inst.tick)
    sc_we = max(float(t.loc[wk, "jump"].abs().median()) if wk.sum() >= 3 else 4 * sc_wd, sc_wd)
    t["scale"] = np.where(wk, sc_we, sc_wd)
    scale = sc_wd
    d0, d1 = t.index.min().date(), t.index.max().date()
    seams, used = [], set()
    if inst.roll_rule == "equity" and not detect:
        import import_tv as IT
        t0, t1 = int(t["t0"].min()), int(t["t0"].max())
        for y in range(d0.year - 1, d1.year + 1):
            for m in (3, 6, 9, 12):
                st = IT.tv_switch_t(y, m)
                if not t0 < st <= t1:
                    continue
                code = f"{MONTH_CODE[m - 1]}{y % 100:02d}"
                hit = t[(t["t0"] >= st) & (t["t0"] < st + 86400)]
                if hit.empty:
                    notes.append(f"{code}: no session starts at TradingView's switch {pd.to_datetime(st, unit='s', utc=True).tz_convert(ET)}")
                    continue
                d = hit.index[0]
                r = t.loc[d]
                seams.append({"from": code, "switch_t": int(r["t0"]), "switch_day": d.strftime("%Y-%m-%d"),
                              "gap": round(round(float(r["jump"]) / inst.tick) * inst.tick, 10), "open_jump": float(r["jump"]),
                              "jump_in_normal_gaps": round(abs(float(r["jump"])) / float(r["scale"]), 2),
                              "vol_step": round(float(r["vol_step"]), 2), "uncertainty": round(float(r["scale"]), 6),
                              "method": "tv_rule (TradingView's NQ1!/ES1! switch rule, assumed for this index; gap = open jump)"})
                used.add(d)
        wins = []
    else:
        wins = windows(inst.roll_rule, inst.months, d0.year - 1, d1.year + 1)
    for code, a, z in wins:
        w = t[(t.index >= pd.Timestamp(a)) & (t.index <= pd.Timestamp(z))]
        if w.empty:
            continue
        if a < d0 or z > d1:                            # window cut by the export's start / end
            if not len(w) or (w.index.min().date() > a and a < d0) or (w.index.max().date() < z and z > d1):
                notes.append(f"window for {code} ({a}..{z}) only partly inside the export: looked anyway")
        jz = (w["jump"].abs() / w["scale"]).fillna(0)
        vs = w["vol_step"].fillna(1.0).clip(lower=1e-9)
        score = jz + np.log2(vs).clip(lower=0) * 2
        best = score.idxmax()
        if jz[best] >= JUMP_K or vs[best] >= VOL_K:
            seams.append({"from": code, "switch_t": int(t.loc[best, "t0"]), "switch_day": best.strftime("%Y-%m-%d"),
                          "gap": round(float(t.loc[best, "jump"]) / inst.tick) * inst.tick, "open_jump": float(t.loc[best, "jump"]),
                          "jump_in_normal_gaps": round(float(jz[best]), 2), "vol_step": round(float(vs[best]), 2),
                          "uncertainty": round(float(w.loc[best, "scale"]), 6),
                          "method": "window_detect (estimate: TradingView switch rule unconfirmed)"})
            used.add(best)
        else:
            notes.append(f"no roll found for {code} in {a}..{z} (biggest open jump {jz[best]:.1f} normal gaps, volume step "
                          f"{vs[best]:.1f}x): treated as no seam")
    out = t[(t["jump"].abs() / t["scale"] >= OUTSIDE_K) & ~t.index.isin(list(used))]
    out = out.assign(z=out["jump"].abs() / out["scale"]).sort_values("z", ascending=False)
    for d, r in out.head(5).iterrows():
        notes.append(f"big open jump OUTSIDE the roll windows on {d:%Y-%m-%d}: {r['jump']:+g} ({r['z']:.1f} normal gaps): a news "
                     "gap, or a roll the calendar missed: look at it")
    if len(out) > 5:
        notes.append(f"... {len(out) - 5} more open jumps over {OUTSIDE_K:g} normal gaps outside the windows (news / volatile weeks)")
    for s in seams:
        s["gap"] = round(s["gap"], 10)
    return seams, notes


# ------------------------------------------------------------------------------------------------ build
def find_files(folder: str) -> list:
    pats = ("*.csv", "*.CSV", "*.txt")
    out = []
    for p in pats:
        out += glob.glob(os.path.join(folder, p))
    return sorted(set(out))


def plan(paths: list, tz=None, log=print) -> dict:
    """{key: {secs: [frames]}} + per-file report lines; raises nothing (errors are listed)."""
    by, lines, errors = {}, [], []
    for p in paths:
        k = name_key(p)
        if k is None:
            lines.append(f"  skip {os.path.basename(p)} (not GC / CL / ZN / 6E / RTY / YM)")
            continue
        try:
            df = read_any(p, tz)
        except ValueError as e:
            errors.append(f"{os.path.basename(p)}: {e}")
            continue
        secs = detect_secs(df["time"])
        if secs is None:
            errors.append(f"{os.path.basename(p)}: bar size is not 1m / 5m / 15m / 1h")
            continue
        c, n, err = clean(df, secs)
        errors += [f"{os.path.basename(p)}: {e}" for e in err]
        by.setdefault(k, {}).setdefault(secs, []).append(c)
        a = pd.to_datetime(c["time"].min(), unit="s", utc=True).tz_convert(ET)
        z = pd.to_datetime(c["time"].max(), unit="s", utc=True).tz_convert(ET)
        lines.append(f"  {os.path.basename(p)} -> {k} {TF_SECS[secs]}: {len(c)} bars {a:%Y-%m-%d} -> {z:%Y-%m-%d} "
                     f"(dropped {sum(n.values())}: {n})")
    return {"by": by, "lines": lines, "errors": errors}


def build_market(k: str, frames_by_secs: dict, out_dir: str, log=print) -> dict:
    import import_futures as IF                       # data/import_futures.py: back-adjust + write the bar files
    from tools import nt_import as NI
    inst = I.get(k)
    sym = inst.data
    series = {s: combine(f) for s, f in frames_by_secs.items()}
    # seams from the series that reaches back furthest (ties: the finer one)
    ref_s = min(series, key=lambda s: (series[s]["time"].min(), s))
    seams, notes = find_seams(series[ref_s][COLS], inst)
    rolls = [{**s, "to": "next", "switch_et": str(pd.to_datetime(s["switch_t"], unit="s", utc=True).tz_convert(ET))} for s in seams]
    doc = {"sym": sym, "anchor": "the newest contract in the export (TradingView " + inst.tv + ")",
           "method": "additive back-adjustment anchored to the newest contract: bars with time < switch_t get +gap (cumulative). "
                     "Seams FOUND in the unadjusted TradingView export (tools/quant/import_markets.py: roll-window jump + volume "
                     "step); TradingView's switch rule for this market is unconfirmed, gap uncertainty = 1 normal session-open gap",
           "rolls": rolls, "source": "tradingview", "built": dt.date.today().isoformat()}
    os.makedirs(out_dir, exist_ok=True)
    for tf in ("1m", "5m", "15m", "1h"):            # full rebuild from the archived exports
        p = os.path.join(out_dir, f"{sym}_{tf}.csv")
        if os.path.exists(p):
            os.remove(p)
    with open(os.path.join(out_dir, f"{sym}_rolls.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    for s in sorted(series, reverse=True):          # 1h, then 5m, then 1m: finer bars win where they exist
        IF._finish(sym, series[s][COLS].copy(), out_dir, check=True)
    five_p = os.path.join(out_dir, f"{sym}_5m.csv")
    rv_n = 0
    if os.path.exists(five_p):
        five = pd.read_csv(five_p)
        rv = NI.rv_frame(five)
        rv.to_csv(os.path.join(out_dir, f"{sym}_rv_1d.csv"), index=False)
        rv_n = len(rv)
    info = {"key": k, "data": sym, "tv": inst.tv, "exports": {TF_SECS[s]: int(len(v)) for s, v in series.items()},
            "from": {TF_SECS[s]: str(pd.to_datetime(v["time"].min(), unit="s", utc=True).tz_convert(ET).date()) for s, v in series.items()},
            "to": {TF_SECS[s]: str(pd.to_datetime(v["time"].max(), unit="s", utc=True).tz_convert(ET).date()) for s, v in series.items()},
            "seams": len(rolls), "seams_from": TF_SECS[ref_s], "rv_days": rv_n, "notes": notes}
    with open(os.path.join(out_dir, f"{sym}_import.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=1)
    return {"info": info, "rolls": rolls}


def seams_md(results: dict, out_dir: str) -> str:
    """data/SEAMS_MARKETS.md: one table per market (like data/SEAMS.md)."""
    L = ["# Seams of the new markets (generated by tools/quant/import_markets.py; read before using these files across a roll)", "",
         "Every row: TradingView switched the continuous chart to the next contract at that 18:00 ET session open. The files are",
         "back-adjusted (additive, anchored to the newest contract): bars before the seam carry + the gap. The switch day and the gap",
         "are FOUND in the data (TradingView's switch rule for these markets is unconfirmed): the gap includes that night's real move,",
         "so multi-day levels (prior-day high / low) can be off by up to the uncertainty on the first session after a seam. Intraday P&L",
         "is exact (one contract per session); the harness never holds a trade across a seam.", ""]
    for k, r in sorted(results.items()):
        inf = r["info"]
        L += [f"## {inf['data']} ({inf['tv']}; exports {inf['exports']}, {inf['from']} -> {inf['to']})", "",
              "| Seam (ET) | Contract out | Gap (pts) | Open jump | Normal gaps | Volume step | Uncertainty |", "|---|---|---|---|---|---|---|"]
        for s in r["rolls"]:
            L.append(f"| {s['switch_et'][:16]} | {s['from']} | {s['gap']:+g} | {s['open_jump']:+g} | {s['jump_in_normal_gaps']} | "
                     f"{s['vol_step']}x | {s['uncertainty']:g} |")
        if not r["rolls"]:
            L.append("| (none found) | | | | | | |")
        if inf["notes"]:
            L += ["", "Notes:"] + [f"- {n}" for n in inf["notes"]]
        L.append("")
    path = os.path.join(out_dir, "SEAMS_MARKETS.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    return path


def archive(paths: list, data_dir: str) -> list:
    """Copy each new-market export into data/tv_exports/markets/<DATA>/ (same name; an identical file is not copied twice)."""
    out = []
    for p in paths:
        k = name_key(p)
        if k is None:
            continue
        d = os.path.join(data_dir, "tv_exports", "markets", I.get(k).data)
        os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, os.path.basename(p).replace("!", "").replace(",", "").replace(" ", "_"))
        if os.path.abspath(p) != os.path.abspath(dst):
            shutil.copy2(p, dst)
        out.append(dst)
    return out


def run(folder: str, data_dir: str = DATA, check: bool = False, tz=None, log=print) -> dict:
    paths = find_files(folder)
    P = plan(paths, tz, log)
    for ln in P["lines"]:
        log(ln)
    if P["errors"]:
        for e in P["errors"]:
            log("ERROR " + e)
        log("nothing written (fix the ERROR lines: usually export again with UNIX time stamps)")
        return {"ok": False, "errors": P["errors"]}
    if not P["by"]:
        log("no GC1! / CL1! / ZN1! / 6E1! / RTY1! / YM1! export in that folder")
        return {"ok": False, "errors": ["no exports"]}
    if check:
        for k, fs in P["by"].items():
            inst = I.get(k)
            s = min(fs, key=lambda s: (combine(fs[s])["time"].min(), s))
            seams, notes = find_seams(combine(fs[s])[COLS], inst)
            log(f"{k}: {len(seams)} seams found " + ", ".join(f"{x['switch_day']} {x['gap']:+g}" for x in seams))
            for n in notes:
                log("  note: " + n)
        return {"ok": True, "check": True}
    # archive, then rebuild each market from every archived export
    archive(paths, data_dir)
    res = {}
    for k in P["by"]:
        arch = find_files(os.path.join(data_dir, "tv_exports", "markets", I.get(k).data))
        PP = plan(arch, tz, log=lambda *_: None)
        res[k] = build_market(k, PP["by"][k], data_dir, log)
        inf = res[k]["info"]
        log(f"{k} -> data/{inf['data']}_*.csv: exports {inf['exports']}, {inf['seams']} seams, rv {inf['rv_days']} days")
        for n in inf["notes"]:
            log("  note: " + n)
    log("wrote " + seams_md(res, data_dir))
    return {"ok": True, "markets": {k: v["info"] for k, v in res.items()}}


# ------------------------------------------------------------------------------------------------ synthetic data / selftest
def synthetic(k: str = "MGC", days: int = 200, secs: int = 300, seed: int = 3, start: str = "2026-03-01",
              roll_gap: float = 12.3) -> tuple:
    """A fake TradingView export: Sun-Fri 18:00-17:00 ET bars, random walk, contract switches (price + roll_gap, volume x3 for a
    few sessions) at the 18:00 open nearest the middle of each roll window. Returns (frame like an export, [true switch t])."""
    inst = I.get(k)
    rng = np.random.default_rng(seed)
    d = pd.Timestamp(start)
    sess = []
    while len(sess) < days:
        if d.weekday() < 5:
            sess.append(d)
        d += pd.Timedelta(days=1)
    wins = windows(inst.roll_rule, inst.months, sess[0].year, sess[-1].year)
    true_sw = []
    for _, a, z in wins:
        mid = pd.Timestamp(a) + (pd.Timestamp(z) - pd.Timestamp(a)) / 2
        cand = [s for s in sess if pd.Timestamp(a) <= s <= pd.Timestamp(z)]
        if cand and sess[0] < cand[0]:
            true_sw.append(min(cand, key=lambda s: abs(s - mid)))
    rows, px, off, vmult = [], 2000.0, 0.0, 1.0
    for s in sess:
        if s in true_sw:
            off += roll_gap
        vm = 1.0 if any(0 <= (s - w).days < 40 for w in true_sw if w <= s) else 0.3   # thin before a switch, busy after
        t0 = (s - pd.Timedelta(days=1)).replace(hour=18).tz_localize(ET)
        n = int(23 * 3600 / secs)
        steps = rng.normal(0, inst.tick * 4, n).cumsum()
        base = px + steps
        for i in range(n):
            t = int((t0 + pd.Timedelta(seconds=i * secs)).timestamp())
            o = round((base[i] + off) / inst.tick) * inst.tick
            c = round((base[i] + off + rng.normal(0, inst.tick * 2)) / inst.tick) * inst.tick
            h, lo = max(o, c) + inst.tick, min(o, c) - inst.tick
            rows.append((t, o, h, lo, c, int(rng.integers(50, 150) * vm * (3 if s in true_sw else 1))))
        px = base[-1]
    df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "Volume"])
    sw_t = [int(((s - pd.Timedelta(days=1)).replace(hour=18).tz_localize(ET)).timestamp()) for s in true_sw]
    return df, sw_t


def selftest(log=print) -> dict:
    tmp = tempfile.mkdtemp(prefix="qm_selftest_")
    try:
        src = os.path.join(tmp, "in")
        os.makedirs(src)
        df5, sw = synthetic("MGC", 180, 300)
        df5.to_csv(os.path.join(src, "COMEX_GC1!, 5.csv"), index=False)
        df1 = df5[df5["time"] >= df5["time"].max() - 6 * 86400].copy()
        # a 1m export of the last days built from the same walk (5 identical minutes per 5m bar)
        one = []
        for r in df1.itertuples(index=False):
            for j in range(5):
                one.append((r.time + 60 * j, r.open, r.high, r.low, r.close, r.Volume // 5))
        pd.DataFrame(one, columns=df5.columns).to_csv(os.path.join(src, "COMEX_GC1!, 1.csv"), index=False)
        out = os.path.join(tmp, "data")
        os.makedirs(out)
        r = run(src, out, log=log)
        roll = json.load(open(os.path.join(out, "MGC_rolls.json")))["rolls"]
        found = sorted(x["switch_t"] for x in roll)
        five = pd.read_csv(os.path.join(out, "MGC_5m.csv"))
        ok = {"ok": r["ok"], "true_switches": len(sw), "found": len(found), "same": found == sorted(sw),
              "files": sorted(os.listdir(out)), "bars_5m": len(five)}
        log(f"selftest: {ok}")
        return ok
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--data", default=DATA)
    ap.add_argument("--tz", default=None)
    a = ap.parse_args(argv)
    if a.folder == "selftest":
        r = selftest()
        return 0 if r["same"] else 1
    r = run(a.folder, a.data, a.check, a.tz)
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
