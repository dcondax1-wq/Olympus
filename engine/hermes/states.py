"""HERMES order lifecycle: explicit states and the only transitions allowed between them (night-1215-hermes).

Every order HERMES writes (an entry, its stop, its target, a close) is one OrderRecord. Its state only moves along TRANSITIONS;
anything else raises IllegalTransition (a bug guard: the executor catches it, records it in the order's error history and
treats the order as UNKNOWN, which blocks new entries until it is reconciled).

  INTENDED          the bot decided; nothing is on disk yet
  RESERVED          the intent record (ids, OIF file name, qty, prices) is fsynced in the journal; the OIF is not published
  SUBMITTED         the complete OIF file is in incoming\\ (published atomically). Its disappearance later is only "consumed":
                    NEVER an acknowledgement, never a fill
  ACKNOWLEDGED      NinjaTrader wrote outgoing\\<ORDER ID>.txt with a live state (ACCEPTED / WORKING / ...)
  PARTIALLY_FILLED  outgoing says PARTFILLED (filled < qty)
  FILLED            outgoing says FILLED (an entry then needs its stop + target)
  PROTECTED         (entries only) the stop AND the target are ACKNOWLEDGED at NinjaTrader for the whole filled quantity
  CANCELLED         dead without a fill (cancelled at NinjaTrader, or withdrawn by us before NinjaTrader read the file =
                    proof it never ran)
  REJECTED          NinjaTrader / the broker rejected it
  UNKNOWN           we cannot prove what happened (restart lost evidence, NinjaTrader wiped outgoing\\, no report in time).
                    Never retried; new entries are blocked while any order is UNKNOWN
  RECONCILED        closed out: the position this order belongs to is proven flat (or an UNKNOWN proven harmless)
"""
from __future__ import annotations

INTENDED, RESERVED, SUBMITTED, ACKNOWLEDGED = "INTENDED", "RESERVED", "SUBMITTED", "ACKNOWLEDGED"
PARTIALLY_FILLED, FILLED, PROTECTED = "PARTIALLY_FILLED", "FILLED", "PROTECTED"
CANCELLED, REJECTED, UNKNOWN, RECONCILED = "CANCELLED", "REJECTED", "UNKNOWN", "RECONCILED"

ALL = (INTENDED, RESERVED, SUBMITTED, ACKNOWLEDGED, PARTIALLY_FILLED, FILLED, PROTECTED, CANCELLED, REJECTED, UNKNOWN,
       RECONCILED)
TERMINAL = {CANCELLED, REJECTED, RECONCILED}
# states in which an order may still be (or become) live at NinjaTrader
OPEN = {RESERVED, SUBMITTED, ACKNOWLEDGED, PARTIALLY_FILLED, FILLED, PROTECTED, UNKNOWN}

TRANSITIONS = {
    INTENDED: {RESERVED, CANCELLED},
    RESERVED: {SUBMITTED, CANCELLED, UNKNOWN},
    # a fast NinjaTrader can report PARTFILLED / FILLED / REJECTED before we ever saw an ACCEPTED file
    SUBMITTED: {ACKNOWLEDGED, PARTIALLY_FILLED, FILLED, CANCELLED, REJECTED, UNKNOWN},
    ACKNOWLEDGED: {PARTIALLY_FILLED, FILLED, CANCELLED, REJECTED, UNKNOWN},
    PARTIALLY_FILLED: {PARTIALLY_FILLED, FILLED, PROTECTED, CANCELLED, UNKNOWN, RECONCILED},
    FILLED: {PROTECTED, UNKNOWN, RECONCILED},
    PROTECTED: {PROTECTED, FILLED, UNKNOWN, RECONCILED},       # FILLED again = a protective leg died: unprotected
    # a late report revives an UNKNOWN to what NinjaTrader says
    UNKNOWN: {ACKNOWLEDGED, PARTIALLY_FILLED, FILLED, PROTECTED, CANCELLED, REJECTED, RECONCILED},
    CANCELLED: set(), REJECTED: set(), RECONCILED: set(),
}


class IllegalTransition(Exception):
    pass


def check(src: str, dst: str) -> None:
    if src not in TRANSITIONS or dst not in TRANSITIONS:
        raise IllegalTransition(f"unknown state {src!r} -> {dst!r}")
    if dst not in TRANSITIONS[src]:
        raise IllegalTransition(f"{src} -> {dst} is not allowed")


# NinjaTrader's outgoing order states (normalised like engine/ninjatrader._norm_state) -> HERMES state
NT_LIVE = {"INITIALIZED", "SUBMITTED", "ACCEPTED", "TRIGGERPENDING", "WORKING", "CHANGEPENDING", "CHANGESUBMITTED",
           "CANCELPENDING", "CANCELSUBMITTED", "PENDINGSUBMIT", "PENDINGCHANGE", "PENDINGCANCEL"}


def from_nt(nt_state: str, filled: int, qty: int) -> str | None:
    s = str(nt_state or "").upper()
    if s == "FILLED":
        return FILLED
    if s == "PARTFILLED" or (s in NT_LIVE and 0 < int(filled or 0) < int(qty or 0)):
        return PARTIALLY_FILLED
    if s in ("CANCELLED", "CANCELED"):
        return PARTIALLY_FILLED if int(filled or 0) > 0 else CANCELLED
    if s == "REJECTED":
        return REJECTED
    if s in NT_LIVE:
        return ACKNOWLEDGED
    return None                     # "UNKNOWN" or text we do not understand: no transition
