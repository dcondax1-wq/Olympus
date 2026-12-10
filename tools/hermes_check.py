"""HERMES stage 1 (night-hermes 2026-12-10): a READ-ONLY audit of the NinjaTrader -> Python bar feed (docs/HERMES.md).

It reads the files NinjaTrader already writes, in the order they were written, and says what the live reader quietly absorbs:
    Documents\\NinjaTrader 8\\le_feed\\<ROOT>_1m.csv / _5m.csv   time,open,high,low,close,volume (time = bar OPEN, unix s UTC)
    le_feed\\<ROOT>_1m_open.csv                              "time,open" of the minute just started
    le_feed\\le_feed_status.txt, le_feed_log.txt             the LE_Feed add-on's heartbeat line and its re-subscribe log
    le_feed\\shadow\\...                                     the add-on's shadow copy (engine/roll_auto.py)
    le_feed\\<ROOT>_hb.csv                                   the stage-2 heartbeat line (docs/HERMES.md; NOT written today)
engine/ninjatrader.NinjaTraderBars.load keeps the LAST copy of a bar time and sorts, so a duplicate, a revised bar or an
out-of-order line never reaches the bot as such; this reports them, plus:
    gaps        missing bars while CME prints (Sun 18:00 -> Fri 17:00 ET, the 17:00-18:00 break, CME holidays via
                engine/cme_calendar; America/New_York, DST aware); short 1m misses are "quiet" (no trade that minute)
    stale       the newest bar vs now, with the bot's own FEED STALE rule (NinjaTraderBars: max(bar + 120 s, 420 s))
    frozen      runs of flat bars at one price (o = h = l = c) or the same bar repeated
    convention  open- vs close-stamped / time-zone shift: bars where CME is shut (17:00 ET = a close stamp), the shift that
                empties them, and 1m vs 5m: the 5m close must equal the close of the 1m bar at minute 4 of the bucket
    heartbeat   le_feed_status.txt (age, connected, last_1m vs the file, restarts) and the stage-2 <ROOT>_hb.csv (seq gaps,
                epochs = restarts, connected-but-no-ticks = the frozen-price signature, bars missing from the file)

Stdlib only (engine/cme_calendar for holidays). It never writes, locks, renames or deletes a NinjaTrader file: each file is
read in one go and closed (the bot's own readers do the same). Output names files relative to le_feed\\ only (a Windows path
can hold the user's name). ARGUS (engine/argus.py: live "frozen" = connected, no bar > 5 min) and CHRONOS (tools/chronos.py:
nightly archive with per-day gaps) can call audit() / check_bars() offline; neither is duplicated here.

    python -X utf8 tools/hermes_check.py                      the PC's le_feed folder (NINJATRADER_FOLDER overrides)
    python -X utf8 tools/hermes_check.py --dir <folder> [--days 3] [--json] [--out report.json] [--now <unix>]
    python -X utf8 tools/hermes_check.py --file MNQ_1m.csv --file MNQ_5m.csv
Exit code: 0 OK / WARN, 1 BAD, 2 nothing to read. Tests: python -X utf8 -m tests.test_hermes_check
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from functools import lru_cache
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICK = 0.25
BAR_RE = re.compile(r"^([A-Z0-9]{1,6})_(\d{1,3})m\.csv$")
GAP_MIN = {60: 3}                      # 1m: a run of < 3 missing minutes is a quiet stretch (no trade); 5m and up: 1 bar
FROZEN_MIN = {60: 5}                   # 1m: 5 flat bars at one price in a row; 5m and up: 3
STATUS_FRESH_S = 300                   # engine/ninjatrader.ADDON_FRESH_S
HB_FIELDS = ("utc", "epoch", "seq", "conn", "last_1m", "last_5m", "n_1m", "n_5m", "tick_utc", "px")   # stage 2 (proposal)
HB_EVERY_S = 15
NO_TICK_S = 120                        # stage 2: connected, market open, no trade for 2 min = frozen
SHIFTS_H = (1, 2, 3, 4, 5, 6)
LEVELS = ("ok", "info", "warn", "bad")


# ------------------------------------------------------------------------------------------------ CME session clock
_HALT: list = []


def _halted(ts: int) -> bool:
    """engine/cme_calendar.halted (holiday closures / early halts), loaded once; without it every weekday counts as open."""
    if not _HALT:
        try:
            if ROOT not in sys.path:
                sys.path.insert(0, ROOT)
            from engine.cme_calendar import halted
            _HALT.append(halted)
        except Exception:  # noqa: BLE001
            _HALT.append(lambda _ts: False)
    return bool(_HALT[0](ts))


@lru_cache(maxsize=200_000)
def _open_minute(m: int) -> bool:
    ts = m * 60
    e = dt.datetime.fromtimestamp(ts, ET)
    mod, wd = e.hour * 60 + e.minute, e.weekday()
    if wd == 5 or (wd == 6 and mod < 1080) or (wd == 4 and mod >= 1020) or 1020 <= mod < 1080:
        return False
    return not _halted(ts)


def market_open(ts) -> bool:
    """CME Globex prints at ts (same rule as engine/live.market_open: Sun 18:00 -> Fri 17:00 ET, break 17:00-18:00, holidays)."""
    return _open_minute(int(ts) // 60)


def slot_open(t: int, secs: int) -> bool:
    """A whole bar [t, t + secs) inside trading hours (the gap grid; same as NinjaTraderBars._gap_ratio)."""
    return market_open(t) and market_open(t + secs - 1)


def et_str(ts) -> str:
    return dt.datetime.fromtimestamp(int(ts), ET).strftime("%a %m-%d %H:%M")


# ------------------------------------------------------------------------------------------------ reading (never writes)
def _read(path: str, limit: int = 8 << 20) -> bytes | None:
    try:
        with open(path, "rb") as fh:
            return fh.read(limit)
    except OSError:
        return None


def parse_bars(data: bytes) -> dict:
    """Bar lines in FILE order: {"rows": [(t, o, h, l, c, v)], "junk": n, "header": bool, "torn": bool (last line cut)}."""
    rows, junk, header = [], 0, False
    text = (data or b"").decode("utf-8", "replace")
    torn = bool(text) and not text.endswith("\n")
    lines = text.splitlines()
    if torn and lines:
        lines = lines[:-1]                             # still being appended (NinjaTraderBars.load skips it too)
    for ln in lines:
        p = [x.strip() for x in ln.replace("\ufeff", "").split(",")]
        if not ln.strip():
            continue
        if p[0].lower() == "time":
            header = True
            continue
        try:
            t = int(float(p[0]))
            o, h, lo, c = (float(x) for x in p[1:5])
            v = float(p[5]) if len(p) > 5 and p[5] else 0.0
        except (ValueError, IndexError):
            junk += 1
            continue
        rows.append((t, o, h, lo, c, v))
    return {"rows": rows, "junk": junk, "header": header, "torn": torn}


def _runs(ts: list, secs: int) -> list:
    """Sorted slot times -> [[first, last, n]] of consecutive slots."""
    out = []
    for t in ts:
        if out and t == out[-1][1] + secs:
            out[-1][1] = t
            out[-1][2] += 1
        else:
            out.append([t, t, 1])
    return out


def _tag(t0: int, t1: int) -> str:
    """When a gap sat: RTH (09:30-16:00 ET), reopen (the hour after 18:00 ET), else ETH."""
    a, b = dt.datetime.fromtimestamp(t0, ET), dt.datetime.fromtimestamp(t1, ET)
    ma, mb = a.hour * 60 + a.minute, b.hour * 60 + b.minute
    if a.date() == b.date() and a.weekday() < 5 and ma < 960 and mb >= 570:
        return "RTH"
    if 1080 <= ma < 1140:
        return "reopen"
    return "ETH"


def _breaks(first: int, last: int) -> int:
    """Daily breaks (17:00 ET on a weekday) strictly inside [first, last]: the session boundaries a stamp check can use."""
    n, d = 0, dt.datetime.fromtimestamp(first, ET).date()
    end = dt.datetime.fromtimestamp(last, ET).date()
    while d <= end:
        if d.weekday() < 5:
            b = int(dt.datetime.combine(d, dt.time(17, 0), ET).timestamp())
            if first < b < last:
                n += 1
        d += dt.timedelta(days=1)
    return n


def stamp_scan(times: list, secs: int) -> dict:
    """Bars where CME is shut, as stamped and under each shift (one bar, 1-6 h): the shift that empties them is the error."""
    cands = [0, -secs, secs] + [s * k * 3600 for k in SHIFTS_H for s in (-1, 1)]
    closed = {d: sum(1 for t in times if not market_open(t + d)) for d in cands}
    c0 = closed[0]
    best = min(cands, key=lambda d: (closed[d], abs(d)))
    brk = _breaks(times[0], times[-1]) if times else 0
    at17 = sum(1 for t in times if dt.datetime.fromtimestamp(t, ET).strftime("%H:%M") == "17:00"
               and dt.datetime.fromtimestamp(t, ET).weekday() < 5)
    at18 = sum(1 for t in times if dt.datetime.fromtimestamp(t, ET).strftime("%H:%M") == "18:00")
    stray = max(1, len(times) // 1000)
    if c0 == 0:
        verdict = "open" if brk else "unknown"
        why = ("bar OPEN stamps in UTC, as the bot expects" if brk else
               "no 17:00-18:00 ET break inside the file: the stamp convention cannot be told yet")
    elif best != 0 and closed[best] == 0 and c0 >= max(1, (brk + 1) // 2):
        # a shift that empties the closed times AND about one closed bar per session boundary = a systematic stamp error
        if best == -secs:
            verdict, why = "close", f"stamped at the bar CLOSE ({c0} bars at CME-closed times, {at17} at 17:00 ET): subtract {secs // 60} min"
        elif best == secs:
            verdict, why = "early", f"stamped one bar EARLY ({c0} bars at CME-closed times): add {secs // 60} min"
        else:
            verdict = "shifted"
            why = f"time zone off by {-best / 3600:+.0f} h ({c0} bars at CME-closed times; NinjaTrader's time zone option?)"
    elif c0 <= stray:
        verdict, why = "open", f"bar OPEN stamps; {c0} stray bar(s) at CME-closed times"
    else:
        verdict, why = "mixed", f"{c0} bars at CME-closed times and no single shift explains them (two writers? a manual paste?)"
    return {"verdict": verdict, "why": why, "closed": c0, "best_shift_s": best if verdict not in ("open", "unknown") else 0,
            "closed_after_best": closed[best], "breaks_seen": brk, "bars_at_1700": at17, "bars_at_1800": at18}


def check_bars(rows: list, secs: int, now=None, since=None, max_list: int = 12) -> dict:
    """Everything wrong with one bar file's lines (FILE order). since: gaps / frozen only from this unix time on."""
    n = len(rows)
    rep = {"secs": secs, "lines": n, "items": []}
    if not n:
        rep["items"].append(["bad", "no bars in the file"])
        return rep
    seen, dup_same, dup_rev, ooo, hi, offp, ohlc, grid = {}, 0, 0, 0, None, 0, 0, 0
    for r in rows:
        t = r[0]
        if t in seen:                                  # the same bar time again: a re-write of it (same or revised prices)
            if seen[t] == r[1:5]:
                dup_same += 1
            else:
                dup_rev += 1
        elif hi is not None and t < hi:                # a NEW time older than one already written
            ooo += 1
        seen[t] = r[1:5]
        hi = t if hi is None else max(hi, t)
        if t % secs:
            offp += 1
        o, h, lo, c = r[1:5]
        if lo > min(o, c) or h < max(o, c) or lo > h:
            ohlc += 1
        if any(abs(x / TICK - round(x / TICK)) > 1e-6 for x in (o, h, lo, c)):
            grid += 1
    bars = {}
    for r in rows:                                     # the reader's view: the last copy of a time wins, sorted
        bars[r[0]] = r
    ts = sorted(bars)
    first, last = ts[0], ts[-1]
    rep.update({"bars": len(ts), "first": first, "last": last, "first_et": et_str(first), "last_et": et_str(last),
                "dup_same": dup_same, "dup_revised": dup_rev, "out_of_order": ooo, "off_period": offp, "ohlc_bad": ohlc,
                "off_tick": grid})
    it = rep["items"]
    if dup_same or dup_rev:
        it.append(["warn", f"{dup_same + dup_rev} repeated bar times ({dup_rev} with different prices; the bot keeps the last copy)"])
    if ooo:
        it.append(["warn", f"{ooo} lines out of time order (two writers on one file? the bot re-sorts them)"])
    if offp:
        it.append(["bad", f"{offp} bars not on the {secs // 60}-minute grid"])
    if ohlc or grid:
        it.append(["warn", f"{ohlc} bars with high/low outside open/close, {grid} prices off the 0.25 tick"])
    # stamps
    sc = stamp_scan(ts, secs)
    rep["stamps"] = sc
    if sc["verdict"] not in ("open", "unknown"):
        it.append(["bad", "timestamps: " + sc["why"]])
    elif sc["closed"]:
        it.append(["info", f"{sc['closed']} bar(s) at CME-closed times (stray)"])
    # gaps / frozen in the window
    lo_t = max(first, int(since)) if since is not None else first
    lo_t -= lo_t % secs
    miss = [s for s in range(lo_t, last + 1, secs) if s not in bars and slot_open(s, secs)]
    exp = sum(1 for s in range(lo_t, last + 1, secs) if slot_open(s, secs))
    gmin = GAP_MIN.get(secs, 1)
    runs = _runs(miss, secs)
    gaps = [r for r in runs if r[2] >= gmin]
    quiet = sum(r[2] for r in runs if r[2] < gmin)
    gaps.sort(key=lambda r: -r[2])
    rep["coverage"] = {"expected": exp, "missing": len(miss), "quiet": quiet, "pct": round(100.0 * (exp - len(miss)) / exp, 2) if exp else None,
                       "gap_minutes": sum(r[2] for r in gaps) * secs // 60, "gaps_n": len(gaps)}
    rep["gaps"] = [{"from_et": et_str(a), "to_et": et_str(b + secs), "from": a, "bars": k, "minutes": k * secs // 60,
                    "when": _tag(a, b)} for a, b, k in gaps[:max_list]]
    if gaps:
        big = gaps[0]
        it.append(["warn", f"{len(gaps)} gap(s) while CME traded, {rep['coverage']['gap_minutes']} min in all; biggest "
                           f"{big[2] * secs // 60} min from {et_str(big[0])} ET"])
    fmin = FROZEN_MIN.get(secs, 3)
    frozen, cur = [], None
    for t in ts:
        if t < lo_t:
            continue
        _, o, h, lo, c, v = bars[t]
        flat = o == h == lo == c
        key = ("flat", c) if flat else ("same", o, h, lo, c, v)
        if cur and t == cur["t1"] + secs and cur["key"] == key:
            cur["t1"], cur["n"] = t, cur["n"] + 1
        else:
            if cur and cur["n"] >= (fmin if cur["key"][0] == "flat" else 3):
                frozen.append(cur)
            cur = {"t0": t, "t1": t, "n": 1, "key": key}
    if cur and cur["n"] >= (fmin if cur["key"][0] == "flat" else 3):
        frozen.append(cur)
    rep["frozen"] = [{"from_et": et_str(f["t0"]), "to_et": et_str(f["t1"] + secs), "bars": f["n"],
                      "kind": "flat" if f["key"][0] == "flat" else "repeated", "px": f["key"][-2] if f["key"][0] == "same" else f["key"][1]}
                     for f in sorted(frozen, key=lambda f: -f["n"])[:max_list]]
    if frozen:
        f = rep["frozen"][0]
        it.append(["warn", f"{len(frozen)} frozen run(s): {f['bars']} {f['kind']} bars at {f['px']} from {f['from_et']} ET"])
    # freshness (the bot's own FEED STALE rule)
    if now is not None:
        now = int(now)
        age = now - (last + secs)
        stale_s = max(secs + 120, 420)
        rep["age_s"], rep["stale_s"] = age, stale_s
        if last > now + 60:
            it.append(["bad", f"bars in the future (last {et_str(last)} ET): NinjaTrader's time zone / clock"])
        elif market_open(now) and market_open(now - stale_s) and age > stale_s:
            it.append(["bad", f"STALE: last bar {et_str(last)} ET, {age // 60} min ago (the bot blocks new entries)"])
        rep["stale"] = bool(market_open(now) and market_open(now - stale_s) and age > stale_s)
    return rep


XC_LAGS = {0: "same", 60: "1m_late", -60: "1m_early", -300: "5m_late", 300: "5m_early"}
XC_WHY = {"same": "1m and 5m stamps agree",
          "1m_late": "the 1m bars are stamped one minute LATE vs the 5m bars (1m close-stamped)",
          "1m_early": "the 1m bars are stamped one minute EARLY vs the 5m bars",
          "5m_late": "the 5m bars are stamped one bar LATE vs the 1m bars (5m close-stamped)",
          "5m_early": "the 5m bars are stamped one bar EARLY vs the 1m bars"}


def cross_check(rows1: list, rows5: list, tick: float = TICK) -> dict:
    """1m vs 5m of one root: the 5m close = the close of the 1m bar at minute 4 of its bucket (both OPEN-stamped). The lag that
    matches best names the file that is off (1m by a minute, or 5m by a bar)."""
    c1 = {r[0]: r[4] for r in rows1}
    c5 = {r[0]: r[4] for r in rows5}
    frac, npair = {}, {}
    for lag in XC_LAGS:
        pairs = [(c, c1[t + 240 + lag]) for t, c in c5.items() if (t + 240 + lag) in c1]
        npair[lag] = len(pairs)
        frac[lag] = sum(1 for a, b in pairs if abs(a - b) <= tick / 2 + 1e-9) / len(pairs) if pairs else None
    best = max(frac, key=lambda k: (frac[k] or 0, -abs(k)))
    out = {"pairs": npair[0], "match": {XC_LAGS[k]: (round(v, 3) if v is not None else None) for k, v in frac.items()},
           "verdict": "unknown"}
    if max(npair.values()) < 20:
        out["why"] = "fewer than 20 overlapping 5m bars"
    elif (frac[best] or 0) >= 0.8:
        out["verdict"] = XC_LAGS[best]
        out["why"] = XC_WHY[out["verdict"]]
    else:
        out["verdict"], out["why"] = "differ", "1m and 5m closes do not line up at any lag (different contracts or sources?)"
    return out


# ------------------------------------------------------------------------------------------------ heartbeats
def parse_status(line: str) -> dict | None:
    """One le_feed_status.txt line (LE_Feed.cs WriteStatus): time,source=..,instruments=A;B,last_1m=..,resubs=..,connected=0|1,
    started=..,mode=..,v=.. -> dict (keys as written, numbers as int). Same fields as engine/ninjatrader.parse_feed_status."""
    parts = [x.strip() for x in str(line or "").strip().split(",")]
    try:
        out = {"time": int(float(parts[0]))}
    except (ValueError, IndexError):
        return None
    for x in parts[1:]:
        k, sep, v = x.partition("=")
        if not sep:
            continue
        k = k.strip()
        if k in ("last_1m", "resubs", "started"):
            try:
                out[k] = int(float(v))
            except ValueError:
                out[k] = None
        elif k == "connected":
            out[k] = None if v == "" else v.strip() == "1"
        elif k == "instruments":
            out[k] = [s for s in v.split(";") if s.strip()]
        else:
            out[k] = v.strip()
    return out if "source" in out else None


def check_status(text: str | None, now=None, last_1m=None) -> dict | None:
    """The add-on's heartbeat (overwritten once a minute). last_1m: the newest bar open of the 1m file in the same folder."""
    if not text or not text.strip():
        return None
    st = parse_status(text.strip().splitlines()[-1])
    if st is None:
        return {"items": [["warn", "le_feed_status.txt unreadable"]]}
    it = []
    st["items"] = it
    if now is not None:
        age = int(now) - st["time"]
        st["age_s"] = age
        if age > STATUS_FRESH_S:
            it.append(["warn" if not market_open(now) else "bad", f"LE_Feed heartbeat {age // 60} min old (NinjaTrader closed or hung?)"])
        if st.get("connected") is False and market_open(now):
            it.append(["bad", "LE_Feed says: no price connection while CME trades"])
        if st.get("started") and 0 <= int(now) - st["started"] < 86400:
            it.append(["info", f"LE_Feed (re)started {et_str(st['started'])} ET"])
    if st.get("resubs"):
        it.append(["info", f"{st['resubs']} re-subscribe(s) since LE_Feed started (stale series re-requested)"])
    s1 = st.get("last_1m")
    if s1 and last_1m is not None:
        if s1 > last_1m:
            it.append(["bad", f"heartbeat says the 1m bar of {et_str(s1)} ET was written, the file ends at {et_str(last_1m)} ET (append failed?)"])
        elif last_1m > s1 + 120:
            it.append(["warn", f"the 1m file is ahead of the heartbeat ({et_str(last_1m)} vs {et_str(s1)} ET): another writer (the chart)?"])
    return st


RESUB_RE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) .*RE-SUBSCRIBE #(\d+) \(([^)]{0,80})\)")


def check_log(text: str | None) -> dict | None:
    """le_feed_log.txt (PC local time): the add-on's re-subscribes and why (only those lines are read)."""
    if not text:
        return None
    hits = [m.groups() for m in (RESUB_RE.match(ln) for ln in text.splitlines()) if m]
    return {"resubscribes": len(hits), "last": [{"pc_time": a, "n": int(b), "why": c} for a, b, c in hits[-5:]]}


def check_hb(text: str | None, now=None, bars1=None) -> dict | None:
    """The stage-2 heartbeat file <ROOT>_hb.csv (docs/HERMES.md, not written today): utc,epoch,seq,conn,last_1m,last_5m,n_1m,n_5m,
    tick_utc,px. bars1: the 1m file's bar times, to count appends NinjaTrader made that the file does not hold."""
    if not text:
        return None
    rows = []
    for ln in text.splitlines():
        p = ln.strip().split(",")
        if len(p) < len(HB_FIELDS) or not p[0].strip().isdigit():
            continue
        try:
            r = dict(zip(HB_FIELDS, (int(float(x)) if k != "px" else float(x) for k, x in zip(HB_FIELDS, p))))
        except ValueError:
            continue
        rows.append(r)
    out = {"lines": len(rows), "items": [], "gaps": [], "restarts": [], "seq_missed": 0, "no_tick": [], "bars_stuck": [],
           "appends_missing": 0}
    if not rows:
        out["items"].append(["warn", "heartbeat file has no readable line"])
        return out
    it, prev = out["items"], None
    nt_run = st_run = None
    has1 = bool(bars1) or any(r["n_1m"] for r in rows)             # this writer writes 1m bars at all (a 5m-only chart does not)
    for r in rows:
        if prev:
            dtu = r["utc"] - prev["utc"]
            if dtu > 3 * HB_EVERY_S and (market_open(prev["utc"]) or market_open(r["utc"])):
                out["gaps"].append({"from_et": et_str(prev["utc"]), "seconds": dtu})
            if r["epoch"] != prev["epoch"]:
                out["restarts"].append({"at_et": et_str(r["utc"]), "epoch": r["epoch"]})
            elif r["seq"] != prev["seq"] + 1:
                out["seq_missed"] += max(0, r["seq"] - prev["seq"] - 1)
            if r["epoch"] == prev["epoch"] and bars1 is not None and r["n_1m"] > prev["n_1m"]:
                have = sum(1 for t in bars1 if prev["last_1m"] < t <= r["last_1m"])
                out["appends_missing"] += max(0, (r["n_1m"] - prev["n_1m"]) - have)
        mo = market_open(r["utc"])
        quiet = r["utc"] - max(r["tick_utc"], r["epoch"])          # no trade since (or since the writer started)
        late = r["utc"] - max(r["last_1m"] + 60, r["epoch"])        # no 1m bar closed since
        flags = {"nt": (r["conn"] == 1 and mo and quiet > NO_TICK_S, quiet),
                 "st": (has1 and mo and r["tick_utc"] and r["utc"] - r["tick_utc"] <= 60 and late > 180, late)}
        for name, (flag, secs_) in flags.items():
            key = "no_tick" if name == "nt" else "bars_stuck"
            run = nt_run if name == "nt" else st_run
            if flag:
                run = run or {"from_et": et_str(r["utc"] - secs_), "seconds": 0, "px": r["px"]}
                run["seconds"] = max(run["seconds"], int(secs_))
            elif run:
                out[key].append(run)
                run = None
            if name == "nt":
                nt_run = run
            else:
                st_run = run
        prev = r
    for key, run in (("no_tick", nt_run), ("bars_stuck", st_run)):
        if run:
            out[key].append(run)
    last = rows[-1]
    if now is not None:
        out["age_s"] = int(now) - last["utc"]
        if out["age_s"] > 4 * HB_EVERY_S and market_open(now):
            it.append(["bad", f"heartbeat {out['age_s']} s old while CME trades (NinjaTrader closed or hung)"])
    if out["no_tick"]:
        x = out["no_tick"][0]
        it.append(["bad", f"{len(out['no_tick'])} frozen stretch(es): connected, no trade for {x['seconds'] // 60} min from {x['from_et']} ET at {x['px']}"])
    if out["bars_stuck"]:
        it.append(["bad", f"{len(out['bars_stuck'])} stretch(es) where trades came in but no 1m bar closed"])
    if out["seq_missed"]:
        it.append(["warn", f"{out['seq_missed']} heartbeat line(s) missing (file locked or NinjaTrader's timer stalled)"])
    if out["gaps"]:
        it.append(["warn", f"{len(out['gaps'])} heartbeat gap(s) while CME traded"])
    if out["restarts"]:
        it.append(["info", f"{len(out['restarts'])} restart(s) of the writer (new epoch)"])
    if out["appends_missing"]:
        it.append(["bad", f"{out['appends_missing']} 1m bar(s) NinjaTrader appended are not in the file"])
    return out


# ------------------------------------------------------------------------------------------------ a whole folder
def feed_dir(folder: str | None) -> str | None:
    """le_feed itself, or the NinjaTrader 8 folder that holds it."""
    if not folder:
        return None
    sub = os.path.join(folder, "le_feed")
    return sub if os.path.isdir(sub) else folder


def audit(folder: str | None = None, files=None, now=None, days: float | None = None) -> dict:
    """Read-only report of a le_feed folder (and its shadow\\) or of explicit bar files. Never raises on a bad file."""
    now = int(time.time() if now is None else now)
    since = now - int(days * 86400) if days else None
    rep = {"v": 1, "t": now, "t_et": et_str(now), "sets": {}}
    sets = {}
    d = feed_dir(folder)
    if d and os.path.isdir(d):
        sets["le_feed"] = d
        if os.path.isdir(os.path.join(d, "shadow")):
            sets["le_feed/shadow"] = os.path.join(d, "shadow")
    for label, path in sets.items():
        names = sorted(os.listdir(path))
        bar_files = [(m.group(1), int(m.group(2)), n) for n in names for m in [BAR_RE.match(n)] if m]
        rep["sets"][label] = _audit_set(path, bar_files, now, since)
    if files:
        loose = []
        for f in files:
            m = BAR_RE.match(os.path.basename(f))
            loose.append((m.group(1) if m else os.path.basename(f), int(m.group(2)) if m else 1, f))
        rep["sets"]["files"] = _audit_set(None, loose, now, since)
    allit = [(lab, lvl, txt) for lab, s in rep["sets"].items() for lvl, txt in s["items"]]
    worst = max((LEVELS.index(lvl) for _, lvl, _ in allit), default=0)
    rep["verdict"] = "BAD" if worst == 3 else "WARN" if worst == 2 else "OK"
    rep["n_files"] = sum(len(s["files"]) for s in rep["sets"].values())
    return rep


def _audit_set(path, bar_files, now, since) -> dict:
    out = {"files": {}, "pairs": {}, "items": []}
    rows_by = {}
    for root, mins, name in bar_files:
        p = os.path.join(path, name) if path else name
        data = _read(p)
        label = os.path.basename(name)
        if data is None:
            out["items"].append(["warn", f"{label}: cannot be read"])
            continue
        pb = parse_bars(data)
        r = check_bars(pb["rows"], mins * 60, now=now, since=since)
        r.update({"junk": pb["junk"], "header": pb["header"], "torn": pb["torn"]})
        if pb["junk"]:
            r["items"].append(["info", f"{pb['junk']} unreadable line(s) skipped"])
        out["files"][label] = r
        rows_by[(root, mins)] = pb["rows"]
        out["items"] += [[lvl, f"{label}: {txt}"] for lvl, txt in r["items"]]
    for (root, mins), rows in rows_by.items():
        if mins == 1 and (root, 5) in rows_by:
            cc = cross_check(rows, rows_by[(root, 5)])
            out["pairs"][root] = cc
            if cc["verdict"] not in ("same", "unknown"):
                out["items"].append(["bad", f"{root} 1m vs 5m: {cc['why']}"])
    if path:
        for root, mins, name in bar_files:
            if mins != 1:
                continue
            op = _read(os.path.join(path, f"{root}_1m_open.csv"), 4096)
            if op is not None:
                out.setdefault("open_files", {})[f"{root}_1m_open.csv"] = _check_open(op, now)
                for lvl, txt in out["open_files"][f"{root}_1m_open.csv"]["items"]:
                    out["items"].append([lvl, f"{root}_1m_open.csv: {txt}"])
            hb = _read(os.path.join(path, f"{root}_hb.csv"))
            if hb is not None:
                b1 = sorted({r[0] for r in rows_by.get((root, 1), [])})
                h = check_hb(hb.decode("utf-8", "replace"), now, b1)
                out.setdefault("heartbeats", {})[f"{root}_hb.csv"] = h
                out["items"] += [[lvl, f"{root}_hb.csv: {txt}"] for lvl, txt in h["items"]]
        last1 = max((r[0] for (rt, m), rows in rows_by.items() if m == 1 for r in rows), default=None)
        st = _read(os.path.join(path, "le_feed_status.txt"), 4096)
        if st is not None:
            s = check_status(st.decode("utf-8", "replace"), now, last1)
            if s:
                out["status"] = s
                out["items"] += [[lvl, f"le_feed_status.txt: {txt}"] for lvl, txt in s["items"]]
        lg = _read(os.path.join(path, "le_feed_log.txt"), 512 * 1024)
        if lg is not None:
            out["log"] = check_log(lg.decode("utf-8", "replace"))
    return out


def _check_open(data: bytes, now) -> dict:
    out = {"items": []}
    try:
        t_s, px_s = data.decode("utf-8", "replace").strip().splitlines()[-1].split(",")[:2]
        t, px = int(float(t_s)), float(px_s)
    except (ValueError, IndexError):
        out["items"].append(["warn", "unreadable"])
        return out
    out.update({"t": t, "t_et": et_str(t), "px": px})
    if t % 60:
        out["items"].append(["bad", "minute stamp not on the minute"])
    if now is not None and market_open(now) and market_open(now - 300) and now - t > 300:
        out["items"].append(["warn", f"not rewritten for {(now - t) // 60} min (no trades reaching the chart?)"])
    return out


def summary_lines(rep: dict) -> list:
    out = [f"HERMES feed audit {rep['t_et']} ET: {rep['verdict']} ({rep['n_files']} bar file(s))"]
    for lab, s in rep["sets"].items():
        for name, f in s["files"].items():
            cov = f.get("coverage") or {}
            out.append(f"  {lab}/{name}: {f.get('bars', 0)} bars {f.get('first_et', '-')} .. {f.get('last_et', '-')} ET, "
                       f"coverage {cov.get('pct')}%, stamps {f.get('stamps', {}).get('verdict', '-')}")
        for lvl, txt in s["items"]:
            if lvl != "ok":
                out.append(f"  [{lvl}] {lab}: {txt}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="HERMES stage 1: read-only NinjaTrader bar-feed audit (docs/HERMES.md)")
    ap.add_argument("--dir", help="le_feed folder or the NinjaTrader 8 folder (default: the PC's)")
    ap.add_argument("--file", action="append", help="a bar CSV (repeatable); with no --dir only these are read")
    ap.add_argument("--now", type=int, help="unix time to judge staleness against (default: now)")
    ap.add_argument("--days", type=float, help="gaps / frozen runs only from the last N days")
    ap.add_argument("--json", action="store_true", help="print the full report as JSON")
    ap.add_argument("--out", help="also write the JSON report here (the only file this tool ever writes)")
    a = ap.parse_args(argv)
    folder = a.dir
    if folder is None and not a.file:
        try:
            if ROOT not in sys.path:
                sys.path.insert(0, ROOT)
            from engine.ninjatrader import default_folder
            folder = default_folder()
        except Exception:  # noqa: BLE001
            folder = None
    rep = audit(folder, a.file, a.now, a.days)
    if not rep["n_files"]:
        print("HERMES: no bar files found (is this the NinjaTrader 8 or le_feed folder?)")
        return 2
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=1)
    print(json.dumps(rep, indent=1) if a.json else "\n".join(summary_lines(rep)))
    return 1 if rep["verdict"] == "BAD" else 0


if __name__ == "__main__":
    sys.exit(main())
