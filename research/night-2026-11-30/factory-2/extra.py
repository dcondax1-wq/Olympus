"""Adversarial extras (pre-registered in DESIGN.md): every variant on every split, +1 tick each side, per-year net, VIX signal-day count."""
import json, os, sys, collections
R = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(R, "tools", "factory")); sys.path.insert(0, R)
import core as K  # noqa: E402

out = {}
for name in ("fisher_acd_cpr", "holy_grail_15m", "brooks_h2_5m", "vix_stretch_long"):
    mod, D = K.load_spec(os.path.join(HERE, "specs", name + ".py"))
    ctxs = K.contexts(D["symbol"], D["tf"])
    sd = {sp: K.split_dates(ctxs, sp) for sp in ("PICK", "CHECK", "REF")}
    rows = []
    for vi, p in enumerate(D["variants"]):
        for cost in ("base", "+1tick"):
            D2 = dict(D)
            old = K.STOP_SLIP_TICKS
            if cost == "+1tick":
                D2["entry_slip_ticks"] = D["entry_slip_ticks"] + 1
                K.STOP_SLIP_TICKS = old + 1
            r = K.run_variant(mod, D2, p, ctxs, check_lookahead=False)
            K.STOP_SLIP_TICKS = old
            row = {"variant": vi, "params": p, "cost": cost}
            for sp, ds in sd.items():
                s = K.stats(r["trades"], ds)
                e = K.evals(r["trades"], ds)
                row[sp] = {k: s[k] for k in ("trades", "per_week", "pf", "net", "per_month", "max_dd")}
                row[sp]["50K_pass_fail"] = [(e.get("50K") or {}).get("pass_pct"), (e.get("50K") or {}).get("fail_pct")]
            yr = collections.defaultdict(float)
            for t in r["trades"]:
                yr[t["date"][:4]] += t["usd"]
            row["by_year"] = {y: round(v) for y, v in sorted(yr.items())}
            rows.append(row)
    out[name] = rows
    print(name)
    for row in rows:
        print(f"  v{row['variant']} {json.dumps(row['params'])} {row['cost']:7s} " + " | ".join(
            f"{sp} n{row[sp]['trades']} {row[sp]['per_week']}/wk PF {row[sp]['pf']} ${row[sp]['net']:,.0f} (${row[sp]['per_month']:,.0f}/mo, DD ${row[sp]['max_dd']:,.0f})"
            for sp in ("PICK", "CHECK", "REF")) + f"  yrs {row['by_year']}")

# VIX signal-day census: why so few trades?
mod, D = K.load_spec(os.path.join(HERE, "specs", "vix_stretch_long.py"))
import bisect
ctxs = K.contexts("NQ", "5m")
cen = {}
for sig in ("stretch3", "jump15"):
    c = collections.Counter()
    for d, day, ctx in ctxs:
        j = bisect.bisect_left(mod._VD, d) - 1
        if j >= 0 and mod._FLAGS[sig].get(mod._VD[j], False):
            sp = "PICK" if K.in_split(d, "PICK") else "CHECK" if K.in_split(d, "CHECK") else "REF"
            c[sp] += 1
            c[sp + "_sig"] += bool(mod.signals(day, ctx, {"sig": sig, "exit": "eod"}))
    cen[sig] = dict(c)
print("VIX signal days / days with an OR-break entry:", cen)
out["vix_census"] = cen
json.dump(out, open(os.path.join(HERE, "extra.json"), "w"), indent=1)
