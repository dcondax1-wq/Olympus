"""ORACLE strategy health (tools/strategy_health.py, research/aegis/health/SPEC.md, night-prometheus 2026-12-10). Warnings only.

  a. signals(): account copies of one decision = ONE signal ($ = fleet sum), the same fill from two sources counted once,
     a LIT-account copy with an ATLAS member's exact entry / stop / target is that member's signal
  b. MFE from bars by hand (long / short, entry bar open as the reference, 1m first then 5m, no bar = None)
  c. the six pre-registered checks: < 10 signals = INSUFFICIENT (never OK); mean R < 0 and PF < 1 warn; MFE below the P25
     warn; signals a week below the P10 warn; latency > 1 bar warn (60 s LIT 1m days, 300 s otherwise); >= 5 pairs with mean
     live-twin <= -0.25 R and >= 60% worse warn, 4 pairs insufficient; the SPEC thresholds equal the module's constants
  d. the reference percentiles (rolling 40 sessions P10 as signals a week, rolling-40 median MFE P25) by hand
  e. the real build (repo bars + trades.json, temp cache): the site JSON envelope (night brief contract: v, lane "health", status,
     headline, verdict, cards / tables / findings kinds and levels, next, files that exist), < 200 KB, no account-number
     fragment, LIT + 3 members + pooled ATLAS, every live account fill attributed, the live files byte-identical; the committed
     tools/web_public/aegis/data/health.json passes the same contract
  f. round 2: the litbase lane's LIT lines (research/aegis/litbase/lines.json: warn / ok / info, quietly skipped when absent or
     broken) and the PC's board trades from the feed archive (one per trade, open ones skipped, LIT-tagged -> the ATLAS member
     the same minute + side shows, else unattributed), both in health.json, never in the six checks

    python -X utf8 -m tests.test_strategy_health          (~10 s: one baseline run on the repo's bars)
    python -X utf8 -m tests.test_strategy_health fast     (a-d only)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import prometheus_nightly as PN  # noqa: E402
from tools import strategy_health as H  # noqa: E402

FAILS, OKS = [], []
LEVELS = {"ok", "warn", "bad", "info"}
KINDS = {"evidence", "math", "hypothesis", "unverified"}


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    (OKS if cond else FAILS).append(msg)


def live(bot, m, ak, t, side, e, s, tg, usd, r, xt=None):
    return {"bot": bot, "m": m, "ak": ak, "t": t, "xt": xt or t + 600, "side": side, "e": e, "s": s, "tg": tg, "usd": usd, "r": r,
            "k": "STOP" if r < 0 else "TARGET"}


def sig_bt(day, t, d, r, mfe=1.0, tf=60, strat="lit"):
    return {"strategy": strat, "day": day, "entry_t": t, "exit_t": t + 600, "dir": d, "entry_px": 100.0, "stop_px": 95.0 if d == 1 else 105.0,
            "r": r, "usd": r * 100, "risk_pts": 5.0, "entry_tf_s": tf, "mfe": mfe}


def contract(doc: dict, where: str):
    keys = {"v", "lane", "title", "generated", "status", "headline", "verdict", "cards", "tables", "findings", "next", "files"}
    check(keys <= set(doc), f"{where}: every envelope key ({sorted(keys - set(doc))} missing)")
    check(doc.get("v") == 1 and doc.get("lane") == "health" and doc.get("status") in ("done", "partial", "insufficient_data"),
          f"{where}: v 1, lane health, status {doc.get('status')}")
    check(re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", str(doc.get("generated"))) is not None, f"{where}: generated is ISO UTC")
    check(all({"label", "value", "note", "level"} <= set(c) and c["level"] in LEVELS for c in doc["cards"]), f"{where}: cards have label/value/note/level")
    check(all(len(r) == len(t["columns"]) for t in doc["tables"] for r in t["rows"]), f"{where}: every table row matches its columns")
    check(all(f.get("kind") in KINDS and f.get("text") for f in doc["findings"]), f"{where}: findings kinds are evidence/math/hypothesis/unverified")
    check(all(os.path.exists(os.path.join(ROOT, p)) for p in doc["files"]), f"{where}: every listed file exists")
    raw = json.dumps(doc)
    check(len(raw.encode()) < 200_000, f"{where}: < 200 KB ({len(raw) // 1024} KB)")
    check(not re.search(r"\.\.\.\s?\d{3,4}\b|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}", raw), f"{where}: no account-number fragment or e-mail")
    check("$" in doc["headline"] + json.dumps(doc["cards"]), f"{where}: $ amounts on the page")


def part_fast():
    print("-- a. live rows -> signals")
    rows = [live("ATLAS", "MACD", "atlas25f", 1796196600, "LONG", 27258.0, 27236.25, 27427.5, 676.2, 7.77),
            live("LIT", "", "z50k", 1796196600, "LONG", 27257.25, 27236.25, 27427.5, 1014.3, 8.05),
            live("LIT", "", "z25k2", 1796196600, "LONG", 27257.25, 27236.25, 27427.5, 338.1, 8.05),
            live("LIT", "", "z50k", 1796290140, "LONG", 27386.75, 27334.75, 27685.5, -212.8, -1.02),
            live("LIT", "", "z25k2", 1796290140, "LONG", 27386.75, 27334.75, 27685.5, -212.8, -1.02)]
    norm, _ = H.live_rows({"trades.json": rows, "pc_days": rows[3:4]})       # the same z50k fill read from two sources
    S = H.signals(norm)
    check(len(norm) == 6 and len(S) == 2, f"6 account rows -> 2 decisions ({len(norm)} rows, {len(S)} signals)")
    check(S[0]["strategy"] == "macd" and S[0]["accounts"] == 3 and S[0]["relabelled"] and abs(S[0]["usd"] - 2028.6) < 0.01,
          "a LIT-account copy of the ATLAS MACD entry is MACD's signal; fleet $ summed ($2,028.60)")
    check(S[1]["strategy"] == "lit" and S[1]["accounts"] == 2 and abs(S[1]["usd"] + 425.6) < 0.01, "the same fill from two sources counts once (-$425.60)")
    check(H.norm_live({"bot": "BLITZ", "t": 1, "e": 1, "s": 2, "side": "LONG"}, "x") is None, "an unknown bot is not a LIT / ATLAS signal")
    lit_only = [dict(x, strategy="lit") for x in H.signals(H.live_rows({"t": [
        live("LIT", "", "z50k", 1796290140, "LONG", 27386.75, 27334.75, 27685.5, -212.8, -1.02),      # = the LIT twin below
        live("LIT", "", "z50k", 1796112000, "LONG", 27176.25, 27112.5, 27456.6, 0.3, 0.0),           # = an EMA twin: ATLAS tagged LIT
        live("LIT", "", "z50k", 1796400000, "SHORT", 27500.0, 27540.0, 27300.0, -240.79, -1.0)]})[0])]    # no twin at all
    twins = {"lit": [dict(sig_bt("2026-12-03", 1796290140, 1, -1.02), stop_px=27334.75)],
             "ema": [dict(sig_bt("2026-12-01", 1796112000, 1, 0.0, strat="ema"), stop_px=27112.5)], "macd": [], "sr": []}
    for x in lit_only:
        x["day"] = PN.trading_day(x["entry_t"])
    for k in twins:
        for b in twins[k]:
            b["day"] = PN.trading_day(b["entry_t"])
    A = {x["entry_t"]: x for x in H.attribute(lit_only, twins)}
    check(A[1796290140]["strategy"] == "lit" and A[1796290140]["attributed_by"] == "lit twin", "a 'LIT' fill with a LIT twin stays LIT")
    check(A[1796112000]["strategy"] == "ema" and A[1796112000]["relabelled"], "a 'LIT' fill at an ATLAS EMA twin is EMA's (the PC tags combo trades LIT)")
    check(A[1796400000]["strategy"] == "unattributed", "a 'LIT' fill with no twin is unattributed, never counted as LIT")
    rec = H.attribute([dict(S[0])], {"lit": [], "ema": [], "macd": [], "sr": []})[0]
    check(rec["strategy"] == "macd" and rec["attributed_by"].startswith("record"), "a member named by the record keeps it")

    print("-- b. MFE from bars")
    t0 = 1796290140 // 300 * 300
    b5 = pd.DataFrame({"time": [t0, t0 + 300, t0 + 600], "open": [100.0, 101, 99], "high": [102.0, 110, 104], "low": [98.0, 97, 96]})
    B = H.BarSet(b1=b5.iloc[:0], b5=b5)
    check(B.mfe_r(t0 + 60, t0 + 610, 1, 5.0) == 2.0, "long: (110 - entry bar open 100) / 5 = 2.0 R")
    check(B.mfe_r(t0 + 60, t0 + 610, -1, 2.0) == 2.0, "short: (100 - 96) / 2 = 2.0 R")
    check(B.mfe_r(t0 + 60, t0 + 60, 1, 5.0) == 0.4, "exit in the entry bar: that bar only (102 - 100) / 5")
    check(B.mfe_r(t0 + 5000, t0 + 6000, 1, 5.0) is None and B.mfe_r(t0, None, 1, 5.0) is None, "no bar / no exit: None, never a guess")
    b1 = pd.DataFrame({"time": [t0 + 60, t0 + 120], "open": [100.5, 101], "high": [101.0, 103.5], "low": [100.0, 100.5]})
    B2 = H.BarSet(b1=b1, b5=b5)
    check(B2.mfe_r(t0 + 60, t0 + 120, 1, 1.0) == 3.0, "1-minute bars first where they exist ((103.5 - 100.5) / 1)")

    print("-- c. the six checks")
    sess = [f"d{i:03d}" for i in range(40)]
    few = [sig_bt("d001", 1, 1, 2.0)] * 5
    c = H.window_checks(few, sess, True, 1.0, 1.0)
    check(all(c[k]["level"] == "insufficient" for k in ("expectancy", "pf", "mfe")), "5 signals: expectancy / PF / MFE INSUFFICIENT, never OK")
    bad = [sig_bt(sess[i], i, 1, -0.5, mfe=0.2) for i in range(6)] + [sig_bt(sess[10 + i], 10 + i, 1, 0.4, mfe=0.3) for i in range(6)]
    c = H.window_checks(bad, sess, True, 0.8, 2.0)
    check(c["expectancy"]["level"] == "warn" and c["pf"]["level"] == "warn", f"mean R {c['expectancy']['value']} < 0 and PF {c['pf']['value']} < 1 warn")
    check(c["mfe"]["level"] == "warn" and c["frequency"]["level"] == "warn", f"median MFE below P25 warns; {c['frequency']['value']}/week below P10 2.0 warns")
    good = [sig_bt(sess[i], i, 1, 1.0, mfe=2.0) for i in range(20)]
    c = H.window_checks(good, sess, True, 0.8, 2.0)
    check(all(c[k]["level"] == "ok" for k in ("expectancy", "pf", "mfe", "frequency")), "a healthy window is OK on all four")
    check(H.window_checks(good, sess, False, 0.8, 2.0)["frequency"]["level"] == "insufficient", "a live stream that does not cover 40 sessions: frequency INSUFFICIENT")
    bt = [sig_bt("2026-12-01", 1000, 1, 1.0, tf=60), sig_bt("2026-12-02", 5000, 1, 1.0, tf=300)]
    lv = [dict(sig_bt("2026-12-01", 1120, 1, 0.8), accounts=1), dict(sig_bt("2026-12-02", 5300, 1, 0.9), accounts=1)]
    P = H.match(lv, bt)
    pc = H.pair_checks(P, "2026-12-01", bt)
    check(P[0]["latency_s"] == 120 and pc["latency"]["level"] == "warn", "LIT 1m day: 120 s after the twin = 2 bars late -> warn")
    pc2 = H.pair_checks(H.match(lv[1:], bt), "2026-12-01", bt)
    check(pc2["latency"]["level"] == "ok", "5m entry: 300 s = 1 bar = within tolerance")
    check(H.match([dict(sig_bt("2026-12-01", 1000 + 3600, 1, 0.8), accounts=1)], bt)[0].get("twin_t") is None, "an entry 1 h from any twin has no twin")
    mk = lambda n, d: ([dict(sig_bt(f"2026-11-{i + 1:02d}", i * 10000, 1, 1.0 + d), accounts=1) for i in range(n)],
                       [sig_bt(f"2026-11-{i + 1:02d}", i * 10000, 1, 1.0) for i in range(n)])
    l5, b5_ = mk(5, -0.5)
    check(H.pair_checks(H.match(l5, b5_), "2026-11-01", b5_)["live_vs_backtest"]["level"] == "warn", "5 pairs each -0.5 R vs the twin: persistent deterioration warns")
    l4, b4 = mk(4, -0.5)
    check(H.pair_checks(H.match(l4, b4), "2026-11-01", b4)["live_vs_backtest"]["level"] == "insufficient", "4 pairs: INSUFFICIENT")
    l5b, b5b = mk(5, -0.1)
    check(H.pair_checks(H.match(l5b, b5b), "2026-11-01", b5b)["live_vs_backtest"]["level"] == "ok", "5 pairs each -0.1 R: within noise, OK")
    spec = open(os.path.join(ROOT, "research", "aegis", "health", "SPEC.md"), encoding="utf-8").read()
    check(H.WINDOW == 40 and H.MIN_N == 10 and "last 40 completed signals" in spec and "Minimum sample to judge a check: 10" in spec,
          "window 40 / minimum 10 = SPEC")
    check(H.MFE_PCT == 25 and H.FREQ_PCT == 10 and "**P25**" in spec and "**P10**" in spec, "MFE P25 / frequency P10 = SPEC")
    check(H.TOL_1M == 60 and H.TOL_5M == 300 and "60 s for LIT" in spec and "300 s otherwise" in spec, "latency 1 bar (60 s / 300 s) = SPEC")
    check(H.PAIR_MIN == 5 and H.PAIR_MEAN == -0.25 and H.PAIR_SHARE == 0.60 and "<= -0.25 R AND at least 60%" in spec, "live vs twin 5 pairs / -0.25 R / 60% = SPEC")

    print("-- d. reference percentiles")
    ref_s = [f"s{i:03d}" for i in range(80)]
    ref_t = [sig_bt(ref_s[i], i, 1, 1.0) for i in range(0, 80, 2)]           # one signal every 2nd session = 2.5 a week
    check(H.ref_freq_p10(ref_t, ref_s) == 2.5, "P10 of rolling-40-session counts as signals a week (20 / 8 weeks = 2.5)")
    check(H.ref_freq_p10(ref_t, ref_s[:30]) is None, "fewer than 40 reference sessions: no P10")
    m = [sig_bt("x", i, 1, 1.0, mfe=float(i)) for i in range(41)]
    check(H.ref_mfe_p25(m) == 19.75, "P25 of the two rolling-40 medians (19.5, 20.5) = 19.75")


def _lines_doc(path, lines):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"v": 1, "generated": "2026-12-10T05:00:00Z", "lines": lines}, fh)


def part_round2():
    """lead round 2 (2026-12-10): the litbase lane's LIT lines (warnings only) and the PC's board trades from the feed archive."""
    print("-- f. litbase lines + feed-archive trades")
    from tools import feed_archive as FA
    tmp = tempfile.mkdtemp(prefix="health_r2_")
    try:
        check(H.litbase_lines(os.path.join(tmp, "nope.json")) == [] and H.litbase(os.path.join(tmp, "nope.json")) is None,
              "no litbase file: no lines, quietly")
        with open(os.path.join(tmp, "bad.json"), "w") as fh:
            fh.write("{not json")
        check(H.litbase_lines(os.path.join(tmp, "bad.json")) == [], "a broken litbase file: no lines, quietly")
        # round 3: the litbase lane's REAL shape (fixture = a trimmed copy of night-aegis-litbase research/aegis/litbase/lines.json)
        lp = os.path.join(ROOT, "tests", "fixtures", "litbase", "lines_small.json")
        LB = H.litbase(lp)
        L = H.litbase_lines(lp)
        check(LB and LB["status"] == "RED" and LB["level"] == "warn" and LB["probably_broken"] is False and "look closer" in LB["action"]
              and "10-trade alarm RED" in LB["say"], f"the real top level is read: overall RED, 'look closer (not a stop)', not broken ({LB and LB['status']})")
        check([(x["id"], x["status"], x["level"]) for x in L] == [("alarm_10", "RED", "warn"), ("watch_20", "OK", "ok"), ("broken_next10", "PENDING", "info")],
              f"each line = the worse of twin / live: alarm_10 RED (twin RED, live PENDING) warns, watch_20 OK, broken_next10 PENDING ({[(x['id'], x['status']) for x in L]})")
        a10 = L[0]
        check(a10["red_r"] == -4.19 and a10["red_usd"] == -1256 and a10["twin"]["sum_r"] == -6.25 and a10["live"]["trades"] == 4
              and H._lb_side(a10["live"], a10["n"]) == "PENDING (4 of 10 trades)" and H._lb_side(a10["twin"], a10["n"]).startswith("RED -6.25R (-$1,382)"),
              f"thresholds and the twin / live blocks come through ({H._lb_side(a10['twin'], a10['n'])} | {H._lb_side(a10['live'], a10['n'])})")
        bad = os.path.join(tmp, "bad.json")
        _lines_doc(os.path.join(tmp, "nolines.json"), [])
        with open(os.path.join(tmp, "shape.json"), "w") as fh:
            json.dump({"status": "RED", "lines": "nope"}, fh)
        check(H.litbase(os.path.join(tmp, "nolines.json")) is None and H.litbase(os.path.join(tmp, "shape.json")) is None and H.litbase(bad) is None,
              "no lines / not a list / broken JSON: nothing shown, quietly")
        d = os.path.join(tmp, "arch")
        t0 = int(pd.Timestamp("2026-12-09 03:05", tz="America/New_York").timestamp())
        t1 = int(pd.Timestamp("2026-12-09 09:30", tz="America/New_York").timestamp())
        t2 = int(pd.Timestamp("2026-12-09 11:00", tz="America/New_York").timestamp())
        bt = lambda acct, key, t, usd, member=None, side="SHORT", opn=False: dict(
            {"acct": acct, "key": key, "day": "2026-12-09", "entry_t": t, "exit_t": t + 60, "side": side, "qty": 1, "r": -1.0, "usd": usd,
             "src": "live", "open": opn}, **({"member": member} if member else {}))
        trades = [bt("lit", "lit", t0, -240.79), bt("atlas", "macd_sweep", t1, -155.4, "MACD"), bt("lit", "lit", t1, -155.4),
                  bt("lit", "lit", t2, 90.0, side="LONG"), bt("lit", "lit", t2 + 600, 0, opn=True)]
        msgs = []
        for i, t in enumerate((t1 + 900, t1 + 1800)):                          # the same trades in two posts: one row each
            msgs.append({"id": f"p{i}", "time": t, "event": "message", "message": json.dumps(
                {"kind": "le-live-ext", "x": {"board_trades": trades}, "board": {"atlas": {"waiting": "EMA: Done for today (1 trade a day): short 03:05 ET -> stop -1.02R; MACD: Done"}}})})
        FA.archive(d, msgs=msgs, echo=lambda *a: None)
        A = H.archive_trades(d)
        got = [(PN.et_hm(t["entry_t"]), t["acct"], t["as_strategy"]) for t in A]
        check(got == [("03:05", "lit", "ema"), ("09:30", "atlas", "macd"), ("09:30", "lit", "macd"), ("11:00", "lit", "unattributed")],
              f"archive trades: one per trade across posts, open ones skipped; LIT-tagged -> the member the ATLAS account / board line shows the "
              f"same minute and side, else unattributed ({got})")
        check(H.archive_trades(d, after_day="2026-12-09") == [] and H.archive_trades(os.path.join(tmp, "none")) == [],
              "days a repo trade file already has are left out; no archive = none")
        old = PN.CACHE
        PN.CACHE = os.path.join(tmp, "cache")
        try:
            if os.path.exists(os.path.join(ROOT, "data", "NQ_5m.csv")):
                fl = os.path.join(tmp, "fleet.json")
                with open(fl, "w") as fh:
                    json.dump({"n": 1000, "generated": "2026-12-10T04:24:28Z", "rows": {H.FLEET_ROW: {
                        m: {"evals": {"Z50": {"pass21": 70.0 + i, "pass42": 80.0 + i, "fail21": 5.0, "fail42": 9.0, "pass_6mo": 85.0 + i, "med_pass": 7.0}}}
                        for i, m in enumerate(("H1", "H2", "REF"))}}}, fh)
                doc = PN.repo_json("tools/web_public/trading/trades.json") or {}      # the fills as they stood that morning: later ones hide the archive's days
                was = {"trades.json": [t for t in doc.get("trades") or [] if t.get("src") == "live" and str(t.get("day")) < "2026-12-08"]}
                full = H.build(use_cache=True, today="2026-12-10", log=lambda *a: None, litbase=lp, archive=d, fleet=fl, live_sources=was)
                site = H.site_json(full)
                contract(site, "health.json with litbase lines + archive trades")
                cards = {c["label"]: c for c in site["cards"]}
                titles = [t["title"] for t in site["tables"]]
                ov, a10c = cards.get("LIT lines (litbase lane)", {}), cards.get("LIT line: alarm_10", {})
                check(ov.get("value") == "RED" and ov.get("level") == "warn" and "look closer" in ov.get("note", "") and "LIT-R04" in ov.get("note", ""),
                      f"the overall litbase state is one card: RED, look closer, warning only ({ov})")
                check(a10c.get("level") == "warn" and "-$1,256" in a10c.get("note", "") and "-6.25R" in a10c.get("note", "")
                      and "PENDING (4 of 10 trades)" in a10c.get("note", "") and cards.get("LIT line: watch_20", {}).get("level") == "ok"
                      and cards.get("LIT line: broken_next10", {}).get("level") == "info",
                      "each line is a card: red line in $, twin and live state, PENDING shown as info")
                check(any("feed archive" in t for t in titles) and any("litbase" in t for t in titles), f"two extra tables ({titles})")
                un = cards["Unattributed live signals"]
                check("11:00" in un["note"] and "(feed archive)" in un["note"], "the archive's unattributed LIT-tagged fill is named on the card")
                check(any("Dec 9 from the feed archive" in f["text"] and "-> ATLAS EMA" in f["text"] for f in site["findings"]),
                      "the Dec 9 finding is evidence from the archive (03:05 -> ATLAS EMA)")
                n_w = sum(len(v["warnings"]) for v in full["strategies"].values())
                check(site["headline"].startswith(f"{n_w + 1} health warning"), "a crossed litbase line counts once in the headline")
                ev = cards.get("50K eval pass chance, normal market"), cards.get("50K eval pass chance, bad market")
                check(ev[0] and ev[1] and ev[0]["value"] == "86.0%" and ev[1]["value"] == "87.0%" and ev[0]["level"] == "ok"
                      and ev[1]["level"] == "warn" and "60 days" in ev[1]["note"], f"round 3: the 50K pass split as two cards from the fleet file ({ev})")
                check(any(t.startswith("50K eval pass chance by market") and len(tb["rows"]) == 3 for t, tb in zip(titles, site["tables"])),
                      "round 3: a pass-chance table, one row per market")
                check(not any(f == "research/feed_archive" for f in site["files"]) and "scratchpad copy" in json.dumps(site["findings"]),
                      "round 3: an archive outside the repo is named 'the scratchpad copy', never listed as a repo file")
                full0 = H.build(use_cache=True, today="2026-12-10", log=lambda *a: None, litbase=os.path.join(tmp, "nope.json"),
                                archive=os.path.join(tmp, "none"), fleet=None)
                s0 = H.site_json(full0)
                check(not [c for c in s0["cards"] if c["label"].startswith("LIT line")] and len(s0["tables"]) == 2,
                      "without the litbase file / archive: no extra card or table (skipped quietly)")
        finally:
            PN.CACHE = old
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_round3():
    """lead round 3 (2026-12-10): the 50K eval pass split (normal vs bad market) from the AEGIS fleet lane."""
    print("-- g. eval pass chance (fleet lane)")
    tmp = tempfile.mkdtemp(prefix="health_r3_")
    try:
        pin = H.eval_pass(os.path.join(tmp, "absent.json"))
        check(pin and pin["H2"]["pass_6mo"] == 88.2 and pin["REF"]["pass_6mo"] == 37.9 and "pinned" in pin["src"],
              "no fleet file: the pinned fleet-lane numbers (P0, 50K: 88.2% normal / 37.9% bad, 6 months)")
        with open(os.path.join(tmp, "bad.json"), "w") as fh:
            fh.write("{oops")
        with open(os.path.join(tmp, "norow.json"), "w") as fh:
            json.dump({"rows": {"N1|fp250|h126": {}}}, fh)
        check(H.eval_pass(os.path.join(tmp, "bad.json")) is None and H.eval_pass(os.path.join(tmp, "norow.json")) is None,
              "a broken file or one without today's policy row: no card (never a guess)")
        real = os.path.join(ROOT, "research", "aegis", "fleet", "results.json")
        if os.path.exists(real):
            got = H.eval_pass(real)
            check(got and all(0 <= got[m]["pass_6mo"] <= 100 for m in H.MARKETS), f"the landed fleet file reads ({got and got['H2']})")
        committed = os.path.join(ROOT, "tools", "web_public", "aegis", "data", "health.json")
        if os.path.exists(committed):
            labels = [c["label"] for c in json.load(open(committed, encoding="utf-8"))["cards"]]
            check("50K eval pass chance, normal market" in labels and "50K eval pass chance, bad market" in labels,
                  "the committed health.json carries both pass-chance cards")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_real():
    print("-- e. the real build")
    if not os.path.exists(os.path.join(ROOT, "data", "NQ_5m.csv")):
        check(True, "SKIP: no data/NQ_5m.csv in this checkout")
        return
    tmp = tempfile.mkdtemp(prefix="health_")
    old = PN.CACHE
    PN.CACHE = os.path.join(tmp, "cache")
    before = PN.file_hashes()
    try:
        full = H.build(use_cache=True, today="2026-12-10", log=lambda *a: None)
        site = H.site_json(full)
        contract(site, "built health.json")
        check(set(full["strategies"]) == {"lit", "ema", "macd", "sr", "atlas"}, "LIT + 3 ATLAS members + pooled ATLAS")
        n_fills = full["live_account_fills"]
        n_sig = sum(v["live"]["accounts_copies"] for k, v in full["strategies"].items() if k != "atlas") + sum(u["accounts"] for u in full["unattributed"])
        check(n_fills == n_sig, f"every live account fill is in exactly one signal or unattributed ({n_fills} fills, {n_sig} counted)")
        for k, v in full["strategies"].items():
            b = v["backtest"]
            check(b["n"] == 40 and all(c["level"] in ("ok", "warn", "insufficient") for c in b["checks"].values()),
                  f"{v['name']}: backtest window of 40 with a state per check")
        lp = [p for k, v in full["strategies"].items() if k != "atlas" for p in v["live"]["pairs"]]
        check(all(p.get("twin_t") for p in lp), f"every live signal on record has its backtest twin ({len(lp)} pairs)")
        paths = H.write_all(full, os.path.join(tmp, "health.json"), os.path.join(tmp, "research"))
        check(len(paths) == 3 and all(os.path.getsize(p) > 0 for p in paths), "writes health.json + health_full.json + HEALTH.md")
        check(PN.file_hashes() == before, "live_model*.json + second_model.json byte-identical after the build")
    finally:
        PN.CACHE = old
        shutil.rmtree(tmp, ignore_errors=True)
    committed = os.path.join(ROOT, "tools", "web_public", "aegis", "data", "health.json")
    if os.path.exists(committed):
        contract(json.load(open(committed, encoding="utf-8")), "committed aegis/data/health.json")


def main() -> int:
    part_fast()
    part_round3()
    if "fast" not in sys.argv[1:]:
        part_real()
        part_round2()
    print(f"\n{'ALL OK' if not FAILS else str(len(FAILS)) + ' FAILED'}\n{len(OKS)}/{len(OKS) + len(FAILS)} passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
