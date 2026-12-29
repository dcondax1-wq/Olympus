"""THE PAPER DESK: every frozen rule we are watching, one command, one table (night 2026-12-28). Paper only: reads data/NQ_5m.csv, sends no order,
uses no network, writes only research/paper_desk/. Marks and rules: research/paper_desk/rules.json. How it works: research/paper_desk/README.md.

    python -X utf8 tools/paper_desk.py              # after the data pull: logs the new finished days, prints the table (about 10 seconds)
    python -X utf8 tools/paper_desk.py --dry        # the same, writes nothing
    python -X utf8 tools/paper_desk.py --report     # the last table again, runs nothing

Exit 0 = fine, 1 = a rule could not run today (its days wait for the next run), 2 = a frozen rule or its marks were edited (never re-freeze: tell the lead).
What it never does: change a logged trade, count a day from before the rule was frozen, look twice at a card mark, or arm anything. CARD = a yes / no question for the owner."""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESK = os.path.join(ROOT, "research", "paper_desk")
BARS = os.path.join(ROOT, "data", "NQ_5m.csv")
SETTLED = 5                                                    # a day with holes or an early close is logged once this many later days exist


def _load(path, default):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


def _save(path, text):
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(path + ".tmp", path)


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()


def finished(path=BARS):
    """-> (the trading days that are over and complete, the newest day in the file). A day starts 18:00 ET the evening before."""
    import pandas as pd
    t = pd.to_datetime(pd.read_csv(path, usecols=["time"])["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    day = (t + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d"); m = t.dt.hour * 60 + t.dt.minute
    n = ((m >= 570) & (m < 960)).groupby(day).sum(); days = list(n.index)
    return [d for k, d in enumerate(days) if n[d] == 78 or k < len(days) - SETTLED], days[-1]


def run_source(src):
    """one lane in its own process -> {"ok", "hash", "trades"} or {"error"}"""
    try:
        p = subprocess.run([sys.executable, "-X", "utf8", os.path.join(DESK, "adapters.py"), src], capture_output=True, text=True, encoding="utf-8", timeout=150, cwd=ROOT)
        if p.returncode:
            return {"error": (p.stderr.strip().splitlines() or ["no message"])[-1][:200]}
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception as e:  # noqa: BLE001
        return {"error": f"{e.__class__.__name__}: {e}"[:200]}


def fingerprint(rule, code):
    """what may never change once a rule is on the desk: its marks, its code, its files"""
    files = {f: (_sha(os.path.join(ROOT, f)) if os.path.exists(os.path.join(ROOT, f)) else "missing") for f in rule["files"]}
    return {"marks": hashlib.sha256(json.dumps(rule, sort_keys=True).encode()).hexdigest(), "code": code, **files}


def log_rule(rule, got, book, days, newest, today):
    """adds the new finished days of one rule to its book (append only). -> None or why it is broken / could not run"""
    rid = rule["id"]
    if "error" in got:
        return "ERROR", got["error"]
    fp = fingerprint(rule, got["hash"][rid])
    if "frozen" not in book:
        if newest >= rule["day_one"]:
            return "BROKEN", f"day one {rule['day_one']} is not after the newest bar ({newest}): it would count days already seen"
        book.update(frozen=fp, frozen_on=today, sessions={}, trades=[], differs=[])
    if not got["ok"][rid] or book["frozen"] != fp:
        ch = sorted(k for k in set(fp) | set(book["frozen"]) if fp.get(k) != book["frozen"].get(k))
        return "BROKEN", "edited after the freeze: " + (", ".join(ch) or "the lane's own check failed")
    byday = {}
    for t in got["trades"][rid]:
        byday.setdefault(t[0], []).append(t)
    for d in days:
        if d < rule["day_one"]:
            continue
        new = byday.get(d, [])
        if d not in book["sessions"]:
            book["sessions"][d] = today; book["trades"] += new
        else:                                                  # an old day never changes in the log; a different replay is only noted
            old = [t for t in book["trades"] if t[0] == d]
            if ([t[:4] for t in old] != [t[:4] for t in new] or any(abs(a[4] - b[4]) > .5 for a, b in zip(old, new))) and d not in book["differs"]:
                book["differs"].append(d)
    book["trades"].sort(key=lambda t: t[0])                    # stable: the order inside a day stays
    return None


def judge(rule, trades):
    """one rule's logged trades -> numbers + state. The card mark is read once, on exactly the first `card_at` trades."""
    u = [t[4] for t in trades]; n = len(u); c = peak = drop = low = 0.0; stopped = None
    for t in trades:
        c += t[4]; peak = max(peak, c); drop = max(drop, peak - c); low = min(low, c)
        if stopped is None and (low if rule["stop_kind"] == "below start" else -drop) <= rule["stop"]:
            stopped = t[0]
    pf = lambda x: (sum(v for v in x if v > 0) / -sum(v for v in x if v < 0)) if any(v < 0 for v in x) else (math.inf if x else None)
    first, last, need = rule["first_look"], rule["card_at"], rule.get("must")
    if stopped:
        st = "STOPPED"
    elif need and n >= need["at"] and sum(u[:need["at"]]) < need["net"]:
        st = "FAILED"
    elif n >= last:
        st = "CARD" if (sum(u[:last]) >= rule["card_net"] if "card_net" in rule else pf(u[:last]) >= rule["card_pf"]) else "FAILED"
    else:
        st = "FIRST LOOK" if n >= first else "RUNNING"
    wait = lambda k: max(0, math.ceil((k - n) / (rule["per_week"] / 5)))
    p = pf(u)
    return dict(id=rule["id"], name=rule["name"], state=st, trades=n, wins=sum(v > 0 for v in u), net=round(sum(u), 2), pf=None if p is None or p == math.inf else round(p, 2), worst_drop=round(-drop, 2) if drop else 0.0,
                stop=rule["stop"], stop_kind=rule["stop_kind"], stop_hit=stopped, first_look=first, days_to_first_look=wait(first), card_at=last, days_to_card=wait(last), sum_of=rule.get("sum_of", []))


SAY = {"RUNNING": "too early", "FIRST LOOK": "check fills and code only", "CARD": "yes / no card for the owner", "FAILED": "missed its mark, off the desk", "STOPPED": "stop line hit, off the desk",
       "BROKEN": "RULE EDITED, not scored", "ERROR": "could not run today"}


def table(doc):
    usd = lambda v: f"{'-' if v < 0 else '+' if v > 0 else ''}${abs(v):,.0f}"
    out = [f"PAPER DESK, 1 MNQ, real costs, no orders. Days counted from {doc['day_one']}: {doc['sessions']}. Bars to {doc['bars_to']}.", "",
           "| Rule | Paper trades | $ so far | Worst drop | Trading days to first look | Stop line | State |", "|---|---|---|---|---|---|---|"]
    for r in doc["rules"]:
        hit = f"HIT {r['stop_hit']}" if r["stop_hit"] else f"{usd(r['stop'])}, not hit"
        out.append(f"| {r['name']}{' (already counted above)' if r['sum_of'] else ''} | {r['trades']} | {usd(r['net'])} | {usd(r['worst_drop'])} | {r['days_to_first_look'] or 'done'} | {hit} | {SAY[r['state']]} |")
    for r in doc["rules"]:
        if r.get("why"):
            out.append(f"\n{r['state']} {r['id']}: {r['why']}")
        if r.get("differs"):
            out.append(f"\nNOTE {r['id']}: the bars of {', '.join(r['differs'][-5:])} changed after the day was logged. The log keeps the first version.")
    return "\n".join(out + ["", doc["warning"]])


def run(dry=False, root=None, sources=None, days=None, today=None):
    """root / sources / days / today: for the tests"""
    root = root or DESK; rules = _load(os.path.join(root, "rules.json"), {})["rules"]; led = _load(os.path.join(root, "ledger.json"), {"v": 1, "rules": {}}); odds = _load(os.path.join(root, "odds.json"), {})
    today = today or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"); done, newest = days or finished(); names = sorted({r["source"] for r in rules})
    if sources is None:
        with cf.ThreadPoolExecutor(3) as ex:
            sources = dict(zip(names, ex.map(run_source, names)))
    rows, code = [], 0
    for r in rules:
        book = led["rules"].get(r["id"], {}); bad = log_rule(r, sources[r["source"]], book, done, newest, today)
        if "frozen" in book:
            led["rules"][r["id"]] = book
        row = judge(r, book.get("trades", [])); row["differs"] = book.get("differs", []); row["sessions"] = len(book.get("sessions", {}))
        if bad:
            row["state"], row["why"] = bad; code = max(code, 2 if bad[0] == "BROKEN" else 1)
        rows.append(row)
    for gone in sorted(set(led["rules"]) - {r["id"] for r in rules}):
        rows.append({**judge(dict(id=gone, name=gone, stop=-1e9, stop_kind="drop", first_look=0, card_at=10 ** 9, card_pf=9, per_week=1), led["rules"][gone]["trades"]), "state": "BROKEN", "stop": 0,
                     "why": "taken out of rules.json: a rule stays on the desk, also when it loses", "differs": [], "sessions": len(led["rules"][gone]["sessions"])}); code = 2
    q = odds.get("all_dead", {}); bets = odds.get("worth_how_many_separate_bets")
    warn = (f"A card is a question, not proof: if all {q['rules']} separate rules here were worth nothing, at least one would still get a card {q['at_least_one_card_pct']}% of the time. "
            f"They move together, so count them as about {bets:.0f} bets, not {q['rules']}.") if q else ""
    doc = dict(v=1, paper_only=True, built=today, day_one=min((r["day_one"] for r in rules), default=""), bars_to=newest, sessions=max([x["sessions"] for x in rows] + [0]), warning=warn, rules=rows)
    if not dry:
        _save(os.path.join(root, "ledger.json"), json.dumps(led, indent=1) + "\n"); _save(os.path.join(root, "desk.json"), json.dumps(doc, indent=1) + "\n")
        _save(os.path.join(root, "DESK.md"), "# The paper desk\n\n" + table(doc) + "\n")
    return doc, code


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0]); ap.add_argument("--dry", action="store_true"); ap.add_argument("--report", action="store_true"); a = ap.parse_args(argv)
    if a.report:
        doc = _load(os.path.join(DESK, "desk.json"), None); print(table(doc) if doc else "the desk has not run yet"); return 0
    doc, code = run(dry=a.dry); print(table(doc)); return code


if __name__ == "__main__":
    sys.exit(main())
