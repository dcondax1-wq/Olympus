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
  i. the four spiders (day-1219-scoutdata): hunter (BLS jobs + CPI), diver (8-K item 2.02 + EX-99.1), sentinel (Fed speeches + minutes),
     courier (Treasury auctions): each parser on a fixture, each doc carries its `spider`, a failed source keeps its old doc
  j. the release schedule (next 14 days, ET, sorted, deduped) and k. the big catches (each threshold on and just under it, aged out)
  l. the Before-the-bell card (overnight points from 15m bars, today's releases, the like-days range; under 8 days says not enough)
  m. wake: only what is due now is fetched; n. the phone ping (private topic only, never returned)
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

FEED = FEED.replace("<item><title>Minutes of the Federal Open Market Committee</title><link>https://www.federalreserve.gov/x.htm</link></item>",
                    "<item><title>Minutes of the Federal Open Market Committee, October 27-28, 2026</title><link><![CDATA[https://www.federalreserve.gov/"
                    "newsevents/pressreleases/monetary20261118a.htm]]></link><pubDate><![CDATA[Wed, 18 Nov 2026 19:00:00 GMT]]></pubDate></item>"
                    "<item><title>Minutes of the Board&#39;s discount rate meetings on October 19</title><link>https://www.federalreserve.gov/"
                    "newsevents/pressreleases/monetary20261124a.htm</link><pubDate>Tue, 24 Nov 2026 19:00:00 GMT</pubDate></item>")
MINUTES = """<html><body><div id="article"><p>Developments in Financial Markets and Open Market Operations.</p>
<p>Many participants noted that inflation had remained elevated and that further progress was needed before easing policy.</p>
<p>Some participants said the labor market had cooled a little more than expected this autumn.</p>
<p>Most participants judged that a gradual path for the policy rate was appropriate.</p></div></body></html>"""
SPEECHES = """<rss><channel><item><title>Bowman, Opening Remarks</title><link><![CDATA[https://www.federalreserve.gov/newsevents/speech/bowman20261218a.htm]]></link>
<description><![CDATA[Speech At the Policy Roundtable, Little Rock, Arkansas ]]></description><pubDate><![CDATA[Fri, 18 Dec 2026 16:00:00 GMT]]></pubDate></item>
<item><title>Waller, The Outlook for Jobs</title><link>https://www.federalreserve.gov/newsevents/speech/waller20261210a.htm</link><description>Speech At a dinner</description><pubDate>Thu, 10 Dec 2026 23:30:00 GMT</pubDate></item>
<item><title>Cook, Inflation and Expectations</title><link>https://www.federalreserve.gov/newsevents/speech/cook20261214a.htm</link><description>Speech At a forum</description><pubDate>Mon, 14 Dec 2026 15:00:00 GMT</pubDate></item>
<item><title>Barr, Older Remarks</title><link>https://www.federalreserve.gov/newsevents/speech/barr20261101a.htm</link><description>Speech</description><pubDate>Sun, 1 Nov 2026 15:00:00 GMT</pubDate></item></channel></rss>"""


def bls_js(vals):
    data = [{"year": str(y), "period": f"M{m:02d}", "periodName": "x", "value": str(v)} for (y, m), v in sorted(vals.items(), reverse=True)]
    data.append({"year": "2026", "period": "M13", "periodName": "Annual", "value": "1"})
    return json.dumps({"status": "REQUEST_SUCCEEDED", "Results": {"series": [{"seriesID": "X", "data": data}]}})


def months(a=(2025, 1), b=(2026, 11)):
    out, (y, m) = [], a
    while (y, m) <= b:
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def idx_vals(last=3.1, prev=2.8, other=2.5):
    return {(y, m): round(100 * (1 + (last if (y, m) == (2026, 11) else prev if (y, m) == (2026, 10) else other) / 100) if y == 2026 else 100.0, 3)
            for y, m in months()}


def pay_vals(chg=64, prior=200):
    v = {ym: 157000 + 100 * i for i, ym in enumerate(months((2025, 1), (2026, 8)))}
    v[(2026, 9)] = 159000
    v[(2026, 10)] = 159000 + prior
    v[(2026, 11)] = 159000 + prior + chg
    return v


def unemp_vals():
    return {ym: (4.1 if ym == (2026, 11) else 4.0) for ym in months()}


SUBS = {"filings": {"recent": {"form": ["8-K", "8-K", "10-Q"], "items": ["5.02", "2.02,9.01", ""], "filingDate": ["2026-12-16", "2026-12-15", "2026-11-20"],
                               "accessionNumber": ["0001-26-1", "0001045810-26-000088", "0001-26-3"], "primaryDocument": ["a.htm", "nv.htm", "q.htm"]}}}
INDEX = {"directory": {"item": [{"name": "nv.htm"}, {"name": "nvda-20261215xex991.htm"}]}}
RELEASE = ("<html><body><p>NVIDIA Announces Financial Results.</p><p>Revenue for the third quarter was a record $57.0 billion, up 22% from the "
           "previous quarter and up 62% from a year ago. Net income was $31.9 billion.</p></body></html>")


def auc_json(rows):
    return json.dumps({"data": [{"auction_date": d, "security_term": "10-Year", "high_yield": hy, "bid_to_cover_ratio": b} for d, hy, b in rows]})


UPCOMING = json.dumps({"data": [{"auction_date": "2026-12-22", "security_term": "2-Year", "security_type": "Note"},
                                {"auction_date": "2026-12-23", "security_term": "10-Year", "security_type": "Note"},
                                {"auction_date": "2026-12-23", "security_term": "13-Week", "security_type": "Bill"},
                                {"auction_date": "2027-02-10", "security_term": "30-Year", "security_type": "Bond"}]})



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


COT_CSV = ('"report_date_as_yyyy_mm_dd","open_interest_all","lev_money_positions_long","lev_money_positions_short",'
           '"asset_mgr_positions_long","asset_mgr_positions_short"\n'
           '"2026-12-08T00:00:00.000","293296","49340","50170","114430","32786"\n'
           '"2026-12-15T00:00:00.000","327560","57598","51032","107690","35892"\n')
EFTS_JS = {"hits": {"total": {"value": 2}, "hits": [
    {"_source": {"adsh": "a1", "file_date": "2026-12-10", "display_names": ["Doe Jane  (CIK 0000000011)", "NVIDIA CORP  (NVDA)  (CIK 0001045810)"]}},
    {"_source": {"adsh": "a2", "file_date": "2026-12-12", "display_names": ["Roe Rick  (CIK 0000000012)", "NVIDIA CORP  (NVDA)  (CIK 0001045810)"]}}]}}
CBOE_JS = {"ratios": [{"name": "TOTAL PUT/CALL RATIO", "value": "0.80"}, {"name": "EQUITY PUT/CALL RATIO", "value": "0.60"},
                      {"name": "INDEX PUT/CALL RATIO", "value": "1.10"}]}


def fake_fetcher(fail=()):
    pages = {"press_monetary.xml": FEED,
             "monetary20261209a": statement("Inflation has moved up and remains somewhat elevated, the Committee judges."),
             "monetary20261028a": statement("The Committee sees the risks to its goals as roughly in balance today.", rate="3-3/4 to 4",
                                            verb="maintain"),
             "daily-treasury-rates": treasury_csv(2026, ust_days()),
             "monetary20261118a": MINUTES, "speeches.xml": SPEECHES,
             "CUUR0000SA0L1E": bls_js(idx_vals(2.9, 2.8)), "CUUR0000SA0": bls_js(idx_vals()), "CES0000000001": bls_js(pay_vals()),
             "LNS14000000": bls_js(unemp_vals()), "submissions/CIK": json.dumps(SUBS), "index.json": json.dumps(INDEX),
             "xex991.htm": RELEASE, "security_term:eq:2-Year": auc_json([("2026-12-15", "4.100", "2.60"), ("2026-11-17", "4.000", "2.70")]),
             "security_term:eq:10-Year": auc_json([("2026-12-10", "4.300", "2.50"), ("2026-11-12", "null", "2.60"), ("2026-11-10", "4.250", "2.40")]),
             "security_term:eq:30-Year": auc_json([("2026-12-11", "4.800", "2.30")]), "upcoming_auctions": UPCOMING,
             "companyfacts": json.dumps(company_facts()),
             # night-1221: the four new spiders (tools/hubs/spiders_more.py), FRED left out (the build then says VIX term only)
             "gpe5-46if": COT_CSV, "efts.sec.gov": json.dumps(EFTS_JS), "daily_options": json.dumps(CBOE_JS)}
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
          and all(v.startswith("ok") for v in out["sources"].values()) and out["id"] == "crawler", out["sources"])
    sec_urls = [u for u in fx.calls if "companyfacts" in u]
    check("f. 3 companies a night (in turn), each from data.sec.gov", len(sec_urls) == C.PER_NIGHT
          and all(u.startswith("https://data.sec.gov/api/xbrl/companyfacts/CIK") for u in sec_urls), sec_urls)
    fx2 = fake_fetcher()
    out2 = C.build(out, now=NOW + dt.timedelta(days=1), fetcher=fx2, bars=bs, vxn=vxn_for(bs))
    first3 = {u.split("CIK")[1][:10] for u in sec_urls}
    next3 = {u.split("CIK")[1][:10] for u in fx2.calls if "companyfacts" in u}
    check("f. the next night reads the 3 companies not read yet (least recently read first)", first3.isdisjoint(next3) and len(next3) == 3,
          (first3, next3))
    bad = C.build(out2, now=NOW + dt.timedelta(days=2), fetcher=fake_fetcher(fail=("federalreserve", "treasury", "sec.gov", "bls", "cftc", "cboe")), bars=bs,
                  vxn=vxn_for(bs))
    check("f. every fetch failing: each source says 'kept old' and its last good doc stays",
          all(v.startswith("kept old") for k, v in bad["sources"].items() if k not in ("nq", "spinner")) and len(bad["docs"]) == len(out2["docs"])
          and {x["id"] for x in bad["docs"]} == {x["id"] for x in out2["docs"]}, bad["sources"])
    off = C.build(out2, offline=True, now=NOW + dt.timedelta(days=2), fetcher=fake_fetcher(fail=("http",)), bars=bs, vxn=vxn_for(bs))
    check("f. --offline: no fetch at all, the NQ doc rebuilt, every fetched doc kept", set(off["sources"]) <= {"nq"} | set(C.NEW_SPIDERS)
          and "nq" in off["sources"]
          and len(off["docs"]) == len(out2["docs"]), off["sources"])

    # i. the four spiders
    sp = {x["id"]: x for x in out["docs"] if x.get("spider")}
    check("i. a full build makes the four spider documents, each with its `spider` and an observation list",
          {k: v["spider"] for k, v in sp.items()} == {"bls": "hunter", "earnings-8k": "diver", "fed-speak": "sentinel", "auctions": "courier",
                                                      "cot": "tracker", "insiders": "mole", "gauge": "spinner", "putcall": "watcher"}
          and all(obs_of(v) for v in sp.values()) and all(out["sources"][k] == "ok" for k in ("hunter", "diver", "sentinel", "courier")), out["sources"])
    hf = out["facts"]["hunter"]
    check("i. hunter: CPI 3.1% y/y vs 2.8%, core 2.9% vs 2.8%, payrolls +64k vs +200k, unemployment 4.1% vs 4.0%; the annual M13 row is ignored",
          (hf["cpi"]["yoy"], hf["cpi"]["prior"], hf["core"]["yoy"], hf["pay"]["chg"], hf["pay"]["prior"], hf["unemp"]["v"], hf["unemp"]["prior"])
          == (3.1, 2.8, 2.9, 64, 200, 4.1, 4.0) and hf["cpi"]["ym"] == "2026-11", hf)
    htxt = doc_text(sp["bls"])
    check("i. hunter: every anchor is in the table and no $ / banned word is in the text",
          all(not b["a"] or b["a"] in htxt for b in obs_of(sp["bls"])) and "$" not in htxt and not [b for b in obs_of(sp["bls"]) if C.BANNED.search(b["x"])],
          [(b["id"], b["a"]) for b in obs_of(sp["bls"])])
    try:
        C.bls_rows({"status": "REQUEST_NOT_PROCESSED", "message": ["daily threshold reached"], "Results": {}})
        bls_bad = False
    except ValueError as e:
        bls_bad = "threshold" in str(e)
    check("i. hunter: a refused BLS answer raises (the builder then keeps the old doc)", bls_bad)
    er = out["facts"]["earn"]["NVDA"]
    check("i. diver: the newest 8-K with item 2.02 (not the 5.02 one), revenue 57.0 bn and growth +62% (the year-ago figure, not the +22% quarter one)",
          er["accn"] == "0001045810-26-000088" and er["filed"] == "2026-12-15" and er["rev_bn"] == 57.0 and er["growth"] == 62.0, er)
    check("i. diver: parse_release reads 'down', millions, and says {} when no revenue sentence",
          C.parse_release("Total revenues were $812 million, down 5% compared to a year ago. Costs fell.") == {"rev_bn": 0.812, "growth": -5.0}
          and C.parse_release("The company announced a dividend of $0.25 per share.") == {} and C.earnings_filing({"filings": {"recent": {"form": ["10-K"]}}}) is None)
    fx_nr = fake_fetcher(fail=("Archives",))
    o_nr = C.build(None, now=NOW, fetcher=fx_nr, bars=bs, vxn=vxn_for(bs), only={"diver"})
    dv = next(x for x in o_nr["docs"] if x["id"] == "earnings-8k")
    check("i. diver: a release that cannot be read gives the filing facts alone (date, no revenue), still a document",
          o_nr["facts"]["earn"]["NVDA"]["rev_bn"] is None and "filed its earnings release on Dec 15, 2026" in doc_text(dv) and "$" not in doc_text(dv)
          and o_nr["sources"] == {"diver": "ok"}, o_nr["sources"])
    fd = next(x for x in out["docs"] if x["id"] == "fed-speak")
    sps = C.speech_items(SPEECHES)
    check("i. sentinel: the latest 3 speeches newest first (who, title, ET date), the 4th dropped",
          [(x["who"], x["date"]) for x in sps] == [("Bowman", "2026-12-18"), ("Cook", "2026-12-14"), ("Waller", "2026-12-10")]
          and sps[1]["title"] == "Inflation and Expectations", sps)
    mins = C.minutes_items(FEED)
    check("i. sentinel: the FOMC minutes (not the discount-rate minutes): date, meeting, key phrases from the participants' sentences",
          len(mins) == 1 and mins[0]["date"] == "2026-11-18" and mins[0]["meeting"] == "October 27-28, 2026"
          and len(C.minutes_phrases(C.fomc_paras(MINUTES))) == 3 and "Many participants" in doc_text(fd) and "November 18, 2026" in doc_text(fd), mins)
    au = next(x for x in out["docs"] if x["id"] == "auctions")
    rows = [b for b in au["blocks"] if b.get("t") == "tab"][0]["r"]
    check("i. courier: the finished auctions only (a 'null' yield is skipped); 2y 4.100% b/c 2.60 +10 bp, 10y 4.300% +5 bp vs the 4.250% one",
          rows[0][:5] == ["2-year", "Dec 15, 2026", "4.100%", "2.60", "+10 bp"] and rows[1][2:5] == ["4.300%", "2.50", "+5 bp"] and rows[2][4] == "\u2014", rows)
    check("i. courier: observations carry the yield and bid-to-cover, never a $",
          all(not b["a"] or b["a"] in doc_text(au) for b in obs_of(au)) and "$" not in doc_text(au), [b["x"] for b in obs_of(au)])
    old_keep = C.build(out, now=NOW, fetcher=fake_fetcher(fail=("fiscaldata", "bls", "speeches", "sec.gov")), bars=bs, vxn=vxn_for(bs), only={"hunter", "courier", "sentinel", "diver"})
    check("i. failed spiders keep their old doc (never raise) and the old facts",
          all(old_keep["sources"][k].startswith("kept old") for k in ("hunter", "courier", "sentinel", "diver"))
          and {x["id"] for x in old_keep["docs"]} == {x["id"] for x in out["docs"]} and old_keep["facts"]["hunter"] == out["facts"]["hunter"], old_keep["sources"])

    # j. the schedule
    EV = [{"date": "2026-12-18", "time_et": "08:30", "event": "CPI (consumer inflation)", "impact": "high"},
          {"date": "2026-12-22", "time_et": "08:30", "event": "Non-Farm Payrolls (jobs report)", "impact": "high"},
          {"date": "2026-12-23", "time_et": "14:00", "event": "FOMC rate decision", "impact": "high"},
          {"date": "2026-12-23", "time_et": "10:00", "event": "Housing Starts", "impact": "medium"},
          {"date": "2026-12-24", "time_et": "08:30", "event": "Unemployment Claims", "impact": "high"},
          {"date": "2027-01-08", "time_et": "08:30", "event": "Non-Farm Payrolls (jobs report)", "impact": "high"}]
    NW = [{"date": "2026-12-22", "time": "08:30", "title": "Non-Farm Payrolls (jobs report)", "impact": "high"},
          {"date": "2026-12-28", "time": "10:00", "title": "CPI (consumer inflation)", "impact": "high"}]
    sch = C.build_schedule(NOW, 14, EV, NW, [("NVDA", "2026-12-30"), ("AAPL", "2027-02-01")], [("2026-12-23", "10-Year", "Note")])
    ts = [x["t"] for x in sch]
    check("j. schedule: ET ISO times, sorted, the past and day 15+ left out, each item has t / what / spider",
          ts == sorted(ts) and all(set(x) >= {"t", "what", "spider"} for x in sch) and not any(x["t"].startswith("2026-12-18") for x in sch)
          and not any(x["t"].startswith("2027-01") for x in sch) and sch[0]["t"] == "2026-12-22T08:30:00-05:00", sch)
    check("j. schedule: jobs report once (the news_week copy is not doubled), FOMC 14:00 ET -> sentinel, a medium non-listed event left out, a high one kept",
          [x["what"] for x in sch].count("Jobs report (payrolls)") == 1
          and any(x["what"] == "FOMC rate decision" and x["t"] == "2026-12-23T14:00:00-05:00" and x["spider"] == "sentinel" for x in sch)
          and not any("Housing" in x["what"] for x in sch) and any(x["what"] == "Unemployment Claims" for x in sch), [x["what"] for x in sch])
    check("j. schedule: the auction at 13:00 ET (courier), NVDA's expected earnings 16:20 ET (diver), Feb earnings outside the window, news_week CPI on Dec 28",
          any(x == {"t": "2026-12-23T13:00:00-05:00", "what": "10-year note auction", "spider": "courier"} for x in sch)
          and any(x["what"] == "NVDA earnings (expected)" and x["t"] == "2026-12-30T16:20:00-05:00" and x["spider"] == "diver" for x in sch)
          and not any("AAPL" in x["what"] for x in sch) and any(x["what"] == "CPI inflation report" and x["spider"] == "hunter" for x in sch), sch)
    check("j. a full build carries the schedule: the upcoming 2-year and 10-year auctions from the fiscaldata answer (a bill and a far date left out)",
          [x["what"] for x in out["schedule"] if x["spider"] == "courier"] == ["2-year note auction", "10-year note auction"], out["schedule"])

    # k. catches
    H = {"cpi": {"ym": "2026-11", "yoy": 3.1, "prior": 2.8, "seen": "2026-12-18"}, "pay": {"ym": "2026-11", "chg": 64, "prior": 200, "seen": "2026-12-18"}}
    cs = C.make_catches({}, {"hunter": H, "earn": {"NVDA": {"filed": "2026-12-15", "growth": 62.0}}}, dt.date(2026, 12, 19))
    check("k. catches: CPI +0.3 pt, payrolls 136k under the month before, revenue +62% are all caught, each with doc / text / t / why",
          {c["k"] for c in cs} == {"cpi-2026-11", "pay-2026-11", "rev-NVDA"} and all(c["doc"] and c["text"] and c["t"] and c["why"] for c in cs)
          and "up 0.3 pt from 2.8%" in next(c for c in cs if c["k"].startswith("cpi"))["text"], cs)
    near = {"cpi": dict(H["cpi"], yoy=3.0), "pay": dict(H["pay"], chg=101)}
    cs2 = C.make_catches({}, {"hunter": near, "earn": {"NVDA": {"filed": "2026-12-15", "growth": 29.9}}}, dt.date(2026, 12, 19))
    check("k. just under each threshold (CPI 0.2 pt is in, payrolls 99k off is out, growth 29.9% is out)",
          {c["k"] for c in cs2} == {"cpi-2026-11"} and not C.make_catches({}, {"hunter": {"pay": dict(H["pay"], chg=101)}}, dt.date(2026, 12, 19)), cs2)
    check("k. a catch older than 10 days is dropped", not C.make_catches({}, {"hunter": H}, dt.date(2026, 12, 29)) and
          len(C.make_catches({}, {"hunter": H}, dt.date(2026, 12, 28))) == 2)
    fo_same = C.fomc_doc("2026-12-09", C.fomc_paras(statement("x y z")), "2026-10-28", C.fomc_paras(statement("x y z")))
    check("k. FOMC wording: a changed statement is caught (new line / dropped), an identical one is not",
          [c["k"] for c in C.make_catches({"fomc": f}, {}, dt.date(2026, 12, 19))] == ["fomc-2026-12-09"]
          and "wording changed" in C.make_catches({"fomc": f}, {}, dt.date(2026, 12, 19))[0]["text"]
          and not C.make_catches({"fomc": fo_same}, {}, dt.date(2026, 12, 19)))
    check("k. a full build's catches: CPI, payrolls, NVIDIA +62% and the FOMC change; no $ / account word in any text",
          {c["k"] for c in out["catches"]} >= {"cpi-2026-11", "pay-2026-11", "rev-NVDA", "fomc-2026-12-09"}
          and not [c for c in out["catches"] if C.BANNED.search(c["text"]) or C.BANNED.search(c["why"])], out["catches"])

    # l. the Before-the-bell card
    def et_ts(y, m, d, hh, mm):
        return int(dt.datetime(y, m, d, hh, mm, tzinfo=C.ET).timestamp())
    b15 = [(et_ts(2026, 12, 17, 15, 45), 100.0, 101.0, 99.0, 100.0), (et_ts(2026, 12, 17, 18, 0), 100.0, 104.0, 99.5, 103.0),
           (et_ts(2026, 12, 18, 3, 0), 103.0, 131.0, 102.0, 120.0), (et_ts(2026, 12, 18, 7, 45), 120.0, 125.0, 119.0, 130.0),
           (et_ts(2026, 12, 18, 9, 30), 130.0, 140.0, 129.0, 138.0)]
    ds, day0 = [], dt.date(2026, 9, 1)
    while len(ds) < 70:
        if day0.weekday() < 5:
            ds.append({"d": day0.isoformat(), "h": 1100.0, "l": 1000.0})
        day0 += dt.timedelta(days=1)
    cpi_days = [ds[i]["d"] for i in range(25, 35)]
    for dd in ds:
        if dd["d"] in cpi_days:
            dd["h"] = 1200.0
    ev2 = [{"date": x, "time_et": "08:30", "event": "CPI (consumer inflation)", "impact": "high"} for x in cpi_days] + [
        {"date": "2026-12-18", "time_et": "08:30", "event": "CPI (consumer inflation)", "impact": "high"}]
    bell = C.bell_doc(dt.datetime(2026, 12, 18, 7, 55, tzinfo=C.ET), b15, ds, ev2, [], [], [("2026-12-18", "10-Year", "Note")])
    ov = bell["overnight"]
    check("l. bell: overnight = the 15:45 ET close the day before to the 07:45 bar's close: +30 points (+30.00%), range 99.5-131, fresh",
          (ov["pts"], ov["pct"], ov["from"], ov["to"], ov["hi"], ov["lo"], ov["fresh"]) == (30.0, 30.0, 100.0, 130.0, 131.0, 99.5, True), ov)
    check("l. bell: today's releases with ET times (CPI 8:30 AM, the 10-year auction 1:00 PM), sorted",
          [(r["time"], r["what"]) for r in bell["releases"]] == [("8:30 AM ET", "CPI inflation report"), ("1:00 PM ET", "10-year note auction")], bell["releases"])
    check("l. bell: 10 CPI days at twice the range of a normal day (against their own prior-20-day average) -> median 1.63, 'about 1.6x normal (n=10 ...)', n stated",
          bell["like_days"][0]["n"] == 10 and bell["like_days"][0]["x"] == 1.63 and any("about 1.6x normal (n=10" in x for x in bell["lines"]) , (bell["like_days"], bell["lines"]))
    few = C.bell_doc(dt.datetime(2026, 12, 18, 7, 55, tzinfo=C.ET), b15, ds, ev2[5:10] + ev2[-1:], [], [], [])
    check("l. bell: under 8 days it says there are not enough days (and gives no multiple)",
          few["like_days"][0]["enough"] is False and few["like_days"][0]["x"] is None and any("Not enough CPI days yet (n=5" in x for x in few["lines"]), few["lines"])
    sat = C.bell_doc(dt.datetime(2026, 12, 19, 22, 0, tzinfo=C.ET), b15, ds, ev2, [], [], [])
    check("l. bell: on a weekend it is for Monday, the overnight is the latest one on file (not fresh), no release -> says so",
          sat["for"] == "2026-12-21" and sat["overnight"]["fresh"] is False and sat["overnight"]["date"] == "2026-12-18" and sat["releases"] == []
          and "No big releases today." in sat["lines"], (sat["for"], sat["overnight"], sat["lines"]))
    check("l. bell: no bars at all -> 'no bars yet', no crash; no account word / $ in any line",
          "no bars" in C.bell_doc(NOW, [], ds, ev2, [], [], [])["lines"][0] and not [x for x in bell["lines"] + sat["lines"] if C.BANNED.search(x)])

    # m. wake: only what is due now
    FRI = dt.datetime(2026, 12, 18, 8, 40, tzinfo=C.ET)
    check("m. wake 08:40 ET on a CPI day: the hunter only", C.due_sources(FRI, ev2, []) == {"hunter"}, C.due_sources(FRI, ev2, []))
    fomc_ev = [{"date": "2026-12-16", "time_et": "14:00", "event": "FOMC rate decision", "impact": "high"}]
    check("m. wake 14:10 ET on an FOMC day: the sentinel (statement + feeds)", C.due_sources(dt.datetime(2026, 12, 16, 14, 10, tzinfo=C.ET), fomc_ev, [])
          == {"sentinel", "fomc"})
    check("m. wake 16:30 ET on a weekday: diver, courier, sentinel; midday with nothing out: nothing; Saturday: nothing",
          C.due_sources(dt.datetime(2026, 12, 17, 16, 30, tzinfo=C.ET), [], []) == {"diver", "courier", "sentinel", "fomc"}
          and C.due_sources(dt.datetime(2026, 12, 17, 12, 0, tzinfo=C.ET), [], []) == set()
          and C.due_sources(dt.datetime(2026, 12, 19, 16, 30, tzinfo=C.ET), ev2, []) == set())
    fxw = fake_fetcher()
    wk = C.build(out, now=NOW, fetcher=fxw, bars=bs, vxn=vxn_for(bs), only={"courier"})
    check("m. build(only={'courier'}) fetches the Treasury API only and keeps every other doc and source; the old sources stay listed",
          fxw.calls and all("fiscaldata" in u for u in fxw.calls) and {x["id"] for x in wk["docs"]} == {x["id"] for x in out["docs"]}
          and wk["sources"]["hunter"] == "ok" and wk["sources"]["courier"] == "ok", (fxw.calls, wk["sources"]))

    # n. the phone ping
    sent = []
    check("n. ping: no LE_NTFY_TOPIC -> nothing sent (never the public topic)", C.ping_catches(["x"], env={}, poster=lambda u, t: sent.append(u)) == 0 and not sent)
    n_sent = C.ping_catches(["a", "b", "c", "d"], env={"LE_NTFY_TOPIC": "mytopic"}, poster=lambda u, t: sent.append((u, t)))
    check("n. ping: at most 3 pings to the private topic (a name or a URL), the function returns a count, never the topic",
          n_sent == 3 and sent[0] == ("https://ntfy.sh/mytopic", "a") and isinstance(n_sent, int))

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

    # o. day-1220-scout: the spider schedule (when each runs next) and blocked sources in plain words
    sat = dt.datetime(2026, 12, 19, 16, 16, tzinfo=C.ET)
    check("o. next run: Saturday -> Monday 20:47 ET; Monday 20:00 -> the same night; Friday 21:00 -> Monday",
          C.next_night(sat).isoformat()[:16] == "2026-12-21T20:47" and C.next_night(dt.datetime(2026, 12, 21, 20, 0, tzinfo=C.ET)).isoformat()[:16] == "2026-12-21T20:47"
          and C.next_night(dt.datetime(2026, 12, 18, 21, 0, tzinfo=C.ET)).isoformat()[:16] == "2026-12-21T20:47")
    srcs = {"nq": "ok", "fomc": "ok", "sec-nvda": "ok", "sec-msft": "kept old (HTTP Error 403: Forbidden)",
            "hunter": "kept old (BLS: Request could not be serviced, as the daily threshold for total number of requests)"}
    sched = [{"t": "2026-12-30T14:00:00-05:00", "what": "FOMC minutes", "spider": "sentinel", "kind": "FOMC-min"}]
    sps, blk = C.spider_runs(sat, srcs, [{"id": "sec-nvda", "fetched": "2026-12-19"}], sched, {"blocked": [{"id": "hunter", "since": "2026-12-17"}]})
    ids = [x["id"] for x in sps]
    check("o. spider_runs: all 12 spiders, each with its next run, what it reads and how often",
          ids == ["scout", "jumper", "weaver", "runner", "hunter", "diver", "sentinel", "courier", "tracker", "mole", "spinner", "watcher"]
          and all(x["next"].startswith("2026-12-21T20:47") and x["reads"] and x["every"] == "weeknights 8:47 PM ET" for x in sps), sps[:2])
    by = {x["id"]: x for x in sps}
    check("o. the scout names the next companies in turn (NVDA read last, so not first); the sentinel names its release",
          len(by["scout"]["next_what"].split(", ")) == C.PER_NIGHT and "NVDA" not in by["scout"]["next_what"]
          and by["sentinel"]["next_what"] == "FOMC minutes", (by["scout"].get("next_what"), by["sentinel"].get("next_what")))
    bb = {b["id"]: b for b in blk}
    check("o. blocked: the hunter (daily limit, since kept from the old file) and the scout's one refused filing, in plain words",
          set(bb) == {"hunter", "scout"} and bb["hunter"]["why"] == "the site's free daily limit was used up" and bb["hunter"]["since"] == "2026-12-17"
          and bb["scout"]["why"] == "the site refused the visit" and bb["scout"]["what"] == "Microsoft filings (SEC)"
          and by["hunter"]["last"] == "blocked" and by["runner"]["last"] == "ok", blk)
    check("o. blocked words never carry a URL, a $ or an account word",
          not any(re.search(r"https?:|\$|account|profit", json.dumps(b)) for b in blk))
    check("o. plain_why: timeouts, missing pages and anything else in words", C.plain_why("timed out") == "the site did not answer in time"
          and C.plain_why("HTTP Error 404: Not Found") == "the page was not there" and C.plain_why("weird") == "the page could not be read")
    res_o = C.build({}, offline=True, now=sat, bars=[], vxn={})
    check("o. build() writes spiders + blocked into the file", isinstance(res_o.get("spiders"), list) and len(res_o["spiders"]) == 12 and isinstance(res_o.get("blocked"), list))
    import tempfile as _tf
    with _tf.TemporaryDirectory() as td:
        outp = os.path.join(td, "crawler.json")
        none = C.brain_hint(outp)
        with open(os.path.join(td, "brain_summary.json"), "w", encoding="utf-8") as fh:
            json.dump({"v": 1, "asof": "2026-12-20T21:00:00-05:00", "total": 412, "areas": []}, fh)
        hint = C.brain_hint(outp)
        res_b = C.build({}, offline=True, now=sat, bars=[], vxn={}, out_path=outp)
    check("o. brain hint: none without brain_summary.json (the page then never asks for it: no 404), file + total + asof with it",
          none is None and hint == {"file": "brain_summary.json", "asof": "2026-12-20T21:00:00-05:00", "total": 412} and res_b.get("brain") == hint, hint)

    # h. static
    src = open(os.path.join(ROOT, "tools", "hubs", "crawler_build.py"), encoding="utf-8").read()
    code = re.sub(r'"""[\s\S]*?"""', "", src)
    check("h. a generic User-Agent: no name, no email", "@" not in C.UA and re.fullmatch(r"[\w./() ,-]+", C.UA), C.UA)
    hosts = set(re.findall(r"https://([\w.-]+)/", code))
    check("h. only free public hosts (SEC, the Fed, Treasury, BLS; ntfy for the private ping)",
          hosts <= {"data.sec.gov", "www.sec.gov", "www.federalreserve.gov", "home.treasury.gov", "api.fiscaldata.treasury.gov", "api.bls.gov", "ntfy.sh"} and hosts, hosts)
    check("h. never an account file, never the bot", not re.search(r"trading/trades|money/|goals\.json|truth\.json|accounts\.json|board\.json|"
                                                                    r"live_model|control/|import engine|from engine|ninjatrader", code))
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
