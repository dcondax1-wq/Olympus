"""Markets snapshot over the PRIVATE PC link (READ-ONLY; day-ascend-mkt 2026-12-09, PROJECT ASCEND 3.4 "Markets").

What: for each futures root the owner watches (NQ ES RTY YM CL GC ZN 6E VX), what the PC really records RIGHT NOW, answered only when
the phone asks (no thread, nothing scheduled):
  recorded  is the root in le_ticks\\instruments.txt (the list LE_TickRec subscribes: NQ / ES by `engine.tickrec enable`, the other 7
            only after `python -m engine.wsbrain setup` added the Wall Street pack, engine/xmkt.py)
  last      the newest trade of today's raw recorder file le_ticks\\<ROOT>_<ET day>.csv (t_ms,price,size,bid,ask), read from its last
            64 KB only, with its time, the quote at that print (spread) and the contract
  prior     the last trade before the most recent 17:00 ET (the CME daily break) found by a BINARY SEARCH on that day's raw file
            (<= 40 seeks of 4 KB), else the last 1-minute bar before it in data/xmkt/<ROOT>/<day>.csv.gz. Labelled "last trade before
            17:00 ET", NOT the exchange's official settlement. No change is computed across two contracts (the roll).
  book      NQ only: the newest depth snapshot (engine/depthstream ring, else the last 8 KB of today's depth file): spread, top-5 sizes
  vol       VIX / VXN / VIX3M daily closes (data/VIX_1d.csv, VXN_1d.csv, CBOE_vol_1d.csv: CBOE, free) and NQ ATR(14) from data/NQ_1d.csv
            (TradingView NQ1! exports / the PC's bars), each with its date
  recorders the tick recorder's flag, the book recorder's status line

  GET /api/next/markets/snapshot          the answer (cached 3 s)

Licensing: real-time CME prices go ONLY to the owner's own phone over his private Tailscale link (engine/live_site: GET only); this
module never posts anywhere and never writes a file. The public site's Markets page never asks it.

SAFETY (red-teamed in tests/test_depthstream.py): read-only (opens for reading only, imports nothing that trades); OFF switch
LE_MARKETSNAP=0 or data/marketsnap.json {"enabled": false}; lazy (work only when asked; 3 s cache; one build at a time); bounded
(<= 64 KB tail per root, <= 40 binary-search reads of 4 KB per prior close, <= 2 MB of daily CSV tails); never raises.
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import json
import math
import os
import threading
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CFG_PATH = os.path.join(DATA, "marketsnap.json")
ENV = "LE_MARKETSNAP"
ET = ZoneInfo("America/New_York")
ROOTS = ("NQ", "ES", "RTY", "YM", "CL", "GC", "ZN", "6E", "VX")
NAMES = {"NQ": "Nasdaq-100 E-mini", "ES": "S&P 500 E-mini", "RTY": "Russell 2000", "YM": "Dow", "CL": "Crude oil", "GC": "Gold",
         "ZN": "10-year note", "6E": "Euro FX", "VX": "VIX futures"}
TICKS = {"NQ": 0.25, "ES": 0.25, "RTY": 0.1, "YM": 1.0, "CL": 0.01, "GC": 0.1, "ZN": 1 / 64, "6E": 0.00005, "VX": 0.05}
TAIL = 65536
SEEK_BLOCK = 4096
SEEK_MAX = 40
CACHE_S = 3.0
DAILY_TAIL = 256 * 1024
_LOCK = threading.Lock()
_CACHE = {"t": 0.0, "v": None}


def enabled() -> bool:
    try:
        if os.environ.get(ENV, "").strip() == "0":
            return False
        if os.path.exists(CFG_PATH):
            with open(CFG_PATH, encoding="utf-8") as fh:
                c = json.load(fh)
            if isinstance(c, dict) and c.get("enabled") is False:
                return False
    except Exception:  # noqa: BLE001
        return True
    return True


def nt_dir() -> str | None:
    o = os.environ.get("OLYMPUS_NT_DIR")
    if o:
        return o
    home = os.path.expanduser("~")
    for p in (os.path.join(home, "Documents", "NinjaTrader 8"), os.path.join(home, "OneDrive", "Documents", "NinjaTrader 8")):
        if os.path.isdir(p):
            return p
    return None


def front_by_rule(root: str, day: dt.date) -> str:
    """The front contract by the recorder's roll rule (engine/xmkt.front_name for the pack; the equity quarterly rule otherwise)."""
    try:
        from engine import xmkt                           # data only (tests check it imports nothing that trades)
        return xmkt.front_name(root, day)
    except Exception:  # noqa: BLE001
        y, m = day.year, day.month
        for _ in range(5):
            if m % 3 == 0:
                first = dt.date(y, m, 1)
                fri3 = first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
                if day < fri3 - dt.timedelta(days=8):
                    break
            m, y = (1, y + 1) if m == 12 else (m + 1, y)
        return "%s %02d-%02d" % (root, m, y % 100)


def _line(raw: bytes):
    """'t_ms,price,size,bid,ask' -> (t_ms, px, bid, ask) or None."""
    p = raw.decode("ascii", "replace").strip().split(",")
    if len(p) < 3:
        return None
    try:
        t, px = int(float(p[0])), float(p[1])
        bid = float(p[3]) if len(p) > 3 and p[3] else 0.0
        ask = float(p[4]) if len(p) > 4 and p[4] else 0.0
    except ValueError:
        return None
    if t <= 0 or not math.isfinite(px) or px <= 0:
        return None
    if not (math.isfinite(bid) and math.isfinite(ask)) or bid <= 0 or ask <= 0 or ask < bid:
        bid = ask = 0.0
    return t, px, bid, ask


def last_trade(path: str, tail: int = TAIL):
    """The newest valid row of a recorder CSV, from its last `tail` bytes."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - tail))
            data = fh.read(tail)
    except OSError:
        return None
    for ln in reversed(data.split(b"\n")[1 if size > tail else 0:]):
        r = _line(ln)
        if r:
            return r
    return None


def last_before(path: str, t_ms: int):
    """The last valid row with t < t_ms in a time-ordered recorder CSV: binary search on byte offsets (<= SEEK_MAX reads of
    SEEK_BLOCK bytes), then one block scan. None when the file is missing or nothing is before t_ms."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            def first_at(off):
                fh.seek(off)
                blk = fh.read(SEEK_BLOCK)
                parts = blk.split(b"\n")
                for ln in (parts[1:] if off > 0 else parts):
                    r = _line(ln)
                    if r:
                        return r
                return None
            lo, hi, n = 0, size, 0
            while hi - lo > SEEK_BLOCK and n < SEEK_MAX:
                mid = (lo + hi) // 2
                r = first_at(mid)
                n += 1
                if r is None or r[0] >= t_ms:
                    hi = mid
                else:
                    lo = mid
            fh.seek(lo)
            blk = fh.read(min(size - lo, hi - lo + 2 * SEEK_BLOCK))
        best = None
        parts = blk.split(b"\n")
        for ln in (parts[1:] if lo > 0 else parts):
            r = _line(ln)
            if r and r[0] < t_ms:
                best = r
            elif r and r[0] >= t_ms:
                break
        return best
    except OSError:
        return None


def settle_cut(t_ms: int) -> tuple:
    """(the most recent weekday 17:00 ET at or before t_ms, in ms; its ET date)."""
    d = dt.datetime.fromtimestamp(t_ms / 1000, ET)
    c = d.replace(hour=17, minute=0, second=0, microsecond=0)
    if c > d:
        c -= dt.timedelta(days=1)
    while c.weekday() >= 5:
        c -= dt.timedelta(days=1)
    return int(c.timestamp() * 1000), c.date()


def _xmkt_close_before(root: str, day: dt.date, t_ms: int):
    p = os.path.join(DATA, "xmkt", root, f"{day:%Y-%m-%d}.csv.gz")
    try:
        if not os.path.exists(p) or os.path.getsize(p) > 4 * 1024 * 1024:
            return None
        best = None
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    t, c = int(float(r["t"])), float(r["c"])
                except (KeyError, ValueError):
                    continue
                if (t + 60) * 1000 <= t_ms and c > 0:
                    best = ((t + 60) * 1000, c)
        return best
    except Exception:  # noqa: BLE001
        return None


def _instruments(rd: str | None) -> list:
    try:
        with open(os.path.join(rd, "instruments.txt"), encoding="utf-8") as fh:
            return [x.strip()[:24] for x in fh.read(4096).splitlines() if x.strip()][:40]
    except (OSError, TypeError):
        return []


def root_row(root: str, rd: str | None, inst: list, now_s: float) -> dict:
    today = dt.datetime.fromtimestamp(now_s, ET).date()
    rec = next((x for x in inst if x.upper().startswith(root + " ")), None)
    out = {"root": root, "name": NAMES.get(root, root), "tick": TICKS.get(root), "recorded": bool(rec),
           "sym": rec or front_by_rule(root, today), "sym_src": "recorder" if rec else "roll rule"}
    if not rd:
        out["why"] = "no NinjaTrader folder on this computer"
        return out
    last, src = None, ""
    for back in range(0, 4):                            # today's file, else the newest of the last 3 days (weekend / holiday)
        d = today - dt.timedelta(days=back)
        p = os.path.join(rd, f"{root}_{d:%Y-%m-%d}.csv")
        if os.path.exists(p):
            last = last_trade(p)
            if last:
                src = f"le_ticks/{root}_{d:%Y-%m-%d}.csv"
                break
    if not last:
        out["why"] = ("recorded, but no trade in today's file yet" if rec else
                      "not recorded: the PC's tick recorder does not subscribe " + root + (
                          " (python -X utf8 -m engine.wsbrain setup adds the Wall Street pack)" if root not in ("NQ", "ES") else
                          " (python -m engine.tickrec enable --roots NQ,ES)"))
        return out
    t, px, bid, ask = last
    out.update({"px": px, "t_ms": t, "age_s": round(now_s - t / 1000, 1), "src": src})
    if bid > 0 and ask > 0:
        out.update({"bid": bid, "ask": ask, "spread_ticks": round((ask - bid) / TICKS.get(root, 1), 2)})
    cut, cday = settle_cut(t)
    prior, psrc = None, ""
    p = os.path.join(rd, f"{root}_{cday:%Y-%m-%d}.csv")
    if os.path.exists(p):
        r = last_before(p, cut)
        if r:
            prior, psrc = (r[0], r[1]), f"le_ticks/{root}_{cday:%Y-%m-%d}.csv"
    if prior is None:
        r = _xmkt_close_before(root, cday, cut)
        if r:
            prior, psrc = r, f"data/xmkt/{root}/{cday:%Y-%m-%d}.csv.gz"
    if prior is None:
        out["prior_why"] = f"no recorded trade before 17:00 ET on {cday:%a %b %d} on this PC"
        return out
    out.update({"prior": prior[1], "prior_t_ms": prior[0], "prior_src": psrc, "prior_kind": "last trade before 17:00 ET (not the official settlement)"})
    sym_then = front_by_rule(root, cday)                  # the recorder rolls by ET date: the 17:00 trade is on that day's contract
    sym_now = front_by_rule(root, dt.datetime.fromtimestamp(t / 1000, ET).date())
    if sym_then != sym_now:
        out["change_why"] = f"different contracts ({sym_then} then, {sym_now} now): not compared"
        return out
    out.update({"chg": round(px - prior[1], 6), "chg_pct": round((px - prior[1]) / prior[1] * 100, 3)})
    return out


def book_now(nd: str | None, now_s: float) -> dict:
    try:
        from engine import depthstream
        T = depthstream.TAILER
        r = T.ring[-1] if T.ring else None
        src = T.src
        if r is None and nd:
            today = dt.datetime.fromtimestamp(now_s, ET).date()
            for p, s in T.files_for(f"{today:%Y-%m-%d}"):
                if os.path.exists(p):
                    with open(p, "rb") as fh:
                        fh.seek(0, 2)
                        size = fh.tell()
                        fh.seek(max(0, size - 8192))
                        lines = fh.read(8192).split(b"\n")[1:]
                    for ln in reversed(lines):
                        x = depthstream.parse_row(ln.decode("ascii", "replace"))
                        if x:
                            r, src = (0,) + x, s
                            break
                    break
        if r is None:
            return {"ok": False, "why": "no depth snapshot today (LE_DepthRec off or not installed: python -X utf8 -m engine.wsbrain setup)"}
        _, t_ms, bp, bids, asks, fl = r
        b5, a5 = sum(s for _, s in bids[:5]), sum(s for _, s in asks[:5])
        out = {"ok": True, "t_ms": t_ms, "age_s": round(now_s - t_ms / 1000, 1), "src": src, "bid": bids[0][0] if bids else None,
               "ask": asks[0][0] if asks else None, "bid5": b5, "ask5": a5, "imb5": round((b5 - a5) / (b5 + a5), 3) if b5 + a5 else None}
        if bids and asks:
            out["spread_ticks"] = round((asks[0][0] - bids[0][0]) / 0.25, 2)
        return out
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "why": f"{e.__class__.__name__}"}


def _tail_csv(path: str) -> list:
    try:
        with open(path, "rb") as fh:
            head = fh.readline(4096).decode("utf-8", "replace").strip().split(",")
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - DAILY_TAIL))
            data = fh.read(DAILY_TAIL).decode("utf-8", "replace").splitlines()
        rows = data[1:]                                   # the header, or a cut first line
        return [dict(zip(head, r.split(","))) for r in rows if r.strip()]
    except OSError:
        return []


def vol_block() -> dict:
    out = {}
    for key, fn, col in (("vix", "VIX_1d.csv", "close"), ("vxn", "VXN_1d.csv", "close"), ("vix3m", "CBOE_vol_1d.csv", "vix3m")):
        rows = [r for r in _tail_csv(os.path.join(DATA, fn)) if (r.get(col) or "").strip()]
        if rows:
            try:
                last, prev = rows[-1], rows[-2] if len(rows) > 1 else None
                out[key] = {"date": last.get("date"), "v": float(last[col]), "prev": float(prev[col]) if prev else None, "src": f"data/{fn} (CBOE)"}
            except (ValueError, KeyError):
                pass
    rows = _tail_csv(os.path.join(DATA, "NQ_1d.csv"))
    try:
        bars = [(int(float(r["time"])), float(r["high"]), float(r["low"]), float(r["close"])) for r in rows if r.get("time")]
        if len(bars) >= 15:
            trs = []
            for i in range(1, len(bars)):
                _, h, lo, _ = bars[i]
                pc = bars[i - 1][3]
                trs.append(max(h - lo, abs(h - pc), abs(lo - pc)))
            atr = sum(trs[-14:]) / 14
            out["nq_atr14"] = {"v": round(atr, 2), "date": dt.datetime.fromtimestamp(bars[-1][0], dt.timezone.utc).strftime("%Y-%m-%d"),
                               "src": "data/NQ_1d.csv (TradingView NQ1! / the PC's bars)", "last_tr": round(trs[-1], 2)}
    except (ValueError, KeyError):
        pass
    return out


def build(now_s: float | None = None, nd: str | None = "__auto__") -> dict:
    now_s = time.time() if now_s is None else now_s
    nd = nt_dir() if nd == "__auto__" else nd
    rd = os.path.join(nd, "le_ticks") if nd else None
    inst = _instruments(rd)
    rows = []
    for r in ROOTS:
        try:
            rows.append(root_row(r, rd, inst, now_s))
        except Exception as e:  # noqa: BLE001
            rows.append({"root": r, "name": NAMES.get(r, r), "recorded": False, "why": f"read error {e.__class__.__name__}"})
    rec = {"ticks_flag": bool(rd and os.path.exists(os.path.join(rd, "enabled.txt"))), "instruments": inst}
    try:
        from engine import depthstream
        rec["depth"] = depthstream.TAILER.recorder_line() if nd else {}
    except Exception:  # noqa: BLE001
        rec["depth"] = {}
    return {"ok": True, "v": 1, "server_ms": int(now_s * 1000), "roots": rows, "book": book_now(nd, now_s), "vol": vol_block(),
            "recorders": rec, "note": "private link only: real-time CME data for the owner's own phone"}


def snapshot() -> dict:
    """The cached answer (3 s). Never raises; a second ask while one builds gets the last answer."""
    try:
        now = time.time()
        if _CACHE["v"] is not None and now - _CACHE["t"] < CACHE_S:
            return _CACHE["v"]
        if not _LOCK.acquire(blocking=False):
            return _CACHE["v"] or {"ok": False, "why": "busy"}
        try:
            v = build(now)
            _CACHE.update(t=now, v=v)
            return v
        finally:
            _LOCK.release()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:120]}"}


try:
    from fastapi import APIRouter
    from fastapi.responses import JSONResponse

    router = APIRouter()

    @router.get("/api/next/markets/snapshot")
    def markets_snapshot():
        if not enabled():
            return JSONResponse({"ok": False, "enabled": False, "why": "the markets snapshot is off (LE_MARKETSNAP=0 or data/marketsnap.json)"},
                                headers={"Cache-Control": "no-store"})
        return JSONResponse(snapshot(), headers={"Cache-Control": "no-store"})
except Exception:  # noqa: BLE001
    router = None


if __name__ == "__main__":
    print(json.dumps(build(), indent=1, default=str))
