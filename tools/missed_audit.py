"""MISSED-TRADE LEDGER (ASC-063): what the replay twin would have taken that the real bot did not, with the $ and the reason.

A twin trade is a replay (backtest) trade of a bot; it is MISSED when the bot has no live / paper trade on the same side within 30 minutes
of its entry, on a day the bot was trading for real (between its first and last real trade). Its $ is the TWIN's result: what the replay says
the trade made, not money the account lost. The reason comes from the day's thought log (data/pc_days/<day>/thoughts.jsonl.gz, rows
{t, bot, kind, text}) within 20 minutes of the twin's entry:

    feed_stale   feed stale / no bars / NinjaTrader down        disarmed   not armed / disarmed / paused
    room         no room / daily loss / drawdown / size 0       hedge_block  hedge / opposite side / hand trade
    pc_off       PC off / offline / no heartbeat / restarting   not_measured  no thought-log row says why (the honest default)

Nothing here is guessed: a day without a thought log, or a twin that does not reach the live period, is "not measured". BLITZ / hidden lanes
are never read. Read-only: it reads the published trades file and day bundles and writes research/lab/missed.json.

    python tools/missed_audit.py [--trades FILE] [--twin FILE] [--days DIR] [--out FILE]
      --twin  extra replay trades (research/lab/backtest_live.json shape: {trades:[{day, entry_t, side, pnl, r, ...}]}) for bot LIT
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRADES = os.path.join(ROOT, "tools", "web_public", "trading", "trades.json")
DAYS = os.path.join(ROOT, "data", "pc_days")
OUT = os.path.join(ROOT, "research", "lab", "missed.json")
MATCH_S, REASON_S = 30 * 60, 20 * 60
HIDDEN = ("blitz", "acct_c")
REASONS = (
    ("feed_stale", r"feed stale|stale feed|no bars|nt_down|ninjatrader (is )?down|data feed"),
    ("disarmed", r"not armed|disarmed|\bpaused\b|entries? (are )?off"),
    ("room", r"no room|daily loss|drawdown|\bdll\b|\bmll\b|size 0|too small|room left"),
    ("hedge_block", r"hedge|opposite side|hand trade"),
    ("pc_off", r"pc (is )?(off|offline|down)|heartbeat|no report|restarting|restart"),
)


def thoughts(days_dir, day):
    p = os.path.join(days_dir or "", day, "thoughts.jsonl.gz")
    if not os.path.isfile(p):
        return None
    rows = []
    try:
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and str(r.get("bot", "")).lower() not in HIDDEN:
                    rows.append(r)
    except OSError:
        return None
    return rows


def reason_for(rows, bot, t):
    """(code, evidence text) from the thought rows near t; not_measured when there are none or none says why."""
    if rows is None:
        return "not_measured", "no thought log for that day"
    near = [r for r in rows if isinstance(r.get("t"), (int, float)) and abs(r["t"] - t) <= REASON_S and str(r.get("bot", "")).lower() in (bot.lower(), "")]
    for code, rx in REASONS:
        for r in sorted(near, key=lambda r: abs(r["t"] - t)):
            if re.search(rx, str(r.get("text", "")), re.I):
                return code, str(r.get("text", ""))[:160]
    return "not_measured", "the thought log has no line that says why" if near else "the thought log has nothing within 20 minutes"


def audit(trades, twin_extra=None, days_dir=DAYS):
    real, twins = {}, {}
    for t in trades:
        bot = str(t.get("bot", ""))
        if bot.lower() in HIDDEN or str(t.get("acct", "")).lower() in HIDDEN:
            continue
        if t.get("src") in ("live", "paper"):
            real.setdefault(bot, []).append(t)
        elif t.get("src") == "backtest":
            twins.setdefault(bot, []).append({"day": t["day"], "t": t["t"], "side": t["side"], "usd": t.get("usd"), "r": t.get("r")})
    for t in twin_extra or []:
        twins.setdefault("LIT", []).append({"day": t["day"], "t": t.get("entry_t"), "side": t["side"], "usd": t.get("pnl"), "r": t.get("r")})
    rows, notes = [], []
    for bot, rl in sorted(real.items()):
        days = sorted({t["day"] for t in rl})
        lo, hi = days[0], days[-1]
        mine = [x for x in twins.get(bot, []) if lo <= x["day"] <= hi and x["t"]]
        if not mine:
            last = max((x["day"] for x in twins.get(bot, [])), default=None)
            notes.append(f"{bot}: not measured. Real trades run {lo} to {hi}; the replay twin " + (f"ends {last}, before the real period." if last and last < lo else "has no trade in that period."))
            continue
        for x in sorted(mine, key=lambda x: x["t"]):
            if any(r["side"] == x["side"] and abs(r["t"] - x["t"]) <= MATCH_S for r in rl):
                continue
            code, ev = reason_for(thoughts(days_dir, x["day"]), bot, x["t"])
            rows.append({"day": x["day"], "bot": bot, "side": x["side"], "twin_t": x["t"], "twin_usd": x["usd"], "twin_r": x["r"], "reason": code, "evidence": ev})
    by = {}
    for r in rows:
        b = by.setdefault(r["reason"], {"n": 0, "twin_usd": 0.0})
        b["n"] += 1
        b["twin_usd"] = round(b["twin_usd"] + (r["twin_usd"] or 0), 2)
    return {"v": 1, "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "what": "Replay-twin trades the real bot did not take. $ = the twin's result, not money lost.",
            "rows": rows, "by_reason": by, "reasons_known": [c for c, _ in REASONS] + ["not_measured"], "notes": notes}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=TRADES)
    ap.add_argument("--twin", default=None)
    ap.add_argument("--days", default=DAYS)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    tr = json.load(open(a.trades, encoding="utf-8")).get("trades", [])
    extra = None
    if a.twin and os.path.isfile(a.twin):
        extra = json.load(open(a.twin, encoding="utf-8")).get("trades", [])
    res = audit(tr, extra, a.days)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print(f"{len(res['rows'])} missed row(s); " + "; ".join(res["notes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
