#!/usr/bin/env python3
"""THE one command: python tools/shadow/run_daily.py   (after the close; safe any time, any number of times)
1) shadow.daily  : append newly CLOSED hypothetical trades   2) shadow_report : SCORECARD.md + phone_card.json + decide.json
3) shadow_learn  : monthly (skips itself if already run this month).  All output goes to data/shadow/ (PC-local, git-ignored).
Read only research: no orders, no accounts, no live code. Paper only.

tick() is the pc_report.after_run hook (like handclose_cost.tick): throttled, never raises, never blocks the bot
(the run itself is a detached child process), and only starts after 16:30 ET on a weekday, once per ET date."""
import datetime as dt, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)


def main() -> int:
    import shadow, shadow_report, shadow_learn
    shadow.daily(); shadow_report.build(); shadow_learn.run(); shadow_report.build(quiet=True)
    return 0


def tick(now=None, root: str = ROOT, popen=None) -> dict:
    """At most every 30 min; weekdays after 16:30 ET; one successful start per ET date. Never raises."""
    try:
        from zoneinfo import ZoneInfo
        now = time.time() if now is None else float(now)
        et = dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York"))
        if et.weekday() > 4 or et.hour * 60 + et.minute < 16 * 60 + 30:
            return {"skipped": "not yet"}
        out = os.path.join(root, "data", "shadow"); p = os.path.join(out, "tick.json")
        try:
            with open(p) as fh:
                st = json.load(fh)
        except Exception:  # noqa: BLE001
            st = {}
        day = et.strftime("%Y-%m-%d")
        if st.get("day") == day or now - float(st.get("t") or 0) < 1800:
            return {"skipped": "done or throttled"}
        os.makedirs(out, exist_ok=True)
        json.dump({"t": now, "day": day}, open(p, "w"))
        kw = dict(cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.name == "nt":
            kw["creationflags"] = 0x08000000   # CREATE_NO_WINDOW
        else:
            kw["start_new_session"] = True
        (popen or subprocess.Popen)([sys.executable, os.path.join(HERE, "run_daily.py")], **kw)
        return {"started": day}
    except Exception as e:  # noqa: BLE001
        return {"error": e.__class__.__name__}


if __name__ == "__main__":
    sys.exit(main())
