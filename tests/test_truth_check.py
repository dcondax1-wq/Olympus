"""TRUTH CHECK (Olympus 2 "data truth", tools/truth_check.py + tools/web_public/age.js): offline, on the published feeds and the PC's post as they
were at 2026-11-20 ~10:20 ET (tests/fixtures/truth). ~2 s, no network, no browser.
  a. the truth from the PC post: ATLAS $25,401.38 / room $1,401.38 / today +$514.18 / last trade 2026-11-20 +$514.18; Zlarior 50K $49,192.78
  b. the feed checks: home.json's cloud paper twin ($49,900) under the real 50K id is flagged with shown vs right; the Rapid (buying) is a note;
     ATLAS's 2026-11-20 trade not in trades.json yet is a note; a stale PC post is flagged
  c. the page scanner's patterns: a wrong balance / room is caught, plan constants and backtest totals are not
  d. age.js = one format and one set of limits, the same as nq/nqdesk.js (updated / ageLevel)
    python -X utf8 -m tests.test_truth_check
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import truth_check as TC  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "truth")
RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:900]}"))


def main():
    post = json.load(open(os.path.join(FX, "pc_post.json"), encoding="utf-8"))
    now = post["reporter"]["t"] + 600                     # 10 minutes after the report
    T = TC.truth_of(post, now)
    a = T.get("atlas", {})
    check("a. the truth from the PC post: ATLAS $25,401.38, room $1,401.38, today +$514.18, last trade 2026-11-20 +$514.18 (TARGET)",
          a.get("balance") == 25401.38 and a.get("room") == 1401.38 and a.get("today") == 514.18 and a.get("last", {}).get("day") == "2026-11-20"
          and a["last"]["usd"] == 514.18 and a.get("funded") is True, a)
    check("a. ATLAS 'to payout' = the payout coach's need_more on the PC's tracker (the number pc_feed.js payoutLines gives every page): $948.62, not the PC's own $1,448.62 ping line",
          a.get("to_payout") == 948.62 and a.get("to_target") == 1448.62, (a.get("to_payout"), a.get("to_target")))
    pr = [float(m.group(1).replace(",", "")) for m in TC.PAYOUT_RX.finditer("ATLAS LIVE FUNDED $25,401 TODAY +$514 TO PAYOUT $1,449 ROOM LEFT $1,401 · To payout $949")]
    check("c. the 'to payout' scanner reads both pages' words (Glance $1,449 vs NQ / Board $949)", pr == [1449.0, 949.0], pr)
    check("a. ... Zlarior 50K $49,192.78 / $1,024.58, 25K #2 $25,000; no Rapid yet (not on the PC)", T["z50k"]["balance"] == 49192.78 and T["z50k"]["room"] == 1024.58
          and T["z25k2"]["balance"] == 25000 and "rapid" not in T, sorted(T))
    R = TC.feed_checks(os.path.join(FX, "site"), now, os.path.join(FX, "pc_post.json"))
    P = {(p["where"], p["wrong"], p["right"]) for p in R["problems"]}
    check("b. home.json's cloud paper twin under the real 50K id: flagged, shown $49,900 vs the PC's $49,192.78 (accounts[], board.lit); "
          "live.eval without real: true is the twin by design (pages swap in the PC's 50K): an info line, not a problem",
          ("home.json accounts[id=mffu50k_eval]", "$49,900", "$49,192.78") in P and ("home.json board.lit", "$49,900", "$49,192.78") in P
          and ("home.json live.eval", "$49,900", "$49,192.78") not in P
          and any(i["where"] == "home.json live.eval" and "paper twin" in i["what"] for i in R["info"]), R["problems"])
    notes = " | ".join(p["what"] for p in R["info"])
    check("b. notes: the Rapid EOD 25K is not on the PC yet (plan 'buying'); ATLAS's 2026-11-20 +$514.18 is not in trades.json yet (pages add the PC's trades)",
          "Rapid EOD 25K is not in the PC's report (plan says 'buying')" in notes and "the 2026-11-20 trade ($514.18) is not in the file yet" in notes, notes)
    R2 = TC.feed_checks(os.path.join(FX, "site"), now + 3600, os.path.join(FX, "pc_post.json"))
    check("b. an hour later the PC post itself is flagged stale (it posts every 15 min)", any(p["where"] == "PC status post" and "old" in p["what"] for p in R2["problems"]), R2["problems"])
    # finder round 2026-12-16: the K8 card writes 'updated' (not 't' / 'built'): read it, and allow a week (weekly-learning step), not 26 h
    import datetime as _dt
    import tempfile
    k8w = "kalshi/k8.json"
    check("b. the Kalshi K8 card's age is read from its 'updated' (was 'no build time in the file')",
          R["ages"].get(k8w) is not None and not any(i["where"] == k8w for i in R["info"]), (R["ages"].get(k8w), [i for i in R["info"] if i["where"] == k8w]))
    with tempfile.TemporaryDirectory() as td:
        site = os.path.join(td, "site")
        shutil.copytree(os.path.join(FX, "site"), site)
        kp = os.path.join(site, "kalshi", "k8.json")
        kd = json.load(open(kp, encoding="utf-8"))
        ages = {}
        for days in (6, 9):
            kd["updated"] = _dt.datetime.fromtimestamp(now - days * 86400, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            json.dump(kd, open(kp, "w", encoding="utf-8"))
            ages[days] = any(q["where"] == k8w for q in TC.feed_checks(site, now, os.path.join(FX, "pc_post.json"))["problems"])
    check("b. the K8 card 6 days old is fine (weekly), 9 days old is flagged (the weekly step stopped)", ages == {6: False, 9: True}, ages)
    # night-1217 (lead: "trades.json shows Zlarior 50K at -$100 while the PC report says +$1,553"): the file carries the PC's own number per
    # eval account (tools/trading_export.pc_truth, "as of" the post); a declared gap that still matches the PC's balance is info, not a warn
    from tools import trading_export as TE
    pt = TE.pc_truth(post)
    check("e. trading_export.pc_truth: each eval account's NinjaTrader balance - its start (50K -$807.22, 25K #2 $0), the funded ATLAS left out, "
          "the post's time as 'as of'",
          pt and pt["a"].get("z50k") == {"pnl": -807.22} and pt["a"].get("z25k2") == {"pnl": 0.0} and "atlas25f" not in pt["a"]
          and pt["t"] == int(post["reporter"]["t"]), pt)
    import copy as _cp
    stp0 = _cp.deepcopy(post)
    stp0["pc"]["running"] = False
    check("e. pc_truth: a stopped bot (paper numbers) or no post -> None (the file keeps its last known truth)",
          TE.pc_truth(stp0) is None and TE.pc_truth({}) is None and TE.pc_truth([]) is None)

    def lv(day, usd, t, k="z50k"):
        return {"src": "live", "ak": k, "an": "x", "bot": "LIT", "day": day, "t": t, "xt": t + 600, "id": f"live.{k}.{day}_0930_long",
                "usd": usd, "side": "LONG", "q": 1, "k": "STOP", "hm": "09:30", "m": "", "r": -1.0}
    with tempfile.TemporaryDirectory() as td:
        site = os.path.join(td, "site")
        shutil.copytree(os.path.join(FX, "site"), site)
        tp = os.path.join(site, "trading", "trades.json")
        tj0 = json.load(open(tp, encoding="utf-8"))
        tj0["trades"] = [t for t in tj0.get("trades") or [] if t.get("src") != "live"] + [lv("2026-11-16", -129.4, 1794839400), lv("2026-11-18", -40.0, 1795012200)]
        res = {}
        for name, dec in (("none", None), ("same", -807.22), ("moved", -300.0)):
            tj = dict(tj0)
            if dec is not None:
                tj["pc_truth"] = {"t": int(post["reporter"]["t"]) - 1800, "a": {"z50k": {"pnl": dec}}}
            json.dump(TE.scrub(tj), open(tp, "w", encoding="utf-8"))
            Rg = TC.feed_checks(site, now, os.path.join(FX, "pc_post.json"))
            w = [p for p in Rg["problems"] if p["where"] == "trading/trades.json" and "Zlarior 50K" in p["what"] and "since the start" in p["what"]]
            i = [p for p in Rg["info"] if p["where"] == "trading/trades.json" and "Zlarior 50K" in p["what"] and "carries the PC balance" in p["what"]]
            res[name] = (len(w), len(i), (i or w or [{}])[0].get("what", ""))
            if name == "same":
                mb = json.load(open(tp, encoding="utf-8"))["money"]["by_account"]["z50k"]
    check("e. truth_check: no declared truth -> the $637.82 gap is a warn (as before)", res["none"][:2] == (1, 0) and "$637.82" in res["none"][2], res)
    check("e. the file declares the PC's -$807.22 (as of its post) -> info with the listed sum, the PC number, the as-of time and the gap",
          res["same"][:2] == (0, 1) and "listed trades add to -$169.40" in res["same"][2] and "-$807.22 since the start as of" in res["same"][2]
          and "-$637.82 of fills the cloud never got" in res["same"][2], res)
    check("e. the PC moved past the file's declared number (a trade after the build) -> a warn again", res["moved"][:2] == (1, 0), res)
    check("e. the file's money row carries the PC's number: pc_usd -807.22, unlisted -637.82, pc_t",
          mb.get("pc_usd") == -807.22 and mb.get("unlisted") == -637.82 and mb.get("usd") == -169.4 and mb.get("pc_t"), mb)
    # finder round 2026-11-20: a STOPPED bot (pc.running false / the paper adapter) posts its paper twin's numbers (the 50K's room $1,771 vs the
    # real $1,025): they are not the truth; the last LIVE balances (life.acc) are, and the report says why
    import copy
    stp = copy.deepcopy(post)
    stp["pc"]["running"] = False; stp["pc"]["adapter"] = "paper"
    for a0 in stp["accounts"]:
        if a0.get("id") == "mffu50k_eval":
            a0["eval"]["room"] = 1771.0; a0["eval"]["balance"] = 49938.2
    TS = TC.truth_of(stp, now)
    check("b. a stopped bot (running false, paper adapter): its paper $49,938 / room $1,771 are NOT the truth; the last LIVE balance $49,192.78 is, labelled 'bot stopped: paper numbers'",
          TC.bot_stopped(stp) == "bot stopped: paper numbers" and TS["z50k"]["balance"] == 49192.78 and TS["z50k"]["room"] is None and TS["z50k"]["stopped"]
          and TS["atlas"]["balance"] == 25401.38 and TC.bot_stopped(post) == "", TS)
    md = TC.report_md(R, now)
    check("b. the report: the truth table + problems with shown / should be", "| ATLAS 25K | $25,401.38 | $1,401.38 |" in md and "| warn | home.json accounts[id=mffu50k_eval]" in md, md[:600])
    # c. the scanner's patterns (no browser: the same regexes on text)
    def scan(txt):
        bal_ok = {round(r["balance"]) for r in T.values()} | TC.CONST
        bad = []
        for m in TC.MONEY_RX.finditer(txt):
            v = float(m.group(1).replace(",", ""))
            near = txt[max(0, m.start() - 40):m.end() + 12]
            if 23000 <= v <= 56000 and not any(abs(round(v) - c) <= 1 for c in bal_ok) and not TC.NOT_STATE.search(near):
                bad.append(v)
        rooms = [float(m.group(1).replace(",", "")) for m in TC.ROOM_RX.finditer(txt)]
        return bad, rooms
    b1, r1 = scan("MFFU 50K Eval  $49,900 · Drawdown left $1,900")
    b2, _ = scan("Net +$43,820 in 2026 H1 · target $53,000 · first payout when the profit is at least $1,350 (balance $26,350) · You wrote ATLAS · you  ATLAS balance $26,946.10")
    b3, _ = scan("ATLAS 25K funded $25,401 today +$514")
    check("c. the scanner: the twin's $49,900 + 'Drawdown left $1,900' are caught; backtest net, targets, payout lines and the owner's dated note are not; the truth is clean",
          b1 == [49900.0] and r1 == [1900.0] and b2 == [] and b3 == [], (b1, r1, b2, b3))
    # d. one age format and the same limits in age.js and nqdesk.js
    exe = shutil.which("node")
    if not exe:
        check("d. node skipped", True)
        return
    js = r"""
const A = require(process.argv[2]);
import(process.argv[3]).then((D) => {
  const S = [30, 240, 1500, 2 * 3600 + 600, 30 * 3600, 4 * 86400];
  console.log(JSON.stringify({ a: S.map(A.text), d: S.map(D.updated), la: S.map((s) => A.level(s, 'pc')), ld: S.map((s) => D.ageLevel(s, 'pc')),
    lim: [A.LIMITS.pc, D.AGE_LIMITS.pc, A.LIMITS.bars, D.AGE_LIMITS.bars, A.LIMITS.daily, D.AGE_LIMITS.daily], none: [A.text(null), A.level(null, 'pc')] }));
});
"""
    # redtests 2026-12-15: nqdesk.js now imports its sibling './goals_model.js?v=...' (night-nq-main), so a lone copy of it no longer
    # loads; the copy goes to a scratch folder (type: module) WITH the relative modules it imports, as they sit in nq/
    import tempfile
    tmp = os.path.join(FX, "_h.cjs")
    tdir = tempfile.mkdtemp(prefix="truth_nqdesk_")
    mjs = os.path.join(tdir, "nqdesk.js")
    try:
        open(tmp, "w").write(js)
        nqd = os.path.join(ROOT, "tools", "web_public", "nq")
        todo, seen = ["nqdesk.js"], set()
        while todo:
            f = todo.pop()
            if f in seen or not os.path.exists(os.path.join(nqd, f)):
                continue
            seen.add(f)
            shutil.copy(os.path.join(nqd, f), os.path.join(tdir, f))
            src = open(os.path.join(nqd, f), encoding="utf-8").read()
            todo += [m for m in re.findall(r"""(?:from|import\()\s*['"]\./([\w.-]+\.js)(?:\?[^'"]*)?['"]""", src)]
        with open(os.path.join(tdir, "package.json"), "w", encoding="utf-8") as fh:
            fh.write('{"type": "module"}')
        r = subprocess.run([exe, tmp, os.path.join(ROOT, "tools", "web_public", "age.js"), mjs], capture_output=True, text=True, timeout=30)
        o = json.loads(r.stdout) if r.returncode == 0 else {"err": r.stderr[-400:]}
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
        shutil.rmtree(tdir, ignore_errors=True)
    check("d. age.js: 'updated just now / 4 min / 25 min / 2 h 10 min / 30 h / 4 days ago'; nqdesk says the same words",
          o.get("a") == ["updated just now", "updated 4 min ago", "updated 25 min ago", "updated 2 h 10 min ago", "updated 30 h ago", "updated 4 days ago"]
          and o.get("d") == o.get("a"), o)
    check("d. one set of limits (PC report amber after 20 min, red after 1 h; candles 80 min / 3 h; nightly files 26 h / 3 days) in both; unknown age = amber",
          o.get("la") == o.get("ld") == ["ok", "ok", "warn", "bad", "bad", "bad"] and o["lim"][0] == o["lim"][1] == [1200, 3600]
          and o["lim"][2] == o["lim"][3] and o["lim"][4] == o["lim"][5] and o["none"] == ["age unknown", "warn"], o)

    # finder 2026-12-19 18:30 ET: both Rapids last filled 12-15 (the keep-alive), then NinjaTrader reopened listing only 3 accounts.
    # An account that HAS traded and is gone from NinjaTrader's list = a 'warn' (no trade can reach it; MFFU's last day named), not
    # the old 'info' line "never traded"; a slot that never traded keeps the info line; the not-bought slot keeps its own line.
    with tempfile.TemporaryDirectory() as td:
        P0 = json.load(open(os.path.join(FX, "pc_post.json"), encoding="utf-8"))
        P0.setdefault("life", {}).setdefault("acc", {}).update({"rapid": {"label": "Rapid EOD 25K", "stage": "eval", "bal": 25230.58},
                                                                 "rapid2": {"label": "Rapid EOD 25K #2", "stage": "eval", "bal": 24888.86}})
        P0["nt"] = {"t": P0["reporter"]["t"], "a": [["6016", "mffu50k_eval", "F", None, None, None, None]]}
        P0["k7"] = {"a": [{"id": "rapid", "lf": "2026-12-15", "base": "fill", "hard": "2026-12-22"},
                          {"id": "rapid2", "base": "start"}]}
        pf = os.path.join(td, "post.json")
        json.dump(P0, open(pf, "w", encoding="utf-8"))
        Rk = TC.feed_checks(os.path.join(FX, "site"), now, pf)
        wr = [p["what"] for p in Rk["problems"] if p["where"] == "PC status post" and "Rapid EOD 25K:" in p["what"]]
        nr = [p["what"] for p in Rk["info"] if p["where"] == "PC status post" and "Rapid EOD 25K #2:" in p["what"]]
    check("e. a Rapid that last filled 12-15 and is gone from NinjaTrader's list = a warn naming the fill day and MFFU's last day (12-22); "
          "one that never traded keeps the info line",
          len(wr) == 1 and "does not list this account now (it last filled 2026-12-15)" in wr[0] and "2026-12-22" in wr[0]
          and len(nr) == 1 and "never traded" in nr[0], (wr, nr))

    # finder 2026-12-20 18:30 ET: the PC's own verdict FEED STALE (no live bars since the Sunday open, price frozen) was in the post
    # while this check listed only the Rapids. Market open + FEED = a 'bad' line; the same verdict with the market shut says nothing.
    with tempfile.TemporaryDirectory() as td:
        got = {}
        for mo in (True, False):
            P1 = json.load(open(os.path.join(FX, "pc_post.json"), encoding="utf-8"))
            P1["pc_verdict"] = {"code": "FEED", "label": "FEED STALE", "level": "bad",
                                "reason": "FEED STALE: no fresh NinjaTrader bars (last 1-minute bar 2 days old), no new entries."}
            P1.setdefault("reporter", {}).update({"market_open": mo, "problems": ["feed_stale"]})
            pf = os.path.join(td, f"post_{mo}.json")
            json.dump(P1, open(pf, "w", encoding="utf-8"))
            Rf = TC.feed_checks(os.path.join(FX, "site"), now, pf)
            got[mo] = [p for p in Rf["problems"] if p["where"] == "PC status post" and "no live bars" in p["what"]]
    check("g. the PC's FEED STALE verdict with the market open = a 'bad' line (no entry on any account); market shut = nothing",
          len(got[True]) == 1 and got[True][0]["level"] == "bad" and "2 days old" in got[True][0]["what"] and not got[False],
          {k: [p["what"][:80] for p in v] for k, v in got.items()})


def shut_hours():
    """finder 12-20: a session feed (edge.json, home.json ...) is not stale over a weekend or a CME holiday: those hours never count"""
    import datetime as _dt
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    ts = lambda *a: _dt.datetime(*a, tzinfo=et).timestamp()  # noqa: E731
    sat = TC.closed_s(ts(2026, 12, 18, 21, 0), ts(2026, 12, 20, 9, 30))       # Fri 21:00 -> Sun 09:30: all of it shut
    wk = TC.closed_s(ts(2026, 12, 21, 9, 0), ts(2026, 12, 22, 9, 0))          # Mon -> Tue: none shut
    full = TC.closed_s(ts(2026, 12, 18, 16, 0), ts(2026, 12, 21, 9, 0))       # Fri 16:00 -> Mon 09:00: Fri 17:00 -> Sun 18:00 = 49 h
    xmas = TC.closed_s(ts(2026, 12, 24, 23, 0), ts(2026, 12, 26, 1, 0))       # Christmas (Fri Dec 25): its whole day, then the weekend
    check("e. closed_s: Fri 21:00 -> Sun 09:30 ET all shut (36.5 h); a Mon -> Tue weekday 0; Fri 16:00 -> Mon 09:00 counts 49 h",
          abs(sat - 36.5 * 3600) < 1 and wk == 0 and abs(full - 49 * 3600) < 1, (sat / 3600, wk, full / 3600))
    check("e. closed_s: Christmas Fri Dec 25 is shut all day (24 h) and runs into the weekend close", xmas >= 24 * 3600, xmas / 3600)
    eve = TC.closed_s(ts(2026, 12, 24, 9, 0), ts(2026, 12, 25, 9, 31))        # Christmas Eve halts 13:15 and never reopens: 20 h 16 min
    half = TC.closed_s(ts(2027, 1, 18, 9, 0), ts(2027, 1, 19, 9, 0))          # MLK Monday: 13:00 -> 18:00 = 5 h
    check("e. closed_s (finder 12-25): the half day counts from its halt (Christmas Eve 13:15 on), an MLK Monday 5 h",
          abs(eve - (20 * 3600 + 16 * 60)) < 1 and abs(half - 5 * 3600) < 1, (eve / 3600, half / 3600))
    check("e. the session feeds that get the shut hours: home.json, data.json, nq/brief.json, edge.json (not the PC report)",
          set(TC.SESSION_FEEDS) == {"home.json", "data.json", "nq/brief.json", "edge.json"} and "pc" not in TC.SESSION_FEEDS, TC.SESSION_FEEDS)


def dataflow_ages():
    """day-1220-dataflow: every nq/hubs/*.json (crawler too), trades.json's LIVE part and the vault's newest Day note have an age check"""
    import datetime as _dt
    import tempfile
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    ts = lambda *a: _dt.datetime(*a, tzinfo=et).timestamp()  # noqa: E731
    now = ts(2026, 12, 22, 10, 0)                         # a Tuesday morning
    A = lambda s: TC.any_age(now, s)  # noqa: E731
    check("f. any_age reads every stamp shape the hub builders write (-05:00, -0500, Z, ' ET', ' UTC', a bare day = its end)",
          abs(A("2026-12-22T09:00:00-05:00") - 3600) < 1 and abs(A("2026-12-22T09:00:00-0500") - 3600) < 1
          and abs(A("2026-12-22T14:00:00Z") - 3600) < 1 and abs(A("2026-12-22T09:00 ET") - 3600) < 1
          and abs(A("2026-12-22 14:00 UTC") - 3600) < 1 and abs(A("2026-12-21") - (10 * 3600 + 60)) < 1 and A("soon") is None,
          [A(x) for x in ("2026-12-22T09:00:00-05:00", "2026-12-22T09:00:00-0500", "2026-12-22T14:00:00Z", "2026-12-22T09:00 ET", "2026-12-21")])
    check("f. hub_age: 'built' when 'asof' is only a data day (gamma, twin_days); scores.json = its newest graded day",
          abs(TC.hub_age({"asof": "2026-12-18", "built": "2026-12-22 14:00 UTC"}, "nq/hubs/gamma.json", now) - 3600) < 1
          and abs(TC.hub_age({"days": [{"day": "2026-12-18"}, {"day": "2026-12-21"}]}, "nq/hubs/scores.json", now) - (10 * 3600 + 60)) < 1)
    check("f. every hub file in tools/web_public/nq/hubs is checked (crawler.json and orderflow.json among them)",
          "nq/hubs/crawler.json" in TC.HUBS and "nq/hubs/orderflow.json" in TC.HUBS and "nq/hubs/index.json" in TC.HUBS, TC.HUBS)
    with tempfile.TemporaryDirectory() as td:
        site = os.path.join(td, "site")
        shutil.copytree(os.path.join(FX, "site"), site)
        os.makedirs(os.path.join(site, "nq", "hubs"), exist_ok=True)
        for p in TC.HUBS:
            json.dump({"id": p, "asof": "2026-12-21T23:30:00-05:00"}, open(os.path.join(site, p), "w"))
        json.dump({"id": "orderflow", "asof": "2026-11-26T23:55:00-05:00"}, open(os.path.join(site, "nq/hubs/orderflow.json"), "w"))
        os.remove(os.path.join(site, "nq/hubs/crawler.json"))
        tj = json.load(open(os.path.join(site, "trading", "trades.json"), encoding="utf-8")) if os.path.exists(os.path.join(site, "trading", "trades.json")) else {}
        tj["upto"] = {**(tj.get("upto") or {}), "live_lit": "2026-12-15", "live_atlas": "2026-12-15"}
        tj["data_branch"] = {"from": "2026-09-27", "to": "2026-12-17", "days": 57}
        os.makedirs(os.path.join(site, "trading"), exist_ok=True)
        json.dump(tj, open(os.path.join(site, "trading", "trades.json"), "w"))
        post = json.load(open(os.path.join(FX, "pc_post.json"), encoding="utf-8"))
        post["k7"] = {"a": [{"id": "lit", "lf": "2026-12-17", "base": "fill"}]}
        post["reporter"]["t"] = now - 300
        pf = os.path.join(td, "post.json")
        json.dump(post, open(pf, "w", encoding="utf-8"))
        R = TC.feed_checks(site, now, pf)
    pr = {}
    for p in R["problems"]:
        pr[(p["where"], p["level"])] = (pr.get((p["where"], p["level"])) or "") + " | " + p["what"]
    check("f. a 26-day-old orderflow.json is a warn that names the owner's one step (engine.ofgitpush --signin)",
          "ofgitpush --signin" in pr.get(("nq/hubs/orderflow.json", "warn"), ""), pr)
    check("f. a missing hub file (crawler.json) is 'bad: could not load'; a fresh hub (dayplan) is not flagged",
          ("nq/hubs/crawler.json", "bad") in pr and not any(w == "nq/hubs/dayplan.json" for w, _l in pr), pr)
    check("f. trades.json whose data branch reaches 12-17 but whose live trades stop at 12-15 while the PC filled on 12-17: a warn "
          "(the 12-18 miss: it was called current)", "the PC filled a trade on 2026-12-17" in pr.get(("trading/trades.json", "warn"), ""), pr)
    check("f. the vault's newest Day note has an age (repo vault/)", "vault Day note" in R["ages"], R["ages"])


if __name__ == "__main__":
    main()
    shut_hours()
    dataflow_ages()
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    sys.exit(0 if ok == n else 1)
