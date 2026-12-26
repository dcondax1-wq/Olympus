"""Did the danger score separate the coins that died? Rules and pass mark: README.md, written before the outcomes.

python -m memelab.safe.evaluate --run FOLDER [--write]     FOLDER = what collect.py saved
Scores use only the first look and the checkers' answers saved with it. Outcomes use memelab.loader.outcome, like every other lane.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import glob
import json
import math
import os
import random
import statistics
import zoneinfo

from memelab import costs, loader
from memelab.safe import facts as F
from memelab.safe import learn as L
from memelab.safe import score as S

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "research", "memelab", "safe.json")
DIED = ("dead", "down90")
CUT = 1798324920                    # 2026-12-26 17:42 New York: older coins teach, newer coins check (README.md, side test 2)
CUT3 = 1798327155                   # test 3 (README.md): only coins first looked at from here on
PASS = {"gap": 0.10, "p": 0.05, "n": 30}


def lines(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def fisher(a, b, c, d):
    """Two sided Fisher exact p for [[a, b], [c, d]]: how often luck alone would give a split at least this uneven."""
    n, r, k = a + b + c + d, a + b, a + c
    if not n or not r or r == n or not k or k == n:
        return 1.0

    def lp(x):
        lc = lambda m, j: math.lgamma(m + 1) - math.lgamma(j + 1) - math.lgamma(m - j + 1)
        return lc(r, x) + lc(n - r, k - x) - lc(n, k)
    at = lp(a)
    return min(1.0, sum(math.exp(lp(x)) for x in range(max(0, k - (n - r)), min(r, k) + 1) if lp(x) <= at + 1e-9))


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    m, w = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, m - w), 3), round(min(1.0, m + w), 3)]


def auc(rows):
    """Share of (died, lived) pairs where the one that died had more danger. 0.5 = no better than a coin toss. rows = [(danger, died)]"""
    d, a = [x for x, y in rows if y], [x for x, y in rows if not y]
    if not d or not a:
        return None
    return round(sum((x > y) + 0.5 * (x == y) for x in d for y in a) / (len(d) * len(a)), 3)


def side(rows):
    k = sum(r["died"] for r in rows)
    return {"n": len(rows), "died": k, "rate": round(k / len(rows), 3) if rows else None, "range95": wilson(k, len(rows))}


def split(rows, flagged=lambda r: r["flagged"]):
    a, b = [r for r in rows if flagged(r)], [r for r in rows if not flagged(r)]
    A, B = side(a), side(b)
    out = {"flagged": A, "unflagged": B, "all": side(rows), "p": round(fisher(A["died"], A["n"] - A["died"], B["died"], B["n"] - B["died"]), 4)}
    out["gap"] = round(A["rate"] - B["rate"], 3) if a and b else None
    out["passed"] = bool(a and b and out["gap"] >= PASS["gap"] and out["p"] < PASS["p"] and min(A["n"], B["n"]) >= PASS["n"])
    out["enough"] = min(A["n"], B["n"]) >= PASS["n"]
    return out


def load(run):
    """One row per coin in the test, scored on its first look only."""
    r, seen, looks = S.rules(), lines(os.path.join(run, "seen.jsonl")), collections.defaultdict(list)
    for x in lines(os.path.join(run, "looks.jsonl")):
        looks[(x["chain"], x["token"])].append(x)
    names = collections.defaultdict(list)
    for x in seen:
        if x.get("symbol"):
            names[F.clean(x["symbol"])].append((x["met"], x["token"]))
    rows = []
    for p in sorted(glob.glob(os.path.join(run, "raw", "*.json"))):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except ValueError:                                  # still being written
            continue
        key, look = (d["chain"], d["token"]), d["look"]
        same = names.get(F.clean(look.get("symbol")))
        copies = sum(1 for t, tok in same if t <= look["t"] and tok != d["token"]) if same and d["chain"] == "solana" else 0 if d["chain"] == "solana" else None
        f = F.facts(d["chain"], d["token"], look, d["raw"], d["made"], copies)
        s = S.score(f, r)
        pid = d["chain"] + ":" + d["token"]
        ls = [{"id": pid, "t": x["t"], "found": x["found"], "price": x.get("price"), "liq": x.get("liq")} for x in sorted(looks[key], key=lambda x: x["t"])]
        rug = d["raw"].get("rugcheck") or {}
        rows.append({"chain": d["chain"], "token": d["token"], "facts": f, "score": s["score"], "points": s["points"], "flagged": s["flagged"], "level": s["level"], "ids": [x["id"] for x in s["reasons"]],
                     "unchecked": len(s["unchecked"]), "buys": look.get("buys_h1"), "sells": look.get("sells_h1"), "maker": rug.get("creator") or next(iter(((d["raw"].get("goplus") or {}).get("result") or {}).values()), {}).get("creator_address"), "rugcheck": rug.get("score_normalised"), "liq": look.get("liq"), "looks": ls, "t": look["t"]})
    return rows, seen, looks


def judge(rows, after):
    known, unknown, states = [], [], collections.Counter()
    for r in rows:
        o = loader.outcome(r["chain"] + ":" + r["token"], after, r["looks"])
        states[o["state"]] += 1
        (unknown if o["state"] == "unknown" else known).append(dict(r, died=o["state"] in DIED, state=o["state"], x=o["x"]))
    return known, unknown, dict(states)


def money(rows, usd):
    """What `usd` into every coin of the group became. Bought at the look AFTER the score (about 5 minutes later), sold at the outcome look, costs in. A coin with an unread pool cannot be priced: counted."""
    back, skipped = [], 0
    for r in rows:
        ls = r["looks"]
        buy = next((x for x in ls if x["t"] > r["t"]), None)
        last = next((x for x in ls if r["t"] + r["after"] <= x["t"] <= r["t"] + r["after"] * (1 + loader.SLACK)), None)
        if buy is None or buy is last or loader.is_dead(buy) or not buy["liq"] or (r["state"] != "unknown" and r["state"] != "dead" and not last["liq"]):
            skipped += 1
            continue
        dead = r["state"] in ("dead", "unknown") or r["facts"].get("cannot_sell") is True      # not looked at in time, or a failed test sale at the first look = $0
        t = costs.pool_round_trip(usd, buy["liq"], buy["price"], None if dead else last["liq"], None if dead else last["price"], chain=r["chain"])
        back.append(t["back"])
    n = len(back)
    if not n:
        return {"usd": usd, "n": 0, "not_bought": skipped}
    top = sorted(back, reverse=True)
    return {"usd": usd, "n": n, "not_bought": skipped, "average": round(sum(back) / n, 2), "median": round(statistics.median(back), 2), "average_without_best": round(sum(top[1:]) / max(1, n - 1), 2),
            "made_money": sum(b > usd for b in back), "lost_all": sum(b < usd * 0.1 for b in back)}


def horizon(rows, after, now):
    ripe = [r for r in rows if now - r["t"] >= after * (1 + loader.SLACK) or loader.outcome("x", after, r["looks"])["state"] != "unknown"]
    known, unknown, states = judge(ripe, after)
    worst = known + [dict(r, died=True) for r in unknown]
    out = {"after_s": after, "coins": len(ripe), "states": states, "unknown": len(unknown), "main": split(known), "unknown_as_dead": split(worst)}
    out["passed"] = out["main"]["passed"] and out["unknown_as_dead"]["passed"]
    out["by_chain"] = {c: split([r for r in known if r["chain"] == c]) for c in sorted({r["chain"] for r in known})}
    out["points_only"] = split(known, lambda r: r["points"] >= 50)
    one, seen = [], set()
    for r in sorted(known, key=lambda r: r["t"]):
        k = r["maker"] or r["token"]
        if k not in seen:
            seen.add(k)
            one.append(r)
    out["one_per_maker"] = split(one)
    liq = [r for r in known if r["liq"] is not None]
    rug = [r for r in known if r["rugcheck"] is not None]
    out["auc"] = {"score": auc([(r["score"], r["died"]) for r in known]), "n": len(known),
                  "same_coins_score": auc([(r["score"], r["died"]) for r in liq]), "pool_money_only": auc([(-r["liq"], r["died"]) for r in liq]), "n_pool": len(liq),
                  "rugcheck_own": auc([(r["rugcheck"], r["died"]) for r in rug]), "score_on_rugcheck_coins": auc([(r["score"], r["died"]) for r in rug]), "n_rugcheck": len(rug)}
    out["auc"]["score_range95"] = pairs_range([(r["score"], r["died"]) for r in known])
    base = out["main"]["all"]["rate"]
    out["single_flags"] = sorted(({"id": i, **side([r for r in known if i in r["ids"]]), "base": base} for i in {i for r in known for i in r["ids"]}), key=lambda x: -x["n"])
    out["bands"] = [{"from": a, "to": b, **side([r for r in known if a <= r["score"] <= b])} for a, b in ((0, 24), (25, 49), (50, 79), (80, 100))]
    everyone = [dict(r, after=after) for r in known + [dict(r, state="unknown") for r in unknown]]
    out["money"] = [{"group": g, **money([r for r in everyone if want(r)], usd)} for usd in (100, 25, 500) for g, want in
                    (("no flag", lambda r: not r["flagged"]), ("flagged", lambda r: r["flagged"]), ("all", lambda r: True))]
    out["up"] = sum(r["state"] == "up" for r in known)
    out["traps"] = traps(known)
    xs = [r["x"] for r in known if r["x"] is not None]
    out["median_x"] = round(statistics.median(xs), 3) if xs else None
    return out


def traps(known):
    """Coins that look alive on the price page and still are a trap."""
    stuck = [r for r in known if r["facts"].get("cannot_sell") is True]
    makers = collections.defaultdict(list)
    for r in known:
        if r["maker"]:
            makers[r["maker"]].append(r)
    out = {"cannot_sell": len(stuck), "cannot_sell_price_up": sum(r["state"] == "up" for r in stuck), "cannot_sell_best_x": max((round(r["x"], 2) for r in stuck if r["x"]), default=None), "factory": None}
    big = max(makers.values(), key=len, default=[])
    if len(big) >= 5:
        out["factory"] = {"coins": len(big), "no_sale": sum(r["sells"] == 0 for r in big), "buys": statistics.median(r["buys"] or 0 for r in big), "pool_usd": round(statistics.median(r["liq"] or 0 for r in big)),
                          "flagged": sum(r["flagged"] for r in big), "died": sum(r["died"] for r in big)}
    return out


def second(rows, cut=CUT):
    known = judge([r for r in rows], 1800)[0]
    vec = lambda r: L.row(dict(r["facts"], points=r["points"], buys=r["buys"], sells=r["sells"]), r["chain"])
    old, new = [r for r in known if r["t"] < cut], [r for r in known if r["t"] >= cut]
    out = {"cut": cut, "learned_on": side(old), "checked_on": side(new), "auc_model": None, "auc_score": None, "auc_pool_money": None, "passed": False, "weights": []}
    if min(sum(r["died"] for r in g) for g in (old, new)) < 5 or min(sum(not r["died"] for r in g) for g in (old, new)) < 5:
        return out
    m = L.fit([vec(r) for r in old], [float(r["died"]) for r in old])
    out["auc_model"], out["auc_learned_on"] = auc([(L.danger(m, vec(r)), r["died"]) for r in new]), auc([(L.danger(m, vec(r)), r["died"]) for r in old])
    out["auc_score"], out["auc_pool_money"] = auc([(r["score"], r["died"]) for r in new]), auc([(-(r["liq"] or 0), r["died"]) for r in new])
    out["weights"] = sorted(([c, round(w, 2)] for c, w in zip(L.COLS, m["w"])), key=lambda x: -abs(x[1]))
    k = out["checked_on"]
    out["passed"] = out["auc_model"] >= 0.65 and min(k["died"], k["n"] - k["died"]) >= 30
    return out


def pairs_range(rows, times=2000):
    """95% range of auc() by drawing the coins again. Fixed seed: the same coins give the same range."""
    rng, got = random.Random(3), []
    for _ in range(times):
        a = auc([rows[rng.randrange(len(rows))] for _ in rows])
        if a is not None:
            got.append(a)
    got.sort()
    return [got[int(0.025 * len(got))], got[int(0.975 * len(got))]] if got else None


def third(rows, old_tokens, after=1800):
    """One fact, new coins only: does much trading for its pool warn?"""
    new = [r for r in rows if r["t"] >= CUT3 and (r["chain"], r["token"]) not in old_tokens]
    known, unknown, _ = judge(new, after)
    late = max((r["looks"][-1]["t"] for r in new), default=0)
    unknown = [r for r in unknown if late - r["t"] >= after * (1 + loader.SLACK)]            # the others are simply not that old yet
    read = lambda g: [(r["facts"]["turnover"], r["died"]) for r in g if r["facts"].get("turnover") is not None]
    a, b = read(known), read(known + [dict(r, died=True) for r in unknown])
    dead = sum(d for _, d in a)
    out = {"after_s": after, "met": len(new), "n": len(a), "died": dead, "not_read": len(known) - len(a), "unknown": len(unknown), "auc": auc(a), "range95": pairs_range(a) if a else None,
           "auc_unknown_as_dead": auc(b), "auc_score": auc([(r["score"], r["died"]) for r in known if r["facts"].get("turnover") is not None])}
    ok = after == 1800 and min(dead, len(a) - dead) >= 30
    out["passed"] = bool(ok and out["auc"] >= 0.65 and out["range95"][0] > 0.5 and out["auc_unknown_as_dead"] >= 0.65 and pairs_range(b)[0] > 0.5)
    out["enough"] = min(dead, len(a) - dead) >= 30
    return out


RED_TEAM = {"coins": 133, "after_s": 1800, "right_pairs": 0.51, "range95": [0.37, 0.68], "best_single_fact": "much trading for its pool", "best_single_fact_right_pairs": 0.74, "best_single_fact_picked_after": True,
            "source": "research/memelab/guard.md"}


def answer(d):
    """The one plain line for the page: the flag's test and the ranking together. Never better than the weaker of the two."""
    h = d["hour"]
    a, r = h["auc"]["score"], h["auc"]["score_range95"]
    if a is None:
        return "Weak and not proven. The one-hour test is still running; at 30 minutes our own red team found the ranking no better than a coin toss (51% right pairs on 133 coins)."
    ranks = r[0] > 0.5
    if d["passed"] and ranks and a >= 0.65:
        head = "It passed its test this one evening, not proven on any other day."
    else:
        head = "Weak and not proven."
    flag = "The pass mark on the flag was met after one hour" if d["passed"] else "The pass mark on the flag was NOT met after one hour"
    m = h["main"]
    return ("%s %s (%d of %d flagged coins died, %d of %d without the flag), %s the ranking by points was %s (%d%% right pairs, a toss is 50%%; the red team found 51%% at 30 minutes). A low score never means safe."
            % (head, flag, m["flagged"]["died"], m["flagged"]["n"], m["unflagged"]["died"], m["unflagged"]["n"], "and" if ranks == d["passed"] else "but",
               "better than a coin toss" if ranks else "not better than a coin toss", math.floor(100 * a + 0.5)))


def ny(t):
    return datetime.datetime.fromtimestamp(t, zoneinfo.ZoneInfo("America/New_York")).strftime("%H:%M")


def words(main):
    m, a = main["main"], main["main"]["all"]
    if not a["n"]:
        return "No answer yet: no coin has been watched for a full hour."
    pct = lambda s: "%d of %d (%d%%)" % (s["died"], s["n"], math.floor(100 * s["rate"] + 0.5)) if s["n"] else "0 of 0"
    tail = "%s of the flagged coins died within about an hour, and so did %s of the coins without that flag. All coins together: %s." % (pct(m["flagged"]), pct(m["unflagged"]), pct(a))
    if main["passed"]:
        return "The score did separate them in this sample: " + tail
    if not m["enough"]:
        return "Not proven, too few coins: " + tail
    return "The score did NOT pass its test: " + tail


def keep(rows, path):
    """The coins of the test without web text (no names), so anybody can run the sums again."""
    with open(path, "w", encoding="utf-8") as f:
        for r in sorted(rows, key=lambda r: r["t"]):
            f.write(json.dumps({"id": "%s:%s" % (r["chain"], r["token"]), "t": r["t"], "maker": r["maker"], "rugcheck": r["rugcheck"], "facts": r["facts"], "score": r["score"],
                                "looks": [[x["t"], x["found"], x["price"], x["liq"]] for x in r["looks"]]}, separators=(",", ":")) + "\n")


def report(run, now, run3=None):
    rows, seen, looks = load(run)
    extra = load(run3)[0] if run3 else []
    old = {(c, t) for c, t in looks}
    first = {}
    for (chain, token), ls in looks.items():
        first[(chain, token)] = min(ls, key=lambda x: x["t"])
    empty = collections.Counter(c for (c, _), x in first.items() if x["found"] and x["liq"] is not None and x["liq"] < loader.DEAD_LIQ)
    met = collections.Counter(c for (c, _) in first)
    sol = [x["t"] for (c, _), x in first.items() if c == "solana"]
    gone = [x for (c, _), x in first.items() if c == "solana" and x["found"] and x["liq"] is not None and x["liq"] < loader.DEAD_LIQ]
    busy = [x for (c, _), x in first.items() if c == "solana" and x["found"] and x["liq"] is not None and (x.get("buys_h1") or 0) >= 10]
    sym = [F.clean(x["symbol"]) for x in seen if x.get("symbol")]
    twice = collections.Counter(sym)
    main = horizon(rows, 3600, now)
    out = {
        "answer": "", "made_at": int(now), "kind": "recorded and tested, paper only", "rules_version": S.rules()["version"], "flag_at": S.rules()["flag_at"], "pass_mark": PASS, "verdict": words(main), "passed": main["passed"],
        "sample": {"from": min((r["t"] for r in rows), default=None), "to": max((r["t"] for r in rows), default=None),
                   "text": "Brand-new coins met on Dec 26, 2026 from %s New York: Solana from RugCheck's newest list, BNB chain, Ethereum and Base from new pairs on PancakeSwap and Uniswap. Not all coins, one evening only."
                           % (ny(min(r["t"] for r in rows)) if rows else "?"),
                   "met": len(seen), "with_a_pool": dict(met), "already_empty_at_first_look": dict(empty), "in_the_test": dict(collections.Counter(r["chain"] for r in rows)), 
                   "solana_first_looks": len(sol), "solana_empty": len(gone), "solana_with_10_buys": len(busy), "solana_with_10_buys_empty": sum(x["liq"] < loader.DEAD_LIQ for x in busy)},
        "names": {"solana_coins": len(sym), "famous_name": sum(s.translate(F.LOOKS) in F.FAMOUS for s in sym), "name_used_twice": sum(twice[s] > 1 for s in sym), "most_copied": twice.most_common(1)[0][1] if twice else 0,
                  "fake_letters": sum(F.fake_letters(x["symbol"]) for x in seen if x.get("symbol"))},
        "second_test": second(rows),
        "hour": main, "half_hour": horizon(rows, 1800, now),
        "levels": dict(collections.Counter(r["level"] for r in rows)),
        "red_team": RED_TEAM, "third_test": {"cut": CUT3, "main": third(extra, old), "early": third(extra, old, 900)},
    }
    out["answer"] = answer(out)
    return out, rows


def page(d):
    """The result in plain words (research/memelab/safe.md)."""
    pct = lambda x: "-" if x is None else "%d%%" % math.floor(100 * x + 0.5)
    rng = lambda s: "-" if not s["range95"] else "%s to %s" % (pct(s["range95"][0]), pct(s["range95"][1]))
    h, s = d["hour"], d["sample"]
    out = ["# The danger score, tested", "", "**%s**" % d["answer"], "", "The red team's attack (133 coins, 30 minutes): 51% right pairs, range 37% to 68%, not better than looking at the pool size alone. One single fact, much trading for its pool, reached 74%, but it was picked after seeing the answer: it proves nothing until test 3 below. The points are not changed tonight.", "", "Recorded on %s New York, paper only. %s The weights and the pass mark were committed before the outcomes (`memelab/safe/README.md`)."
           % (datetime.datetime.fromtimestamp(d["made_at"], zoneinfo.ZoneInfo("America/New_York")).strftime("%b %d %H:%M"), s["text"]), ""]
    if s["solana_first_looks"]:
        out += ["Before any score: of %d new Solana coins looked at 4 to 5 minutes after they were made, **%d (%s) already had under $100 in the pool**. Of the %d with 10 or more buys, %d (%s) were already empty."
                % (s["solana_first_looks"], s["solana_empty"], pct(s["solana_empty"] / s["solana_first_looks"]), s["solana_with_10_buys"], s["solana_with_10_buys_empty"],
                   pct(s["solana_with_10_buys_empty"] / max(1, s["solana_with_10_buys"]))), "The test below is only about coins that still had money in them at that first look.", ""]
    for name, k in (("After one hour (the main test)", "hour"), ("After 30 minutes (side question)", "half_hour")):
        x = d[k]
        if not x["main"]["all"]["n"]:
            out += ["## " + name, "", "Still running: no coin has been watched that long yet.", ""]
            continue
        out += ["## " + name, "", "| coins | n | died | share | could be (95%) |", "|---|---|---|---|---|"]
        out += ["| %s | %d | %d | %s | %s |" % (w, v["n"], v["died"], pct(v["rate"]), rng(v)) for w, v in (("flagged, 50 points or more", x["main"]["flagged"]), ("not flagged", x["main"]["unflagged"]), ("**all (the base rate)**", x["main"]["all"]))]
        out += ["", "Chance that luck alone makes a gap this big: %s. %s: %s. Not looked at in time: %d (all counted as dead, the shares are %s flagged, %s not flagged)."
                % ("under 0.1%" if x["main"]["p"] < 0.001 else "%.1f%%" % (100 * x["main"]["p"]), "Pass mark met" if k == "hour" else "Same mark met here (a side question, it does not count as a pass)", "yes" if x["passed"] else "**no**", x["unknown"], pct(x["unknown_as_dead"]["flagged"]["rate"]), pct(x["unknown_as_dead"]["unflagged"]["rate"])), "",
                "By points: " + "; ".join("%d to %d: %d of %d died" % (b["from"], b["to"], b["died"], b["n"]) for b in x["bands"]) + ".", "",
                "By chain: " + "; ".join("%s flagged %d of %d, not flagged %d of %d" % (c, v["flagged"]["died"], v["flagged"]["n"], v["unflagged"]["died"], v["unflagged"]["n"]) for c, v in x["by_chain"].items()) + ".", "",
                "One coin per maker: flagged %d of %d, not flagged %d of %d. Only red flag points, no doubt points: %d of %d against %d of %d." % tuple(
                    x[t][g][z] for t in ("one_per_maker", "points_only") for g in ("flagged", "unflagged") for z in ("died", "n")), ""]
        a = x["auc"]
        out += ["Ranking power (0.5 = coin toss, 1 = perfect): the score %s; on coins with a known pool the score %s and simply \"less money in the pool\" %s (n %d); on Solana the score %s and RugCheck's own score %s (n %d)."
                % (a["score"], a["same_coins_score"], a["pool_money_only"], a["n_pool"], a["score_on_rugcheck_coins"], a["rugcheck_own"], a["n_rugcheck"]), ""]
        out += ["| $100 into each, costs in | bought | came back, average | middle one | average without the best | made money | lost 90% or more |", "|---|---|---|---|---|---|---|"]
        out += ["| %s | %d | $%s | $%s | $%s | %d | %d |" % (m["group"], m["n"], m["average"], m["median"], m["average_without_best"], m["made_money"], m["lost_all"]) for m in x["money"] if m["usd"] == 100 and m["n"]]
        out += ["", "Bought at the look after the score, sold at the outcome look, costs from `memelab/costs.py` (partly estimates). Coins that died before they could be bought are not in this table. $25 and $500: see `safe.json`.", ""]
        if k == "hour":
            out += ["| single flag | coins with it | died | share | base rate |", "|---|---|---|---|---|"] + ["| %s | %d | %d | %s | %s |" % (v["id"], v["n"], v["died"], pct(v["rate"]), pct(v["base"])) for v in x["single_flags"]]
            out += ["", "Many flags are looked at here, so one or two will look good or bad by luck.", ""]
    q = h["traps"]
    if h["main"]["all"]["n"]:
        out += ["## Traps the price page does not show", ""]
        if q["cannot_sell"]:
            out += ["- A test sale failed on %d coin%s of the one-hour test at the first look; %d of them showed a HIGHER price an hour later. On the screen a win, in the hand $0: the main test looks only at price and pool."
                    % (q["cannot_sell"], "" if q["cannot_sell"] == 1 else "s", q["cannot_sell_price_up"])]
        if q["factory"]:
            v = q["factory"]
            out += ["- One maker put out %d coins of this sample: about $%s in each pool, about %d buys, and no sale at all in %d of them at the first look. %d were flagged, %d counted as died within the hour: the price just stands still. This is the main reason the highest points do not die most often. A row of copies like this is a machine, not a crowd."
                    % (v["coins"], format(v["pool_usd"], ","), v["buys"], v["no_sale"], v["flagged"], v["died"])]
        out += [""]
    t = d["second_test"]
    out += ["## Side test 2: does the first look hold any warning at all?", ""]
    out += ["One small model learned on %d older coins, checked once on %d newer ones: ranking power %s, against %s for the danger score and %s for \"less money in the pool\". Its mark was 0.65: %s. What it leaned on most: %s."
            % (t["learned_on"]["n"], t["checked_on"]["n"], t["auc_model"], t["auc_score"], t["auc_pool_money"], "met" if t["passed"] else "**not met**", ", ".join(w[0] for w in t["weights"][:3]))
            if t["auc_model"] is not None else "Not enough coins yet.", "", "Same evening, same kind of coins, 30 minutes on; partial numbers were seen at 18:18 before this final count, nothing was changed after. A lead for a later test, not a tool.", ""]
    out += ["## Test 3: one single fact on new coins only", "", "Much trading for its pool, written down before the first of these coins was met (from %s New York)." % ny(d["third_test"]["cut"]), ""]
    for name, t in (("Main, 30 minutes on", d["third_test"]["main"]), ("Early reading, 15 minutes on (cannot pass)", d["third_test"]["early"])):
        out += ["- %s: " % name + ("no coin has been watched that long yet." if t["auc"] is None else "%s right pairs (95%% range %s to %s) on %d coins, %d died; the danger score on the same coins %s. %s"
                % (pct(t["auc"]), pct(t["range95"][0]), pct(t["range95"][1]), t["n"], t["died"], pct(t["auc_score"]), "" if t["after_s"] != 1800 else "Pass mark met." if t["passed"] else "Pass mark not met." if t["enough"] else "Too few coins, no answer yet."))]
    out += [""]
    n = d["names"]
    out += ["## Copied names", "", "Of %d new Solana coins met, %d shared their name with another new coin met the same evening, %d carried a famous coin's name and %d used look-alike letters. The most copied name was used %d times."
            % (n["solana_coins"], n["name_used_twice"], n["famous_name"], n["fake_letters"], n["most_copied"]), "",
            "## What this cannot say", "", "One Saturday evening, one or two hours, brand-new coins only. A coin that lived an hour can die the next. A flagged coin can live. A low score is not \"safe\", and nothing here says a coin is worth buying."]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    import time
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--run3", help="the folder of test 3 (new coins only)")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    d, rows = report(a.run, time.time(), a.run3)
    if a.write:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        with open(OUT[:-4] + "md", "w", encoding="utf-8") as f:
            f.write(page(d))
        keep(rows, os.path.join(os.path.dirname(os.path.abspath(__file__)), "test1_coins.jsonl"))
    print(json.dumps(d, indent=1))
