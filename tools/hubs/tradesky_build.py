"""Data hub `tradesky`: every trade the day rules made from October 2021 to today, as a night sky (wave 12-26, lane d-bots) -> nq/hubs/tradesky.json.

    python -X utf8 tools/hubs/tradesky_build.py [--out PATH] [--check] [--stored]     # about 12 s

Replay only: the three rule sets run again on data/NQ_5m.csv with research/foundry/s-live-cg1/atlas_runs.py (own process, read-only on the bot's code) up
to the last finished day. If that fails, or with --stored, the stored replay runs/atlas_NQ_1.0.json is used. Never a real fill, never an account. Same house rules as the live bot: one position at a time, at most 2 a day. Not in here: the "never opposite the other bot" rule.
Public file = derived numbers only: day, New York clock, how long it was held, which rule, long or short, result in R. No prices, no size, no $.
R = the points risked on that trade; $1.90 a micro + 1 tick a side are taken off. Reads the repo only, no network."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "research", "foundry", "s-live-cg1", "runs", "atlas_NQ_1.0.json")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "tradesky.json")
ORDER = {"EMA": 0, "MD": 1, "SR": 2}
RULES = ["Trend pullback", "Momentum turn", "Level reclaim"]
PV, COMM = 2.0, 1.90
EVEN = .1          # an exit back at the entry price is no win and no loss: 232 of the 494 "above zero" ones made under 0.01 R (v-hubs-b, 12-26)
PICKED = ("2026-01-01", "2026-06-30")          # the rules were chosen on these months: they flatter them


def last_day() -> str:
    """the last New York date in the 5m bars that ran past the 4 PM close"""
    with open(os.path.join(ROOT, "data", "NQ_5m.csv"), "rb") as f:
        f.seek(-60, 2)
        t = pd.Timestamp(int(f.read().decode().strip().split("\n")[-1].split(",")[0]), unit="s", tz="UTC").tz_convert("America/New_York")
    return str((t if t.hour >= 16 else t - pd.Timedelta(days=1)).date())


def replay():
    """(trades, last day) from a fresh run; None when it cannot run or lost trades the stored one has"""
    day, tmp = last_day(), os.path.join(tempfile.mkdtemp(prefix="tradesky-"), "r.json")
    code = f"import sys; sys.path.insert(0, {os.path.dirname(os.path.dirname(SRC))!r}); import atlas_runs as A; A.END = {day!r}; A.members('NQ', 1.0, {tmp!r})"
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", "-B", "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=600)
        raw = json.load(open(tmp, encoding="utf-8"))
        old = json.load(open(SRC, encoding="utf-8"))
        if any(len(raw[k]) < 0.98 * len(old[k]) for k in ORDER):
            raise ValueError("fewer trades than the stored replay")
        return raw, day
    except Exception as e:  # noqa: BLE001
        print("fresh replay failed, using the stored one:", str(e)[:120], (r.stderr or "")[-200:] if "r" in locals() else "")
        return None


def book(raw: dict) -> pd.DataFrame:
    """one position at a time, at most two entries a day; a tie goes to the bot's own order"""
    T = sorted((dict(t, m=ORDER[k]) for k in ORDER for t in raw[k]), key=lambda u: (u["entry_t"], u["m"]))
    out, busy, n = [], 0, {}
    for u in T:
        if u["entry_t"] < busy or n.get(u["day"], 0) >= 2:
            continue
        busy, n[u["day"]] = u["exit_t"], n.get(u["day"], 0) + 1
        out.append(u)
    b = pd.DataFrame(out)
    b["r"] = (b.pts * PV - COMM) / (b.risk_pts * PV)
    et = pd.to_datetime(b.entry_t, unit="s", utc=True).dt.tz_convert("America/New_York")
    b["mi"], b["hold"], b["y"] = et.dt.hour * 60 + et.dt.minute, ((b.exit_t - b.entry_t) // 60).astype(int), b.day.str[:4].astype(int)
    return b


def span(b, seed=1226):
    """average R a trade with a 90% range: whole weeks are redrawn, so trades of one week stay together"""
    wk = pd.to_datetime(b.day).dt.strftime("%G-%V")
    g = b.groupby(wk).r.agg(["sum", "count"]).values
    i = np.random.default_rng(seed).integers(0, len(g), (4000, len(g)))
    m = g[i, 0].sum(1) / g[i, 1].sum(1)
    return [round(float(x), 2) for x in (b.r.mean(), *np.quantile(m, [.05, .95]))]


def row(b):
    return [int(len(b)), int((b.r >= EVEN).sum()), round(float(b.r.sum()), 1)]


def build(fresh=None) -> dict:
    raw, to = fresh or (json.load(open(SRC, encoding="utf-8")), None)
    b = book(raw)
    d0 = pd.Timestamp("2021-10-01")
    s = b.r.sort_values(ascending=False)
    k = round(len(s) * .05)
    top, rest, n, w = float(s.head(k).sum()), float(s.iloc[k:].sum()), len(b), int((b.r >= EVEN).sum())
    even = int((b.r.abs() < EVEN).sum())
    old, new = b[b.y < 2026], b[b.y >= 2026]
    after = new[new.day > PICKED[1]]
    lose = best_lose = 0
    for x in b.r:
        lose = lose + 1 if x < EVEN else 0
        best_lose = max(best_lose, lose)
    hours = [[h, *row(old[old.mi // 60 == h]), *row(new[new.mi // 60 == h])] for h in range(2, 12)]
    both = [h[0] for h in hours if h[1] >= 30 and h[4] >= 10 and h[3] > 0 and h[6] > 0]
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_1d.csv"), usecols=["time", "close"])
    t = pd.to_datetime(d.time, unit="s", utc=True)
    m = d[t >= d0.tz_localize("UTC")].groupby(t.dt.strftime("%Y-%m")).close.last()
    one = (f"{n:,} tries since 2021: {round(100 * w / n)} of 100 won, {round(100 * even / n)} came out even. The best {k} made {top:,.0f} R. All the others together "
           + (f"gave back {-rest:,.0f} R." if rest < 0 else f"made {rest:,.0f} R."))
    return {"id": "tradesky", "v": 1, "asof": to or str(b.day.iloc[-1]), "last": str(b.day.iloc[-1]), "since": str(b.day.iloc[0]), "d0": "2021-10-01", "one": one,
            "src": "The rules replayed on NQ futures bars, costs taken off. Simulated, never real fills",
            "headline": f"A few big stars carry the sky: without the best {k} of {n:,} tries, the rest lost {-rest:,.0f} R." if rest < 0 else one,
            "rules": RULES, "n": n, "won": w, "even": even, "sum": round(float(b.r.sum()), 1), "top": [k, round(top, 1), round(rest, 1)], "dry_run": best_lose,
            "years": [[int(y), *row(g)] for y, g in b.groupby("y")], "picked": [*PICKED, *row(new[new.day <= PICKED[1]])], "after": row(after),
            "avg_old": span(old), "avg_new": span(new), "avg_after": span(after), "by_rule": [row(b[b.m == i]) for i in range(3)], "hours": hours, "both": both,
            "ridge": [int(round(x)) for x in m.values],
            "t": [[int((pd.Timestamp(u.day) - d0).days), int(u.mi), int(u.hold), int(u.m), int(u.dir), round(float(u.r), 3)] for u in b.itertuples()]}


def write(doc: dict, path: str, check=False) -> str:
    s = json.dumps(doc, separators=(",", ":"), ensure_ascii=False)
    if check:
        same = os.path.isfile(path) and open(path, encoding="utf-8").read() == s
        print("up to date" if same else "would change")
        return s
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    os.replace(tmp, path)
    return s


def out_path(default: str) -> str:
    """nightly.py hands every hub builder --out PATH"""
    return sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else default


if __name__ == "__main__":
    doc = build(None if "--stored" in sys.argv else replay())
    s = write(doc, out_path(OUT), "--check" in sys.argv)
    print("tradesky", len(s), "bytes", doc["asof"], {k: v for k, v in doc.items() if k not in ("t", "ridge")})
