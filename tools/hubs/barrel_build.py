"""Data hub "Barrel" (wave 12-26, lane d-consumer): US crude oil in storage, week by week, and what NQ did on Wednesday 10:30 AM ET.

  weeks    crude oil stocks without the emergency reserve, every Friday since 1982 (US Energy Information Administration, series WCESTUS1),
           million barrels. Read through DBnomics, which republishes EIA's petroleum data free and without a key (EIA's own site turns
           scripts away, so this file never asks it). --table reads EIA's weekly history page saved by hand.
  band     lowest, middle and highest of the same week of the year in the 5 years before.
  study    four looks written down first (research/wave26/d-consumer/PREREG.md): more or less oil than the season, against NQ after 10:30.

    python -X utf8 tools/hubs/barrel_build.py             # 1 small request -> nq/hubs/barrel.json
    python -X utf8 tools/hubs/barrel_build.py --offline   # keep the oil figures on file, redo NQ

Checked by tests/test_w26_d_consumer.py.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shopkit as K  # noqa: E402

D = dt.date.fromisoformat
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def parse_table(s: str) -> dict:
    """{Friday: million barrels} out of EIA's weekly history page"""
    out = {}
    for m, rest in re.findall(r"class=['\"]?B6['\"]?>(.*?)</td>(.*?)</tr>", s, re.S):
        ym = re.search(r"(\d{4})-(\w{3})", html.unescape(m)); c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", rest, re.S)]
        for a, b in zip(c[::2], c[1::2]):
            if ym and "/" in a and b:
                mm, dd = a.split("/"); assert int(mm) == MON[ym[2]]
                out["%s-%s-%s" % (ym[1], mm, dd)] = float(b.replace(",", "")) / 1000
    return out


def from_iso(series: dict) -> dict:
    """DBnomics names a week 2026-W51: the Friday in it"""
    return {dt.date.fromisocalendar(int(k[:4]), int(k[-2:]), 5).isoformat(): v / 1000 for k, v in series.items()}


def holidays(y: int) -> set:
    nth = lambda m, wd, n: dt.date(y, m, 1) + dt.timedelta(days=(wd - dt.date(y, m, 1).weekday()) % 7 + 7 * (n - 1))  # noqa: E731
    may = dt.date(y, 5, 31); out = {nth(1, 0, 3), nth(2, 0, 3), may - dt.timedelta(days=may.weekday()), nth(9, 0, 1), nth(10, 0, 2)}
    for m, d in ((1, 1), (6, 19), (7, 4), (11, 11), (12, 25)):
        x = dt.date(y, m, d); out.add(x + dt.timedelta(days={5: -1, 6: 1}.get(x.weekday(), 0)))
    return out


def report_day(friday: str):
    """(the day it came out, the usual Wednesday 10:30?)"""
    w = D(friday) + dt.timedelta(days=5); hol = holidays(w.year) | holidays(w.year + 1)
    return w.isoformat(), not any(w - dt.timedelta(days=k) in hol for k in range(3))


def season(wk: list) -> list:
    """for every week: the same week of the year in the 5 years before (nearest Friday): [low, middle, high, average change], or None"""
    at = {D(a).toordinal(): i for i, (a, _v) in enumerate(wk)}; out = []
    for a, _v in wk:
        lv, ch = [], []
        for y in range(1, 6):
            i = at.get(D(a).toordinal() - round(y * 365.25 / 7) * 7)
            if i:
                lv.append(wk[i][1]); ch.append(wk[i][1] - wk[i - 1][1])
        out.append([min(lv), float(np.median(lv)), max(lv), float(np.mean(ch))] if len(lv) == 5 else None)
    return out


def study(wk: list, sea: list, B: K.Bars) -> dict:
    rows = []
    for i in range(1, len(wk)):
        d, usual = report_day(wk[i][0])
        if usual and sea[i] and d in B.day and (D(wk[i][0]) - D(wk[i - 1][0])).days == 7:
            rows.append((d, wk[i][1] - wk[i - 1][1] - sea[i][3], wk[i][1] - wk[i - 1][1]))
    looks = []
    for name, b in (("5 minutes", 635), ("1 hour", 690), ("to 4 PM", 960)):
        looks.append({"k": name, **K.split([(x > 0, m) for d, x, _c in rows if (m := B.move(d, 630, b)) is not None])})
    size = []
    for d, _x, _c in rows:
        a = B.size(d, 630, 635); near = [B.size((D(d) + dt.timedelta(days=k)).isoformat(), 630, 635) for k in (-1, 1)]
        if a and all(near):
            size.append((a, sum(near) / 2))
    sz = K.bigger(size)
    h = K.holm([q["p"] for q in looks] + [sz["p"]])
    for q, v in zip(looks + [sz], h):
        q["holm"] = v
    last = [{"d": d, "ch": round(c, 1), "vs": round(x, 1), "m5": B.move(d, 630, 635), "h1": B.move(d, 630, 690), "day": B.move(d, 630, 960)} for d, x, c in rows[-6:]]
    for q in last:
        for k in ("m5", "h1", "day"):
            q[k] = None if q[k] is None else round(q[k], 2)
    return {"from": rows[0][0], "to": rows[-1][0], "looks": looks, "size": sz, "last": last}


def nxt(friday: str) -> dict:
    d, usual = report_day((D(friday) + dt.timedelta(days=7)).isoformat())
    return {"d": d, "usual": usual}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--offline", action="store_true"); ap.add_argument("--table"); a = ap.parse_args(argv)
    old = K.load("barrel.json"); stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    wk, built = {x[0]: x[1] for x in old.get("weeks", [])}, old.get("built")
    new = {}
    if a.table:
        new = parse_table(open(a.table, encoding="utf-8", errors="ignore").read())
    elif not a.offline:
        try:
            new = from_iso(K.dbnomics("EIA/PET/WCESTUS1.W"))
        except Exception as e:  # noqa: BLE001  (the last good file stays)
            print("the oil source failed, the last good figures stay:", e)
    if new:
        if len(new) < 1000 or not all(150 < v < 700 for v in new.values()) or (wk and max(new) < max(wk)):
            print("the new oil figures look wrong or older, the last good ones stay:", len(new), max(new))
        else:
            wk, built = new, stamp
    if len(wk) < 1000:
        print("not enough weeks (%d)" % len(wk)); return 1
    rows = [[d, round(wk[d], 3)] for d in sorted(wk)]; sea = season(rows)
    L, P, s = rows[-1], rows[-2], sea[-1]
    ch, off = L[1] - P[1], 100 * (L[1] / s[1] - 1)
    word = "in the middle of" if abs(off) < 1 else "%.0f%% %s the middle of" % (abs(off), "above" if off > 0 else "below")
    head = "US oil storage holds %.0f million barrels, %s the last 5 years for this week." % (L[1], word)
    out = {"id": "barrel", "built": built, "asof": L[0], "out": report_day(L[0])[0], "src": "US Energy Information Administration, weekly crude oil stocks without the emergency reserve (WCESTUS1); NQ futures 5-minute bars",
           "headline": head, "now": {"v": L[1], "ch": round(ch, 1), "off": round(off, 1), "season_ch": round(s[3], 1)}, "next": nxt(L[0]), "study": study(rows, sea, K.Bars()),
           "weeks": rows, "band": [None if q is None else [round(v, 1) for v in q[:3]] for q in sea[-60:]]}
    print(head, "|", K.save("barrel.json", out), "bytes,", len(rows), "weeks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
