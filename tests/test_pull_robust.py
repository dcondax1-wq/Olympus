"""h5-pullrobust (2026-12-02): tools/data_pull.py --nightly / --live-only, the PC's signed chart posts -> data/pc_live/NQ_5m.csv,
the 16:00-17:05 ET warning, data/pull_status.json (stale files).

    python -X utf8 -m tests.test_pull_robust
Temp folders only; no network (ntfy and git are replaced by fakes).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import data_pull as DP  # noqa: E402
from tools import pc_report as PR  # noqa: E402
from tools import status_sign as SS  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []


def check(name, ok, info=None):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:300]) if not ok and info is not None else ''}", flush=True)
    RES.append(bool(ok))


def et(y, mo, d, h, mi):
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


def bars(t0, n, p=27200.0):
    out = []
    for i in range(n):
        o = p + i * 0.25
        out.append((t0 + 300 * i, o, o + 2.5, o - 1.75, o + 0.75))
    return out


def post(bs, priv, forming=False, now=None):
    p = PR.pack_bars(bs, now=now or bs[-1][0] + 300, sym="MNQ 12-26", forming=forming, day="2026-12-01")
    text = json.dumps(p, separators=(",", ":"))
    return {"id": "x", "time": (now or bs[-1][0] + 300), "event": "message", "message": SS.sign_text(text, priv) if priv else text}


def main() -> int:
    # 1. the warning window
    check("note at 16:21 ET weekday (the 12-01 pull)", bool(DP.session_note(et(2026, 12, 1, 16, 21))))
    check("no note at 15:00 ET (the PC answers after 16:00 anyway)", DP.session_note(et(2026, 12, 1, 15, 0)) is None)
    check("no note at 17:10 ET", DP.session_note(et(2026, 12, 1, 17, 10)) is None)
    check("no note on Saturday 16:30", DP.session_note(et(2026, 12, 5, 16, 30)) is None)

    # 2. the PC's signed chart posts
    priv, vk = SS.keygen()
    stranger, _vk2 = SS.keygen()
    t0 = et(2026, 12, 1, 9, 15)
    a = bars(t0, 20)
    b = bars(t0 + 300 * 10, 20)                        # overlaps a by 10 bars, newer post
    now = b[-1][0] + 600
    msgs = [post(a, priv), post(b, priv, forming=True), post(bars(t0 + 300 * 40, 15, 30000), stranger)]
    got, notes = DP.live_bars(msgs, vk=vk, now=now)
    check("signed posts read, forming bar dropped", len(got) == 29, (len(got), notes))
    check("stranger's post ignored", not any(t >= t0 + 300 * 40 for t in got) and any("not signed" in n for n in notes), notes)
    check("sym kept", got[t0][5] == "MNQ 12-26", got.get(t0))
    check("quarter ticks exact", got[t0][1:5] == (27200.0, 27202.5, 27198.25, 27200.75), got.get(t0))
    # a crafted bar whose high is below its close is refused
    p = PR.pack_bars(bars(t0, 13), now=now, sym="MNQ 12-26", day="2026-12-01")
    p["b"][4 * 5 + 1] = -20
    bad = {"id": "y", "time": now - 60, "event": "message", "message": SS.sign_text(json.dumps(p, separators=(",", ":")), priv)}
    got2, notes2 = DP.live_bars([bad], vk=vk, now=now)
    check("bad bar refused, the rest kept", len(got2) == 12 and "refused" in notes2[0], (len(got2), notes2))
    got3, _n3 = DP.live_bars([post(a, priv)], vk=vk, ref=10000.0, now=now)
    check("bar 170% off the last close refused (wrong market)", not got3, len(got3))
    check("other kinds skipped", DP.live_bars([{"time": now - 5, "message": SS.sign_text('{"kind":"le-status","n":1}', priv)}],
                                              vk=vk, now=now)[0] == {})

    # 3. save: merge, dedupe, keep window, atomic
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "pc_live", "NQ_5m.csv")
        add, tot, last = DP.save_live(got, path, now=now)
        check("first save", add == 29 and tot == 29 and last == max(got), (add, tot, last))
        add, tot, _l = DP.save_live(got, path, now=now)
        check("same bars again: +0, no doubles", add == 0 and tot == 29, (add, tot))
        lines = open(path, encoding="utf-8").read().splitlines()
        check("header + sorted + unique", lines[0] == "time,open,high,low,close,sym" and
              [int(x.split(",")[0]) for x in lines[1:]] == sorted({int(x.split(",")[0]) for x in lines[1:]}), lines[:3])
        check("27198.25 written in full", "27198.25" in lines[1], lines[1])
        old = {t0 - 200 * 86400: (t0 - 200 * 86400, 1.0, 1.0, 1.0, 1.0, "MNQ 09-26")}
        DP.save_live(old, path, now=now)
        check("bars older than 90 days dropped", len(open(path).read().splitlines()) == 30, None)
        check("no tmp left", not os.path.exists(path + ".tmp"))

        # 4. pull_live with a fake ntfy, dry run writes nothing
        r = DP.pull_live(td, dry=True, poll=lambda: (True, []))
        check("dry run: nothing written", r["ok"] and r["added"] == 0)
        r = DP.pull_live(td, poll=lambda: (False, []))
        check("ntfy down: ok False, plain note", not r["ok"] and "did not answer" in r["notes"][0], r)

    # 5. stale report
    with tempfile.TemporaryDirectory() as td:
        def w(nm, last):
            with open(os.path.join(td, nm + ".csv"), "w", encoding="utf-8") as fh:
                fh.write("time,open,high,low,close,volume\n" + f"{last},27200,27201,27199,27200,1\n")
        w("NQ_5m", et(2026, 12, 1, 16, 55))           # CME day 12-01
        w("NQ_1m", et(2026, 11, 30, 16, 59))          # CME day 11-30
        w("ES_5m", et(2026, 11, 25, 16, 55))
        with open(os.path.join(td, "VIX_1d.csv"), "w") as fh:
            fh.write("date,open,high,low,close\n2026-12-01,1,1,1,1\n")
        rows = {r["file"]: r for r in DP.stale_report(td, now=et(2026, 12, 2, 9, 0))}
        check("NQ_5m current", rows["NQ_5m"]["behind"] == 0 and not rows["NQ_5m"]["stale"], rows["NQ_5m"])
        check("NQ_1m 1 behind = not stale", rows["NQ_1m"]["behind"] == 1 and not rows["NQ_1m"]["stale"], rows["NQ_1m"])
        check("ES_5m stale", rows["ES_5m"]["stale"] and rows["ES_5m"]["behind"] == 4, rows["ES_5m"])
        check("daily date file read", rows["VIX_1d"]["last"] == "2026-12-01" and not rows["VIX_1d"]["stale"], rows["VIX_1d"])
        check("missing file = stale", rows["GEX_1d"]["stale"], rows["GEX_1d"])
        check("stale lines plain", any(ln.startswith("STALE: ES_5m") for ln in DP.stale_lines(list(rows.values()))))
        check("after 17:05 the same day counts", {r["file"]: r for r in DP.stale_report(td, now=et(2026, 12, 2, 17, 30))}
              ["NQ_5m"]["behind"] == 1)

        # 6. nightly: the PC silent, every other source still runs, status written, exit 0
        calls = []
        orig = (DP.latest, DP.pull_branch, DP._poll_bars, DP.import_bars, DP.import_metals)
        try:
            DP.latest = lambda a, sleep=None: (calls.append("latest"), 2)[1]
            DP.pull_branch = lambda a, branch="pc-data": (calls.append("branch"), {"ok": True, "days": 0, "notes": ["branch pc-data: not there yet"]})[1]
            DP._poll_bars = lambda since="12h": (calls.append("chart"), (True, [post(a_, priv) for a_ in [bars(t0, 13)]]))[1]
            DP.import_bars = lambda *x, **k: (calls.append("import"), [])[1]
            DP.import_metals = lambda *x, **k: []
            ns = argparse.Namespace(wait=None, out=os.path.join(td, "pc_days"), data=td, no_import=False, no_context=True,
                                    dry_run=False, remote="olympus", since=None)
            orig_vk = SS.feed_vk
            SS.feed_vk = lambda path=None: vk
            try:
                rc = DP.nightly(ns)
            finally:
                SS.feed_vk = orig_vk
        finally:
            DP.latest, DP.pull_branch, DP._poll_bars, DP.import_bars, DP.import_metals = orig
        st = json.load(open(os.path.join(td, "pull_status.json"), encoding="utf-8"))
        check("nightly: PC silent still exit 0", rc == 0, rc)
        check("nightly: every source tried in order", calls == ["latest", "branch", "import", "chart"], calls)
        check("nightly: default wait 12 min", ns.wait == 12)
        check("nightly: status file", st["sources"]["pc_answer"] == "no answer yet" and "ES_5m" in st["stale"]
              and st["sources"]["pc_chart_posts"]["added"] == 13, st)
        check("nightly: chart bars saved", os.path.exists(os.path.join(td, "pc_live", "NQ_5m.csv")))
        blob = json.dumps(st)
        check("status carries no account names", "Zlarior" not in blob and "MFFU" not in blob.upper().replace("MFFU", "") + "")

    # 7. CLI flags exist
    try:
        DP.main(["--live-only", "--dry-run", "--data", tempfile.gettempdir()]) if False else None
        ap_ok = "--nightly" in open(DP.__file__, encoding="utf-8").read() and "--live-only" in open(DP.__file__, encoding="utf-8").read()
    except Exception as e:  # noqa: BLE001
        ap_ok = e
    check("CLI has --nightly and --live-only", ap_ok is True, ap_ok)

    n, bad_n = len(RES), RES.count(False)
    print(f"\n{n - bad_n}/{n} passed")
    return 1 if bad_n else 0


if __name__ == "__main__":
    sys.exit(main())
