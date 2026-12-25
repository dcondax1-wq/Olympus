"""tests.csv (every test run, raw p) and tables_final.md (ranked table, price twins with a 95% range, main session by era, real crypto fees, clean-data check). Run after stats.py and control.py show."""
import glob, json
import numpy as np, pandas as pd
import lab, stats
H = lab.HERE; J = json.load(open(f"{H}/results.json"))["rules"]; C = json.load(open(f"{H}/control.json")); SB = json.load(open(f"{H}/sibling.json")); T, ch = stats.load(); M = T[T["var"] == "main"]; rng = np.random.default_rng(7)
FAM = {"S06": "OFI", "D01": "OFI", "D12": "OFI", "S07": "BOOK", "S08": "BOOK", "S09": "BOOK", "S01": "DIVERGENCE", "S02": "ABSORPTION", "D02": "ABSORPTION", "S04": "EXHAUSTION", "D11": "EXHAUSTION", "S10": "LARGE", "D04": "LARGE",
       "S03": "CONFIRM", "S05": "CONFIRM", "D05": "CONFIRM", "D06": "CONFIRM", "D08": "CONFIRM", "D10": "CONFIRM", "D03": "TOXIC", "D07": "FADE", "S11": "TRAPPED", "D09": "VALUE"}
rows = []; add = lambda i, f, p, n, e: rows.append((i, f, "" if p is None else round(p, 5), n, e))
ct = pd.concat([pd.read_pickle(p) for p in glob.glob(f"{lab.MC}/ct/*.pkl")]); ct = ct[ct.twin.notna()]; ct["d"] = ct.g - ct.twin
W = ["| rank | rule | family | trades US / all | R before | R after NQ-sized costs | R after real Binance fees | PF after | side p | flow against the same setup without flow, all sessions (95% range, p) | main session 2025-26: R before / after (trades) | class |", "|" + "---|" * 12]
for r in J:
    s = r["id"]; b = s.rstrip("P"); x = M[(M.sid == b) & ((b != "D12") | (M.coin == "ETHUSDT"))]; P = r["primary"]
    add(f"{s}-primary-US-both", "m-crypto-primary", r["side"]["p"], P["n"], f"{P['g']:+.3f} R gross"); add(f"{s}-primary-US-both-time", "m-crypto-time-placebo", r["time"]["p"], P["n"], f"{P['net']:+.3f} R net")
    add(f"{s}-replication-EU+ASIA", "m-crypto-repeat", r["side_q"]["p"], r["replication"]["n"], f"{r['replication']['g']:+.3f} R gross")
    for (c, q), g in x.groupby(["coin", "sess"]): add(f"{s}-{c[:3]}-{q}", "m-crypto-repeat", stats.side_p(g, 2000, rng)["p"], len(g), f"{g.g.mean():+.3f} R gross")
    for v, g in r["neighbours"].items(): add(f"{s}-{v}", "m-crypto-sensitivity", None, g["n"], f"{g['net']:+.3f} R net")
    k = C[s]; add(f"{s}-price-twin", "m-crypto-posthoc-control", k["p"], k["n"], f"{k['adds']:+.3f} R added")
    q = SB.get(b); sib = f"{q['A'][0]:+.3f} ({q['A'][1]:+.3f} to {q['A'][2]:+.3f}, {q['A'][3]:.3f})" if q else "not tested"
    if q:
        for m in ("A", "B", "A_US", "A_REP"): add(f"{s}-sibling-{m}", "m-crypto-sibling" if m in "AB" else "m-crypto-repeat", q[m][3], sum(q["n"]), f"{q[m][0]:+.3f} R added by flow")
    e = x[(x.sess == "US") & (x.year >= 2025)]
    W.append(f"| {r['rank']} | {s} {r['name']} | {FAM[b]} | {P['n']} / {len(x)} | {P['g']:+.3f} | {P['net']:+.3f} | {P['g'] - r['fee_R_binance']:+.2f} | {P['pf']} | {r['side']['p']:.4f} | {sib} | "
             + (f"{e.g.mean():+.3f} / {e.r.mean():+.3f} ({len(e)})" if len(e) else "no data") + f" | {r['class']} |")
if any(r["id"] == "D12" for r in J): add("D12-reversed", "m-crypto-sensitivity", None, next(r for r in J if r["id"] == "D12")["reverse_ETH_leads_BTC"]["n"], "ETH leads BTC")
pd.DataFrame(rows, columns=["test_id", "family", "p", "n", "effect"]).to_csv(f"{H}/tests.csv", index=False)
# aggressor sign: flow against the move of the same and of the next minute
q = []
for c in lab.COINS:
    m = np.concatenate([np.fromfile(p, lab.M1) for p in sorted(glob.glob(f"{lab.MC}/bin/{c}-*.m1"))[::6]]); d = (m["buy"] - m["sell"]) / m["vol"]; mv = m["c"] - m["o"]; ok = np.diff(m["t"]) == 60
    q.append(f"{c[:3]} same minute {np.corrcoef(d, np.sign(mv) * np.sqrt(abs(mv)))[0, 1]:+.2f}, next minute {np.corrcoef(d[:-1][ok], (np.sign(mv) * np.sqrt(abs(mv)))[1:][ok])[0, 1]:+.3f}")
W += ["", "Aggressor sign check (delta share against price move, every sixth month): " + "; ".join(q) + "."]
hold = {}
for s in ("S10", "D04", "D08", "D03", "S05"):
    g = M[M.sid == s]; hold[s] = "/".join(f"{100 * (g.why == w).mean():.0f}" for w in ("STOP", "TGT", "EOD"))
W += ["", "Exits, stop / 2R target / 15:55 clock, %: " + ", ".join(f"{k} {v}" for k, v in hold.items()) + "."]
if glob.glob(f"{lab.MC}/tr_before_repair/*.pkl"):
    old = pd.concat([pd.read_pickle(p)["tr"] for p in glob.glob(f"{lab.MC}/tr_before_repair/*.pkl")]); old = old[(old["var"] == "main") & (old.sess == "US")]; old = old[(old.sid != "D12") | (old.coin == "ETHUSDT")]
    nw = {r["id"]: r["primary"] for r in J}; W += ["", "Missing days repaired: mean R before costs, old -> new (trades): " + ", ".join(f"{s} {g.g.mean():+.3f} -> {nw[s]['g']:+.3f} ({len(g)} -> {nw[s]['n']})" for s, g in old.groupby("sid") if s in nw) + "."]
open(f"{H}/tables_final.md", "w").write("\n".join(W) + "\n"); print("\n".join(W)); print(len(rows), "tests")
