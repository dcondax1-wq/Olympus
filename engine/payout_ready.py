"""PAYOUT READINESS per account (wave-mffurules 2026-12-02, owner: "as we get closer to payouts really lock in on stuff. We have
to win"). REPORTING ONLY: never trades, sizes, arms or requests a payout.

One small block "pr" in the PC's status post (tools/pc_report.full, an ext block after "k7"): for every real MFFU account, how far
it is from passing (an eval), from the next payout request (funded) and from EVERY rule limit that can cost a payout or the
account, in $ and days, plus one plain line the phone shows as is. Built AFTER engine/nt_money.overlay, so balance / profit /
room / today are NinjaTrader's own numbers whenever its row is fresh ("src": "nt"); else the bot's book ("bot").

The rules (docs/ACCOUNT_RULES.md, research/lit/mffu_rules.json; tests.test_payout_ready checks them against engine/funded_life.PLANS
and engine/rapid.PLANS so they never drift):
  every account   EOD trailing max loss (open losses count: room = closed balance - floor), soft daily loss (a pause, never a fail),
                  max contracts, 7 calendar days without a trade = can be closed (engine/clock7 "k7")
  Builder eval    target, 1 day min, no consistency, news allowed
  Rapid EOD eval  target, 4 days min, best day <= 30% of the profit at the pass
  Builder funded  buffer $1,100 / $2,100; request $250-$1,000 / $500-$2,000; 2 traded days a cycle; best day <= 50% of the cycle
                  (soft: trade more days); the first request 48 h after the first funded trade; payouts 2+ need the minimum made
                  since the last one; the bot stops at payout #4 (#5 = live, every sim account sleeps). The owner's plan: ATLAS asks
                  its FIRST payout at MFFU's minimum (first_at_min), later ones at the max.
  Rapid funded    buffer $1,100 (25K) / $2,100 (50K), $500 min, no max, daily, $250 / $500 net since the last, news banned
                  (-2 / +2 min), the bot keeps a $500 / $1,000 cushion above the buffer

Row keys (short: the ext post is ~3.8 KB):
  nm  the owner's name ("Zlarior 50K", "ATLAS 25K funded"), never an id     s   "eval" | "funded"
  src "nt" | "bot"      rm  $ to the max-loss floor     dl  [$ left of today's soft daily loss, the limit]     mc  max micros
  ps  $ to pass (eval)  dy  [traded days, needed] (Rapid eval: 4; funded: this cycle's, 2)   bd  [best day %, max %] when a rule
  ia  calendar days left on the 7-day rule        nx  funded: $ of profit still to make before the next request (the bot's plan)
  pa  funded: what MFFU would pay today (0 = not yet)     ef  first request day (funded, before it)     pn  payouts taken
  lv  "ok" | "warn" | "bad" (the closest limit)   ln  the plain line
Never raises; None when there is no account.
"""
from __future__ import annotations

import re

from .funded_life import PLANS as BUILDER

RAPID = {"rapid25k": {"start": 25000.0, "target": 1500.0, "mll": 1000.0, "dll": 500.0, "max_micros": 20, "min_days": 4, "cons": 0.30,
                      "buffer": 1100.0, "pay_min": 500.0, "cushion": 500.0, "since": 250.0, "split": 0.9},
         "rapid50k": {"start": 50000.0, "target": 3000.0, "mll": 2000.0, "dll": 1000.0, "max_micros": 30, "min_days": 4, "cons": 0.30,
                      "buffer": 2100.0, "pay_min": 500.0, "cushion": 1000.0, "since": 500.0, "split": 0.9}}
BUILDER_EVAL = {"builder50k": {"target": 3000.0, "min_days": 1}, "builder25k": {"target": 1500.0, "min_days": 1}}
STOP_AT = 4                      # payouts 1-4 only (engine/payout_autopilot.BUILDER_LAST)
SKIP_IDS = ("acct_c", "blitz")   # BLITZ's account C: paper / hidden


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def _i(x):
    v = _f(x)
    return None if v is None else int(round(v))


def usd(x) -> str:
    v = _f(x) or 0.0
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}"


def plan_key(plan=None, name=None, start=None, aid=None) -> str:
    """builder50k | builder25k | rapid25k | rapid50k from the account's words and start balance."""
    t = f"{plan or ''} {name or ''} {aid or ''}".lower()
    s = _f(start)
    big = (s is not None and s > 40000) or bool(re.search(r"\b50\s*k", t))
    if s is None and not big and not re.search(r"\b25\s*k", t):
        big = True                                   # unknown size: the 50K's (larger) limits are never used to say "safe"
    if "rapid" in t:
        return "rapid50k" if big else "rapid25k"
    return "builder50k" if big else "builder25k"


def rules(key: str, funded: bool) -> dict:
    if key.startswith("rapid"):
        R = dict(RAPID[key])
        if funded:
            R["min_days"], R["cons"] = None, None    # Rapid funded: no consistency, min days not stated
        return R
    P = BUILDER[key]
    R = {"start": P["start"], "mll": P["mll"], "dll": P["dll"], "max_micros": P["max_micros"]}
    if funded:
        R.update(buffer=P["buffer"], pay_min=P["pay_min"], pay_max=P["pay_max"], cons=P["cons"], cycle_days=P["cycle_days"],
                 ask_above=P["ask_above"], split=P["split"], min_days=None)
    else:
        R.update(BUILDER_EVAL[key], cons=None)
    return R


def _level(rm, mll, dl_left, ia, extra=None) -> str:
    lv = "ok"
    if rm is not None and mll:
        lv = "bad" if rm < 0.25 * mll else "warn" if rm < 0.5 * mll else lv
    if dl_left is not None and dl_left <= 0:
        lv = "bad"
    if ia is not None:
        lv = "bad" if ia <= 1 else ("warn" if ia <= 3 and lv == "ok" else lv)
    if extra in ("warn", "bad") and lv == "ok":
        lv = extra
    return lv


def row(nm, funded: bool, key: str, card: dict, mf: dict | None, k7: dict | None, src=None, today: str | None = None) -> dict:
    """One account's readiness (pure). card = the post's numbers (balance, profit, floor, room, to_target, today, dll ...)."""
    R = rules(key, funded)
    c, m, f = _d(card), _d(mf), _d(_d(mf).get("f"))
    start = _f(c.get("start_balance")) or R["start"]
    bal = _f(c.get("balance"))
    if bal is not None and bal < start * 0.5:        # a zero-based (MFFU sim funded) balance
        bal += start
    profit = _f(c.get("profit"))
    if profit is None and bal is not None:
        profit = bal - start
    rm = _f(c.get("room"))
    if rm is None and bal is not None and _f(c.get("floor")) is not None:
        fl = _f(c.get("floor"))
        rm = bal - (fl + start if fl < start * 0.5 else fl)
    rm = None if rm is None else max(0.0, rm)
    dll = _f(c.get("dll")) or R["dll"]
    tpnl = _f(c.get("today_pnl")) if c.get("today_pnl") is not None else _f(c.get("today"))
    dl_left = round(dll + min(0.0, tpnl or 0.0), 2) if dll else None
    ia = _i(_d(k7).get("left"))
    out = {"nm": str(nm)[:32], "s": "funded" if funded else "eval", "src": src or c.get("src") or "bot",
           "rm": _i(rm), "dl": [_i(dl_left), _i(dll)] if dll else None, "mc": int(R["max_micros"]), "ia": ia}
    parts, extra = [], None
    if not funded:
        tgt = _f(c.get("to_target"))
        if tgt is None and profit is not None:
            tgt = max(0.0, R["target"] - profit)
        out["ps"] = _i(tgt)
        parts.append("PASSED (target reached)" if tgt is not None and tgt <= 0 else f"{usd(tgt)} to pass" if tgt is not None else "target ?")
        td = _i(m.get("td")) or 0
        if (R.get("min_days") or 1) > 1:
            out["dy"] = [td, int(R["min_days"])]
            if td < R["min_days"]:
                parts.append(f"{td} of {int(R['min_days'])} trading days")
        if R.get("cons") and profit is not None:
            best = _f((m.get("bd") or [None, None])[1]) if isinstance(m.get("bd"), list) else None
            if best is not None and best > 0:
                cap = R["cons"] * max(R["target"], profit)
                pct = round(100.0 * best / max(R["target"], profit, 1.0))
                out["bd"] = [pct, int(R["cons"] * 100)]
                if best > cap:
                    need = best / R["cons"] - max(R["target"], profit)
                    parts.append(f"best day {pct}% (max {int(R['cons'] * 100)}%): {usd(need)} more profit before the pass counts")
                    extra = "warn"
    else:
        parts += _funded_parts(out, R, key, f, profit, m, today)
        if out.get("pn") is not None and out["pn"] >= STOP_AT:
            extra = "warn"
    if rm is not None:
        parts.append(f"floor {usd(rm)} away")
    if dl_left is not None:
        parts.append(f"day loss {usd(max(0.0, dl_left))} of {usd(dll)} left" + (" (PAUSED today)" if dl_left <= 0 else ""))
    parts.append(f"max {int(R['max_micros'])} micros")
    if ia is not None:
        parts.append(f"7-day rule: {ia} day{'s' if ia != 1 else ''} left" if ia > 0 else "7-day rule: TRADE TODAY")
    if key.startswith("rapid") and funded:
        parts.append("news banned -2/+2 min")
    out["lv"] = _level(rm, R["mll"], dl_left, ia, extra)
    out["ln"] = (f"{out['nm']}: " + " | ".join(parts))[:300]
    return {k: v for k, v in out.items() if v is not None}


def _funded_parts(out: dict, R: dict, key: str, f: dict, profit, m: dict, today=None) -> list:
    parts = []
    p = profit or 0.0
    pn = _i(f.get("pn")) or 0
    out["pn"] = pn
    if key.startswith("rapid"):
        keep = R["buffer"] + R["cushion"]
        out["nx"] = _i(max(0.0, keep + R["pay_min"] - p))
        mffu = max(0.0, p - R["buffer"])
        out["pa"] = _i(mffu) if mffu >= R["pay_min"] else 0
        parts.append(("REQUEST today: " + usd(p - keep)) if out["nx"] == 0 else
                     f"{usd(out['nx'])} to the next payout ({usd(R['pay_min'])} above the {usd(R['buffer'])} buffer + the bot's {usd(R['cushion'])})")
        if pn:
            parts.append(f"needs {usd(R['since'])} net since the last payout")
        return parts
    if pn >= STOP_AT:
        out["nx"], out["pa"] = 0, 0
        return [f"{pn} payouts taken: do NOT take #5 (MFFU moves you to live, every sim sleeps): close it"]
    first_min = bool(f.get("fm")) or False
    ask = R["pay_min"] if first_min else R["ask_above"]
    goal = R["buffer"] + ask
    out["nx"] = _i(max(0.0, goal - p))
    cp = _f(f.get("cp"))
    cyc = cp if cp is not None else p
    if not pn and out.get("src") == "nt":
        cyc = p                                       # no payout yet: the cycle = all the funded profit, NinjaTrader's (the book can lag)
    best = _f(f.get("bd"))
    cd = _i(f.get("cd"))
    if cd is not None:
        out["dy"] = [cd, int(R["cycle_days"])]
    cons_ok = True
    if best is not None and best > 0 and cyc and cyc > 0:
        pct = round(100.0 * best / cyc)
        out["bd"] = [pct, int(R["cons"] * 100)]
        cons_ok = best <= R["cons"] * cyc + 1e-9
    above = p - R["buffer"]
    ef = str(f.get("ef") or "")[:10] or None
    since_ok = not pn or (cp is not None and cp >= R["pay_min"])
    mffu_ok = above >= R["pay_min"] and cons_ok and (cd is None or cd >= R["cycle_days"]) and since_ok and f.get("st") != "lost"
    out["pa"] = _i(min(R["pay_max"], above)) if mffu_ok else 0
    if ef and (today is None or ef > today) and f.get("st") not in ("eligible", "ready"):
        out["ef"] = ef
        out["pa"] = 0
    what = f"payout #{pn + 1} ({usd(ask)}{', MFFU minimum' if first_min else ''}) at {usd(goal)} profit"
    parts.append(f"{what}: {usd(out['nx'])} to go" if out["nx"] else f"{what}: REACHED")
    if out["pa"] and out["nx"] == 0 and not out.get("ef"):
        parts[-1] += f" - REQUEST {usd(out['pa'])} after the close"
    if cd is not None and cd < R["cycle_days"]:
        parts.append(f"{cd} of {int(R['cycle_days'])} traded days this cycle")
    need = (best / R["cons"] - cyc) if (not cons_ok and best is not None) else 0.0
    if need > (out["nx"] or 0):                       # still binding at the payout line (else making the $ fixes it too)
        parts.append(f"best day {out['bd'][0]}% of the cycle (max {out['bd'][1]}%): {usd(need)} more profit on other days")
    if out.get("ef"):
        parts.append(f"first request from {out['ef']}")
    if pn and not since_ok:
        parts.append(f"needs {usd(R['pay_min'])} made since the last payout")
    if pn == STOP_AT - 1:
        parts.append("the next one is #4, the LAST")
    return parts


def build(out: dict | None, now=None) -> dict | None:
    """The "pr" block from the status post being built (tools/pc_report.full, after nt_money.overlay): accounts[] + board.atlas +
    mf + k7. Never raises."""
    try:
        o = _d(out)
        today = _today(now)
        mf = {str(_d(r).get("id")): _d(r) for r in _d(o.get("mf")).get("a") or [] if isinstance(r, dict)}
        k7 = {str(_d(r).get("id")): _d(r) for r in _d(o.get("k7")).get("a") or [] if isinstance(r, dict)}
        rows, seen = [], set()
        for a in o.get("accounts") or []:
            if not isinstance(a, dict) or not a.get("id") or a.get("source") in ("cloud", "pc_blitz") or str(a["id"]) in SKIP_IDS:
                continue
            if a.get("kind") not in ("eval", "funded"):
                continue
            aid = str(a["id"])
            ev = _d(a.get("eval"))
            if ev.get("balance") is None and ev.get("room") is None:
                continue
            funded = a.get("kind") == "funded" or str(ev.get("status") or "").lower() == "funded"
            key = plan_key(a.get("plan"), a.get("name"), ev.get("start_balance"), aid)
            nm = _d(mf.get(aid)).get("nm") or _name(aid, a.get("name"), a.get("plan"), funded)
            rows.append(row(nm, funded, key, ev, mf.get(aid), k7.get(aid), src=a.get("src"), today=today))
            seen.add(aid)
        c = _d(_d(o.get("board")).get("atlas"))
        if c and c.get("balance") is not None and "atlas" not in seen and not c.get("off"):
            funded = str(c.get("status") or "").lower() == "funded" or bool(_d(mf.get("atlas")).get("f"))
            key = plan_key(c.get("plan") or "25K", c.get("name"), None, "atlas")
            nm = _d(mf.get("atlas")).get("nm") or _name("atlas", "ATLAS", c.get("plan") or "Builder 25K", funded)
            card = {**c, "today": c.get("today_pnl")}
            rows.append(row(nm, funded, key, card, mf.get("atlas"), k7.get("atlas"), src=c.get("src"), today=today))
        if not rows:
            return None
        rank = {"bad": 0, "warn": 1, "ok": 2}
        rows.sort(key=lambda r: (rank.get(r.get("lv"), 3), r.get("s") != "funded"))
        return {"v": 1, "a": rows[:6]}
    except Exception:  # noqa: BLE001
        return None


def _today(now) -> str | None:
    try:
        from .clock7 import trading_day
        import time
        return trading_day(int(now if now is not None else time.time()))
    except Exception:  # noqa: BLE001
        return None


def _name(aid, name, plan, funded) -> str:
    try:
        from .mffu_view import owner_name
        return owner_name(aid, name, plan, "funded" if funded else "eval")
    except Exception:  # noqa: BLE001
        return "Account"


def cut(pr: dict | None, level: int) -> None:
    """Make the block smaller for the ext post: 1 = drop the numbers (the plain lines stay), 2 = shorter lines, 3 = name + level +
    a 90-character line only (the leftover room after every other block)."""
    for r in _d(pr).get("a") or []:
        if not isinstance(r, dict):
            continue
        for k in ("dl", "mc", "dy", "bd", "ef", "src", "pa"):
            r.pop(k, None)
        if level >= 2 and isinstance(r.get("ln"), str):
            r["ln"] = r["ln"][:140]
        if level >= 3:
            for k in [k for k in r if k not in ("nm", "lv", "ln", "s")]:
                r.pop(k, None)
            if isinstance(r.get("ln"), str):
                r["ln"] = r["ln"][:90]


def text(pr: dict | None) -> str:
    """The block as plain lines (CLI, the 16:15 summary): the worst account first."""
    rows = _d(pr).get("a") or []
    return "\n".join(("!! " if r.get("lv") == "bad" else "! " if r.get("lv") == "warn" else "") + str(r.get("ln")) for r in rows)
