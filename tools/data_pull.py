"""Claude's side of the data pipe (engine/datapipe.py, docs/DATA_PIPE.md): the PC's days (NinjaTrader bars + trades) into data/.

    python tools/data_pull.py --latest           # THE way (night-data 2026-11-18): ask the PC over ntfy (engine/datafeed.py), wait
                                                 # (it answers within ~5 min outside 01:50-16:00 ET), unzip into data/pc_days/,
                                                 # append the new bars to data/NQ_1m / NQ_5m / ES_5m.csv (+ coarser files), queue
    python tools/data_pull.py --latest --edge    # + tools/edge_health.py on the fresh data/
    python tools/data_pull.py --latest --wait 0  # only ask (or use an answer already on the topic); run it again later
    python tools/data_pull.py --feed-status      # the answers on the topic (3 h) and the last pull, nothing written
    python -X utf8 tools/data_pull.py --nightly  # h5-pullrobust: THE scheduled run (19:25 ET): PC answer + branch pc-data + the PC's
                                                 # chart posts (data/pc_live/NQ_5m.csv) + CBOE/GEX/VIX + data/pull_status.json (stale)
    python -X utf8 tools/data_pull.py --catchup  # night-1215-datapull: the retry / backfill run (late answers, never a 2nd open ask;
                                                 # nothing asked when the bars are current; docs/DATA_PIPE.md)
    python -X utf8 tools/data_pull.py --commit-data  # commit the bars a pull appended (a roll rewrite is refused for the lead)
    python tools/data_pull.py --live-only        # only the PC's signed hourly chart posts (ntfy keeps 12 h) -> data/pc_live/NQ_5m.csv
    python tools/data_pull.py --latest --of      # day-ofready: + the order-flow summaries (engine/ofsum.py, 400 days back), then
                                                 # research/orderflow/of_battery.py runs after every --latest (--no-battery skips)

The old route (the PC's git push to the backup's branch `data`) is OFF on the PC (the backup repo is public; no push sign-in):
    git fetch olympus data                       # what the plain command does first (the backup repo dcondax1-wq/olympus)
    python tools/data_pull.py                    # fetch, copy new days to data/pc_days/, import the bars, queue the proposals
    python tools/data_pull.py --review           # + the ZEUS daily review of the newest day, rebuilt here from the same files
    python tools/data_pull.py --edge             # + tools/edge_health.py on the now-current data/
    python tools/data_pull.py --no-import        # copy only (data/NQ_*.csv untouched)
    python tools/data_pull.py --ref <rev>        # read another ref (tests, or an already fetched branch); --no-fetch skips git fetch

What it imports (futures only: NinjaTrader bars of the owner's PC, never Yahoo / CFD):
  GC / SI (else MGC / SIL) 1-minute bars around the Kalshi K8 windows (04:45-05:45, 15:45-17:15 ET) when the PC has a chart of
         them -> data/metals/<SYM>_1m.csv (append-only, with the chart contract per bar: import_metals)
  NQ  <- bars/NQ_1m (an NQ chart) else bars/MNQ_1m (same index points, research/writeups/mnq-vs-nq-feed.md), then 5m for days
         without 1m; ES <- ES else MES. Through data/import_futures._finish (builds 5m / 15m / 1h, the roll file applied), and ONLY
         bars newer than the newest bar already in data/<SYM>_1m.csv / _5m.csv: the TradingView exports are never overwritten
         (the research baselines stay reproducible). The overlap with the exports is price-checked first (median 5 pts a
         session, import_futures._check_price_space); a chart on a contract other than the roll file's anchor (the December
         roll: "MNQ 03-27" vs anchor NQZ26) is refused with the fix (record the roll in data/NQ_rolls.json), never mixed.
  proposals.jsonl of every day -> research/zeus_queue.jsonl (de-duplicated by id): ideas for Claude to TEST, never applied.
Nothing here trades or touches a live setting.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import os
import re
import secrets
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "pc_days")                     # gitignored
QUEUE = os.path.join(ROOT, "research", "zeus_queue.jsonl")
REPO = ROOT                                             # the git repo read (tests point it at a scratch repo)
PREFER = {"NQ": ("NQ", "MNQ"), "ES": ("ES", "MES")}
MONTH = {"03": "H", "06": "M", "09": "U", "12": "Z"}


def git(args, binary=False, timeout=300):
    r = subprocess.run(["git", "-C", REPO, *args], capture_output=True, timeout=timeout)
    return r.returncode, (r.stdout if binary else r.stdout.decode("utf-8", "replace")), r.stderr.decode("utf-8", "replace")


def fetch(remote: str = "olympus") -> tuple:
    """git fetch <remote> data. The remote is added from update_source.json (no user part) when missing."""
    c, _o, _e = git(["remote", "get-url", remote])
    if c:
        try:
            src = json.load(open(os.path.join(REPO, "update_source.json"), encoding="utf-8"))
            url = re.sub(r"(https?://)[^@/\s]+@", r"\1", str(src.get("url") or ""))
            if url:
                git(["remote", "add", remote, url])
        except Exception:
            pass
    c, _o, e = git(["fetch", "-q", remote, "data"])
    return c == 0, e.strip()[-300:]


def list_days(ref: str) -> dict:
    """{day: [paths inside the day folder]} on ref."""
    c, o, _e = git(["ls-tree", "-r", "--name-only", ref, "days/"])
    out: dict = {}
    for p in (o.splitlines() if c == 0 else []):
        m = re.match(r"days/(\d{4}-\d{2}-\d{2})/(.+)$", p)
        if m:
            out.setdefault(m.group(1), []).append(m.group(2))
    return out


def copy_days(ref: str, out_dir: str = OUT, force: bool = False) -> list:
    """Write every day folder of ref into out_dir/<day>/ (a day whose manifest is unchanged is skipped). -> days written."""
    done = []
    for day, paths in sorted(list_days(ref).items()):
        d = os.path.join(out_dir, day)
        c, man, _e = git(["show", f"{ref}:days/{day}/manifest.json"], binary=True)
        mp = os.path.join(d, "manifest.json")
        if not force and c == 0 and os.path.exists(mp) and open(mp, "rb").read() == man:
            rv = os.path.join(d, "review.json")
            if "review.json" not in paths or os.path.exists(rv):
                continue
        for p in paths:
            c, b, _e = git(["show", f"{ref}:days/{day}/{p}"], binary=True)
            if c:
                continue
            fp = os.path.join(d, *p.split("/"))
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            with open(fp, "wb") as fh:
                fh.write(b)
        done.append(day)
    return done


def _contract_code(chart: str | None) -> str | None:
    m = re.search(r"(\d{2})-(\d{2})$", str(chart or "").strip())
    return f"{MONTH.get(m.group(1), '?')}{m.group(2)}" if m else None


def anchor_code(sym: str, data_dir: str = DATA) -> str | None:
    try:
        a = json.load(open(os.path.join(data_dir, f"{sym}_rolls.json"), encoding="utf-8")).get("anchor") or ""
        return a[-3:] if len(a) >= 3 else None
    except Exception:
        return None


def complete_days(out_dir: str = OUT) -> list:
    """The pulled days whose session had closed when they were packed (manifest "partial": false). Only these go into data/:
    an unfinished session is sent again (complete) by the next answer, so no bar is ever skipped or doubled."""
    out = []
    try:
        names = sorted(p for p in os.listdir(out_dir) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p))
    except OSError:
        return out
    for d in names:
        try:
            with open(os.path.join(out_dir, d, "manifest.json"), encoding="utf-8") as fh:
                man = json.load(fh)
        except Exception:
            continue
        if isinstance(man, dict) and not man.get("partial"):
            out.append(d)
    return out


def _has_rows(files: dict, day_dir: str, path: str) -> bool:
    """A bars file with rows: the manifest's count, else (a pc-data day of the first dock version) the file itself, decoded."""
    info = files.get(path)
    if not isinstance(info, dict):
        return False
    if "rows" in info:
        return bool(info.get("rows"))
    try:
        from engine import pcbars
        with open(os.path.join(day_dir, *path.split("/")), "rb") as fh:
            return len(pcbars.decode(fh.read())) > 0
    except Exception:  # noqa: BLE001
        return False


ROLL_JUMP_PCT = 0.005    # a bar-to-bar jump this big (0.5% of the price: ~135 NQ pts, ~37 ES pts) = the chart reached its rollover


def same_basis_days(sym: str, out_dir: str = OUT, data_dir: str = DATA, days: list | None = None) -> tuple:
    """(days, note) (cloud 2026-12-14): pulled days whose manifest names the contract AFTER data/<sym>_rolls.json's anchor but
    whose bars are still the anchor's prices. NinjaTrader's merged chart (MNQ 03-27, rollover offset 0) shows the old contract's
    own bars until ITS rollover date: the Dec 3 overlap equalled data/NQ_5m.csv to the tick while the PC's live MNQ 03-27 price
    sat ~270 pts higher. Proof needed: >= 20 bars shared with data/<sym>_5m.csv, >= 90% of them equal to the tick, and no
    bar-to-bar jump of a roll's size (ROLL_JUMP_PCT) after them. Those days import as the anchor; the day of the first such
    jump and every day after wait for the roll (never shifted on a guess). ([], None) when nothing qualifies."""
    import numpy as np
    import pandas as pd
    from engine import pcbars
    anchor = anchor_code(sym, data_dir)
    nxt = _next_code(anchor) if anchor else None
    p5 = os.path.join(data_dir, f"{sym}_5m.csv")
    if not nxt or not os.path.exists(p5):
        return [], None
    got = []
    for day in sorted(days if days is not None else complete_days(out_dir)):
        d = os.path.join(out_dir, day)
        try:
            man = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
        except Exception:
            continue
        files = man.get("files") or {}
        root = next((r for r in PREFER[sym] if _has_rows(files, d, f"bars/{r}_5m.csv.gz")), None)
        if root is None or _contract_code((man.get("chart") or {}).get(root)) != nxt:
            continue
        with open(os.path.join(d, "bars", f"{root}_5m.csv.gz"), "rb") as fh:
            got.append((day, pcbars.decode(fh.read())))
    if not got:
        return [], None
    new5 = pcbars.tidy(pd.concat([f for _d, f in got]))
    old5 = pd.read_csv(p5)
    m = old5[["time", "close"]].drop_duplicates("time", keep="last").merge(new5[["time", "close"]], on="time", suffixes=("_o", "_n"))
    if len(m) < 20:
        return [], None
    diff = (m["close_n"] - m["close_o"]).to_numpy(dtype=float)
    if float(np.mean(np.abs(diff) <= 0.25)) < 0.9:
        return [], None
    x = new5.sort_values("time").reset_index(drop=True)
    jump = (x["open"] - x["close"].shift(1)).abs()
    big = x[jump >= ROLL_JUMP_PCT * x["close"].shift(1)]
    stop_day = trading_day_str(int(big["time"].iloc[0])) if len(big) else None
    ok = [d for d, _f in got if stop_day is None or d < stop_day]
    if not ok:
        return [], None
    full_a, full_n = f"{sym}{anchor}", f"{sym}{nxt}"
    note = (f"{sym}: chart says {full_n} but its bars {ok[0]} .. {ok[-1]} are still {full_a} prices (NinjaTrader shows the old "
            f"contract until its rollover date: {len(m)} bars shared with data/, equal to the tick): imported as {full_a}")
    if stop_day:
        j = big.iloc[0]
        note += (f"; a {float(j['open'] - x['close'].shift(1)[big.index[0]]):+.2f} pt jump at {_et_str(int(j['time']))}: from "
                 f"{stop_day} on the days wait for the roll {full_a} -> {full_n}")
    else:
        note += f"; the roll {full_a} -> {full_n} is recorded once the switch shows in the PC's bars or a TradingView export"
    return ok, note


ROLL_JUMP_MAX_PCT = 0.02     # a carry is ~0.9-1.1% of the price a quarter: a bigger "jump" is not a roll
ROLL_JUMP_NOISE_PTS = 2.0    # bar-to-bar open-vs-previous-close noise (p90) in continuous trading must stay under this


def rollover_jump(sym: str, out_dir: str = OUT, data_dir: str = DATA, days: list | None = None) -> dict | None:
    """The roll measured at NinjaTrader's own rollover inside a session (cloud 2026-12-14): the merged MNQ 03-27 chart showed
    December's prices up to Thu 12-10 23:59 ET and March's from Fri 12-11 00:00 ET, a +276.75 step between two CONSECUTIVE
    1-minute bars (no break, so no market move inside it: the bar-to-bar noise there is ~1 pt). That step is the spread at the
    switch, measured, not guessed. Needs ALL of: same_basis_days proved the days before it are the anchor's prices; the first
    roll-sized jump (>= ROLL_JUMP_PCT) of the new-contract days sits between consecutive bars (a session-open jump also holds
    the break's move: those days keep waiting); no second mid-session roll-sized jump; 1m and 5m measure the same step
    (within ROLL_STEADY_PTS); the step is under ROLL_JUMP_MAX_PCT of the price; the noise is under ROLL_JUMP_NOISE_PTS.
    -> {t, gap, gap_1m, uncertainty, day, days} or None."""
    import numpy as np
    import pandas as pd
    from engine import pcbars
    anchor = anchor_code(sym, data_dir)
    nxt = _next_code(anchor) if anchor else None
    if not nxt:
        return None
    ok, _note = same_basis_days(sym, out_dir, data_dir, days)
    if not ok:
        return None
    frames, got_days = {"1m": [], "5m": []}, []
    for day in sorted(days if days is not None else complete_days(out_dir)):
        d = os.path.join(out_dir, day)
        try:
            man = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
        except Exception:
            continue
        files = man.get("files") or {}
        for tf in ("1m", "5m"):
            root = next((r for r in PREFER[sym] if _has_rows(files, d, f"bars/{r}_{tf}.csv.gz")), None)
            if root is None or _contract_code((man.get("chart") or {}).get(root)) != nxt:
                continue
            with open(os.path.join(d, "bars", f"{root}_{tf}.csv.gz"), "rb") as fh:
                frames[tf].append(pcbars.decode(fh.read()))
            if day not in got_days:
                got_days.append(day)
    if not frames["5m"]:
        return None

    def steps(df, secs):
        x = pcbars.tidy(pd.concat(df)).sort_values("time").reset_index(drop=True)
        t = x["time"].to_numpy(dtype=np.int64)
        st = (x["open"] - x["close"].shift(1)).to_numpy(dtype=float)
        cont = np.r_[False, (t[1:] - t[:-1]) == secs]                  # consecutive bars: no break between them
        big = np.abs(st) >= ROLL_JUMP_PCT * x["close"].shift(1).to_numpy(dtype=float)
        return x, t, st, cont, big

    x5, t5, st5, cont5, big5 = steps(frames["5m"], 300)
    first = np.nonzero(big5)[0]
    if not len(first):
        return None
    i = int(first[0])
    if not cont5[i] or int((big5 & cont5).sum()) != 1:                 # at a session open, or two mid-session steps: wait
        return None
    tj, gap5, px = int(t5[i]), float(st5[i]), float(x5["close"].iloc[i - 1])
    if not abs(gap5) <= ROLL_JUMP_MAX_PCT * px:
        return None
    gap1, noise = None, None
    if frames["1m"]:
        x1, t1, st1, cont1, _b1 = steps(frames["1m"], 60)
        k = np.nonzero(t1 == tj)[0]
        if len(k) and cont1[int(k[0])]:
            gap1 = float(st1[int(k[0])])
            if abs(gap1 - gap5) > ROLL_STEADY_PTS:
                return None
        rest = np.abs(st1[cont1 & (t1 != tj)])
        noise = float(np.quantile(rest, 0.9)) if len(rest) >= 50 else None
    if noise is None:
        rest = np.abs(st5[cont5 & (t5 != tj)])
        noise = float(np.quantile(rest, 0.9)) if len(rest) >= 20 else None
    if noise is None or noise > ROLL_JUMP_NOISE_PTS:
        return None
    return {"t": tj, "gap": round(gap5 * 4) / 4, "gap_1m": gap1, "uncertainty": round(noise, 2), "day": trading_day_str(tj),
            "days": got_days, "price_before": px}


def pc_old_price_rolls(sym: str, data_dir: str = DATA) -> list:
    """[(to-contract code 'H27', switch_t, gap)] of the rolls recorded at NinjaTrader's rollover jump: the PC's bars of a day
    named with that contract are still the old contract's prices before switch_t (NinjaTrader keeps them so). New bars get
    the gap in import_futures._finish (apply_rolls, like any raw bar before a switch); import_bars lifts the bars it only
    compares with the file (lift_old_prices) so the price-space check sees one basis."""
    try:
        doc = json.load(open(os.path.join(data_dir, f"{sym}_rolls.json"), encoding="utf-8"))
    except Exception:
        return []
    return [(str(r["to"])[len(sym):], int(r["switch_t"]), float(r["gap"])) for r in doc.get("rolls") or []
            if r.get("method") == "nt_rollover_jump" and r.get("to") and r.get("switch_t") is not None]


def lift_old_prices(df, lifts: list):
    """df with every bar before each pc_old_price_rolls switch moved up by its gap (a copy)."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import import_tv as TV
    for _to3, t_sw, g in lifts:
        if len(df) and int(df["time"].min()) < t_sw:
            df = TV.shift_before(df, t_sw, g)
    return df


def gather(out_dir: str, sym: str, days: list | None = None, data_dir: str = DATA) -> tuple:
    """({tf: frame of the preferred root}, [notes]) over every pulled day."""
    import pandas as pd
    from engine import pcbars
    frames = {"1m": [], "5m": []}
    notes = []
    anchor = anchor_code(sym, data_dir)
    try:
        same, note = same_basis_days(sym, out_dir, data_dir, days)
    except Exception as e:  # noqa: BLE001
        same, note = [], f"{sym}: old-price check of the new-contract days failed ({e.__class__.__name__}: {e}); they wait"
    if note:
        notes.append(note)
    for day in sorted(days if days is not None else complete_days(out_dir)):
        d = os.path.join(out_dir, day)
        try:
            man = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
        except Exception:
            continue
        files = man.get("files") or {}
        for tf in ("1m", "5m"):
            root = next((r for r in PREFER[sym] if _has_rows(files, d, f"bars/{r}_{tf}.csv.gz")), None)
            if root is None:
                continue
            code = _contract_code((man.get("chart") or {}).get(root))
            if anchor and not code:                     # e5-datapath: a pc-data day packed before the dock wrote the contract:
                notes.append(f"{sym} {day}: {root} {tf} chart contract unknown (no 'chart' in its manifest): nothing imported "
                             f"for this day (fails closed at the roll); the PC's next pack carries it")
                continue
            if anchor and code and code != anchor and day in same and code == _next_code(anchor):
                code = anchor                           # still the anchor's own prices (same_basis_days)
            if anchor and code and code != anchor:
                notes.append(f"{sym} {day}: chart on {man['chart'][root]} but data/{sym}_rolls.json is anchored to {anchor}: "
                             f"record the roll first (docs/ROLL_DEC_2026.md; with a measured gap: python data/import_futures.py roll {sym} <gap>), "
                             f"nothing imported for this day")
                continue
            with open(os.path.join(d, "bars", f"{root}_{tf}.csv.gz"), "rb") as fh:
                frames[tf].append(pcbars.decode(fh.read()))
    out = {tf: (pcbars.tidy(pd.concat(v)) if v else pcbars.tidy(None)) for tf, v in frames.items()}
    return out, notes


# ------------------------------------------------------------------------------------------------ the quarterly roll (day-brief 2026-11-20)
NEXT = {"H": ("M", 0), "M": ("U", 0), "U": ("Z", 0), "Z": ("H", 1)}
ROLL_STEADY_PTS = 1.0                                   # 1m and 5m must agree on the offset to this many points


def _next_code(anchor3: str) -> str | None:
    """'Z26' -> 'H27' (the contract after the anchor)."""
    try:
        m, dy = NEXT[anchor3[0]]
        return f"{m}{(int(anchor3[1:]) + dy) % 100:02d}"
    except (KeyError, ValueError, IndexError):
        return None


def roll_from_pc(sym: str, out_dir: str = OUT, data_dir: str = DATA, days: list | None = None, dry: bool = False) -> tuple:
    """The December (any quarterly) roll from the PC's own bars: when pulled days are on the contract AFTER data/<sym>_rolls.json's
    anchor and they share bars with data/<sym>_5m.csv (a day the PC re-sent on the new contract, e.g. the Wednesday of the
    switch), the offset between the two is measured with engine/pcbars.basis_shift (constant, or roll-sized and steady over the
    last shared bars; noise is never taken for a roll). Steady on 5m (and on 1m when both have 1m, within 1 pt) -> the roll is
    recorded (from, to, switch_t = just after the newest bar on file, gap, method pc_merge_basis), the anchor moves to the new
    contract and every data/<sym>_{1m,5m,15m,1h}.csv bar before the switch gets +gap (a backup first, as tools/import_tv.py
    --roll does). Not steady / no shared bars -> nothing written, one line saying why. -> (lines, recorded roll or None)."""
    import pandas as pd
    from engine import pcbars
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import import_tv as TV
    anchor = anchor_code(sym, data_dir)
    nxt = _next_code(anchor) if anchor else None
    if not nxt:
        return [], None
    frames = {"1m": [], "5m": []}
    roll_days = []
    try:
        same = set(same_basis_days(sym, out_dir, data_dir, days)[0])   # still old prices: imported by gather, never a roll
    except Exception:  # noqa: BLE001
        same = set()
    for day in sorted(days if days is not None else complete_days(out_dir)):
        if day in same:
            continue
        d = os.path.join(out_dir, day)
        try:
            man = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
        except Exception:
            continue
        files = man.get("files") or {}
        for tf in ("1m", "5m"):
            root = next((r for r in PREFER[sym] if (files.get(f"bars/{r}_{tf}.csv.gz") or {}).get("rows")), None)
            if root is None or _contract_code((man.get("chart") or {}).get(root)) != nxt:
                continue
            with open(os.path.join(d, "bars", f"{root}_{tf}.csv.gz"), "rb") as fh:
                frames[tf].append(pcbars.decode(fh.read()))
            if day not in roll_days:
                roll_days.append(day)
    if not frames["5m"]:
        return [], None
    new5 = pcbars.tidy(pd.concat(frames["5m"]))
    p5 = os.path.join(data_dir, f"{sym}_5m.csv")
    if not os.path.exists(p5):
        return [f"{sym}: chart on {nxt} (new contract) but no data/{sym}_5m.csv: roll not recorded"], None
    old5 = pd.read_csv(p5)
    shared = int(old5["time"].isin(new5["time"]).sum())
    sh5 = pcbars.basis_shift(old5, new5)
    sh1 = None
    if frames["1m"] and os.path.exists(os.path.join(data_dir, f"{sym}_1m.csv")):
        new1 = pcbars.tidy(pd.concat(frames["1m"]))
        old1 = pd.read_csv(os.path.join(data_dir, f"{sym}_1m.csv"))
        if int(old1["time"].isin(new1["time"]).sum()) >= 20:
            sh1 = pcbars.basis_shift(old1, new1)
    full_old, full_new = f"{sym}{anchor}", f"{sym}{nxt}"
    jr = None
    if shared < 20:                                     # no re-sent day on March prices: NinjaTrader's own rollover step?
        try:
            jr = rollover_jump(sym, out_dir, data_dir, days)
        except Exception:  # noqa: BLE001
            jr = None
    if jr is not None:
        return _record_pc_roll(sym, data_dir, old5, full_old, full_new, jr["t"], jr["gap"], {
            "method": "nt_rollover_jump", "uncertainty": jr["uncertainty"], "gap_1m": jr["gap_1m"], "days": jr["days"],
            "price_before": jr["price_before"], "note": "the PC's bars before switch_t on these days are the old contract's "
            "prices (NinjaTrader keeps them): data_pull.gather lifts them by the gap"},
            f"{sym}: NEW roll {full_old} -> {full_new} at NinjaTrader's rollover {_et_str(jr['t'])}: the PC's bars step "
            f"{jr['gap']:+.2f} pts between two consecutive bars there" + (f" (1m {jr['gap_1m']:+.2f})" if jr["gap_1m"] is not None else "")
            + f", bar-to-bar noise +-{jr['uncertainty']}: the {sym} history is re-anchored on {full_new}", dry)
    if abs(sh5) < pcbars.ROLL_MIN or (sh1 is not None and abs(sh1 - sh5) > ROLL_STEADY_PTS):
        why = ("no bars shared with data/ yet (the PC must re-send a day it already sent, on the new contract)" if shared < 20
               else f"the offset is not steady (5m {sh5:+.2f}" + (f", 1m {sh1:+.2f}" if sh1 is not None else "") + ")")
        return [f"{sym}: chart on {full_new} (days {', '.join(roll_days)}) but the roll {full_old} -> {full_new} is NOT recorded: "
                f"{why}. Nothing imported for those days; or record it with a TradingView export (tools/import_tv.py --roll)."], None
    m = old5.merge(new5[["time", "close"]], on="time", suffixes=("_o", "_n"))
    d = (m["close_n"] - m["close_o"]).tail(pcbars.ROLL_TAIL)
    unc = round(float((d - sh5).abs().quantile(0.9)), 2) if len(d) else None
    # every bar on file is on the old contract (gather refuses new-contract days until the roll is recorded), so the whole
    # history moves by the gap: the switch is right after the newest bar on file, the PC's bars from there on are March
    ends = [int(old5["time"].max())]
    if os.path.exists(os.path.join(data_dir, f"{sym}_1m.csv")):
        ends.append(int(pd.read_csv(os.path.join(data_dir, f"{sym}_1m.csv"), usecols=["time"])["time"].max()))
    t0 = max(ends) + 60
    line = (f"{sym}: NEW roll {full_old} -> {full_new} from the PC's bars, gap {sh5:+.2f} pts (5m, {shared} shared bars"
            + (f"; 1m {sh1:+.2f}" if sh1 is not None else "") + f"; +-{unc}): the {sym} history is re-anchored on {full_new}")
    return _record_pc_roll(sym, data_dir, old5, full_old, full_new, t0, float(sh5), {
        "method": "pc_merge_basis", "uncertainty": unc, "shared_bars_5m": shared, "gap_1m": sh1, "days": roll_days}, line, dry)


def _record_pc_roll(sym, data_dir, old5, full_old, full_new, t0, gap, extra, line, dry):
    """Write a roll measured on the PC's bars: every data/<sym>_{1m,5m,15m,1h,1d}.csv bar before t0 gets +gap (a backup first),
    the roll is appended to <sym>_rolls.json, the anchor moves. Refused when a bar on file is at or after the switch."""
    import pandas as pd
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import import_tv as TV
    late = int((old5["time"] >= t0).sum())
    if late:
        return [f"{sym}: roll {full_old} -> {full_new} NOT recorded: data/{sym}_5m.csv already has {late} bar(s) at or after the "
                f"switch {_et_str(t0)} (on which contract?)"], None
    roll = {"from": full_old, "to": full_new, "switch_t": int(t0),
            "switch_et": str(pd.Timestamp(int(t0), unit="s", tz="UTC").tz_convert("America/New_York")),
            "switch_day": trading_day_str(t0), "source_at_switch": "pc-ninjatrader", "check": "ok", "gap": float(gap), **extra}
    if dry:
        return ["would record: " + line], roll
    import shutil
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    bdir = os.path.join(data_dir, "_import_backup", stamp)
    os.makedirs(bdir, exist_ok=True)
    rp = os.path.join(data_dir, f"{sym}_rolls.json")
    shutil.copy2(rp, os.path.join(bdir, f"{sym}_rolls.json"))
    from engine.data import LTF_EXTRA
    files = [f"{sym}_{tf}.csv" for tf in ("1m", "5m", "15m", "1h", "1d")]   # 1d too (12-14: ES_1d kept a 67-pt step on Dec 4)
    files += [os.path.join("ltf", f"{x}_{tf}.csv") for x in LTF_EXTRA.get(sym, []) for tf in ("1m", "5m", "15m", "1h")]
    for name in files:                               # ltf/ too: LIT checks those 1-minute bars against the 5-minute file
        fp = os.path.join(data_dir, name)
        if not os.path.exists(fp):
            continue
        os.makedirs(os.path.dirname(os.path.join(bdir, name)), exist_ok=True)
        shutil.copy2(fp, os.path.join(bdir, name))
        df = TV.shift_before(pd.read_csv(fp), t0, float(gap))
        df.assign(time=df["time"].astype("int64")).to_csv(fp, index=False)
    doc = json.load(open(rp, encoding="utf-8"))
    doc["rolls"] = (doc.get("rolls") or []) + [roll]
    doc["anchor"] = full_new
    if (doc.get("next_roll") or {}).get("to") == full_new:      # the pending entry (data/import_futures.py roll) is now done
        doc.pop("next_roll")
    with open(rp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)
    return [line + f" (backup {os.path.relpath(bdir, ROOT)})"], roll


def trading_day_str(t) -> str:
    """CME trading day of a unix time (18:00 ET starts the next day)."""
    from zoneinfo import ZoneInfo
    return (dt.datetime.fromtimestamp(int(t), ZoneInfo("America/New_York")) + dt.timedelta(hours=6)).strftime("%Y-%m-%d")


def import_bars(out_dir: str = OUT, data_dir: str = DATA, days: list | None = None, dry: bool = False) -> list:
    """Append the PC's bars newer than data/<SYM>_1m / _5m.csv. -> one line per symbol."""
    import pandas as pd
    sys.path.insert(0, os.path.join(ROOT, "data"))
    import import_futures as IF
    lines = []
    for sym in ("NQ", "ES"):
        try:                                # a new contract on the PC's chart: record the roll first when the offset is steady
            rl, _roll = roll_from_pc(sym, out_dir, data_dir, days, dry=dry)
            lines += rl
        except Exception as e:  # noqa: BLE001
            lines.append(f"{sym}: roll check failed ({e.__class__.__name__}: {e}); nothing recorded")
        F, notes = gather(out_dir, sym, days, data_dir)
        lines += notes
        lifts = pc_old_price_rolls(sym, data_dir)       # read after roll_from_pc: a roll it just recorded counts
        for tf in ("5m", "1m"):             # 5m first: the PC's whole 5m bar is on file before 1m rebuilds the coarser files
            # (import_futures._finish keeps an old bar for a 5m bucket the new 1m bars cover only in part)
            new = F[tf]
            path = os.path.join(data_dir, f"{sym}_{tf}.csv")
            if not len(new):
                continue
            if not os.path.exists(path):
                lines.append(f"{sym} {tf}: no data/{sym}_{tf}.csv to append to (skipped)")
                continue
            old = pd.read_csv(path)
            last = int(old["time"].max()) if len(old) else 0
            ov = new[new["time"] <= last]
            add = new[new["time"] > last]
            try:
                if len(ov):
                    IF._check_price_space(sym, tf, old[old["time"] >= int(ov["time"].min())], lift_old_prices(ov, lifts))
            except ValueError as e:
                lines.append(f"{sym} {tf}: REFUSED, {e}")
                continue
            if len(add) < 3:
                lines.append(f"{sym} {tf}: up to date ({pd.to_datetime(last, unit='s', utc=True):%Y-%m-%d %H:%M} UTC)")
                continue
            if dry:
                lines.append(f"{sym} {tf}: would add {len(add)} bars")
                continue
            import contextlib
            add = add.copy()
            if len(add) and (add["volume"].round() == add["volume"]).all():
                add["volume"] = add["volume"].round().astype("int64")     # whole volumes stay "313", not "313.0": the
            with contextlib.redirect_stdout(io.StringIO()):                  # rewritten file keeps every old line as it was
                IF._finish(sym, add, data_dir, check=True)
            lines.append(f"{sym} {tf}: +{len(add)} bars to {pd.to_datetime(int(add['time'].max()), unit='s', utc=True):%Y-%m-%d %H:%M} UTC")
        if not dry:                         # night-cleanup 2026-11-22: the daily file too (it stopped at the Oct 16 export)
            try:
                n1d = IF.build_daily(sym, data_dir)
                if n1d:
                    lines.append(f"{sym} 1d: +{n1d} day(s) from the 1h bars")
            except Exception as e:  # noqa: BLE001
                lines.append(f"{sym} 1d: not built ({e.__class__.__name__}: {e})")
    return lines


METALS = {"GC": ("GC", "MGC"), "SI": ("SI", "SIL")}       # engine/datafeed.SYM_TFS: 1-minute, the Kalshi K8 windows only
METALS_DIR = os.path.join(DATA, "metals")
METAL_COLS = ("time", "open", "high", "low", "close", "volume", "contract")


def import_metals(out_dir: str = OUT, metals_dir: str = METALS_DIR, days: list | None = None, dry: bool = False) -> list:
    """The PC's COMEX gold / silver 1-minute bars around the K8 windows (04:45-05:45, 15:45-17:15 ET) -> data/metals/<SYM>_1m.csv
    (append-only: only bars newer than the file's last, each with its chart contract, e.g. "GC 12-26"; futures, never CFD).
    Stdlib only. -> one line per metal that had bars."""
    import csv
    import gzip as _gz
    lines = []
    for sym, roots in METALS.items():
        rows = {}
        for day in sorted(days if days is not None else complete_days(out_dir)):
            d = os.path.join(out_dir, day)
            try:
                man = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
            except Exception:
                continue
            files = man.get("files") or {}
            root = next((r for r in roots if (files.get(f"bars/{r}_1m.csv.gz") or {}).get("rows")), None)
            if root is None:
                continue
            chart = str((man.get("chart") or {}).get(root) or root)[:20]
            try:
                with open(os.path.join(d, "bars", f"{root}_1m.csv.gz"), "rb") as fh:
                    text = _gz.decompress(fh.read()).decode("ascii", "replace")
            except (OSError, EOFError, ValueError):
                continue
            for r in csv.DictReader(io.StringIO(text)):
                try:
                    t = int(float(r["time"]))
                    rows[t] = [t] + [float(r[k]) for k in ("open", "high", "low", "close")] + [r.get("volume") or "0", chart]
                except (KeyError, ValueError, TypeError):
                    continue
        if not rows:
            continue
        path = os.path.join(metals_dir, f"{sym}_1m.csv")
        last = 0
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as fh:
                    for r in csv.DictReader(fh):
                        last = max(last, int(float(r["time"])))
            except Exception:
                last = 0
        add = [rows[t] for t in sorted(rows) if t > last]
        if not add:
            lines.append(f"{sym} 1m (K8 windows): up to date")
            continue
        if dry:
            lines.append(f"{sym} 1m (K8 windows): would add {len(add)} bars")
            continue
        os.makedirs(metals_dir, exist_ok=True)
        new = not os.path.exists(path)
        with open(path, "a", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            if new:
                w.writerow(METAL_COLS)
            for r in add:
                w.writerow([r[0]] + [f"{x:g}" for x in r[1:5]] + r[5:])
        lines.append(f"{sym} 1m (K8 windows): +{len(add)} bars to {dt.datetime.fromtimestamp(add[-1][0], dt.timezone.utc):%Y-%m-%d %H:%M} UTC "
                     f"-> data/metals/{sym}_1m.csv")
    return lines


def queue_proposals(out_dir: str = OUT, queue: str = QUEUE) -> int:
    from engine.datapipe import _jl_read
    have = {r.get("id") for r in _jl_read(queue)}
    new = []
    for day in sorted(os.listdir(out_dir)) if os.path.isdir(out_dir) else []:
        for r in _jl_read(os.path.join(out_dir, day, "proposals.jsonl")):
            if r.get("id") and r["id"] not in have:
                have.add(r["id"])
                new.append({**r, "status": "new"})
    if new:
        os.makedirs(os.path.dirname(queue), exist_ok=True)
        with open(queue, "a", encoding="utf-8") as fh:
            for r in new:
                fh.write(json.dumps(r, sort_keys=True) + "\n")
    return len(new)


# ================================================================================================ the ntfy route (--latest)
def newest_day(data_dir: str = DATA) -> str | None:
    """The CME day of the OLDEST "newest bar" of data/NQ_1m, NQ_5m, ES_5m.csv: the PC is asked from that day on (it is asked
    again because it may be cut short; only newer bars are ever added)."""
    from engine.datapipe import trading_day
    days = []
    for nm in ("NQ_1m", "NQ_5m", "ES_5m"):
        p = os.path.join(data_dir, f"{nm}.csv")
        try:
            with open(p, "rb") as fh:
                fh.seek(max(0, os.path.getsize(p) - 400))
                last = fh.read().decode("utf-8", "ignore").strip().splitlines()[-1]
            days.append(trading_day(int(float(last.split(",")[0]))))
        except Exception:
            continue
    return min(days) if days else None


def _et_str(t) -> str:
    from zoneinfo import ZoneInfo
    try:
        return dt.datetime.fromtimestamp(int(t), ZoneInfo("America/New_York")).strftime("%a %b %d %H:%M ET")
    except Exception:
        return "?"


def answers_on_topic(now=None, since="3h") -> tuple:
    """(ntfy answered, [valid answers, oldest first]) of the data topic."""
    from engine import datafeed as DF
    base, topic = DF.feed_cfg()
    ok, msgs = DF.poll(base, topic, since)
    now = int(now or time.time())
    return ok, [x for x in (DF.parse_answer(m, now, base) for m in msgs) if x]


def covering(answers: list, since: str, need: str) -> dict | None:
    """The newest answer already on the topic that covers since .. need in one piece."""
    for x in reversed(answers):
        if x.get("what") == "of":                                # day-ofready: an order-flow-only answer has no bars / trades
            continue
        if x.get("days") and str(x.get("from")) <= since and str(x.get("to")) >= need and not x.get("more"):
            return x
    return None


REUSE_S = 3 * 3600      # night-1215-datapull: an unanswered ask younger than this is waited for, not repeated (the PC drops asks
                        # after engine/datafeed.REQ_MAX_AGE_S = 6 h; past 3 h a fresh ask is safer: the PC may have spent its tries)


def open_request(since: str, now=None, msgs=None) -> dict | None:
    """The newest bars ask on the data topic that no answer names yet, at most REUSE_S old, asking from `since` or earlier:
    {"id", "since", "t"}; None when there is none (or ntfy did not answer). Never raises."""
    from engine import datafeed as DF
    try:
        now = int(now or time.time())
        if msgs is None:
            base, topic = DF.feed_cfg()
            ok, msgs = DF.poll(base, topic, int(now - REUSE_S - 60))
            if not ok:
                return None
        done = set()
        for m in msgs:
            b = DF.body_of(m)
            if b.get("kind") == DF.ANS_KIND:
                done.add(str(b.get("req") or ""))
                if isinstance(b.get("also"), list):
                    done.update(str(x) for x in b["also"])
        best = None
        for m in msgs:
            r = DF.parse_request(m, now)
            if (r and r.get("what", "all") == "all" and r["id"] not in done and now - r["t"] <= REUSE_S
                    and str(r["since"]) <= str(since)):
                best = r
        return best
    except Exception:  # noqa: BLE001
        return None


def wait_answer(rid: str, t0: int, wait_s: float, step: float = 15.0, sleep=None, say=print) -> dict | None:
    """Poll the topic until the answer to request rid is there (or wait_s passed)."""
    from engine import datafeed as DF
    sleep = sleep or time.sleep
    base, topic = DF.feed_cfg()
    end, nxt = time.time() + wait_s, time.time() + 120
    while True:
        ok, msgs = DF.poll(base, topic, int(t0 - 60))
        now = int(time.time())
        for m in reversed(msgs if ok else []):
            x = DF.parse_answer(m, now, base)
            if x and (x.get("req") == rid or rid in (x.get("also") or [])):
                return x
        if time.time() >= end:
            return None
        if time.time() >= nxt:
            say(f"  still waiting for the PC ({int((time.time() - t0) // 60)} min)")
            nxt += 120
        sleep(step)


def fetch_bundle(x: dict) -> bytes:
    """Download one answer's zip; its size and sha256 must be the ones the PC announced. ValueError otherwise."""
    from engine import datafeed as DF
    st, b = DF.http("GET", x["url"], None, None, 120, DF.MAX_ZIP + 200_000)
    if st != 200:
        raise ValueError(f"download failed (HTTP {st or 'no answer'}): the file is kept 3 h after the PC sent it")
    if len(b) != int(x.get("size") or -1):
        raise ValueError(f"download is {len(b):,} bytes, the PC announced {x.get('size')}")
    if hashlib.sha256(b).hexdigest() != x.get("sha256"):
        raise ValueError("download checksum differs from the PC's")
    return b


def latest(a, sleep=None) -> int:
    """Ask the PC over ntfy (or use its answer already on the topic), unzip into data/pc_days/. 0 = days received,
    2 = asked but no answer yet, 3 = the PC had nothing new, 1 = a problem (said in plain words)."""
    from engine import datafeed as DF
    from engine.datapipe import last_session
    sleep = sleep or time.sleep
    now = int(time.time())
    since = a.since or newest_day(a.data) or (dt.date.today() - dt.timedelta(days=30)).isoformat()
    need = last_session(now)
    session = DF.in_session(now)
    ok, answers = answers_on_topic(now)
    if not ok:
        print("ntfy.sh did not answer: nothing changed, try again in a minute.")
        return 1
    use = covering(answers, since, need)
    from_topic = use is not None                                 # an answer already there (its file may be about to expire)
    wait_s = 60.0 * (a.wait if a.wait is not None else (0 if session else 9))
    got, rounds, last = [], 0, None
    while True:
        if use is None:
            # night-1215-datapull: an ask of ours the PC has not answered yet (it was asleep / off) is waited for, not repeated:
            # the PC answers it when it is back, and every catch-up run picks the answer up (the topic is the shared state)
            op = open_request(since, int(time.time())) if rounds == 0 else None
            if op:
                print(f"The PC has not answered the ask from {_et_str(op['t'])} yet (request {op['id']}, days since {op['since']}): "
                      f"waiting for that one instead of asking again.")
                if wait_s <= 0:
                    return 2
                use = wait_answer(op["id"], op["t"], wait_s, sleep=sleep)
                if use is None:
                    print(f"Still no answer from the PC after {int(wait_s // 60)} min: the next catch-up run picks it up "
                          "(python tools/data_pull.py --catchup).")
                    return 2
                from_topic = False
                last = use
            else:
                rid = secrets.token_hex(5)
                okp, why = DF.post_request(rid, since, int(time.time()))
                for back in (30, 90, 240):          # lead 12-07: one 429 (the shared cloud IP's burst bucket) cost the nightly run its
                    if okp or "rate limit" not in str(why):   # data; ntfy refills about 1 request / 5 s, so a short wait is enough
                        break
                    print(f"ntfy.sh rate limit: asking again in {back} s")
                    sleep(back)
                    okp, why = DF.post_request(rid, since, int(time.time()))
                if not okp:
                    print(f"could not ask the PC: {why}")
                    return 1
                print(f"Asked the PC for its bars + trades since {since} (request {rid})."
                      + (" It is trading now (01:50-16:00 ET): it answers after 16:00 ET; run this again then." if session else
                         " It answers within ~5 min."))
                if wait_s <= 0:
                    return 2
                use = wait_answer(rid, int(time.time()), wait_s, sleep=sleep)
                if use is None:
                    print(f"No answer from the PC in {int(wait_s // 60)} min. It checks every 5 min when the bot task runs; "
                          "`python tools/board.py read` shows when it last reported. The next catch-up run picks the answer up "
                          "(python tools/data_pull.py --catchup; the file waits 3 h after the PC sends it).")
                    return 2
                from_topic = False
        last = use
        if not use.get("days"):
            print(f"The PC could not pack its data: {use['error']}. Nothing imported." if use.get("error") else
                  f"The PC answered: no bars or trades since {since} (is its LE_BarFeed chart open?).")
            break
        try:
            blob = fetch_bundle(use)
            wrote = DF.extract(blob, a.out)
        except ValueError as e:
            if from_topic and not got:                           # night-1215-datapull: an older answer's file expired (3 h):
                print(f"The answer already on the topic was not usable ({e}): asking the PC again.")   # ask, do not give up
                use, from_topic = None, False
                continue
            print(f"The PC's answer was not usable: {e}. Nothing imported.")
            return 1
        got += wrote
        print(f"Received {len(wrote)} day(s) {use['from']} .. {use['to']} ({len(blob):,} bytes, sent {_et_str(use.get('made_t'))})"
              + (f"; unfinished session kept out of data/ (run again after 17:05 ET): {', '.join(d for d, p in wrote if p)}" if any(p for _d, p in wrote) else ""))
        if use.get("more") and rounds < 4:                       # the PC stopped at its size cap: ask from the next day
            since = (dt.date.fromisoformat(str(use["to"])) + dt.timedelta(days=1)).isoformat()
            use, rounds = None, rounds + 1
            continue
        break
    rec = {"t": now, "via": "ntfy", "req": (last or {}).get("req"), "days": sorted({d for d, _p in got}),
           "from": (last or {}).get("from"), "to": (last or {}).get("to"), "made_t": (last or {}).get("made_t")}
    try:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "_last_pull.json"), "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1)
    except OSError:
        pass
    return 0 if got else 3


def of_days(out_dir: str = OUT) -> list:
    """Days in out_dir with the PC's order-flow summary (days/<day>/of/NQ_meta.json, engine/ofsum.py)."""
    try:
        return sorted(d for d in os.listdir(out_dir) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)
                      and os.path.exists(os.path.join(out_dir, d, "of", "NQ_meta.json")))
    except OSError:
        return []


def latest_of(a, sleep=None) -> int:
    """day-ofready / day-ofmax: ONE ask a night for the PC's order-flow summaries ("what": "of", up to 400 days back); the PC
    answers it with up to datafeed.OF_PAGES pages, newest days first. With summaries already here the ask covers only the
    days OLDER than the oldest one here (newer days ride along with every normal --latest pull, 60 days back). Same return
    codes as latest()."""
    from engine import datafeed as DF
    sleep = sleep or time.sleep
    have = of_days(a.out)
    today = dt.date.today()
    lo = (today - dt.timedelta(days=DF.DAYS_BACK_OF - 5)).isoformat()
    if a.since:
        since, until = a.since, None
    elif have:
        since, until = lo, (dt.date.fromisoformat(have[0]) - dt.timedelta(days=1)).isoformat()
        if until < since:
            print("order flow: every day the PC can send is here already.")
            return 3
    else:
        since, until = lo, None
    mark = os.path.join(a.out, "_of_ask.json")
    try:
        last = json.load(open(mark, encoding="utf-8"))
    except Exception:
        last = {}
    night = _et_str(_clock())[:10]
    pushed = pull_pushed(a, last)                               # day-ofmax: pages the PC pushed (tools/of_send_now.py)
    if pushed:
        last.update(night=night, rid=last.get("rid") if last.get("night") == night else "pushed", t=int(_clock()))
        try:
            json.dump(last, open(mark, "w", encoding="utf-8"))
        except OSError:
            pass
        print(f"order-flow days here now: {len(of_days(a.out))}")
        return 0
    base, topic = DF.feed_cfg()
    ok_s, rid, t0, answered = shared_of_ask(base, topic, int(_clock()))   # night-of-asks: the topic is the shared record
    if not ok_s:
        print("Could not read the ntfy topic, so no ask was sent (it could double another session's ask); run this again later.")
        return 2
    if rid:
        print(f"Order-flow ask {rid} is already {'answered' if answered else 'out'} (posted {_ago(t0)} ago by a cloud session): "
              "collecting its pages, no new ask.")
    else:
        rid = secrets.token_hex(5)
        okp, why = DF.post_request(rid, since, int(_clock()), what="of", until=until)
        if not okp:
            print(f"could not ask the PC: {why}")
            return 1
        t0 = int(_clock())
        try:
            os.makedirs(a.out, exist_ok=True)
            json.dump({"rid": rid, "night": night, "t": t0, "since": since, "until": until}, open(mark, "w", encoding="utf-8"))
        except OSError:
            pass
        print(f"Asked the PC for its order-flow summaries {since} .. {until or 'now'} (request {rid}; one ask a night).")
    wait_s = 60.0 * (a.wait if a.wait is not None else 9)
    got, pages, end, nxt = [], {}, time.time() + wait_s, 1
    while True:
        ok, msgs = DF.poll(base, topic, int(t0 - 60))
        now = int(_clock())
        for m in msgs if ok else []:
            x = DF.parse_answer(m, now, base)
            if x and x.get("what") == "of" and (x.get("req") == rid or rid in (x.get("also") or [])):
                pages[int(x.get("page") or 1)] = x
        while nxt in pages:
            use = pages[nxt]
            if use.get("days"):
                try:
                    wrote = DF.extract(fetch_bundle(use), a.out)
                    got += wrote
                    print(f"Received page {nxt}: order-flow summaries of {len(wrote)} day(s) {use['from']} .. {use['to']}.")
                except ValueError as e:
                    print(f"Page {nxt} of the PC's answer was not usable: {e}.")
            elif use.get("error"):
                print(f"The PC could not pack them: {use['error']}.")
            else:
                print(f"The PC has no order-flow summaries {since} .. {until or 'now'}.")
            if not use.get("more"):
                print(f"order-flow days here now: {len(of_days(a.out))}")
                return 0 if got else 3
            if use.get("more_tomorrow"):
                print(f"More days wait for tomorrow night's ask (the PC sends {DF.OF_PAGES} pages a night). "
                      f"Order-flow days here now: {len(of_days(a.out))}")
                return 0
            nxt += 1
        if time.time() >= end or wait_s <= 0:
            print(f"Still waiting for page {nxt} of the PC's answer (it answers outside 01:50-16:00 ET); run this again later "
                  "(tonight's ask is remembered, no new ask is sent).")
            return 0 if got else 2
        sleep(15)


def _clock() -> float:
    return time.time()


def _ago(t) -> str:
    m = max(0, int((_clock() - int(t or 0)) // 60))
    return f"{m // 60} h {m % 60} min" if m >= 60 else f"{m} min"


def shared_of_ask(base, topic, now, window=None) -> tuple:
    """night-of-asks: (topic read ok, rid, t, answered) of the "of" ask to reuse instead of posting a new one: the newest
    one the PC ANSWERED within DF.OF_DEDUP_S (any cloud session's), else the newest one still OPEN (younger than
    DF.REQ_MAX_AGE_S - 10 min, so the PC can still take it); (True, None, None, False) = none, ask. The ntfy topic is the
    record every session shares (a per-container file let 6 helpers post 6 asks on 2026-11-27). Never raises."""
    from engine import datafeed as DF
    try:
        ok, msgs = DF.poll(base, topic, int(now - (window or DF.OF_DEDUP_S)))
    except Exception:  # noqa: BLE001
        return False, None, None, False
    if not ok:
        return False, None, None, False
    asks, done = [], set()
    for m in msgs:
        j = DF.body_of(m)
        if j.get("kind") == DF.REQ_KIND and j.get("what") == "of" and DF._ID.match(str(j.get("id") or "")):
            asks.append((int(DF._num(m.get("time")) or DF._num(j.get("t"))), str(j["id"])))
            continue
        try:
            x = DF.parse_answer(m, now, base)
        except Exception:  # noqa: BLE001
            x = None
        if x and x.get("what") == "of" and not str(x.get("req") or "").startswith("push"):
            # red team #29: reuse only an answer of THIS answering night (DF.of_night of the answer's own time): yesterday's
            # answer holds yesterday's days; reusing it would leave the new day out
            at = int(DF._num(m.get("time")) or DF._num(x.get("made_t")) or 0)
            if at and DF.of_night(at) != DF.of_night(now):
                continue
            done.add(str(x.get("req")))
            done.update(str(r) for r in (x.get("also") or []) if isinstance(x.get("also"), list))
    ans = [k for k in asks if k[1] in done]
    if ans:
        t, rid = max(ans)
        return True, rid, t, True
    live = [k for k in asks if k[0] >= now - DF.REQ_MAX_AGE_S + 600]
    if live:
        t, rid = max(live)
        return True, rid, t, False
    return True, None, None, False


def harvest_of(out_dir: str = OUT, kinds=("of", "of1m"), now=None, poll=None, fetch=None, save=True) -> dict:
    """night-1215-ofdata: collect EVERY signed order-flow page still on the data topic (any session's ask: an "of" page or an
    "of1m" page lives 3 h on ntfy, and pages nobody collected were lost for good), unpack them into out_dir and pack the store
    (tools/of_backfill.save: data/of_store/<YYYY-MM>.ofp). Asks nothing, posts nothing. -> {"pages", "days", "of1m", "errors"}."""
    from engine import datafeed as DF, of1m
    now = int(now or _clock())
    base, topic = DF.feed_cfg()
    ok, msgs = (poll or DF.poll)(base, topic, now - 12 * 3600)
    out = {"ok": bool(ok), "pages": 0, "days": 0, "of1m": 0, "errors": []}
    for m in msgs if ok else []:
        x = DF.parse_answer(m, now, base)
        if not x or x.get("what") not in kinds or not x.get("days") or not x.get("url"):
            continue
        try:
            blob = (fetch or fetch_bundle)(x)
            if x.get("what") == "of1m":
                out["of1m"] += len(of1m.extract(blob, out_dir))
            else:
                out["days"] += len(DF.extract(blob, out_dir))
            out["pages"] += 1
        except ValueError as e:
            out["errors"].append(f"{x.get('req')} p{x.get('page')}: {e}")
    if save and out["pages"]:
        try:
            from tools import of_backfill
            out["store"] = of_backfill.save(out_dir)
        except Exception as e:  # noqa: BLE001
            out["errors"].append(f"store: {e.__class__.__name__}")
    return out


def latest_of1m(a, sleep=None) -> int:
    """night-1215-ofdata: ONE "of1m" ask (engine/of1m: per-minute order flow) for the days this cloud lacks the minute file of,
    reusing an of1m ask already on the topic (any session's, this answering night); collects the pages (OFP2, newest first).
    0 = pages received, 2 = no answer yet (the PC answers outside 01:50-16:00 ET, only when switched on), 1 = problem."""
    from engine import datafeed as DF, of1m
    sleep = sleep or time.sleep
    base, topic = DF.feed_cfg()
    now = int(_clock())
    have = of1m.days_held(a.out)
    lo = (dt.date.today() - dt.timedelta(days=DF.DAYS_BACK_OF - 5)).isoformat()
    since, until = (a.since or lo), None
    if have and not a.since:
        until = (dt.date.fromisoformat(have[0]) - dt.timedelta(days=1)).isoformat()   # older than what is here (newer rides later)
    ok, msgs = DF.poll(base, topic, now - DF.OF_DEDUP_S)
    if not ok:
        print("Could not read the ntfy topic; no ask sent (it could double another session's ask). Run again later.")
        return 2
    rid, t0 = None, None
    for m in msgs:
        j = DF.body_of(m)
        tm = int(DF._num(m.get("time")) or DF._num(j.get("t")))
        if j.get("kind") == DF.REQ_KIND and j.get("what") == "of1m" and DF._ID.match(str(j.get("id") or "")) \
                and DF.of_night(tm) == DF.of_night(now):
            rid, t0 = str(j["id"]), tm
    if rid:
        print(f"1-minute order-flow ask {rid} is already out tonight ({_ago(t0)} ago): collecting its pages, no new ask.")
    else:
        rid = secrets.token_hex(5)
        okp, why = DF.post_request(rid, since, now, what="of1m", until=until)
        if not okp:
            print(f"could not ask the PC: {why}")
            return 1
        t0 = now
        print(f"Asked the PC for its 1-minute order flow {since} .. {until or 'now'} (request {rid}; one ask a night). "
              "The PC answers only when data/of1m.on (or LE_OF1M=1) is on, outside 01:50-16:00 ET.")
    wait_s = 60.0 * (a.wait if a.wait is not None else 9)
    end, got, seen = time.time() + wait_s, 0, set()
    while True:
        ok, msgs = DF.poll(base, topic, int(t0 - 60))
        nowp = int(_clock())
        last = None
        for m in msgs if ok else []:
            x = DF.parse_answer(m, nowp, base)
            if not x or x.get("what") != "of1m" or (x.get("req") != rid and rid not in (x.get("also") or [])):
                continue
            pg = int(x.get("page") or 1)
            last = x if last is None or pg > int(last.get("page") or 1) else last
            if pg in seen or not x.get("days"):
                continue
            try:
                ds = of1m.extract(fetch_bundle(x), a.out)
                got += len(ds)
                seen.add(pg)
                print(f"Received of1m page {pg}: {len(ds)} day(s) {x.get('from')} .. {x.get('to')}.")
            except ValueError as e:
                seen.add(pg)
                print(f"of1m page {pg} not usable: {e}")
        if last is not None and (not last.get("more") or last.get("more_tomorrow")) and int(last.get("page") or 1) in seen | {0}:
            break
        if time.time() >= end or wait_s <= 0:
            break
        sleep(15)
    if got:
        try:
            from tools import of_backfill
            of_backfill.save(a.out)
        except Exception:  # noqa: BLE001
            pass
    print(f"1-minute order-flow days here now: {len(of1m.days_held(a.out))}")
    return 0 if got else 2


def run_v4(out_dir: str = OUT) -> None:
    """night-of-asks (LEAD_WIRES_v4 #1): the order-flow v4 features (research/orderflow/of_v4.py, DESIGN_v4.md) on the pulled
    days, after the battery: its forward watch list W1-W4 scores days from 2026-11-27. Never fails the pull."""
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "research", "orderflow", "of_v4.py"), "--src", out_dir],
                           cwd=ROOT, capture_output=True, text=True, timeout=1800)
        for ln in (r.stdout or "").strip().splitlines()[-3:]:
            print("  order flow v4: " + ln)
        if r.returncode:
            err = (r.stderr or "").strip().splitlines()
            print("  order flow v4: failed" + (": " + err[-1][:160] if err else ""))
    except Exception as e:  # noqa: BLE001
        print(f"  order flow v4: not run ({e.__class__.__name__})")


def pull_pushed(a, mark: dict) -> int:
    """day-ofmax: the order-flow pages the PC PUSHED (tools/of_send_now.py: signed "of" answers with a "push..." id) still on
    the topic (ntfy keeps an attachment 3 h). Each page once (mark["seen"]: message ids). Returns the days written."""
    from engine import datafeed as DF
    base, topic = DF.feed_cfg()
    ok, msgs = DF.poll(base, topic, "3h")
    if not ok:
        return 0
    seen = set(mark.get("seen") or [])
    now, n = int(_clock()), 0
    for m in msgs:
        x = DF.parse_answer(m, now, base)
        if not x or x.get("what") != "of" or not str(x.get("req") or "").startswith("push") or x.get("mid") in seen:
            continue
        if x.get("days"):
            try:
                wrote = DF.extract(fetch_bundle(x), a.out)
                n += len(wrote)
                print(f"Received a pushed page {x.get('page')}: order-flow summaries of {len(wrote)} day(s) {x['from']} .. {x['to']}.")
            except ValueError as e:
                print(f"A pushed page was not usable: {e}.")
                continue
        seen.add(x.get("mid"))
    mark["seen"] = sorted(seen)[-200:]
    return n


def run_battery(out_dir: str = OUT) -> None:
    """W4 (day-ofready): the pre-registered order-flow battery (research/orderflow/of_battery.py) on the pulled days. It
    prints "waiting: N of 40" until there are 40 tick days and runs each look (40 / 60 / 120) once. Never fails the pull."""
    try:
        argv = [sys.executable, "-X", "utf8", os.path.join(ROOT, "research", "orderflow", "of_battery.py"), "--src", out_dir]
        if os.path.abspath(out_dir) != os.path.abspath(OUT):
            # red team 2026-11-27: a pull into another folder (tests/test_datafeed's temp dir) wrote its EMPTY battery run over the
            # tracked research/orderflow/battery_results.json (51 real days -> "tick_days": 0); helpers then committed it. Its
            # results now stay in that folder.
            argv += ["--out-dir", os.path.join(out_dir, "_battery")]
        r = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=3600)
        for ln in (r.stdout or "").strip().splitlines()[-14:]:
            print("  order flow: " + ln)
        if r.returncode:
            print("  order flow: the battery failed: " + (r.stderr or "").strip().splitlines()[-1:][0][:160]
                  if (r.stderr or "").strip() else "  order flow: the battery failed")
    except Exception as e:  # noqa: BLE001
        print(f"  order flow: battery not run ({e.__class__.__name__})")


# ================================================================================================ h5-pullrobust (2026-12-02)
# Why 12-01 / 12-02 never reached data/ (found 2026-12-02 09:00 ET): the only cloud pull on 12-01 ran at 16:21 ET. The PC answered,
# but CME's 12-01 session closes at 17:00 ET, so the PC packed 12-01 as "partial" and complete_days() kept it out (by design: a
# half day is sent again whole by the next answer). No pull ran after 17:05 ET, and data/pc_days/ is gitignored, so the next cloud
# container started from scratch. Fixes here:
#   1. --nightly: ONE schedule-ready command (19:25 ET: after the 17:00 close AND after ntfy's 00:00 UTC daily reset, so the PC has
#      its whole answer budget): the ntfy ask, then every other allowed source, even when the PC does not answer; exit 0 unless a
#      source broke in a way the lead must see.
#   2. a pull between 16:00 and 17:05 ET says plainly that today's session is still open (and when to run again).
#   3. the PC's PUSHED bars: its hourly signed "le-bars" chart posts (tools/pc_report.py, ntfy keeps 12 h, up to 180 NQ 5m bars each)
#      -> data/pc_live/NQ_5m.csv (time,open,high,low,close,sym): only signed posts (the pinned key), only closed bars, validated.
#      A separate file ON PURPOSE: no volume, MNQ chart; data/NQ_5m.csv stays the PC's full answer (with volume) / the TV exports.
#   4. branch pc-data (the PC's nightly push, another team, 2026-12-02): when it exists with days/<day>/ folders like the old
#      branch data, its days are copied in and imported like an ntfy answer.
#   5. data/pull_status.json: every data/ file's last bar vs the last closed session (stale = more than 1 session behind) + what
#      each source did; printed as plain lines.
LIVE_DIR = os.path.join(DATA, "pc_live")
LIVE_COLS = ("time", "open", "high", "low", "close", "sym")
LIVE_KEEP_DAYS = 90
STATUS_FILE = "pull_status.json"
STALE_FILES = ("NQ_1m", "NQ_5m", "NQ_15m", "NQ_1h", "NQ_1d", "ES_5m", "ES_15m", "ES_1h", "ES_1d",
               "VIX_1d", "VXN_1d", "GEX_1d", "CBOE_vol_1d")


def session_note(now=None) -> str | None:
    """A plain warning when a pull runs while today's CME session is still open after the bots' hours (16:00-17:05 ET weekday)."""
    from engine.datapipe import DUE_FROM, _et
    e = _et(int(now or time.time()))
    m = e.hour * 60 + e.minute
    if e.weekday() < 5 and 16 * 60 <= m < DUE_FROM:
        return (f"Today's session ({e.date().isoformat()}) closes at 17:00 ET: the PC sends it as unfinished and it is kept out "
                f"of data/. Run again after 17:05 ET (the nightly run is 19:25 ET).")
    return None


def _bars_topic() -> tuple:
    """(ntfy base, the PC's chart topic): status_feed.json "bars_topic", else the status topic + "-bars"."""
    try:
        cfg = json.load(open(os.path.join(ROOT, "tools", "web_public", "status_feed.json"), encoding="utf-8"))
    except Exception:
        cfg = {}
    base = str(cfg.get("ntfy") or "https://ntfy.sh").rstrip("/")
    topic = str(cfg.get("bars_topic") or ((cfg.get("topic") or "") + "-bars" if cfg.get("topic") else ""))
    return base, topic


def _poll_bars(since: str = "12h") -> tuple:
    """(ok, [ntfy messages]) of the chart topic. Never raises."""
    from engine import datafeed as DF
    base, topic = _bars_topic()
    if not topic:
        return False, []
    return DF.poll(base, topic, since)


def _valid_bar(b, ref: float | None) -> bool:
    try:
        t, o, h, l, c = b[:5]
        if int(t) % 300 or min(o, h, l, c) <= 0 or h < max(o, c) or l > min(o, c):
            return False
        return not (ref and abs(c / ref - 1) > 0.25)          # a decoding slip / wrong market, never a real 5-minute bar
    except Exception:  # noqa: BLE001
        return False


def live_bars(msgs, vk="pinned", ref: float | None = None, now=None) -> tuple:
    """({t: (t, o, h, l, c, sym)}, notes) from the PC's chart posts: signed by the pinned key only (vk=None in tests = no check),
    the bar still forming dropped, every bar validated, the newest post winning a bar both carry."""
    from tools import pc_report as PR
    from tools import status_sign as SS
    if vk == "pinned":
        vk = SS.feed_vk()
        if not vk:
            return {}, ["chart posts: no pinned key in status_feed.json: nothing believed"]
    good = SS.filter_msgs(msgs, vk, now) if vk else [m for m in msgs or [] if isinstance(m, dict)]
    out, bad, posts = {}, 0, 0
    for m in sorted(good, key=lambda m: m.get("time") or 0):
        try:
            p = json.loads(m.get("message") or "")
        except (ValueError, TypeError):
            continue
        if not isinstance(p, dict) or p.get("kind") != PR.BARS_KIND or int(p.get("tf") or 300) != 300:
            continue
        bars = PR.unpack_bars(p)
        if p.get("f"):
            bars = bars[:-1]                                    # still forming when the PC looked
        posts += 1
        sym = str(p.get("sym") or "")[:24]
        for b in bars:
            if _valid_bar(b, ref):
                out[int(b[0])] = (int(b[0]), *[round(float(x), 2) for x in b[1:5]], sym)
            else:
                bad += 1
    notes = [f"chart posts: {posts} signed post(s), {len(out)} closed 5m bar(s)" + (f", {bad} refused (bad bar)" if bad else "")]
    if len(good) < len(msgs or []):
        notes.append(f"chart posts: {len(msgs) - len(good)} message(s) not signed by the PC's key: ignored")
    return out, notes


def save_live(bars: dict, path: str, now=None, keep_days: int = LIVE_KEEP_DAYS) -> tuple:
    """Merge bars into the CSV at path (dedupe by time, the new value wins, sorted, last keep_days). -> (added, total, last t)."""
    import csv
    old = {}
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                try:
                    old[int(r["time"])] = (int(r["time"]), float(r["open"]), float(r["high"]), float(r["low"]),
                                           float(r["close"]), r.get("sym") or "")
                except (ValueError, KeyError, TypeError):
                    continue
    except OSError:
        pass
    added = len(set(bars) - set(old))
    old.update(bars)
    cut = int(now or time.time()) - keep_days * 86400
    rows = [old[t] for t in sorted(old) if t >= cut]
    if bars:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(LIVE_COLS)
            for r in rows:
                w.writerow([r[0], *(_px(x) for x in r[1:5]), r[5]])
        os.replace(tmp, path)
    return added, len(rows), (rows[-1][0] if rows else None)


def _px(x: float) -> str:
    """27202.75 -> "27202.75", 27203.0 -> "27203" (never rounded to fewer digits)."""
    return f"{float(x):.2f}".rstrip("0").rstrip(".")


def _last_close(path: str) -> float | None:
    try:
        with open(path, "rb") as fh:
            fh.seek(max(0, os.path.getsize(path) - 400))
            return float(fh.read().decode("utf-8", "ignore").strip().splitlines()[-1].split(",")[4])
    except Exception:  # noqa: BLE001
        return None


def pull_live(data_dir: str = DATA, dry: bool = False, poll=None) -> dict:
    """The PC's pushed chart bars -> data/pc_live/NQ_5m.csv. -> {"ok", "added", "total", "last", "notes"}."""
    ok, msgs = (poll or _poll_bars)()
    if not ok:
        return {"ok": False, "added": 0, "notes": ["chart posts: ntfy did not answer"]}
    bars, notes = live_bars(msgs, ref=_last_close(os.path.join(data_dir, "NQ_5m.csv")))
    path = os.path.join(data_dir, "pc_live", "NQ_5m.csv")
    if dry:
        return {"ok": True, "added": len(bars), "notes": notes + [f"chart posts: would merge {len(bars)} bar(s) (dry run)"]}
    added, total, last = save_live(bars, path)
    if bars:
        notes.append(f"data/pc_live/NQ_5m.csv: +{added} new bar(s), {total} kept, last {_et_str(last + 300) if last else '?'}")
    return {"ok": True, "added": added, "total": total, "last": last, "notes": notes}


def pull_branch(a, branch: str = "pc-data") -> dict:
    """The PC's pushed branch (pc-data) when it exists and carries days/<day>/ folders like the old branch data. Never raises."""
    try:
        remote = a.remote
        c, _o, _e = git(["remote", "get-url", remote])
        if c:
            remote = "origin"
        c, _o, e = git(["fetch", "-q", remote, branch], timeout=180)
        if c:
            return {"ok": True, "days": 0, "notes": [f"branch {branch}: not there yet (nothing to read)"]}
        days = list_days("FETCH_HEAD")
        if not days:
            return {"ok": True, "days": 0, "notes": [f"branch {branch}: no days/<day>/ folders (other layout): not read"]}
        wrote = copy_days("FETCH_HEAD", a.out)
        return {"ok": True, "days": len(wrote), "notes": [f"branch {branch}: {len(days)} day(s) {min(days)} .. {max(days)}, "
                                                          f"{len(wrote)} new copied"]}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "days": 0, "notes": [f"branch {branch}: read failed ({e.__class__.__name__})"]}


def _sessions_between(a: str, b: str) -> int:
    """CME sessions after day a up to and including day b (0 when a >= b). night-1215-datapull: full closures (Christmas,
    New Year's Day) no longer count (tools/bars_fresh.sessions_behind), so Dec 28 does not read as 2 sessions behind."""
    from tools import bars_fresh
    return bars_fresh.sessions_behind(a, b)


def stale_report(data_dir: str = DATA, now=None) -> list:
    """[{file, last, behind, stale}] for every price / context file: last = its newest bar's CME day (daily files: the date),
    behind = closed weekday sessions after it (a holiday counts too: read 1 as fine), stale = behind > 1."""
    from engine.datapipe import last_session, trading_day
    need = last_session(int(now or time.time()))
    out = []
    for nm in STALE_FILES:
        p = os.path.join(data_dir, f"{nm}.csv")
        last = None
        try:
            with open(p, "rb") as fh:
                fh.seek(max(0, os.path.getsize(p) - 400))
                cell = fh.read().decode("utf-8", "ignore").strip().splitlines()[-1].split(",")[0]
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", cell):
                last = cell
            elif nm.endswith("_1d"):
                last = dt.datetime.fromtimestamp(int(float(cell)), dt.timezone.utc).strftime("%Y-%m-%d")
            else:
                last = trading_day(int(float(cell)))
        except Exception:  # noqa: BLE001
            pass
        behind = _sessions_between(last, need) if last else 99
        out.append({"file": nm, "last": last, "behind": behind, "stale": behind > 1})
    lp = os.path.join(data_dir, "pc_live", "NQ_5m.csv")
    try:
        with open(lp, "rb") as fh:
            fh.seek(max(0, os.path.getsize(lp) - 200))
            t = int(fh.read().decode("utf-8", "ignore").strip().splitlines()[-1].split(",")[0])
        out.append({"file": "pc_live/NQ_5m", "last": _et_str(t + 300), "behind": None, "stale": None})
    except Exception:  # noqa: BLE001
        pass
    return out


def write_status(data_dir: str, rec: dict) -> str:
    p = os.path.join(data_dir, STATUS_FILE)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, p)
    return p


def stale_lines(rows: list) -> list:
    st = [r for r in rows if r.get("stale")]
    if not st:
        return ["STALE: none (every file within 1 session of the last closed one)"]
    return [f"STALE: {r['file']} " + (f"last {r['last']} ({r['behind']} session(s) behind)" if r.get("last") else "missing or unreadable")
            for r in st]


def nightly(a) -> int:
    """--nightly: every allowed source, in order, each one's failure kept from stopping the next; data/pull_status.json.
    0 = ran (stale files are reported, not an error), 1 = the PC answered with something unusable (the lead must look)."""
    now = int(time.time())
    rec = {"t": now, "at": _et_str(now), "sources": {}}
    warn = session_note(now)
    if warn:
        print(warn)
        rec["note"] = warn
    if a.wait is None:
        a.wait = 12
    try:
        rc = latest(a)
    except Exception as e:  # noqa: BLE001
        print(f"PC ask failed: {e.__class__.__name__}: {e}")
        rc = 1
    rec["sources"]["pc_answer"] = {0: "days received", 2: "no answer yet", 3: "nothing new", 1: "problem"}.get(rc, str(rc))
    br = pull_branch(a)
    rec["sources"]["pc_data_branch"] = br
    for ln in br["notes"]:
        print(ln)
    if not a.no_import:
        for ln in import_bars(a.out, a.data, dry=a.dry_run):
            print("  " + ln)
        for ln in import_metals(a.out, os.path.join(a.data, "metals"), dry=a.dry_run):
            print("  " + ln)
    lv = pull_live(a.data, dry=a.dry_run)
    rec["sources"]["pc_chart_posts"] = {k: v for k, v in lv.items() if k != "notes"}
    for ln in lv["notes"]:
        print(ln)
    if not a.no_context and os.path.abspath(a.data) == os.path.abspath(DATA):
        try:
            try:
                import context_refresh as CR
            except ImportError:
                from tools import context_refresh as CR
            cl = CR.run(a.data, dry=a.dry_run)
        except Exception as e:  # noqa: BLE001
            cl = [f"context refresh failed ({e.__class__.__name__})"]
        rec["sources"]["context"] = cl
        for ln in cl:
            print("  " + ln)
    rows = stale_report(a.data, now)
    rec["files"] = rows
    rec["stale"] = [r["file"] for r in rows if r.get("stale")]
    for ln in stale_lines(rows):
        print(ln)
    try:                                                         # night-1215-datapull: the one freshness answer the watch alarms on
        from tools import bars_fresh
        fr = bars_fresh.check(a.data)
        rec["fresh"] = {k: fr.get(k) for k in ("last_day", "need", "behind", "stale", "file")}
        print(("ALARM: " if fr.get("stale") else "") + bars_fresh.line(fr))
    except Exception as e:  # noqa: BLE001
        print(f"freshness check failed ({e.__class__.__name__})")
    if not a.dry_run:
        write_status(a.data, rec)
        print(f"wrote data/{STATUS_FILE}")
    return 1 if rc == 1 else 0



def catchup(a) -> int:
    """--catchup (night-1215-datapull): the retry / backfill run, safe to schedule several times a night. Bars current (the last
    closed session is in data/) = nothing asked, 0. Else the full nightly run: an answer already on the topic is used, an open
    ask of ours is waited for (never a second one), otherwise ONE new ask from the newest day in data/ (so every missed night is
    in it: the PC packs up to 60 days, the cloud asks again from where a size-capped answer stopped). Default wait 0 min (a later
    run collects); --wait N waits. 0 = bars current now, 2 = still missing (asked / waiting), 1 = a problem."""
    from tools import bars_fresh
    fr = bars_fresh.check(a.data)
    if fr.get("behind") == 0 and not a.force:
        print(bars_fresh.line(fr) + ": nothing to ask.")
        return 0
    if fr.get("partial"):              # night-1217: the newest session is only partly in data/ (bars stop before its close)
        print(bars_fresh.line(fr) + ": catching up.")
    else:
        print(f"Bars end {bars_fresh.day_words(fr.get('last_day'))}, the last closed session is {bars_fresh.day_words(fr.get('need'))} "
              f"({fr.get('behind')} behind): catching up.")
    if a.wait is None:
        a.wait = 0
    rc = nightly(a)
    if rc == 1:
        return 1
    fr = bars_fresh.check(a.data)
    return 0 if fr.get("behind") == 0 else 2


PRICE_RX = re.compile(r"^data/(?:NQ|ES)_(?:1m|5m|15m|1h|1d)\.csv$")
CONTEXT_RX = re.compile(r"^data/(?:VIX|VXN|GEX|CBOE_vol)_1d\.csv$")
ROLLS_RX = re.compile(r"^data/\w+_rolls\.json$")


def tail_only(old: bytes, new: bytes) -> bool:
    """new = old with rows added at the end; the old LAST row may be rewritten (a daily bar completed), nothing above it."""
    if new == old:
        return True
    body = old.rstrip(b"\n")
    cut = body.rfind(b"\n")
    keep = body[:cut + 1] if cut >= 0 else b""
    return new.startswith(keep) and new.count(b"\n") >= old.count(b"\n")


def commit_data(dry: bool = False) -> tuple:
    """--commit-data (night-1215-datapull): commit the price / context files a pull extended, ONLY when every change is rows added
    at the end (tail_only). A rewrite of older bars (a roll back-adjust) or a changed *_rolls.json is refused for the lead
    (docs/ROLL_DEC_2026.md): (4, lines). Nothing changed = (3, lines); committed = (0, lines). Commits nothing else, never pushes."""
    c, o, e = git(["diff", "--name-only", "HEAD", "--", "data"])
    if c:
        return 1, [f"git diff failed: {e.strip()[:120]}"]
    changed = [p for p in o.split() if p]
    rolls = [p for p in changed if ROLLS_RX.match(p)]
    if rolls:
        return 4, [f"NOT committed: {', '.join(rolls)} changed (a roll): the lead checks it and commits by hand"]
    lines, take = [], []
    for p in changed:
        if not (PRICE_RX.match(p) or CONTEXT_RX.match(p) or p == f"data/{STATUS_FILE}"):
            continue
        if p == f"data/{STATUS_FILE}":
            take.append(p)
            continue
        c, old, _e = git(["show", f"HEAD:{p}"], binary=True)
        try:
            with open(os.path.join(REPO, p), "rb") as fh:
                new = fh.read()
        except OSError:
            new = b""
        if c == 0 and tail_only(old, new):
            take.append(p)
        elif PRICE_RX.match(p):
            return 4, [f"NOT committed: {p} rewrote older bars (a roll / back-adjust?): the lead checks it and commits by hand"]
        else:
            lines.append(f"skipped {p}: older rows changed")
    bars = [p for p in take if PRICE_RX.match(p)]
    if not bars:
        return 3, lines + ["no new bars to commit"]
    from tools import bars_fresh
    fr = bars_fresh.check(os.path.join(REPO, "data"))
    msg = f"data: PC bars to {fr.get('last_day') or '?'} (append-only, tools/data_pull.py --commit-data)"
    if dry:
        return 0, lines + [f"would commit {len(take)} file(s): {msg}"]
    c, _o, e = git(["add", "--", *take])
    if c == 0:
        c, _o, e = git(["commit", "-q", "-m", msg, "--", *take])
    if c:
        return 1, lines + [f"git commit failed: {e.strip()[:160]}"]
    return 0, lines + [f"committed {len(take)} file(s): {msg}"]


def feed_status() -> int:
    from engine import datafeed as DF
    ok, answers = answers_on_topic(since="12h")
    print(f"ntfy topic {DF.feed_cfg()[1]}: " + ("not reachable" if not ok else f"{len(answers)} answer(s) in 12 h"))
    for x in answers[-5:]:
        print(f"  {_et_str(x.get('time'))}: request {x.get('req')}, {x.get('days')} day(s) {x.get('from')} .. {x.get('to')}"
              f"{' (more)' if x.get('more') else ''}, {x.get('size') or 0:,} bytes"
              + ("" if x.get("url") else " (nothing to send)"))
    try:
        with open(os.path.join(OUT, "_last_pull.json"), encoding="utf-8") as fh:
            r = json.load(fh)
        print(f"last pull here: {_et_str(r.get('t'))}, {len(r.get('days') or [])} day(s) {r.get('from')} .. {r.get('to')}")
    except Exception:
        print("last pull here: none yet")
    print(f"data/ needs the PC's bars from: {newest_day()}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Pull the PC's days (futures bars, trades, review): --latest over ntfy, else the "
                                             "backup repo branch data.")
    ap.add_argument("--latest", action="store_true", help="ask the PC over ntfy and import (engine/datafeed.py)")
    ap.add_argument("--of", action="store_true", help="the order-flow summaries: pages the PC pushed (tools/of_send_now.py) or one ask "
                    "a night (up to 400 days back), then the battery; with --latest also the bars")
    ap.add_argument("--of1m", action="store_true", help="night-1215-ofdata: ONE ask a night for the PC's 1-minute order flow "
                    "(engine/of1m; the PC answers only when switched on), then collect it")
    ap.add_argument("--of-harvest", action="store_true", help="night-1215-ofdata: keep every order-flow page on the topic (any "
                    "session's ask; pages live 3 h) in data/pc_days + data/of_store; asks nothing")
    ap.add_argument("--no-battery", action="store_true", help="--latest: skip the order-flow battery run")
    ap.add_argument("--since", default=None, help="--latest: first CME day to ask for (default: the newest day in data/)")
    ap.add_argument("--wait", type=float, default=None, help="--latest: minutes to wait for the PC (default 9; 0 = only ask)")
    ap.add_argument("--feed-status", action="store_true", help="show the answers on the ntfy topic and the last pull")
    ap.add_argument("--remote", default="olympus")
    ap.add_argument("--repo", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--ref", default=None, help="read this ref instead of FETCH_HEAD (implies --no-fetch unless given)")
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--data", default=DATA)
    ap.add_argument("--queue", default=QUEUE)
    ap.add_argument("--no-import", action="store_true")
    ap.add_argument("--no-context", action="store_true", help="skip the CBOE vol / GEX / VIX refresh (tools/context_refresh.py)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="re-copy every day folder")
    ap.add_argument("--review", action="store_true")
    ap.add_argument("--edge", action="store_true")
    ap.add_argument("--nightly", action="store_true", help="h5-pullrobust: the scheduled run (19:25 ET): the PC's answer, branch "
                    "pc-data, the PC's chart posts, CBOE/GEX/VIX, then data/pull_status.json (what is stale)")
    ap.add_argument("--catchup", action="store_true", help="night-1215-datapull: the retry / backfill run (nothing asked when the "
                    "bars are current; uses an answer on the topic or an open ask; default --wait 0)")
    ap.add_argument("--commit-data", action="store_true", help="commit the price / context files a pull extended (append-only "
                    "changes only; a roll rewrite is refused for the lead); never pushes")
    ap.add_argument("--live-only", action="store_true", help="only the PC's chart posts -> data/pc_live/NQ_5m.csv")
    a = ap.parse_args(argv)
    if a.feed_status:
        return feed_status()
    if a.live_only:
        r = pull_live(a.data, dry=a.dry_run)
        for ln in r["notes"]:
            print(ln)
        return 0 if r["ok"] else 1
    if a.commit_data:
        rc, lines = commit_data(dry=a.dry_run)
        for ln in lines:
            print(ln)
        return rc
    if a.catchup:
        return catchup(a)
    if a.nightly:
        return nightly(a)
    if a.of_harvest:                                            # night-1215-ofdata: keep every order-flow page on the topic
        r = harvest_of(a.out)
        print(f"order-flow harvest: {r['pages']} page(s), {r['days']} 5m day(s), {r['of1m']} 1m day(s)"
              + (f"; store months {', '.join(r.get('store') or []) or 'unchanged'}" if r['pages'] else "")
              + (f"; problems: {'; '.join(r['errors'])[:300]}" if r['errors'] else ""))
        if not a.of and not a.of1m:
            return 0 if r["ok"] else 2
    if a.of1m:
        return latest_of1m(a)
    if a.of and not a.latest:                                   # day-ofmax: `--of` alone = the order-flow pages + the battery
        rc = latest_of(a)
        if not a.no_battery and not a.dry_run:
            run_battery(a.out)
            run_v4(a.out)
        return 0 if rc in (0, 3) else rc
    if a.latest:
        warn = session_note()
        if warn:
            print(warn)
        rc = latest(a)
        if rc not in (0, 3):
            return rc
        if rc == 3:
            print("Nothing new from the PC.")
        if a.of:
            latest_of(a)
    else:
        global REPO
        REPO = a.repo or REPO
        ref = a.ref or "FETCH_HEAD"
        if not a.no_fetch and not a.ref:
            ok, err = fetch(a.remote)
            if not ok:
                print(f"git fetch {a.remote} data failed: {err or 'no branch data yet'}")
                print("  The PC no longer pushes there (the backup repo is public): use python tools/data_pull.py --latest")
                return 1
            c, o, _e = git(["rev-parse", "FETCH_HEAD"])
            ref = o.strip() if c == 0 and o.strip() else ref
        days = list_days(ref)
        if not days:
            print("branch data has no day folders yet")
            return 1
        wrote = copy_days(ref, a.out, a.force)
        print(f"days on branch data: {len(days)} ({min(days)} .. {max(days)}); copied {len(wrote)} to {os.path.relpath(a.out, ROOT)}/")
    if not a.no_import:
        for ln in import_bars(a.out, a.data, dry=a.dry_run):
            print("  " + ln)
        for ln in import_metals(a.out, os.path.join(a.data, "metals"), dry=a.dry_run):
            print("  " + ln)
        if not a.no_context and os.path.abspath(a.data) == os.path.abspath(DATA):
            # night-cleanup 2026-11-22: the CBOE vol / GEX / VIX / VXN daily files never came from the PC (its data/ stays
            # there); CBOE and SqueezeMetrics answer from the cloud, so they are refreshed here (tools/context_refresh.py)
            try:
                import context_refresh as CR
            except ImportError:
                from tools import context_refresh as CR
            for ln in CR.run(a.data, dry=a.dry_run):
                print("  " + ln)
    n = 0 if a.dry_run else queue_proposals(a.out, a.queue)
    print(f"research queue: +{n} proposal(s) -> {os.path.relpath(a.queue, ROOT)}")
    if a.review:
        from engine import datapipe, zeus_review
        R = zeus_review.review(datapipe.load_days(a.out), zeus_review.edge_light())
        print(R["text"])
        for i in R["items"]:
            print(f"  [{'!!' if i['level'] == 'act' else '..'}] {i['text']}")
        pc = (datapipe.load_day(os.path.join(a.out, R["day"])) or {}).get("review") if R.get("day") else None
        if pc and pc.get("text") != R["text"]:
            print(f"  (the PC wrote: {pc.get('text')})")
    if a.edge and not a.dry_run:
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "edge_health.py")], cwd=ROOT)
    if a.latest and not a.no_battery and not a.dry_run:
        run_battery(a.out)
        run_v4(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
