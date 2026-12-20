"""Verified US event calendar for NQ research (quant lane day-1220-quant-events, paper research only).

    python -X utf8 tools/quant/event_calendar.py      -> research/quant/events/calendar_verified.csv + calendar_check.md

Kinds: cpi, nfp, ppi (08:30 ET), fomc (14:00 ET rate decision), earn (megacap earnings reaction day).
Sources:
  * data/news/events.csv (official BLS / Fed dates; CPI / NFP / PPI only from 2023-10, FOMC from 2021).
  * REBUILT below: CPI / NFP / PPI release dates 2021-10-18 .. 2023-09-30 written from the official BLS release schedules.
    They are NOT trusted blindly: every date (rebuilt or listed) is checked on the NQ 5m bars. The release bar (08:30 or 14:00 ET)
    must be at least VERIFY_X times the median range of the same bar on the other weekdays within +-30 days (no listed event).
    A rebuilt date that fails is DROPPED; a listed date that fails is kept but flagged (the file is the official record).
  * Megacap earnings (tools/web_public/nq/hubs/earnings.json, SEC 8-K item 2.02 times, 2023-12 .. 2026): a release after
    16:00 ET makes the NEXT trading day the reaction day; before 09:30 ET the same day. Not bar-verified (no single print bar).
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

OUT = os.path.join(ROOT, "research", "quant", "events")
VERIFY_X = 1.5
START, END = "2021-10-18", "2026-12-17"

# Official BLS release dates (Employment Situation, CPI, PPI) from the data start to 2023-09 (events.csv covers 2023-10 on).
REBUILT = {
    "cpi": ["2021-11-10", "2021-12-10",
            "2022-01-12", "2022-02-10", "2022-03-10", "2022-04-12", "2022-05-11", "2022-06-10", "2022-07-13", "2022-08-10",
            "2022-09-13", "2022-10-13", "2022-11-10", "2022-12-13",
            "2023-01-12", "2023-02-14", "2023-03-14", "2023-04-12", "2023-05-10", "2023-06-13", "2023-07-12", "2023-08-10",
            "2023-09-13"],
    "nfp": ["2021-11-05", "2021-12-03",
            "2022-01-07", "2022-02-04", "2022-03-04", "2022-04-01", "2022-05-06", "2022-06-03", "2022-07-08", "2022-08-05",
            "2022-09-02", "2022-10-07", "2022-11-04", "2022-12-02",
            "2023-01-06", "2023-02-03", "2023-03-10", "2023-04-07", "2023-05-05", "2023-06-02", "2023-07-07", "2023-08-04",
            "2023-09-01"],
    "ppi": ["2021-11-09", "2021-12-14",
            "2022-01-13", "2022-02-15", "2022-03-15", "2022-04-13", "2022-05-12", "2022-06-14", "2022-07-14", "2022-08-11",
            "2022-09-14", "2022-10-12", "2022-11-15", "2022-12-09",
            "2023-01-18", "2023-02-16", "2023-03-15", "2023-04-13", "2023-05-11", "2023-06-14", "2023-07-13", "2023-08-11",
            "2023-09-14"],
}
REL_MOD = {"cpi": 510, "nfp": 510, "ppi": 510, "fomc": 840}


def kind_of(name: str):
    n = name.lower()
    if n.startswith("cpi"):
        return "cpi"
    if "non-farm payrolls" in n and "adp" not in n:
        return "nfp"
    if n.startswith("ppi"):
        return "ppi"
    if n.startswith("fomc rate decision"):
        return "fomc"
    return None


def listed():
    rows = []
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "news", "events.csv"), encoding="utf-8")):
        k = kind_of(r["event"])
        if k and START <= r["date"] <= END:
            rows.append((r["date"], k, "events.csv"))
    return rows


def earnings_days(trading_days):
    p = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "earnings.json")
    if not os.path.exists(p):
        return []
    d = json.load(open(p, encoding="utf-8"))
    td = sorted(trading_days)
    out = []
    for c in d.get("cos", []):
        for ts in c.get("releases", []):
            t = pd.Timestamp(ts).tz_convert(H.ET)
            day = t.tz_localize(None).normalize()
            if t.hour * 60 + t.minute >= 570:   # during / after the session -> next trading day reacts
                i = np.searchsorted(td, day, side="right")
            else:
                i = np.searchsorted(td, day, side="left")
            if i < len(td):
                out.append((td[i].strftime("%Y-%m-%d"), "earn", "earnings.json " + c["tick"]))
    return out


def bar_ranges(mod):
    b = H.load_bars("NQ", "5m")
    x = b[b["mod"] == mod]
    s = pd.Series((x["high"] - x["low"]).to_numpy(), index=x.index.tz_localize(None).normalize())
    return s[~s.index.duplicated()]


def build():
    rows = listed() + [(d, k, "rebuilt (BLS schedule)") for k, ds in REBUILT.items() for d in ds]
    seen, uniq = set(), []
    for r in rows:
        if (r[0], r[1]) not in seen:
            seen.add((r[0], r[1]))
            uniq.append(r)
    ev_by_mod = {}
    for d, k, _ in uniq:
        ev_by_mod.setdefault(REL_MOD[k], set()).add(pd.Timestamp(d))
    rng = {m: bar_ranges(m) for m in (510, 840)}
    out = []
    for d, k, src in sorted(uniq):
        m = REL_MOD[k]
        s = rng[m]
        D = pd.Timestamp(d)
        win = s[(s.index >= D - pd.Timedelta(days=30)) & (s.index <= D + pd.Timedelta(days=30))]
        win = win[[i not in ev_by_mod[m] and i.weekday() < 5 for i in win.index]]
        r = float(s.get(D, np.nan))
        med = float(win.median()) if len(win) else np.nan
        x = r / med if med and med > 0 else np.nan
        ok = bool(x >= VERIFY_X) if x == x else False
        out.append({"date": d, "kind": k, "source": src, "bar_range": round(r, 2) if r == r else None,
                    "normal_median": round(med, 2) if med == med else None, "x": round(x, 2) if x == x else None,
                    "verified": ok, "use": ok or src == "events.csv"})
    df = pd.DataFrame(out)
    b = H.load_bars("NQ", "5m")
    tdays = pd.Index(sorted(set(b["day"])))
    e = pd.DataFrame(earnings_days(tdays), columns=["date", "kind", "source"])
    e = e[(e["date"] >= START) & (e["date"] <= END)]
    e["verified"], e["use"] = False, True
    return pd.concat([df, e], ignore_index=True).sort_values(["date", "kind"]).reset_index(drop=True)


def load(use_only=True) -> pd.DataFrame:
    p = os.path.join(OUT, "calendar_verified.csv")
    df = pd.read_csv(p)
    return df[df["use"]] if use_only else df


def main():
    os.makedirs(OUT, exist_ok=True)
    df = build()
    df.to_csv(os.path.join(OUT, "calendar_verified.csv"), index=False)
    lines = ["# Event calendar check (tools/quant/event_calendar.py)", "",
             f"Release bar (08:30 / 14:00 ET 5m) range vs the median of the same bar on other weekdays +-30 days; pass = x >= {VERIFY_X}.", "",
             "| kind | source | dates | verified | median x | dropped / flagged |", "|---|---|---:|---:|---:|---|"]
    for (k, src), g in df[df["kind"] != "earn"].groupby(["kind", df["source"].str.split(" ").str[0]]):
        bad = g[~g["verified"]]
        lines.append(f"| {k} | {src} | {len(g)} | {int(g['verified'].sum())} | {g['x'].median():.2f} | "
                     f"{', '.join(f'{a} (x {b})' for a, b in zip(bad['date'], bad['x'])) or '-'} |")
    e = df[df["kind"] == "earn"]
    lines += ["", f"Megacap earnings reaction days: {e['date'].nunique()} days ({e['date'].min()} .. {e['date'].max()}), "
              "from SEC 8-K times; no earnings history before 2023-12 in the repo.", "",
              "Rebuilt dates that fail are dropped (use = False); listed events.csv dates are always used (official), only flagged."]
    open(os.path.join(OUT, "calendar_check.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
