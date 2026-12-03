"""WEEK AHEAD card builder (team-weekahead 2026-11-28). READ-ONLY: changes no bot, size or account.

    python -X utf8 tools/weekahead.py [--start 2026-11-30]  ->  tools/web_public/nq/weekahead.json

Sources: nq/ports.json (cal), nq/news_week.json, nq/december.json (MFFU 7-day clocks), live_model_lit.json (stop cap),
data/NQ_5m.csv (5m ATR 14 + the 15m / 1h EMA trend ATLAS reads). Public file: bot names only.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
OUT = os.path.join(NQ, "weekahead.json")
KEEPALIVE_AT = "15:33"
WD = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def _j(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def _ema(xs, n):
    k, e, out = 2 / (n + 1), None, []
    for x in xs:
        e = x if e is None else e + k * (x - e)
        out.append(e)
    return out


def _bars(path, n=3000):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for r in csv.reader(f):
                try:
                    rows.append([float(x) for x in r[:5]])
                except ValueError:
                    continue
    except OSError:
        return []
    return rows[-n:]


def atr14(rows):
    if len(rows) < 15:
        return None
    tr = [max(h - l, abs(h - pc), abs(l - pc)) for (_, _, h, l, _), pc in zip(rows[1:], [r[4] for r in rows[:-1]])]
    return round(sum(tr[-14:]) / 14, 2)


def trend(rows, secs):
    """+1 / -1 / 0: EMA 21 vs 50 of the closes bucketed to `secs`."""
    b = {}
    for t, _o, _h, _l, c in rows:
        b[int(t // secs)] = c
    cl = [b[k] for k in sorted(b)]
    if len(cl) < 55:
        return 0
    a, z = _ema(cl, 21)[-1], _ema(cl, 50)[-1]
    return 1 if a > z else -1 if a < z else 0


def atlas_side(rows):
    t15, t1h = trend(rows, 900), trend(rows, 3600)
    return "long" if t15 == t1h == 1 else "short" if t15 == t1h == -1 else None


def build(start, nq=NQ, root=ROOT):
    d0 = dt.date.fromisoformat(start)
    days = [d0 + dt.timedelta(days=i) for i in range(5)]
    iso = [d.isoformat() for d in days]
    news = [e for e in (_j(os.path.join(nq, "news_week.json"), {}).get("events") or []) if e.get("impact") == "high"]
    ports = _j(os.path.join(nq, "ports.json"), {})
    cal = ((ports.get("cal") or {}).get("events")) or []
    dec = _j(os.path.join(nq, "december.json"), {})
    lit = _j(os.path.join(root, "live_model_lit.json"), {})
    cap = ((lit.get("lit") or lit).get("max_stop")) or 80.0
    rows = _bars(os.path.join(root, "data", "NQ_5m.csv"))
    atr = atr14(rows)
    side = atlas_side(rows)
    k7 = (dec.get("k7") or {}).get("accounts") or []
    last_day = min([a.get("mffu_last_day") for a in k7 if a.get("mffu_last_day")] or ["2026-12-02"])
    out_days = []
    for d, s in zip(days, iso):
        ev = []
        for e in news:
            if e["date"] == s:
                ev.append({"emoji": "📰", "t": e["time"], "what": e["title"],
                           "lit": "LIT is flat 5 min before; it trades again after (CME rule, no news block)"})
        for e in cal:
            if e.get("day") == s and e.get("kind") in ("roll", "half", "closed"):
                ev.append({"emoji": "🔄" if e["kind"] == "roll" else "⏰", "t": e.get("t") or "", "what": e["what"], "lit": ""})
        if s == "2026-12-01":
            ev.append({"emoji": "🔑", "t": KEEPALIVE_AT, "what": "Keep-alive: the bot trades 1 micro on any account whose 7-day clock is short",
                       "lit": "Needs the PC on and KEEP ALIVE ON"})
        if s == last_day:
            ev.append({"emoji": "⚠️", "t": "", "what": "LAST DAY of the MFFU 7-day clock (no fill since Nov 25): trade today or the account closes",
                       "lit": ""})
        out_days.append({"day": s, "wd": WD[d.weekday()], "events": ev, "quiet": not ev})
    atlas_txt = (f"Trend says {side}s only: waits for a pullback to the 5m EMA 50, a swept swing and a 5m close back" if side
                 else "15m and 1h trends disagree: no side armed, it waits for them to agree")
    bots = [
        {"id": "lit", "name": "LIT (Zlarior)", "emoji": "⚡", "state": "ok" if atr else "warn",
         "need": (f"5m ATR now {atr:g} pts; a stop over {cap:g} pts is skipped. A sweep + 5m CISD needs a stop of 8-{cap:g} pts."
                  if atr else "No 5m bars: ATR unknown"), "atr": atr, "cap": cap},
        {"id": "atlas", "name": "ATLAS", "emoji": "🏛️", "state": "ok" if side else "warn", "need": atlas_txt, "side": side},
        {"id": "poseidon", "name": "POSEIDON", "emoji": "🔱", "state": "practice",
         "need": "Practice only: records order flow, places no trades"},
        {"id": "blitz", "name": "BLITZ", "emoji": "🌩️", "state": "paper",
         "need": "Paper lane only (needs 40 trades before any money)"},
    ]
    out = {"v": 1, "kind": "weekahead", "start": iso[0], "end": iso[-1], "made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "bars_to": int(rows[-1][0]) if rows else None, "paper_only": True,
            "note": "A plan to read: nothing here changes a bot, a size or an account.",
            "days": out_days, "bots": bots,
            "reminders": [{"emoji": "🔄", "day": "2026-12-10", "what": "Roll day: MNQ 12-26 -> 03-27, the bot switches by itself"}],
            "keepalive": {"day": "2026-12-01", "t": KEEPALIVE_AT, "last_day": last_day}}
    try:                                   # f2-nqpage: hidden bots off the published file (engine/hidden_bots.py, dashboard_view.json; owner
        import sys                         # 2026-11-15: BLITZ off every page, while its engine keeps running on paper). The nightly runs this
        if ROOT not in sys.path:           # file as a script (learn_night): the repo root is not on sys.path then
            sys.path.insert(0, ROOT)
        from engine import hidden_bots
        return hidden_bots.publish(out)
    except Exception:  # noqa: BLE001     # fail CLOSED (D8): no scrub = BLITZ off anyway, never the raw list
        out["bots"] = [b for b in out["bots"] if str(b.get("id", "")).lower() != "blitz"]
        out["hidden_bots"] = ["blitz"]
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-11-30")
    ap.add_argument("--out", default=OUT, help="where to write (tests: a temp file; default the published nq/weekahead.json)")
    a = ap.parse_args()
    j = build(a.start)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(j, f, ensure_ascii=False, indent=1)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
