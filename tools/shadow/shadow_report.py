#!/usr/bin/env python3
"""shadow_report.py - scorecard for the paper shadow. Pure stdlib.
    python shadow_report.py            -> SCORECARD.md + phone_card.json (+ decide.json) next to this file
Reads ledger.jsonl + strategies.json (frozen backtest expectation + kill rules). Never changes rules."""
import datetime as dt, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shadow
HERE = shadow.HERE


def pf(x):
    g = sum(v for v in x if v > 0); l = -sum(v for v in x if v < 0)
    return (g / l) if l > 0 else (99.0 if g > 0 else 0.0)


def maxdd(x):
    c = pk = dd = 0.0
    for v in x:
        c += v; pk = max(pk, c); dd = min(dd, c - pk)
    return abs(dd)


def months(rows):
    m = {}
    for r in rows:
        k = dt.datetime.fromtimestamp(r["t_out"], shadow.ET).strftime("%Y-%m"); m[k] = m.get(k, 0.0) + r["usd_micro"]
    return dict(sorted(m.items()))


def neg_run(mon, last_complete):
    """consecutive negative COMPLETE months ending at the latest complete month"""
    ks = [k for k in mon if k <= last_complete]; n = 0
    for k in reversed(ks):
        if mon[k] < 0: n += 1
        else: break
    return n


def cusum(x, mu0, sd0, kr):
    """lower CUSUM of per-trade $: alarm when the mean has dropped below the backtest mean. returns (S_now, S_max, first_alarm_trade or None)"""
    k = 0.5 * max(mu0 / sd0, 0.05) if sd0 > 0 else 0.05
    S = 0.0; mx = 0.0; first = None
    for t, v in enumerate(x, 1):
        z = (v - mu0) / sd0
        S = max(0.0, S - z - k); mx = max(mx, S)
        if first is None and S >= kr["h"]: first = t
    return S, mx, first


def evaluate(rows, spec, kr, today_month):
    x = [r["usd_micro"] for r in rows]; n = len(x); e = spec["expect"]
    o = dict(n=n, net=round(sum(x), 0), pf=round(pf(x), 2) if n else None, dd=round(maxdd(x), 0), win=round(sum(v > 0 for v in x) / n, 2) if n else None,
             mean=round(sum(x) / n, 1) if n else None)
    mon = months(rows); o["months"] = mon
    cur = today_month; last_complete = (dt.date.fromisoformat(cur + "-01") - dt.timedelta(days=1)).strftime("%Y-%m")
    o["neg_run"] = neg_run(mon, last_complete)
    S, mx, first = cusum(x, e["mean_usd"], e["sd_usd"], kr["cusum"]) if n else (0, 0, None)
    o["cusum"] = round(S, 2); o["cusum_alarm"] = S >= kr["cusum"]["h"]; o["cusum_max"] = round(mx, 2)
    o["z_vs_backtest"] = round((sum(x) / n - e["mean_usd"]) / (e["sd_usd"] / math.sqrt(n)), 2) if n else None
    why_kill = []; why_watch = []
    if n >= kr["pf_floor_after_trades"] and o["pf"] < kr["pf_floor"]: why_kill.append(f"PF {o['pf']} < {kr['pf_floor']} after {n} trades")
    if n >= kr["dd_min_trades"] and o["dd"] > kr["dd_multiple"] * e["max_dd_usd"]: why_kill.append(f"drawdown ${o['dd']:.0f} > {kr['dd_multiple']}x backtest ${e['max_dd_usd']:.0f}")
    if o["neg_run"] >= kr["neg_months_in_row"]: why_kill.append(f"{o['neg_run']} losing months in a row")
    w = kr["watch"]
    if n >= w["after_trades"] and o["pf"] < w["pf_below"]: why_watch.append(f"PF {o['pf']} below 1 after {n} trades")
    if n >= kr["dd_min_trades"] and o["dd"] > w["dd_multiple"] * e["max_dd_usd"]: why_watch.append(f"drawdown ${o['dd']:.0f} already above the backtest max ${e['max_dd_usd']:.0f}")
    if o["neg_run"] >= w["neg_months_in_row"]: why_watch.append(f"{o['neg_run']} losing months in a row")
    if o["cusum_alarm"]: why_watch.append("CUSUM says the average trade has dropped below the backtest edge")
    if why_kill: st, words = "KILL", "Stop trusting it: " + "; ".join(why_kill)
    elif why_watch: st, words = "WATCH", "Not behaving like the backtest: " + "; ".join(why_watch)
    elif n < w["after_trades"]: st, words = "TOO EARLY", f"Only {n} forward trades so far; need {w['after_trades']} before any verdict."
    else: st, words = "ON TRACK", f"Forward results are in line with the backtest ({n} trades, PF {o['pf']}, z {o['z_vs_backtest']})."
    o["status"] = st; o["words"] = words; o["kill"] = why_kill; o["watch"] = why_watch
    return o


def build(ledger_path=None, out_dir=None, now=None, quiet=False):
    reg = shadow.load_registry(); kr = reg["kill_rules"]
    ledger_path = ledger_path or os.path.join(shadow.OUT, "ledger.jsonl"); out_dir = out_dir or shadow.OUT
    os.makedirs(out_dir, exist_ok=True)
    L = shadow.read_ledger(ledger_path)
    now = now or dt.datetime.now(shadow.ET)
    today_month = now.strftime("%Y-%m")
    res = {}
    for sid, spec in reg["strategies"].items():
        rows = sorted([r for r in L if r["strat"] == sid], key=lambda r: r["t_out"])
        res[sid] = evaluate(rows, spec, kr, today_month)
    decide = []
    for sid, o in res.items():
        nm = reg["strategies"][sid]["name"]
        if o["status"] == "KILL": decide.append(dict(strategy=sid, kind="kill", text=f"Retire {nm}? {o['words']}"))
        elif o["status"] == "WATCH": decide.append(dict(strategy=sid, kind="watch", text=f"{nm}: {o['words']} Decide: keep shadowing, or retire."))
        elif o["status"] == "ON TRACK" and o["n"] >= 60 and (o["pf"] or 0) >= 1.15:
            decide.append(dict(strategy=sid, kind="promote", text=f"{nm} has {o['n']} forward trades, PF {o['pf']}, net ${o['net']:.0f}/micro. Decide: promote to a funded test? (owner only; never auto)"))
    learn_p = os.path.join(out_dir, "learning.json")
    if os.path.exists(learn_p):
        try:
            for ld in json.load(open(learn_p)).get("decide", []): decide.append(ld)
        except Exception: pass
    first_t = min((r["t_in"] for r in L), default=None)
    last_t = max((r["t_out"] for r in L), default=None)
    asof = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    # ---- markdown
    md = [f"# Shadow scorecard (paper, 1 micro per trade)\n", f"Updated {asof}. Registry v{reg['version']}, rules frozen {reg['frozen']}, forward start {reg['forward_start_day']}. "
          f"Forward trades logged: {len(L)}. Nothing here is real money.\n",
          "| strategy | fwd trades | PF | net $/micro | max DD | backtest PF / $ per trade | status |", "|---|---|---|---|---|---|---|"]
    for sid, o in res.items():
        e = reg["strategies"][sid]["expect"]
        md.append(f"| {reg['strategies'][sid]['name']} | {o['n']} | {o['pf'] if o['n'] else '-'} | {o['net']:.0f} | {o['dd']:.0f} | {e['pf']} / {e['mean_usd']:.0f} | **{o['status']}** |")
    md += ["", "## In plain words"]
    for sid, o in res.items(): md.append(f"- **{reg['strategies'][sid]['name']}**: {o['words']}")
    md += ["", "## Decide (owner only; nothing changes by itself)"]
    md += [f"{k}. {d['text']}" for k, d in enumerate(decide, 1)] if decide else ["Nothing to decide yet."]
    md += ["", "## Rules used", f"KILL: PF < {kr['pf_floor']} after {kr['pf_floor_after_trades']} trades; forward drawdown > {kr['dd_multiple']}x the backtest max DD (from {kr['dd_min_trades']} trades); {kr['neg_months_in_row']} losing months in a row.",
           f"WATCH: PF < {kr['watch']['pf_below']} after {kr['watch']['after_trades']} trades; drawdown above the backtest max; {kr['watch']['neg_months_in_row']} losing months in a row; or the CUSUM alarm (lower CUSUM on per-trade $ against the frozen backtest mean/sd, k = half the edge, h = {kr['cusum']['h']}).",
           "", "## Detail", f"| strategy | win rate | avg $/trade fwd vs backtest | z (fwd mean vs backtest) | CUSUM (alarm at {kr['cusum']['h']}) | last months $ |", "|---|---|---|---|---|---|"]
    for sid, o in res.items():
        e = reg["strategies"][sid]["expect"]
        mo = ", ".join(f"{k}:{v:+.0f}" for k, v in list(o["months"].items())[-4:]) or "-"
        md.append(f"| {sid} | {o['win'] if o['n'] else '-'} | {o['mean'] if o['n'] else '-'} vs {e['mean_usd']:.0f} | {o['z_vs_backtest'] if o['n'] else '-'} | {o['cusum']} | {mo} |")
    open(os.path.join(out_dir, "SCORECARD.md"), "w").write("\n".join(md) + "\n")
    # ---- phone card json (small, no private ids)
    card = dict(updated=asof, version=reg["version"], trades=len(L), decide=len(decide),
                headline=("%d paper trades logged" % len(L)) if L else "Waiting for the first paper trade",
                strategies=[dict(id=sid, name=reg["strategies"][sid]["name"], status=o["status"], n=o["n"], pf=o["pf"], net=o["net"], dd=o["dd"], words=o["words"]) for sid, o in res.items()])
    json.dump(card, open(os.path.join(out_dir, "phone_card.json"), "w"), indent=1)
    json.dump(decide, open(os.path.join(out_dir, "decide.json"), "w"), indent=1)
    if not quiet: print("[report] wrote SCORECARD.md, phone_card.json, decide.json;", {k: v["status"] for k, v in res.items()})
    return res, decide


if __name__ == "__main__":
    build()
