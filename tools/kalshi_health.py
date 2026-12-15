"""KALSHI HEALTH: gap detection + incident log for the K8 cloud PAPER ledger (night-1215-kalshi 2026-12-15).

The cloud runner (tools/kalshi_cloud.py) writes one row per leg per window. Nothing so far noticed a window that never got a
row (the scheduled session did not start, crashed, or started late), a bet that never settled, or a 'no data' answer. This tool
compares the ledger with the calendar the runner should have followed (engine/kalshi_clock.windows: weekdays, the PC's holiday
skips) and keeps an append-only incident log:

  missed     a window that closed with NO row for a leg              (high: the paper record has a hole)
  late       a 'skip' row saying the runner started after the slot   (medium: same hole, but the runner knew)
  nodata     a 'nodata' row (Kalshi / the network did not answer)    (medium)
  unsettled  a bet still open more than 1 h after its window opened  (medium; becomes high when the result is 'unknown')

Each incident has a stable id, first_seen / last_seen, and status open -> resolved (e.g. the next run settled the bet, or a
missing row appeared because two sessions merged). A missed window also gets a public estimate of what it would have done
(--estimate: the market's result + the public trade tape at open + 20-45 s), so the owner can see what the hole cost.

  python -X utf8 tools/kalshi_health.py               plain report (exit 0 = no open high incident, 1 = at least one)
  python -X utf8 tools/kalshi_health.py --write       also update research/kalshi_cloud/incidents.json
  python -X utf8 tools/kalshi_health.py --estimate    with --write: add the public estimate to new 'missed' incidents (GETs)
  python -X utf8 tools/kalshi_health.py --json        the report as JSON

Public GETs only (no key, never an order). Tests: python -X utf8 -m tests.test_kalshi_health
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import kalshi_clock as C   # noqa: E402
from engine import kalshi_live as KL   # noqa: E402

LEDGER = os.path.join(ROOT, "research", "kalshi_cloud", "ledger.json")
INCIDENTS = os.path.join(ROOT, "research", "kalshi_cloud", "incidents.json")
STATE_DIR = os.path.join(ROOT, "research", "kalshi_cloud")
GRACE_S = 15 * 60            # a window is 'due' 15 min after it opened (the runner writes its row by open + 45 s)
UNSETTLED_S = 3600           # a bet still open 1 h after its window opened
SEV = {"missed": "high", "late": "medium", "nodata": "medium", "unsettled": "medium"}
WORDS = {
    "missed": "no row at all: the cloud run for this window did not happen (session not started, crashed, or no push)",
    "late": "the runner started after the 10-45 s entry slot, so no paper bet",
    "nodata": "Kalshi or the network did not answer at entry time, so no paper bet",
    "unsettled": "the bet has no result yet",
}


def load_rows(path=LEDGER) -> list:
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return []
    return [r for r in (d.get("rows") or []) if isinstance(r, dict) and r.get("key")]


def first_day(rows) -> dt.date | None:
    days = sorted(str(r.get("day")) for r in rows if r.get("day"))
    return dt.date.fromisoformat(days[0]) if days else None


def expected(start: dt.date, now: float, cfg) -> list:
    """[(key, day, leg, open epoch)] of every leg window the cloud runner should have recorded from `start` up to `now`."""
    out = []
    end = KL.et_dt(now).date()
    d = start
    while d <= end:
        for t, ids in C.windows(d, cfg):
            if t + GRACE_S <= now:
                out.extend((f"{d.isoformat()}:{lid}", d.isoformat(), lid, t) for lid in ids)
        d += dt.timedelta(days=1)
    return out


def scan(rows, now, cfg, start=None) -> list:
    """The incidents the ledger shows right now: [{id, kind, sev, key, day, leg, words}]."""
    have = {r["key"]: r for r in rows if r.get("kind") in ("bet", "skip", "nodata")}
    res = {r.get("of"): r for r in rows if r.get("kind") == "result"}
    start = start or first_day(rows)
    found = []
    if start is not None:
        first_t = min((float(r.get("open_t") or 0) for r in have.values() if r.get("open_t")), default=0.0)
        for key, day, lid, t in expected(start, now, cfg):
            if key not in have and t >= first_t:          # nothing before the very first row the runner ever wrote
                found.append({"id": f"missed:{key}", "kind": "missed", "key": key, "day": day, "leg": lid, "open_t": t})
    for key, r in have.items():
        if r.get("kind") == "skip" and str(r.get("why") or "").startswith("missed"):
            found.append({"id": f"late:{key}", "kind": "late", "key": key, "day": r.get("day"), "leg": r.get("leg"),
                          "open_t": r.get("open_t")})
        elif r.get("kind") == "nodata":
            found.append({"id": f"nodata:{key}", "kind": "nodata", "key": key, "day": r.get("day"), "leg": r.get("leg"),
                          "open_t": r.get("open_t"), "why": r.get("why")})
        elif r.get("kind") == "bet":
            g = res.get(key)
            if g is None and now - float(r.get("open_t") or 0) > UNSETTLED_S:
                found.append({"id": f"unsettled:{key}", "kind": "unsettled", "key": key, "day": r.get("day"), "leg": r.get("leg"),
                              "open_t": r.get("open_t")})
            elif g is not None and g.get("result") == "unknown":
                found.append({"id": f"unsettled:{key}", "kind": "unsettled", "key": key, "day": r.get("day"), "leg": r.get("leg"),
                              "open_t": r.get("open_t"), "sev": "high", "why": g.get("why") or "no result from Kalshi"})
    for x in found:
        x.setdefault("sev", SEV[x["kind"]])
        name = C.LEG.get(x.get("leg"), {}).get("name", x.get("leg"))
        x["words"] = f"{x.get('day')} {name}: " + (x.get("why") or WORDS[x["kind"]])
    return sorted(found, key=lambda x: (str(x.get("day")), float(x.get("open_t") or 0), x["id"]))


def load_log(path=INCIDENTS) -> list:
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return []
    return [x for x in (d.get("incidents") or []) if isinstance(x, dict) and x.get("id")]


def update(log, found, now) -> tuple:
    """Merge today's scan into the log: new ids appended (open), seen ids refreshed, open ids no longer seen -> resolved.
    A resolved id seen again re-opens (reopened += 1). Returns (log, new ids, resolved ids). Never drops a row."""
    by = {x["id"]: dict(x) for x in log}
    seen, new, gone = set(), [], []
    for f in found:
        seen.add(f["id"])
        x = by.get(f["id"])
        if x is None:
            by[f["id"]] = dict(f, status="open", first_seen=round(now, 1), last_seen=round(now, 1))
            new.append(f["id"])
        else:
            if x.get("status") == "resolved":
                x["reopened"] = int(x.get("reopened") or 0) + 1
                x.pop("resolved_t", None)
            x.update({k: v for k, v in f.items() if k not in ("est",)}, status="open", last_seen=round(now, 1))
    for i, x in by.items():
        if i not in seen and x.get("status") == "open":
            x.update(status="resolved", resolved_t=round(now, 1))
            gone.append(i)
    out = sorted(by.values(), key=lambda x: (str(x.get("day")), float(x.get("open_t") or 0), x["id"]))
    return out, new, gone


def merge_logs(a, b) -> list:
    """Union of two incident logs by id: the earliest first_seen wins, an open copy beats a resolved one only if it is newer."""
    by = {}
    for x in list(a) + list(b):
        y = by.get(x["id"])
        if y is None:
            by[x["id"]] = dict(x)
            continue
        first = min(float(y.get("first_seen") or 9e18), float(x.get("first_seen") or 9e18))
        keep = x if float(x.get("last_seen") or 0) > float(y.get("last_seen") or 0) else y
        by[x["id"]] = dict(keep, first_seen=first)
    return sorted(by.values(), key=lambda x: (str(x.get("day")), float(x.get("open_t") or 0), x["id"]))


def save_log(log, now, path=INCIDENTS):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    op = [x for x in log if x.get("status") == "open"]
    head = {"v": 1, "about": "K8 cloud PAPER health: incidents found by tools/kalshi_health.py (missed windows, late starts, no data, "
                             "unsettled bets). Append-only; status open -> resolved.",
            "updated": KL.iso(now), "updated_et": KL.et_text(now),
            "open": {"high": sum(1 for x in op if x.get("sev") == "high"), "medium": sum(1 for x in op if x.get("sev") == "medium")},
            "total": len(log)}
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(head)[:-1] + ', "incidents": [\n' + ",\n".join(json.dumps(x, separators=(",", ":")) for x in log) + "\n]}\n")
    os.replace(tmp, path)


# ============================================================================================ what a missed window would have done
def estimate(inc, cfg, get) -> dict | None:
    """Public estimate for a 'missed' incident: the market's result and the taker trades of our side between open + 20 s and
    + 45 s (the runner's slot). get(path) -> JSON (raises on failure). None = cannot tell."""
    lid = inc.get("leg")
    if lid not in C.LEG or not inc.get("open_t"):
        return None
    leg, o = C.LEG[lid], float(inc["open_t"])
    tk = C.ticker(leg["series"], o)
    m = KL.norm_market(get(f"/markets/{tk}"))
    j = get(f"/markets/trades?ticker={tk}&min_ts={int(o + cfg['entry_delay_s'])}&max_ts={int(o + C.SLOT[1])}&limit=200")
    px = []
    for t in (j or {}).get("trades") or []:
        if t.get("taker_side") != leg["side"]:
            continue
        try:
            y = float(t.get("yes_price_dollars"))
            c = float(t.get("count_fp") or t.get("count") or 0)
        except (TypeError, ValueError):
            continue
        p = y if leg["side"] == "yes" else 1 - y
        if 0 < p <= cfg.get("price_cap", 0.70) + 1e-9 and c > 0:
            px.append((p, c))
    out = {"ticker": tk, "market_result": m.get("result")}
    if px:
        price = round(sum(p * c for p, c in px) / sum(c for _, c in px), 4)
        n = max(1, int(math.floor(cfg["stake_usd"] / price + 1e-9)))
        fee = C.fee(price, n)
        out.update(price=price, n=n, fee=fee)
        if m.get("result") in ("yes", "no"):
            won = m["result"] == leg["side"]
            out.update(would=("won" if won else "lost"), pnl=round((n if won else 0) - n * price - fee, 2))
    else:
        out["would"] = "no fill under the cap in the public tape"
    return out


def report(found, log, now) -> list:
    op = [x for x in log if x.get("status") == "open"] if log else found
    hi = [x for x in op if x.get("sev") == "high"]
    lines = [f"Kalshi K8 cloud paper health ({KL.et_text(now)})",
             f"  open incidents: {len(hi)} high, {len(op) - len(hi)} medium; logged so far: {len(log) if log else len(found)}"]
    for x in op:
        e = x.get("est") or {}
        tail = ""
        if e.get("would") in ("won", "lost"):
            tail = f" (public tape: would have {e['would']} {KL.money(e.get('pnl'), True)})"
        lines.append(f"  [{x.get('sev')}] {x.get('words')}{tail}")
    if not op:
        lines.append("  every window since the first cloud run has a row, every bet is settled: no gaps")
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="K8 cloud paper: gap detection + incident log (public data only)")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    now = time.time()
    cfg = C.load_config(state_dir=STATE_DIR)[0]
    rows = load_rows()
    found = scan(rows, now, cfg)
    log = load_log()
    if a.write:
        log, new, gone = update(log, found, now)
        if a.estimate:
            from tools import kalshi_cloud as K
            for x in log:
                if x["id"] in new and x["kind"] == "missed":
                    try:
                        x["est"] = estimate(x, cfg, lambda p: K.http_get(p))
                    except Exception as e:  # noqa: BLE001
                        x["est"] = {"error": e.__class__.__name__}
        save_log(log, now)
    if a.json:
        print(json.dumps({"found": found, "open": [x for x in log if x.get("status") == "open"]}, indent=1))
    else:
        for line in report(found, log if a.write else [], now):
            print(line)
    return 1 if any(x.get("sev") == "high" for x in found) else 0


if __name__ == "__main__":
    sys.exit(main())
