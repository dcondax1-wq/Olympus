"""Pre-session day plan refresh (e5-presession 2026-12-02, tools/hubs/presession.py). Offline fixtures + a fake build:
  a. chart-post bars join data/NQ_5m.csv only AFTER its last bar and only on the anchor contract (next contract left out, said)
  b. the plan is built as of today's cut (01:55 / 09:25 ET; weekend -> Friday), dayplan.json + index asof written atomically,
     'fresh' says how far the bars went and when the plan fell back to an earlier cut
  c. a failing build leaves dayplan.json byte for byte; never raises
  d. it can never touch trading: no bot / NinjaTrader / server import, no control/, command.json, live_model; writes only the hub
     files; running it imports no engine.live / engine.ninjatrader / server module

  python -X utf8 -m tests.test_hubs_presession        # ~2 s
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.hubs import presession as PS  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def t(day, hh, mm=0):
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hh, mm), ET).timestamp())


def fixture(tmp):
    d = os.path.join(tmp, "data")
    os.makedirs(os.path.join(d, "pc_live"))
    json.dump({"sym": "NQ", "anchor": "NQZ26", "rolls": []}, open(os.path.join(d, "NQ_rolls.json"), "w"))
    last = t("2026-12-02", 16, 55)
    with open(os.path.join(d, "NQ_5m.csv"), "w") as fh:
        fh.write("time,open,high,low,close,volume\n")
        for i in range(12):
            x = last - (11 - i) * 300
            fh.write(f"{x},21000,21001,20999,21000.5,10\n")
    with open(os.path.join(d, "pc_live", "NQ_5m.csv"), "w") as fh:
        fh.write("time,open,high,low,close,sym\n")
        fh.write(f"{last},1,1,1,1,MNQ 12-26\n")                               # same bar: the data/ one wins
        for i in range(1, 100):
            fh.write(f"{t('2026-12-02', 18) + (i - 1) * 300},21010,21012,21008,21011,MNQ 12-26\n")
        fh.write(f"{t('2026-12-03', 2)},99999,99999,99999,99999,MNQ 03-27\n")   # next contract: never mixed in
    hd = os.path.join(tmp, "hubs")
    os.makedirs(hd)
    json.dump({"hubs": ["dayplan"], "asof": "old", "nightly": {"ok": True}}, open(os.path.join(hd, "index.json"), "w"))
    open(os.path.join(hd, "dayplan.json"), "w").write('{"id": "dayplan", "old": true}\n')
    return d, hd


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="presession_")
    try:
        d, hd = fixture(tmp)
        notes = []
        b = PS.merged_bars(d, notes)
        check("a. chart-post bars join after data/'s last bar only (data/ wins its own bar)",
              len(b) == 12 + 99 and float(b[b["time"] == t("2026-12-02", 16, 55)]["close"].iloc[0]) == 21000.5, (len(b), notes))
        check("a. a bar on the next contract (03-27 vs anchor Z26) is left out, said why",
              b["close"].max() < 99999 and any("another contract" in n for n in notes), notes)
        check("b. cut times: 01:55 / 09:25 ET today; Saturday -> Friday",
              PS.cut_time("london", t("2026-12-03", 2, 12)) == dt.datetime(2026, 12, 3, 1, 55, tzinfo=ET)
              and PS.cut_time("ny", t("2026-12-05", 10)).date() == dt.date(2026, 12, 4))
        seen = {}

        def fake_build(asof, bars=None):
            seen.update(asof=asof, n=len(bars))
            return {"id": "dayplan", "today": [{"k": "x"}], "plan": {"day": "2026-12-03", "cut": "01:55 ET (London)"}}
        now = t("2026-12-03", 2, 12)
        r = PS.run("london", pull=True, now=now, data_dir=d, hubs_dir=hd, build_fn=fake_build,
                   pull_fn=lambda dd: {"notes": ["chart posts: 3 signed post(s)"]}, say=lambda *a: None)
        hub = json.load(open(os.path.join(hd, "dayplan.json")))
        ix = json.load(open(os.path.join(hd, "index.json")))
        check("b. built as of today's 01:55 ET with the merged bars", r["ok"] and seen["asof"] == dt.datetime(2026, 12, 3, 1, 55, tzinfo=ET)
              and seen["n"] == 111, (r, seen))
        check("b. dayplan.json written with 'fresh' (wanted + how far the bars went), no fallback note",
              hub["fresh"]["wanted"] == "2026-12-03 01:55 ET" and hub["fresh"]["bars_to"] == "2026-12-03 01:55 ET"
              and "note" not in hub["fresh"], hub.get("fresh"))
        check("b. index.json: only asof changes (hubs list + nightly kept)", ix["hubs"] == ["dayplan"] and ix["nightly"] == {"ok": True}
              and ix["asof"].startswith("2026-12-03T02:12"), ix)

        def short_build(asof, bars=None):
            return {"id": "dayplan", "today": [{"k": "x"}], "plan": {"day": "2026-12-02", "cut": "09:25 ET (NY)"}}
        r = PS.run("ny", pull=False, now=t("2026-12-03", 9, 27), data_dir=d, hubs_dir=hd, build_fn=short_build, say=lambda *a: None)
        hub = json.load(open(os.path.join(hd, "dayplan.json")))
        check("b. bars too short for the wanted cut: the hub says so plainly", "not enough for the Thu 03 Dec 09:25 ET plan" in hub["fresh"].get("note", ""),
              hub.get("fresh"))
        before = open(os.path.join(hd, "dayplan.json"), "rb").read()

        def boom(asof, bars=None):
            raise RuntimeError("model broke")
        r = PS.run("ny", pull=False, now=now, data_dir=d, hubs_dir=hd, build_fn=boom, say=lambda *a: None)
        check("c. a failing build: dayplan.json byte for byte, ok False, never raises",
              not r["ok"] and open(os.path.join(hd, "dayplan.json"), "rb").read() == before and "left as it was" in r["notes"][-1], r)
        r = PS.run("ny", pull=False, now=now, data_dir=d, hubs_dir=hd, build_fn=lambda a, bars=None: {"id": "x"}, say=lambda *a: None)
        check("c. an unusable plan is not written", not r["ok"] and open(os.path.join(hd, "dayplan.json"), "rb").read() == before, r)
        src = open(os.path.join(ROOT, "tools", "hubs", "presession.py"), encoding="utf-8").read()
        body = "\n".join(ln for ln in src.split('"""', 2)[2].splitlines() if not ln.lstrip().startswith("#"))
        bad = [w for w in ("control/", "command.json", "live_model", "ninjatrader", "import server", "engine.live", "from engine",
                           "import engine", "post_request", "arm") if re.search(r"\b" + re.escape(w), body)]
        check("d. static: no bot / NinjaTrader / server / control / live_model / ntfy ask in presession.py", not bad, bad)
        check("d. static: writes only through _write_atomic (dayplan.json + index.json)", body.count('open(tmp, "w"') == 1
              and len(re.findall(r'open\([^)]*"w', body)) == 1)
        before_mods = set(sys.modules)
        PS.run("ny", pull=False, now=now, data_dir=d, hubs_dir=hd, build_fn=fake_build, say=lambda *a: None)
        new = {m for m in set(sys.modules) - before_mods if m.startswith(("engine.live", "engine.ninjatrader", "engine.lit_live", "server",
                                                                          "engine.second", "engine.account_b"))}
        check("d. a run imports no bot module", not new and not any(m in sys.modules for m in ("engine.live", "engine.ninjatrader", "server")),
              sorted(new))
        dp = sys.modules.get("tools.data_pull")
        check("d. the only network read is the chart posts (data_pull.pull_live, GET); the PC is never asked anything",
              "pull_live" in body and "latest(" not in body and dp is not None)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
