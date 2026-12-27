"""Runs the tests once and writes research/memelab/attention.json and .md."""
from __future__ import annotations

import json
import os
import subprocess
import time

import numpy as np

from memelab import loader
from memelab.attention import study as S
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass

ROOT = os.path.dirname(os.path.dirname(S.HERE))
OUT = os.path.join(ROOT, "research", "memelab")
FAMS = [("views", "Wikipedia views jump (coin has its own page)"), ("quiet", "The same, while the price had been quiet"), ("joke", "Views jump on the page of the joke or animal"),
        ("volume", "Volume burst"), ("listing", "First day on an exchange")]
MARKS = ["enough events", "above $0 after costs", "both halves", "whole range above $0", "without its best event", "beats luck"]


def money(x):
    return "-" if x is None else ("-" if x < 0 else "+") + "$%.2f" % abs(x)


def boosts():
    p = [r for r in loader.pools() if r["how"] == "boosted"]
    looks = loader.snaps_by_pool()
    st = [loader.outcome(r["id"], 3600, looks.get(r["id"], []))["state"] for r in p]
    return dict(coins=len(p), looked_at_after_1h=sum(s != "unknown" for s in st), note="Paid adverts on DexScreener, recorded only since 26 Dec 2026: one evening is one event, so nothing is tested yet.")


def written():
    f = "memelab/attention/rules.json"
    r = subprocess.run(["git", "log", "-1", "--format=%h %cI", "--", f], cwd=ROOT, capture_output=True, text=True).stdout.split()
    same = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", f], cwd=ROOT).returncode == 0
    return dict(commit=r[0] if r else None, at=r[1] if r else None, unchanged=same)


def verdict(L, trades):
    out = [(r["lag"], k) for r in L["rows"] for k in ("ret", "size") if r[k]["out"]]
    late = [x for x in out if x[0] < 0]
    lead = [x for x in out if x[0] >= 2]
    passed = any(t["passed"] for t in trades if t["family"] == "views")
    return dict(after=bool(late), before=bool(lead and passed), trace=bool(lead and not passed), out=[dict(lag=a, of="return" if k == "ret" else "size of the move") for a, k in out])


def run(views):
    R = S.rules()
    co = S.load_coins(views)
    split = {k: S.day(v) for k, v in R["split"].items()}
    ev = S.events(co, R)
    book = S.Book(co, R["holds_days"], R["usd"])
    res, raw = {}, {}
    for fam, _ in FAMS:
        for h in R["holds_days"]:
            res[fam, h], raw[fam, h] = S.trade(ev[fam], h, fam, book, R, split[fam])
    best = S.luck(raw, book, 1000, R["range"]["seed"])
    bar = float(np.percentile(best, 95))
    trades = []
    for fam, words in FAMS:
        for h in R["holds_days"]:
            r = res[fam, h]
            m = S.marks(r, bar)
            trades.append(dict(family=fam, name=words, **r, split=R["split"][fam], marks=m, passed=all(m)))
    top = max((t for t in trades if t["n"]), key=lambda t: t["t"])
    p = S.panel(co, R["coins_own_page"])
    L = S.lead_lag(p, R, split["lead_lag"], R.get("slides", 500), R["range"]["seed"])
    L["split"] = R["split"]["lead_lag"]
    sh = S.shares(co, ev["views"], R)
    v = verdict(L, trades)
    n5 = sum(1 for t in trades if t["n"] and t["diff_range"][0] is not None and t["diff_range"][0] > 0)
    out = dict(
        answer="", made=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), kind="tested on recorded prices, paper only", verdict=v,
        written_first=written(), already_seen=R["already_seen"],
        lead_lag=L, around_a_view_jump=dict(day_from=-7, average_day_return_pct=S.path(co, ev["views"]), n=len(ev["views"])), moves_around_a_view_jump=sh, trades=trades, mark_names=MARKS,
        luck=dict(tests=R["tests_counted"], false_hits_expected_at_5pct=round(R["tests_counted"]["total"] * .05, 1), better_than_base_range_clear=n5, score_luck_reaches=round(bar, 2), best_score=top["t"],
                  best_test="%s, %d day%s" % (top["name"], top["hold"], "" if top["hold"] == 1 else "s"), luck_beats_best_pct=round(100 * float((best >= top["t"]).mean()))),
        boosts=boosts(), passed=sum(t["passed"] for t in trades),
        data=dict(prices="daily bars of %d meme coins (SafeMoon counted once), collected by m-data (Binance, Coinbase, Kraken, DefiLlama)" % (len(co) - 2), views="Wikimedia pageviews, English Wikipedia, views by people",
                  pages={**R["coins_own_page"], **R["coins_joke_page"]}, last_view_day=S.iso(max(max(x) for x in views.values() if x)), cost_round_trip=round(100 - S.costs.listed_round_trip(100, 1, 1)["back"], 2)),
        tilt=["Only %d of the %d coins have a Wikipedia page of their own, and a page gets written after a coin is already famous. These are the winners of their day: results are tilted up at the start of a coin's life, and say nothing about new or unknown coins." % (len(R["coins_own_page"]) - 1, len(co) - 2),
              "%d of the %d view jumps are Dogecoin and %d are SafeMoon: this is mostly the story of a few old coins." % (sum(e[0] == "DOGE" for e in ev["views"]), len(ev["views"]), sum(e[0].startswith("SAFEMOON") for e in ev["views"])),
              "Exchange costs are used for every coin. SafeMoon and Chill Guy trade in pools or on small venues, where costs are higher, so their results are too good. Exchange costs are a share of the trade: the same at $25 or $500.",
              "The first four weeks of every page are not tested (no normal level yet). That is often when the biggest rush happened.",
              "$HAWK, $Libra and LGBcoin have pages and crashed, but we have no daily prices for them.",
              "Views count one page title in English. Google, X, TikTok and Telegram are not measured: attention may show there first.",
              "Listing dates are the first day in our price source, not always the coin's first day anywhere."])
    a = out["added_after"] = S.added_after(co, ev["views"], R)
    out["answer"] = answer(v, a, out["passed"])
    save(out)
    return out


def answer(v, a, passed):
    b = a["clean_before"]
    clear = b["diff_range"][0] is not None and b["diff_range"][0] > 0
    if v["before"]:
        return "A jump in Wikipedia views did come before price in our tests and passed every mark; it still needs weeks on paper before anyone believes it."
    if not (v["after"] and clear):
        return "We found no order: Wikipedia views and meme coin prices move on the same day, and neither one gave a warning of the other."
    return ("With price or after it; we found no sign that it comes before: in the 3 days before a jump in Wikipedia views the coin had already made a big move %d%% of the time (%d%% on any other day), "
            "and buying after the jump %s." % (b["pct"], b["base_pct"], "gave nothing we can tell from luck" if not passed else "passed a test that needs more proof"))


def save(d):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "attention.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    with open(os.path.join(OUT, "attention.md"), "w", encoding="utf-8") as f:
        f.write(md(d))


def md(d):
    L, k = d["lead_lag"], d["luck"]
    o = ["# Does attention come before price, or after?", "", "**%s**" % d["answer"], "",
         "Tested on recorded prices, paper only. Made %s by `memelab/attention/`. Rules written first: commit `%s`, unchanged since: %s." % (d["made"], d["written_first"]["commit"], "yes" if d["written_first"]["unchanged"] else "NO"),
         d["already_seen"], "", "## What came first", "",
         "The tie between the daily change in Wikipedia views and the coin's price move, that many days before or after. 0 = no tie, 1 = lock step. Luck alone reaches %.3f somewhere in the table 1 time in 20." % L["band"],
         "", "| Price move is | Tie with up or down | older / newer half | Tie with size of move | older / newer half | Coin-days |", "|---|---|---|---|---|---|"]
    for r in L["rows"]:
        g = r["lag"]
        w = "same day (order unknown)" if g == 0 else "%d day%s %s the views" % (abs(g), "" if abs(g) == 1 else "s", "BEFORE" if g < 0 else "after")
        o.append("| %s | %s | %.3f / %.3f | %s | %.3f / %.3f | %s |" % (w, "%.3f%s" % (r["ret"]["c"], " *" if r["ret"]["out"] else ""), r["ret"]["older"], r["ret"]["newer"],
                                                                "%.3f%s" % (r["size"]["c"], " *" if r["size"]["out"] else ""), r["size"]["older"], r["size"]["newer"], format(r["n"], ",")))
    o += ["", "`*` = outside what luck reaches, same sign in both halves (cut at %s). The day after the views is over before the count is public." % L["split"], ""]
    s = d["moves_around_a_view_jump"]
    for a, w in (("before", "in the 3 days up to a view jump"), ("after", "in the 3 days after it")):
        if s[a]["n"]:
            o.append("- A move of 15%% or more %s: **%d%%** of %d jumps (%d separate weeks, 95%% range %.0f to %.0f%%). On any other day: %d%%." % (w, s[a]["pct"], s[a]["n"], s[a]["weeks"], *s[a]["range"], s[a]["base_pct"]))
    o += ["", "## Buying after it, per $100, costs in ($%.2f a round trip)" % d["data"]["cost_round_trip"], "",
          "| What happened | Hold | Events | Separate weeks | Net | 95% range | Any day | Bitcoin same days | Middle one | Ended up / any day | Older half | Newer half | Without best | Without best 5% | Marks |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in d["trades"]:
        if not t["n"]:
            o.append("| %s | %d d | 0 |" % (t["name"], t["hold"]) + " - |" * 12)
            continue
        rg = "%s to %s" % (money(t["range"][0]), money(t["range"][1]))
        o.append("| " + " | ".join([t["name"], "%d d" % t["hold"], str(t["n"]), str(t["weeks"]), money(t["net"]), rg, money(t["base"]), money(t["bitcoin"]), money(t["median"]), "%d%% / %d%%" % (t["up_pct"], t["base_up_pct"]),
                                    "%s (%d)" % (money(t["older"]["net"]), t["older"]["n"]), "%s (%d)" % (money(t["newer"]["net"]), t["newer"]["n"]), money(t["no_best"]), money(t["no_best5pct"]), "%d of 6" % sum(t["marks"])]) + " |")
    o += ["", "\"Any day\" = the same coins bought on any other day. All 6 marks are needed: %s." % ", ".join(d["mark_names"]), "", "## Luck", "",
          "- %d tests in all (%d of buying, %d of lead or lag, %d of shares). With no truth in any of them, about %.1f would still look real at the usual 1-in-20 line." % (k["tests"]["total"], k["tests"]["trade"], k["tests"]["lead_lag"], k["tests"]["shares"], k["false_hits_expected_at_5pct"]),
          "- Of the 15 buying tests, %d beat any-day buying clearly on their own (about 0.4 would by luck alone) and %d passed all marks." % (k["better_than_base_range_clear"], d["passed"]),
          "- The best one was: %s. The same tests on random weeks do at least that well %d%% of the time." % (k["best_test"], k["luck_beats_best_pct"]), "", "## What tilts this", ""]
    o += ["- " + x for x in d["tilt"]]
    o += ["", "Paid boosts: %d boosted coins recorded, %d looked at again after an hour. %s" % (d["boosts"]["coins"], d["boosts"]["looked_at_after_1h"], d["boosts"]["note"])]
    a, neg = d["added_after"], [r["lag"] for r in L["rows"] if r["lag"] < 0 and r["size"]["out"] and r["size"]["c"] < 0]
    o += ["", "## Added after the first results, to read them right", "",
          "- The 3 days up to a jump include the jump day. Without it, in the 3 days that end the day before: a move of 15%% or more %d%% of the time, %d%% on other days (gap %.0f to %.0f points). So price really was often first." % (
              a["clean_before"]["pct"], a["clean_before"]["base_pct"], *a["clean_before"]["diff_range"]),
          "- On the jump day itself the coin moved 10%% or more %d%% of the time (%d%% on other days). Daily numbers cannot say which came first inside that day." % (a["jump_day"]["pct"], a["jump_day"]["base_pct"]),
          "- After a jump, big moves (either way) stay more common: %d%%. After days of the same coin with the same size of move but no jump: %d%% (gap %.0f to %.0f points). That is %s." % (
              a["twins"]["pct"], a["twins"]["twin_pct"], *a["twins"]["diff_range"], "not clear from luck, and it says rough days, not up or down" if a["twins"]["diff_range"][0] <= 0 else "a little more than the move alone explains, and it says rough days, not up or down"),
          "- The minus signs in the size column at lag %s mean views were FALLING back in the days after a big move: the rush dies quickly." % ", ".join(str(x) for x in neg) if neg else "- No minus signs of note in the size column."]
    return "\n".join(o) + "\n"
