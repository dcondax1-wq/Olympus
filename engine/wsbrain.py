"""Market Brain brief (day-wsbrain 2026-12-07): every free input in one plain-words brief + a regime label JSON for the phone.

Owner: "I feel like the bot can be super smart - how do we feed it the highest information. I want it like an AI from Wall Street
where it knows everything, especially futures and the market."

DISPLAY ONLY. The bot does not read this: nothing in engine/live.py, engine/lit_live.py, engine/second.py, engine/account_b.py or
any trading module imports it (tests.test_wsbrain checks the import graph). It never places, sizes, skips or changes a trade. A
label can graduate to a LIT / ATLAS filter only through the pre-registered test in research/handoff/2026-12-07/wsbrain/PREREG.md.

Inputs (all free, all futures / exchange data; never Yahoo / CFD):
  NQ bars        data/pc_live/NQ_5m.csv or data/NQ_5m.csv (the fresher): 20-session mean range, yesterday's range, overnight range
  VIX / VXN      data/VIX_1d.csv, VXN_1d.csv, CBOE_vol_1d.csv (VIX3M): level, day change, term (VIX / VIX3M)
  GEX            data/GEX_1d.csv: dealer gamma vs its own 1-year median
  calendar       data/econ_calendar.json: the session's high / medium impact US releases
  COT            data/cot/nq_tff.json: leveraged funds' NQ net position and its weekly change
  Wall Street    data/xmkt/<ROOT>/ (engine/xmkt.py, recorded by LE_TickRec): ZN, 6E, CL, GC, RTY, YM, VX move since the last
                 17:00 ET settle (pre-open: the newest trade of today's raw file, read from its tail only)
  book           data/depth_summary.json (engine/depthrec.py): thin / normal / thick overnight book, levels pulled / stacked
  order flow     data/tickrec_tiny.json: how many NQ tick days are stored (the study's progress)

What has PROOF (research/intermarket-2026-12-02/RESULT.md, Holm over 58 tests, all 3 spans): only the day's SIZE. The range
multipliers below are those findings; they say nothing about direction. Everything else (bonds, dollar, oil, gold, COT, GEX, book,
news words) is CONTEXT: shown so the owner knows what the desks see, tagged "context, no proven edge" in the JSON.
  VIX up > 10% x1.23 · VIX above VIX3M x1.32 · yesterday a shock day (range >= 1.6x the 20-day mean) x1.25 · yesterday range > 1.3x
  x1.17 · yesterday range < 0.7x x0.87 · Tuesday x0.95.   range label: product >= 1.15 "wide", <= 0.9 "quiet", else "normal".

Slots: "pre" (07:45-09:20 ET, the session that opens at 09:30 today) and "night" (after 17:20 ET, the next session). The PC's 15-minute
report starts `python -m engine.wsbrain build --slot <slot>` once per slot (tools/pc_report.wsbrain_kick, below-normal priority);
the night build first runs the pack ingest and the book summary (engine/xmkt.ingest_pack, engine/depthrec.nightly).
Outputs: data/wsbrain.json (full), data/wsbrain_tiny.json (<= 200 bytes, the status post's "wb" block in the CORE, the first block
dropped when a post is too big), data/wsbrain_log.jsonl (one line per slot: the labels, kept for the pre-registered test).

  python -m engine.wsbrain build [--slot pre|night]   python -m engine.wsbrain show   python -m engine.wsbrain selftest
  python -m engine.wsbrain setup     the owner's one line at the PC: book recorder on + installed, Wall Street pack on (then F5)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from engine import fsutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "wsbrain.json")
TINY = os.path.join(DATA, "wsbrain_tiny.json")
LOG = os.path.join(DATA, "wsbrain_log.jsonl")
LOCK = os.path.join(DATA, "wsbrain.lock")
TINY_MAX = 200
# the proven RANGE multipliers (research/intermarket-2026-12-02/RESULT.md "Adds RANGE info")
RANGE_X = {"vix_jump": 1.23, "vix_inverted": 1.32, "shock_day": 1.25, "big_day": 1.17, "quiet_day": 0.87, "tuesday": 0.95}
WIDE, QUIET = 1.15, 0.90
# context thresholds (no proven edge: words only)
MOVE = {"ZN": 0.25, "6E": 0.30, "CL": 1.5, "GC": 1.0, "RTY": 0.8, "YM": 0.6, "VX": 4.0}
BIG_NEWS = ("cpi", "nfp", "fomc", "ppi", "pce", "gdp", "retail", "jobs", "payroll")


# ------------------------------------------------------------------------------------------------------------ small readers
def _csv(name: str) -> pd.DataFrame | None:
    try:
        return pd.read_csv(os.path.join(DATA, name))
    except Exception:  # noqa: BLE001
        return None


def _json(path: str, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return default


def _tail_csv(path: str, nbytes: int = 400_000) -> pd.DataFrame | None:
    """The last nbytes of a big bar CSV (header kept): the newest ~30 sessions of 5m bars without reading 18 MB."""
    try:
        with open(path, "rb") as fh:
            head = fh.readline().decode("utf-8")
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - nbytes))
            body = fh.read().decode("utf-8", "replace")
        if size > nbytes:
            body = body.split("\n", 1)[1] if "\n" in body else ""
        from io import StringIO
        x = pd.read_csv(StringIO(head + body))
        return x if len(x) else None
    except Exception:  # noqa: BLE001
        return None


def nq_bars() -> pd.DataFrame | None:
    """The fresher of data/pc_live/NQ_5m.csv (the PC's own bars) and data/NQ_5m.csv; columns time (UTC s, bar open), high, low, close."""
    best = None
    for p in (os.path.join(DATA, "pc_live", "NQ_5m.csv"), os.path.join(DATA, "NQ_5m.csv")):
        x = _tail_csv(p)
        if x is None or "time" not in x.columns:
            continue
        x = x[["time", "high", "low", "close"]].apply(pd.to_numeric, errors="coerce").dropna()
        if best is None or (len(x) and x.time.max() > best.time.max()):
            best = x
    return best


def session_of(t_utc: np.ndarray) -> np.ndarray:
    """CME session date (ET, 18:00 -> 17:00) of each UTC second: bars from 18:00 on belong to the next day's session."""
    ts = pd.to_datetime(np.asarray(t_utc, np.int64), unit="s", utc=True).tz_convert(ET)
    d = ts.normalize() + pd.to_timedelta((ts.hour >= 18).astype(int), unit="D")
    return np.asarray(d.strftime("%Y-%m-%d"))


# ------------------------------------------------------------------------------------------------------------ the pieces
def nq_ranges(bars: pd.DataFrame | None, session: str, now_s: float) -> dict:
    """20-session mean range, the last full session's range (ratio + shock / big / quiet), the overnight range so far."""
    if bars is None or not len(bars):
        return {}
    s = session_of(bars.time.values)
    g = bars.assign(s=s).groupby("s").agg(h=("high", "max"), l=("low", "min"), n=("high", "size"), c=("close", "last"))
    g["r"] = g.h - g.l
    full = g[(g.index < session) & (g.n >= 150)]                       # a full session has ~276 5-minute bars; half days ~150+
    if len(full) < 5:
        return {}
    last = full.iloc[-1]
    prior = full.iloc[-21:-1] if len(full) > 20 else full.iloc[:-1]
    mean20 = float(full.r.iloc[-20:].mean())
    ratio = float(last.r / prior.r.mean()) if len(prior) else None
    out = {"mean20": round(mean20, 1), "last_session": full.index[-1], "last_range": round(float(last.r), 1),
           "last_ratio": None if ratio is None else round(ratio, 2), "last_close": float(last.c)}
    on = bars[(s == session) & (bars.time.values <= now_s)]
    if len(on):
        out.update({"on_high": float(on.high.max()), "on_low": float(on.low.min()), "on_range": round(float(on.high.max() - on.low.min()), 1),
                    "on_last": float(on.close.iloc[-1]), "on_move_pct": round(100 * (float(on.close.iloc[-1]) / float(last.c) - 1), 2)})
    return out


def vol_now(session: str) -> dict:
    """VIX / VXN / VIX3M from the last daily row before the session date."""
    out = {}
    v = _csv("VIX_1d.csv")
    if v is not None and len(v):
        v = v[v.date < session].tail(2)
        if len(v):
            out["vix"] = float(v.close.iloc[-1])
            out["vix_date"] = str(v.date.iloc[-1])
            if len(v) == 2 and v.close.iloc[-2] > 0:
                out["vix_chg_pct"] = round(100 * (v.close.iloc[-1] / v.close.iloc[-2] - 1), 1)
    x = _csv("VXN_1d.csv")
    if x is not None and len(x):
        x = x[x.date < session]
        if len(x):
            out["vxn"] = float(x.close.iloc[-1])
    c = _csv("CBOE_vol_1d.csv")
    if c is not None and len(c) and "vix" in out:
        c = c[(c.date <= out["vix_date"]) & c.vix3m.notna()]
        if len(c) and float(c.vix3m.iloc[-1]) > 0:
            out["vix3m"] = float(c.vix3m.iloc[-1])
            out["term"] = round(out["vix"] / out["vix3m"], 3)
    return out


def gex_now(session: str) -> dict:
    g = _csv("GEX_1d.csv")
    if g is None or not len(g):
        return {}
    g = g[g.date < session]
    if len(g) < 60:
        return {}
    last = float(g.gex.iloc[-1])
    med = float(g.gex.iloc[-252:].median())
    return {"gex": last, "gex_med": med, "gex_date": str(g.date.iloc[-1]),
            "gamma": "negative" if last < 0 else ("low" if last < 0.5 * med else "high" if last > 1.5 * med else "normal")}


def news_for(session: str) -> list:
    cal = _json(os.path.join(DATA, "econ_calendar.json"), {}) or {}
    ev = cal.get("events") if isinstance(cal, dict) else cal
    out = []
    for e in ev or []:
        if not isinstance(e, dict) or e.get("date") != session:
            continue
        if str(e.get("impact") or "") not in ("high", "medium"):
            continue
        out.append({"time": e.get("time"), "title": e.get("title"), "kind": e.get("kind"), "impact": e.get("impact")})
    out.sort(key=lambda e: str(e.get("time") or ""))
    return out


def cot_now(session: str) -> dict:
    c = _json(os.path.join(DATA, "cot", "nq_tff.json"), {}) or {}
    rows = [r for r in (c.get("rows") or []) if isinstance(r, dict) and str(r.get("date") or "") < session]
    if len(rows) < 2:
        return {}
    a, b = rows[-2], rows[-1]
    net = int(b.get("lev_l", 0)) - int(b.get("lev_s", 0))
    prev = int(a.get("lev_l", 0)) - int(a.get("lev_s", 0))
    return {"cot_date": b.get("date"), "lev_net": net, "lev_chg": net - prev}


def pack_moves(now_s: float, slot: str, nd: str | None = None) -> dict:
    """{root: {"pct": move since the last 17:00 ET settle, "px": last}} for the Wall Street pack (roots with data only)."""
    try:
        from engine import xmkt
    except Exception:  # noqa: BLE001
        return {}
    et = dt.datetime.fromtimestamp(now_s, ET)
    out = {}
    for r in xmkt.PACKS["wallstreet"]:
        ref = None
        day = et.date()
        cut_day = day if (slot == "night" and et.hour >= 17) else day - dt.timedelta(days=1)
        last_px = None
        for back in range(0, 5):                                       # the latest 17:00 settle at or before cut_day
            d = cut_day - dt.timedelta(days=back)
            b = xmkt.read_bars(r, d.isoformat())
            if b is None or not len(b):
                continue
            close_t = int(pd.Timestamp(d.isoformat() + " 17:00", tz=ET).timestamp())
            bb = b[b.t < close_t]
            if len(bb):
                ref = float(bb.c.iloc[-1])
                break
        if slot == "night" and et.hour >= 17:                         # the night slot: the day's move = today's settle vs the one before
            last_px, ref = ref, None
            if last_px is not None:
                for back in range(1, 6):
                    d = day - dt.timedelta(days=back)
                    b = xmkt.read_bars(r, d.isoformat())
                    if b is None or not len(b):
                        continue
                    bb = b[b.t < int(pd.Timestamp(d.isoformat() + " 17:00", tz=ET).timestamp())]
                    if len(bb):
                        ref = float(bb.c.iloc[-1])
                        break
        else:
            lp = xmkt.last_price(r, nd, day.isoformat())
            if lp and now_s - lp[0] / 1000.0 < 6 * 3600:
                last_px = lp[1]
            else:
                tb = xmkt.read_bars(r, day.isoformat())
                if tb is not None and len(tb):
                    last_px = float(tb.c.iloc[-1])
        if ref and last_px:
            out[r] = {"pct": round(100 * (last_px / ref - 1), 2), "px": last_px}
    return out


def book_now(session: str) -> dict:
    """The newest book summary (engine/depthrec) when it is from the 4 days before the session; else {}."""
    s = _json(os.path.join(DATA, "depth_summary.json"), None)
    try:
        age = (dt.date.fromisoformat(session) - dt.date.fromisoformat(str(s.get("day")))).days
    except Exception:  # noqa: BLE001
        return {}
    return _book_fields(s) if 0 < age <= 4 else {}


def _book_fields(s: dict) -> dict:
    return {"book_day": s.get("day"), "book": s.get("thin"), "book_ratio": s.get("thin_ratio"),
            "pulled": s.get("pulled"), "stacked": s.get("stacked")}


# ------------------------------------------------------------------------------------------------------------ labels
def range_call(nq: dict, vol: dict, session: str) -> dict:
    """The proven range multipliers -> {"x", "why": [...], "label", "pts"}."""
    x, why = 1.0, []
    if vol.get("vix_chg_pct") is not None and vol["vix_chg_pct"] > 10:
        x *= RANGE_X["vix_jump"]; why.append("VIX jumped %+.0f%%" % vol["vix_chg_pct"])
    if vol.get("term") is not None and vol["term"] > 1:
        x *= RANGE_X["vix_inverted"]; why.append("VIX above VIX3M (stress)")
    r = nq.get("last_ratio")
    if r is not None:
        if r >= 1.6:
            x *= RANGE_X["shock_day"]; why.append("yesterday a shock day (%.1fx)" % r)
        elif r > 1.3:
            x *= RANGE_X["big_day"]; why.append("yesterday big (%.1fx)" % r)
        elif r < 0.7:
            x *= RANGE_X["quiet_day"]; why.append("yesterday quiet (%.1fx)" % r)
    if dt.date.fromisoformat(session).weekday() == 1:
        x *= RANGE_X["tuesday"]; why.append("Tuesday")
    label = "wide" if x >= WIDE else "quiet" if x <= QUIET else "normal"
    pts = round(nq["mean20"] * x) if nq.get("mean20") else None
    return {"x": round(x, 2), "why": why, "label": label, "pts": pts}


def labels(nq: dict, vol: dict, gex: dict, news: list, cot: dict, pack: dict, book: dict, session: str) -> dict:
    rc = range_call(nq, vol, session)
    mv = {r: v["pct"] for r, v in pack.items()}

    def dirn(root, up, down):
        p = mv.get(root)
        if p is None:
            return None
        return up if p >= MOVE[root] else down if p <= -MOVE[root] else "flat"
    rates = dirn("ZN", "bonds bid", "bonds selling off")
    dollar = None if mv.get("6E") is None else ("dollar up" if mv["6E"] <= -MOVE["6E"] else "dollar down" if mv["6E"] >= MOVE["6E"] else "flat")
    oil = dirn("CL", "oil up", "oil down")
    gold = dirn("GC", "gold up", "gold down")
    small = None
    if mv.get("RTY") is not None and nq.get("on_move_pct") is not None:
        rel = mv["RTY"] - nq["on_move_pct"]
        small = "small caps leading" if rel >= MOVE["RTY"] else "small caps lagging" if rel <= -MOVE["RTY"] else "in line"
    off = sum([rates == "bonds bid", gold == "gold up", dollar == "dollar up", (vol.get("vix_chg_pct") or 0) > 5,
               (nq.get("on_move_pct") or 0) < -0.5, mv.get("VX", 0) >= MOVE["VX"]])
    on = sum([rates == "bonds selling off" and (nq.get("on_move_pct") or 0) > 0, gold == "gold down", dollar == "dollar down",
              (vol.get("vix_chg_pct") or 0) < -5, (nq.get("on_move_pct") or 0) > 0.5, mv.get("VX", 0) <= -MOVE["VX"]])
    risk = "risk-off" if off >= 2 and off > on else "risk-on" if on >= 2 and on > off else "mixed"
    big = [e for e in news if e.get("impact") == "high" or any(k in str(e.get("kind") or "").lower() for k in BIG_NEWS)]
    return {"range": rc["label"], "range_x": rc["x"], "range_pts": rc["pts"], "range_why": rc["why"],
            "term": None if vol.get("term") is None else ("inverted" if vol["term"] > 1 else "normal"),
            "rates": rates, "dollar": dollar, "oil": oil, "gold": gold, "small_caps": small, "risk": risk,
            "news": [f"{e.get('title')} {e.get('time')}" for e in big][:3], "news_day": bool(big),
            "book": book.get("book"), "gamma": gex.get("gamma"),
            "cot": None if not cot else ("funds adding longs" if cot["lev_chg"] > 0 else "funds adding shorts" if cot["lev_chg"] < 0 else "flat"),
            "proof": {"range": "proven (size only, research/intermarket-2026-12-02)", "rest": "context, no proven edge"}}


def headline(lb: dict, nq: dict) -> str:
    bits = [b for b in (lb.get("rates") if lb.get("rates") not in (None, "flat") else None,
                        lb.get("dollar") if lb.get("dollar") not in (None, "flat") else None,
                        lb.get("oil") if lb.get("oil") not in (None, "flat") else None,
                        lb.get("gold") if lb.get("gold") not in (None, "flat") else None) if b]
    if lb.get("news"):
        n = lb["news"][0]
        bits.append(n.split(" (")[0].replace("Non-Farm Payrolls", "NFP").strip())
    if lb.get("book") in ("thin", "thick"):
        bits.append(f"{lb['book']} book overnight")
    if lb.get("term") == "inverted":
        bits.append("VIX curve inverted")
    pts = f" (about {lb['range_pts']:,} pts)" if lb.get("range_pts") else ""
    tail = {"wide": f"expect a wide day{pts}", "quiet": f"expect a quieter day{pts}", "normal": f"normal-size day{pts}"}[lb["range"]]
    return (", ".join(bits) + " -> " + tail) if bits else tail[0].upper() + tail[1:]


def lines(lb: dict, nq: dict, vol: dict, gex: dict, cot: dict, pack: dict, book: dict, of: dict) -> list:
    out = []
    if lb.get("range_pts"):
        out.append(f"Range: {lb['range']} day, about {lb['range_pts']:,} pts (20-day mean {nq.get('mean20', 0):,.0f})"
                   + (f" because {', '.join(lb['range_why'])}" if lb["range_why"] else "") + ". Size only, not direction.")
    if nq.get("on_range") is not None:
        out.append(f"Overnight: {nq['on_range']:,.0f} pts range, NQ {nq['on_move_pct']:+.2f}% since the last settle.")
    if vol.get("vix") is not None:
        out.append(f"VIX {vol['vix']:.1f}" + (f" ({vol['vix_chg_pct']:+.0f}%)" if vol.get("vix_chg_pct") is not None else "")
                   + (f", VXN {vol['vxn']:.1f}" if vol.get("vxn") else "") + (f", curve {lb['term']}" if lb.get("term") else "") + ".")
    if pack:
        names = {"ZN": "bonds", "6E": "euro", "CL": "oil", "GC": "gold", "RTY": "Russell", "YM": "Dow", "VX": "VIX fut"}
        out.append("Desks: " + ", ".join(f"{names[r]} {v['pct']:+.2f}%" for r, v in pack.items()) + f" -> {lb['risk']}.")
    if lb.get("news"):
        out.append("News: " + "; ".join(lb["news"]) + " (ET). News days move 2-3x more in the first minutes.")
    if book.get("book"):
        out.append(f"Book: {book['book']} overnight ({book.get('book_ratio')}x normal), levels pulled {book.get('pulled', 0)} / stacked {book.get('stacked', 0)}.")
    if gex.get("gamma"):
        out.append(f"Dealer gamma {gex['gamma']} (GEX {gex['gex_date']}).")
    if cot:
        out.append(f"COT {cot['cot_date']}: leveraged funds net {cot['lev_net']:+,} NQ ({cot['lev_chg']:+,} on the week).")
    if of.get("d"):
        out.append(f"Order flow: {of['d']} NQ tick days stored.")
    out.append("Display only: the bot does not read this brief.")
    return out


# ------------------------------------------------------------------------------------------------------------ build
def slot_for(now_s: float) -> str | None:
    et = dt.datetime.fromtimestamp(now_s, ET)
    m = et.hour * 60 + et.minute
    if et.weekday() < 5 and 7 * 60 + 45 <= m < 9 * 60 + 20:
        return "pre"
    if et.weekday() in (6, 0, 1, 2, 3, 4) and 17 * 60 + 20 <= m < 23 * 60 + 30:
        return "night"
    return None


def session_for(now_s: float, slot: str) -> str:
    et = dt.datetime.fromtimestamp(now_s, ET).date()
    if slot == "night":
        et += dt.timedelta(days=1)
    while et.weekday() >= 5:
        et += dt.timedelta(days=1)
    return et.isoformat()


def build(slot: str | None = None, now_s: float | None = None, heavy: bool = True, nd: str | None = None) -> dict:
    now_s = time.time() if now_s is None else float(now_s)
    slot = slot or slot_for(now_s) or ("pre" if dt.datetime.fromtimestamp(now_s, ET).hour < 12 else "night")
    session = session_for(now_s, slot)
    jobs = {}
    if heavy and slot == "night":                                    # the night: pack bars + the book's summary first
        try:
            from engine import xmkt
            jobs["pack"] = xmkt.ingest_pack(nd)
        except Exception as e:  # noqa: BLE001
            jobs["pack"] = {"ok": False, "why": str(e)[:80]}
        try:
            from engine import depthrec
            jobs["book"] = depthrec.nightly(nd)
        except Exception as e:  # noqa: BLE001
            jobs["book"] = {"ok": False, "why": str(e)[:80]}
    nq = nq_ranges(nq_bars(), session, now_s)
    vol, gex, news, cot = vol_now(session), gex_now(session), news_for(session), cot_now(session)
    pack, book = pack_moves(now_s, slot, nd), book_now(session)
    of = _json(os.path.join(DATA, "tickrec_tiny.json"), {}) or {}
    lb = labels(nq, vol, gex, news, cot, pack, book, session)
    hl = headline(lb, nq)
    out = {"v": 1, "slot": slot, "session": session, "slot_key": f"{session}:{slot}", "t": int(now_s),
           "headline": hl, "labels": lb, "lines": lines(lb, nq, vol, gex, cot, pack, book, of),
           "inputs": {"nq": nq, "vol": vol, "gex": gex, "news": news, "cot": cot, "pack": pack, "book": book,
                      "of_days": of.get("d")},
           "have": sorted(k for k, v in {"nq": nq, "vol": vol, "gex": gex, "news": news, "cot": cot, "pack": pack, "book": book}.items() if v),
           "jobs": jobs, "display_only": True}
    return out


def tiny(b: dict) -> dict:
    """The status post's "wb" block: slot, session (MM-DD), range label + pts, risk, headline cut so the block stays <= TINY_MAX."""
    lb = b.get("labels") or {}
    t = {"s": b.get("slot"), "d": str(b.get("session") or "")[5:], "r": lb.get("range"), "x": lb.get("range_pts"),
         "k": lb.get("risk"), "h": b.get("headline") or "", "t": b.get("t")}
    t = {k: v for k, v in t.items() if v not in (None, "")}
    while len(json.dumps(t, separators=(",", ":")).encode("utf-8")) > TINY_MAX and len(t.get("h", "")) > 20:
        t["h"] = t["h"][: max(20, len(t["h"]) - 10)].rstrip() + "…"
    return t


def write(b: dict) -> None:
    for path, obj in ((OUT, b), (TINY, tiny(b))):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(obj, f, default=str, separators=(",", ":") if path == TINY else (",", ": "))
        fsutil.replace(path + ".tmp", path)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": b["t"], "slot": b["slot"], "session": b["session"], "labels": b["labels"], "have": b["have"]},
                               default=str, separators=(",", ":")) + "\n")
    except OSError:
        pass


def run(slot: str | None = None) -> dict:
    """build + write under a lock (a second start while one runs does nothing). Never raises."""
    try:
        if os.path.exists(LOCK) and time.time() - os.path.getmtime(LOCK) < 20 * 60:
            return {"ok": False, "why": "already running"}
        os.makedirs(os.path.dirname(LOCK), exist_ok=True)
        with open(LOCK, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
        try:
            b = build(slot)
            write(b)
            return {"ok": True, "slot_key": b["slot_key"], "headline": b["headline"]}
        finally:
            try:
                os.remove(LOCK)
            except OSError:
                pass
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:80]}"}


def setup() -> dict:
    """The owner's ONE line at the PC (outside 01:50-16:00 ET, flat): order-book recorder on + installed, Wall Street pack on.
    Data only. Then NinjaTrader > New > NinjaScript Editor > F5 once (LE_DepthRec is an AddOn: nothing goes on a chart)."""
    out = {}
    try:
        from engine import depthrec, xmkt
        out["book_on"] = depthrec.set_enabled(True)
        out["book_install"] = depthrec.install()
        out["pack"] = xmkt.set_pack("wallstreet", True)
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{e.__class__.__name__}: {str(e)[:120]}"
    inst = _d(out.get("book_install"))
    out["next"] = ("NinjaTrader > New > NinjaScript Editor > press F5 once (then close it)" if inst.get("ok")
                   else f"not installed yet ({inst.get('why')}): run this line again after 16:00 ET when flat")
    return out


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def selftest() -> bool:
    lb = labels({"mean20": 400.0, "last_ratio": 1.7, "on_move_pct": -0.6}, {"vix_chg_pct": 12, "term": 1.05}, {}, [], {},
                {"ZN": {"pct": 0.4}, "6E": {"pct": -0.5}, "GC": {"pct": 1.2}}, {}, "2026-12-09")
    assert lb["range"] == "wide" and lb["risk"] == "risk-off" and lb["rates"] == "bonds bid" and lb["dollar"] == "dollar up", lb
    assert headline(lb, {}).endswith("pts)")
    print("wsbrain selftest OK")
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m engine.wsbrain", description="Market Brain brief (display only)")
    ap.add_argument("cmd", choices=["build", "show", "selftest", "setup"])
    ap.add_argument("--slot", choices=["pre", "night"])
    ap.add_argument("--dry", action="store_true", help="build: print, write nothing")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        if a.dry:
            b = build(a.slot, heavy=False)
            print(json.dumps({"headline": b["headline"], "lines": b["lines"], "labels": b["labels"], "tiny": tiny(b)}, indent=1, default=str))
        else:
            print(json.dumps(run(a.slot), indent=1))
    elif a.cmd == "show":
        b = _json(OUT, None)
        print("\n".join([b["headline"]] + b["lines"]) if b else "no brief yet: python -m engine.wsbrain build")
    elif a.cmd == "setup":
        r = setup()
        print(json.dumps(r, indent=1, default=str))
        print("NEXT: " + r["next"])
    elif a.cmd == "selftest":
        return 0 if selftest() else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
