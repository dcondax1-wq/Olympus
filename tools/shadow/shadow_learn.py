#!/usr/bin/env python3
"""shadow_learn.py - monthly LEARNING step. Pure stdlib. Leads only; it never changes a rule.
    python shadow_learn.py [--force]   -> LEARNING.md + learning.json
Per strategy with >= learning.min_trades forward trades: does any entry-time feature explain winners vs losers?
Stat per feature = |difference in mean $ between high and low half| (numeric, median split) or between the two
groups (binary / weekday: best vs rest) in units of the pooled sd. Null = shuffle outcomes (same discipline as the hunt),
statistic = MAX over features, so the p-value already pays for looking at 6 features at once. p < lead_p -> a LEAD."""
import json, math, os, random, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shadow
HERE = shadow.HERE
FEATS = ["move_atr", "gap", "vix", "dow", "ovn_ext", "econ"]


def stat_cols(rows):
    """returns list of (feature, groups) where groups = list of index lists to compare (2 groups) or None"""
    out = {}
    for f in FEATS:
        v = [r["feat"].get(f) for r in rows]
        idx = [i for i, a in enumerate(v) if a is not None]
        if len(idx) < 20: continue
        vals = sorted(v[i] for i in idx)
        if f in ("ovn_ext", "econ"):
            g1 = [i for i in idx if v[i] == 1]; g0 = [i for i in idx if v[i] == 0]
            if len(g1) >= 5 and len(g0) >= 5: out[f] = [(g1, g0)]
        elif f == "dow":
            out[f] = [([i for i in idx if v[i] == d], [i for i in idx if v[i] != d]) for d in range(5) if sum(1 for i in idx if v[i] == d) >= 5]
        else:
            med = vals[len(vals) // 2]
            hi = [i for i in idx if v[i] >= med]; lo = [i for i in idx if v[i] < med]
            if len(hi) >= 5 and len(lo) >= 5: out[f] = [(hi, lo)]
    return out


def feat_stats(cols, y, sd):
    res = {}
    for f, pairs in cols.items():
        best = None
        for a, b in pairs:
            d = (sum(y[i] for i in a) / len(a) - sum(y[i] for i in b) / len(b)) / sd
            if best is None or abs(d) > abs(best[0]): best = (d, len(a), len(b))
        res[f] = best
    return res


def learn(rows_all, reg, seed=7):
    cfg = reg["learning"]; out = {}; decide = []
    for sid in reg["strategies"]:
        rows = sorted([r for r in rows_all if r["strat"] == sid], key=lambda r: r["t_in"])
        n = len(rows)
        if n < cfg["min_trades"]:
            out[sid] = dict(n=n, status=f"need {cfg['min_trades']} forward trades (have {n})"); continue
        y = [r["usd_micro"] for r in rows]; mu = sum(y) / n; sd = math.sqrt(sum((a - mu) ** 2 for a in y) / (n - 1)) or 1.0
        cols = stat_cols(rows); real = feat_stats(cols, y, sd)
        if not real: out[sid] = dict(n=n, status="no usable features"); continue
        rmax = max(abs(v[0]) for v in real.values())
        rnd = random.Random(seed); ge = 0; P = cfg["permutations"]
        yy = y[:]
        for _ in range(P):
            rnd.shuffle(yy)
            if max(abs(v[0]) for v in feat_stats(cols, yy, sd).values()) >= rmax: ge += 1
        p = (ge + 1) / (P + 1)
        leads = []
        for f, (d, na, nb) in sorted(real.items(), key=lambda kv: -abs(kv[1][0])):
            leads.append(dict(feature=f, effect_sd=round(d, 3), n_a=na, n_b=nb))
        o = dict(n=n, p_max_stat=round(p, 3), features=leads, lead=p < cfg["lead_p"],
                 status=("LEAD (p=%.3f): strongest feature %s" % (p, leads[0]["feature"])) if p < cfg["lead_p"] else f"nothing beyond chance (p={p:.2f})")
        out[sid] = o
        if o["lead"]:
            decide.append(dict(strategy=sid, kind="learning_lead", text=f"{reg['strategies'][sid]['name']}: feature '{leads[0]['feature']}' separates forward winners from losers (effect {leads[0]['effect_sd']:+.2f} sd, p={p:.3f}, {n} trades). "
                                                                          "A lead, not proof. Decide: test it as a filter on the full backtest (both 2026 halves + 2021-25) before any rule change."))
    return out, decide


def run(ledger_path=None, out_dir=None, force=False, now=None, quiet=False):
    reg = shadow.load_registry(); out_dir = out_dir or shadow.OUT
    ledger_path = ledger_path or os.path.join(shadow.OUT, "ledger.jsonl")
    os.makedirs(out_dir, exist_ok=True)
    now = now or dt.date.today(); mark = os.path.join(out_dir, "learning.json")
    if not force and os.path.exists(mark):
        try:
            if json.load(open(mark)).get("month") == now.strftime("%Y-%m"):
                if not quiet: print("[learn] already ran this month (use --force)"); 
                return None
        except Exception: pass
    res, decide = learn(shadow.read_ledger(ledger_path), reg)
    json.dump(dict(month=now.strftime("%Y-%m"), results=res, decide=decide), open(mark, "w"), indent=1)
    md = ["# Learning (forward trades only; leads, never rule changes)\n", f"Month {now.strftime('%Y-%m')}. Max-|effect| permutation null over {len(FEATS)} entry-time features, {reg['learning']['permutations']} shuffles. Lead = p < {reg['learning']['lead_p']}.\n",
          "| strategy | fwd trades | result |", "|---|---|---|"]
    for sid, o in res.items(): md.append(f"| {sid} | {o['n']} | {o['status']} |")
    for sid, o in res.items():
        if o.get("features"):
            md += ["", f"### {sid} feature table (effect = high-half minus low-half mean $, in sd of trade $)", "| feature | effect (sd) | n A / n B |", "|---|---|---|"]
            md += [f"| {f['feature']} | {f['effect_sd']:+.2f} | {f['n_a']} / {f['n_b']} |" for f in o["features"]]
    open(os.path.join(out_dir, "LEARNING.md"), "w").write("\n".join(md) + "\n")
    if not quiet: print("[learn]", {k: v["status"] for k, v in res.items()})
    return res


if __name__ == "__main__":
    run(force="--force" in sys.argv)
