"""TIERED RECOVERY LADDER (night-1215-selfheal, Project ASCENDANCY section 7 "Self-healing and safe recovery").

One fault = one walk up the ladder, the cheapest remedy first, every attempt VERIFIED, every attempt written down:

  tier 1  retry       a failed lightweight operation (a probe, a post, a file read)                      always allowed
  tier 2  reconnect   a failed reporting / data-processing component (the report post, a feed reader)     always allowed
  tier 3  restart     an isolated NON-execution worker (the report child, the bar importer ...)           always allowed
  tier 4  safe restart of the TRADING process, after reconciling broker state: only when every account   OFF by default
          is flat by the files (engine/autoupdate.files_flat_reason) or the caller's safe() proves the
          positions + their protection; never a blind restart
  tier 5  escalate    to the phone (engine/hang_guard.default_notify: the app push, else the private ntfy)  always

Rules (tests/test_recovery_ladder.py):
  * success ONLY after verify() says so (fresh heartbeat, fresh bar, broker connected, positions reconciled ...). An action that
    "ran" or a process that "started" is not success: verify() is polled up to the step's verify_s, else the tier failed.
  * budgets: at most BUDGET[tier] attempts per subsystem per hour; a tier out of budget is skipped (the ladder climbs).
  * cooldown: after a failed attempt a (subsystem, tier) waits COOL_BASE_S * 2^(fails-1), at most COOL_MAX_S; a verified
    success clears it. A cooling tier is skipped (the ladder climbs).
  * tier 4 needs the flag (env LE_RECOVERY_T4=1, or data/recovery.json {"tier4": true}; default OFF) AND safe() -> None.
    Flag off or not safe: skipped with the reason in the incident, the ladder escalates.
  * escalation: one phone line per subsystem per ESCALATE_EVERY_S (no spam); the incident says human_needed.
  * every walk = ONE incident line in logs/argus/incidents.jsonl (append-only, ARGUS's file and trim; the shared schema):
    {id, t_fail, t_detect, subsystem, what, detected_by, state_before, state_after, tier, actions:[...], result:
     "verified_ok" | "failed" | "escalated", verified_by, data_lost, opportunity_missed, positions_affected, human_needed, logs:[...]}
Never arms, never places or changes an order, never passes a live phrase. State: logs/recovery/state.json (gitignored).
"""
from __future__ import annotations

import json
import os
import time
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_REL = os.path.join("logs", "recovery", "state.json")
INC_REL = os.path.join("logs", "argus", "incidents.jsonl")         # = engine/argus.INC_REL (the shared incident log)
FLAG_REL = os.path.join("data", "recovery.json")
FLAG_ENV = "LE_RECOVERY_T4"

BUDGET = {1: 6, 2: 4, 3: 3, 4: 2}        # attempts per subsystem per hour, by tier
WINDOW_S = 3600
COOL_BASE_S = 60                          # after a failed attempt: 60 s, 120 s, 240 s ... per (subsystem, tier)
COOL_MAX_S = 3600
ESCALATE_EVERY_S = 3600                   # one phone line per subsystem per hour at most
VERIFY_EVERY_S = 5
TIER_NAMES = {1: "retry", 2: "reconnect", 3: "restart worker", 4: "safe restart (trading)", 5: "escalate"}
RESULTS = ("verified_ok", "failed", "escalated")


class Step:
    """One remedy: tier, a short name, act() -> anything (its return is logged, never trusted), verify() -> (ok, how),
    verify_s: how long verify() is polled after act."""

    def __init__(self, tier: int, name: str, act, verify=None, verify_s: float = 0.0):
        assert tier in (1, 2, 3, 4), tier
        self.tier, self.name, self.act, self.verify, self.verify_s = tier, name, act, verify, float(verify_s)


def tier4_on(root: str = ROOT, env=None) -> bool:
    """The trading-process restart switch: OFF unless LE_RECOVERY_T4=1 or data/recovery.json {"tier4": true}."""
    env = os.environ if env is None else env
    v = str(env.get(FLAG_ENV, "")).strip()
    if v in ("0", "1"):
        return v == "1"
    try:
        with open(os.path.join(root, FLAG_REL), encoding="utf-8") as fh:
            return json.load(fh).get("tier4") is True
    except Exception:  # noqa: BLE001
        return False


def files_flat(root: str = ROOT) -> str | None:
    """tier 4's default safe(): None when every account is flat by the files (fails closed: unreadable = not safe)."""
    try:
        from .autoupdate import files_flat_reason
        return files_flat_reason(root)
    except Exception as e:  # noqa: BLE001
        return f"cannot tell if flat ({e.__class__.__name__})"


def _read(p, default):
    try:
        with open(p, encoding="utf-8") as fh:
            v = json.load(fh)
        return v if isinstance(v, type(default)) else default
    except Exception:  # noqa: BLE001
        return default


def _write(p, obj) -> None:
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, separators=(",", ":"))
        os.replace(tmp, p)
    except OSError:
        pass


def write_incident(root: str, rec: dict) -> dict:
    """Append one incident line (ARGUS's writer and trim when it is there; else a plain append to the same file)."""
    try:
        from .argus import append_incidents
        append_incidents(root, [rec])
        return rec
    except Exception:  # noqa: BLE001
        pass
    try:
        p = os.path.join(root, INC_REL)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, separators=(",", ":"), default=str) + "\n")
    except OSError:
        pass
    return rec


def incident(subsystem, what, detected_by, t_fail=None, t_detect=None, state_before="", state_after="", tier=0, actions=None,
             result="failed", verified_by="", data_lost=False, opportunity_missed=False, positions_affected=False,
             human_needed=False, logs=None, now=None) -> dict:
    """One record in the shared schema (no folder, no name, no account id: callers pass plain words)."""
    now = time.time() if now is None else float(now)
    assert result in RESULTS, result
    return {"id": f"{subsystem}-{int(now)}-{uuid.uuid4().hex[:6]}", "t_fail": int(t_fail or now), "t_detect": int(t_detect or now),
            "subsystem": str(subsystem), "what": str(what)[:300], "detected_by": str(detected_by), "state_before": str(state_before)[:200],
            "state_after": str(state_after)[:200], "tier": int(tier), "actions": list(actions or []), "result": result,
            "verified_by": str(verified_by)[:200], "data_lost": bool(data_lost), "opportunity_missed": bool(opportunity_missed),
            "positions_affected": bool(positions_affected), "human_needed": bool(human_needed), "logs": list(logs or [])}


def _notify(title: str, body: str, key: str) -> None:
    try:
        from .hang_guard import default_notify
        default_notify(title, body, key)
    except Exception:  # noqa: BLE001
        pass


class Ladder:
    """The ladder for one PC folder. Everything it calls is injectable (tests: a fake clock, no sleeps, a fake phone)."""

    def __init__(self, root: str = ROOT, env=None, clock=None, sleep=None, notify=None, write=None, t4=None):
        self.root = root
        self.env = os.environ if env is None else env
        self.clock = clock or time.time
        self.sleep = sleep or time.sleep
        self.notify = notify or _notify
        self.write = write or (lambda rec: write_incident(root, rec))
        self.t4 = t4                                         # None = tier4_on(root, env)
        self.sp = os.path.join(root, STATE_REL)

    # -------------------------------------------------------------------------------------------- budgets / cooldowns
    def _state(self) -> dict:
        return _read(self.sp, {})

    def gate(self, st: dict, sub: str, tier: int, now: float) -> str | None:
        """Why this tier may not run now (None = it may): out of budget, or cooling down after a failure."""
        s = st.get(sub) or {}
        hist = [t for t in (s.get("a") or {}).get(str(tier), []) if now - t < WINDOW_S]
        if len(hist) >= BUDGET.get(tier, 1):
            return f"budget: {len(hist)} tier-{tier} attempts in the last hour (max {BUDGET.get(tier, 1)})"
        cool = (s.get("cool") or {}).get(str(tier))
        if cool and now < float(cool[1]):
            return f"cooling down {int(float(cool[1]) - now)} s more (after {int(cool[0])} failed attempt(s))"
        return None

    def _note(self, st: dict, sub: str, tier: int, now: float, ok: bool) -> None:
        s = st.setdefault(sub, {})
        a = s.setdefault("a", {})
        a[str(tier)] = [t for t in a.get(str(tier), []) if now - t < WINDOW_S] + [int(now)]
        cool = s.setdefault("cool", {})
        if ok:
            cool.pop(str(tier), None)
        else:
            n = int((cool.get(str(tier)) or [0, 0])[0]) + 1
            cool[str(tier)] = [n, int(now + min(COOL_MAX_S, COOL_BASE_S * 2 ** (n - 1)))]

    def _verify(self, step: Step, now0: float) -> tuple:
        if step.verify is None:
            return False, "no verify: never trusted"         # a remedy with no proof is never "fixed"
        waited = 0.0
        while True:
            try:
                ok, how = step.verify()
            except Exception as e:  # noqa: BLE001
                ok, how = False, f"verify failed ({e.__class__.__name__})"
            if ok or waited >= step.verify_s:
                return bool(ok), str(how)
            self.sleep(VERIFY_EVERY_S)
            waited += VERIFY_EVERY_S

    # -------------------------------------------------------------------------------------------- one walk
    def recover(self, sub: str, what: str, steps, detected_by: str, t_fail=None, state_before: str = "", safe=None,
                escalate_title: str | None = None, escalate_body: str | None = None, positions_affected: bool = False,
                logs=None) -> dict:
        """Walk the ladder for one fault: tiers 1-4 in order (each gated by budget, cooldown, and for tier 4 the flag + safe()),
        stop at the first VERIFIED success, else escalate (tier 5). Writes ONE incident; returns it. Never raises."""
        now = float(self.clock())
        st = self._state()
        actions, last_how = [], ""
        steps = sorted(steps or [], key=lambda s: s.tier)
        for step in steps:
            t = float(self.clock())
            why = self.gate(st, sub, step.tier, t)
            if why is None and step.tier == 4:
                on = tier4_on(self.root, self.env) if self.t4 is None else bool(self.t4)
                if not on:
                    why = f"tier 4 is off ({FLAG_ENV}=1 or {FLAG_REL.replace(os.sep, '/')} tier4 turns it on)"
                else:
                    try:
                        why = (safe or (lambda: files_flat(self.root)))()
                    except Exception as e:  # noqa: BLE001
                        why = f"cannot tell if safe ({e.__class__.__name__})"
                    why = f"not safe: {why}" if why else None
            if why:
                actions.append({"tier": step.tier, "do": step.name, "skipped": why[:160]})
                continue
            try:
                out = step.act()
                did = {"tier": step.tier, "do": step.name, "t": int(t), "ran": True}
                if isinstance(out, (str, bool, int)) and not isinstance(out, dict):
                    did["said"] = str(out)[:80]
            except Exception as e:  # noqa: BLE001
                did = {"tier": step.tier, "do": step.name, "t": int(t), "ran": False, "err": e.__class__.__name__}
            ok, how = self._verify(step, t) if did["ran"] else (False, "the action failed")
            did.update(ok=ok, how=how[:160])
            actions.append(did)
            self._note(st, sub, step.tier, t, ok)
            last_how = how
            if ok:
                _write(self.sp, st)
                return self.write(incident(sub, what, detected_by, t_fail=t_fail, t_detect=now, state_before=state_before,
                                           state_after="recovered", tier=step.tier, actions=actions, result="verified_ok",
                                           verified_by=how, positions_affected=positions_affected, logs=logs, now=now))
        # tier 5: escalate (one phone line per subsystem per ESCALATE_EVERY_S)
        t = float(self.clock())
        s = st.setdefault(sub, {})
        sent = False
        if t - float(s.get("esc") or 0) >= ESCALATE_EVERY_S:
            try:
                self.notify(escalate_title or f"PC {sub}: needs you",
                            escalate_body or f"{what}. The PC tried {len([a for a in actions if a.get('ran')])} fix(es) and could not "
                                             "verify a recovery.", f"recovery:{sub}")
                sent = True
                s["esc"] = int(t)
            except Exception:  # noqa: BLE001
                sent = False
        actions.append({"tier": 5, "do": "escalate to the phone", "t": int(t), "sent": sent,
                        **({} if sent else {"skipped": "already told within the hour"})})
        _write(self.sp, st)
        return self.write(incident(sub, what, detected_by, t_fail=t_fail, t_detect=now, state_before=state_before,
                                   state_after=f"not recovered: {last_how}"[:200] if last_how else "not recovered", tier=5,
                                   actions=actions, result="escalated", verified_by="", positions_affected=positions_affected,
                                   human_needed=True, logs=logs, now=now))


def recent(root: str = ROOT, sub: str | None = None, n: int = 20) -> list:
    """The newest ladder incidents (records with 'subsystem' and 'tier'), optionally one subsystem's."""
    out = []
    try:
        with open(os.path.join(root, INC_REL), encoding="utf-8") as fh:
            for ln in fh.readlines()[-2000:]:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict) and "tier" in r and "subsystem" in r and (sub is None or r["subsystem"] == sub):
                    out.append(r)
    except OSError:
        pass
    return out[-n:]


if __name__ == "__main__":
    for r in recent(n=20):
        print(f"{time.strftime('%m-%d %H:%M', time.localtime(r['t_detect']))}  {r['subsystem']:<8} tier {r['tier']}  "
              f"{r['result']:<11} {r['what'][:70]}")
