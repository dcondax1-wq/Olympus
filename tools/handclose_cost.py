"""HAND-CLOSE COST (night-handcost 2026-12-04). The owner closes trades by hand; this shows, in $, what the bot's own stop / target would
have made instead. Read only: it never trades, arms or routes; it reads the PC's "at" trade rows and the NQ 1-minute bars.

Input  the "at" block (engine/feed_trades.compact): a[] per account, tr = [t_in, t_out, side(1/-1), qty, entry, stop, target, exit_kind,
       usd, r]. exit_kind "HAND CLOSE" = closed by hand; "STOP (MOVED..." = a stop moved by hand (counted with --moved, default on).
Walk   bars after the close (hand close: from the next whole minute; moved stop: from the entry) until the original stop or target is
       touched (both in one bar = stop first, the cautious call), else flat at 15:55 ET (the bot's flat rule). Same qty, $2 / point / MNQ,
       minus the same commission (engine/costs.COMM_RT $1.90 per micro round turn).
       No bar yet and the day not over = "open: marked at last price" (kept apart from the settled totals).
cost = what the bot's exit would have made - what you banked (+ = the hand close cost you; - = it saved you).
Output data/handclose.json (the PC's copy) and, with --site, tools/web_public/business/handclose.json. No account ids, no last 4 digits:
accounts are named by owner name only; an account with no name is "Account A/B/..". BLITZ never appears.
    python -X utf8 tools/handclose_cost.py [--feed FILE] [--bars FILE] [--last-px X] [--now EPOCH] [--site]
Tests: python -X utf8 -m tests.test_handclose_cost
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ET = ZoneInfo("America/New_York")
PV = 2.0                  # $ per point per MNQ
COMM_RT = 1.90            # $ per micro round turn (engine/costs.COMM_RT)
FLAT_HM = (15, 55)        # the bot's flat time, ET
MAX_ROWS = 300            # trades kept in the store
LIST_ROWS = 40            # trades shown on the page
STORE = os.path.join(ROOT, "data", "handclose.json")
SITE = os.path.join(ROOT, "tools", "web_public", "business", "handclose.json")
BARS = os.path.join(ROOT, "data", "NQ_1m.csv")
NAMES = {"mffu50k_eval": "Zlarior 50K", "b25k_2": "Zlarior 25K #2", "atlas": "ATLAS 25K", "rapid": "Rapid EOD",
         "rapid2": "Rapid EOD 2", "rapid3": "Rapid EOD 3"}


def _f(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float("inf") else None


def load_bars(path: str = BARS) -> list:
    """[(t, high, low, close)] of the 1-minute file, oldest first. [] when missing. Only the last ~40 days are kept (small)."""
    out = []
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                t, h, lo, c = _f(r.get("time")), _f(r.get("high")), _f(r.get("low")), _f(r.get("close"))
                if None not in (t, h, lo, c):
                    out.append((int(t), h, lo, c))
    except OSError:
        return []
    out.sort()
    return out[-60000:]


def flat_time(t_out: float) -> int:
    """Epoch of the next 15:55 ET strictly after t_out."""
    d = datetime.fromtimestamp(t_out, ET)
    f = d.replace(hour=FLAT_HM[0], minute=FLAT_HM[1], second=0, microsecond=0)
    if f <= d:
        f += timedelta(days=1)
    return int(f.timestamp())


def counterfactual(row: list, kind: str, bars: list, now: float, last_px: float | None = None) -> dict:
    """row = an "at" tr row. -> {"out": target|stop|eod|open|nodata, "cf": $ or None, "px": exit price or None}."""
    t_in, t_out, d, q = int(row[0]), int(row[1]), (1 if int(row[2]) >= 0 else -1), max(1, int(row[3] or 1))
    entry, stop, tgt = _f(row[4]), _f(row[5]), _f(row[6])
    if entry is None or (stop is None and tgt is None):
        return {"out": "nodata", "cf": None, "px": None}
    start = t_out if kind == "hand" else t_in
    start = (int(start) // 60 + 1) * 60            # the bar the close happened in is skipped: its order of events is unknown
    fl = flat_time(t_out)
    last = None

    def money(px):
        return round((px - entry) * d * q * PV - COMM_RT * q, 2)

    for t, h, lo, c in bars:
        if t < start:
            continue
        if t >= fl:
            break
        last = c
        hit_s = stop is not None and ((lo <= stop) if d == 1 else (h >= stop))
        hit_t = tgt is not None and ((h >= tgt) if d == 1 else (lo <= tgt))
        if hit_s:                                   # both in one bar = stop first
            return {"out": "stop", "cf": money(stop), "px": stop}
        if hit_t:
            return {"out": "target", "cf": money(tgt), "px": tgt}
    if bars and bars[-1][0] >= fl and last is not None:
        return {"out": "eod", "cf": money(last), "px": last}   # flat at the 15:55 bar's open ~ the last close before it
    if now >= fl and last is not None:
        return {"out": "eod", "cf": money(last), "px": last}
    mark = last if last is not None else last_px
    if mark is None:
        return {"out": "nodata", "cf": None, "px": None}
    return {"out": "open", "cf": money(mark), "px": mark}


def _labels(at: dict) -> dict:
    out, n = {}, 0
    for a in (at or {}).get("a") or []:
        i = str((a or {}).get("id") or "")
        if i in out:
            continue
        if i in NAMES:
            out[i] = NAMES[i]
        else:
            out[i] = "Account " + chr(65 + n % 26)
            n += 1
    return out


def build_rows(at: dict, bars: list, now: float, last_px=None, moved: bool = True) -> list:
    rows, lab = [], _labels(at)
    for a in (at or {}).get("a") or []:
        i = str((a or {}).get("id") or "")
        if "blitz" in i.lower() or not i:
            continue
        for tr in a.get("tr") or []:
            if not isinstance(tr, list) or len(tr) < 9 or tr[1] is None:
                continue
            k = str(tr[7] or "").upper()
            kind = "hand" if k.startswith("HAND CLOSE") else "moved" if (moved and k.startswith("STOP (MOVED")) else None
            if kind is None or _f(tr[8]) is None:
                continue
            cf = counterfactual(tr, kind, bars, now, last_px)
            banked = round(float(tr[8]), 2)
            rows.append({"t_in": int(tr[0]), "t_out": int(tr[1]), "acct": lab[i], "side": "long" if int(tr[2]) >= 0 else "short",
                         "qty": int(tr[3] or 1), "kind": kind, "banked": banked, "cf": cf["cf"], "px": cf["px"], "out": cf["out"],
                         "diff": None if cf["cf"] is None else round(cf["cf"] - banked, 2)})
    return rows


def merge(old: list, new: list) -> list:
    """The store: a trade seen before keeps its settled answer; an open / no-data one is replaced by the new read."""
    d = {(r["acct"], r["t_in"], r["t_out"]): r for r in old if isinstance(r, dict) and "acct" in r}
    for r in new:
        k = (r["acct"], r["t_in"], r["t_out"])
        if k not in d or d[k].get("out") in ("open", "nodata"):
            d[k] = r
    return sorted(d.values(), key=lambda r: r["t_out"])[-MAX_ROWS:]


def _sum(rows: list) -> dict:
    done = [r for r in rows if r["out"] in ("target", "stop", "eod") and r["diff"] is not None]
    opn = [r for r in rows if r["out"] == "open" and r["diff"] is not None]
    better = [r for r in done if r["diff"] < 0]
    return {"n": len(done), "cost": round(sum(r["diff"] for r in done), 2),
            "cost_gross": round(sum(r["diff"] for r in done if r["diff"] > 0), 2),
            "saved": round(-sum(r["diff"] for r in better), 2), "saved_n": len(better),
            "bot_lost_n": sum(1 for r in done if r["cf"] < 0),
            "open_n": len(opn), "open_cost": round(sum(r["diff"] for r in opn), 2)}


def totals(rows: list, now: float) -> dict:
    day0 = datetime.fromtimestamp(now, ET).replace(hour=0, minute=0, second=0, microsecond=0)
    cut = {"today": int(day0.timestamp()), "d7": int(now - 7 * 86400), "d30": int(now - 30 * 86400),
           "month": int(day0.replace(day=1).timestamp()), "all": 0}       # month: the ET calendar month (night-holdclose: the cockpit's line)
    return {k: _sum([r for r in rows if r["t_out"] >= c]) for k, c in cut.items()}


def money(x: float) -> str:
    return ("-" if x < 0 else "") + "$" + format(abs(round(x)), ",")


def summary(tt: dict) -> str:
    a, tdy = tt["all"], tt["today"]
    if not a["n"] and not a["open_n"]:
        return "No hand closes yet, nothing to compare."
    parts = []
    if tdy["n"] or tdy["open_n"]:
        c = tdy["cost"] + tdy["open_cost"]
        parts.append("Today your hand closes %s %s vs the bot's own stop/target%s." % (
            "cost you" if c >= 0 else "saved you", money(abs(c)), " (still open: marked at last price)" if tdy["open_n"] else ""))
    if a["n"]:
        parts.append("All settled hand closes: the bot would have made %s %s%s; you beat it on %d of %d (%s)." % (
            money(abs(a["cost"])), "more" if a["cost"] >= 0 else "less", "", a["saved_n"], a["n"], money(a["saved"]) + " saved"))
    return " ".join(parts)


def build(at: dict | None, bars: list, now: float, old: list | None = None, last_px=None, moved: bool = True) -> dict:
    rows = merge(old or [], build_rows(at or {}, bars, now, last_px, moved))
    tt = totals(rows, now)
    return {"v": 1, "t": int(now), "summary": summary(tt), "totals": tt, "trades": rows[-LIST_ROWS:][::-1],
            "note": "cost = what the bot's stop/target would have made minus what you banked; same qty, $2/pt/MNQ, same commission."}


def _read(p, dflt):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return dflt


def _write(p, doc):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, p)


def _store_rows(p) -> list:
    return _read(p, {}).get("all_rows") or []


def run(at, now=None, store: str = STORE, site: str | None = None, bars_path: str = BARS, last_px=None) -> dict:
    now = time.time() if now is None else float(now)
    old = _store_rows(store)
    bars = load_bars(bars_path)
    doc = build(at, bars, now, old, last_px)
    rows = merge(old, build_rows(at or {}, bars, now, last_px))
    _write(store, {**doc, "all_rows": rows})
    if site:
        _write(site, doc)
    return doc


def tick(now=None, root: str = ROOT) -> dict:
    """pc_report.after_run hook: at most every 5 min, from the bot's own live.json. Writes data/handclose.json. Never raises."""
    try:
        now = time.time() if now is None else float(now)
        p = os.path.join(root, "data", "handclose.json")
        if now - (_f(_read(p, {}).get("t")) or 0) < 300:
            return {"skipped": True}
        from engine import feed_trades
        from tools import pc_report
        at = feed_trades.compact(pc_report.local_live())
        return {"n": len(run(at, now, store=p)["trades"])}
    except Exception as e:  # noqa: BLE001
        return {"error": e.__class__.__name__}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="hand-close cost (read only)")
    ap.add_argument("--feed", help="a saved PC post / live.json / the at block (default: the running bot's live.json)")
    ap.add_argument("--bars", default=BARS)
    ap.add_argument("--last-px", type=float)
    ap.add_argument("--now", type=float)
    ap.add_argument("--site", action="store_true", help="also write tools/web_public/business/handclose.json")
    a = ap.parse_args(argv)
    if a.feed:
        d = _read(a.feed, {})
        at = d.get("at") if isinstance(d.get("at"), dict) else d
    else:
        from engine import feed_trades
        from tools import pc_report
        at = feed_trades.compact(pc_report.local_live())
    doc = run(at, a.now, site=SITE if a.site else None, bars_path=a.bars, last_px=a.last_px)
    print(doc["summary"])
    for r in doc["trades"]:
        print("%-16s %-5s x%d  banked %8s  bot %8s  diff %8s  %s" % (r["acct"], r["side"], r["qty"], money(r["banked"]),
              "n/a" if r["cf"] is None else money(r["cf"]), "n/a" if r["diff"] is None else money(r["diff"]), r["out"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
