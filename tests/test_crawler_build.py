"""Scout, the crawler (owner 12-19, tools/hubs/crawler_build.py -> nq/hubs/crawler.json). Offline: fixtures and a fake fetcher, no
network, no data files.
  a. company facts (SEC XBRL shape) -> a condensed 10-Q: the quarter is found, the year-ago quarter matched, the income table, growth
     and margin observations right; a security tag the company stopped filing makes no net-cash claim from half the picture
  b. NQ bars + VXN -> the week, the volatility lesson and the history lessons (each with an anchor figure that is in the doc)
  c. the Fed: feed links in CDATA, statement paragraphs, the rate move, the vote, what is new against the last statement; a sentence is
     never split at an initial ("Lisa D. Cook")
  d. Treasury CSV -> the yield table, the week move in basis points, the curve
  e. memory: a lesson whose number moved is marked "was" (the page shows it adapting), an unchanged one is not; the cap holds
  f. build(): a fetcher that fails keeps every last good doc ("kept old"); 3 companies a night, the least recently read first
  g. no observation carries a $ amount, an account word or a bot name; the committed crawler.json passes the same and has id "crawler"
  h. static: a generic User-Agent (no name, no email), only free public hosts, never an account file, never the bot

  python -X utf8 -m tests.test_crawler_build        # < 1 s
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.hubs import crawler_build as C  # noqa: E402

RES = []
NOW = dt.datetime(2026, 12, 19, 20, 0, tzinfo=C.ET)


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def obs_of(doc):
    return [b for b in doc["blocks"] if b.get("t") == "o"]


def doc_text(doc):
    out = []
    for b in doc["blocks"]:
        if b.get("t") == "tab":
            out += [str(c) for c in b.get("c", [])] + [str(c) for r in b.get("r", []) for c in r]
        else:
            out.append(str(b.get("x", "")))
    return " ".join(out)


# ---------------------------------------------------------------- fixtures
def fact(val, end, start=None, form="10-Q", filed="2026-11-20"):
    f = {"val": val, "end": end, "form": form, "filed": filed, "accn": "0000-" + end}
    if start:
        f["start"] = start
    return f


def company_facts(with_old_securities=False):
    usd = lambda rows: {"units": {"USD": rows}}  # noqa: E731
    g = {
        "Revenues": usd([fact(100e9, "2026-10-25", "2026-07-27"), fact(50e9, "2025-10-26", "2025-07-28"),
                         fact(300e9, "2026-01-25", "2025-01-27", form="10-K", filed="2026-02-25")]),
        "CostOfRevenue": usd([fact(25e9, "2026-10-25", "2026-07-27"), fact(15e9, "2025-10-26", "2025-07-28")]),
        "OperatingIncomeLoss": usd([fact(60e9, "2026-10-25", "2026-07-27"), fact(25e9, "2025-10-26", "2025-07-28")]),
        "NetIncomeLoss": usd([fact(50e9, "2026-10-25", "2026-07-27"), fact(20e9, "2025-10-26", "2025-07-28"),
                              fact(120e9, "2026-10-25", "2026-01-26")]),
        "CashAndCashEquivalentsAtCarryingValue": usd([fact(30e9, "2026-10-25"), fact(10e9, "2026-01-25", form="10-K")]),
        "LongTermDebtNoncurrent": usd([fact(8e9, "2026-10-25"), fact(8e9, "2026-01-25", form="10-K")]),
        "Assets": usd([fact(400e9, "2026-10-25"), fact(200e9, "2026-01-25", form="10-K")]),
        "NetCashProvidedByUsedInOperatingActivities": usd([fact(110e9, "2026-10-25", "2026-01-26")]),
        "PaymentsForRepurchaseOfCommonStock": usd([fact(60e9, "2026-10-25", "2026-01-26")]),
        "EarningsPerShareDiluted": {"units": {"USD/shares": [fact(2.0, "2026-10-25", "2026-07-27"), fact(0.8, "2025-10-26", "2025-07-28")]}},
    }
    if with_old_securities:
        g["MarketableSecuritiesCurrent"] = usd([fact(20e9, "2025-01-26", form="10-K")])
    return {"entityName": "Test Chips Corp", "facts": {"us-gaap": g}}


def bars(n=320, start=dt.date(2025, 9, 1)):
    out, d, px, i = [], start, 20000.0, 0
    while len(out) < n:
        if d.weekday() < 5:
            i += 1
            move = (2.4 if i % 23 == 0 else -2.3 if i % 29 == 0 else 0.4 if i % 2 else -0.3)
            o, c = px, px * (1 + move / 100)
            rng = px * (0.012 + 0.010 * (i % 7 == 0) + 0.002 * (i % 5))
            out.append({"d": d.isoformat(), "o": o, "h": max(o, c) + rng / 2, "l": min(o, c) - rng / 2, "c": c, "uc": c})
            px = c
        d += dt.timedelta(days=1)
    return out


def vxn_for(bs):
    return {b["d"]: 15.0 + (i % 17) for i, b in enumerate(bs)}


FEED = """<rss><channel>
<item><title>Federal Reserve issues FOMC statement</title><link><![CDATA[https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm]]></link></item>
<item><title>Minutes of the Federal Open Market Committee</title><link>https://www.federalreserve.gov/x.htm</link></item>
<item><title>Federal Reserve issues FOMC statement</title><link>https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm</link></item>
</channel></rss>"""


def statement(new_line, rate="4 to 4-1/4", verb="raise", vote="12-0"):
    return f"""<html><body><div id="article"><p>Recent indicators suggest that economic activity has been expanding at a solid pace.</p>
<p>{new_line}</p>
<p>In support of its goals, the Committee decided to {verb} the target range for the federal funds rate by 1/4 percentage point to {rate}
percent. The decision was taken by a {vote} vote.</p>
<p>Voting for the monetary policy action were Jerome H. Powell, Chair; John C. Williams, Vice Chair; Lisa D. Cook; and Christopher J. Waller.</p>
<p>For media inquiries, please email the press office.</p><p>Not part of the statement.</p></div></body></html>"""


def treasury_csv(year, days):
    lines = ["Date,1 Mo,3 Mo,2 Yr,5 Yr,10 Yr,30 Yr"]
    for i, d in enumerate(days):
        y10 = 4.50 + i * 0.02
        lines.append(f"{d.month:02d}/{d.day:02d}/{d.year},4.1,4.2,{y10 - 0.4:.2f},{y10 - 0.2:.2f},{y10:.2f},{y10 + 0.2:.2f}")
    return "\n".join(lines)


def ust_days():
    out, d = [], dt.date(2026, 11, 2)
    while len(out) < 30:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def fake_fetcher(fail=()):
    pages = {"press_monetary.xml": FEED,
             "monetary20261209a": statement("Inflation has moved up and remains somewhat elevated, the Committee judges."),
             "monetary20261028a": statement("The Committee sees the risks to its goals as roughly in balance today.", rate="3-3/4 to 4",
                                            verb="maintain"),
             "daily-treasury-rates": treasury_csv(2026, ust_days()),
             "companyfacts": json.dumps(company_facts())}
    calls = []

    def f(url, timeout=45):
        calls.append(url)
        for k, v in pages.items():
            if k in url:
                if any(x in url for x in fail):
                    raise OSError("network down")
                return v.encode("utf-8")
        raise OSError("unexpected url " + url)
    f.calls = calls
    return f


def main():
    # a. company facts -> condensed 10-Q
    d = C.company_doc("NVDA", company_facts(), "2026-12-19")
    tabs = [b for b in d["blocks"] if b.get("t") == "tab"]
    inc = tabs[0]
    check("a. the latest quarter and the year-ago quarter are the table's two columns",
          inc["c"] == ["Three months ended", "Oct 25, 2026", "Oct 26, 2025"], inc["c"])
    check("a. revenue, cost, gross profit (revenue - cost) in millions",
          inc["r"][0] == ["Revenue", "100,000", "50,000"] and inc["r"][1] == ["Cost of revenue", "25,000", "15,000"]
          and inc["r"][2] == ["Gross profit", "75,000", "35,000"], inc["r"][:3])
    o = {b["id"].split("-")[-1]: b for b in obs_of(d)}
    check("a. revenue growth observation (+100% y/y) anchored on the revenue figure",
          o["rev"]["l"] == "+100% y/y" and o["rev"]["a"] == "100,000" and "up 100% on the year" in o["rev"]["x"], o.get("rev"))
    check("a. gross margin 75.0% vs 70.0% and operating margin 60% vs 50%",
          "75.0%" in o["gm"]["x"] and "up 5.0 points" in o["gm"]["x"] and o["om"]["x"] == "Operating margin 60%, against 50% a year ago.",
          (o["gm"]["x"], o["om"]["x"]))
    check("a. net cash 22.0 bn (30 cash - 8 debt) and buybacks 0.5x net income so far this fiscal year",
          o["net"]["x"].startswith("Net cash 22.0 bn") and "0.5x its net income" in o["buy"]["x"] and "so far this fiscal year" in o["buy"]["x"],
          (o["net"]["x"], o["buy"]["x"]))
    check("a. EPS observation +150%", o["eps"]["l"] == "EPS +150%", o.get("eps"))
    check("a. doc header: kind business, 10-Q, quarterly period, the filing date", d["kind"] == "business" and d["short"] == "NVDA 10-Q"
          and "quarterly period ended October 25, 2026" in d["sub"] and d["id"] == "sec-nvda", d["sub"])
    d2 = C.company_doc("NVDA", company_facts(with_old_securities=True), "2026-12-19")
    check("a. securities tagged before but not now: no net-cash claim, the note says cash only",
          not any(b["id"].endswith("-net") for b in obs_of(d2)) and "Cash and cash equivalents were" in doc_text(d2),
          [b["id"] for b in obs_of(d2)])
    flat = company_facts()
    flat["facts"]["us-gaap"]["Revenues"]["units"]["USD"][1]["val"] = 99.8e9
    d3 = C.company_doc("NVDA", flat, "2026-12-19")
    check("a. under 0.5% growth reads flat, never -0%", any(b["l"] == "flat y/y" for b in obs_of(d3)) and "-0%" not in doc_text(d3))

    # b. NQ + VXN
    bs = bars()
    nq = C.nq_doc(bs, vxn_for(bs))
    ids = [b["id"] for b in obs_of(nq)]
    check("b. the NQ doc: week, volatility, bounce, follow, cluster and weekday lessons",
          {"nq-vxn-range", "nq-after-down2", "nq-after-up2", "nq-cluster", "nq-weekday"} <= set(ids)
          and any(i.startswith("nq-week-") for i in ids), ids)
    tab = [b for b in nq["blocks"] if b.get("t") == "tab"][0]
    check("b. the last ten sessions table", len(tab["r"]) == 10 and tab["c"][0] == "Session", tab["c"])
    txt = doc_text(nq)
    check("b. every observation's anchor figure is printed in the doc (the page boxes it)",
          all(not b["a"] or b["a"] in txt for b in obs_of(nq)), [(b["id"], b["a"]) for b in obs_of(nq) if b["a"] and b["a"] not in txt])
    try:
        C.nq_doc(bs[:50], {})
        short_ok = False
    except ValueError:
        short_ok = True
    check("b. too few bars -> an error the build turns into 'kept old'", short_ok)

    # c. the Fed
    items = C.fomc_items(FEED)
    check("c. the feed: FOMC statements only, CDATA links unwrapped, newest first",
          [i[0] for i in items] == ["2026-12-09", "2026-10-28"] and items[0][1].startswith("https://www.federalreserve.gov/"), items)
    paras = C.fomc_paras(statement("Inflation has moved up and remains somewhat elevated, the Committee judges."))
    check("c. statement paragraphs stop at 'For media inquiries'", len(paras) == 4 and not any("media" in p for p in paras), paras)
    prev = C.fomc_paras(statement("The Committee sees the risks to its goals as roughly in balance today.", rate="3-3/4 to 4", verb="maintain"))
    f = C.fomc_doc("2026-12-09", paras, "2026-10-28", prev)
    fo = obs_of(f)
    rng = next((b for b in fo if b["id"].endswith("-range")), None)
    check("c. the move: raised by 1/4 point to 4 to 4-1/4 percent",
          rng and rng["x"].startswith("The Fed raised rates by 1/4 point: the funds target is now 4 to 4-1/4 percent"), rng)
    vote = next((b for b in fo if b["id"].endswith("-vote")), None)
    check("c. the vote 12-0, nobody against", vote and vote["x"] == "The vote was 12 to 0, nobody against.", vote)
    new = [b for b in fo if "-new" in b["id"]]
    check("c. what is new against the last statement (and only that)",
          len(new) == 1 and "Inflation has moved up" in new[0]["x"], [b["x"] for b in new])
    wds = [b for b in f["blocks"] if b.get("t") == "p" and b.get("dw")]
    check("c. word diff: the changed paragraph marks its new words and the removed ones (the Jumper's job)",
          any(b["dw"]["a"] and b["dw"]["r"] for b in wds), [b.get("dw") for b in wds])
    w = C.word_diff("The Committee decided to raise the rate today", ["The Committee decided to hold the rate today"])
    check("c. word diff: 'hold' -> 'raise' = word 4 added, 'hold' removed before it",
          w == {"a": [4], "r": [[4, "hold"]]}, w)
    check("c. word diff: same paragraph -> nothing; unrelated -> all new",
          C.word_diff("Same words here", ["Same words here"]) is None
          and C.word_diff("Totally new text", ["Nothing alike whatsoever in this one at all"]) == {"a": [0, 1, 2], "r": []})
    check("c. word diff: every added index is a real word", all(0 <= i < len(b["x"].split()) for b in wds for i in b["dw"]["a"])
          and all(0 <= r[0] <= len(b["x"].split()) for b in wds for r in b["dw"]["r"]))
    sents = C._sentences(["Voting for the action were Lisa D. Cook and others. The Committee judges that the U.S. economy grew at a solid pace."])
    check("c. sentences never split at an initial or 'U.S.'; voting lists skipped",
          sents == ["The Committee judges that the U.S. economy grew at a solid pace."], sents)

    # d. Treasury
    rows = C.read_ust([treasury_csv(2026, ust_days())])
    u = C.ust_doc(rows, bs)
    y10 = [b for b in obs_of(u) if b["id"].startswith("ust-10y-")][0]
    check("d. 10-year week move: +10 bp (5 sessions x 2 bp)", y10["l"] == "+10 bp" and "up 10 basis points" in y10["x"], y10)
    curve = [b for b in obs_of(u) if b["id"].startswith("ust-curve-")][0]
    check("d. the curve: 10y - 2y = +0.40, normal", curve["l"] == "+0.40 curve" and "normal" in curve["x"], curve)
    check("d. the yield table: the last 6 days, 5 maturities", [b for b in u["blocks"] if b.get("t") == "tab"][0]["c"] ==
          ["Date", "3 Mo", "2 Yr", "5 Yr", "10 Yr", "30 Yr"] and len([b for b in u["blocks"] if b.get("t") == "tab"][0]["r"]) == 6)

    # e. memory
    docs1 = [{"id": "x", "hash": "h1", "kind": "trading", "short": "NQ WEEK", "blocks": [{"t": "o", "id": "l1", "x": "bounce 53%", "v": "53"},
                                                                          {"t": "o", "id": "l2", "x": "cluster 63%", "v": "63"}]}]
    mem1, ex1 = C.merge(None, docs1, "2026-12-18")
    old = {"memory": mem1, **ex1}
    docs2 = [{"id": "x", "hash": "h2", "kind": "trading", "short": "NQ WEEK", "blocks": [{"t": "o", "id": "l1", "x": "bounce 55%", "v": "55"},
                                                                          {"t": "o", "id": "l2", "x": "cluster 63%", "v": "63"}]}]
    mem2, ex2 = C.merge(old, docs2, "2026-12-19")
    m = {x["id"]: x for x in mem2}
    check("e. a lesson whose number moved is marked 'was' with the old words; the doc block carries it too",
          m["l1"].get("was") == "bounce 53%" and m["l1"]["t"] == "bounce 55%" and docs2[0]["blocks"][0].get("was") == "bounce 53%", m["l1"])
    check("e. an unchanged lesson is not marked; it keeps its first day", not m["l2"].get("was") and m["l2"]["first"] == "2026-12-18", m["l2"])
    check("e. learned: 2 things, 2 nights, 1 adapted today", ex2["learned"]["obs"] == 2 and ex2["learned"]["nights"] == 2
          and ex2["learned"]["updated"] == 1 and ex2["learned"]["since"] == "2026-12-18", ex2["learned"])
    big = {"memory": [{"id": f"m{i}", "first": "2026-01-01", "d": "2026-01-01", "t": "x", "v": "1"} for i in range(C.MEMORY_CAP + 50)]}
    mem3, _ = C.merge(big, docs2, "2026-12-19")
    check("e. memory is capped (newest kept)", len(mem3) == C.MEMORY_CAP and {"l1", "l2"} <= {x["id"] for x in mem3}, len(mem3))

    # f. build()
    fx = fake_fetcher()
    out = C.build(None, now=NOW, fetcher=fx, bars=bs, vxn=vxn_for(bs))
    check("f. a full build: NQ, the Fed, Treasury and 3 companies, every source ok",
          [x["id"] for x in out["docs"]][:3] == ["nq-week", "fomc", "ust"] and sum(1 for x in out["docs"] if x["id"].startswith("sec-")) == 3
          and all(v == "ok" for v in out["sources"].values()) and out["id"] == "crawler", out["sources"])
    sec_urls = [u for u in fx.calls if "companyfacts" in u]
    check("f. 3 companies a night (in turn), each from data.sec.gov", len(sec_urls) == C.PER_NIGHT
          and all(u.startswith("https://data.sec.gov/api/xbrl/companyfacts/CIK") for u in sec_urls), sec_urls)
    fx2 = fake_fetcher()
    out2 = C.build(out, now=NOW + dt.timedelta(days=1), fetcher=fx2, bars=bs, vxn=vxn_for(bs))
    first3 = {u.split("CIK")[1][:10] for u in sec_urls}
    next3 = {u.split("CIK")[1][:10] for u in fx2.calls if "companyfacts" in u}
    check("f. the next night reads the 3 companies not read yet (least recently read first)", first3.isdisjoint(next3) and len(next3) == 3,
          (first3, next3))
    bad = C.build(out2, now=NOW + dt.timedelta(days=2), fetcher=fake_fetcher(fail=("federalreserve", "treasury", "sec.gov")), bars=bs,
                  vxn=vxn_for(bs))
    check("f. every fetch failing: each source says 'kept old' and its last good doc stays",
          all(v.startswith("kept old") for k, v in bad["sources"].items() if k != "nq") and len(bad["docs"]) == len(out2["docs"])
          and {x["id"] for x in bad["docs"]} == {x["id"] for x in out2["docs"]}, bad["sources"])
    off = C.build(out2, offline=True, now=NOW + dt.timedelta(days=2), fetcher=fake_fetcher(fail=("http",)), bars=bs, vxn=vxn_for(bs))
    check("f. --offline: no fetch at all, the NQ doc rebuilt, every fetched doc kept", set(off["sources"]) == {"nq"}
          and len(off["docs"]) == len(out2["docs"]), off["sources"])

    # g. words the site never shows
    every = [b for x in out2["docs"] for b in obs_of(x)] + [b for b in obs_of(d) + obs_of(nq) + fo + obs_of(u)]
    leak = [b["x"] for b in every if C.BANNED.search(b["x"]) or C.BANNED.search(b.get("l", ""))]
    check("g. no observation has a $ amount, an account word or a bot name", not leak and len(every) > 20, leak[:3])
    check("g. an observation with a banned word is simply not made", C.obs("z", "a profit of 5", "x") is None
          and C.obs("z", "costs $5 a day", "x") is None and C.obs("z", "fine words", "ok") is not None)
    path = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "crawler.json")
    if os.path.exists(path):
        j = json.load(open(path, encoding="utf-8"))
        jo = [b for x in j.get("docs", []) for b in x.get("blocks", []) if b.get("t") == "o"]
        jm = j.get("memory", [])
        check("g. committed crawler.json: id crawler, docs and memory, no banned words in what the page shows outside the canvas",
              j.get("id") == "crawler" and len(j.get("docs", [])) >= 3 and jo and len(jm) <= C.MEMORY_CAP
              and not [b for b in jo if C.BANNED.search(b["x"]) or C.BANNED.search(b.get("l", ""))]
              and not [m for m in jm if C.BANNED.search(m.get("t", "")) or C.BANNED.search(m.get("was", "") or "")],
              (j.get("id"), len(j.get("docs", [])), len(jm)))
    else:
        check("g. committed crawler.json exists", False, path)

    # h. static
    src = open(os.path.join(ROOT, "tools", "hubs", "crawler_build.py"), encoding="utf-8").read()
    code = re.sub(r'"""[\s\S]*?"""', "", src)
    check("h. a generic User-Agent: no name, no email", "@" not in C.UA and re.fullmatch(r"[\w./() ,-]+", C.UA), C.UA)
    hosts = set(re.findall(r"https://([\w.-]+)/", code))
    check("h. only free public hosts (SEC, the Fed, Treasury)",
          hosts <= {"data.sec.gov", "www.federalreserve.gov", "home.treasury.gov"} and hosts, hosts)
    check("h. never an account file, never the bot", not re.search(r"trading/trades|money/|goals\.json|truth\.json|accounts\.json|board\.json|"
                                                                    r"live_model|control/|import engine|from engine|ninjatrader", code))
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
