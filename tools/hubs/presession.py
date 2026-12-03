"""Pre-session day plan refresh (e5-presession 2026-12-02): the dayplan hub rebuilt for London (01:55 ET) and NY (09:25 ET).

    python -X utf8 tools/hubs/presession.py --cut london     cloud, 02:12 ET weekdays (after the PC's first candle post, 01:50+)
    python -X utf8 tools/hubs/presession.py --cut ny         cloud, 09:27 ET weekdays
    python -X utf8 tools/hubs/presession.py --cut ny --no-pull --print

WHERE IT RUNS, and why (decided 2026-12-02): in the CLOUD, never on the trading PC. The PC already sends what the plan needs: its
signed hourly "le-bars" chart posts (tools/pc_report.py, NQ/MNQ 5m, 01:50-16:10 ET, up to 180 bars = the whole overnight). So the
refresh needs no new code, process, schedule or CPU on the PC: nothing can slow, stall or touch the live loop. The plan only uses
OHLC (no volume), so the chart posts are enough. Cost: the posts are hourly, so the NY plan may see bars to ~08:30-09:10, not 09:25;
`fresh.bars_to` says how far the bars went and the hub says plainly when it fell back to the London cut.

Steps: (1) the chart posts -> data/pc_live/NQ_5m.csv (tools/data_pull.pull_live: signed by the PC's pinned key, closed bars only);
(2) data/NQ_5m.csv + the pc_live bars after its last bar, ONLY when the chart contract is the roll file's anchor (Z26 now; a chart
on the next contract is left out, never mixed); (3) tools/hubs/build_dayplan.build(asof = today's cut, bars = that frame);
(4) nq/hubs/dayplan.json (atomic; a failed build keeps the old file) + index.json's asof. Read-only on trading: it imports no bot
module and writes only data/pc_live/NQ_5m.csv and those two hub files (tests/test_hubs_presession.py checks it).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)
DATA = os.path.join(ROOT, "data")
HUBS_DIR = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
ET = ZoneInfo("America/New_York")
CUTS = {"london": (1, 55), "ny": (9, 25)}


def cut_time(cut: str, now=None) -> dt.datetime:
    """Today's cut (ET); on a weekend the last weekday's."""
    e = dt.datetime.fromtimestamp(now if now is not None else time.time(), ET)
    d = e.date()
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    hh, mm = CUTS[cut]
    return dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=ET)


def merged_bars(data_dir: str = DATA, notes: list | None = None):
    """data/NQ_5m.csv (OHLC) + data/pc_live/NQ_5m.csv bars after its last bar, only on the anchor contract."""
    import pandas as pd
    from tools import data_pull as P
    notes = notes if notes is not None else []
    b = pd.read_csv(os.path.join(data_dir, "NQ_5m.csv"))[["time", "open", "high", "low", "close"]].dropna()
    last = int(b["time"].max()) if len(b) else 0
    lp = os.path.join(data_dir, "pc_live", "NQ_5m.csv")
    if not os.path.exists(lp):
        notes.append("no PC chart posts on file (data/pc_live/NQ_5m.csv)")
        return b.sort_values("time").reset_index(drop=True)
    lv = pd.read_csv(lp)
    anchor = P.anchor_code("NQ", data_dir)
    codes = lv["sym"].astype(str).map(P._contract_code)
    keep = (lv["time"] > last) & ((codes == anchor) if anchor else codes.notna())
    off = int(((lv["time"] > last) & ~keep).sum())
    if off:
        notes.append(f"{off} chart-post bar(s) on another contract than {anchor or 'the anchor'} left out (record the roll first)")
    add = lv[keep][["time", "open", "high", "low", "close"]]
    notes.append(f"+{len(add)} PC chart-post bar(s) after data/NQ_5m.csv")
    out = pd.concat([b, add]).sort_values("time").drop_duplicates("time", keep="first").reset_index(drop=True)
    return out


def _write_atomic(path: str, text: str):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def run(cut: str, pull: bool = True, now=None, data_dir: str = DATA, hubs_dir: str = HUBS_DIR, build_fn=None, pull_fn=None,
        say=print) -> dict:
    """-> {"ok", "cut", "got", "bars_to", "notes"}. Never raises; a failed build leaves dayplan.json as it was."""
    notes: list = []
    res = {"ok": False, "cut": cut, "notes": notes}
    try:
        if pull:
            try:
                from tools import data_pull as P
                r = (pull_fn or P.pull_live)(data_dir)
                notes += list(r.get("notes") or [])
            except Exception as e:  # noqa: BLE001
                notes.append(f"chart posts not read ({e.__class__.__name__})")
        want = cut_time(cut, now)
        bars = merged_bars(data_dir, notes)
        if build_fn is None:
            import build_dayplan as B
            build_fn = B.build
        hub = build_fn(want, bars=bars)
        upto = bars[bars["time"] + 300 <= want.timestamp()]
        bars_to = dt.datetime.fromtimestamp(int(upto["time"].max()) + 300, ET).strftime("%Y-%m-%d %H:%M ET") if len(upto) else None
        got = (hub.get("plan") or {}).get("cut") or ""
        wanted = f"{want:%H:%M} ET"
        hub["fresh"] = {"wanted": f"{want:%Y-%m-%d} {wanted}", "bars_to": bars_to, "src": "PC chart posts (tools/hubs/presession.py)"}
        pday = str((hub.get("plan") or {}).get("day") or "")
        if not got.startswith(wanted) or pday != want.date().isoformat():
            hub["fresh"]["note"] = (f"bars reach {bars_to}: not enough for the {want:%a %d %b} {wanted} plan, so this is the "
                                    f"{pday} {got or 'older'} plan")
            hub["headline"] = f"Not refreshed for {want:%a} {wanted} yet (PC bars to {bars_to}). " + str(hub.get("headline") or "")
        if not isinstance(hub, dict) or hub.get("id") != "dayplan" or not hub.get("today"):
            raise ValueError("build gave no usable plan")
        s = json.dumps(hub, indent=1, ensure_ascii=False)
        if len(s.encode()) > 40_000:
            s = json.dumps(hub, separators=(",", ":"), ensure_ascii=False)
        _write_atomic(os.path.join(hubs_dir, "dayplan.json"), s + "\n")
        ip = os.path.join(hubs_dir, "index.json")
        try:
            with open(ip, encoding="utf-8") as fh:
                ix = json.load(fh)
            ix["asof"] = dt.datetime.now(ET).isoformat(timespec="seconds") if now is None else \
                dt.datetime.fromtimestamp(now, ET).isoformat(timespec="seconds")
            _write_atomic(ip, json.dumps(ix, indent=1) + "\n")
        except (OSError, ValueError):
            notes.append("index.json not updated (missing / unreadable)")
        res.update(ok=True, got=got, bars_to=bars_to)
        say(f"dayplan {cut}: {got} plan, bars to {bars_to} -> nq/hubs/dayplan.json")
    except Exception as e:  # noqa: BLE001
        notes.append(f"build failed ({e.__class__.__name__}: {str(e)[:100]}): dayplan.json left as it was")
        say(notes[-1])
    for n in notes:
        say("  " + n)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="pre-session day plan refresh (London 01:55 / NY 09:25 ET), cloud only")
    ap.add_argument("--cut", choices=sorted(CUTS), required=True)
    ap.add_argument("--no-pull", action="store_true")
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args(argv)
    r = run(a.cut, pull=not a.no_pull)
    if a.print:
        print(json.dumps(r, indent=1))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
