"""CHRONOS report: the latency waterfall per bar event, its distributions, and the late-hold reconstruction from PC posts.

    python -X utf8 -m engine.chronos.report                       today (UTC) from logs/chronos/wf-*.jsonl
    python -X utf8 -m engine.chronos.report --days 7              the last 7 UTC days
    python -X utf8 -m engine.chronos.report --log-dir D --json OUT
    python -X utf8 -m engine.chronos.report --posts DIR           late holds in archived PC posts (tools/feed_archive.py day files)

Columns of one bar event (all unix ms on the PC's one clock; empty = not recorded):
    close        the bar's close (= the boundary it completed at)
    tick_exch    the first trade of the NEXT bar, exchange time (NinjaTrader's stamp)
    nt_recv      ... when NinjaTrader handed that trade to the exporter
    detect       the exporter's update that closed the bar ran
    write        the journal line went to Windows (after the bar file append)
    py_recv      the bot's reader saw the line
    poll_start   the first poll whose bars include this bar (bar_t / bar1_t >= bar_open)
    calc_start / calc_end   engine.lit_live.run inside that poll (the strategy calculation)
    route_start / route_end the order step of that poll (_route_signals: prepared -> handed to NinjaTrader)
    atlas_start / atlas_end ATLAS's step of that poll
    send / ack / fill        broker path of an entry routed by that poll (engine.datapipe.day_fills: OIF file written, NinjaTrader
                             took it, NinjaTrader's fill), measured separately from the bar path
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import gzip
import json
import os
from zoneinfo import ZoneInfo

from .ingest import LOG_DIR, pct

ET = ZoneInfo("America/New_York")
SEGMENTS = (   # (name, from column, to column, plain words)
    ("feed", "tick_exch", "nt_recv", "exchange trade -> NinjaTrader"),
    ("exporter_in", "close", "detect", "bar close -> exporter closes the bar (waits for the next bar's first trade)"),
    ("exporter", "detect", "write", "exporter: bar file + journal written"),
    ("deliver", "write", "py_recv", "exporter -> Python receipt"),
    ("close_to_py", "close", "py_recv", "bar close -> Python has it"),
    ("wait", "py_recv", "poll_start", "Python has it -> a poll uses it"),
    ("calc", "calc_start", "calc_end", "strategy calculation (LIT)"),
    ("to_route", "poll_start", "route_end", "poll start -> order step done"),
    ("close_to_poll", "close", "poll_start", "bar close -> poll uses it (the check age = first_check_s)"),
    ("to_decision", "close", "decision_t", "bar close -> decision_t (strategy decided)"),
    ("send_ack", "send", "ack", "order file -> NinjaTrader took it"),
    ("ack_fill", "ack", "fill", "NinjaTrader took it -> filled"),
)


def load_rows(log_dir=LOG_DIR, days=1, now=None) -> list:
    now = now or dt.datetime.utcnow().timestamp()
    want = {(dt.datetime.utcfromtimestamp(now) - dt.timedelta(days=i)).strftime("%Y%m%d") for i in range(days)}
    rows = []
    for p in sorted(glob.glob(os.path.join(log_dir, "wf-*.jsonl"))):
        if os.path.basename(p)[3:11] not in want:
            continue
        with open(p, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                try:
                    rows.append(json.loads(ln))
                except ValueError:
                    continue
    return rows


def waterfall(rows: list, fills: list | None = None) -> list:
    """One dict per live, non-duplicate bar event with every column (see the module doc)."""
    polls = sorted((r for r in rows if r.get("k") == "poll" and r.get("start_ms")), key=lambda r: r["start_ms"])
    out = []
    fills_by_entry = {}
    for f in fills or []:
        if f.get("leg") == "entry" and f.get("entry_t"):
            fills_by_entry.setdefault(int(f["entry_t"]), []).append(f)
    for r in rows:
        if r.get("k") != "bar" or r.get("dup"):
            continue
        tf, bo = int(r["tf"]), int(r["bar_open"])
        w = {"root": r.get("root"), "tf": tf, "bar_open": bo, "seq": r.get("seq"), "src": r.get("src"),
             "close": (bo + 60 * tf) * 1000, "tick_exch": r.get("tick_exch_ms"), "nt_recv": r.get("tick_recv_ms"),
             "detect": r.get("detect_ms"), "write": r.get("write_ms"), "py_recv": r.get("py_recv_ms")}
        key = "bar1_t" if tf == 1 else "bar_t"
        for p in polls:
            if p["start_ms"] < (w["py_recv"] or w["close"]) - 120000:
                continue
            if p.get(key) is not None and int(p[key]) >= bo:
                w.update({"poll_start": p["start_ms"], "poll_why": p.get("why"), "poll_end": p.get("end_ms")})
                for nm in ("lit", "route", "atlas"):
                    if isinstance(p.get(nm), list) and len(p[nm]) == 2:
                        w[("calc" if nm == "lit" else nm) + "_start"], w[("calc" if nm == "lit" else nm) + "_end"] = p[nm]
                for e in p.get("entries") or []:
                    for f in fills_by_entry.get(int(e["entry_t"]), []):
                        w.setdefault("orders", []).append(f)
                        if "send" not in w:
                            w["send"] = _ms(f.get("send_t"))
                            w["ack"] = _ms(f.get("ack_t"))
                            w["fill"] = _ms(f.get("fill_t"))
                break
        # shared names (lead / execlab / hermes 2026-12-15): first_check_s = bar close -> the first poll that used it;
        # decision_t = the strategy's decision moment (LIT calc end, else the order step start), unix ms
        if w.get("poll_start") is not None:
            w["first_check_s"] = round((w["poll_start"] - w["close"]) / 1000, 3)
        w["decision_t"] = w.get("calc_end") or w.get("route_start")
        out.append(w)
    return out


def _ms(t):
    return int(float(t) * 1000) if t not in (None, "") else None


def distributions(wf: list) -> dict:
    out = {}
    for name, a, b, words in SEGMENTS:
        v = sorted(w[b] - w[a] for w in wf if w.get(a) is not None and w.get(b) is not None)
        out[name] = {"what": words, "n": len(v), "p50": pct(v, 50), "p95": pct(v, 95), "p99": pct(v, 99),
                     "max": v[-1] if v else None}
    return out


def integrity(rows: list) -> dict:
    k = lambda x: [r for r in rows if r.get("k") == x]
    return {"bars": len([r for r in k("bar") if not r.get("dup")]), "dups_dropped": len([r for r in k("bar") if r.get("dup")]),
            "revisions": len([r for r in k("bar") if r.get("rev")]), "lost_lines": sum(int(r.get("n") or 0) for r in k("gap")),
            "gaps": [(r.get("src"), r.get("run"), r.get("missing", [])[:10]) for r in k("gap")][:20],
            "stale_bars": len(k("stale")), "silent": len(k("silent")), "history_rewrites": len(k("hist")),
            "writer_starts": len(k("start")), "polls": len(k("poll")),
            "event_polls": len([r for r in k("poll") if r.get("why") == "event"])}


# ------------------------------------------------------------------------------------------- late holds from PC posts
ATLAS_WINDOWS = (   # second_model.json summaries: (member, ET start min, end min, no Mondays)
    ("MACD London", 2 * 60, 5 * 60, False), ("MACD NY", 9 * 60 + 30, 11 * 60, False),
    ("EMA London", 3 * 60, 9 * 60 + 30, True), ("S/R NY", 9 * 60 + 30, 12 * 60, False))


def _members_at(t: int) -> list:
    e = dt.datetime.fromtimestamp(t, ET)
    mod = e.hour * 60 + e.minute
    return [n for n, a, b, nomon in ATLAS_WINDOWS if a <= mod < b and not (nomon and e.weekday() == 0)]


def holds_from_posts(folder: str) -> list:
    """Every 'late' ATLAS hold the archived core posts carry (ab.h), once each, with the bot (re)starts around it."""
    holds, starts = {}, []
    for p in sorted(glob.glob(os.path.join(folder, "*.jsonl.gz"))):
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for ln in fh:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                m = r.get("msg") if isinstance(r.get("msg"), dict) else {}
                for h in ((m.get("ab") or {}).get("h") or []):
                    if isinstance(h, list) and len(h) >= 3 and str(h[2]).startswith("late"):
                        holds.setdefault(int(h[0]), str(h[2]))
                for ev in (((m.get("x") or {}).get("brd") or {}).get("ev") or []):
                    if isinstance(ev, list) and len(ev) >= 2 and ev[1] == "bot_started":
                        starts.append(int(ev[0]))
    out = []
    for t, why in sorted(holds.items()):
        try:
            age = int(why.split("checked ")[1].split(" s")[0])
        except (IndexError, ValueError):
            age = None
        st = [s for s in set(starts) if t - 60 <= s <= t + (age or 0) + 5]
        if st:
            cause = f"bot (re)started at {dt.datetime.fromtimestamp(min(st), ET):%H:%M:%S} ET: the first poll after the start"
        elif age is not None and age % 30 == 2:
            cause = (f"timer fingerprint: the first poll that saw the bar started at +{age} s = exactly a +2/+32 s slot after a "
                     "missed one; with a bar that lands within seconds this needs the poll(s) before it to run >= 30 s")
        else:
            cause = "a poll started off the +2/+32 s grid (a re-poll or a slow loop); needs the PC's waterfall to tell"
        mem = _members_at(t)
        out.append({"open_et": f"{dt.datetime.fromtimestamp(t, ET):%a %m-%d %H:%M}", "t": t, "age_s": age, "cause": cause,
                    "members_in_window": mem,
                    "could_be_a_trade": bool(mem),
                    "verdict": ("no ATLAS member trades at this time: harmless" if not mem else
                                "inside " + "/".join(mem) + ": a real trade only if the twin shows one (no MISSED alert came)")})
    return out


def _fmt_ms(v):
    return "-" if v is None else f"{v:,}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--log-dir", default=LOG_DIR)
    ap.add_argument("--days", type=int, default=1)
    ap.add_argument("--posts")
    ap.add_argument("--fills", action="store_true", help="join the broker path from engine.datapipe.day_fills (on the PC)")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    res = {}
    if a.posts:
        res["holds"] = holds_from_posts(a.posts)
        for h in res["holds"]:
            print(f"{h['open_et']} ET  age {h['age_s']} s  {h['verdict']}  | {h['cause']}")
    else:
        rows = load_rows(a.log_dir, a.days)
        fills = []
        if a.fills:
            try:
                from engine import datapipe
                for i in range(a.days):
                    day = (dt.datetime.now(ET) - dt.timedelta(days=i)).strftime("%Y-%m-%d")
                    fills += datapipe.day_fills(day)
            except Exception as e:
                print(f"fills not joined: {e.__class__.__name__}: {e}")
        wf = waterfall(rows, fills)
        res = {"integrity": integrity(rows), "distributions": distributions(wf), "events": wf[-50:]}
        print("integrity:", json.dumps(res["integrity"]))
        print(f"{'segment':<14}{'n':>6}{'p50 ms':>10}{'p95 ms':>10}{'p99 ms':>10}{'max ms':>11}  what")
        for k, d in res["distributions"].items():
            print(f"{k:<14}{d['n']:>6}{_fmt_ms(d['p50']):>10}{_fmt_ms(d['p95']):>10}{_fmt_ms(d['p99']):>10}{_fmt_ms(d['max']):>11}  {d['what']}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
