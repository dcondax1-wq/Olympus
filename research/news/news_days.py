"""How the bots' backtest trades did on US news days (h5-newscal 2026-12-02). REPORT ONLY: no rule, filter or size changes.

    python -X utf8 research/news/news_days.py      -> research/news/news_days.json + news_days.md

Trades: research/runs/lit_live.json (LIT = Zlarior, the live settings) and research/runs/atlas_base.json (ATLAS), costs in as
stored, $ at each run's own sizing. Event days: data/news/events.csv (official BLS / Fed dates; CPI / NFP / PPI exist from
2023-10 on, FOMC from 2021) + jobless claims (every Thursday, Wednesday on a holiday: derived). Each kind is compared with the
trades on non-event days INSIDE that kind's coverage window. Splits per the strategy-test skill: 2026 Jan-Jun, 2026 Jul-Oct, 2021-25.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import econ_calendar as E  # noqa: E402

ET = ZoneInfo("America/New_York")
OUT = os.path.join(ROOT, "research", "news")
SPLITS = [("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Oct", "2026-07-01", "2026-10-31"), ("2021-25", "2021-01-01", "2025-12-31")]
KINDS = ["cpi", "nfp", "ppi", "fomc", "claims"]
LABEL = {"cpi": "CPI day", "nfp": "Jobs report day", "ppi": "PPI day", "fomc": "FOMC decision day", "claims": "Jobless claims (Thursday)",
         "any": "Any CPI / jobs / FOMC day", "none": "No news day"}


def events():
    by = {k: set() for k in KINDS}
    times = {}
    first = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "news", "events.csv"), encoding="utf-8")):
        k, _ = E.kind_of(r["event"])
        if k == "fomc" and "press" in r["event"].lower():
            continue
        if k in by:
            by[k].add(r["date"])
            times.setdefault(r["date"], []).append((k, r["time_et"]))
            first[k] = min(first.get(k, "9999"), r["date"])
    cl = E.claims_rows(dt.date(2021, 1, 1), dt.date(2026, 11, 30))
    by["claims"] = {c["date"] for c in cl}
    first["claims"] = "2021-01-01"
    for c in cl:
        times.setdefault(c["date"], []).append(("claims", "08:30"))
    return by, times, first


def trades(name):
    d = json.load(open(os.path.join(ROOT, "research", "runs", name + ".json"), encoding="utf-8"))
    cols = d["trade_cols"]
    return [dict(zip(cols, t)) for t in d["trades"]]


def stats(T):
    n = len(T)
    if not n:
        return {"n": 0}
    r = [float(t["r"] or 0) for t in T]
    usd = [float(t["pnl"] or 0) for t in T]
    gw, gl = sum(x for x in r if x > 0), -sum(x for x in r if x < 0)
    return {"n": n, "win": round(100 * sum(x > 0 for x in r) / n), "avg_r": round(sum(r) / n, 2), "pf": round(gw / gl, 2) if gl else None,
            "net": round(sum(usd)), "per_trade": round(sum(usd) / n)}


def near(t, times, lo=-5, hi=45):
    """Entered from lo to hi minutes around an 08:30 / 14:00 release that day."""
    e = dt.datetime.fromtimestamp(int(t["entry_t"]), ET)
    for _k, hm in times.get(t["day"], []):
        try:
            h, m = (int(x) for x in hm.split(":"))
        except ValueError:
            continue
        rel = e.replace(hour=h, minute=m, second=0)
        if lo <= (e - rel).total_seconds() / 60 <= hi:
            return True
    return False


def main():
    by, times, first = events()
    big = by["cpi"] | by["nfp"] | by["fomc"]
    out = {"built": dt.date.today().isoformat(), "note": "report only, no strategy change", "bots": {}}
    md = ["# Bots on US news days (h5-newscal, 2026-12-02)", "",
          "REPORT ONLY: nothing about the bots changes. Backtest trades with costs, $ at each run's own sizing. CPI / jobs / PPI dates exist",
          "from 2023-10 (each compared with non-event days inside its own coverage); FOMC from 2021; claims = every Thursday (derived).", ""]
    for bot, run in (("LIT (Zlarior)", "lit_live"), ("ATLAS", "atlas_base")):
        T = trades(run)
        res = {}
        md += [f"## {bot}", "", "| split | day type | trades | win % | avg R | PF | net $ | $ / trade | other days avg R | other days $ / trade |",
               "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for sp, a, z in SPLITS:
            res[sp] = {}
            for k in KINDS + ["any", "none"]:
                if k in KINDS:
                    lo = max(a, first.get(k, a))
                    inside = [t for t in T if lo <= t["day"] <= z]
                    on = [t for t in inside if t["day"] in by[k]]
                    off = [t for t in inside if t["day"] not in by[k]]
                elif k == "any":
                    lo = max(a, "2023-10-01")
                    inside = [t for t in T if lo <= t["day"] <= z]
                    on = [t for t in inside if t["day"] in big]
                    off = [t for t in inside if t["day"] not in big]
                else:
                    lo = max(a, "2023-10-01")
                    inside = [t for t in T if lo <= t["day"] <= z]
                    allev = big | by["ppi"]
                    on = [t for t in inside if t["day"] not in allev]
                    off = [t for t in inside if t["day"] in allev]
                s, o = stats(on), stats(off)
                res[sp][k] = {"on": s, "other": o, "from": lo}
                if s["n"]:
                    md.append(f"| {sp} | {LABEL[k]} | {s['n']} | {s['win']} | {s['avg_r']} | {s['pf']} | {s['net']:,} | {s['per_trade']:,} | "
                              f"{o.get('avg_r', '-')} | {o.get('per_trade', '-')} |")
            win = [t for t in T if a <= t["day"] <= z and max(a, "2023-10-01") <= t["day"] and near(t, times)]
            s = stats(win)
            res[sp]["entry_near_release"] = s
            if s["n"]:
                md.append(f"| {sp} | Entered -5..+45 min of a release | {s['n']} | {s['win']} | {s['avg_r']} | {s['pf']} | {s['net']:,} | {s['per_trade']:,} | | |")
        out["bots"][bot] = res
        md.append("")
    md += ["Read: small samples (a kind has ~5-20 trades a split); a gap between event and other days that does not hold in BOTH 2026",
           "halves AND 2021-25 is noise. Any filter idea goes through the strategy-test skill (pre-registered, Holm) before it touches a bot."]
    json.dump(out, open(os.path.join(OUT, "news_days.json"), "w", encoding="utf-8"), indent=1)
    open(os.path.join(OUT, "news_days.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
