"""step 9: (a) O5 exit times against its claim, (b) every rule with setups that cannot be held to $250 of risk left out (1 micro is the smallest order),
(c) look-ahead again on 200 days a rule, (d) contract switch days, (e) the whole-micro book on an MFFU style $2,000 trailing limit"""
import json, collections
from step1_rules import *
B = list(csv.DictReader(open(os.path.join(ROOT, "research/foundry/s-combo/book_trades.csv"))))
out = {}
th = [r for r in B if r["member"] == "O5" and r["reason"] == "TIME"]
out["O5_exit_minute_claim"] = dict(collections.Counter(int(m.M[int(np.searchsorted(m.T, int(r["exit_t"]), "right")) - 1]) for r in th).most_common(6))
print(out["O5_exit_minute_claim"])
allt = {}
for nm, fn in R.items():
    tr = run(m, signals(m, fn)); allt[nm] = tr
    ok = [t for t in tr if t["risk"] * 2 <= 250]; big = [t for t in tr if t["risk"] * 2 > 250]
    r26 = [t["risk"] * 2 for t in tr if t["d"] >= dn("2026-01-01")]
    out[nm] = {"all": table(tr), "risk 250 or less": table(ok), "over 250": table(big), "typical 1-micro risk 2026": round(float(np.median(r26))), "largest": round(max(t["risk"] for t in tr) * 2), "drop3_2026_ok": drop(ok, 3, "2026-01-01", "2026-12-17"), "drop3_A_ok": drop(ok, 3, "2021-10-18", "2025-12-31")}
    f = lambda t: {p: (t[p]["n"], t[p]["net"], t[p]["pf"], t[p]["dd"]) for p in ("A", "B1", "B2", "F", "2026")}
    print(nm, "ALL", f(out[nm]["all"]), "\n     <=250", f(out[nm]["risk 250 or less"]), "\n     >250", f(out[nm]["over 250"]), out[nm]["typical 1-micro risk 2026"], out[nm]["largest"], out[nm]["drop3_A_ok"], out[nm]["drop3_2026_ok"])
# (c) scramble everything after the decision bar; the signal must not move
rng = np.random.default_rng(26); bad = n = 0; per = {}
for nm, fn in R.items():
    sg = signals(m, fn); pick = rng.choice(len(sg), min(200, len(sg)), replace=False); b = 0
    for x in pick:
        k, i = sg[x][0], sg[x][1]; z = min(len(m.T), i + 400); sv = [a[i + 1:z].copy() for a in (m.O, m.H, m.L, m.C)]
        f = 1 + rng.normal(0, .02)
        sh = rng.permutation(z - i - 1)
        for a, s in zip((m.O, m.H, m.L, m.C), sv): a[i + 1:z] = s[sh] * f
        if sg[x] not in fn(m, k): b += 1                                    # daily tables stay as built; they are used with prev/shifted only
        for a, s in zip((m.O, m.H, m.L, m.C), sv): a[i + 1:z] = s
    per[nm] = (len(pick), b); n += len(pick); bad += b
out["lookahead"] = {"tested": n, "changed": bad, "per_rule": per}; print(out["lookahead"])
# (d) signals whose 'yesterday' is the old contract
for nm, tr in allt.items():
    w = [t for t in tr if m.prev.get(int(np.flatnonzero(m.days == t["d"])[0])) is not None and m.S[m.first[m.prev[int(np.flatnonzero(m.days == t["d"])[0])]]] != m.S[t["e"]]]
    out[nm]["first_day_of_new_contract"] = (len(w), round(sum(t["usd"] for t in w))); print(nm, "switch day", out[nm]["first_day_of_new_contract"])
json.dump(out, open("step9.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
