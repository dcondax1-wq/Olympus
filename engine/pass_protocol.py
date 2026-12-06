"""EVAL PASS PROTOCOL (h2-passprotocol 2026-12-02; lead: the 50K is $921 from passing, the 25K #2 $618: "make sure nothing trades a
passed eval by accident"). READ-ONLY: it never arms, routes, sizes, flattens or switches an account; it never writes control files.

What happens at a pass (the code that does it, all already live):
  engine/lifecycle.py   balance (NinjaTrader's cash when fresh, else the bot's book) >= start + target -> stage "passed": every
                        lane on that account stops new entries (LIT engine/live._guard_entry, the ATLAS combo on the 50K through
                        the same gate, the 25K #2's LIT lane engine/multi_account + its ATLAS combo engine/combo25, the keep-alive
                        trade engine/keepalive); an open trade keeps its own stop / target; the other accounts keep trading.
                        Sticky until a new account Name / --clear. One push "<label> PASSED".
  engine/eval_life.py   the 50K's own "EVAL PASSED" push + sizing.eval_lock (no normal-size trade after the target).
MFFU's Builder eval (docs/ACCOUNT_RULES.md 1-2): 1 traded day minimum, no consistency rule, no news rule: the pass is final at the
target. Trading on would only risk it.

This module adds (1) the owner's checklist (passed -> funded, phone page business/pass.html from business/pass.json, the same words
in the push: engine/lifecycle.texts calls alert_steps), and (2) an independent GUARD every report run (tools/pc_report after_run)
from NinjaTrader's own files, for the day the lifecycle gate fails open:
  a. NinjaTrader's cash is at / above an eval's target for 5 minutes but the bot has NOT stood that account down
     -> ONE alert "<label>: NinjaTrader shows a PASS, the bot still trades it" (pause it from the phone).
  b. a PASSED eval still has a position open in NinjaTrader 2 minutes after the pass -> ONE alert a day.
Accounts are matched by engine/lifecycle.acct_hash (the Name is never stored or posted); Rapid evals (4 days + 30% rule) and
funded accounts (MFFU cash from $0) are not checked by (a).

  python -X utf8 -m engine.pass_protocol            the evals now + the checklist
  python -X utf8 -m engine.pass_protocol --site     write tools/web_public/business/pass.json (the phone page's steps)
Tests: python -X utf8 -m tests.test_pass_protocol
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
STATE_NAME = "pass_guard.json"                # data/ (gitignored): first-seen times + alert keys sent
SITE_JSON = os.path.join(ROOT, "tools", "web_public", "business", "pass.json")
NT_PASS_HOLD_S = 300                          # NinjaTrader at the target this long without a stand-down = alert
OPEN_AFTER_PASS_S = 120                       # a position still open this long after the pass = alert
STAND_DOWN = ("passed", "failed", "locked", "lost")

PLANS = {
    "builder50k": {"name": "Builder 50K", "start": 50000.0, "target": 3000.0, "payout": "$2,000 at $4,100 MFFU profit ($54,100 in NinjaTrader)",
                   "funded_size": "60% of the room, at most $1,500 a trade",
                   "ask": ("Ask MFFU first (support chat): MFFU's Builder 50K guide says ONE sim-funded Builder account per person and you "
                           "already have ATLAS's funded 25K; the limits article says 1 x 50K + 2 x 25K. The question is ready in "
                           "docs/MFFU_SUPPORT_ASKS.md (#3).")},
    "builder25k": {"name": "Builder 25K", "start": 25000.0, "target": 1500.0, "payout": "$1,000 at $2,100 MFFU profit ($27,100 in NinjaTrader)",
                   "funded_size": "40% of the room, at most $400 a trade",
                   "ask": ("MFFU allows 2 funded Builder 25K at once (limits article): ATLAS's + this one = 2. The 50K guide's strict "
                           "line (one Builder funded per person) is the open question in docs/MFFU_SUPPORT_ASKS.md (#3).")},
}
EVALS = {"lit": ("Zlarior 50K", "builder50k"), "25k2": ("Zlarior 25K #2", "builder25k")}


def _f(x, d=None):
    try:
        v = float(x)
        return d if v != v or abs(v) == float("inf") else v
    except (TypeError, ValueError):
        return d


def usd(x) -> str:
    v = _f(x, 0.0) or 0.0
    return f"{'-' if v < 0 else ''}${abs(v):,.0f}"


def _rj(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _wj(p, obj, indent=1):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=indent, ensure_ascii=False)
        fh.write("\n")
    try:
        from . import fsutil
    except ImportError:
        import fsutil  # run from inside engine/ (no package)
    fsutil.replace(tmp, p)


def plan_of(label: str | None) -> str:
    return "builder50k" if "50K" in str(label or "") else "builder25k"


# ------------------------------------------------------------------------------------------------ the checklist
def bot_does(plan: str) -> list:
    P = PLANS[plan]
    return [f"At {usd(P['start'] + P['target'])} (+{usd(P['target'])}) the account is PASSED the same moment: no bot opens a new trade on "
            "it (Zlarior, the ATLAS combo, the keep-alive trade). The other accounts keep trading.",
            "A trade already open keeps its own stop and target; nothing is added to it.",
            "MFFU's Builder eval needs 1 traded day and has no consistency rule: the pass is final. Trading on would only risk it.",
            "One phone alert: '<account> PASSED' with these steps. The bot never arms the funded account: you do."]


def steps(plan: str) -> list:
    """The owner's passed -> funded steps, in order ({"who": "you" | "bot", "t": text})."""
    P = PLANS[plan]
    out = [{"who": "you", "t": "The MFFU dashboard shows the eval PASSED (the same day or the next morning)."},
           {"who": "you", "t": "Sign MFFU's funded agreement (they email it; Builder: $0 activation)."}]
    out.append({"who": "you", "t": P["ask"]})
    out += [{"who": "you", "t": "When the new funded account shows in NinjaTrader (its Name starts MFFUSF): on your PC link open Add account; "
                                "the new account shows a 'Move ... here (funded)' button: tap it. It is added DISARMED."},
            {"who": "you", "t": "At the PC: START_BOT.bat and type your live phrase. Only you arm a real account."},
            {"who": "bot", "t": f"Funded sizing starts on its own (smaller than the eval's). First payout: {P['payout']}; the phone tells you the day."}]
    return out


def alert_steps(label: str | None) -> str:
    """The short steps for the PASSED push (engine/lifecycle.texts), <= ~420 characters."""
    plan = plan_of(label)
    ask = " 2) Ask MFFU first: one Builder funded per person? (docs/MFFU_SUPPORT_ASKS.md #3)." if plan == "builder50k" else ""
    n = 3 if ask else 2
    return (f"Next: 1) MFFU shows PASSED: sign the funded agreement.{ask} {n}) New funded account in NinjaTrader (MFFUSF...): PC link -> "
            f"Add account -> tap 'Move ... here (funded)' (added disarmed). {n + 1}) START_BOT + your live phrase. "
            "Checklist: Business > Eval passed.")


def site(today: str | None = None) -> dict:
    """tools/web_public/business/pass.json: the page's words (live numbers come from the PC's post)."""
    return {"v": 1, "kind": "olympus-pass", "updated": today or "2026-12-02",
            "note": "Eval pass protocol (engine/pass_protocol.py). Steps only: balances come from the PC's status post (accounts + pps).",
            "evals": [{"key": k, "label": lab, "plan": pl, "start": PLANS[pl]["start"], "target_balance": PLANS[pl]["start"] + PLANS[pl]["target"],
                       "bot_does": bot_does(pl), "steps": steps(pl)} for k, (lab, pl) in EVALS.items()],
            "guard": ["Every 15 minutes the PC compares NinjaTrader's own cash with each eval's target: at the target for 5 minutes "
                      "without the bot standing it down = one alert.",
                      "A passed eval with a position still open 2 minutes later = one alert."]}


# ------------------------------------------------------------------------------------------------ the guard (pure)
def _norm_cash(row: dict):
    """(start, cash in start-based form) of an EVAL row, or (None, None) for a funded / odd row."""
    c = _f((row or {}).get("cash"))
    if c is None or c <= 0:
        return None, None
    start = 50000.0 if c >= 40000 else 25000.0 if c >= 12500 else None
    return (start, c) if start else (None, None)


def guard(lc_rows: dict, nt_rows: dict, pos: dict, now, seen: dict | None = None, sent: dict | None = None) -> tuple:
    """-> (alerts [{key, title, body}], seen). lc_rows = data/lifecycle.json rows; nt_rows = {Name: accounts.csv row with fresh};
    pos = {Name: [{side, qty}]} (engine/nt_truth.positions); seen = {key: first t NinjaTrader showed a pass}. Pure."""
    from . import lifecycle as LC
    from . import nt_truth as NT
    now = float(now)
    seen = dict(seen or {})
    sent = sent or {}
    day = dt.datetime.fromtimestamp(now, ET).date().isoformat()
    by_hash = {}
    for k, r in (lc_rows or {}).items():
        if isinstance(r, dict) and r.get("acct"):
            by_hash[str(r["acct"])] = (str(k), r)
    out = []
    live_keys = set()
    for name, row in (nt_rows or {}).items():
        h = LC.acct_hash(name)
        if h not in by_hash or not isinstance(row, dict):
            continue
        key, r = by_hash[h]
        label = str(r.get("label") or key)
        stage = r.get("stage")
        if stage == "passed":
            since = _f(r.get("since"), now) or now
            p = NT.side_of((pos or {}).get(name), row)
            u = _f(row.get("unrealized"))
            open_ = (p not in (None, "F")) or (p is None and row.get("fresh") and u not in (None, 0.0))
            ak = f"pass:open:{key}:{h}:{day}"
            if open_ and now - since >= OPEN_AFTER_PASS_S and ak not in sent:
                out.append({"key": ak, "title": f"{label} PASSED but a trade is still open on it ({p or 'open'})"[:120],
                            "body": (f"NinjaTrader shows a position on the passed {label}. No bot adds to it; it closes at its own stop / "
                                     "target. If MFFU already locked the account or you want it flat: close it in NinjaTrader.")[:600]})
            continue
        if stage in STAND_DOWN or stage in ("funded", "payout_ready") or "Rapid" in label or key in ("atlas", "rapid", "rapid2", "rapid3") or not row.get("fresh"):
            continue
        start, cash = _norm_cash(row)
        if start is None:
            continue
        tb = start + PLANS[plan_of("50K" if start >= 40000 else "25K")]["target"]
        sk = f"{key}:{h}"
        if cash >= tb - 1e-9:
            live_keys.add(sk)
            first = _f(seen.get(sk))
            if first is None:
                seen[sk] = int(now)
                continue
            ak = f"pass:nt:{sk}"
            if now - first >= NT_PASS_HOLD_S and ak not in sent:
                out.append({"key": ak, "title": f"{label}: NinjaTrader shows a PASS ({usd(cash)}), the bot still trades it"[:120],
                            "body": (f"NinjaTrader's cash {usd(cash)} is at / above the {usd(tb)} target for 5+ minutes, but the bot has not "
                                     f"stood {label} down (its book: {usd(r.get('bal'))}, stage {stage or 'eval'}). Pause it from the "
                                     "phone (Pause today) so nothing trades the passed eval, and tell Claude.")[:600]})
    for sk in list(seen):
        if sk not in live_keys:
            seen.pop(sk, None)                  # back under the target (or gone): the 5-minute clock starts again
    return out, seen


def evals_now(lc_rows: dict, nt_rows: dict) -> list:
    """The pps block rows: [label, stage, NinjaTrader balance (or the book), $ to the target] for the Builder evals. No ids."""
    from . import lifecycle as LC
    by_hash = {LC.acct_hash(n): r for n, r in (nt_rows or {}).items() if isinstance(r, dict)}
    out = []
    for k, r in sorted((lc_rows or {}).items()):
        if not isinstance(r, dict) or k in ("atlas", "rapid", "rapid2", "rapid3") or "Rapid" in str(r.get("label") or ""):
            continue
        if r.get("stage") not in (None, "eval", "passed"):
            continue
        nt = by_hash.get(r.get("acct"))
        start, cash = _norm_cash(nt) if nt and nt.get("fresh") else (None, None)
        bal = cash if cash is not None else _f(r.get("bal"))
        if bal is None:
            continue
        start = start or (50000.0 if bal >= 40000 else 25000.0)
        tb = start + PLANS[plan_of("50K" if start >= 40000 else "25K")]["target"]
        lab = str(r.get("label") or k)
        if re.search(r"\d{4,}|MFFU", lab):                # never a Name / number in the post: the plan's words instead
            lab = "Builder " + ("50K" if start >= 40000 else "25K") + " eval"
        out.append([lab[:24], r.get("stage") or "eval", round(bal), round(max(0.0, tb - bal)),
                    "nt" if cash is not None else "bot"])
    return out[:4]


# ------------------------------------------------------------------------------------------------ the PC
def _send(a: dict) -> bool:
    try:
        from . import alert_bus as AB
        r = AB.send_critical({"kind": "problem", "key": a["key"], "title": a["title"], "body": a["body"],
                              "notify_type": "problems", "report": True}, wait=True)
        return r in ("sent", "queued", "dup")
    except Exception:  # noqa: BLE001
        return False


def _inputs(root: str, folder=None, now=None):
    lc = (_rj(os.path.join(root, "data", "lifecycle.json"), {}) or {}).get("rows") or {}
    try:
        from . import nt_money as M
        from . import nt_truth as NT
        rows = M.rows(folder, now)
        if folder is None:
            from .ninjatrader import default_folder
            folder = default_folder()
        pos = NT.positions(folder) if folder and os.path.isdir(folder) else {}
    except Exception:  # noqa: BLE001
        rows, pos = {}, {}
    return lc, rows, pos


def tick(now=None, root: str = ROOT, sender=None, inputs=None) -> dict:
    """One run (tools/pc_report after_run): the guard's alerts (once each) + the pps rows -> data/pass_guard.json. Never raises."""
    now = time.time() if now is None else float(now)
    path = os.path.join(root, "data", STATE_NAME)
    try:
        lc, rows, pos = inputs if inputs is not None else _inputs(root, now=now)
        st = _rj(path, {}) or {}
        sent = st.get("sent") if isinstance(st.get("sent"), dict) else {}
        al, seen = guard(lc, rows, pos, now, st.get("seen"), sent)
        res = []
        for a in al:
            ok = bool((sender or _send)(a))
            if ok:
                sent[a["key"]] = int(now)
            res.append({**a, "sent": ok})
        cut = now - 40 * 86400
        sent = {k: v for k, v in sent.items() if (_f(v, now) or now) >= cut}
        st.update(t=int(now), seen=seen, sent=sent, evals=evals_now(lc, rows),
                  g=sum(1 for k, v in sent.items() if (_f(v, 0) or 0) >= now - 86400))
        _wj(path, st)
        return {"alerts": res, "evals": st["evals"]}
    except Exception as e:  # noqa: BLE001
        return {"error": e.__class__.__name__, "alerts": []}


def read_tiny(root: str = ROOT, now=None, max_age_s: int = 3 * 3600) -> dict | None:
    """The status post's "pps" block: {"e": [[label, stage, balance, to go, src], ...], "g": guard alerts in 24 h}. None = nothing."""
    st = _rj(os.path.join(root, "data", STATE_NAME))
    if not isinstance(st, dict) or not st.get("evals"):
        return None
    now = time.time() if now is None else float(now)
    if now - (_f(st.get("t"), 0.0) or 0.0) > max_age_s:
        return None
    return {"e": st["evals"][:4], "g": int(_f(st.get("g"), 0) or 0)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="engine.pass_protocol", description="eval pass protocol (read-only)")
    ap.add_argument("--site", action="store_true", help="write tools/web_public/business/pass.json")
    a = ap.parse_args(argv)
    if a.site:
        _wj(SITE_JSON, site(dt.date.today().isoformat()))
        print(f"wrote {os.path.relpath(SITE_JSON, ROOT)}")
        return 0
    lc, rows, _pos = _inputs(ROOT)
    for e in evals_now(lc, rows) or []:
        print(f"{e[0]}: {e[1]}, {usd(e[2])} ({e[4]}), {usd(e[3])} to the target")
    for k, (lab, pl) in EVALS.items():
        print(f"\n{lab} - when it passes:")
        for s in bot_does(pl):
            print("  bot: " + s)
        for i, s in enumerate(steps(pl), 1):
            print(f"  {i}. ({s['who']}) {s['t']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
