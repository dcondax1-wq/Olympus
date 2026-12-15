"""ARGUS v2 MACHINE: explicit states, controlled transitions, and what each state allows (night-1215, ASCENDANCY s.5). Pure.

States (severity order, worst first):
  HUMAN_INTERVENTION_REQUIRED  unresolvable here: one phone line, nothing automatic until it clears and is reconciled
  POSITION_UNKNOWN             the bot and NinjaTrader disagree on what is open, a state file cannot be read while a position may
                               exist, or an entry NinjaTrader never acknowledged: entries blocked, NO blind recovery, no retry
  PROTECTION_UNVERIFIED        a position is open and its stop / target are not proven live at NinjaTrader: entries blocked
  CONNECTION_LOST              NinjaTrader closed or its connection DISCONNECTED (in the session, or with a position)
  RECONCILING                  after any of the three above: positions + protective orders must match on RECON_OK_LOOKS looks in a
                               row before anything else (re-arming included) is allowed
  DATA_STALE                   no new completed 1-minute bar / the bar writer is gone in an open session: entries blocked
  RECOVERY_IN_PROGRESS         another lane (self-heal, net watch, ARGUS v1) logged a recovery that is still open (incidents.jsonl)
  ENTRY_BLOCKED                the bot server / its loop does not answer in the session, or the signal is too old to trade
  DEGRADED                     CPU, memory, disk, network, clock, reporting or the tick file is off; trading is not blocked
  HEALTHY

Controlled transitions (TRANSITIONS lists every allowed edge; step() never takes another one):
  * worse is always allowed (an escalation needs no permission);
  * out of CONNECTION_LOST / POSITION_UNKNOWN / PROTECTION_UNVERIFIED / HUMAN_INTERVENTION_REQUIRED only to RECONCILING (or worse);
  * out of RECONCILING to a lighter state only after RECON_OK_LOOKS verified looks (position_sync AND protection AND order_ack ok,
    broker connection not down); RECONCILING longer than RECON_MAX_S unverified -> HUMAN;
  * time limits to HUMAN: POSITION_UNKNOWN POS_HUMAN_S, PROTECTION_UNVERIFIED PROT_HUMAN_S (at once when the broker link is down
    with a position), CONNECTION_LOST CONN_HUMAN_S, DATA_STALE STALE_HUMAN_S.
policy(state) says what is allowed: entries, automatic recovery, a NinjaTrader restart, an order retry, re-arming.
Tests: tests/test_argus2.py (every edge simulated).
"""
from __future__ import annotations

HEALTHY, DEGRADED, BLOCKED = "HEALTHY", "DEGRADED", "ENTRY_BLOCKED"
RECOVERY, STALE, RECONCILING = "RECOVERY_IN_PROGRESS", "DATA_STALE", "RECONCILING"
CONN, PROT, POS = "CONNECTION_LOST", "PROTECTION_UNVERIFIED", "POSITION_UNKNOWN"
HUMAN = "HUMAN_INTERVENTION_REQUIRED"
STATES = (HEALTHY, DEGRADED, BLOCKED, RECOVERY, STALE, RECONCILING, CONN, PROT, POS, HUMAN)   # least to most severe
RANK = {s: i for i, s in enumerate(STATES)}
STICKY = (CONN, PROT, POS, HUMAN)            # leaving them needs RECONCILING
LIGHT = (HEALTHY, DEGRADED, BLOCKED, RECOVERY, STALE)
SHORT = {HEALTHY: "H", DEGRADED: "D", BLOCKED: "B", RECOVERY: "R", STALE: "S", RECONCILING: "C", CONN: "L", PROT: "P", POS: "U",
         HUMAN: "X"}
ENTRY_BLOCKING = (BLOCKED, RECOVERY, STALE, RECONCILING, CONN, PROT, POS, HUMAN)
NO_AUTO_RECOVERY = (POS, PROT, HUMAN, RECONCILING)

RECON_OK_LOOKS = 2
RECON_MAX_S = 600
POS_HUMAN_S = 300
PROT_HUMAN_S = 120
CONN_HUMAN_S = 1200
STALE_HUMAN_S = 1800
RECOVERY_FRESH_S = 900
DEGRADE_KEYS = ("cpu", "memory", "disk", "network", "clock", "reporting", "last_tick", "data_files")


def allowed(a: str, b: str) -> bool:
    """Is a -> b a legal edge? (a == b is a stay, always legal.)"""
    if a not in RANK or b not in RANK:
        return False
    if a == b or RANK[b] > RANK[a]:
        return True
    if a in STICKY:
        return b == RECONCILING or b in STICKY       # a lighter blocking state, or reconcile; never straight to a light one
    if a == RECONCILING:
        return b in LIGHT                 # only through verify() (step enforces it)
    return True                           # light states move freely among themselves


TRANSITIONS = sorted((a, b) for a in STATES for b in STATES if a != b and allowed(a, b))


def _ok(b: dict, k: str):
    return (b.get(k) or {}).get("ok")


def _why(b: dict, k: str) -> str:
    return str((b.get(k) or {}).get("why") or k)


def candidate(b: dict, ctx: dict | None = None) -> tuple:
    """(state, subsystem, why) this look alone points to. b = engine/argus/beats.beats(); ctx: {"open": market open,
    "run": the bot is meant to run, "has_pos": a position may be open, "recovery": an open recovery incident (dict) or None}."""
    ctx = ctx or {}
    has_pos = bool(ctx.get("has_pos"))
    open_ = bool(ctx.get("open"))
    link_down = _ok(b, "nt_proc") is False or _ok(b, "broker_conn") is False
    if _ok(b, "order_ack") is False:
        return POS, "order_ack", _why(b, "order_ack") + ": no retry may run until NinjaTrader shows what happened"
    if _ok(b, "position_sync") is False:
        return POS, "position_sync", _why(b, "position_sync")
    if _ok(b, "position_sync") is None and has_pos:
        return POS, "position_sync", _why(b, "position_sync") + " while a position may be open"
    if has_pos and link_down:
        return HUMAN, "protection", ("NinjaTrader is closed" if _ok(b, "nt_proc") is False else "NinjaTrader is DISCONNECTED") + \
            " with a position open: its stop / target cannot be confirmed. Check NinjaTrader / the broker now"
    if _ok(b, "protection") is False or (_ok(b, "protection") is None and has_pos):
        return PROT, "protection", _why(b, "protection")
    if link_down and (open_ or has_pos):
        sub = "nt_proc" if _ok(b, "nt_proc") is False else "broker_conn"
        return CONN, sub, _why(b, sub)
    if open_ and (_ok(b, "last_bar") is False or _ok(b, "data_conn") is False):
        sub = "last_bar" if _ok(b, "last_bar") is False else "data_conn"
        return STALE, sub, _why(b, sub)
    rec = ctx.get("recovery")
    if isinstance(rec, dict):
        return RECOVERY, str(rec.get("subsystem") or "other"), f"recovery running: {str(rec.get('what') or '')[:100]}"
    if open_ and ctx.get("run"):
        for k in ("python_proc", "main_loop", "signal_latency"):
            if _ok(b, k) is False:
                return BLOCKED, k, _why(b, k)
    bad = [k for k in DEGRADE_KEYS if _ok(b, k) is False]
    if bad:
        return DEGRADED, bad[0], "; ".join(_why(b, k) for k in bad)[:200]
    return HEALTHY, None, ""


def verified(b: dict) -> bool:
    """One reconcile look passes: positions agree, every open leg protected, no unacknowledged entry, the link not down."""
    return (_ok(b, "position_sync") is True and _ok(b, "protection") is True and _ok(b, "order_ack") is True
            and _ok(b, "broker_conn") is not False and _ok(b, "nt_proc") is not False)


def step(prev: dict | None, b: dict, now: float, ctx: dict | None = None) -> tuple:
    """(record, [events]) from the saved record + this look. Pure. record: {state, sub, why, since, t, ok_n, cand, cand_since,
    via}. An event per state change: {t, from, to, sub, why, verified}."""
    p = dict(prev or {})
    now = float(now)
    s0 = p.get("state") if p.get("state") in RANK else HEALTHY
    cand, sub, why = candidate(b, ctx)
    raw = cand
    cand_since = float(p.get("cand_since") or now) if p.get("cand") == raw else now
    since0 = float(p.get("since") or now)
    # time limits -> HUMAN
    lim = {POS: POS_HUMAN_S, PROT: PROT_HUMAN_S, CONN: CONN_HUMAN_S, STALE: STALE_HUMAN_S}.get(cand)
    if lim is not None and now - cand_since >= lim:
        why = f"{why} (for {int((now - cand_since) // 60)} min: needs a human)"
        cand = HUMAN
    new, ok_n, ver = cand, 0, False
    if RANK[cand] >= RANK[s0]:
        new = cand                                            # worse or the same: always allowed
        ok_n = int(p.get("ok_n") or 0) if (new == RECONCILING) else 0
    elif s0 in STICKY and cand in STICKY:
        new = cand                                            # a lighter blocking state (POSITION_UNKNOWN -> PROTECTION_UNVERIFIED)
    elif s0 in STICKY:
        new, sub, why = RECONCILING, sub or p.get("sub"), "checking positions and protective orders before anything else"
    elif s0 == RECONCILING:
        if verified(b):
            ok_n = int(p.get("ok_n") or 0) + 1
            if ok_n >= RECON_OK_LOOKS:
                new, ver = cand, True
            else:
                new, why = RECONCILING, f"positions and orders match ({ok_n}/{RECON_OK_LOOKS} looks)"
        else:
            ok_n = 0
            new, why = RECONCILING, "positions / orders not proven yet: " + "; ".join(
                f"{k} {(b.get(k) or {}).get('why')}" for k in ("position_sync", "protection", "order_ack") if _ok(b, k) is not True)[:180]
        if new == RECONCILING and now - since0 >= RECON_MAX_S and s0 == RECONCILING:
            new, why = HUMAN, f"reconcile not proven in {int((now - since0) // 60)} min: check NinjaTrader's positions and orders"
    else:
        new = cand                                            # light -> lighter
    if not allowed(s0, new):                                  # belt and braces: never an illegal edge
        new = RECONCILING if allowed(s0, RECONCILING) else s0
    rec = {"state": new, "sub": sub if new != HEALTHY else None, "why": str(why or "")[:240] if new != HEALTHY else "",
           "since": int(now) if new != s0 else int(since0), "t": int(now), "ok_n": ok_n if new == RECONCILING else 0,
           "cand": raw, "cand_since": int(cand_since), "via": p.get("via") if new == s0 else s0}
    events = []
    if new != s0:
        events.append({"t": int(now), "from": s0, "to": new, "sub": rec["sub"], "why": rec["why"], "verified": ver})
    return rec, events


def policy(state: str, b: dict | None = None) -> dict:
    """What the state allows. Unknown state = everything forbidden (fails closed).
      entries      new entries may be sent
      auto_recover an automatic recovery (reconnect, restart a piece) may run
      restart_nt   NinjaTrader may be restarted: only with BOTH the bot and NinjaTrader proven flat and protection not needed
      retry_order  an order may be re-sent: never while an entry is unacknowledged or a position is unknown
      rearm        a stopped bot may be armed again: never while a position / protection is unknown, the link is down or the
                   accounts are being reconciled (a stale feed alone does not stop arming: the entry gate holds entries)
      escalate     a human must be told"""
    b = b or {}
    if state not in RANK:
        return {"entries": False, "auto_recover": False, "restart_nt": False, "retry_order": False, "rearm": False, "escalate": True}
    # NinjaTrader's OWN position files read and flat, the bot flat, nothing to protect: the only case a NinjaTrader restart may run
    flat = (_ok(b, "position_sync") is True and (b.get("position_sync") or {}).get("val") == [0, 0]
            and _ok(b, "protection") is True and "flat" in str((b.get("protection") or {}).get("why")))
    return {"entries": state not in ENTRY_BLOCKING,
            "auto_recover": state not in NO_AUTO_RECOVERY,
            "restart_nt": state not in (POS, PROT) and flat and _ok(b, "order_ack") is True,
            "retry_order": state not in (POS, PROT, HUMAN, RECONCILING) and _ok(b, "order_ack") is True,
            "rearm": state not in (POS, PROT, HUMAN, RECONCILING, CONN),
            "escalate": state == HUMAN}
