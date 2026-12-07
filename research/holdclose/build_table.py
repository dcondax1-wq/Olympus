"""HOLD-OR-CLOSE table (night-holdclose 2026-12-07). Read only research: never trades, routes, sizes or edits live code.

Owner closes trades by hand early (2026-12-04: 4 accounts closed for +$111 while holding to the bot's target was worth ~+$1,790).
This answers, from the backtest's own trades: "the trade is open at +X R right now: how often does it still reach the target, and
what does holding (the bot's own stop / BE / target / 15:55 flat) make on average from here?"

Trades: research/anatomy/trades_<bot>.json (LIT = the live lit_live run, ATLAS = the 3 live members), every trade 2021-2026, costs in.
Path:   2026 trades on the NQ1! 1-minute bars (data/NQ_1m.csv), 2021-25 on the 5-minute bars (data/NQ_5m.csv, from the bar after the
        entry bar). Entry price = the bars' extreme over the trade - the trade's MFE in points (cross-checked with the MAE; the mean
        of both when they disagree by more than a quarter of the risk). Open R at each bar close = dir * (close - entry) / risk.
Rows:   X in BUCKETS: the FIRST bar close where the open R is >= X (X > 0) or <= X (X <= 0). Among the trades that got there:
        n, P(the trade ends at TARGET), E[final R] (the backtest's own R, costs in), and give_r = mean(final R - open R at that close)
        = what closing by hand at that moment gives up on average (positive = holding was worth more).
Use:    the phone uses y2026 (live rules picked on 2026 H1, checked on H2 = rows h2); rows all (2021-26, 5m-heavy) say holding vs
        closing was about even in 2021-25, when the strategies were near flat. Both are in the file and the page says so.
Output: research/holdclose/table.json and the phone copy tools/web_public/nq/holdclose_table.json (small, no ids).
    python -X utf8 research/holdclose/build_table.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUCKETS = (-0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0)
SESSION_H = 15.0          # the bot's watched window, 01:30-16:30 ET (engine/uptime.WIN), per weekday session


def _bars(name):
    b = pd.read_csv(os.path.join(ROOT, "data", name), usecols=["time", "high", "low", "close"])
    b = b.dropna().sort_values("time")
    return b.time.values.astype(np.int64), b.high.values, b.low.values, b.close.values


def paths(rows, B1, B5):
    """[(trade, open-R array at each bar close)] for the trades whose bars are there."""
    out = []
    for r in rows:
        on1 = r["day"] >= "2026" and B1[0].size and r["entry_t"] >= B1[0][0]
        t, h, lo, c = B1 if on1 else B5
        i = int(np.searchsorted(t, r["entry_t"], "left" if on1 else "right"))
        if not on1:
            i = max(i - 1, 0)                     # the 5m bar holding the entry
        j = int(np.searchsorted(t, r["exit_t"], "right"))
        if j - i < 1 or not r.get("risk_pts") or r.get("mfe_pts") is None:
            continue
        d, risk = int(r["dir"]), float(r["risk_pts"])
        H, L = h[i:j].max(), lo[i:j].min()
        e1 = H - r["mfe_pts"] if d > 0 else L + r["mfe_pts"]
        e = e1
        if r.get("mae_pts") is not None:
            e2 = L + r["mae_pts"] if d > 0 else H - r["mae_pts"]
            if abs(e1 - e2) > 0.25 * risk:
                e = (e1 + e2) / 2.0
        k0 = i if on1 else i + 1                  # 5m: from the bar after the entry bar
        if j - k0 < 1:
            continue
        out.append((r, d * (c[k0:j] - e) / risk))
    return out


def table(P):
    rows = []
    for x in BUCKETS:
        n = tg = 0
        fin, give = [], []
        for r, p in P:
            hit = np.nonzero(p >= x)[0] if x > 0 else np.nonzero(p <= x)[0]
            if not hit.size:
                continue
            k = int(hit[0])
            n += 1
            tg += r["exit"] == "TARGET"
            fin.append(float(r["r"]))
            give.append(float(r["r"]) - float(p[k]))
        if n:
            rows.append({"x": x, "n": n, "p_tgt": round(tg / n, 3), "e_r": round(float(np.mean(fin)), 3),
                         "give_r": round(float(np.mean(give)), 3)})
    return rows


def rate(rows):
    """$ per session-hour of the backtest at its own (live) sizing, 2026 and 2021-26."""
    out = {}
    for name, rr in (("y2026", [r for r in rows if r["day"] >= "2026"]), ("all", rows)):
        if not rr:
            continue
        d0, d1 = pd.Timestamp(rr[0]["day"]), pd.Timestamp(rr[-1]["day"])
        sess = int(np.busday_count(d0.date(), (d1 + pd.Timedelta(days=1)).date()))
        net = float(sum(r["usd"] for r in rr))
        out[name] = {"net": round(net), "sessions": sess, "usd_session": round(net / sess, 1),
                     "usd_hour": round(net / sess / SESSION_H, 2), "from": rr[0]["day"], "to": rr[-1]["day"]}
    return out


def main():
    B1, B5 = _bars("NQ_1m.csv"), _bars("NQ_5m.csv")
    res = {"v": 1, "built": pd.Timestamp.now(tz="America/New_York").strftime("%Y-%m-%d %H:%M"),
           "method": ("Backtest trades (research/anatomy, costs in). Open R at each bar close (2026: 1m bars; 2021-25: 5m). Row X = the first "
                      "close at >= X R (X > 0) or <= X R. p_tgt = share that still ended at the target; e_r = mean final R; give_r = "
                      "mean(final R - open R then) = what a hand close at that moment gave up on average."),
           "session_h": SESSION_H, "use": "y2026",
           "note": ("The phone uses the 2026 rows (the live rules were picked on 2026 Jan-Jun and checked on Jul-Oct: h2 = that check alone). "
                    "In 2021-25 (rows all) the strategies were near flat and holding vs closing came out about even."), "bots": {}}
    for bot in ("lit", "atlas"):
        a = json.load(open(os.path.join(ROOT, "research", "anatomy", f"trades_{bot}.json"), encoding="utf-8"))
        rows = [dict(zip(a["cols"], x)) for x in a["rows"]]
        rows.sort(key=lambda r: r["entry_t"])
        P = paths(rows, B1, B5)
        P26 = [p for p in P if p[0]["day"] >= "2026"]
        wins = [r for r in rows if r["usd"] > 0]
        tg = [r for r in rows if r["exit"] == "TARGET"]
        res["bots"][bot] = {"name": "Zlarior (LIT)" if bot == "lit" else "ATLAS", "n": len(rows), "n_path": len(P),
                            "tgt_share": round(len(tg) / len(rows), 3),
                            "rr_med": round(float(np.median([r["s_rr"] for r in rows if r.get("s_rr")])), 2), "tgt_win_usd_share": round(sum(r["usd"] for r in tg) / sum(r["usd"] for r in wins), 3),
                            "all": table(P), "y2026": table(P26),
                            "h2": table([p for p in P26 if p[0].get("span") == "H2"]), "rate": rate(rows)}
        print(bot, len(rows), "paths", len(P), "2026", len(P26))
        for r in res["bots"][bot]["all"]:
            print("  ", r)
        print("  rate", res["bots"][bot]["rate"])
    for p in (os.path.join(ROOT, "research", "holdclose", "table.json"), os.path.join(ROOT, "tools", "web_public", "nq", "holdclose_table.json")):
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(res, fh, separators=(",", ":"))
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
