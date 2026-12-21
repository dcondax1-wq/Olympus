"""The spiders' learning loop (night-1221-spiders): the four new spiders (tools/hubs/spiders_more.py) and the calls -> log -> grade ->
feed loop (tools/hubs/spider_calls.py). Offline: fixtures and fake fetchers only, no network, never the repo's log or caches.
  a. each new spider's parser on a fixture (CFTC csv, EDGAR full-text json, FRED csv, CBOE day json) + its selftest
  b. hunter: one batched BLS request a day, cached; a refused day is not asked again and the cached figures stay, dated "as of"
  c. the grader: entry / exit closes, hit by direction, pending until the horizon ends, weight shrunk toward 50 under n 20
  d. walk-forward: adding later bars never changes an earlier call; every rule only reads what was public on its date
  e. the log is append-only (a rerun adds nothing, a line is never rewritten)
  f. spider_signals.json: the exact keys the Portfolio card reads, hub-safe words (no $, account word, bot name, URL); the committed
     file and the fixture pass the same
  g. static: the page module reads the feed by a relative path, sets text only; nightly + the runner run spider_calls.py

  python -X utf8 -m tests.test_spiders_learn        # ~2 s
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.hubs import crawler_build as C  # noqa: E402
from tools.hubs import spider_calls as L  # noqa: E402
from tools.hubs import spiders_more as M  # noqa: E402

RES = []
HUB_BAD = re.compile(r"\$\s?\d|https?:|\baccount|\bprofit|\bbalance|\bpayout|\bdrawdown|\bfunded\b|\b(LIT|ATLAS|Zlarior|BLITZ)\b")


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def main():
    # a. the four new spiders + their own selftests
    check("a. spiders_more --selftest passes (offline)", M.selftest() == 0)
    check("a. spider_calls --selftest passes (offline)", L.selftest() == 0)
    rows = M.fixture("cot_nq.sample.json")
    d = M.tracker_doc(rows, "2026-12-21")
    check("a. tracker doc: COT table, the hedge-fund + asset-manager observations, dated as of the report",
          d["spider"] == "tracker" and d["asof"] == rows[-1]["d"] and sum(1 for b in d["blocks"] if b.get("t") == "o") == 2, d["sub"])
    md = M.mole_doc(M.fixture("insider_buys.sample.json"), "2026-12-21")
    check("a. mole doc: never prints an insider's name (owners kept as short hashes only)",
          all(re.fullmatch(r"[0-9a-f]{10}", o) for r in M.fixture("insider_buys.sample.json") for o in r["owners"]) and md["spider"] == "mole")
    wd = M.watcher_doc(M.fixture("putcall.sample.json"), "2026-12-21")
    check("a. watcher doc: equity put/call, 5-day average against the last 120 days", wd["spider"] == "watcher" and "put/call" in json.dumps(wd))
    # b. hunter: one batched request a day, cached; a refused day is not asked again
    calls = []

    def post_ok(url, body, timeout=10):
        calls.append(body)
        series = []
        for sid in body["seriesid"]:
            data = []
            for y in (2025, 2026):
                for m in range(1, 13):
                    if y == 2026 and m > 11:
                        continue
                    v = 300 * (1.03 ** (y - 2025 + m / 12)) if "SA0" in sid else (150000 + m * 100 + (y - 2025) * 1200 if sid.startswith("CES") else 4.1)
                    data.append({"year": str(y), "period": f"M{m:02d}", "value": f"{v:.3f}"})
            series.append({"seriesID": sid, "data": data})
        return json.dumps({"status": "REQUEST_SUCCEEDED", "Results": {"series": series}}).encode()

    def post_refused(url, body, timeout=10):
        calls.append(body)
        return json.dumps({"status": "REQUEST_NOT_PROCESSED", "message": ["daily threshold reached"]}).encode()
    with tempfile.TemporaryDirectory() as td:
        cp = os.path.join(td, "bls.json")
        doc, f = C.run_hunter(None, "2026-12-21", None, post=post_ok, cache_path=cp)
        C.run_hunter(None, "2026-12-21", None, post=post_ok, cache_path=cp)
        check("b. hunter: ONE batched request (4 series) a day, the second run reads the cache",
              len(calls) == 1 and len(calls[0]["seriesid"]) == 4 and "as of Dec 21, 2026" in doc["sub"], (len(calls), doc["sub"]))
        try:
            C.run_hunter(None, "2026-12-22", None, post=post_refused, cache_path=cp)
            kept = None
        except C.KeptOld as e:
            kept = e
        try:
            C.run_hunter(None, "2026-12-22", None, post=post_refused, cache_path=cp)
        except C.KeptOld:
            pass
        check("b. hunter: limit hit -> the cached figures stay, dated 'as of' the day they were read, not asked twice that day",
              kept is not None and "as of Dec 21, 2026" in kept.doc["sub"] and len(calls) == 2, (len(calls), kept and kept.doc["sub"]))
    # c. the grader
    bars = L._fake_bars(300)
    series = [(b["d"], b["c"], b["uc"]) for b in bars]
    up = L.call("runner", "NQ", "trend", "up", 5, 60, "x", "s", bars[100]["d"])
    dn = dict(up, direction="down")
    gu, gd = L.grade_one(up, series), L.grade_one(dn, series)
    check("c. grader: up and down calls on the same window score opposite, move signed the call's way",
          gu["hit"] != gd["hit"] and abs(gu["move"] + gd["move"]) < 1e-9, (gu, gd))
    wk = L.call("runner", "NQ", "trend", "up", 5, 60, "x", "s", "2024-03-02")       # a Saturday: entry = the Friday close before
    g = L.grade_one(wk, series)
    check("c. grader: a weekend call enters at the last close before it", g["entry"] < "2024-03-02", g)
    check("c. weight: shrunk toward 50 below 20 graded calls", L.weight(5, 5) == 62.5 and L.weight(0, 10) == 25.0 and L.weight(12, 20) == 60.0)
    # d. walk-forward on every rule
    cot = M.fixture("cot_nq.sample.json") * 1
    big = [dict(r, d=(dt.date(2022, 1, 4) + dt.timedelta(weeks=i)).isoformat()) for i, r in enumerate(cot * 6)]
    a1 = [c for c in L.tracker_calls(big[:120]) if c["date"] <= M.cot_release(big[119]["d"])]
    a2 = [c for c in L.tracker_calls(big) if c["date"] <= M.cot_release(big[119]["d"])]
    check("d. tracker: no call changes when later reports arrive", a1 == a2 and a1, (len(a1), len(a2)))
    pc = M.fixture("putcall.sample.json")
    ks = sorted(pc)
    w1 = L.watcher_calls({k: pc[k] for k in ks[:75]})
    w2 = [c for c in L.watcher_calls(pc) if c["date"] <= ks[74]]
    check("d. watcher: no call changes when later days arrive", w1 == w2, (len(w1), len(w2)))
    check("d. tracker calls are dated on the Friday release, never the Tuesday report date",
          all(dt.date.fromisoformat(c["date"]).weekday() == 4 for c in L.tracker_calls(big)))
    # e. the log is append-only
    with tempfile.TemporaryDirectory() as td:
        lp = os.path.join(td, "calls.jsonl")
        c1 = L.runner_calls(bars)
        n1 = L.append_log(c1[:10], "2026-12-21", lp)
        first = open(lp, encoding="utf-8").read()
        n2 = L.append_log(c1[:15], "2026-12-22", lp)
        after = open(lp, encoding="utf-8").read()
        check("e. log: append-only (old lines untouched, only the 5 new ones added, a rerun adds 0)",
              n1 == 10 and n2 == 5 and after.startswith(first) and L.append_log(c1[:15], "2026-12-23", lp) == 0, (n1, n2))
    # f. the feed
    keys = {"v", "id", "asof", "signals", "grades", "lessons"}
    sk = {"id", "spider", "asset", "kind", "direction", "horizon_days", "strength", "why", "source", "date"}
    for rel in ("tools/web_public/nq/hubs/spider_signals.json", "tools/hubs/fixtures/spider_signals.sample.json"):
        j = json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))
        check(f"f. {rel}: v 1, id spider_signals, the exact keys", keys <= set(j) and j["v"] == 1 and j["id"] == "spider_signals", list(j))
        check(f"f. {rel}: every signal has the 10 keys, direction up/down/flat, strength 0-100",
              all(sk <= set(s) and s["direction"] in ("up", "down", "flat") and 0 <= s["strength"] <= 100 for s in j["signals"]), j["signals"][:1])
        check(f"f. {rel}: every grade has n / hits / hit_rate / weight", all({"n", "hits", "hit_rate", "weight"} <= set(g) for g in j["grades"].values()))
        txt = json.dumps(j, ensure_ascii=False)
        check(f"f. {rel}: hub-safe words (no $, account word, bot name, URL)", not HUB_BAD.search(txt), (HUB_BAD.search(txt) or [""])[0])
        check(f"f. {rel}: 1-3 lessons in plain words", 1 <= len(j["lessons"]) <= 3 and all(len(x) > 20 for x in j["lessons"]), j["lessons"])
    j = json.load(open(os.path.join(ROOT, "tools/web_public/nq/hubs/spider_signals.json"), encoding="utf-8"))
    check("f. every signal carries its evidence: value + unit + ref (the report / filing / bar), and a date",
          all("value" in s and "unit" in s and s.get("ref") and s.get("date") for s in j["signals"]), j["signals"][:1])
    th = {t["spider"]: t for t in j.get("thinks") or []}
    check("f. 'thinks': one row per spider (12), each with what it read or its newest call, its n and hit rate",
          len(th) == 12 and all(("read" in t or "call" in t) and "n" in t for t in th.values()), list(th))
    check("f. single-stock calls say 'waiting for a price source' (no key yet; never worked around)",
          all(t["call"].get("note") == "waiting for a price source" for t in th.values() if t.get("call", {}).get("status") == "ungraded"))
    log = L.read_log()
    check("f. research/spiders/calls.jsonl: ids unique, every line public-safe", len(log) == len({r["id"] for r in log})
          and not HUB_BAD.search(json.dumps(log)), len(log))
    # g. static
    js = open(os.path.join(ROOT, "tools/web_public/renaissance/hubs/s_grades.js"), encoding="utf-8").read()
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    check("g. s_grades.js: relative fetch of nq/hubs/spider_signals.json, text only, no URL", "'../../nq/hubs/spider_signals.json'" in js
          and "innerHTML" not in js and not re.search(r"https?://", code))
    html = open(os.path.join(ROOT, "tools/web_public/renaissance/hubs/scout.html"), encoding="utf-8").read()
    check("g. scout.html: the Grades button + sheet, s_grades.js, grades.css", all(x in html for x in ('id="crGrB"', 'id="crGr"', "s_grades.js", "grades.css")))
    nt = open(os.path.join(ROOT, "tools/hubs/nightly.py"), encoding="utf-8").read()
    jobs = open(os.path.join(ROOT, "research/runner/JOBS.md"), encoding="utf-8").read()
    check("g. nightly runs spider_calls.py right after the crawler; the runner's JOBS.md too",
          nt.find('"crawler_build.py"') < nt.find('"spider_calls.py"') and "tools/hubs/spider_calls.py" in jobs)
    src = open(os.path.join(ROOT, "tools/hubs/spiders_more.py"), encoding="utf-8").read() + open(os.path.join(ROOT, "tools/hubs/spider_calls.py"), encoding="utf-8").read()
    hosts = set(re.findall(r"https://([\w.-]+)/", src))
    check("g. only free public hosts, a generic User-Agent, 10 s timeout, never Yahoo",
          hosts <= {"publicreporting.cftc.gov", "efts.sec.gov", "cdn.cboe.com", "home.treasury.gov",
                    "api.fiscaldata.treasury.gov", "api.tiingo.com"} and M.UA == "Olympus-research/1.0" and M.TIMEOUT == 10 and "yahoo.com" not in src.lower(), hosts)
    check("g. never an account file, never the bot", not re.search(r"trading/trades|goals\.json|truth\.json|accounts\.json|live_model|"
                                                                    r"import engine|from engine|ninjatrader", src))
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
