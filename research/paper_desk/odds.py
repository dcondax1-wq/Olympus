"""How often does a rule with NO edge still get a card from the desk's marks? Redraws the last five years in blocks of 5 sessions, all rules on the same days (so rules that
move together stay together), with every rule's average taken out ("dead"), halved, and as it was. Also: which rules hold the same trades.
    python -X utf8 research/paper_desk/odds.py      -> odds.json (about a minute; run once, not nightly)"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); RULES = json.load(open(os.path.join(HERE, "rules.json")))["rules"]; SEEN = "2026-12-28"
src = sorted({r["source"] for r in RULES}); P = [subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "adapters.py"), s], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for s in src]
T = {}
for p in P: T.update(json.loads(p.communicate()[0].splitlines()[-1])["trades"])
T = {r["id"]: [t for t in T[r["id"]] if "2021-11-09" <= t[0] <= SEEN] for r in RULES}
days = sorted({t[0] for v in T.values() for t in v}); ix = {d: k for k, d in enumerate(days)}; ND = len(days)
rng = np.random.default_rng(28); H, SIMS, L = 2000, 1500, 5
draw = (rng.integers(0, ND - L + 1, (SIMS, H // L))[:, :, None] + np.arange(L)).reshape(SIMS, H); out = {}; cards = {}


def passes(r, x):
    """x = one possible future, trade by trade -> (card, stop line hit, worst drop by the card mark)"""
    n = r["card_at"]; x = x[:n]; c = np.cumsum(x); dd = float((np.maximum.accumulate(np.r_[0, c])[1:] - c).max()); low = -c.min() if r["stop_kind"] == "below start" else dd
    hit = bool(r["stop"]) and low >= -r["stop"]
    good = c[-1] >= r["card_net"] if "card_net" in r else x[x > 0].sum() >= r["card_pf"] * -x[x < 0].sum()
    if "must" in r: good = good and c[r["must"]["at"] - 1] >= r["must"]["net"]
    return good and not hit, hit, dd


for r in RULES:
    t = T[r["id"]]; u = np.array([x[4] for x in t]); d = np.array([ix[x[0]] for x in t]); cnt = np.bincount(d, minlength=ND); st = np.r_[0, np.cumsum(cnt)][:-1]; o = out[r["id"]] = dict(past_trades=len(u), past_avg=round(float(u.mean()), 1), past_worst_drop=round(float((np.maximum.accumulate(np.r_[0, np.cumsum(u)])[1:] - np.cumsum(u)).max())))
    seqs = []
    for s in range(SIMS):
        q = draw[s]; c = cnt[q]; seqs.append((np.repeat(st[q] - np.r_[0, np.cumsum(c)][:-1], c) + np.arange(c.sum()))[:r["card_at"]])
    for nm, f in (("dead", 1.), ("half", .5), ("as_before", 0.)):
        z = [passes(r, u[q] - f * u.mean()) for q in seqs]; g = np.array([a[0] for a in z]); o[nm] = dict(card_pct=round(100 * g.mean()), stopped_pct=round(100 * np.mean([a[1] for a in z])), drop_1_in_20=round(float(np.quantile([a[2] for a in z], .95))))
        if nm == "dead": cards[r["id"]] = g
    print(r["id"], o)
own = [r["id"] for r in RULES if "sum_of" not in r]; G = np.array([cards[k] for k in own])
out["all_dead"] = dict(rules=len(own), at_least_one_card_pct=round(100 * G.any(0).mean()), cards_on_average=round(float(G.sum(0).mean()), 1)); print("all dead", out["all_dead"])
M = {}; tm = lambda s: (int(s[:2]) * 60 + int(s[3:]) + 360) % 1440                       # minutes since 18:00
for a in out:
    if a == "all_dead": continue
    for b in T:
        if a == b: continue
        by = {}
        for t in T[b]: by.setdefault((t[0], t[3]), []).append((tm(t[1]), tm(t[2])))
        p = np.mean([any(e < tm(t[2]) and x > tm(t[1]) for e, x in by.get((t[0], t[3]), [])) for t in T[a]]); M.setdefault(a, {})[b] = round(100 * float(p))
out["same_side_same_time_pct"] = M; Y = np.zeros((ND, len(own)))
for k, a in enumerate(own):
    for t in T[a]: Y[ix[t[0]], k] += t[4]
w = np.linalg.eigvalsh(np.corrcoef(Y.T)); out["worth_how_many_separate_bets"] = round(float(w.sum() ** 2 / (w ** 2).sum()), 1); print("separate bets", out["worth_how_many_separate_bets"], "of", len(own)); print(np.corrcoef(Y.T).round(2))
for a in M: print(a, M[a])
json.dump(out, open(os.path.join(HERE, "odds.json"), "w"), indent=1)
