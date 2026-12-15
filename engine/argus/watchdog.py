"""ARGUS v2 WATCHDOG: the independent look at the PC (night-1215, ASCENDANCY s.4). Its own small process, never the trading one.

How it runs (any of these; one look at a time, a lock file keeps two copies from overlapping):
  * the Windows task OlympusArgus (scripts/argus_task.ps1): `pythonw -m engine.argus.watchdog --loop 285` every 5 minutes, so a
    look every CHECK_S seconds with no gap and a fresh process each time (a crashed or hung look dies with its process);
  * the 15-minute report task (tools/pc_report.main, also outside the bot server) runs one look as a fallback;
  * by hand: `python -X utf8 -m engine.argus.watchdog` (one look, prints it), `--loop SECS`, `--status`.
It imports nothing of the trading process (engine/live.py, server.py): beats come from files, the process list and one GET of
/api/health/alive. It reads; it writes only logs/argus/ (v2_state.json, watchdog.json, incidents.jsonl).

Each look: engine/argus/beats.collect -> beats -> engine/argus/machine.step (the saved record) -> policy -> logs/argus/v2_state.json.
Incidents (engine/argus/incidents.py, the shared schema): an episode that leaves HEALTHY opens ONE incident (DEGRADED only after
DEGRADED_MIN_S, so a CPU blip is not an incident); every state change in it is an action line; HUMAN_INTERVENTION_REQUIRED sets
result "escalated" + human_needed and sends ONE phone line (engine/hang_guard.default_notify: Telegram / ntfy); an open position whose
protection is unverified or unknown sends one line at once (SHADOW by default: the lines go to logs/argus/notify_shadow.jsonl until
LE_ARGUS2_NOTIFY=1 / data/argus.json {"notify": true}, after a quiet week proves no false alarm); back to HEALTHY closes it "verified_ok" with verified_by naming the
proof (the reconcile looks or "every subsystem beat ok"), with how long entries were blocked in the open session
(opportunity_missed) and whether a position was involved (positions_affected).
NEVER: an order, arming, a start / stop / kill / restart of anything. Off: LE_ARGUS2=0. Tests: tests/test_argus2.py.
"""
from __future__ import annotations

import json
import os
import sys
import time

from . import ROOT, _d, _num, _read_json, _write_json, should_run
from . import beats as B
from . import incidents as I
from . import machine as M
from .gates import STATE_REL

BEAT_REL = os.path.join("logs", "argus", "watchdog.json")
LOCK_REL = os.path.join("logs", "argus", "watchdog.lock")
CHECK_S = 60                      # one look a minute: light on the Surface (the time limits are minutes)
DEGRADED_MIN_S = 300
NET_PROBE_EVERY_S = 300
LOCK_STALE_S = 600


def enabled(env=None) -> bool:
    e = os.environ if env is None else env
    return str(e.get("LE_ARGUS2", "1")).strip().lower() not in ("0", "off", "false", "no")


def notify_on(root: str = ROOT, env=None) -> bool:
    """Phone lines are SHADOW by default (logged in logs/argus/notify_shadow.jsonl, not sent) until a quiet week proves ARGUS v2
    raises no false alarm (NinjaTrader may hold positions the bot never placed: hand trades, other Sim accounts). On:
    LE_ARGUS2_NOTIFY=1 or data/argus.json {"notify": true}."""
    e = os.environ if env is None else env
    sw = str(e.get("LE_ARGUS2_NOTIFY", "")).strip().lower()
    if sw in ("1", "on", "true", "yes"):
        return True
    if sw in ("0", "off", "false", "no"):
        return False
    return _d(_read_json(os.path.join(root, "data", "argus.json"), {})).get("notify") is True


def _shadow(root: str):
    def say(title: str, body: str, key: str) -> None:
        try:
            p = os.path.join(root, "logs", "argus", "notify_shadow.jsonl")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"t": int(time.time()), "title": title, "body": body[:300], "key": key}) + "\n")
        except OSError:
            pass
    return say


def _notify(title: str, body: str, key: str) -> None:
    try:
        from ..hang_guard import default_notify
        default_notify(title, body, key)
    except Exception:  # noqa: BLE001
        pass


def _net(root: str, prev: dict, raw_report_late: bool, now: float, probe=None) -> dict | None:
    """The network beat's input: the net watch's last probe (data/net_watch.json) when fresh, else our own probe at most every
    NET_PROBE_EVERY_S (only when the reporting path is late: a healthy post proves the network)."""
    try:
        from .. import net_watch as NW
        st = _d(_read_json(os.path.join(root, NW.STATE_REL), {}))
        p = _d(st.get("probe"))
        if _num(p.get("t")) and now - float(p["t"]) <= NET_PROBE_EVERY_S * 2:
            return {"cls": NW.classify(p), "t": float(p["t"])}
        last = _d(prev.get("net"))
        if _num(last.get("t")) and now - float(last["t"]) < NET_PROBE_EVERY_S:
            return last
        if not raw_report_late:
            return {"cls": "ok", "t": now, "by": "post"}
        r = (probe or NW.probe)()
        return {"cls": NW.classify(r), "t": now}
    except Exception:  # noqa: BLE001
        return None


def _recovery(root: str, now: float) -> dict | None:
    """The newest OPEN recovery incident another lane wrote (tier >= 1, not ours, detected within RECOVERY_FRESH_S)."""
    for d in reversed(I.open_incidents(root)):
        if d.get("detected_by") != "argus2" and int(d.get("tier") or 0) >= 1 and now - float(d.get("t_detect") or 0) <= M.RECOVERY_FRESH_S:
            return d
    return None


def has_position(raw: dict) -> bool:
    legs = [lg for lg in _d(raw.get("legs")).get("legs") or [] if isinstance(lg, dict) and lg.get("status") in B.OPEN_LEG]
    ntp = raw.get("ntpos")
    return bool(legs) or bool(isinstance(ntp, dict) and ntp.get("open")) or bool(_d(raw.get("legs")).get("bad"))


def tiny(st: dict) -> dict | None:
    """For the status post ("dg" -> "a2", ~60 B): s = state letter (machine.SHORT), f = since, u = the subsystem, b = up to 4
    failing beats, e = entries allowed 1/0."""
    st = _d(st)
    if not st.get("state"):
        return None
    return {"s": M.SHORT.get(st["state"], "?"), "f": st.get("since"), "u": st.get("sub"),
            "b": list(st.get("bad") or [])[:4], "e": int(bool(_d(st.get("policy")).get("entries")))}


def _lock(root: str, now: float = 0.0):
    """The lock file's path when taken, None when another live look holds it. Its age is judged on the REAL clock (a lock is
    about running processes, not the look's time)."""
    p = os.path.join(root, LOCK_REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w") as fh:
                fh.write(str(os.getpid()))
            return p
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(p) <= LOCK_STALE_S:
                    return None
                os.remove(p)
            except OSError:
                return None
        except OSError:
            return None
    return None


def run_once(root: str = ROOT, now=None, env=None, fns: dict | None = None, notify=None, folder=..., lock: bool = True) -> dict | None:
    """One look -> the saved record (v2_state.json content), None when off / another look holds the lock. Never raises."""
    if not enabled(env):
        return None
    now = float(now or time.time())
    lk = _lock(root, now) if lock else None
    if lock and lk is None:
        return None
    try:
        fns = fns or {}
        notify = notify or (_notify if notify_on(root, env) else _shadow(root))
        prev = _d(_read_json(os.path.join(root, STATE_REL), {}))
        raw = B.collect(root, now, env=env, folder=folder, fns={k: v for k, v in fns.items() if k != "probe"})
        late = raw.get("report_t") is None or now - float(raw["report_t"]) > B.REPORT_LATE_S or int(raw.get("post_fails") or 0) >= 2
        if raw.get("net") is None:
            raw["net"] = _net(root, prev, late, now, probe=fns.get("probe"))
        b = B.beats(raw, now)
        sess = _d(raw.get("sess"))
        ctx = {"open": bool(sess.get("open")), "run": should_run(root), "has_pos": has_position(raw), "recovery": _recovery(root, now)}
        rec, events = M.step(prev, b, now, ctx)
        pol = M.policy(rec["state"], b)
        st = {**rec, "policy": pol, "bad": B.bad_list(b), "beats": b, "net": raw.get("net"), "pid": os.getpid(),
              "inc": prev.get("inc"), "told": list(prev.get("told") or [])[-20:], "blk_s": int(_num(prev.get("blk_s")) or 0),
              "pos_seen": bool(prev.get("pos_seen")), "ver": raw.get("version")}
        _episode(root, prev, st, events, ctx, now, notify)
        _write_json(os.path.join(root, STATE_REL), st)
        _write_json(os.path.join(root, BEAT_REL), {"t": int(now), "pid": os.getpid(), "state": st["state"]})
        return st
    except Exception as e:  # noqa: BLE001
        try:
            _write_json(os.path.join(root, BEAT_REL), {"t": int(now), "pid": os.getpid(), "error": e.__class__.__name__})
        except Exception:  # noqa: BLE001
            pass
        return None
    finally:
        if lk:
            try:
                os.remove(lk)
            except OSError:
                pass


def _episode(root: str, prev: dict, st: dict, events: list, ctx: dict, now: float, notify) -> None:
    """Open / update / close the episode's ONE incident; the phone lines. Changes st in place."""
    state = st["state"]
    last_t = _num(prev.get("t"))
    if ctx.get("open") and _d(prev.get("policy")).get("entries") is False and last_t and 0 < now - last_t <= 600:
        st["blk_s"] = int(st.get("blk_s") or 0) + int(now - last_t)        # entries blocked in an open session
    if ctx.get("has_pos"):
        st["pos_seen"] = True
    inc = st.get("inc")
    bad = state != M.HEALTHY and (state != M.DEGRADED or now - float(st.get("since") or now) >= DEGRADED_MIN_S)
    if not inc and bad:
        beat = _d(_d(st.get("beats")).get(st.get("sub") or ""))
        age = _num(beat.get("age"))
        r = I.write_incident({"id": I.new_id(st.get("sub") or "other", now), "t_fail": now - age if age and age < 86400 else now,
                              "t_detect": now, "subsystem": st.get("sub") or "other", "what": st.get("why"),
                              "detected_by": "argus2", "state_before": prev.get("state") or M.HEALTHY, "state_after": state,
                              "tier": 4 if state == M.HUMAN else 0, "result": "escalated" if state == M.HUMAN else "open",
                              "human_needed": state == M.HUMAN, "positions_affected": ["open position"] if ctx.get("has_pos") else None,
                              "actions": [{"t": now, "do": f"state {prev.get('state') or M.HEALTHY} -> {state}", "note": st.get("why")}],
                              "logs": [STATE_REL, I.REL]}, root, now)
        st["inc"] = (r or {}).get("id")
        st["blk_s"] = 0
        st["pos_seen"] = bool(ctx.get("has_pos"))
        inc = st["inc"]
    elif inc and state == M.HEALTHY:
        ver = any(e.get("verified") for e in events)
        mins = int(st.get("blk_s") or 0) // 60
        I.update(inc, root, now, state_after=M.HEALTHY, result="verified_ok",
                 verified_by=("argus2 reconcile: positions + protective orders matched on "
                              f"{M.RECON_OK_LOOKS} looks") if ver or prev.get("state") == M.RECONCILING else "argus2: every subsystem beat ok",
                 opportunity_missed=(f"new entries blocked {mins} min in an open session" if mins else False),
                 positions_affected=["open position"] if st.get("pos_seen") else None,
                 actions=[{"t": now, "do": f"state {prev.get('state')} -> HEALTHY", "ok": True}])
        st["inc"], st["blk_s"], st["pos_seen"] = None, 0, False
        if any(t.startswith("x:") for t in st.get("told") or []) and prev.get("state") != M.HEALTHY:
            notify("PC back to HEALTHY", f"ARGUS: every check passes again ({_hm(now)} ET) after: {str(prev.get('why') or '')[:120]}",
                   f"argus2:back:{inc}")
        st["told"] = []
        return
    elif inc and events:
        e = events[-1]
        ch = {"state_after": state, "actions": [{"t": now, "do": f"state {e['from']} -> {e['to']}", "note": e.get("why")}]}
        if state == M.HUMAN:
            ch.update(result="escalated", human_needed=True, tier=4)
        I.update(inc, root, now, **ch)
    if not inc:
        return
    told = st.setdefault("told", [])
    if state == M.HUMAN and f"x:{inc}" not in told:
        told.append(f"x:{inc}")
        notify("PC needs you: " + str(st.get("sub") or "check"), f"ARGUS: {str(st.get('why') or '')[:220]}. Nothing automatic runs "
               "until it clears and positions + orders are reconciled.", f"argus2:human:{inc}")
    elif state in (M.POS, M.PROT) and ctx.get("has_pos") and f"p:{inc}" not in told:
        told.append(f"p:{inc}")
        notify("PC: position check", f"ARGUS {state}: {str(st.get('why') or '')[:220]}. New entries are blocked (gate on) and no "
               "automatic recovery runs.", f"argus2:pos:{inc}")


def _hm(t) -> str:
    import datetime as dt
    from zoneinfo import ZoneInfo
    return dt.datetime.fromtimestamp(float(t), ZoneInfo("America/New_York")).strftime("%H:%M")


def loop(seconds: float, root: str = ROOT, env=None, sleep=time.sleep, clock=time.time) -> int:
    """Looks every CHECK_S for `seconds` (the scheduled task's 5-minute slot). -> the number of looks."""
    end = clock() + float(seconds)
    n = 0
    while True:
        run_once(root=root, env=env)
        n += 1
        if clock() + CHECK_S > end:
            return n
        sleep(CHECK_S)


def status_text(root: str = ROOT) -> str:
    st = _d(_read_json(os.path.join(root, STATE_REL), {}))
    if not st:
        return "ARGUS v2: no look yet"
    lines = [f"ARGUS v2: {st.get('state')} since {_hm(st.get('since') or 0)} ET" + (f" ({st.get('sub')}: {st.get('why')})" if st.get("why") else ""),
             "  allowed: " + ", ".join(k for k, v in _d(st.get("policy")).items() if v and k != "escalate") or "-"]
    for k, v in _d(st.get("beats")).items():
        lines.append(f"  {('ok ' if v.get('ok') else 'BAD' if v.get('ok') is False else ' ? ')} {k:15s} {v.get('why')}")
    return "\n".join(lines)


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="ARGUS v2 watchdog: one look (default), --loop SECS, --status")
    ap.add_argument("--loop", type=float, default=0)
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args(argv)
    if a.status:
        print(status_text())
        return 0
    if a.loop > 0:
        loop(a.loop)
        return 0
    st = run_once()
    print(status_text() if st else "ARGUS v2: off or another look is running")
    return 0


if __name__ == "__main__":
    sys.exit(main())
