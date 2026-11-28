"""day-answerfix 2026-11-28: the PC went SILENT on ntfy (status posts AND the data answers) from 08:00 UTC Saturday until the next
00:00 UTC reset. ntfy.sh gives this PC 250 messages a UTC day; the backfill (engine/ofbackfill.budget) spends what ntfy says is left
minus a PROJECTION of the PC's own posts. The old projection floor (MIN_RATE 4/h, defaults 5-5.8/h outside the session) was far below
the real rate (~210+ a day = ~9/h: core + ext + bars + pulses + the other programs), so a night of backfill asks spent the day.
  a. reproduction: one UTC Saturday, the PC really posts 10/h, the cloud asks for backfill pages every hour 00:00-08:00 UTC ->
     with the OLD constants the 250 run out before the reset (status silent); with the new ones the status keeps its day
  b. the data channel's health rides the status CORE ("df": engine/datafeed.tiny), small, scrubbed
    python -X utf8 -m tests.test_answerfix
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
ET = ZoneInfo("America/New_York")
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"), flush=True)


def day_sim(BF, real_rate=10.0, asks=range(0, 9), limit=250):
    """One UTC day (Sat 2026-11-28): the PC's own posts at real_rate an hour; a backfill ask at each hour in `asks` takes the pages
    budget() allows (each page = 1 message). Returns (hour the count hit the limit or None, pages sent)."""
    t0 = int(dt.datetime(2026, 11, 28, 0, 0, tzinfo=dt.timezone.utc).timestamp())
    reset = t0 + 86400
    used, pages, st, out_at = 0.0, 0, {"bf_sent": []}, None
    for h in range(24):
        now = t0 + h * 3600
        if h in asks:
            q = {"remaining": int(limit - used), "used": int(used), "limit": limit, "reset_at": reset, "att_left": 20_900_000,
                 "att_file": 2_097_152}
            b = BF.budget(now, q, st, 1_850_000, want=BF.MAX_PAGES)
            n = b["pages"]
            used += n
            pages += n
            st["bf_sent"] += [{"utc": "2026-11-28", "t": now}] * n
        used += real_rate
        if used >= limit and out_at is None:
            out_at = h + 1
    return out_at, pages


def main():
    from engine import ofbackfill as BF, datafeed as DF
    import pc_report as PR
    # ---- a. the reproduction
    keep = (BF.MIN_RATE, BF.ALERT_RESERVE, BF.DAY_MAX)
    BF.MIN_RATE, BF.ALERT_RESERVE, BF.DAY_MAX = 4.0, 25, 60           # the constants the PC ran on Nov 27-28
    old_out, old_pages = day_sim(BF)
    BF.MIN_RATE, BF.ALERT_RESERVE, BF.DAY_MAX = keep
    new_out, new_pages = day_sim(BF)
    check(f"a. OLD constants: a night of backfill asks spends the PC's 250 before the reset (out after hour {old_out}, {old_pages} pages)",
          old_out is not None and old_out < 24, (old_out, old_pages))
    check(f"a. NEW constants: the status keeps its whole UTC day ({new_pages} pages fit, never out)", new_out is None, (new_out, new_pages))
    quiet_out, quiet_pages = day_sim(BF, real_rate=5.0)
    check(f"a. a quiet day (5/h real) still lets pages go ({quiet_pages}) and the status keeps its day", quiet_out is None and quiet_pages >= 1,
          (quiet_out, quiet_pages))
    check("a. constants: MIN_RATE >= 9/h, ALERT_RESERVE >= 40, DAY_MAX <= 30", BF.MIN_RATE >= 9 and BF.ALERT_RESERVE >= 40 and BF.DAY_MAX <= 30)
    # ---- b. the diagnostic in the status core
    with tempfile.TemporaryDirectory() as td:
        check("b. no feed state -> no df block", DF.tiny(td) is None)
        json.dump({"last_poll": {"t": 1795872800, "ok": True, "n": 2}, "held_why": "answered a few minutes ago",
                   "last_error": {"t": 1795872000, "req": "x", "why": "HTTP 429 C:\\Users\\Owner Name\\olympus\\x acct MFFU12345678"},
                   "last_sent_t": 1795800000, "bf_sample": {"t": 1, "used": 250, "reset_at": 1795910400}},
                  open(os.path.join(td, "state.json"), "w"))
        json.dump({"pid": 999999, "t": int(time.time()) - 100, "req": "bfa1b20668"}, open(os.path.join(td, "running.json"), "w"))
        t = DF.tiny(td)
        raw = json.dumps(t, separators=(",", ":"))
        check("b. df: last poll, held why, last error, last answer, running child, ntfy's own count", t and t["p"][1] == 1 and t["h"]
              and t["e"][1].startswith("HTTP 429") and t["s"] and t["r"][0] == "bfa1b20668" and t["nu"][0] == 250, t)
        check("b. df is small (<= 240 B) and carries no path / name", len(raw) <= 240 and "Owner" not in raw and "Users" not in raw, raw)
        out = PR.full({"t": int(time.time()), "df_work": td})
        core, ext = PR.split(out)
        check("b. df rides the CORE (every 15-min post), not an ext", core.get("df") == t and not any("df" in (e.get("x") or {}) for e in ext),
              (core.get("df"), [list((e.get("x") or {})) for e in ext]))
        base = dict(core, accounts=[{"name": "acct", "pad": ""}])      # red team #48: a core just over the cap because of df
        room = PR.MAX_STATUS_BYTES - PR._size(base) + 10
        base["accounts"][0]["pad"] = "x" * max(0, room)
        fit = PR._fit_core(json.loads(json.dumps(base)), PR.MAX_STATUS_BYTES)
        check("b. rt: a core over the cap drops df first and keeps the accounts block", "df" not in fit and "accounts" in fit
              and PR._size(fit) <= PR.MAX_STATUS_BYTES, (list(fit), PR._size(base)))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
