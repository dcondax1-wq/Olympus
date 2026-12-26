"""Data hub `magnets`: untouched old highs, lows and gaps, and how long until price came back (wave 12-26, lane d-profile)
-> nq/hubs/magnets.json.

    python -X utf8 tools/hubs/magnets_build.py [--check]

Prices are the NQ1! chart's (contract rolls joined: a roll is not a gap). Reads data/ only, no network.
Levels: each session's high and low (6 PM to 5 PM ET); the New York gap (4 PM close to the next 9:30 open, 0.1 of a usual day or more), filled when price
trades back at that close from 9:30 on; the weekend gap (Friday's last price to Sunday's first), same size rule.
The busiest price of each session (the middle of its busiest 25-point block, volume spread over 5-minute bars), the chart crowd's "naked POC".
Came back = the first later session that trades at the level. Control = a price just as far away on the other side, same clock, same days: if old
levels pull, they must be reached more often than that.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

import price_core as pc
from skyline_build import spread

HZ = (1, 5, 20, 60, 250)
NAMES = {"high": "Day high", "low": "Day low", "gap": "New York gap", "week": "Weekend gap", "poc": "Busiest price"}
BANDS = ((0, .25), (.25, .5), (.5, 1), (1, 2), (2, 4), (4, 99))


def wait(H, L, t0, px):
    """sessions until [L, H] of session t >= t0 holds px (1 = session t0 itself); None = not yet."""
    w = np.where((L[t0:] <= px) & (H[t0:] >= px))[0]
    return int(w[0]) + 1 if len(w) else None


def levels(b, d):
    H, L = d["h"].values, d["l"].values
    n = len(d)
    # the part of each session from 9:30 on (for the New York gap on its own day)
    late = b[(b["x"] >= 570) & (b["x"] < 1020)].groupby("sess")
    lh, ll = late["high"].max().reindex(d.index).values, late["low"].min().reindex(d.index).values
    i, k, v = spread(b["low"].values, b["high"].values, b["vol"].values, 25)
    pr = pd.DataFrame({"s": b["sess"].values[i], "k": k, "v": v}).groupby(["s", "k"])["v"].sum()
    poc = (pr.groupby(level=0).idxmax().map(lambda q: q[1]) * 25 + 12.5).reindex(d.index).values
    out = []
    add = lambda k, t, px, ref, w, c, open_: out.append({"k": k, "t": t, "px": px, "ref": ref, "w": w, "c": c, "left": open_})
    for t in range(n - 1):
        c, left = d["c"].iat[t], n - 1 - t
        for k, px in (("high", H[t]), ("low", L[t]), ("poc", poc[t])):
            add(k, t, px, c, wait(H, L, t + 1, px), wait(H, L, t + 1, 2 * c - px), left)
    for t in range(1, n):
        adr = d["adr"].iat[t]
        if not adr > 0:
            continue
        for k, px, ref in (("gap", d["rc"].iat[t - 1], d["ro"].iat[t]), ("week", d["c"].iat[t - 1], d["o"].iat[t])):
            if k == "week" and not ((d.index[t] - d.index[t - 1]).days >= 3 and d.index[t].weekday() == 0):
                continue
            if abs(px - ref) < .1 * adr:
                continue
            h, l = H.copy(), L.copy()
            if k == "gap":
                h[t], l[t] = lh[t], ll[t]
            add(k, t, px, ref, wait(h, l, t, px), wait(h, l, t, 2 * ref - px), n - t)
    q = pd.DataFrame(out)
    q["adr"] = d["adr"].values[q["t"]]
    q["dist"] = (q["px"] - q["ref"]).abs() / q["adr"]
    return q


def share(q, col, h):
    """share reached within h sessions, among levels old enough to know (at least h sessions of history after them)."""
    e = q[q["left"] >= h]
    return (float((e[col] <= h).mean()) if len(e) else None), len(e)


def build() -> dict:
    b = pc.load()
    d = pc.sessions(b)
    q = levels(b, d)
    for c in ("w", "c"):
        q[c] = q[c].astype(float)
    kinds = {}
    for k in NAMES:
        s = q[q["k"] == k]
        kinds[k] = {"name": NAMES[k], "n": int(len(s)), "med": int(np.nanmedian(s["w"].fillna(9999))), "back": [[h, round(share(s, "w", h)[0], 3), round(share(s, "c", h)[0], 3), share(s, "w", h)[1]] for h in HZ]}
    hl = q[q["k"].isin(["high", "low"])]
    pool = [[h, round(share(hl, "w", h)[0], 3), round(share(hl, "c", h)[0], 3), share(hl, "w", h)[1]] for h in HZ]
    # level minus control, by day (a high and a low share their day): the spread of the daily average
    e = hl[hl["left"] >= 5]
    df = ((e["w"] <= 5).astype(float) - (e["c"] <= 5).astype(float)).groupby(e["t"]).mean()
    pm = 1.96 * float(df.std()) / np.sqrt(len(df)) * np.sqrt(5)                  # five-session windows overlap: the honest range is wider by about root 5
    now, adr = float(d["c"].iat[-1]), float((d["h"] - d["l"]).tail(20).mean())
    # any price at that distance: how often the next 1 / 5 / 20 sessions reached it (up and down from every close, no level needed)
    C, A = d["c"].values, d["adr"].values
    H, L = d["h"].values, d["l"].values
    reach = {}
    for h in (1, 5, 20):
        up = np.array([(H[t + 1:t + 1 + h].max() - C[t]) / A[t] for t in range(20, len(d) - h)])
        dn = np.array([(C[t] - L[t + 1:t + 1 + h].min()) / A[t] for t in range(20, len(d) - h)])
        reach[h] = (up, dn)
    grid = {"step": .1, "up": [], "dn": []}                                             # the page's own calculator: chance to travel x usual days, by horizon
    for i in range(0, 81):
        x = max(.0001, i * .1)
        for nm, j in (("up", 0), ("dn", 1)):
            grid[nm].append([round(float((reach[h][j] >= x).mean()), 3) for h in (1, 5, 20)])
    # does an old, still untouched level pull harder than a fresh one? every evening's open highs and lows, 0.1 to 3 usual days away: reached in the
    # next 5 sessions against how often price goes that far that way in 5 sessions on any evening
    ages = []
    tt, lt, lp, lw = np.arange(250, len(d) - 5), hl["t"].values, hl["px"].values, hl["w"].fillna(1e9).values
    su, sd = np.sort(reach[5][0]), np.sort(reach[5][1])
    acc = {0: [], 1: [], 2: []}
    for t in tt:
        o = (lt < t) & (lt + lw > t)
        x = (lp[o] - C[t]) / A[t]
        ok = (np.abs(x) >= .1) & (np.abs(x) <= 3)
        x, age, left = x[ok], t - lt[o][ok], (lt[o] + lw[o] - t)[ok]
        base = np.where(x > 0, 1 - np.searchsorted(su, x) / len(su), 1 - np.searchsorted(sd, -x) / len(sd))
        hit = (left <= 5).astype(float)
        for i, m in enumerate((age <= 5, (age > 5) & (age <= 40), age > 40)):
            if m.any():
                acc[i].append((hit[m].mean(), base[m].mean(), int(m.sum())))
    for i, nm in enumerate(("a week old or less", "a week to two months", "over two months")):
        z = np.array(acc[i])
        dd = z[:, 0] - z[:, 1]
        blk = dd[:len(dd) // 20 * 20].reshape(-1, 20).mean(1)                         # 20-evening blocks: neighbours share the same moves
        ages.append([nm, round(float(z[:, 0].mean()), 3), round(float(z[:, 1].mean()), 3), int(len(z)), round(float(1.96 * blk.std(ddof=1) / np.sqrt(len(blk))), 3)])
    still = q[q["w"].isna() & (q["left"] >= 1)].copy()
    still["d"] = (still["px"] - now)
    still = still[still["d"].abs() <= 12 * adr]
    still["key"] = (still["px"] / 25).round()
    still = still.sort_values("t").drop_duplicates("key", keep="first")              # one 25-point shelf = one level, the oldest names it
    near = pd.concat([still[still["d"] > 0].nsmallest(7, "d"), still[still["d"] < 0].nlargest(9, "d")])
    op = []
    for r in near.sort_values("px", ascending=False).itertuples():
        x = abs(r.d) / adr
        i = 0 if r.d > 0 else 1
        op.append({"k": r.k, "d": str(d.index[r.t].date()), "t": int(r.t), "px": round(r.px, 2), "printed": round(r.px - float(d["off"].iat[r.t]), 2), "pts": round(r.d, 2), "days": int(x * 100) / 100, "age": int(len(d) - 1 - r.t),
                   "p": [round(float((reach[h][i] >= x).mean()), 3) for h in (1, 5, 20)]})
    # the loops drawn: every level that waited 4 sessions or more, thinned to the longest 900, and every one still open
    dr = q[(q["w"] >= 4) | q["w"].isna()].copy()
    dr["len"] = dr["w"].fillna(len(d) - dr["t"])
    dr = dr.sort_values("len", ascending=False).head(900).sort_values("t")
    ki = list(NAMES)
    loops = [[ki.index(r.k), int(r.t), int(r.len), round(r.px), int(np.isnan(r.w))] for r in dr.itertuples()]
    wk = d["c"].groupby(np.arange(len(d)) // 5).last()
    wire = [[int(min(i * 5 + 4, len(d) - 1)), round(float(v))] for i, v in wk.items()]
    long = q[q["w"].notna()].sort_values("w", ascending=False).iloc[0]
    lg = {"k": long.k, "d": str(d.index[int(long.t)].date()), "w": int(long.w), "px": round(float(long.px), 2), "back": str(d.index[int(long.t) + int(long.w) - (0 if long.k in ("high", "low", "poc") else 1)].date())}
    n5 = pool[1]
    gap = n5[1] - n5[2]
    say = "no more often than" if gap <= pm else "more often than"
    ab, be = [o for o in op if o["pts"] > 0], [o for o in op if o["pts"] < 0]
    f = lambda x: f"{x:,.0f}"
    lab = lambda o: f"{f(abs(o['pts']))} points {'up' if o['pts'] > 0 else 'down'}"
    cl = min(op, key=lambda o: abs(o["pts"]))
    one = f"Price came back to an old high or low within a week {n5[1] * 100:.0f}% of the time, {say} to any other price just as far away ({n5[2] * 100:.0f}%)."
    head = f"The closest level nobody has traded back to is the {NAMES[cl['k']].lower().replace('new york', 'New York')} of {pd.Timestamp(cl['d']):%b} {pd.Timestamp(cl['d']).day}, {lab(cl)}." + ("" if any(abs(a[1] - a[2]) > a[4] for a in ages) else " Distance decides the odds, not the age of the level.")
    days = [[int(np.searchsorted(d.index, pd.Timestamp(y, 1, 1))), y] for y in range(d.index[0].year + 1, d.index[-1].year + 1)]
    return {"id": "magnets", "v": 1, "asof": str(d.index[-1].date()), "asof_t": int(b["time"].iat[-1]) + 300, "since": str(d.index[0].date()), "sessions": int(len(d)),
            "src": "NQ futures 5-minute bars (TradingView export, then the desk's NinjaTrader chart from Oct 16, 2026)", "now": now, "adr": round(adr, 1), "one": one, "headline": head,
            "kinds": kinds, "pool": pool, "pm": round(pm, 3), "ages": ages, "grid": grid, "grid_n": [int(len(reach[h][0])) for h in (1, 5, 20)], "open": op, "open_n": int(q["w"].isna().sum()), "levels": int(len(q)), "longest": lg, "loops": loops, "wire": wire, "years": days, "above": len(ab), "below": len(be)}


if __name__ == "__main__":
    doc = build()
    s = pc.write("magnets", doc, "--check" in sys.argv)
    print("magnets", len(s), "bytes", doc["asof"], "|", doc["one"], "|", doc["headline"], "| pm", doc["pm"], doc["pool"], doc["ages"])
    for k, v in doc["kinds"].items():
        print(k, v["n"], v["med"], v["back"])
    print(doc["longest"], doc["open_n"], doc["levels"]); [print(o) for o in doc["open"]]
