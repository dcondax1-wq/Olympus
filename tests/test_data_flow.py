"""DATA FLOW guard (day-1220-dataflow, owner 12-20: "Make sure all data is getting to the right spots"). ~20 s, no network.
  a. every file the JARVIS brain loads (tools/web_public/jarvis/connect.js FILES) exists in tools/web_public/
  b. every data file a page loads has a row in docs/DATA_FLOW.md with a builder (or a HAND note), and the generated section is current
     (python -X utf8 tools/data_flow.py --write after adding a page's data file / a builder; other column changes are only a note)
  c. the hand-written main feeds name the trades / hubs / vault / order-flow paths and the runners
  d. tools/live_trades.stale_days / fetch_days / pc_fills: a missing, mid-session or fill-less day is asked from the PC again (a test double)
    python -X utf8 -m tests.test_data_flow
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import data_flow as DF  # noqa: E402
from tools import live_trades as LT  # noqa: E402

RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:900]}"))


def guard():
    F = DF.connect_files()
    miss = [p for p in F.values() if not os.path.exists(os.path.join(DF.WEB, p))]
    check("a. connect.js FILES: every file JARVIS loads exists in tools/web_public", F and not miss, miss or F)
    R, other = DF.rows()
    doc = open(DF.DOC, encoding="utf-8").read()
    rows = {ln.split("|")[1].strip().strip("`") for ln in doc.splitlines() if ln.startswith("| `")}
    norow = [r["file"] for r in R if r["file"] not in rows]
    check("b. every data file a page or connect.js loads has a row in docs/DATA_FLOW.md (run tools/data_flow.py --write)", not norow, norow[:20])
    check("b. ... and a builder (or a HAND note in tools/data_flow.py)", not DF.missing(R), DF.missing(R)[:20])
    if DF.render(doc, DF.table(R, other)) != doc:      # pages / readers / runners move at every landing: a note, never a failure
        print("[NOTE] docs/DATA_FLOW.md's generated section has moved (readers / runners): python -X utf8 tools/data_flow.py --write")
    hand = doc[:doc.index(DF.BEGIN)]
    need = ["trading/trades.json", "nq/hubs/", "orderflow.json", "of-store", "ofgitpush --signin", "vault/ZEUS Brain", "status_feed.json",
            "research/runner/JOBS.md", "tools/hubs/nightly.py", "GitHub Actions", "tools/live_trades.fetch_days", "max age"]
    check("c. the main feeds table names trades / hubs / order flow (+ the owner's step) / vault / PC post / every runner",
          all(n in hand for n in need), [n for n in need if n not in hand])


def stale():
    import datetime as dt
    from zoneinfo import ZoneInfo
    now = dt.datetime(2026, 12, 20, 10, 0, tzinfo=ZoneInfo("America/New_York")).timestamp()       # Sunday
    check("d. finished_sessions on Sunday 12-20 = Mon 12-14 .. Fri 12-18", LT.finished_sessions(now) == ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"],
          LT.finished_sessions(now))
    fri = dt.datetime(2026, 12, 18, 16, 0, tzinfo=ZoneInfo("America/New_York")).timestamp()
    check("d. at Fri 16:00 ET the session is not finished (Fri not counted until 17:05)", LT.finished_sessions(fri)[-1] == "2026-12-17", LT.finished_sessions(fri))

    def row(acct, side, t, **k):
        return {"src": "main", "bot": "zlarior", "acct": acct, "mode": "live", "side": side, "entry_t": t, "qty": 1, "result": {"ok": True}, **k}
    t17 = int(dt.datetime(2026, 12, 17, 2, 0, tzinfo=ZoneInfo("America/New_York")).timestamp())
    full = [row("zlarior", "sell", t17, entry=26000, stop=26050, target=25800), row("zlarior", "exit", t17, reason="STOP", pnl=-98.9, exit_t=t17 + 4740)]
    with tempfile.TemporaryDirectory() as td:
        def day(d, rows, partial=False):
            os.makedirs(os.path.join(td, d), exist_ok=True)
            open(os.path.join(td, d, "trades.jsonl.gz"), "wb").write(gzip.compress("\n".join(json.dumps(r) for r in rows).encode()))
            json.dump({"day": d, "partial": partial}, open(os.path.join(td, d, "manifest.json"), "w"))
        for d in ("2026-12-14", "2026-12-15", "2026-12-16", "2026-12-18"):
            day(d, [])
        day("2026-12-17", [], partial=True)
        check("d. a day folder packed mid-session (manifest partial) is stale", LT.stale_days(td, now) == ["2026-12-17"], LT.stale_days(td, now))
        day("2026-12-17", [])
        fills = {("z50k", "2026-12-17"), ("rapid25", "2026-12-15")}
        check("d. a finished day whose folder lacks the fill the PC reports (Zlarior 50K on 12-17) is stale; a Rapid keep-alive fill is not a bot day",
              LT.stale_days(td, now, fills) == ["2026-12-17"] and LT.stale_days(td, now) == [], LT.stale_days(td, now, fills))
        asked = []

        def ask(since, od, w):
            asked.append(since)
            day("2026-12-17", full)
            return 0, "Received 1 day(s) 2026-12-17 .. 2026-12-17"
        ok, note = LT.fetch_days(out_dir=td, now=now, fills=fills, ask=ask)
        check("d. fetch_days asks the PC ONCE from the oldest stale day and the folder is then complete (the 12-17 stop-out loads)",
              ok and asked == ["2026-12-17"] and "now complete" in note and any(t["day"] == "2026-12-17" and t["usd"] == -98.9 for t in LT.load(td)), (ok, asked, note))
        asked.clear()
        ok2, note2 = LT.fetch_days(out_dir=td, now=now, fills=fills, ask=ask)
        check("d. nothing stale -> nothing asked", ok2 and asked == [] and "complete" in note2, (asked, note2))
        import shutil
        shutil.rmtree(os.path.join(td, "2026-12-16"))
        ok3, note3 = LT.fetch_days(out_dir=td, now=now, ask=lambda s, o, w: (1, "No answer from the PC in 9 min."))
        check("d. a missing day the PC does not answer: not ok, the note says which day is still stale", not ok3 and "still stale: 2026-12-16" in note3, note3)
    post = {"k7": {"a": [{"id": "mffu50k_eval", "lf": "2026-12-17", "base": "fill"}, {"id": "rapid", "lf": "2026-12-15"}]},
            "x": {"mf": {"a": [{"id": "b25k_2", "lt": "2026-12-17"}]}}}
    check("d. pc_fills reads the PC post's last fill days (k7 lf, ext mf lt) as account keys, never the PC slot ids",
          LT.pc_fills(post) == {("z50k", "2026-12-17"), ("rapid25", "2026-12-15"), ("z25k2", "2026-12-17")} and LT.pc_fills(None) == set(), LT.pc_fills(post))


if __name__ == "__main__":
    stale()
    guard()
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    sys.exit(0 if ok == n else 1)
