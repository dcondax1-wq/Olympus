"""ATLAS SHIELD SW1 as a PAPER SHADOW (WAVE 1211 lane shield-shadow; research/wave1211/atlas-shield/DESIGN.md + RESULT.md).

DISPLAY + LOG ONLY. It never blocks, sizes, routes or arms anything: AccountB.entry / Combo25.entry call tag() AFTER the order
went out (and only inside try/except), and nothing in the bot reads what this module returns or writes.

SW1 (pre-registered, atlas-shield DESIGN.md "(b) Switches"):
  line   = the sum, in R, of ATLAS's last 40 trades CLOSED on earlier sessions (R per micro = (pnl / q) /
           ((risk + 0.25) x 2 + 1.90) = fleet_sim net_r). Before each session: OFF -> ON when line < -1.58R (the AEGIS N40 warning
           line); ON -> OFF once line >= 0R. OFF during the first 40 trades.
  while ON the shield would skip an ATLAS signal when any of (atlas-shield shield.py rule_flags):
    R1 chop   5m ADX14 (Wilder, bars closed at or before the entry) < 20; < 18 for the MACD member (macd_sweep)
    R2 V09    fading an accepted break-and-retest of PDH / PWH / ONH (a short; PDL / PWL / ONL for a long) in the last 24 closed
              5m bars (research/wave1211/filters-levels/levels.py br_against)
    R3 EMA03  the London EMA member (ema_lon_vix) at any ET hour but 03:00-03:59
The trade source of the line = the bot's own closed ATLAS trades: every ATLAS lane's state file (engine/account_b.lane_files: account
B, the Rapid lanes, the combo lanes, + the kept eval files live_state_acct*.eval_*.json), one row per (member, entry_t) across lanes
(the same signal on two accounts is one ATLAS trade). The AEGIS health line has no PC code yet (AEGIS_SUMMARY item 1 "Claude does
it"): line() IS that line; the post carries it in ab.sw.

Files (PC-only, gitignored logs/: the repo is public): logs/atlas_shield/shadow.jsonl, one row per tagged signal.
Status for the PC post: tiny() -> {"on", "l" line R, "n" trades in the line, "t" tagged, "w" would skip, "u" $ of the would-skip
trades closed so far (negative = the shield would have saved that)} <= 60 bytes; tools/pc_report puts it in the core "ab" block
as "sw"; the PC health page (tools/web_public/nq/pchealth_core.js check 13) shows one line.

    python -X utf8 -m engine.atlas_shield            print the line, the switch, the counts
"""
from __future__ import annotations

import datetime as _dt
import glob
import json
import os
import threading
import time as _time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "logs", "atlas_shield", "shadow.jsonl")
NY = ZoneInfo("America/New_York")
N_LINE, ON_BELOW, OFF_AT = 40, -1.58, 0.0
ADX_EMA_SR, ADX_MD = 20.0, 18.0
BR_N, TICK, COMM = 24, 0.25, 1.90
MEMBER = {"ema_lon_vix": "EMA", "macd_sweep": "MD", "sr_nyreclaim": "SR"}
BARS = 6000                       # 5m bars used for ADX + levels (~3 weeks of 23 h sessions: the weekly level + a settled ADX)
LOG_KEEP_BYTES = 2_000_000        # the log is trimmed to its newest half past this


# ------------------------------------------------------------------ the 40-trade line (the bot's own closed ATLAS trades)
def _trading_day(ts) -> str:
    from engine import account_b as AB
    return AB.trading_day(int(ts))


def state_files(data_dir: str | None = None) -> list:
    """Every ATLAS lane state file (account B first, so a duplicate keeps B's row) + the kept eval files."""
    from engine import account_b as AB
    d = data_dir or os.path.join(ROOT, "data")
    out = [p for _, p in AB.lane_files(d)]
    for p in sorted(glob.glob(os.path.join(d, "live_state_acct*.eval_*.json"))):
        if p not in out:
            out.append(p)
    return out


def trade_r(pnl, pv: dict):
    """R per micro of one closed trade (fleet_sim net_r on the bot's real $); None when the record lacks qty / risk."""
    try:
        q, risk = int(pv.get("qty") or 0), float(pv.get("risk_pts"))
        if q < 1 or not risk > 0:
            return None
        return (float(pnl) / q) / ((risk + 0.25) * 2.0 + COMM)
    except (TypeError, ValueError):
        return None


def closed_trades(data_dir: str | None = None) -> list:
    """[{key, entry_t, exit_t, day, pnl, r}] in exit order, one per (member, entry_t). Never raises."""
    seen, rows = set(), []
    for p in state_files(data_dir):
        try:
            with open(p, encoding="utf-8") as fh:            # closed at once (Windows: a held handle delays the bot's own replace)
                b = json.load(fh)
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(b, dict):
            continue
        prov = b.get("prov") if isinstance(b.get("prov"), dict) else {}
        for c in b.get("closes") or []:
            try:
                if not isinstance(c, (list, tuple)) or len(c) < 4:
                    continue
                et_, xt, pnl = int(c[3]), int(c[1]), float(c[2])
                pv = prov.get(str(et_)) or {}
                key = str(pv.get("key") or "")
                if (key, et_) in seen:
                    continue
                r = trade_r(pnl, pv)
                if r is None:
                    continue
                seen.add((key, et_))
                rows.append({"key": key, "entry_t": et_, "exit_t": xt, "day": _trading_day(xt), "pnl": pnl, "r": r})
            except (TypeError, ValueError):
                continue
    rows.sort(key=lambda z: (z["exit_t"], z["entry_t"]))
    return rows


def switch(trades: list, day: str) -> dict:
    """SW1 for the session `day` (shield.py switch_states): {on, line (R, None while < 40 trades), n}. Recomputed from scratch."""
    days = sorted({z["day"] for z in trades if z["day"] < day} | {day})
    on, s40, i, hist = False, None, 0, []
    tr = [z for z in trades if z["day"] < day]
    for d in days:
        while i < len(tr) and tr[i]["day"] < d:
            hist.append(tr[i]["r"])
            i += 1
        s40 = sum(hist[-N_LINE:]) if len(hist) >= N_LINE else None
        if s40 is not None:
            if not on and s40 < ON_BELOW:
                on = True
            elif on and s40 >= OFF_AT:
                on = False
    n = min(len(hist), N_LINE)
    return {"on": on, "line": None if s40 is None else round(s40, 2),
            "sum": round(sum(hist[-N_LINE:]), 2) if hist else 0.0, "n": n}


# ------------------------------------------------------------------ the rule flags at the entry (bars closed before it)
def _cols(df5, entry_t):
    import numpy as np
    t = df5["time"].to_numpy(np.int64)
    k = int(np.searchsorted(t + 300, int(entry_t), side="right"))   # bars closed at or before the entry
    a = max(0, k - BARS)
    return (t[a:k].copy(), df5["high"].to_numpy(float)[a:k].copy(), df5["low"].to_numpy(float)[a:k].copy(),
            df5["close"].to_numpy(float)[a:k].copy())


def adx14(h, lo, c):
    """5m ADX14 of the last bar (research/wave1211/filters-trend/run_filters.py load_tf, the same seeding)."""
    import numpy as np
    if len(c) < 30:
        return None
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - lo, np.maximum(abs(h - pc), abs(lo - pc)))
    up, dn = h - np.r_[h[0], h[:-1]], np.r_[lo[0], lo[:-1]] - lo
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)

    def wild(x, n=14):
        o = np.empty_like(x)
        s = x[:n].sum()
        o[:n] = s
        for i in range(n, len(x)):
            s = s - s / n + x[i]
            o[i] = s
        return o
    atr, ps, ms = wild(tr), wild(pdm), wild(mdm)
    pdi, mdi = 100 * ps / np.maximum(atr, 1e-9), 100 * ms / np.maximum(atr, 1e-9)
    dx = 100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9)
    a = dx[0]
    for v in dx:
        a = (a * 13 + v) / 14
    return float(a)


def _wall(day: _dt.date, minutes: int) -> float:
    base = _dt.datetime(day.year, day.month, day.day, tzinfo=NY)
    return (base.replace(tzinfo=None) + _dt.timedelta(minutes=minutes)).replace(tzinfo=NY).timestamp()


def levels(t, h, lo, T) -> dict:
    """PDH/PDL, PWH/PWL, ONH/ONL known at T from the given closed bars (filters-levels levels.raw / dol.load: CME day 18:00 ET,
    the day closes 17:00; the week of Monday closes Friday 17:00; ON = the day's bars before 09:30, done once 09:30 has closed)."""
    import numpy as np
    out = {}
    if len(t) < 300:
        return out
    et = [_dt.datetime.fromtimestamp(int(x), NY) for x in t]
    tday = [(e + _dt.timedelta(hours=6)).date() for e in et]
    mod = np.array([e.hour * 60 + e.minute for e in et])
    D, W = {}, {}
    for i, d in enumerate(tday):
        D.setdefault(d, []).append(i)
        W.setdefault(d - _dt.timedelta(days=d.weekday()), []).append(i)
    n = len(t)
    for kind, grp, nm in (("D", D, "pd"), ("W", W, "wk")):
        best = None
        for k, ii in grp.items():
            end = _wall(k, 17 * 60) if kind == "D" else _wall(k, 4 * 1440 + 17 * 60)
            if end <= T and ii[-1] < n and (best is None or end > best[0]):
                best = (end, ii)
        if best:
            ii = best[1]
            out[nm + "h"], out[nm + "l"] = float(h[ii].max()), float(lo[ii].min())
    q = tday[-1]
    ii = np.array(D[q])
    rth = ii[(mod[ii] >= 570) & (mod[ii] < 960)]
    on_end = int(rth[0]) if len(rth) else n
    out["on_done"] = n >= on_end and len(rth) > 0
    s = int(ii[0])
    oe = min(n, on_end)
    if oe > s:
        out["onh"], out["onl"] = float(h[s:oe].max()), float(lo[s:oe].min())
    return out


def br_against(t, h, lo, c, T, d) -> bool | None:
    """V09 (filters-levels levels.br_against): an accepted break-and-retest against the trade in the last 24 closed bars.
    None = not enough bars (research: a trade missing the flag is kept)."""
    import numpy as np
    L = levels(t, h, lo, T)
    if not L:
        return None
    n = len(c)
    a = n - BR_N
    for nm in (("pdh", "wkh", "onh") if d < 0 else ("pdl", "wkl", "onl")):
        lv = L.get(nm)
        if lv is None or (nm.startswith("on") and not L.get("on_done")):
            continue
        if d < 0:
            br = np.flatnonzero(c[a:n] > lv + TICK)
            if not len(br) or c[n - 1] <= lv:
                continue
            k0 = a + br[0]
            rt = np.flatnonzero((lo[k0 + 1:n] <= lv + TICK) & (c[k0 + 1:n] > lv))
        else:
            br = np.flatnonzero(c[a:n] < lv - TICK)
            if not len(br) or c[n - 1] >= lv:
                continue
            k0 = a + br[0]
            rt = np.flatnonzero((h[k0 + 1:n] >= lv - TICK) & (c[k0 + 1:n] < lv))
        if len(rt):
            return True
    return False


def flags(key: str, entry_t: int, d: int, df5=None, cols=None) -> dict:
    """{m, adx, r1, r2, r3, sh} for one ATLAS signal (closed 5m bars only; cols = _cols(df5, entry_t) already cut)."""
    m = MEMBER.get(str(key), str(key))
    t, h, lo, c = cols if cols is not None else _cols(df5, entry_t)
    a = adx14(h, lo, c)
    v = br_against(t, h, lo, c, int(entry_t), 1 if int(d) == 1 else -1)
    hr = _dt.datetime.fromtimestamp(int(entry_t), NY).hour
    r1 = a is not None and a < (ADX_MD if m == "MD" else ADX_EMA_SR)
    r2 = bool(v)
    r3 = m == "EMA" and hr != 3
    return {"m": m, "adx": None if a is None else round(a, 1), "r1": r1, "r2": r2, "r3": r3, "sh": r1 or r2 or r3,
            "miss": [x for x, y in (("adx", a), ("v09", v)) if y is None]}


# ------------------------------------------------------------------ the log (PC-only) + the hook
def _read_log(path: str | None = None) -> list:
    out = []
    try:
        with open(path or LOG, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    r = json.loads(ln)
                    if isinstance(r, dict):
                        out.append(r)
                except ValueError:
                    continue
    except OSError:
        pass
    return out


_SEEN: dict = {}
_LOCK = threading.Lock()
SYNC = False                      # tests: True = the hook tags in the caller's thread (the bot: a daemon thread, never in its poll)


def _seen(path: str) -> set:
    if path not in _SEEN:
        _SEEN[path] = {(str(r.get("key")), int(r.get("entry_t") or 0)) for r in _read_log(path)}
    return _SEEN[path]


def tag(key: str, entry_t: int, d: int, df5=None, lane: str = "", now=None, data_dir: str | None = None,
        path: str | None = None, cols=None) -> dict | None:
    """Tag one ATLAS signal the bot took: would the shield (SW1) have skipped it? Appends one row per (member, entry_t) to the
    PC-only log. Returns the row (None = already tagged / failed). NEVER raises and changes nothing the bot uses."""
    try:
        with _LOCK:
            p = path or LOG
            k = (str(key), int(entry_t))
            if k in _seen(p):
                return None
            sw = switch(closed_trades(data_dir), _trading_day(int(entry_t)))
            f = flags(key, int(entry_t), int(d), df5, cols=cols)
            why = [nm for nm, x in (("adx", f["r1"]), ("v09", f["r2"]), ("ema03", f["r3"])) if x]
            row = {"t": int(now if now is not None else _time.time()), "day": _trading_day(int(entry_t)), "lane": str(lane)[:12],
                   "key": str(key), "m": f["m"], "entry_t": int(entry_t), "dir": 1 if int(d) == 1 else -1,
                   "on": bool(sw["on"]), "line": sw["line"], "n": sw["n"], "adx": f["adx"],
                   "r1": f["r1"], "r2": f["r2"], "r3": f["r3"], "sh": f["sh"], "would_skip": bool(sw["on"] and f["sh"]),
                   "why": why, "miss": f["miss"], "paper": True}
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
            _seen(p).add(k)
            try:
                if os.path.getsize(p) > LOG_KEEP_BYTES:
                    rows = _read_log(p)
                    with open(p, "w", encoding="utf-8") as fh:
                        fh.writelines(json.dumps(r, separators=(",", ":")) + "\n" for r in rows[len(rows) // 2:])
            except OSError:
                pass
            return row
    except Exception:  # noqa: BLE001
        return None


def hook(acct, key, entry_t, d, df5):
    """The one call the ATLAS lanes make AFTER an entry was routed. Copies the closed bars it needs (~1 ms), then tags in a daemon
    thread (SYNC: in this thread). Swallows everything; the bot never reads what it returns (the thread, or the row when SYNC)."""
    try:
        sp = str(getattr(acct, "state_path", "") or "")
        dd = os.path.dirname(sp) or None
        lane = os.path.basename(sp)[len("live_state_"):-len(".json")] if sp else "b"
        now = acct.clock() if callable(getattr(acct, "clock", None)) else None
        cols = _cols(df5, int(entry_t))
        args = (str(key), int(entry_t), int(d))
        kw = {"lane": lane, "now": now, "data_dir": dd, "cols": cols}
        if dd and os.path.normcase(os.path.realpath(dd)) != os.path.normcase(os.path.realpath(os.path.join(ROOT, "data"))):
            kw["path"] = os.path.join(dd, "atlas_shield_shadow.jsonl")   # a replay / test bot in a temp folder: never the PC's log
        if SYNC:
            return tag(*args, **kw)
        th = threading.Thread(target=tag, args=args, kwargs=kw, name="atlas-shield-shadow", daemon=True)
        th.start()
        return th
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ the status block (<= 60 bytes)
def tiny(data_dir: str | None = None, path: str | None = None, now=None) -> dict | None:
    """{"on", "l", "n", "t", "w", "u"} for the PC post (ab.sw). None on any error."""
    try:
        tr = closed_trades(data_dir)
        sw = switch(tr, _trading_day(int(now if now is not None else _time.time())))
        rows = _read_log(path)
        ws = {(str(r.get("key")), int(r.get("entry_t") or 0)) for r in rows if r.get("would_skip")}
        u = sum(z["pnl"] for z in tr if (z["key"], z["entry_t"]) in ws)
        return {"on": int(sw["on"]), "l": sw["line"] if sw["line"] is not None else sw["sum"], "n": sw["n"],
                "t": len(rows), "w": len(ws), "u": int(round(u))}
    except Exception:  # noqa: BLE001
        return None


def main() -> None:
    tr = closed_trades()
    sw = switch(tr, _trading_day(int(_time.time())))
    print(f"ATLAS shield SW1 (paper shadow): {'ON' if sw['on'] else 'off'}; last {sw['n']} trades {sw['sum']:+.2f}R"
          + ("" if sw["line"] is not None else f" (warming up: {N_LINE} trades needed)"))
    print(f"tiny: {json.dumps(tiny(), separators=(',', ':'))}")


if __name__ == "__main__":
    main()
