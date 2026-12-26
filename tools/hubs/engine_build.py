"""Data hub "Engine room" (wave 12-26, lane d-mega): the 15 biggest Nasdaq-100 companies as pistons that pull the index.

For each session: pull in NQ points = the company's share of the index x its move x NQ's level the session before. What the 15 do not
explain is "everyone else" (the other ~85 companies, timing differences, and the errors named below).

  weights   tools/hubs/ndx_weights.json 'top' (QQQ fund holdings, hand-kept, dated), carried to each day with price: a share that rose more
            than NQ weighed less before. A company counts from the day it joined ('in'). Before the last rebalance the shares are a replay, not exact.
  stocks    Kraken's public price of the tokenized share (NVDAx ...), one candle a day, ending midnight UTC. No key. It follows the real share
            but is NOT the exchange price: small companies trade a handful of times a day there. A day with no trade = "no price" (null).
  NQ        data/NQ_5m.csv (futures bars), read at the same midnight UTC, so both sides cover the same 24 hours.

    python -X utf8 tools/hubs/engine_build.py [--out X] [--offline]      (--offline: rebuilds from the last good file's prices, no network)
Writes tools/web_public/nq/hubs/engine.json. A failed fetch keeps that company's last good prices. Nothing here imports the bot.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import random
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "engine.json")
WEIGHTS = os.path.join(HERE, "ndx_weights.json")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
URL = "https://api.kraken.com/0/public/OHLC?pair={t}xUSD&interval=1440&asset_class=tokenized_asset"
SHOW = 60          # sessions on the page
UTC = dt.timezone.utc


def fetch(t: str) -> dict:
    """{iso day: [close, trades]} for finished days only (today's candle is still open)."""
    req = urllib.request.Request(URL.format(t=t), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    if d.get("error"):
        raise ValueError(str(d["error"])[:80])
    rows = next(v for k, v in d["result"].items() if k != "last")
    today = dt.datetime.now(UTC).date().isoformat()
    return {day: [float(x[4]), int(x[7])] for x in rows if (day := dt.datetime.fromtimestamp(int(x[0]), UTC).date().isoformat()) < today}


def nq_midnights(path: str) -> dict:
    """{iso day: NQ's last 5-minute close before that day's midnight UTC} for weekdays with at least 100 bars (a real session)."""
    last, n = {}, {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            t = int(r["time"])
            d = dt.datetime.fromtimestamp(t, UTC).date()
            if d.weekday() < 5:
                k = d.isoformat()
                last[k] = float(r["close"])
                n[k] = n.get(k, 0) + 1
    return {k: v for k, v in last.items() if n[k] >= 100}


def pulls(top: list, px: dict, nq: dict, days: list, anchor: str) -> list:
    """One row a session: {d, nq, pts, pct, p: [points or null per company], m: [% move], w: [weight %]}."""
    out = []
    for a, b in zip(days, days[1:]):
        row = {"d": b, "nq": round(nq[b], 2), "pts": round(nq[b] - nq[a], 1), "pct": round((nq[b] / nq[a] - 1) * 100, 2), "p": [], "m": [], "w": []}
        for c in top:
            q = px.get(c["t"]) or {}
            pa, pb, p0 = q.get(a), q.get(b), q.get(anchor)
            if not pa or not pb or not p0 or pb[1] < 1 or b < c.get("in", ""):
                for k in "pmw":
                    row[k].append(None)
                continue
            w = c["w"] * (pa[0] / p0[0]) / (nq[a] / nq[anchor])
            m = pb[0] / pa[0] - 1
            row["p"].append(round(w / 100 * m * nq[a], 1))
            row["m"].append(round(m * 100, 2))
            row["w"].append(round(w, 2))
        out.append(row)
    return out


def corr(a: list, b: list):
    n = len(a)
    if n < 10:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va, vb = sum((x - ma) ** 2 for x in a), sum((y - mb) ** 2 for y in b)
    return round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb) ** 0.5, 2) if va and vb else None


def breadth(rows: list, names: list) -> dict:
    """The test: after a session where NQ rose but fewer than half of the pistons did (a narrow rise), was the next session up?
    Against every session (base) and a shuffle: how often a random pick of the same size does at least this far from the base."""
    use = [r for r in rows if sum(x is not None for x in r["p"]) >= 6]
    nxt = {a["d"]: b["pts"] > 0 for a, b in zip(use, use[1:])}
    share = {r["d"]: sum(1 for x in r["p"] if x is not None and x > 0) / sum(x is not None for x in r["p"]) for r in use}
    base = list(nxt.values())
    narrow = [nxt[r["d"]] for r in use if r["d"] in nxt and r["pts"] > 0 and share[r["d"]] < 0.5]
    broad = [nxt[r["d"]] for r in use if r["d"] in nxt and r["pts"] > 0 and share[r["d"]] >= 0.75]
    rng, res = random.Random(26), {}
    b = sum(base) / len(base) if base else 0
    for k, xs in (("narrow", narrow), ("broad", broad)):
        if len(xs) < 5:
            res[k] = {"n": len(xs), "up": sum(xs), "p": None}
            continue
        gap = abs(sum(xs) / len(xs) - b)
        far = sum(abs(sum(rng.sample(base, len(xs))) / len(xs) - b) >= gap - 1e-9 for _ in range(4000))
        res[k] = {"n": len(xs), "up": sum(xs), "p": round(far / 4000, 2)}
    return {**res, "base": {"n": len(base), "up": sum(base)}, "from": use[0]["d"] if use else None}


def md(s: str) -> str:
    d = dt.date.fromisoformat(s)
    return d.strftime("%b ") + str(d.day)


def build(wt: dict, px: dict, nq: dict, src: dict) -> dict:
    top = wt["top"]
    anchor = max(d for d in nq if d <= wt["px_day"])
    last_px = max((d for q in px.values() for d in q), default=anchor)
    days = [d for d in sorted(nq) if "2025-09-02" <= d <= last_px]
    rows = pulls(top, px, nq, days, anchor)
    show = rows[-SHOW:]
    r = show[-1]
    have = [(c["name"], p) for c, p in zip(top, r["p"]) if p is not None]
    have.sort(key=lambda x: -abs(x[1]))
    tot = sum(p for _, p in have)
    # days where at least 12 companies have a price: how well the pistons follow the real index
    full = [x for x in show if sum(p is not None for p in x["p"]) >= 12]
    sums = [sum(p for p in x["p"] if p is not None) for x in full]
    fit = {"n": len(full), "corr": corr(sums, [x["pts"] for x in full]), "err": round(sum(abs(s - x["pts"]) for s, x in zip(sums, full)) / max(1, len(full))),
           "same": sum((s > 0) == (x["pts"] > 0) for s, x in zip(sums, full))}
    # the last month: who really pulled
    mon = show[-21:]
    month = sorted(({"i": i, "pts": round(sum(x["p"][i] or 0 for x in mon)), "n": sum(x["p"][i] is not None for x in mon)} for i in range(len(top))), key=lambda x: -x["pts"])
    lead = {}
    for x in show:
        c = [(abs(p), i) for i, p in enumerate(x["p"]) if p is not None]
        if c:
            i = max(c)[1]
            lead[i] = lead.get(i, 0) + 1
    # when one of them moved 3% or more: did NQ go the same way, and by more than that company's own pull?
    big = [(x["p"][i], x["pts"]) for x in show for i in range(len(top)) if x["m"][i] is not None and abs(x["m"][i]) >= 3]
    jump = {"n": len(big), "more": sum(p * q > 0 and abs(q) > abs(p) for p, q in big)}
    w15 = round(sum(c["w"] for c in top), 1)
    g, l = [m for m in month if m["pts"] > 0][:2], [m for m in month if m["pts"] < 0][-1:]
    one = f"15 companies are about {w15:.0f}% of NQ. In the last {len(mon)} sessions " + " and ".join(f"{top[m['i']]['name']} (+{m['pts']} points)" for m in g) + " pulled up hardest"
    one += f", {top[l[0]['i']]['name']} (−{-l[0]['pts']}) down hardest." if l else "."
    return {"id": "engine", "asof": r["d"], "built": dt.datetime.now(UTC).isoformat(timespec="seconds"), "headline": one,
            "source": "Weights: QQQ fund holdings, " + md(wt["asof"]) + ". Company prices: Kraken tokenized shares, daily, midnight UTC. NQ: futures bars at the same minute.",
            "weights_asof": wt["asof"], "w15": w15, "cos": [{k: c[k] for k in ("t", "name", "w", "in") if k in c} for c in top], "days": show,
            "month": month, "month_n": len(mon), "lead": sorted(([i, n] for i, n in lead.items()), key=lambda x: -x[1]), "fit": fit, "jump": jump,
            "last": {"sum": round(tot, 1), "rest": round(r["pts"] - tot, 1), "top": have[:3]},
            "breadth": breadth(rows, [c["t"] for c in top]), "sources": src,
            "px": {t: {d: v for d, v in q.items() if d >= days[-min(len(days), SHOW + 2)]} for t, q in px.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="the Engine room hub's data file")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    old = {}
    for p in (a.out, OUT):
        try:
            with open(p, encoding="utf-8") as fh:
                old = json.load(fh)
            break
        except (OSError, ValueError):
            continue
    if a.offline:
        ok = old.get("id") == "engine" and old.get("days")
        print("engine: offline, " + ("kept the last good file" if ok else "no file yet"))
        if ok and os.path.abspath(a.out) != os.path.abspath(OUT) and not os.path.exists(a.out):
            with open(a.out, "w", encoding="utf-8") as fh:
                json.dump(old, fh, separators=(",", ":"))
        return 0 if ok else 1
    with open(WEIGHTS, encoding="utf-8") as fh:
        wt = json.load(fh)
    px, src = {}, {}
    for c in wt["top"]:
        t = c["t"]
        if t == "WMT":                       # not listed there: the piston stands still and the page says so
            src[t] = "no free price"
            continue
        try:
            px[t] = fetch(t)
            src[t] = "ok"
        except Exception as e:  # noqa: BLE001
            px[t] = (old.get("px") or {}).get(t) or {}
            src[t] = "kept old: " + str(e)[:60]
        time.sleep(1.1)
    if sum(v == "ok" for v in src.values()) < 10:
        print("engine: too few prices answered, kept the last good file", file=sys.stderr)
        return 1
    d = build(wt, px, nq_midnights(os.path.join(ROOT, "data", "NQ_5m.csv")), src)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, a.out)
    print(f"engine: {d['asof']} {len(d['days'])} sessions, {os.path.getsize(a.out) // 1024} KB. {d['headline']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
