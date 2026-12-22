"""Running scorecard of the daily discretionary NQ plans (owner 2026-12-22 "study discretion"; paper only).

    python tools/discretion/scorecard.py            print it and write research/discretion/SCORECARD.md
    options: --journal DIR  --out PATH  --count-unproven (also count plans with no commit proof; tests only)

Reads every research/discretion/journal/<date>.plan.json (EXAMPLE-* files skipped) and its .result.json (from
tools/discretion/grade.py). Counted = graded AND proven written before its deadline (the git check in the result). Money is
per 1 MNQ ($2 a point, $2.90 round trip in). The yardstick is "no trades" ($0, no drawdown): discretion has to beat it.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.discretion import plan as P  # noqa: E402

OUT = os.path.join(ROOT, "research", "discretion", "SCORECARD.md")
DAYS_PER_MONTH = 21
ENOUGH_DAYS, ENOUGH_TRADES = 30, 30


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def collect(journal: str = P.JOURNAL, count_unproven: bool = False) -> dict:
    days, waiting, unproven, invalid = [], [], [], []
    for p in sorted(glob.glob(os.path.join(journal, "*.plan.json"))):
        name = os.path.basename(p)
        if name.startswith("EXAMPLE"):
            continue
        date = name[:-len(".plan.json")]
        plan = _read(p)
        errs, _ = P.validate(plan) if plan is not None else (["unreadable"], [])
        if errs:
            invalid.append((date, errs[0]))
            continue
        res = _read(p[:-len(".plan.json")] + ".result.json")
        if not res or res.get("status") != "graded":
            waiting.append(date)
            continue
        state = (res.get("proof") or {}).get("state")
        if state != "ok" and not count_unproven:
            unproven.append((date, state))
            continue
        days.append({"date": date, "plan": plan, "res": res})
    return {"days": days, "waiting": waiting, "unproven": unproven, "invalid": invalid}


def stats(days: list) -> dict:
    trades = []
    for d in days:
        for t in d["res"]["trades"]:
            if t["status"] == "filled":
                trades.append({**t, "date": d["date"]})
    pnl = [t["pnl_usd"] for t in trades]
    wins, losses = [x for x in pnl if x > 0], [x for x in pnl if x <= 0]
    gw, gl = sum(wins), -sum(losses)
    eq = peak = dd = 0.0
    for x in pnl:
        eq += x
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    n = len(days)
    scored_bias = [d for d in days if d["res"]["bias"]["verdict"] != "n/a"]
    per_day = [d["res"]["summary"]["net_usd_per_mnq"] for d in days]
    return {
        "days": n, "trades": len(trades), "wins": len(wins), "losses": len(losses),
        "win_pct": round(100.0 * len(wins) / len(trades), 1) if trades else None,
        "pf": round(gw / gl, 2) if gl > 0 else (None if not wins else float("inf")),
        "net": round(sum(pnl), 2), "avg_win": round(gw / len(wins), 2) if wins else None,
        "avg_loss": round(-gl / len(losses), 2) if losses else None, "max_dd": round(dd, 2),
        "per_month": round(sum(pnl) / n * DAYS_PER_MONTH, 2) if n else None,
        "trades_per_week": round(len(trades) / n * 5, 2) if n else None,
        "range_hits": sum(1 for d in days if d["res"]["range"]["verdict"] == "hit"),
        "range_high": sum(1 for d in days if d["res"]["range"]["verdict"] == "too_high"),
        "range_low": sum(1 for d in days if d["res"]["range"]["verdict"] == "too_low"),
        "bias_days": len(scored_bias), "bias_hits": sum(1 for d in scored_bias if d["res"]["bias"]["verdict"] == "hit"),
        "stand_aside": sum(1 for d in days if d["plan"]["bias"] == "stand_aside"),
        "best_day": max(per_day) if per_day else None, "worst_day": min(per_day) if per_day else None,
        "green_days": sum(1 for x in per_day if x > 0), "red_days": sum(1 for x in per_day if x < 0),
    }


def _usd(x) -> str:
    if x is None:
        return "n/a"
    return f"-${abs(x):,.2f}" if x < 0 else f"${x:,.2f}"


def _pct(a, b) -> str:
    return f"{100.0 * a / b:.0f}% ({a}/{b})" if b else "n/a"


def render(c: dict, now: str | None = None) -> str:
    s = stats(c["days"])
    now = now or dt.datetime.now(P.ET).strftime("%Y-%m-%d %H:%M ET")
    lines = ["# Discretion scorecard (paper only, 1 MNQ)", "",
             f"Updated {now} by `python tools/discretion/scorecard.py`. Each trading day Claude writes a plan before 09:30 ET "
             "(`research/discretion/journal/<date>.plan.json`, committed = no hindsight); `tools/discretion/grade.py` grades it "
             "on 1-minute bars the next morning. Rules: `tools/discretion/PLAN_FORMAT.md`.", "", "## In plain words", ""]
    n = s["days"]
    if n == 0:
        lines.append("- No graded days yet. Nothing to judge.")
    else:
        verdict = "ahead of" if s["net"] > 0 else "behind" if s["net"] < 0 else "level with"
        lines.append(f"- {n} graded day(s), {s['trades']} trade(s): net {_usd(s['net'])} per MNQ, {verdict} doing nothing ($0).")
        if s["trades"]:
            lines.append(f"- Won {s['wins']} of {s['trades']} trades; profit factor "
                         f"{'n/a' if s['pf'] is None else ('no losses' if s['pf'] == float('inf') else s['pf'])}; "
                         f"worst drop {_usd(s['max_dd'])}.")
        lines.append(f"- Range calls right {_pct(s['range_hits'], n)}; direction calls right "
                     f"{_pct(s['bias_hits'], s['bias_days'])} (a coin flip is 50%).")
        if n < ENOUGH_DAYS or s["trades"] < ENOUGH_TRADES:
            lines.append(f"- Too early to judge: wait for at least {ENOUGH_DAYS} days and {ENOUGH_TRADES} trades. "
                         "Nothing changes on the live bots from this.")
        elif s["net"] > 0 and (s["pf"] or 0) > 1.3:
            lines.append("- Enough days and positive: a candidate for the strategy-test proof steps, still paper.")
        else:
            lines.append("- Enough days and not good enough: discretion as written does not beat standing aside.")
    lines += ["", "## Numbers", "", "| What | Discretion | No trades |", "|---|---|---|",
              f"| Graded days | {n} | {n} |",
              f"| Trades (per week) | {s['trades']} ({s['trades_per_week'] if s['trades_per_week'] is not None else 'n/a'}) | 0 |",
              f"| Win % | {s['win_pct'] if s['win_pct'] is not None else 'n/a'} | n/a |",
              f"| Profit factor | {'n/a' if s['pf'] is None else ('no losses' if s['pf'] == float('inf') else s['pf'])} | n/a |",
              f"| Net $ per MNQ | {_usd(s['net'])} | $0.00 |",
              f"| Avg win / avg loss | {_usd(s['avg_win'])} / {_usd(s['avg_loss'])} | n/a |",
              f"| Max drawdown | {_usd(s['max_dd'])} | $0.00 |",
              f"| $ per month (21 days) | {_usd(s['per_month'])} | $0.00 |",
              f"| Green / red days | {s['green_days']} / {s['red_days']} | 0 / 0 |",
              f"| Best / worst day | {_usd(s['best_day'])} / {_usd(s['worst_day'])} | $0 / $0 |",
              f"| Range band hit | {_pct(s['range_hits'], n)} (too high {s['range_high']}, too low {s['range_low']}) | n/a |",
              f"| Bias hit | {_pct(s['bias_hits'], s['bias_days'])} | n/a |",
              f"| Stand-aside days | {s['stand_aside']} | {n} |"]
    if c["days"]:
        lines += ["", "## Day by day", "", "| Date | Bias | Range (pts) | Trades | Net $ |", "|---|---|---|---|---|"]
        for d in c["days"]:
            r = d["res"]
            fills = [t for t in r["trades"] if t["status"] == "filled"]
            tr = ", ".join(f"{t['id']} {t['exit_reason']} {_usd(t['pnl_usd'])}" for t in fills) or \
                f"none filled ({len(r['trades'])} listed)"
            lines.append(f"| {d['date']} | {r['bias']['called']} -> {r['bias']['verdict']} ({r['bias']['direction']} "
                         f"{r['bias']['change_pts']:+g}) | {r['range']['expected'][0]:g}-{r['range']['expected'][1]:g} vs "
                         f"{r['range']['actual']:g}: {r['range']['verdict'].replace('_', ' ')} | {tr} | "
                         f"{_usd(r['summary']['net_usd_per_mnq'])} |")
    extra = []
    if c["waiting"]:
        extra.append(f"- Not graded yet (bars not in yet): {', '.join(c['waiting'])}")
    if c["unproven"]:
        extra.append("- Not counted (no proof it was committed before the open): "
                     + ", ".join(f"{d} ({st})" for d, st in c["unproven"]))
    if c["invalid"]:
        extra.append("- Invalid plans (not gradeable): " + ", ".join(f"{d} ({e})" for d, e in c["invalid"]))
    if extra:
        lines += ["", "## Not counted", ""] + extra
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Discretion scorecard (paper only).")
    ap.add_argument("--journal", default=P.JOURNAL)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--count-unproven", action="store_true", help="also count plans without commit proof (tests only)")
    a = ap.parse_args(argv)
    text = render(collect(a.journal, a.count_unproven))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
