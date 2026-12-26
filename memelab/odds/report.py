"""python -m memelab.odds.report : research/memelab/odds.json and odds.md, from the chain cohorts and from the shared store. `--prices` also fetches bitcoin for the plain choices."""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time

from memelab import loader

from . import collect, crowd, stats
from .stats import blind, cell, share, tidy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "research", "memelab")
HOUR, DAY, WEEK = 3600, 86400, 604800
AGES = {60: "1 minute old", 300: "5 minutes old", 3900: "1 hour old", 90300: "1 day old", 608700: "7 days old"}
AFTER = {HOUR: "1 hour", DAY: "1 day", WEEK: "7 days"}
LIQ = [(100, 1e3, "$100 to $1,000"), (1e3, 5e3, "$1,000 to $5,000"), (5e3, 2e4, "$5,000 to $20,000"), (2e4, 1e5, "$20,000 to $100,000"), (1e5, 1e18, "over $100,000")]
EARLY = [(0, 11, "0 to 10 trades"), (11, 51, "11 to 50 trades"), (51, 201, "51 to 200 trades"), (201, 10 ** 9, "over 200 trades")]
VOL = [(0, 1e3, "under $1,000 an hour"), (1e3, 1e4, "$1,000 to $10,000 an hour"), (1e4, 1e5, "$10,000 to $100,000 an hour"), (1e5, 1e18, "over $100,000 an hour")]
NAMES = {"pump": "Solana, the big launch site", "base": "Base, Uniswap, without the robot maker", "base_all": "Base, Uniswap, every birth", "ethereum": "Ethereum, Uniswap", "ethereum2": "Ethereum, second sample", "new_pools": "Price site's new pools list, all chains", "graduated": "Solana coins that sold out their launch and got a real pool",
         "launch_chain": "Solana launches, m-data's own separate draw"}
LISTS = ("graduated", "launch_chain", "new_pools")
BIAS = {
    "pump": "None from dead coins: the list is the launch site's own birth record. It covers one site only (the biggest), and only coins paid for in SOL are priced.",
    "base": "None from dead coins: the list is the exchange's own record. Leaves out other exchanges on Base and coins paid for in a coin we cannot price. Money in v4 pools is an estimate.",
    "ethereum": "None from dead coins: the list is the exchange's own record. Leaves out other exchanges on Ethereum. Money in v4 pools is an estimate.",
    "base_all": "None from dead coins: the list is the exchange's own record. The robot maker's pools show money that is not real, so read the table without them first.",
    "ethereum2": "Same as the first Ethereum sample, drawn again with a new seed that was written down first.",
    "graduated": "None from dead coins: every coin that leaves the launch site is moved by one public address, and m-data draws from that list at random. But these are the few winners of the launch: most coins never get here. One site, about a week.",
    "launch_chain": "None from dead coins: random moments, one random launch each, drawn and read by m-data with separate code. Priced only when paid for in SOL or a dollar coin.",
    "new_pools": "A price site shows a pool only after it has seen it, so coins that died in their first minutes are partly missing: real odds are worse than this list. It began tonight: 1 day and 7 days are not known yet.",
}


def chain_units(name, plan, nights=True):
    out, lost = [], 0
    for r in collect.read(name) + (collect.read(name + "_night") if nights else []):
        if not r.get("pool"):
            lost += 1
            continue
        full = len(r["looks"]) == len(plan["looks_after_birth_s"])
        out.append({"id": r["pool"]["id"], "chain": r["pool"]["chain"], "kind": r["pool"]["dex"], "cohort": name, "moment": r["moment"], "early": r.get("early"), "hook": r.get("hook"),
                    "looks": r["looks"], "ages": plan["looks_after_birth_s"], "full": full, "born": r["pool"]["created"]})
    return out, lost


def store_units(how="new_pools"):
    by, out = loader.snaps_by_pool(), []
    for p in loader.pools(how):
        looks = by.get(p["id"], [])
        k = next((i for i, s in enumerate(looks) if s["found"] and s["price"]), None)
        looks = looks[k:] if k is not None else looks
        age = looks[0]["t"] - p["created"] if looks and p["created"] else None
        out.append({"id": p["id"], "chain": p["chain"], "kind": p["dex"], "cohort": how, "moment": p["first_seen"] // 600, "early": None, "vol": looks[0]["vol_h1"] if looks else None,
                    "looks": looks, "ages": [], "full": True, "born": p["created"], "age": age})
    return out


def liq_at(u, buy):
    i = u["ages"].index(buy) if buy is not None else 0
    return u["looks"][i]["liq"] if i < len(u["looks"]) else None


def band(v, bands):
    return next((lab for a, b, lab in bands if v is not None and a <= v < b), None)


def alive(units, plan):
    """Of every birth: how many still have $100 in the pool at each look. Nothing is left out but the coins we could not read."""
    out = []
    for i, a in enumerate(plan["looks_after_birth_s"]):
        rows = []
        for u in units:
            s = u["looks"][i] if i < len(u["looks"]) else None
            if s is None or s["price"] is None or s["liq"] is None:
                rows.append({"state": "unknown", "moment": u["moment"]})
            else:
                rows.append({"state": "dead" if loader.is_dead(s) else "alive", "moment": u["moment"]})
        out.append({"age_s": a, "births": len(rows), "unknown": sum(r["state"] == "unknown" for r in rows), "alive": share(rows, "alive")})
    return out


def halves(units):
    m = sorted({u["moment"] for u in units})
    cut = m[len(m) // 2] if m else 0
    return [u for u in units if u["moment"] < cut], [u for u in units if u["moment"] >= cut]


ROBOT = "0xbdf938149ac6a781f94faa0ed45e6a0e984c6544"       # the contract behind the odd pools on Base; found by looking, so every split on it says so


def robot(units):
    mine = [u for u in units if u["hook"] == ROBOT]
    big = lambda us, a, usd: sum((liq_at(u, a) or 0) >= usd for u in us)
    return {"births": len(mine), "of": len(units), "buyable": big(mine, 300, 100), "buyable_all": big(units, 300, 100), "alive_after_a_day": big(mine, 90300, 100), "over_100k": big(mine, 300, 1e5),
            "over_100k_all": big(units, 300, 1e5), "added_after_looking": True}


def saved(name):
    p = os.path.join(collect.DIR, name)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f] if name.endswith("l") else json.load(f)


def operators():
    """Coins on Ethereum bought by the same wallets as other coins (crowd.py): scripted pumps."""
    books = {}
    for n in ("ethereum", "ethereum2"):
        books.update(saved("crowd_%s.json" % n) or {})
    return crowd.same_hands(books), len(books)


def why_up(ch):
    """What made the first hour go up: looked at after the numbers, and said so."""
    mine, tested = operators()
    if not tested:
        return None
    out = {"added_after_looking": True, "coins_with_buyers_read": tested, "same_wallets": len(mine), "samples": []}
    for name, units in ch:
        for buy in (60, 300):
            us = [u for u in units if u["kind"] in ("uniswap-v2", "uniswap-v3")]
            for what, part in (("same wallets in coin after coin", [u for u in us if u["id"] in mine]), ("all other v2 and v3 coins", [u for u in us if u["id"] not in mine])):
                rows = [r for r in (stats.one(u, buy, HOUR) for u in part) if r["buyable"]]
                day = [r for r in (stats.one(u, buy, DAY) for u in part) if r["buyable"]]
                m = stats.money(rows) if rows else None
                if m:
                    out["samples"].append({"sample": name, "buy_age_s": buy, "coins": what, "n": m["n"], "moments": len({r["moment"] for r in rows}), "dead_after_a_day": sum(r["state"] == "dead" for r in day),
                                           **{k: m[k] for k in ("median", "mean", "mean_lo", "mean_hi", "mean_without_best_5pct")}})
    sold = [x for n in ("ethereum", "ethereum2") for x in saved("tax_%s.jsonl" % n) or [] if "why" not in x]
    got = [x["stranger"] * x["in_1h"] for x in sold if x.get("stranger") is not None and x.get("in_1h")]
    out["stranger"] = {"coins": len(sold), "all_through": sum(v >= .99 for v in got), "taxed": sum(.01 < v < .99 for v in got), "blocked_or_no_answer": len(sold) - sum(v > .01 for v in got)}
    return out


def hour_test(ch):
    """The one plus of the study, with everything that belongs next to it."""
    out = []
    for name, units in ch:
        for buy in (60, 300):
            for what, us in (("all pools", units), ("v2 and v3 only", [u for u in units if u["kind"] in ("uniswap-v2", "uniswap-v3")])):
                rows = [r for r in (stats.one(u, buy, HOUR) for u in us) if r["buyable"]]
                m = stats.money(rows) if rows else None
                if m:
                    out.append({"sample": name, "buy_age_s": buy, "pools": what, "n": m["n"], "moments": len({r["moment"] for r in rows}), "too_few": m["n"] < stats.MIN_N,
                                **{k: m[k] for k in ("median", "mean", "mean_lo", "mean_hi", "mean_without_best", "mean_without_best_5pct", "got_more_back")},
                                "holds": bool(m["mean_lo"] and m["mean_lo"] > 100 and m["mean_without_best_5pct"] > 100)})
    return out


def cohort(name, units, plan, lost=0):
    buys = [None] if name in LISTS else [60, 300]
    c = {"id": name, "name": NAMES[name], "births": len(units) + lost, "not_read": lost, "moments": len({u["moment"] for u in units}), "bias": BIAS[name], "chains": sorted({u["chain"] for u in units})}
    if units:
        c["first"], c["last"] = min(u["born"] or 9e9 for u in units), max(u["born"] or 0 for u in units)
    c["odds"] = [cell(units, b, h) for b in buys for h in AFTER]
    if name in LISTS:
        c["by_chain"] = [cell([u for u in units if u["chain"] == ch], None, h, ch) for ch in c["chains"] for h in AFTER]
        c["by_liquidity"] = [cell([u for u in units if band(liq_at(u, None) if u["looks"] else None, LIQ) == lab], None, h, lab) for _, _, lab in LIQ for h in AFTER]
        c["by_volume"] = [cell([u for u in units if band(u["vol"], VOL) == lab], None, h, lab) for _, _, lab in VOL for h in AFTER]
        return c
    c["alive"] = alive(units, plan)
    c["by_age"] = [cell(units, a, h, AGES[a]) for a in AGES for h in AFTER if any(a + h <= g <= a + h * 1.5 for g in plan["looks_after_birth_s"])]
    c["by_liquidity"] = [cell([u for u in units if band(liq_at(u, 300), LIQ) == lab], 300, h, lab) for _, _, lab in LIQ for h in AFTER]
    c["by_volume"] = [cell([u for u in units if band(u["early"], EARLY) == lab], 300, h, lab) for _, _, lab in EARLY for h in AFTER]
    c["by_type"] = [cell([u for u in units if u["kind"] == k], 300, h, k) for k in sorted({u["kind"] for u in units}) for h in AFTER]
    old, new = halves(units)
    c["older_half"], c["newer_half"] = ([cell(v, b, h) for b in buys for h in AFTER] for v in (old, new))
    c["blind"] = [blind(units, b, h) for b in buys for h in AFTER]
    if name == "pump":
        got = [u for u in units if len(u["looks"])]
        c["graduated"] = share([{"state": "yes" if any(s.get("grad") for s in u["looks"]) else "no", "moment": u["moment"]} for u in got], "yes")
    return c


def passes(cohorts):
    """The pass mark in plan.json, as code: median and mean-without-best-5% both over $100, in both halves."""
    out = []
    kind = lambda x: x["money"]["100"]["pool_buys_back"]          # the kinder reading: even that has to pass
    for c in cohorts:
        for a, b in zip(c.get("older_half", []), c.get("newer_half", [])):
            ok = [x.get("money") and kind(x)["median"] > 100 and kind(x)["mean_without_best_5pct"] > 100 for x in (a, b)]
            out.append({"cohort": c["id"], "buy_age_s": a["buy_age_s"], "after_s": a["after_s"], "judged": bool(a.get("money") and b.get("money")), "pass": bool(all(ok))})
    return out


def plain(units):
    """$100 in bitcoin over the same days, bought at each coin's 5 minute mark, exchange fees in. Doing nothing = $100."""
    p = os.path.join(collect.DIR, "btc.json")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        px = {int(k): v for k, v in json.load(f).items()}
    from memelab import costs
    out = {}
    for h in AFTER:
        v = []
        for m in sorted({u["moment"] for u in units}):
            a, b = px.get(m // 3600 * 3600), px.get((m + h) // 3600 * 3600)
            if a and b:
                v.append(costs.listed_round_trip(100, a, b)["back"])
        out[str(h)] = {"n_moments": len(v), "mean": stats.mean(v), "median": stats.median(v)}
    return out


def get_prices(units):
    from . import net
    need = {(m + h) // 3600 * 3600 for m in {u["moment"] for u in units} for h in (0, *AFTER)}
    px = {t: net.usd("BTC", t) for t in sorted(need) if t < time.time()}
    with open(os.path.join(collect.DIR, "btc.json"), "w") as f:
        json.dump({str(k): v for k, v in px.items() if v}, f)


def second_opinion():
    """Our sums against Uniswap's own quotes at the same old blocks (check.py): coins where the pool still held enough of other people's money to answer."""
    out = {}
    for ch in ("base", "ethereum"):
        p = os.path.join(collect.DIR, "check_%s.json" % ch)
        if os.path.exists(p):
            with open(p) as f:
                rows = json.load(f)
            pairs = [(s[1], s[2]) for r in rows if r["buy_works"] for s in r["sells"] if s[1] is not None]
            both = [(a, b) for a, b in pairs if a >= 1 and b >= 1]
            off = sorted(abs(a / b - 1) for a, b in both)
            out[ch] = {"coins": len(rows), "buys_quoted": sum(r["buy_works"] for r in rows), "sells": len(pairs), "both_pay": len(both), "typical_gap": stats.median(off), "worst_gap": off[-1] if off else None,
                       "both_nothing": sum(a < 1 and b < 1 for a, b in pairs), "only_ours_pays": sum(a >= 1 > b for a, b in pairs), "only_quote_pays": sum(b >= 1 > a for a, b in pairs)}
    return out


def pick(c, buy, after):
    return next((x for x in c["odds"] if x["buy_age_s"] == buy and x["after_s"] == after), None)


def pc(s):
    return "%d%% (%d to %d)" % (round(100 * s["p"]), round(100 * s["lo"]), round(100 * s["hi"])) if s and s["p"] is not None else "-"


def usd(v):
    return "-" if v is None else "$%.0f" % v if abs(v) >= 10 else "$%.2f" % v


def line(x, first):
    if x.get("too_few"):
        return "| %s | %d | too few to say | | | | | | | | |" % (first, x["known"])
    s, m = x["states"], x["money"]["100"]
    k = m["pool_buys_back"]
    return "| %s | %d | %s | %s | %s | %s | %d (%s) | **%s** to %s | %s to %s | %s to %s | %s to %s |" % (
        first, x["known"], pc(s["up"]), pc(s["down"]), pc(s["down90"]), pc(s["dead"]), s["unknown"]["k"], pc(x["dead_with_unknown"]), usd(m["median"]), usd(k["median"]),
        usd(m["mean"]), usd(k["mean"]), usd(m["mean_without_best"]), usd(k["mean_without_best"]), usd(m["mean_without_best_5pct"]), usd(k["mean_without_best_5pct"]))


HEAD = ("| %s | n | up | down | down 90%%+ | dead | unknown (dead share if they all are) | $100: median | mean | mean without the best coin | without the best 5%% |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|")


def day(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%b %d")


def hour_md(rows, why):
    L = ["**NOT PROVEN: the one hour average.** It is the only plus in the main tables. Not hidden, and not a tip. Sell taxes, and bots that buy just ahead of you, are not counted in it. The first sample raised the question; the second was drawn with a new seed, written down first, only to test it.", "",
         "| sample | bought, sold 1 hour later | pools | n (moments) | $100: median | mean without the best 5% | mean | 95% range of the mean, by moment | holds |", "|---|---|---|---|---|---|---|---|---|"]
    for x in rows:
        L += ["| %s | %s | %s | %d (%d)%s | %s | %s | %s | %s to %s | %s |" % (x["sample"], AGES[x["buy_age_s"]], x["pools"], x["n"], x["moments"], ", few" if x["too_few"] else "", usd(x["median"]), usd(x["mean_without_best_5pct"]),
                                                                         usd(x["mean"]), usd(x["mean_lo"]), usd(x["mean_hi"]), "yes" if x["holds"] else "no")]
    new = [x for x in rows if x["sample"] == "second"]
    if new:
        L += ["", "The test written first: %d of the %d rows of the second sample pass. Over all pools it does not hold; the part that passes is the one explained below, so the verdict stays: not proven." % (sum(x["holds"] for x in new), len(new))]
    return L + ["", "In v2 and v3 pools the money in the pool is read; in v4 pools it is an estimate. `holds` = the low end of the range AND the mean without the best 5% are above $100.", ""] + why_md(why)


def why_md(w):
    if not w:
        return []
    L = ["**Where that plus comes from (looked at after the numbers).** We read who bought in the first hour of %d v2 and v3 coins. In %d of them at least half of the buyers are the same wallets that bought other coins of the sample: "
         "scripts, not a crowd (a few of the shared wallets may be other people's trading bots). In the six we opened up, the same 40 or so wallets bought in the same order with the same sizes, stopped after about 96 minutes, and then the pool was emptied." % (w["coins_with_buyers_read"], w["same_wallets"]), "",
         "| sample | bought, sold 1 hour later | coins | n (moments) | $100: median | mean without the best 5% | mean | 95% range | dead a day later |", "|---|---|---|---|---|---|---|---|---|"]
    for x in w["samples"]:
        L += ["| %s | %s | %s | %d (%d) | %s | %s | %s | %s to %s | %d of %d |" % (x["sample"], AGES[x["buy_age_s"]], x["coins"], x["n"], x["moments"], usd(x["median"]), usd(x["mean_without_best_5pct"]), usd(x["mean"]), usd(x["mean_lo"]),
                                                                                usd(x["mean_hi"]), x["dead_after_a_day"], x["n"])]
    t = w["stranger"]
    return L + ["", "In those coins the price in that hour is made by the script that later empties the pool, and we cannot know what the script does when a stranger's $100 arrives. Could a stranger have moved coins into the pool after an hour? Asked for %d coins that still paid: "
                "%d let everything through, %d took a tax, %d blocked it or gave no answer." % (t["coins"], t["all_through"], t["taxed"], t["blocked_or_no_answer"]), ""]


def md(o):
    L = ["# What happens if you buy brand new coins", "", "Made %s UTC. Recorded on public chains; money is simulated with the shared cost model at $100. Paper only." % o["made"], "", "**%s**" % o["answer"], ""]
    for c in o["cohorts"]:
        L += ["## " + c["name"], ""]
        if not c["births"]:
            L += ["Not known yet: no such pools in the shared store here.", ""]
            continue
        L += ["%d births, %d random moments, born %s to %s. %d could not be read at all. Bias: %s" % (c["births"], c["moments"], day(c["first"]), day(c["last"]), c["not_read"], c["bias"]), ""]
        w = c.get("one_maker")
        if w:
            L += ["**One robot maker.** %d of the %d births came through one and the same robot contract, and so did %d of the %d coins that could be bought. Its pools show huge money (%d of the %d that show over $100,000 are its own), but that "
                  "money cannot be real (about $190 million a pool): after a day %d of its coins still held $100. Big money in a minutes-old pool is a warning, not safety. **This split was made after seeing the numbers.** %s" % (
                      w["births"], w["of"], w["buyable"], w["buyable_all"], w["over_100k"], w["over_100k_all"], w["alive_after_a_day"],
                      "The table here leaves that maker out." if c["id"] == "base" else "The table here has it in."), ""]
        if c["id"] == "ethereum":
            L += hour_md(o["ethereum_hour"]["rows"], o["ethereum_hour"]["why_it_went_up"])
        if c.get("alive"):
            L += ["Still $100 or more in the pool: " + ", ".join("%s: %s" % (nice(a["age_s"]), pc(a["alive"])) for a in c["alive"]) + ". Of all births, dead ones in.", ""]
        blank = c["odds"][0]["not_read"]
        if blank:
            L += ["No price for %d of these births at the first look (paid for in a coin we cannot price, or the node did not answer; the busiest coins are the hardest to read). They are not in the shares below." % blank, ""]
        if any(x.get("money") for x in c["odds"]):
            L += [HEAD % "bought, then waited"]
            L += [line(x, ("%s, %s" % (AGES.get(x["buy_age_s"], "when first seen"), AFTER[x["after_s"]]))) for x in c["odds"]]
            L += ["", "Left out of these rows because the pool held under $100 at the buy (nobody else was there, or nothing could be bought): " + ", ".join(
                "%d of %d at %s" % (x["not_buyable"], x["seen"], AGES.get(x["buy_age_s"], "first sight")) for x in c["odds"] if x["after_s"] == HOUR) + ".", ""]
        else:
            L += ["Too few coins with $100 in the pool to give their odds yet: " + "; ".join("%s, %s: %d" % (AGES.get(x["buy_age_s"], "first sight"), AFTER[x["after_s"]], x["known"]) for x in c["odds"]) + " (30 needed). %d of %d had under $100 "
                  "in the pool at first sight: that is the main result." % (c["odds"][0]["not_buyable"], c["odds"][0]["seen"] - c["odds"][0]["not_read"]), ""]
        x = next((x for x in c["odds"] if x.get("money")), None)
        if x:
            L += ["Other sizes (%s, %s): " % (AGES.get(x["buy_age_s"], "when first seen"), AFTER[x["after_s"]]) + "; ".join("$%s becomes %s to %s median, %s to %s mean" % (u, usd(x["money"][u]["median"]), usd(x["money"][u]["pool_buys_back"]["median"]), usd(x["money"][u]["mean"]),
                                                                                                                                                       usd(x["money"][u]["pool_buys_back"]["mean"]))
                  for u in ("25", "100", "500")) + ". The $100 mean's 95%% range: %s to %s." % (usd(x["money"]["100"]["mean_lo"]), usd(x["money"]["100"]["mean_hi"])), ""]
        got = [x for x in c.get("blind", []) if x.get("money")] if c["id"] == "pump" else []
        if got:
            L += ["If you had bought every single birth, the empty ones too: " + "; ".join("%s, %s: $100 becomes %s to %s at the median, %s to %s on average (n %d)" % (
                AGES[x["buy_age_s"]], AFTER[x["after_s"]], usd(x["money"]["100"]["median"]), usd(x["money"]["100"]["pool_buys_back"]["median"]), usd(x["money"]["100"]["mean"]), usd(x["money"]["100"]["pool_buys_back"]["mean"]),
                x["n"]) for x in got) + ".", ""]
        for key, title in (("by_age", "age at the buy"), ("by_liquidity", "money in the pool at the buy"), ("by_volume", "trading at the start"), ("by_type", "pool type"), ("by_chain", "chain")):
            if c.get(key):
                rows, few = [x for x in c[key] if x.get("money")], sorted({x["label"] for x in c[key] if x["n"] and not x.get("money")}, key=str)
                if rows:
                    L += [HEAD % title] + [line(x, "%s, %s later" % (x["label"], AFTER[x["after_s"]])) for x in rows] + [""]
                if few:
                    L += ["Fewer than %d coins, too few to say (%s): %s." % (stats.MIN_N, title, ", ".join(few)), ""]
    if o["second_opinion"]:
        L += ["## Second opinion", "", "We asked Uniswap's own quote contract, at the same old blocks, what $100 bought and what those coins would sell for (v4 pools, where our depth is an estimate)."]
        L += ["", *("- %s: %d coins. Where both say money comes back (%d sells), the typical gap is %s and the worst %s. Both say nothing: %d. Only our kind reading pays: %d (the pool held no money but ours: that is the low end of our pair). "
                    "Only the quote pays: %d." % (NAMES[k], v["coins"], v["both_pay"], "%.1f%%" % (100 * v["typical_gap"]) if v["typical_gap"] is not None else "-", "%.0f%%" % (100 * v["worst_gap"]) if v["worst_gap"] is not None else "-",
                                                 v["both_nothing"], v["only_ours_pays"], v["only_quote_pays"]) for k, v in o["second_opinion"].items()), ""]
    L += ["## The plain choices, same days", ""]
    L += ["Doing nothing: $100. Bitcoin, exchange fees in: " + (", ".join("%s %s on average (%d moments)" % (AFTER[int(h)], usd(v["mean"]), v["n_moments"]) for h, v in o["bitcoin"].items()) if o["bitcoin"] else
          "not fetched yet") + ".", "", "## The pass mark, written first", "", o["pass_mark"], "",
          "%d of %d judged buy-and-wait pairs pass." % (sum(x["pass"] for x in o["passes"]), sum(x["judged"] for x in o["passes"])), "", "## What others published (their counts, not ours)", "", *("- %s (%s). Counted: %s. Says: %s" % (x["who"], x["published"], x["counted"], x["says"]) for x in o["by_others"]), "", "## Not known yet", ""]
    L += ["- " + x for x in o["not_known"]] + ["", "## How it was done", ""] + ["- " + x for x in o["method"]] + [""]
    return "\n".join(L)


def nice(s):
    return "%d min" % (s // 60) if s < 3600 else "%d h" % (s // 3600) if s < 86400 else "%d days" % round(s / 86400) if s >= 172800 else "1 day"


def one_line(c, buy, after, what):
    x = c and c["births"] and pick(c, buy, after)
    if not x or not x.get("money"):
        return None
    m, a = x["money"]["100"], next(a for a in c["alive"] if a["age_s"] >= after)
    k = m["pool_buys_back"]
    pair = lambda f: usd(m[f]) if usd(m[f]) == usd(k[f]) else "%s to %s" % (usd(m[f]), usd(k[f]))
    return "%s: of %d coins that held $100 or more when 5 minutes old, %d in 100 were dead a day later. $100 became %s at the median, %s on average (%s without the best 5%% of coins)." % (
        what, x["known"], round(100 * x["states"]["dead"]["p"]), pair("median"), pair("mean"), pair("mean_without_best_5pct"))


def answer(cohorts):
    by = {c["id"]: c for c in cohorts}
    said = [one_line(by.get(i), 300, DAY, w) for i, w in (("base", "Base, without one robot maker's pools"), ("ethereum", "Ethereum"), ("pump", "Solana's biggest launch site"))]
    p = by.get("pump")
    if p and p["births"] and said[2] is None:
        a = p["alive"][0]["alive"]
        said[2] = "Solana's biggest launch site: one minute after birth only %d in 100 of %d coins had even $100 in the pool; a day later %d in 100." % (round(100 * a["p"]), a["n"], round(100 * p["alive"][4]["alive"]["p"]))
    g = by.get("graduated")
    x = g and g["births"] and pick(g, None, HOUR)
    if x and x.get("money"):
        said.append("Solana coins that did reach a real pool (%d): $100 became %s after one hour at the median, %s on average." % (x["known"], usd(x["money"]["100"]["median"]), usd(x["money"]["100"]["mean"])))
    return " ".join(["The typical buyer loses."] + [x for x in said if x]) if any(said) else "Not known yet: too few coins read."


def build(plan):
    made, allu, hour = [], [], []
    for name in ("base", "ethereum", "ethereum2", "pump", "base_all"):
        u, lost = chain_units(name.replace("_all", ""), plan)
        allu += u
        if name.startswith("ethereum") and u:
            hour.append(("first" if name == "ethereum" else "second", chain_units(name, plan, False)[0]))
        one = robot(u) if name.startswith("base") else None
        if name == "base":
            u = [x for x in u if x["hook"] != ROBOT]
        c = cohort(name, u, plan, lost) if u else {"id": name, "name": NAMES[name], "births": 0, "odds": [], "bias": BIAS[name]}
        made.append(dict(c, one_maker=one) if one else c)
    for how in LISTS:
        s = store_units(how)
        made.append(cohort(how, s, plan) if s else {"id": how, "name": NAMES[how], "births": 0, "odds": [], "bias": BIAS[how]})
    return made, allu, hour_test(hour), why_up(hour)


def main(argv):
    with open(os.path.join(collect.HERE, "plan.json"), encoding="utf-8") as f:
        plan = json.load(f)
    made, units, hour, why = build(plan)
    if "--prices" in argv:
        get_prices(units)
    for c in made:                                  # the page reads this file on a phone: other sizes and steps stay with the main rows only
        for k, rows in c.items():
            if k not in ("odds", "blind") and isinstance(rows, list):
                for x in rows:
                    if isinstance(x, dict) and x.get("money"):
                        x["money"] = {"100": {a: b for a, b in x["money"]["100"].items() if a != "steps"}}
                        x["money"]["100"]["pool_buys_back"] = {a: b for a, b in x["money"]["100"]["pool_buys_back"].items() if a != "steps"}
    o = {"made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"), "kind": "recorded prices, simulated money", "paper_only": True, "answer": answer(made), "ethereum_hour": {"verdict": "not proven", "not_in_it": "bots that buy just ahead of you; what the maker does when a stranger buys", "rows": hour, "why_it_went_up": why}, "cohorts": made, "bitcoin": plain(units),
         "pass_mark": plan["pass_mark"], "passes": passes(made), "second_opinion": second_opinion(), "by_others": OTHERS, "not_known": NOT_KNOWN, "method": METHOD, "plan": {k: plan[k] for k in ("written", "changed_before_the_run", "how_coins_are_chosen", "states", "range")}}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "odds.json"), "w", encoding="utf-8") as f:
        json.dump(tidy(o), f, separators=(",", ":"))
    with open(os.path.join(OUT, "odds.md"), "w", encoding="utf-8") as f:
        f.write(md(o))
    print(o["answer"])
    return o


OTHERS = [
    {"who": "Solidus Labs, The 2025 Rug Pull Report", "published": "May 2025", "counted": "launch-site coins with at least five trades, made January 2024 to March 2025 (over 7 million)",
     "says": "only 97,000 still had over $1,000 in the pool (98.6% fell under it). Coins that moved to a full pool were counted apart.", "url": "https://www.soliduslabs.com/reports/solana-rug-pulls-pump-dumps-crypto-compliance"},
    {"who": "Protos, from an outside analyst's Dune query", "published": "March 2026", "counted": "launch-site traders in one month (number of wallets not given; not clear if unsold coins count)",
     "says": "50.6% lost money, 45.6% made up to $500.", "url": "https://protos.com/over-50-of-pump-fun-token-traders-lost-money-this-month-report"},
]
NOT_KNOWN = [
    "BNB chain: the free nodes only answer for the last hour or two, so 1 day and 7 day odds cannot be read back. They will come from the nightly looks at pools we saw being born.",
    "Whether a coin could really be sold, outside the Ethereum v2 and v3 coins we asked about: some contracts block or tax selling, and a price cannot show it. Where that happened, the true result is worse than here.",
    "1 day and 7 day results for the price-site list: it started tonight. `python -m memelab.odds.nightly` reports them once the looks exist.",
]
METHOD = [
    "Two separate programs (this one and m-data's) read the same 5 Solana coins at the same 10 moments: prices and pool money agree within 0.2%.",
    "The sample starts from birth records on the chain, at random past moments, before anything is known about the coin. Dead coins stay in.",
    "The value at each later moment is read from the chain's own record of that moment, not from a price site.",
    "Money: buy and sell through the shared cost model (memelab/costs.py) with the pool's fee, the price push at that pool's depth, and network fees with failed sends. The network fee and the failure rate are estimates. No sale tax is taken off.",
    "Money is a pair. Low: a dead coin pays $0 (the lab's rule). High: the pool still buys the coins back at its price, because your own dollars are in it; the big launch site and Uniswap v4 can do that. The truth lies between.",
    "We assume you get the price at the look itself. Real buyers at one minute old are behind the bots: real results are worse.",
    "Ranges are 95%: the wider of Wilson and a redraw of whole moments.",
]

if __name__ == "__main__":
    main(sys.argv[1:])
