"""Latency waterfall of the PC bot's poll, per 5-minute open (chronos / night-1215-loopspeed). Read-only diagnostics: no
decision, order or setting changes.

Every poll appends one row to logs/chronos/poll_timing.jsonl (the real bot; a harness only with cfg "waterfall_path"):
  {"t": poll start (unix s, the bot's clock), "tb": the newest 5m open the bars show (its bar completed at tb),
   "open": true on the first poll that saw that open, "mtime_5m" / "mtime_1m": the NinjaTrader bar files' mtime (unix s,
   None off the PC), then seconds after the poll's start: "read" (bars read + merged), "read_1m", "calc_start" /
   "calc_end" (LIT's run), "routed" (LIT decided and routed), "atlas" (account B done), "end" (the whole poll),
   "atlas_open": ATLAS's probe of this open in seconds AFTER THE OPEN {age_s (poll start), probe_s, calc_start_s,
   calc_end_s, send_s (order prepared), sub_s (handed to the adapter)}; the broker's ack / fill come from hermes}
The file rolls to .1 past MAX_BYTES. summary() = p50 / p95 over the last open polls (health["waterfall"], the le-live
post's health.poll.waterfall).
"""
from __future__ import annotations

import collections
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "logs", "chronos", "poll_timing.jsonl")
MAX_BYTES = 20 * 1024 * 1024
KEEP = 200                     # open polls kept in memory for the p50 / p95


def _path(bot):
    cfg = getattr(bot, "cfg", None) or {}
    if cfg.get("waterfall_path"):
        return cfg["waterfall_path"]
    from . import live
    return PATH if getattr(bot, "state_path", None) == live.STATE_PATH else None


def _mtime(bot, minutes):
    try:
        feed = getattr(bot, "_nt_feed", None)
        p = feed.file_for((bot.cfg or {}).get("sym", "NQ"), minutes) if feed is not None else None
        return round(os.stat(p).st_mtime, 3) if p else None
    except Exception:
        return None


def row(bot, now, lap, df5) -> dict:
    at = dict(getattr(lap, "at", None) or {})
    try:
        tb = int(df5["time"].max()) + 300 if df5 is not None and len(df5) else None
    except Exception:
        tb = None
    last = getattr(bot, "_wf_last_tb", None)
    r = {"t": round(float(getattr(lap, "c0", None) or now), 3), "tb": tb, "open": bool(tb and tb != last and now - tb < 300),
         "mtime_5m": _mtime(bot, 5), "mtime_1m": _mtime(bot, 1),
         "read": at.get("bars"), "read_1m": at.get("bars_1m"), "calc_start": at.get("bars_1m", at.get("bars")),
         "calc_end": at.get("lit_run"), "routed": at.get("route"), "atlas": at.get("atlas"),
         "end": round(float(bot.clock()) - float(lap.c0), 3) if getattr(lap, "c0", None) is not None else None}
    lp = getattr(getattr(bot, "acct_b", None), "last_probe", None)
    if tb and isinstance(lp, dict) and lp.get("tb") == tb:
        r["atlas_open"] = {k: lp[k] for k in ("age_s", "probe_s", "calc_start_s", "calc_end_s", "send_s", "sub_s") if k in lp}
    if tb:
        bot._wf_last_tb = tb
    return r


def _pct(xs, q):
    xs = sorted(x for x in xs if isinstance(x, (int, float)))
    if not xs:
        return None
    return round(xs[min(len(xs) - 1, max(0, int(round(q * (len(xs) - 1)))))], 3)


def summary(rows) -> dict:
    """p50 / p95 (seconds) over open polls: read, LIT calc, routed, ATLAS probe / model / prepared / submitted, poll end."""
    rows = [r for r in rows if r.get("open")]
    ser = {
        "file_lag": [r["mtime_5m"] - r["tb"] for r in rows if r.get("mtime_5m") and r.get("tb")],   # bar done -> file written
        "poll_lag": [r["t"] - r["tb"] for r in rows if r.get("tb")],                                  # bar done -> poll start
        "read": [r.get("read") for r in rows],
        "lit_calc": [r["calc_end"] - r["calc_start"] for r in rows if r.get("calc_end") is not None and r.get("calc_start") is not None],
        "routed": [r.get("routed") for r in rows],
        "atlas_probe": [(r.get("atlas_open") or {}).get("probe_s") for r in rows],
        "atlas_calc": [(r["atlas_open"]["calc_end_s"] - r["atlas_open"]["calc_start_s"]) for r in rows
                       if "calc_end_s" in (r.get("atlas_open") or {}) and "calc_start_s" in r["atlas_open"]],
        "atlas_sent": [(r.get("atlas_open") or {}).get("sub_s") for r in rows],
        "end": [r.get("end") for r in rows],
    }
    return {"n": len(rows), **{k: {"p50": _pct(v, 0.5), "p95": _pct(v, 0.95)} for k, v in ser.items()
                               if any(isinstance(x, (int, float)) for x in v)}}


def record(bot, now, lap, df5) -> dict | None:
    """One row per poll: appended to the JSONL (real bot / cfg path), kept in memory, summary into health["waterfall"]."""
    r = row(bot, now, lap, df5)
    mem = getattr(bot, "_wf_rows", None)
    if mem is None:
        mem = bot._wf_rows = collections.deque(maxlen=KEEP)
    if r.get("open"):
        mem.append(r)
        bot.health["waterfall"] = summary(mem)
    p = _path(bot)
    if p:
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            if os.path.exists(p) and os.path.getsize(p) > MAX_BYTES:
                from .fsutil import replace as _fs_replace   # botland 12-15: OneDrive-safe; no sleeps inside the poll
                _fs_replace(p, p + ".1", sleep=lambda _s: None)
            with open(p, "a", encoding="utf-8") as f:
                f.write(json.dumps(r, separators=(",", ":")) + "\n")
        except Exception:
            pass
    return r


def load(path=PATH) -> list:
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for ln in f:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


if __name__ == "__main__":
    import sys
    rows = load(sys.argv[1] if len(sys.argv) > 1 else PATH)
    print(json.dumps(summary(rows), indent=1))
