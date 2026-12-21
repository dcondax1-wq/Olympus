"""Replay Trainer data builder (night-1221-replay).

Reads data/NQ_5m.csv (TradingView NQ1! futures 5m export, unix UTC open times) and the LIT backtest rows
(research/quant/edge/lit_rows_all.json), writes compact per-month JSON for tools/web_public/nq/trainer.html:

  tools/web_public/nq/trainer/index.json      {"v":1,"sessions":[{"d":"2026-12-18","m":"2026-12","lit":1}, ...]}
  tools/web_public/nq/trainer/<YYYY-MM>.json  {"v":1,"tick":0.25,"sessions":{"<day>":{...}}}

One session = 00:00 - 16:00 New York time (192 five-minute bars) of one weekday:
  b   base price (all bar prices are integer ticks from it)
  t0  unix time of the first bar; i = bar slot (0 = 00:00 ET, 5-minute steps; gaps keep their slot)
  o h l c  integer ticks from b;  v volume;  w session VWAP (from the 18:00 ET Globex open) in ticks from b, as of each bar's close
  lv  levels known at 00:00: pdh / pdl (prior day 09:30-16:00 high / low), ah / al (Globex open 18:00 -> 00:00 high / low).
      The overnight high / low (18:00 -> 09:30) is built in the page from ah / al + the bars already played (no look-ahead).
  lit the LIT backtest trades of that day (entry inside the window): side, entry / stop / target / exit prices, slot of the
      entry bar, R, exit word, why / result lines.

Past sessions only (end-of-day history, never real time). No account ids, no sizes, no $ from any account.

    python tools/replay_build.py            # last 250 sessions
    python tools/replay_build.py --n 120
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(HERE, "data", "NQ_5m.csv")
LIT = os.path.join(HERE, "research", "quant", "edge", "lit_rows_all.json")
OUT = os.path.join(HERE, "tools", "web_public", "nq", "trainer")
NY = ZoneInfo("America/New_York")
TICK = 0.25
SLOTS = 192          # 00:00 -> 16:00 ET


def tk(p, base):
    return int(round((p - base) / TICK))


def load_bars():
    rows = []
    with open(CSV, newline="") as f:
        for r in csv.DictReader(f):
            try:
                t = int(float(r["time"]))
                o, h, l, c = (float(r[k]) for k in ("open", "high", "low", "close"))
                v = int(float(r.get("volume") or 0))
            except (ValueError, KeyError, TypeError):
                continue
            if h < l:
                continue
            et = dt.datetime.fromtimestamp(t, NY)
            rows.append((t, et, o, h, l, c, v))
    rows.sort(key=lambda x: x[0])
    return rows


def clean_line(s, n=220):
    return str(s or "")[:n]


def lit_by_day():
    out = defaultdict(list)
    if not os.path.isfile(LIT):
        return out
    with open(LIT, encoding="utf-8") as f:
        rows = json.load(f)
    for r in rows:
        try:
            et = dt.datetime.fromtimestamp(int(r["entry_t"]), NY)
        except (KeyError, TypeError, ValueError):
            continue
        rep = r.get("report") or {}
        why = [clean_line(x) for x in (rep.get("why") or [])][:5]
        res = str(rep.get("result") or "")
        res = res.split(": ")[0] + ((": " + res.split(": ", 1)[1].split(", $")[0].split("; best")[0]) if ": " in res else "")
        best = ""
        if "best point" in str(rep.get("result") or ""):
            best = str(rep["result"]).split("best point", 1)[1].strip()[:12]
        out[et.date().isoformat()].append({
            "et": et, "side": "L" if r.get("side") == "LONG" else "S",
            "entry": r.get("entry"), "stop": r.get("stop"), "target": r.get("target"),
            "exit_price": r.get("exit_price"), "exit": str(r.get("exit") or ""), "exit_t": r.get("exit_t"),
            "r": round(float(r.get("r") or 0), 2), "pools": [str(p)[:40] for p in (r.get("pools") or [])][:4],
            "sweep": r.get("sweep_ext"), "rr": r.get("plan_rr"), "tags": [str(t)[:40] for t in (r.get("conf_tags") or [])][:5],
            "why": why, "result": res[:120], "best": best, "kind": str(r.get("entry_kind") or "")[:20],
        })
    return out


def build(n_sessions):
    bars = load_bars()
    by_day = defaultdict(list)
    for b in bars:
        by_day[b[1].date()].append(b)
    days = sorted(d for d in by_day if d.weekday() < 5)
    lits = lit_by_day()

    # prior RTH high / low and the Globex open -> midnight range, per day
    def rth(d):
        xs = [b for b in by_day.get(d, []) if (b[1].hour, b[1].minute) >= (9, 30) and b[1].hour < 16]
        return (max(b[3] for b in xs), min(b[4] for b in xs)) if xs else None

    sessions = []
    prev_rth = None
    for di, d in enumerate(days):
        win = [b for b in by_day[d] if b[1].hour < 16]
        today_rth = rth(d)
        if len(win) < 150 or prev_rth is None:
            if today_rth:
                prev_rth = today_rth
            continue
        # Globex evening before (18:00 ET of the previous calendar day onwards)
        eve_day = d - dt.timedelta(days=1)
        eve = [b for b in by_day.get(eve_day, []) if b[1].hour >= 18]
        base = round(win[0][2] / 5) * 5
        cum_pv = cum_v = 0.0
        for b in eve:
            tp = (b[3] + b[4] + b[5]) / 3
            cum_pv += tp * max(b[6], 1)
            cum_v += max(b[6], 1)
        o, h, l, c, v, w, sl = [], [], [], [], [], [], []
        t0 = None
        for b in win:
            slot = (b[1].hour * 60 + b[1].minute) // 5
            if slot >= SLOTS:
                continue
            if t0 is None:
                t0 = b[0] - slot * 300
            tp = (b[3] + b[4] + b[5]) / 3
            cum_pv += tp * max(b[6], 1)
            cum_v += max(b[6], 1)
            sl.append(slot)
            o.append(tk(b[2], base)); h.append(tk(b[3], base)); l.append(tk(b[4], base)); c.append(tk(b[5], base))
            v.append(b[6]); w.append(tk(cum_pv / cum_v, base))
        lv = {"pdh": prev_rth[0], "pdl": prev_rth[1]}
        if eve:
            lv["ah"] = max(b[3] for b in eve)
            lv["al"] = min(b[4] for b in eve)
        lit = []
        for x in lits.get(d.isoformat(), []):
            slot = (x["et"].hour * 60 + x["et"].minute) // 5
            if slot < 6 or slot >= SLOTS - 1 or slot not in sl:
                continue
            y = {k: x[k] for k in ("side", "entry", "stop", "target", "exit_price", "exit", "r", "pools", "sweep", "rr", "tags", "why", "result", "best", "kind")}
            y["s"] = slot
            y["hm"] = x["et"].strftime("%H:%M")
            if x.get("exit_t"):
                xe = dt.datetime.fromtimestamp(int(x["exit_t"]), NY)
                y["xhm"] = xe.strftime("%H:%M") if xe.date() == d else ""
            lit.append(y)
        sess = {"b": base, "t0": t0, "i": sl, "o": o, "h": h, "l": l, "c": c, "v": v, "w": w,
                "lv": {k: round(float(val), 2) for k, val in lv.items()}}
        if lit:
            sess["lit"] = lit
        sessions.append((d.isoformat(), sess))
        if today_rth:
            prev_rth = today_rth
    return sessions[-n_sessions:]


def write(sessions):
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".json"):
            os.remove(os.path.join(OUT, f))
    months = defaultdict(dict)
    index = []
    for d, s in sessions:
        months[d[:7]][d] = s
        index.append({"d": d, "m": d[:7], "lit": len(s.get("lit", []))})
    total = 0
    for m, ss in months.items():
        p = os.path.join(OUT, m + ".json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"v": 1, "tick": TICK, "sessions": ss}, f, separators=(",", ":"))
        total += os.path.getsize(p)
    p = os.path.join(OUT, "index.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"v": 1, "tick": TICK, "src": "NQ1! 5m futures (TradingView export)", "sessions": index}, f, separators=(",", ":"))
    total += os.path.getsize(p)
    return len(index), len(months), total


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=250)
    a = ap.parse_args(argv)
    sessions = build(a.n)
    n, m, size = write(sessions)
    lit = sum(len(s.get("lit", [])) for _, s in sessions)
    print("replay_build: %d sessions (%s .. %s), %d months, %d LIT trades, %.2f MB"
          % (n, sessions[0][0] if sessions else "-", sessions[-1][0] if sessions else "-", m, lit, size / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
