"""BLITZ graduation tracker (day-blitz-sim 2026-12-01): the forward numbers of BLITZ's Sim practice lane (engine/blitz_lane.py, REAL
NinjaTrader Sim fills) against the gate pre-registered on 2026-11-27 (tools/blitz_ladder.GATE, before the first forward trade; never
loosened) + the Sim step's slippage budget (blitz_ladder STEPS[1]: fills within 2 ticks of paper on average).

It only COUNTS and ASKS. It never arms, routes, sizes or switches anything. When the gate is met it writes ONE Decide card proposal
("BLITZ graduated: put it on <account> at <size>?") into data/blitz_grad.json; the status post carries it ("bzl" block) and the cloud
adds it to the Decide card (tools/web_public/business/decisions.json) with `python -X utf8 -m engine.blitz_grad decide`. The owner's yes
is needed, and after it the typed live phrase: nothing here can put BLITZ on a real account.

The gate (all on CLOSED Sim trades with a real fill, $ = the Sim book at $150 risk a trade, costs in):
  n >= 40, PF >= 1.30, PF >= 1.15 with one more tick each way, mean >= +0.08R, both halves net >= $0, max DD <= $1,500,
  slippage vs the paper/backtest fill <= 2 ticks a trade on average (entry + measured exits; + = worse than the model).
Shelved (no ask, the card is never written): after 15 trades PF < 0.90 or net <= -$900; max DD > $1,800 at any time; or, after 10
trades, slippage > 4 ticks a trade on average (the Sim step's stop rule).

    python -X utf8 -m engine.blitz_grad                  # the tracker now (data/blitz_lane_state.json)
    python -X utf8 -m engine.blitz_grad decide --feed <a saved PC status post> [--dry]
    python -X utf8 tools/blitz_grad_nightly.py [--dry]   # the cloud's nightly job: the PC's newest signed status post -> the card
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAD_NAME = "blitz_grad.json"
DECISIONS = os.path.join(ROOT, "tools", "web_public", "business", "decisions.json")
DECIDE_ID = "lab-graduated"     # e4-publabel2: neutral (it rides the public bzl / ck.bzg blocks and decisions.json); was "blitz-graduated"
TICK, PV = 0.25, 2.0
SIM_FROM = "2026-12-01"

# pre-registered 2026-11-27 (tools/blitz_ladder.GATE, tests/test_blitz_lane checks they are equal) + the Sim step's slippage budget
GATE = {"n": 40, "pf": 1.30, "pf_stress": 1.15, "mean_r": 0.08, "halves": 0.0, "max_dd": 1500.0}
SLIP_BUDGET = 2.0           # ticks a trade on average, worse than the model fill (blitz_ladder STEPS[1] "fills within 2 ticks of paper")
SHELVE = {"first": 15, "pf": 0.90, "sum_usd": -900.0, "dd": 1800.0, "slip": 4.0, "slip_first": 10}
DEFAULT_GA, DEFAULT_GS = "the ATLAS funded 25K (next to ATLAS)", "$150 risk a trade (about 1-3 micros)"
# wave-blitz-rt 2026-12-02: the graduation's free-text account / size ride the PUBLIC ntfy post (bzl, ck.bzg) and the public Decide card
# (tools/web_public/business/decisions.json). A real account id typed into data/blitz_lane.json (grad_account) must never get there:
# an id-like word (6+ letters/digits with a digit, not a Sim/Playback name) or an email -> the plain default words.
_ID_RX = re.compile(r"[A-Za-z0-9_-]*\d[A-Za-z0-9_-]{5,}")
_SIM_RX = re.compile(r"^(Sim|Playback)\d+$")


def public_text(s, default: str = "", n: int = 60) -> str:
    """Owner free text safe for a public post / card: no account-id-like word, no email; else `default`."""
    t = str(s or "").strip()[:n]
    if not t:
        return default
    if "@" in t or any(not _SIM_RX.match(m.group(0)) for m in _ID_RX.finditer(t)):
        return default
    return t


def public_sim(s) -> str:
    t = str(s or "").strip()
    return t if _SIM_RX.match(t) else "a Sim account"


# D7 re-RT 2026-12-02: the card lands in tools/web_public/business/decisions.json (public site): the hidden lane is "Lab lane" there
# and no code / file path rides it. Applied where the card leaves the PC's private files (card_from_feed, add_card).
_PAREN_PATH_RX = re.compile(r"\s*\([^()]*(?:engine|tools|data|research)/[^()]*\)")
_PATH_RX = re.compile(r"(?:engine|tools|data|research)/[\w./-]+|\b[\w-]+\.(?:py|json)\b")
PUBLIC_SOURCE = "the practice lane's tracker on the PC (its status post)"


def _neutral(t: str) -> str:
    t = _PAREN_PATH_RX.sub("", str(t))
    t = re.sub(r"(?i)\bBLITZ\b", "Lab lane", t)
    t = _PATH_RX.sub("the bot", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def public_card(item: dict) -> dict:
    """The Decide card as it may appear on the public site: neutral lane name, no paths (numbers and options unchanged)."""
    out = {}
    for k, v in (item or {}).items():
        if k == "source":
            out[k] = PUBLIC_SOURCE
        elif k == "from":
            out[k] = "lab_grad"
        elif isinstance(v, str) and k not in ("id", "status", "added"):
            out[k] = _neutral(v)
        else:
            out[k] = v
    return out


BACKTEST = "2026 backtest at $150 a trade: +$934 a month Jan-Jun, +$689 Jul-Nov; 2021-25 only about +$73 a month (weak)"


def _rj(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _wj(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, default=float)
    try:
        from . import fsutil
        fsutil.replace(tmp, p)
    except ImportError:
        os.replace(tmp, p)


def counted(trades: list) -> list:
    """The lane trades the gate counts: closed, a real Sim fill, a $ result, not excluded (the model skipped it), oldest first."""
    out = [t for t in trades or [] if isinstance(t, dict) and t.get("status") == "closed" and t.get("filled") and t.get("pnl") is not None
           and not t.get("exclude")]
    return sorted(out, key=lambda t: int(t.get("entry_t") or 0))


def _pf(u: list):
    gw, gl = sum(x for x in u if x > 0), -sum(x for x in u if x < 0)
    return round(gw / gl, 2) if gl else (None if not gw else 99.0)


def _dd(u: list) -> float:
    eq = pk = dd = 0.0
    for x in u:
        eq += x
        pk = max(pk, eq)
        dd = min(dd, eq - pk)
    return round(dd, 2)


def _mean(xs: list):
    xs = [float(x) for x in xs if x is not None]
    return round(sum(xs) / len(xs), 2) if xs else None


def stats(trades: list) -> dict:
    """Trades, wins, PF (+ one more tick each way), net $, mean R, max DD, halves, $/month, trades/week, slippage in ticks."""
    rows = counted(trades)
    n = len(rows)
    u = [float(t["pnl"]) for t in rows]
    us = [float(t["pnl"]) - 2 * TICK * PV * int(t.get("filled") or 1) for t in rows]
    out = {"n": n, "wins": sum(1 for x in u if x > 0), "pf": _pf(u), "pf_stress": _pf(us), "net": round(sum(u), 2),
           "net_stress": round(sum(us), 2), "dd": _dd(u), "mean_r": _mean([t.get("R") for t in rows])}
    h = n // 2
    out["halves"] = [round(sum(u[:h]), 2), round(sum(u[h:]), 2)] if n >= 2 else None
    si = [t.get("slip_in") for t in rows if t.get("slip_in") is not None]
    so = [t.get("slip_out") for t in rows if t.get("slip_out") is not None]
    out["slip_in"], out["slip_out"], out["n_slip_out"] = _mean(si), _mean(so), len(so)
    out["slip"] = None if out["slip_in"] is None else round(out["slip_in"] + (out["slip_out"] or 0.0), 2)
    if rows:
        d0, d1 = dt.date.fromisoformat(rows[0]["day"]), dt.date.fromisoformat(rows[-1]["day"])
        days = (d1 - d0).days + 1
        out.update({"from": rows[0]["day"], "to": rows[-1]["day"], "per_week": round(n / max(1.0, days / 7), 1),
                    "per_month": round(sum(u) / max(1 / 21, days / 30.4))})
    return out


def verdict(st: dict) -> dict:
    """{"state": collecting | graduated | shelved, "checks": [[name, ok, words]], "why"}."""
    n = int(st.get("n") or 0)
    pf, pfs, net, dd, mr, sl = st.get("pf"), st.get("pf_stress"), st.get("net") or 0.0, st.get("dd") or 0.0, st.get("mean_r"), st.get("slip")
    shelve = []
    if n >= SHELVE["first"] and pf is not None and pf < SHELVE["pf"]:
        shelve.append(f"PF {pf} < {SHELVE['pf']} after {n} trades")
    if n >= SHELVE["first"] and net <= SHELVE["sum_usd"]:
        shelve.append(f"net ${net:,.0f} <= ${SHELVE['sum_usd']:,.0f} after {n} trades")
    if -dd > SHELVE["dd"]:
        shelve.append(f"max DD ${-dd:,.0f} > ${SHELVE['dd']:,.0f}")
    if n >= SHELVE["slip_first"] and sl is not None and sl > SHELVE["slip"]:
        shelve.append(f"slippage {sl} ticks a trade > {SHELVE['slip']} (real fills too far from the model)")
    hv = st.get("halves") or [None, None]
    checks = [["trades", n >= GATE["n"], f"{n} of {GATE['n']}"],
              ["PF", pf is not None and pf >= GATE["pf"], f"{pf} (need {GATE['pf']})"],
              ["PF +1 tick", pfs is not None and pfs >= GATE["pf_stress"], f"{pfs} (need {GATE['pf_stress']})"],
              ["mean R", mr is not None and mr >= GATE["mean_r"], f"{mr} (need +{GATE['mean_r']})"],
              ["halves", all(h is not None and h >= GATE["halves"] for h in hv), f"{hv} (both >= $0)"],
              ["max DD", -dd <= GATE["max_dd"], f"${-dd:,.0f} (max ${GATE['max_dd']:,.0f})"],
              ["slippage", sl is not None and sl <= SLIP_BUDGET, f"{sl} ticks a trade (budget {SLIP_BUDGET})"]]
    if shelve:
        return {"state": "shelved", "checks": checks, "why": "; ".join(shelve)}
    if all(c[1] for c in checks):
        return {"state": "graduated", "checks": checks, "why": "every gate check passed"}
    miss = [c[0] for c in checks if not c[1]]
    return {"state": "collecting", "checks": checks, "why": "not yet: " + ", ".join(miss)}


def card(st: dict, cfg: dict | None = None, day: str | None = None) -> dict:
    """The Decide card item (business/decisions.json schema, tools/learn_night.decide_item's full form)."""
    cfg = cfg or {}
    acct = public_text(cfg.get("grad_account"), DEFAULT_GA)      # wave-blitz-rt: the card is public (decisions.json)
    size = public_text(cfg.get("grad_size"), DEFAULT_GS)
    sim = public_sim(cfg.get("account"))
    pm = int(st.get("per_month") or 0)
    return {"id": DECIDE_ID, "question": f"BLITZ graduated: put it on {acct} at {size}?",
            "why": (f"BLITZ passed its forward gate on the practice account {sim}: {st.get('n')} real Sim fills, PF {st.get('pf')}, "
                    f"net ${st.get('net', 0):,.0f} at $150 a trade, max DD ${-(st.get('dd') or 0):,.0f}, slippage {st.get('slip')} ticks "
                    f"a trade (budget {SLIP_BUDGET:g}).")[:240],
            "impact": (f"Practice pace about ${pm:+,} a month at $150 a trade. {BACKTEST}. A yes changes nothing by itself.")[:240],
            "impact_usd": pm, "usd_month": pm, "options": ["yes", "no", "later"], "status": "open",
            "source": "engine/blitz_lane.py (Sim fills) + engine/blitz_grad.py on the PC (data/blitz_grad.json, status block bzl)",
            "applies": ("YES = Claude prepares BLITZ on that account DISARMED (engine/account_c or the Rapid BLITZ switch); you arm it "
                        "with the typed live phrase. 40 trades cannot prove an edge: 2021-25 was close to zero."),
            "risk": "One bad month at $150 a trade: about -$1,300 (the 2026 backtest's max drawdown).",
            "added": day or dt.date.today().isoformat(), "from": "blitz_grad"}


def evaluate(trades: list, cfg: dict | None = None, prev: dict | None = None, now: float | None = None) -> dict:
    """The tracker's file content. A graduation (with its card) or a shelving is kept once reached (pre-registered: never re-scored
    into or out of it by later trades); the numbers keep updating."""
    now = float(now or time.time())
    st = stats(trades)
    v = verdict(st)
    prev = prev if isinstance(prev, dict) else {}
    out = {"v": 1, "t": int(now), "gate": dict(GATE, slip=SLIP_BUDGET), "stats": st, **v}
    if prev.get("state") in ("graduated", "shelved"):
        out.update({k: prev.get(k) for k in ("state", "why", "since", "card")})
    elif v["state"] in ("graduated", "shelved"):
        out["since"] = dt.datetime.fromtimestamp(now).strftime("%Y-%m-%d")
        if v["state"] == "graduated":
            out["card"] = card(st, cfg, out["since"])
    out["line"] = line(out)
    return out


def line(g: dict) -> str:
    st = g.get("stats") or {}
    n = int(st.get("n") or 0)
    if g.get("state") == "graduated":
        return f"BLITZ GRADUATED on Sim ({n} trades, PF {st.get('pf')}, ${st.get('net', 0):+,.0f}): your yes is on the Decide card"
    if g.get("state") == "shelved":
        return f"BLITZ shelved on Sim ({g.get('why')}): no ask"
    if not n:
        return f"BLITZ Sim: 0 of {GATE['n']} trades to graduate"
    return (f"BLITZ Sim: {n} of {GATE['n']} trades, PF {st.get('pf')}, ${st.get('net', 0):+,.0f}, DD ${-(st.get('dd') or 0):,.0f}, "
            f"slip {st.get('slip')} t")


def tiny(g: dict | None) -> dict | None:
    """The graduation part of the status block: n / need / pf / net / dd / slip / g state (+ the card id once graduated)."""
    if not isinstance(g, dict):
        return None
    st = g.get("stats") or {}
    out = {"n": int(st.get("n") or 0), "need": GATE["n"], "pf": st.get("pf"), "net": round(float(st.get("net") or 0)),
           "dd": round(float(st.get("dd") or 0)), "slip": st.get("slip"), "g": g.get("state") or "collecting"}
    if g.get("state") == "graduated" and isinstance(g.get("card"), dict):
        out["card"] = g["card"]["id"]
    return out


def save(root: str, g: dict):
    _wj(os.path.join(root, "data", GRAD_NAME), g)


def load(root: str = ROOT) -> dict | None:
    g = _rj(os.path.join(root, "data", GRAD_NAME))
    return g if isinstance(g, dict) else None


# ------------------------------------------------------------------------------------------------ the cloud: the Decide card
def add_card(item: dict, path: str = DECISIONS) -> dict:
    """Add the graduation card to the Decide list once (an id already there, any status, is never added again)."""
    doc = _rj(path)
    if not isinstance(doc, dict) or not isinstance(doc.get("items"), list):
        return {"ok": False, "why": "decisions.json missing or not the Decide card"}
    if not isinstance(item, dict) or item.get("id") != DECIDE_ID or "$" not in str(item.get("impact")):
        return {"ok": False, "why": "not a BLITZ graduation card"}
    if any(str(i.get("id")) == DECIDE_ID for i in doc["items"]):
        return {"ok": True, "added": False, "why": "already on the Decide card"}
    doc["items"] = doc["items"] + [dict(public_card(item), status="open")]
    doc["updated"] = dt.date.today().isoformat()
    _wj(path, doc)
    return {"ok": True, "added": True}


def card_from_feed(feed) -> dict | None:
    """The status post's "bzl" block -> the card (rebuilt from its numbers: the post carries only the card id). None unless graduated."""
    b = feed.get("bzl") if isinstance(feed, dict) else None
    if not (isinstance(b, dict) and b.get("g") == "graduated") and isinstance(feed, dict):
        b = (feed.get("ck") or {}).get("bzg") if isinstance(feed.get("ck"), dict) else None   # wave-blitz: ck rides every post
    if not isinstance(b, dict) or b.get("g") != "graduated":
        return None
    n = b.get("f") if b.get("f") is not None else b.get("n")   # "f" = forward (graduation) trades; "n" in lane_tiny is today's closes
    st = {"n": n, "pf": b.get("pf"), "net": b.get("net") or 0, "dd": b.get("dd") or 0, "slip": b.get("slip"),
          "per_month": b.get("pm") or 0}
    return public_card(card(st, {"account": b.get("account"), "grad_account": b.get("ga"), "grad_size": b.get("gs")}, b.get("since")))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="engine.blitz_grad")
    ap.add_argument("cmd", nargs="?", choices=("show", "decide"), default="show")
    ap.add_argument("--feed", help="a saved merged PC status post (JSON); the nightly job is tools/blitz_grad_nightly.py")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "decide":
        if not a.feed:          # wave-blitz: tools/web_public/status_feed.json is the ntfy topic's address, not a status post
            print("No PC status given: run python -X utf8 tools/blitz_grad_nightly.py (reads the PC's newest signed status post), "
                  "or pass --feed <a saved status post>.")
            return 2
        f = _rj(a.feed)
        if isinstance(f, dict) and not f.get("bzl") and isinstance(f.get("ext"), dict):
            f = f["ext"]
        c = card_from_feed(f)
        if c is None:
            print("BLITZ has not graduated: no Decide card.")
            return 0
        if a.dry:
            print(json.dumps(c, indent=1))
            return 0
        print(json.dumps(add_card(c)))
        return 0
    from . import blitz_lane as BL
    S = BL.load_state(ROOT)
    g = evaluate(S.get("trades") or [], BL.load_cfg(ROOT), load(ROOT))
    print(g["line"])
    for c in g["checks"]:
        print(f"  {'OK ' if c[1] else '...'} {c[0]}: {c[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
