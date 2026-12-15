"""DATA HEALTH (day-brief 2026-11-20, TOP25 idea #5): how fresh is every price file in data/?

    python tools/data_health.py            # one line per file + the Board line
    python tools/board.py read             # prints the DATA line (and posts a Board note for a file that just went stale)

For each data/<NAME>.csv price file (NQ / ES bars from TradingView + the PC, VIX / VXN / CBOE vol / GEX daily closes): the
newest bar, its CME trading day, and how many completed CME sessions have passed since (weekends and CME full closures do not
count; engine/cme_calendar). Stale = more than 3 sessions behind. A file that turns stale gets ONE Board note (kind
claude_note, data.keys ["data_stale:<file>:<newest day>", ...], data/board/shared.jsonl; one note for all newly stale
files): the same file at the same newest day is never noted twice. Futures and CBOE files only (no Yahoo); one-off exports (tv_*.csv) are skipped. Read only otherwise.
Test: python -X utf8 -m tests.test_data_health
    python -X utf8 tools/data_health.py --page   # h5-datahealth: nq/data_health.json for the phone page nq/datahealth.html
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
DATA = os.path.join(ROOT, "data")
ET = ZoneInfo("America/New_York")
STALE_SESSIONS = 3
SKIP = re.compile(r"^(tv_|_)")
WHY = {"ES": "ES research bars come from the PC's ES / MES feed: run python tools/data_pull.py --latest (the PC must be on)",
       "VIX": "CBOE daily close: run python tools/context_refresh.py", "VXN": "CBOE daily close: run python tools/context_refresh.py",
       "CBOE": "CBOE vol closes: run python tools/context_refresh.py", "GEX": "SqueezeMetrics GEX: run python tools/context_refresh.py",
       "1d": "daily bars: python tools/data_pull.py --latest rebuilds them from the 1h bars (import_futures.build_daily)"}


def _last_line(path: str) -> str | None:
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            n = fh.tell()
            fh.seek(max(0, n - 4096))
            lines = [x for x in fh.read().decode("utf-8", "replace").splitlines() if x.strip()]
        return lines[-1] if lines else None
    except OSError:
        return None


def _header(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.readline().strip().lower()
    except OSError:
        return ""


def trading_day(t: dt.datetime) -> dt.date:
    """CME day of an ET moment (18:00 ET starts the next day)."""
    return (t + dt.timedelta(hours=6)).date()


def newest(path: str):
    """(newest bar as an ET datetime or a date, its trading day) or (None, None)."""
    h = _header(path)
    last = _last_line(path)
    if not last or not h:
        return None, None
    first = last.split(",")[0].strip()
    try:
        if h.startswith("time"):
            e = dt.datetime.fromtimestamp(int(float(first)), ET)
            return e, trading_day(e)
        if h.startswith("date"):
            d = dt.date.fromisoformat(first[:10])
            return d, d
    except ValueError:
        pass
    return None, None


def _closed(d: dt.date) -> bool:
    if d.weekday() >= 5:
        return True
    try:
        from engine import cme_calendar
        return bool(cme_calendar.full_closure(d.isoformat()))
    except Exception:  # noqa: BLE001
        return False


def last_session(now: dt.datetime) -> dt.date:
    """The newest CME session that has finished (17:00 ET) by `now`."""
    d = now.date() if now.hour >= 17 else now.date() - dt.timedelta(days=1)
    while _closed(d):
        d -= dt.timedelta(days=1)
    return d


def sessions_behind(day: dt.date, now: dt.datetime) -> int:
    end = last_session(now)
    n, d = 0, day + dt.timedelta(days=1)
    while d <= end:
        if not _closed(d):
            n += 1
        d += dt.timedelta(days=1)
    return n


def check(now=None, data_dir: str = DATA) -> list:
    now = dt.datetime.fromtimestamp(int(now), ET) if isinstance(now, (int, float)) else (now or dt.datetime.now(ET))
    out = []
    for name in sorted(os.listdir(data_dir)):
        if not name.endswith(".csv") or SKIP.match(name):
            continue
        p = os.path.join(data_dir, name)
        e, day = newest(p)
        if day is None:
            continue
        n = sessions_behind(day, now)
        stem = name[:-4]
        why = WHY.get(stem.split("_")[0]) or (WHY["1d"] if stem.endswith("_1d") and stem.split("_")[0] in ("NQ", "ES") else None)
        out.append({"file": name, "day": day.isoformat(), "sessions": n, "stale": n > STALE_SESSIONS,
                    "why": why if n > STALE_SESSIONS else None})
    return out


def line(rows: list) -> str:
    """The Board's one line: fresh files grouped, stale ones named with their age."""
    if not rows:
        return "DATA  no price files found in data/"
    fresh = [r for r in rows if not r["stale"]]
    stale = [r for r in rows if r["stale"]]
    fd = max((r["day"] for r in fresh), default=None)
    head = f"DATA  {len(fresh)} of {len(rows)} files fresh" + (f" (newest {fd[5:]})" if fd else "")
    if not stale:
        return head + ": all within 3 sessions"
    grp = {}
    for r in stale:
        grp.setdefault((r["day"], r["sessions"]), []).append(r["file"][:-4])
    bits = [f"{', '.join(v)} end {d[5:]} ({n} sessions)" for (d, n), v in sorted(grp.items(), key=lambda kv: (kv[0][0], kv[1]))]
    return head + " | STALE: " + "; ".join(bits)


def note_stale(rows: list, path: str | None = None, now=None, write=True) -> list:
    """ONE Board note naming every file that is stale at a newest day not noted before (data.keys = one key per file, so a
    file is never noted twice for the same newest day). -> [the note] or []."""
    from engine import board_events as B
    path = path or B.shared_file()
    seen = set()
    try:
        with open(path, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    d = json.loads(ln).get("data") or {}
                except ValueError:
                    continue
                seen.update(k for k in (d.get("keys") or []) if isinstance(k, str))
    except OSError:
        pass
    new = [r for r in rows if r["stale"] and f"data_stale:{r['file']}:{r['day']}" not in seen]
    if not new:
        return []
    grp = {}
    for r in new:
        grp.setdefault((r["day"], r["sessions"]), []).append(r["file"][:-4])
    text = "Data stale (more than 3 sessions): " + "; ".join(f"{', '.join(v)} end {d} ({n} sessions)" for (d, n), v in sorted(grp.items()))
    whys = sorted({r["why"].split(" (")[0] for r in new if r.get("why")})
    if whys:
        text += ". Why: " + "; ".join(whys)
    rec = B.make("claude_note", "", text, {"keys": [f"data_stale:{r['file']}:{r['day']}" for r in new]}, src="claude", t=now)
    if rec is None:
        return []
    if write:
        B.append(rec, path)
    return [rec]


def note_fresh(rows: list, path: str | None = None, now=None, write=True) -> list:
    """day-healthqa 2026-11-27: the stale note never got an "all clear", so an old "Data stale ..." stayed the newest data event on
    the Board for days (the 00:02 note on Nov 27 named files that were fresh again a few hours later). When EVERY file is fresh and
    the newest data note is a stale one, ONE note says so (keys ["data_fresh:<newest day>"]; never twice for the same day). -> [note] | []."""
    if not rows or any(r.get("stale") for r in rows):
        return []
    from engine import board_events as B
    path = path or B.shared_file()
    last = None
    try:
        with open(path, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                ks = [k for k in ((d.get("data") or {}).get("keys") or []) if isinstance(k, str)]
                if any(k.startswith(("data_stale:", "data_fresh:")) for k in ks):
                    last = ks
    except OSError:
        return []
    if not last or not any(k.startswith("data_stale:") for k in last):
        return []
    newest = max(str(r["day"]) for r in rows)
    text = f"Data fresh again: all {len(rows)} price files within {STALE_SESSIONS} sessions (newest {newest}). The earlier 'Data stale' note no longer applies."
    rec = B.make("claude_note", "", text, {"keys": [f"data_fresh:{newest}"]}, src="claude", t=now)
    if rec is None:
        return []
    if write:
        B.append(rec, path)
    return [rec]


# ================================================================================================ the phone page (h5-datahealth 2026-12-02)
# python -X utf8 tools/data_health.py --page   -> tools/web_public/nq/data_health.json (nq/datahealth.html reads it; GET only)
# Per data/ file: rows, last bar (ET), sessions behind, gaps in the last 30 closed CME sessions (missing bars inside each session's
# 18:00-17:00 ET window, early closes from engine/cme_calendar; whole sessions without a bar), duplicate / out-of-order times, bad
# OHLC bars. Cross-checks: NQ 5m vs the NQ 1m resampled to 5m, NQ 5m vs the PC's chart bars (data/pc_live/NQ_5m.csv, h5-pullrobust)
# and vs branch pc-data when it has been fetched. Prices only, no account names or ids (public site). Read only apart from the json.
PAGE_OUT = os.path.join(ROOT, "tools", "web_public", "nq", "data_health.json")
PAGE_SESSIONS = 30
TF_S = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600}
GAP_OK = {"1m": 15, "5m": 3, "15m": 1, "1h": 0}          # missing bars a session may lack before it counts (thin overnight 1m)
TICK = 0.25
CORE = ("NQ_1m.csv", "NQ_5m.csv", "VIX_1d.csv")           # the live loop / LIT target need these: a problem here is red


def sessions_list(now: dt.datetime, n: int = PAGE_SESSIONS) -> list:
    """The last n closed CME sessions (dates), oldest first."""
    d, out = last_session(now), []
    while len(out) < n:
        if not _closed(d):
            out.append(d)
        d -= dt.timedelta(days=1)
    return out[::-1]


def _window(day: dt.date) -> tuple:
    """(start, end) unix seconds of a session: 18:00 ET the evening before -> 17:00 ET (or the early close)."""
    try:
        from engine import cme_calendar
        ec = cme_calendar.early_close(day.isoformat())
    except Exception:  # noqa: BLE001
        ec = None
    prev = day - dt.timedelta(days=1)
    while prev.weekday() == 5:                              # a Monday session opens Sunday 18:00
        prev -= dt.timedelta(days=1)
    a = dt.datetime(prev.year, prev.month, prev.day, 18, 0, tzinfo=ET)
    m = ec if ec else 17 * 60
    z = dt.datetime(day.year, day.month, day.day, m // 60, m % 60, tzinfo=ET)
    return int(a.timestamp()), int(z.timestamp())


def _cash_holiday(d: dt.date) -> bool:
    """A US cash-market holiday (CBOE indices print nothing) on which CME runs a 13:00 ET short session: MLK, Presidents,
    Memorial, Juneteenth, July 4, Labor, Thanksgiving (engine/cme_calendar)."""
    try:
        from engine import cme_calendar
        return cme_calendar.early_close(d.isoformat()) == 13 * 60
    except Exception:  # noqa: BLE001
        return False


def _read(path: str):
    import pandas as pd
    try:
        return pd.read_csv(path)
    except Exception:  # noqa: BLE001
        return None


def _et_txt(t) -> str:
    return dt.datetime.fromtimestamp(int(t), ET).strftime("%a %b %d %H:%M ET")


def file_health(name: str, now: dt.datetime, sess: list, data_dir: str = DATA) -> dict | None:
    """One card's numbers for data/<name>."""
    import numpy as np
    df = _read(os.path.join(data_dir, name))
    if df is None or not len(df.columns):
        return {"file": name, "rows": 0, "status": "red", "say": "missing or unreadable"}
    stem = name[:-4]
    tf = stem.split("_")[-1]
    r = {"file": name, "rows": int(len(df)), "tf": tf}
    col = df.columns[0]
    if col == "date":
        ds = sorted(set(df["date"].astype(str).str[:10]))
        r["dups"] = int(df["date"].duplicated().sum())
        r["order"] = int((df["date"].astype(str) < df["date"].astype(str).shift(1)).sum())
        last_day = dt.date.fromisoformat(ds[-1]) if ds else None
        r["last"] = ds[-1] if ds else None
        miss = [d.isoformat() for d in sess if d.isoformat() not in set(ds) and not _cash_holiday(d)]
        # a daily close of today's session may not be out yet: the newest session missing alone is "behind", not a gap
        r["missing_sessions"] = [d for d in miss if last_day and d <= last_day.isoformat()]
        r["gap_sessions"] = len(r["missing_sessions"])
        r["worst"] = []
        r["bad_ohlc"] = 0
    elif col == "time":
        t = df["time"].to_numpy(np.int64)
        r["dups"] = int(len(t) - len(np.unique(t)))
        r["order"] = int((np.diff(t) < 0).sum())
        last_t = int(t.max()) if len(t) else None
        bar = TF_S.get(tf)
        r["last"] = (dt.datetime.fromtimestamp(last_t, dt.timezone.utc).date().isoformat() if tf == "1d" else
                     _et_txt(last_t + (bar or 0))) if last_t else None
        last_day = trading_day(dt.datetime.fromtimestamp(last_t, ET)) if last_t else None
        o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        a0 = _window(sess[0])[0]
        keep = t >= a0
        r["bad_ohlc"] = int(((h[keep] + 1e-9 < np.maximum(o[keep], c[keep])) | (l[keep] - 1e-9 > np.minimum(o[keep], c[keep]))
                             | (c[keep] <= 0)).sum())
        tt = np.unique(t[keep])
        worst, missing, gap_n = [], [], 0
        if tf == "1d":
            days = {dt.datetime.fromtimestamp(int(x), dt.timezone.utc).date() for x in tt}     # daily bars sit at 00:00 UTC
            missing = [d.isoformat() for d in sess if d not in days and last_day and d <= last_day]
        elif bar:
            for d in sess:
                if last_day and d > last_day:
                    continue
                a, z = _window(d)
                exp = (z - a) // bar
                got = int(((tt >= a) & (tt < z)).sum())
                if got == 0:
                    missing.append(d.isoformat())
                    continue
                lack = max(0, exp - got)
                if lack > GAP_OK.get(tf, 0):
                    gap_n += 1
                    worst.append([d.isoformat(), lack, int(exp)])
        r["missing_sessions"] = missing
        r["gap_sessions"] = gap_n + len(missing)
        r["worst"] = sorted(worst, key=lambda x: -x[1])[:4]
    else:
        return None
    r["day"] = last_day.isoformat() if last_day else None
    r["behind"] = sessions_behind(last_day, now) if last_day else 99
    r["stale"] = r["behind"] > 1
    bad = r["dups"] or r["order"] or r["bad_ohlc"]
    lvl = "red" if bad or (r["stale"] and name in CORE) else "amber" if (r["stale"] or r["gap_sessions"]) else "green"
    r["status"] = lvl
    bits = []
    if r["stale"]:
        bits.append(f"{r['behind']} sessions behind")
    if r["dups"]:
        bits.append(f"{r['dups']} duplicate bars")
    if r["order"]:
        bits.append(f"{r['order']} out of order")
    if r["bad_ohlc"]:
        bits.append(f"{r['bad_ohlc']} bad bars (high/low outside open/close)")
    if r["missing_sessions"]:
        bits.append(f"{len(r['missing_sessions'])} session(s) with no bars")
    if r["gap_sessions"] - len(r["missing_sessions"]) > 0:
        bits.append(f"{r['gap_sessions'] - len(r['missing_sessions'])} session(s) with holes")
    r["say"] = "; ".join(bits) if bits else f"clean: last {PAGE_SESSIONS} sessions complete, no duplicates"
    return r


def _compare(a, b, label: str, since: int) -> dict:
    """Closes of two 5m frames on their common bars since `since`."""
    import numpy as np
    x = a[a["time"] >= since].set_index("time")["close"]
    y = b[b["time"] >= since].set_index("time")["close"]
    j = x.to_frame("a").join(y.to_frame("b"), how="inner")
    if not len(j):
        return {"what": label, "status": "grey", "n": 0, "say": "no common bars yet"}
    d = (j["a"] - j["b"]).abs()
    off = int((d > TICK + 1e-9).sum())
    share = off / len(j)
    mx = float(d.max())
    lvl = "green" if share <= 0.015 else "amber" if share <= 0.10 else "red"
    worst = j.index[int(np.argmax(d.to_numpy()))]
    return {"what": label, "status": lvl, "n": int(len(j)), "off": off, "max_pts": round(mx, 2),
            "say": f"{len(j):,} common bars; {off:,} closes differ by more than 1 tick" + (f" (largest {mx:g} pts at {_et_txt(worst)})" if off else "")}


_MONTH = {"03": "H", "06": "M", "09": "U", "12": "Z"}


def on_anchor(live, data_dir: str = DATA):
    """The PC's chart bars carry their contract ("MNQ 12-26"); data/NQ_5m.csv is back-adjusted onto the newest contract
    (data/NQ_rolls.json). Lift each old-contract bar by the gaps of every roll from its contract on, so both sides compare
    in one price space (finder 12-14: the 12-26 bars read 276.75 off = exactly the Z26->H27 gap, a false red).
    -> (frame, "MNQ 12-26 +276.75" text or "")."""
    if "sym" not in live.columns:
        return live, ""
    try:
        with open(os.path.join(data_dir, "NQ_rolls.json"), encoding="utf-8") as fh:
            rolls = json.load(fh).get("rolls", [])
    except (OSError, ValueError):
        return live, ""
    live = live.copy()
    said = []
    for lab in sorted({str(v) for v in live["sym"].dropna().unique()}):
        m = re.search(r"(\d{2})-(\d{2})$", lab)
        code = f"NQ{_MONTH.get(m.group(1), '?')}{m.group(2)}" if m else None
        i = next((k for k, r in enumerate(rolls) if r.get("from") == code), None)
        if i is None:
            continue
        gap = sum(float(r.get("gap", 0)) for r in rolls[i:])
        if gap:
            rows = live["sym"].astype(str) == lab
            for col in ("open", "high", "low", "close"):
                live.loc[rows, col] = live.loc[rows, col] + gap
            said.append(f"{lab} {gap:+g}")
    return live, ", ".join(said)


def cross_checks(sess: list, data_dir: str = DATA) -> list:
    out = []
    since = _window(sess[0])[0]
    n5, n1 = _read(os.path.join(data_dir, "NQ_5m.csv")), _read(os.path.join(data_dir, "NQ_1m.csv"))
    if n5 is not None and n1 is not None and len(n1):
        g = n1[n1["time"] >= since].copy()
        g["time"] = (g["time"] // 300) * 300
        r = g.groupby("time").agg(close=("close", "last")).reset_index()
        out.append(_compare(n5, r, "NQ 5m vs NQ 1m resampled", since))
    else:
        out.append({"what": "NQ 5m vs NQ 1m resampled", "status": "red", "n": 0, "say": "NQ_5m.csv or NQ_1m.csv missing"})
    live = _read(os.path.join(data_dir, "pc_live", "NQ_5m.csv"))
    if live is not None and n5 is not None and len(live):
        live, lifted = on_anchor(live, data_dir)
        c = _compare(n5, live, "NQ 5m vs the PC's chart bars", since)
        if lifted:
            c["say"] += f" (the PC's old-contract bars lifted by the recorded roll: {lifted})"
        lt = int(live["time"].max())
        c["say"] += f"; the PC's bars run to {_et_txt(lt + 300)}"
        c["ahead"] = int((live["time"] > int(n5["time"].max())).sum())
        if c["ahead"]:
            c["say"] += f" ({c['ahead']} bars newer than data/NQ_5m.csv)"
        out.append(c)
    else:
        out.append({"what": "NQ 5m vs the PC's chart bars", "status": "grey", "n": 0,
                    "say": "data/pc_live/NQ_5m.csv not there yet (tools/data_pull.py --nightly saves the PC's hourly chart posts)"})
    out.append(pc_data_branch(data_dir, n5, since))
    return out


def pc_data_branch(data_dir: str, n5, since: int) -> dict:
    """NQ 5m vs the PC's nightly push on branch pc-data, when a local ref of it exists (no network here)."""
    import subprocess
    lab = "NQ 5m vs branch pc-data"
    ref = None
    for cand in ("refs/remotes/origin/pc-data", "refs/remotes/olympus/pc-data", "refs/heads/pc-data"):
        r = subprocess.run(["git", "-C", ROOT, "rev-parse", "-q", "--verify", cand], capture_output=True, text=True)
        if r.returncode == 0:
            ref = cand
            break
    if not ref:
        return {"what": lab, "status": "grey", "n": 0, "say": "branch pc-data not fetched / not there yet"}
    r = subprocess.run(["git", "-C", ROOT, "ls-tree", "-r", "--name-only", ref], capture_output=True, text=True)
    files = [f for f in r.stdout.splitlines() if re.search(r"(^|/)(M?NQ)_5m\.csv(\.gz)?$", f)]
    if not files or n5 is None:
        return {"what": lab, "status": "grey", "n": 0, "say": f"branch pc-data has no NQ / MNQ 5m bar file ({len(r.stdout.splitlines())} files)"}
    import gzip
    import io
    import pandas as pd
    frames = []
    for f in files[-40:]:
        b = subprocess.run(["git", "-C", ROOT, "show", f"{ref}:{f}"], capture_output=True).stdout
        try:
            frames.append(pd.read_csv(io.BytesIO(gzip.decompress(b) if f.endswith(".gz") else b)))
        except Exception:  # noqa: BLE001
            continue
    frames = [x for x in frames if "time" in x.columns and "close" in x.columns]
    if not frames:
        return {"what": lab, "status": "grey", "n": 0, "say": "branch pc-data: bar files in another layout (not compared)"}
    pcb = pd.concat(frames).drop_duplicates("time", keep="last")
    return _compare(n5, pcb, lab, since)


def page(now=None, data_dir: str = DATA) -> dict:
    now = dt.datetime.fromtimestamp(int(now), ET) if isinstance(now, (int, float)) else (now or dt.datetime.now(ET))
    sess = sessions_list(now)
    files = []
    for name in sorted(os.listdir(data_dir)):
        if not name.endswith(".csv") or SKIP.match(name):
            continue
        r = file_health(name, now, sess, data_dir)
        if r:
            files.append(r)
    cross = cross_checks(sess, data_dir)
    order = {"red": 0, "amber": 1, "green": 2, "grey": 3}
    files.sort(key=lambda r: (order.get(r["status"], 3), r["file"]))
    allr = files + [c for c in cross if c["status"] != "grey"]
    worst = min((order[x["status"]] for x in allr), default=3)
    lvl = {0: "red", 1: "amber", 2: "green", 3: "grey"}[worst]
    nred = sum(1 for x in allr if x["status"] == "red")
    namb = sum(1 for x in allr if x["status"] == "amber")
    newest = max((r["day"] for r in files if r.get("day")), default=None)
    if lvl == "green":
        say = f"All {len(files)} data files clean and current (newest session {newest})."
    else:
        first = next(x for x in allr if x["status"] == lvl)
        cnt = ", ".join(x for x in (f"{nred} red" if nred else "", f"{namb} amber" if namb else "") if x)
        say = (f"{cnt} of {len(allr)} checks. " if cnt else "") + \
              f"{first.get('file') or first.get('what')}: {first['say']}."
    return {"v": 1, "kind": "data-health", "built": now.strftime("%Y-%m-%d %H:%M ET"), "built_t": int(now.timestamp()),
            "status": lvl, "say": say, "sessions": PAGE_SESSIONS, "from": sess[0].isoformat(), "to": sess[-1].isoformat(),
            "last_session": last_session(now).isoformat(), "files": files, "cross": cross,
            "how": "python -X utf8 tools/data_health.py --page (the nightly pull: python -X utf8 tools/data_pull.py --nightly)"}


def write_page(rec: dict, out: str = PAGE_OUT) -> str:
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, out)
    return out



def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--page" in argv:
        rec = page()
        write_page(rec)
        print(f"{rec['status'].upper()}: {rec['say']}")
        for f in rec["files"] + rec["cross"]:
            print(f"  [{f['status']:<5}] {f.get('file') or f.get('what')}: {f['say']}")
        print(f"wrote {os.path.relpath(PAGE_OUT, ROOT)}")
        return 0
    rows = check()
    for r in rows:
        print(f"  {r['file']:<20} {r['day']}  {r['sessions']:>3} sessions" + ("  STALE" if r["stale"] else "")
              + (f"  ({r['why']})" if r.get("why") else ""))
    print(line(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
