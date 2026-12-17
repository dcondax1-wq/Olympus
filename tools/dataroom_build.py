"""Data room source: the newest NQ / ES futures sessions from data/ -> tools/web_public/nq/dataroom.json.

    python tools/dataroom_build.py            # writes the file, prints one line
    python tools/dataroom_build.py --check    # exit 1 when the file is older than the bars

The Data room (renaissance/dataroom.html, the NQ bot's full-screen live scenes) draws REAL numbers only: these bars, the PC's live
report (ren-live.js) and the site's own JSON files. Futures data only (TradingView CME NQ1! / ES1! exports + NinjaTrader bars in
data/), never Yahoo / CFD. A CME session = 18:00 ET (day before) -> 17:00 ET; RTH 09:30-16:00 ET; initial balance 09:30-10:30.

Blocks (compact column arrays, prices in points, volume in contracts):
  nq1       the newest 24 h of 1-minute NQ bars          {t0, dt: 60, t, o, h, l, c, v}
  nq5, es5  the newest 3 sessions of 5-minute NQ / ES bars (same timestamps for both, ES only where it has the bar)
  sessions  the last 20 sessions: OHLC, RTH OHLC, IB high/low, overnight high/low, POC / VAH / VAL (70% value area, 5-pt bins)
  vp        volume at price over the last 5 sessions (5-pt bins)
  levels    today's reference levels from the newest complete session (prior day high/low/close, overnight high/low, POC, VAH, VAL)
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover
    ET = timezone(timedelta(hours=-5))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NQ1 = os.path.join(ROOT, "data", "NQ_1m.csv")
NQ5 = os.path.join(ROOT, "data", "NQ_5m.csv")
ES5 = os.path.join(ROOT, "data", "ES_5m.csv")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "dataroom.json")
BIN = 5.0


def tail_rows(path: str, n: int) -> list[list[float]]:
    """The last n data rows of a time,open,high,low,close,volume csv (reads from the end; the files are 5-18 MB)."""
    if not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        block, data = 1 << 16, b""
        while size > 0 and data.count(b"\n") <= n + 1:
            step = min(block, size)
            size -= step
            f.seek(size)
            data = f.read(step) + data
    rows = []
    for line in data.decode("utf-8", "replace").splitlines()[-(n + 1):]:
        p = line.strip().split(",")
        if len(p) < 6 or not p[0][:1].isdigit():
            continue
        try:
            rows.append([int(float(p[0])), float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5])])
        except ValueError:
            continue
    rows.sort(key=lambda r: r[0])
    out, seen = [], set()
    for r in rows:
        if r[0] not in seen:
            seen.add(r[0])
            out.append(r)
    return out[-n:]


def et(t: int) -> datetime:
    return datetime.fromtimestamp(t, ET)


def session_of(t: int) -> str:
    """CME trading date of a bar: bars from 18:00 ET belong to the next day's session."""
    d = et(t)
    if d.hour >= 18:
        d = d + timedelta(days=1)
    return d.strftime("%Y-%m-%d")


def hm(t: int) -> int:
    d = et(t)
    return d.hour * 60 + d.minute


def cols(rows: list[list[float]], dt: int) -> dict:
    r2 = lambda x: round(x, 2)
    return {"t0": rows[0][0] if rows else None, "dt": dt, "t": [r[0] for r in rows], "o": [r2(r[1]) for r in rows],
            "h": [r2(r[2]) for r in rows], "l": [r2(r[3]) for r in rows], "c": [r2(r[4]) for r in rows], "v": [int(r[5]) for r in rows]}


def profile(rows: list[list[float]]) -> tuple[float, list[float]]:
    """Volume at price in BIN-point bins: each bar's volume spread evenly over the bins its range touches."""
    if not rows:
        return 0.0, []
    lo = min(r[3] for r in rows)
    hi = max(r[2] for r in rows)
    b0 = (lo // BIN) * BIN
    n = int((hi - b0) // BIN) + 1
    vol = [0.0] * n
    for _t, _o, h, l, _c, v in rows:
        i0, i1 = int((l - b0) // BIN), int((h - b0) // BIN)
        share = v / (i1 - i0 + 1)
        for i in range(i0, i1 + 1):
            vol[i] += share
    return b0, vol


def value_area(b0: float, vol: list[float], frac: float = 0.70) -> tuple[float, float, float]:
    """POC, VAH, VAL: grow from the POC bin toward the bigger neighbour until 70% of the volume is inside."""
    if not vol:
        return 0.0, 0.0, 0.0
    poc = max(range(len(vol)), key=lambda i: vol[i])
    total, inside, lo, hi = sum(vol), vol[poc], poc, poc
    while inside < frac * total and (lo > 0 or hi < len(vol) - 1):
        up = vol[hi + 1] if hi < len(vol) - 1 else -1
        dn = vol[lo - 1] if lo > 0 else -1
        if up >= dn:
            hi += 1
            inside += up
        else:
            lo -= 1
            inside += dn
    mid = lambda i: round(b0 + i * BIN + BIN / 2, 2)
    return mid(poc), round(b0 + (hi + 1) * BIN, 2), round(b0 + lo * BIN, 2)


def sessions_of(rows5: list[list[float]]) -> list[dict]:
    by: dict[str, list[list[float]]] = {}
    for r in rows5:
        if et(r[0]).weekday() == 5:          # Saturday bars do not exist on CME; skip stray rows
            continue
        by.setdefault(session_of(r[0]), []).append(r)
    out = []
    for day in sorted(by):
        b = by[day]
        rth = [r for r in b if 570 <= hm(r[0]) < 960]
        ib = [r for r in rth if hm(r[0]) < 630]
        on = [r for r in b if not (570 <= hm(r[0]) < 1020)]
        b0, vol = profile(rth or b)
        poc, vah, val = value_area(b0, vol)
        s = {"d": day, "o": b[0][1], "h": max(r[2] for r in b), "l": min(r[3] for r in b), "c": b[-1][4], "v": int(sum(r[5] for r in b)),
             "n": len(b), "poc": poc, "vah": vah, "val": val}
        if rth:
            s.update({"rth_o": rth[0][1], "rth_h": max(r[2] for r in rth), "rth_l": min(r[3] for r in rth), "rth_c": rth[-1][4],
                      "rth_v": int(sum(r[5] for r in rth))})
        if ib:
            s.update({"ib_h": max(r[2] for r in ib), "ib_l": min(r[3] for r in ib)})
        if on:
            s.update({"on_h": max(r[2] for r in on), "on_l": min(r[3] for r in on)})
        out.append(s)
    return out


def build() -> dict:
    n1 = tail_rows(NQ1, 1440)
    n5 = tail_rows(NQ5, 288 * 24)
    e5 = tail_rows(ES5, 288 * 4)
    if not n5:
        raise SystemExit("dataroom_build: no NQ 5-minute bars in data/")
    sess = sessions_of(n5)
    complete = [s for s in sess if s.get("rth_c") is not None and s["n"] >= 200]
    last3 = {s["d"] for s in sess[-3:]}
    nq5 = [r for r in n5 if session_of(r[0]) in last3]
    es_by = {r[0]: r for r in e5}
    es5 = [es_by[r[0]] for r in nq5 if r[0] in es_by]
    vp_days = {s["d"] for s in sess[-5:]}
    b0, vol = profile([r for r in n5 if session_of(r[0]) in vp_days])
    ref = complete[-1] if complete else sess[-1]
    levels = [
        {"k": "pdh", "label": "Prior day high", "px": ref["h"], "side": "buy"},
        {"k": "pdl", "label": "Prior day low", "px": ref["l"], "side": "sell"},
        {"k": "pdc", "label": "Prior day close", "px": ref["c"], "side": "mid"},
        {"k": "poc", "label": "Prior day POC", "px": ref["poc"], "side": "mid"},
        {"k": "vah", "label": "Value area high", "px": ref["vah"], "side": "buy"},
        {"k": "val", "label": "Value area low", "px": ref["val"], "side": "sell"},
    ]
    if ref.get("on_h") is not None:
        levels += [{"k": "onh", "label": "Overnight high", "px": ref["on_h"], "side": "buy"},
                   {"k": "onl", "label": "Overnight low", "px": ref["on_l"], "side": "sell"}]
    if ref.get("ib_h") is not None:
        levels += [{"k": "ibh", "label": "IB high", "px": ref["ib_h"], "side": "buy"},
                   {"k": "ibl", "label": "IB low", "px": ref["ib_l"], "side": "sell"}]
    last = n1[-1] if n1 else n5[-1]
    return {
        "v": 1, "kind": "dataroom",
        "built": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "src": "data/NQ_1m.csv, data/NQ_5m.csv, data/ES_5m.csv (TradingView CME NQ1! / ES1! + NinjaTrader bars)",
        "asof_t": last[0], "asof_et": et(last[0]).strftime("%Y-%m-%d %H:%M ET"), "last": last[4], "ref_day": ref["d"],
        "nq1": cols(n1, 60), "nq5": cols(nq5, 300), "es5": cols(es5, 300),
        "sessions": sess[-20:], "vp": {"lo": b0, "step": BIN, "days": sorted(vp_days), "vol": [int(x) for x in vol]},
        "levels": levels,
    }


def main(argv: list[str]) -> int:
    if "--check" in argv:
        try:
            have = json.load(open(OUT, encoding="utf-8")).get("asof_t") or 0
        except Exception:
            have = 0
        newest = (tail_rows(NQ1, 1) or tail_rows(NQ5, 1) or [[0]])[-1][0]
        print("dataroom.json %s" % ("ok" if have >= newest else "stale"))
        return 0 if have >= newest else 1
    d = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"))
    os.replace(tmp, OUT)
    print("dataroom.json: %d 1m bars, %d 5m NQ / %d ES bars, %d sessions, as of %s (%d KB)" % (
        len(d["nq1"]["t"]), len(d["nq5"]["t"]), len(d["es5"]["t"]), len(d["sessions"]), d["asof_et"], os.path.getsize(OUT) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
