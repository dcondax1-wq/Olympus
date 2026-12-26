"""s-orbdeep: the paper sheet of the gap opening-range rule. Reads data/NQ_5m.csv and data/news/events.csv, writes paper.json and PAPER.md beside itself.
No orders, no broker, no network, nothing live. Safe to run every night (same bars = same file). The rule and marks are frozen. Meant to be the ONE paper log of this
rule: first hour range, 1 micro, stop at most 125 points ($250) away, fills as bad as the measured ones, Fed / CPI / jobs days skipped.
    python -X utf8 research/wave26/s-orbdeep/paper.py            # nightly, about 2 s
    python -X utf8 research/wave26/s-orbdeep/paper.py --from 2026-10-17 --dry      # try it on past days, writes nothing"""
import argparse, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deep as X
CORE = ("FOMC rate decision", "FOMC press conference", "CPI", "Non-Farm Payrolls")          # one steady list: Fed, CPI and jobs days, nothing else
X.nd = {X.dn(r["date"]) for r in X.csv.DictReader(open(os.path.join(X.ROOT, "data", "news", "events.csv"), encoding="utf-8")) if r["event"].startswith(CORE)}
START = "2026-12-28"          # the first session after this was written
FROZEN = "a1bffbf8005ff1e5"


def rule_hash():
    import inspect
    return hashlib.sha256((repr(sorted(X.BASE.items())) + repr(CORE) + inspect.getsource(X.sig) + inspect.getsource(X.trade) + inspect.getsource(X.Mkt)).encode()).hexdigest()[:16]


def sheet(start):
    m = X.m; mk = json.load(open(os.path.join(X.HERE, "marks.json"))); yes = {int(k): v for k, v in mk["yes_at_or_above_$"].items()}; stop = {int(k): v for k, v in mk["stop_at_or_below_$"].items()}
    full = [int(k) for k in m.rt if m.days[k] >= X.dn(start) and len(m.idx(int(k), 570, 960)) >= 20 and (int(k) < len(m.a) - 1 or m.M[m.z[k] - 1] >= 955)]        # finished sessions only
    rows = []; status = "RUNNING"; total = 0.0; ends = {}
    for n, k in enumerate(full, 1):
        x = X.sig(m, k, X.BASE); t = X.trade(m, x, X.BASE, ein=8, eout=1, shrink=250) if x else None
        if t:
            total += t["usd"]; w = X.trade(m, x, X.BASE)
            rows.append({"day": X.ds(t["d"]), "side": "buy" if t["s"] == 1 else "sell", "risk_usd": round(t["risk"]), "usd": round(t["usd"], 2), "usd_no_limit_1_tick": round(w["usd"], 2)})
        if n in stop:
            ends[n] = round(total, 2)
            if status == "RUNNING": status = "YES CARD" if n in yes and total >= yes[n] else ("STOPPED" if total <= stop[n] else "RUNNING")
    if len(full) >= max(stop) and status == "RUNNING": status = "NOT PROVEN"
    return {"rule": "first-hour break with the gap, 1 micro, stop at most 125 points away, 8 ticks lost on entry and 1 on exit", "start": start, "sessions": len(full), "last_session": X.ds(m.days[full[-1]]) if full else None,
            "trades": len(rows), "net_usd": round(total, 2), "status": status, "net_at_looks": ends, "yes_marks": yes, "stop_marks": stop, "rows": rows}


def page(s):
    nx = next((h for h in sorted(s["stop_marks"]) if h > s["sessions"]), None)
    L = ["# Paper sheet: first-hour break with the gap (nothing here trades)", "", f"**{s['status']}.** {s['sessions']} sessions since {s['start']}, {s['trades']} trades, **{s['net_usd']:+,.0f} $** at 1 micro, costs and slow fills in.", ""]
    if nx: L += [f"Next look: after {nx} sessions. Stop at {s['stop_marks'][nx]:+,} $ or worse" + (f", yes card at {s['yes_marks'][nx]:+,} $ or better." if nx in s["yes_marks"] else ". No yes is possible that early."), ""]
    L += ["| Day | Side | Risk $ | Result $ |", "|---|---|---|---|"] + [f"| {r['day']} | {r['side']} | {r['risk_usd']} | {r['usd']:+,.2f} |" for r in s["rows"][-30:]]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--from", dest="start", default=START); a.add_argument("--dry", action="store_true"); a = a.parse_args()
    if rule_hash() != FROZEN: sys.exit(f"BROKEN: the rule's code changed ({rule_hash()}); the sheet stops here")
    if a.start != START and not a.dry: sys.exit("another start day is for --dry only")
    s = sheet(a.start); print(page(s))
    if not a.dry:
        json.dump(s, open(os.path.join(X.HERE, "paper.json"), "w"), indent=1); open(os.path.join(X.HERE, "PAPER.md"), "w", encoding="utf-8").write(page(s))
