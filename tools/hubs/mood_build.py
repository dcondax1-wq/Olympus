"""Data hub `mood` (d-web, wave 12-26): risk-on or risk-off, built only from the 12 markets of the `web` hub, with its real hit rate.

    python -X utf8 tools/hubs/mood_build.py [--out tools/web_public/nq/hubs/mood.json] [--offline]

RULES, FIXED BEFORE THE FIRST RUN (do not tune)
  vote    each market's move over 5 sessions, divided by its normal 5-session move (the 60 sessions before), held to +/-3, times the
          thread to NQ (60-session correlation). Plus = it leans risk-on for NQ, minus = risk-off.
  known   (captain's review, added before the first result was seen) a vote counts only from the evening its value was really out:
          stock indexes and VIX the same evening; yields, inflation, junk bonds and bitcoin (its day ends 8 PM ET, after the 4 PM start
          of the score) one session later; the dollar and the yen come weekly (Monday 4:15 PM, through Friday: used from Tuesday); oil
          weekly (Wednesday, through Monday: used from Thursday). Release days are modelled from the publishers' normal schedule.
  mood    A (the page's number): the votes added up, divided by the threads' total strength. Risk-on >= +0.5, risk-off <= -0.5, else mixed.
  checks  B: all 12 markets equal, with textbook signs instead of threads. C: A without stocks and VIX (yields, dollar, yen, oil, bitcoin,
          credit, inflation). D: the gap, NQ's own 5-session move (same scale) minus A.
          E: A with every value on its own date, as if all were out that evening. Nobody could have traded E; it shows what the lag changes.
  scored  after each evening: NQ up over the next session (4 PM to 4 PM), up over the next 5 sessions (every 5th day only, so no day counts
          twice), and the next session's 9:30-4 range against its own prior 20-session average. Next to the plain rate of all days.
  spans   2021-25, 2026 Jan-Jun, 2026 Jul-Dec; and an older check, 2017 to Oct 2021, on the Nasdaq-100 cash index (closes only).
  verdict "tells you something" only when the difference has the same sign in every span and p < 0.05 after counting every test here.
size, once more (rule written before its run)  is the range result only today's own range carrying over? Days are split in thirds by today's
          range against its prior 20-day average; inside each third risk-off is compared with risk-on; the three gaps are averaged and
          tested by the same block shuffle. "Adds" only when all three gaps point the same way and p stays under 0.05 after counting.
The same-week agreement (mood and NQ over the SAME 5 days) is a description, not a forecast, and is labelled so.
NQ from data/NQ_5m.csv, the rest from FRED (see web_build.py). --offline or a failed fetch keeps the last good file."""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import web_build as W  # noqa: E402

OUT = os.path.join(W.ROOT, "tools", "web_public", "nq", "hubs", "mood.json")
H, CUT, KEEP = 5, 0.5, 260
OUTSIDE = [m["k"] for m in W.MARKETS if m["g"] != "stocks" and m["k"] != "vix"]
SPANS = [("2021-25", "2021-01-01", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-31")]


PUB = {"spx": 0, "sox": 0, "dow": 0, "vix": 0, "y10": 1, "y2": 1, "infl": 1, "hy": 1, "btc": 1, "usd": "fx", "yen": "fx", "oil": "oil"}


def cutoffs(days: list, rule) -> list:
    """For each session evening: the newest date whose value was already published (see `known` in the docstring)."""
    if rule == 0:
        return list(days)
    if rule == 1:
        return [None] + list(days[:-1])
    have, out = set(days), []
    rel, back = (0, 3) if rule == "fx" else (2, 2)            # release weekday, and how many days before it the data ends
    for s in days:
        d = dt.date.fromisoformat(s) - dt.timedelta(1)        # usable from the day after the release
        r = d - dt.timedelta((d.weekday() - rel) % 7)
        if r.isoformat() not in have and r == d:              # a holiday on the release day: one day later
            r -= dt.timedelta(7)
        out.append((r - dt.timedelta(back)).isoformat())
    return out


def as_known(x: pd.DataFrame) -> pd.DataFrame:
    """Each market's column as it could be read that evening: the value at its last published date (at most 5 sessions older still)."""
    days, out = list(x.index), {}
    pos = np.array(days)
    for k in x.columns:
        f = x[k].ffill(limit=5).values
        i = [-1 if c is None else int(np.searchsorted(pos, c, side="right")) - 1 for c in cutoffs(days, PUB[k])]
        out[k] = [f[j] if j >= 0 else np.nan for j in i]
    return pd.DataFrame(out, index=x.index)


def score(close: pd.Series, mv: pd.DataFrame) -> dict:
    """Votes (days x markets), moods A, B, C and the gap D from values published by each evening; E = same-date values (not tradable)."""
    r = (close / close.shift(1) - 1) * 100
    ks = list(mv.columns)
    size = lambda x: (x.rolling(H, min_periods=3).sum() / (x.shift(H).rolling(W.WIN, min_periods=W.MIN_OK).std() * math.sqrt(H))).clip(-3, 3)  # noqa: E731
    z = mv.apply(size)
    c = pd.DataFrame({k: W.rcorr(mv[k], r) for k in ks})
    v0 = z * c
    c0 = c.where(v0.notna())
    E = (v0.sum(axis=1) / c0.abs().sum(axis=1)).where(v0.notna().sum(axis=1) >= 8)
    v, z, c = as_known(v0), as_known(z.where(v0.notna())), as_known(c0)
    enough = v.notna().sum(axis=1) >= 8
    A = (v.sum(axis=1) / c.abs().sum(axis=1)).where(enough)
    sign = pd.Series({m["k"]: m["risk"] for m in W.MARKETS})
    B = (z * sign[ks]).mean(axis=1).where(enough)
    out = [k for k in ks if k in OUTSIDE]
    C = (v[out].sum(axis=1) / c[out].abs().sum(axis=1)).where(enough)
    own = size(r)
    return dict(v=v, z=z, c=c, A=A, B=B, C=C, D=own - A, E=E, own=own)


def _r(x):
    return round(float(x), 3) if np.isfinite(x) else None


def side(s: pd.Series) -> pd.Series:
    return pd.Series(np.select([s >= CUT, s <= -CUT], [1, -1], 0), index=s.index).where(s.notna())


def pval(k1, n1, k0, n0) -> float:
    """Two-sided p of two shares (normal approximation)."""
    if min(n1, n0) == 0:
        return 1.0
    p = (k1 + k0) / (n1 + n0)
    se = math.sqrt(max(1e-12, p * (1 - p) * (1 / n1 + 1 / n0)))
    return math.erfc(abs(k1 / n1 - k0 / n0) / se / math.sqrt(2))


def outcomes(px: pd.DataFrame) -> pd.DataFrame:
    c = px["c"]
    o = pd.DataFrame({"d1": c.shift(-1) / c - 1, "d5": c.shift(-H) / c - 1}, index=px.index)
    if "h" in px:
        rng = px["h"] - px["l"]
        o["rng"] = rng.shift(-1) / rng.rolling(20).mean()
    return o


def table(sd: pd.Series, o: pd.DataFrame, lo: str, hi: str) -> dict:
    """Per side: next session up (share, n), average move %, next range; five sessions up on every 5th day."""
    m = (sd.index >= lo) & (sd.index <= hi) & sd.notna().values & o["d1"].notna().values
    s, x = sd[m], o[m]
    every = np.arange(len(s)) % H == 0
    res = {}
    for name, want in (("all", None), ("on", 1), ("mixed", 0), ("off", -1)):
        q = np.ones(len(s), bool) if want is None else (s == want).values
        a, f = x[q], x[q & every]["d5"].dropna()
        res[name] = dict(n=int(len(a)), up=int((a["d1"] > 0).sum()), avg=round(float(a["d1"].mean() * 100), 3) if len(a) else None,
                         n5=int(len(f)), up5=int((f > 0).sum()), avg5=round(float(f.mean() * 100), 2) if len(f) else None,
                         rng=_r(a["rng"].mean()) if "rng" in a and len(a) else None)
    return res


def judge(tabs: list, key: str, kn: str) -> dict:
    """Risk-on days against risk-off days, every span: the difference in points of up-share, the p of all spans together."""
    d, K = [], [0, 0, 0, 0]
    for t in tabs:
        a, b = t["on"], t["off"]
        if a[kn] >= 10 and b[kn] >= 10:
            d.append(100 * (a[key] / a[kn] - b[key] / b[kn]))
        for i, v in enumerate((a[key], a[kn], b[key], b[kn])):
            K[i] += v
    return dict(diff=[round(x, 1) for x in d], p=round(pval(*K), 4), same=bool(d) and (all(x > 0 for x in d) or all(x < 0 for x in d)))


def build(nq: pd.DataFrame, ser: dict, old: pd.Series | None, now: str | None = None) -> dict:
    last = sorted(ser[m["k"]].index[-1] for m in W.MARKETS)[len(W.MARKETS) // 2]
    nq = nq[(nq.index >= W.START) & (nq.index <= last)]
    mv = W.moves(list(nq.index), ser)
    S, o = score(nq["c"], mv), outcomes(nq)
    sd = {k: side(S[k]) for k in "ABCDE"}
    tabs = {k: [table(sd[k], o, a, b) for _, a, b in SPANS] for k in "ABCDE"}
    whole = {k: table(sd[k], o, "2021-01-01", "2026-12-31") for k in "ABCDE"}
    older = None
    if old is not None:
        old = old[(old.index >= "2016-12-28") & (old.index < W.START)]
        S0 = score(old, W.moves(list(old.index), ser))
        o0 = outcomes(pd.DataFrame({"c": old}))
        o0t = {k: table(side(S0[k]), o0, "2016-01-01", "2021-12-31") for k in "ABCDE"}
        older = dict(first=S0["A"].dropna().index[0], t=o0t)
        for k in "ABCDE":
            tabs[k].append(o0t[k])
    tests, nt = {}, 10
    for k in "ABCDE":
        for nm, key, kn in (("d1", "up", "n"), ("d5", "up5", "n5")):
            j = judge(tabs[k], key, kn)
            j["p_adj"] = round(min(1.0, j["p"] * nt), 4)
            j["real"] = bool(j["same"] and j["p_adj"] < 0.05)
            tests[k + "_" + nm] = j
    # the next session's size: risk-off against risk-on, whole and per span
    a, b = o["rng"][sd["A"] == 1].dropna(), o["rng"][sd["A"] == -1].dropna()
    # days come in runs, so the plain test is too sure: shuffle whole 20-day blocks of the mood against the ranges instead
    sA0, y, gen = side(S["A"]).values, o["rng"].values, np.random.default_rng(1226)
    gap = lambda q: np.nanmean(y[q == -1]) - np.nanmean(y[q == 1])  # noqa: E731
    real_gap, first = gap(sA0), int(np.argmax(np.isfinite(sA0)))
    rr = (nq["h"] - nq["l"])
    today = (rr / rr.rolling(20).mean().shift(1)).values
    third = np.digitize(today, np.nanquantile(today, [1 / 3, 2 / 3])).astype(float)
    third[~np.isfinite(today)] = np.nan
    gaps3 = lambda q: [np.nanmean(y[(q == -1) & (third == j)]) - np.nanmean(y[(q == 1) & (third == j)]) for j in range(3)]  # noqa: E731
    three = gaps3(sA0)
    third, hits3 = third[first:], 0
    core, yy = sA0[first:], y[first:]
    y, nb, hits = yy, len(core) // 20, 0
    for _ in range(2000):
        q = np.concatenate([core[b * 20:(b + 1) * 20 if b < nb - 1 else None] for b in gen.permutation(nb)])
        hits += abs(gap(q)) >= abs(real_gap)
        hits3 += abs(np.mean(gaps3(q))) >= abs(np.mean(three))
    p_block = (hits + 1) / 2001
    rng = dict(on=_r(a.mean()), off=_r(b.mean()), p=round(p_block, 4),
               spans=[[x["on"]["rng"], x["off"]["rng"]] for x in tabs["A"][:3]])
    rng["real"] = bool(rng["p"] * (nt + 2) < 0.05 and len({x[1] > x[0] for x in rng["spans"] if None not in x}) == 1)
    p3 = (hits3 + 1) / 2001
    rng["thirds"], rng["p3"] = [round(float(x), 3) if np.isfinite(x) else None for x in three], round(p3, 4)
    rng["adds"] = bool(np.isfinite(three).all() and p3 * (nt + 2) < 0.05 and (min(three) > 0 or max(three) < 0))
    same = (S["E"] * S["own"])[(S["E"].abs() >= CUT) & S["own"].notna()]        # same days on both sides: a description
    A = S["A"].dropna()
    days = list(A.index[-KEEP:])
    ks = list(mv.columns)
    hist = [[d, int(round(A[d] * 100)), int(round(S["own"][d] * 100)), [None if not np.isfinite(x) else int(round(x * 100)) for x in S["v"].loc[d]]] for d in days]
    now_s, now_v = float(A.iloc[-1]), S["v"].loc[days[-1]]
    state = "on" if now_s >= CUT else "off" if now_s <= -CUT else "mixed"
    streak = 1
    sA = side(A).values
    while streak < len(sA) and sA[-1 - streak] == sA[-1]:
        streak += 1
    rows = []
    for m in W.MARKETS:
        k = m["k"]
        s = ser[k].reindex(nq.index)
        s = s[s.index <= cutoffs(list(nq.index), PUB[k])[-1]].dropna()
        ch = float(s.iloc[-1] / s.iloc[-1 - H] - 1) * 100 if m["kind"] == "pct" else float(s.iloc[-1] - s.iloc[-1 - H]) * 100
        x = float(now_v[k]) if np.isfinite(now_v[k]) else None
        rows.append(dict(k=k, n=m["n"], s=m["s"], v=None if x is None else int(round(x * 100)), chg=round(ch, 1), unit="%" if m["kind"] == "pct" else "bp",
                         r=W._i(float(S["c"][k].iloc[-1])), to=s.index[-1]))
    w = whole["A"]
    got = tests["A_d1"]["real"]
    pct = lambda q, k="up", n="n": round(100 * q[k] / max(1, q[n]))  # noqa: E731
    word = {"on": "risk-on", "off": "risk-off", "mixed": "mixed"}[state]
    head = (f"The 12 markets lean {word} for NQ. " + (f"After evenings like this NQ rose the next day {pct(w[state])} times in 100; on any day it is {pct(w['all'])}"
            + ("." if got else ", so it does not tell you tomorrow.")))
    return dict(id="mood", asof=days[-1], built=now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), headline=head,
                source="FRED daily values (St. Louis Fed); NQ futures 5-minute bars", score=int(round(now_s * 100)), state=state, streak=streak, cut=int(CUT * 100),
                nq5=int(round(float(S["own"].loc[days[-1]]) * 100)), markets=rows, order=ks, hist=hist, whole=whole, spans=[[SPANS[i][0], tabs["A"][i]] for i in range(3)],
                older=older and dict(first=older["first"], t=older["t"]["A"]), tests=tests, n_tests=nt + 2, rng=rng,
                same=dict(hit=int((same > 0).sum()), n=int(len(same))), first=A.index[0])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="risk-on / risk-off from 12 markets")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    return W.run("mood", lambda: build(W.nq_days(), W.load(), W.fetch("NASDAQ100")), a.out, a.offline)


if __name__ == "__main__":
    sys.exit(main())
