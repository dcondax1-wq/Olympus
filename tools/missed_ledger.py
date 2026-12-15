"""MISSED-SIGNAL LEDGER (night-1215-missedledger, 2026-12-15): where the money goes between the backtest and the live accounts.
READ ONLY RESEARCH: never trades, routes, sizes, arms or edits live code / live_model*.json. Nightly-runnable.

Every backtest signal of LIT and ATLAS since 2026-10-19 (the twins on the repo's futures bars: tools/livegap.lit_twin = engine/lit
with the live params, tools/money_audit.atlas_twin = engine/second's 3 members) gets ONE row per lane that should have traded it,
with what happened live and, when it was not taken, WHY, plus its $ = the backtest result at the lane's live size (costs in):

  taken          a live row of that lane within 10 min, same side (trades.json, data/pc_days, saved PC posts, the feed archive,
                 or the stored day-folder audits: research/livegap/daily.json, research/missed-audit-2026-12-01/rows.json)
  pc_off         PC / bot off, frozen or silent (tools/livegap.PC_GAPS windows)
  not_armed      the bot ran but the lane was not armed / re-set up by hand
  platform_bug   NinjaTrader refused the order (account Name bug) or a stuck / torn record held the lane
  late_hold      seen too late after the bar opened and not chased (account_b MAX_AGE_S, live.LIT_MAX_LATE_S): PC records only
  rule_block     by design: one position at a time, size 0 by the lane's rule, day limits, room, news, hedge guard
  data_gap       bot / data-feed gap, NinjaTrader closed
  not_live_yet   the lane was not switched on yet (ATLAS before Nov 6)
  unseen         after the newest live ledger the cloud has: not a proven miss
  unknown        no record says either way (the honest default)

$ sign: + = money the miss left on the table (the twin made it), - = a loser the miss dodged. Sums by cause and by ISO week.
The headline is per SIGNAL on its main lane (LIT -> the 50K, ATLAS -> its own 25K); the other lanes (combo, 25K #2, Rapids) are
listed and summed separately. No account ids anywhere: lane names only. Hidden lanes are never read.

    python -X utf8 tools/missed_ledger.py                     # -> research/missedledger/ledger.json + tools/web_public/nq/missed_ledger.json
    python -X utf8 tools/missed_ledger.py --rates             # + the 2026 backtest signal rate per week (ATLAS month by month, ~1 min)
    python -X utf8 tools/missed_ledger.py --twins F           # reuse saved twins {lit, sess, atlas} (tests / quick re-runs)
    python -X utf8 tools/missed_ledger.py --feed-dir D        # + the feed archive (tools/feed_archive.py day files; private repo / PC)
    python -X utf8 tools/missed_ledger.py --print             # print only, write nothing
Re-run after tools/data_pull.py --latest lands data/pc_days/: the day folders turn "unknown" / "unseen" rows into real causes.
Tests: python -X utf8 -m tests.test_missed_ledger
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import gzip
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "research", "missedledger", "ledger.json")
WEB = os.path.join(ROOT, "tools", "web_public", "nq", "missed_ledger.json")
SINCE = "2026-10-19"
MATCH_S = 600
MAIN = {"LIT": ("LIT", "z50k"), "ATLAS": ("ATLAS", "atlas25")}       # the signal's main lane
LANE_NAME = {("LIT", "z50k"): "LIT on the 50K", ("LIT", "z25k2"): "LIT on the 25K #2", ("LIT", "rapid25k"): "LIT on Rapid #1",
             ("LIT", "rapid2_25k"): "LIT on Rapid #2", ("LIT", "rapid3_25k"): "LIT on Rapid #3", ("ATLAS", "atlas25"): "ATLAS 25K",
             ("ATLAS", "rapid25k"): "ATLAS on Rapid #1", ("ATLAS", "rapid2_25k"): "ATLAS on Rapid #2",
             ("ATLAS", "rapid3_25k"): "ATLAS on Rapid #3", ("ATLAS combo", "z50k"): "ATLAS combo on the 50K",
             ("ATLAS combo", "z25k2"): "ATLAS combo on the 25K #2"}
CAUSES = {
    "taken": "taken",
    "pc_off": "PC / bot off, frozen or silent",
    "not_armed": "bot not armed",
    "platform_bug": "platform bug (refused order / stuck record)",
    "late_hold": "late hold (seen too late, not chased)",
    "rule_block": "rule block by design (one position / size 0 / limits)",
    "data_gap": "bot / data feed gap",
    "not_live_yet": "lane not switched on yet",
    "unseen": "no live record in the cloud yet",
    "unknown": "unknown (no record either way)",
}
MISS = ("pc_off", "not_armed", "platform_bug", "late_hold", "data_gap", "unknown")   # real misses (not by design, not unproven)
# free text (PC records, audits) -> cause; first match wins, so the specific ones come first
TEXT_RULES = (
    ("late_hold", r"not chasing|not probed|\blate:|seen \d+ s after|first checked \d+ s"),
    ("platform_bug", r"refused|startup disarmed|torn|stuck|corrupt|state file|bracket leg lost|hand close not booked"),
    ("pc_off", r"\bpc (bot )?(is )?off\b|bot off|froze|frozen|offline|no heartbeat|no uptime|restarting|bot stopped|silent"),
    ("not_armed", r"not armed|disarmed|re-?armed|\bpaused\b|entries? (are )?off|not switched on"),
    ("rule_block", r"one position|size 0|sizing 0|best-day|no room|daily loss|\bdll\b|\bmll\b|too small|news|hedge|opposite side|"
                   r"max \d+ trades|day limit|room left|by rule|by design"),
    ("data_gap", r"feed stale|stale feed|no bars|feed gap|ninjatrader (is )?(down|closed)|data feed"),
)
HIDDEN = ("blitz", "acct_c")


def scrub(text: str) -> str:
    """No account ids in the output: '...6018', bare 4-12 digit runs next to account words, e-mails."""
    s = re.sub(r"\.\.\.\s?\d{3,}", "...####", str(text or ""))
    s = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<e-mail>", s)
    return re.sub(r"(?i)((?:acct|account|eval|funded)[\w.]*?[ _.-]?)\d{4,12}\b", r"\1####", s)


def classify(text: str, default: str = "unknown") -> str:
    s = str(text or "").lower()
    for cause, rx in TEXT_RULES:
        if re.search(rx, s):
            return cause
    return default


def week_of(day: str) -> str:
    d = dt.date.fromisoformat(day)
    return (d - dt.timedelta(days=d.weekday())).isoformat()


# ------------------------------------------------------------------------------------------------------------ live evidence
def _key(r):
    from tools import livegap as G
    return G.key_of(r)


def live_rows(feed_dir: str | None = None) -> list:
    """[{acct, bot, entry_t, dir, q, usd, src}] from every live source in the repo (+ the feed archive / day folders when present)."""
    out = []
    T = json.load(open(os.path.join(ROOT, "tools", "web_public", "trading", "trades.json"), encoding="utf-8"))
    for t in T.get("trades") or []:
        if t.get("src") != "live" or str(t.get("bot", "")).lower() in HIDDEN:
            continue
        out.append({"acct": _key(t), "bot": str(t.get("bot") or "").upper() or None, "entry_t": int(t["t"]),
                    "dir": 1 if t["side"] == "LONG" else -1, "q": t.get("q"), "usd": t.get("usd"), "k": t.get("k"), "src": "trades.json"})
    for p in sorted(glob.glob(os.path.join(ROOT, "research", "livegap", "feed_at_*.json"))):
        try:
            F = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        for r in F.get("rows") or []:
            out.append({"acct": _key(r), "bot": None, "entry_t": int(r["t"]), "dir": 1 if r.get("side") == "LONG" else -1,
                        "q": r.get("q"), "usd": r.get("usd"), "src": os.path.relpath(p, ROOT)})
    try:                                    # data/pc_days (gitignored; present after tools/data_pull.py --latest)
        from tools import money_audit as M
        out += [r for r in M.live_rows(None) if str(r.get("src", "")).startswith("pc_days")]
    except Exception:
        pass
    for post in feed_posts(feed_dir):
        at = post.get("at") or (post.get("x") or {}).get("at")
        if not isinstance(at, dict):
            continue
        for a in at.get("a") or []:
            ak = _key({"acct": a.get("id")}) or a.get("id")
            for tr in a.get("tr") or []:
                try:
                    out.append({"acct": ak, "bot": None, "entry_t": int(tr[0]), "dir": int(tr[2]), "q": tr[3], "usd": tr[8],
                                "src": "feed archive"})
                except Exception:
                    continue
    seen, uniq = set(), []
    for r in out:
        k = (r["acct"], r["entry_t"], r["dir"])
        if r["acct"] and k not in seen:
            seen.add(k)
            uniq.append(r)
    return uniq


def feed_posts(feed_dir: str | None):
    """The archived PC status posts (tools/feed_archive.py day files), one dict per post; nothing when the folder is absent."""
    if not feed_dir or not os.path.isdir(feed_dir):
        return
    for p in sorted(glob.glob(os.path.join(feed_dir, "????-??-??.jsonl.gz"))):
        try:
            for line in gzip.open(p, "rt", encoding="utf-8"):
                try:
                    post = json.loads(line)
                except Exception:
                    continue
                msg = post.get("message") if isinstance(post.get("message"), str) else None
                if msg:
                    try:
                        post = {**post, **json.loads(msg)}
                    except Exception:
                        pass
                yield post
        except Exception:
            continue


def pc_texts(feed_dir: str | None = None) -> list:
    """[(t, text)]: the PC's own words about held / skipped entries (day folders: gaps.json not_routed, thoughts, decisions;
    the feed archive's hold lines). Only read for causes, never for trades."""
    out = []
    for d in sorted(glob.glob(os.path.join(ROOT, "data", "pc_days", "????-??-??"))):
        try:
            g = json.load(open(os.path.join(d, "gaps.json"), encoding="utf-8"))
            out += [(int(x.get("t") or 0), str(x.get("text") or "")) for x in g.get("not_routed") or [] if isinstance(x, dict)]
        except Exception:
            pass
        for name in ("thoughts.jsonl.gz", "decisions.jsonl.gz"):
            p = os.path.join(d, name)
            if not os.path.exists(p):
                continue
            try:
                for line in gzip.open(p, "rt", encoding="utf-8"):
                    try:
                        r = json.loads(line)
                    except Exception:
                        continue
                    if str(r.get("bot", "")).lower() in HIDDEN:
                        continue
                    t = r.get("t") or r.get("time") or r.get("ts")
                    txt = r.get("text") or r.get("why") or r.get("reason") or ""
                    if t and txt:
                        out.append((int(float(t)), f"{r.get('bot') or ''} {txt}"))
            except Exception:
                continue
    for post in feed_posts(feed_dir):
        t = int(post.get("time") or 0)
        s = json.dumps(post, default=str)
        for m in re.finditer(r"[^\"]{0,80}(not chasing|not probed|late: [^\"]{0,120})", s):
            out.append((t, m.group(0)))
    return out


def stored_audits() -> dict:
    """(acct, day, HH:MM) -> (status, cause, text, live_usd) from the day-folder audits stored in the repo (built where the PC's
    day folders were pulled): research/missed-audit-2026-12-01/rows.json and research/livegap/daily.json (newest wins)."""
    out = {}
    p = os.path.join(ROOT, "research", "missed-audit-2026-12-01", "rows.json")
    if os.path.exists(p):
        for r in json.load(open(p, encoding="utf-8")).get("rows") or []:
            k = (r.get("acct"), r.get("day"), str(r.get("when", ""))[-5:])
            kind = r.get("kind")
            if kind in ("IDENTICAL", "TRADED", "SLIPPED", "SIZE"):
                out[k] = ("taken", None, f"traded ({r.get('live_src') or 'day folder'})", r.get("live_usd"))
            elif kind in ("BY RULE", "BY DESIGN"):
                out[k] = ("by_rule", "rule_block", f"{r.get('cause')}: {r.get('evidence', '')}"[:240], None)
            elif kind == "MISSED":
                txt = f"{r.get('bucket')} | {r.get('cause')} | {r.get('evidence', '')}"
                out[k] = ("missed", classify(txt), txt[:300], 0.0)
    p = os.path.join(ROOT, "research", "livegap", "daily.json")
    if os.path.exists(p):
        for row in json.load(open(p, encoding="utf-8")).get("rows") or []:
            for x in row.get("diffs") or []:
                k = (x.get("account"), x.get("day"), str(x.get("when", ""))[-5:])
                kind, det = x.get("kind"), str(x.get("detail") or "")
                if kind in ("SLIPPED", "SIZE", "SIZE_TWIN", "COMBO"):
                    m = re.search(r"live \$(-?[\d,.]+)", det)
                    out[k] = ("taken", None, f"traded ({kind.lower()}): {det}"[:240],
                              float(m.group(1).replace(",", "")) if m else (x.get("usd") if kind == "COMBO" else None))
                elif kind == "UNSEEN":
                    if "evidence: TRADED" in det:
                        m = re.search(r"\+\$([\d,]+)", det)
                        out[k] = ("taken", None, det.split("evidence: ", 1)[-1][:240],
                                  float(m.group(1).replace(",", "")) if m else None)
                    elif k not in out:
                        out[k] = ("missed", "unseen", det[:240], 0.0)
                elif kind == "ONE_POSITION":
                    out[k] = ("by_rule", "rule_block", det[:240], None)
                elif kind == "MISSED" and (k not in out or out[k][0] != "taken"):
                    c = classify(det)
                    if c == "unknown" and "no live row in data/pc_days" in det:
                        det += " (the day folder was pulled and has no row: a real miss, cause not recorded)"
                    out[k] = ("missed", c, det[:300], 0.0)
    return out


# ------------------------------------------------------------------------------------------------------------ the ledger
def build(twins: dict | None = None, feed_dir: str | None = None) -> dict:
    from tools import livegap as G
    from tools import money_audit as M
    if twins is None:
        lit, sess = G.lit_twin(since=SINCE)
        atl = M.atlas_twin(since=SINCE)
        twins = {"lit": lit, "sess": sess, "atlas": atl}
    A = M.audit(None, json.loads(json.dumps(twins, default=str)))      # lanes, lane sizes, twin $, the PC gap windows
    lives = live_rows(feed_dir)
    atl_t = [int(t["entry_t"]) for t in twins["atlas"]]
    for lv in lives:                                  # a combo-lane trade on a LIT account is booked under bot LIT: it is ATLAS's
        if lv.get("bot") == "LIT" and lv["acct"] in ("z50k", "z25k2") and any(abs(lv["entry_t"] - x) <= 60 for x in atl_t):
            lv["bot"] = "ATLAS"
    texts = pc_texts(feed_dir)
    stored = stored_audits()
    last_live = max([dt.datetime.fromtimestamp(r["entry_t"], G.ET).date().isoformat() for r in lives if r.get("entry_t")] +
                    [r.get("last_day") or "" for r in [_daily_meta()]])
    rows = []
    for r in A["rows"]:
        if r.get("lane") == "PC log":
            continue
        bot = "LIT" if r["lane"] == "LIT" else "ATLAS"
        lane = (r["lane"], r["acct"])
        row = {"bot": bot, "member": r.get("member"), "lane": LANE_NAME.get(lane, f"{r['lane']} {r['acct']}"),
               "main": MAIN[bot] == lane, "day": r["day"], "week": week_of(r["day"]), "when": r["when"], "entry_t": r["entry_t"],
               "side": r["side"], "twin_exit": r.get("twin_exit"), "twin_r": r.get("twin_r"), "qty": r.get("lane_qty"),
               "twin_usd": r.get("twin_usd"), **({"size_estimate": True} if r.get("size_estimate") else {})}
        if row["twin_usd"] is None and row["qty"] is None and bot == "ATLAS" and r["acct"] == "atlas25":
            row.update(qty=M.B_EST_Q, twin_usd=M.usd_of(_twin(twins, r), M.B_EST_Q), size_estimate=True)
        status, cause, ev, live_usd = judge(r, bot, lives, texts, stored, last_live)
        row.update(status=status, cause=cause, why=CAUSES[cause] if cause else "taken", evidence=scrub(ev), live_usd=live_usd)
        tw = float(row["twin_usd"] or 0.0)
        row["missed_usd"] = round(tw, 2) if status != "taken" and cause != "rule_block" and row.get("qty") else 0.0
        row["rule_usd"] = round(tw, 2) if cause == "rule_block" and row.get("qty") else 0.0
        if status == "taken" and live_usd is not None and row.get("qty"):
            row["slip_usd"] = round(float(live_usd) - tw, 2)
        rows.append(row)
    rows.sort(key=lambda x: (x["entry_t"], not x["main"], x["lane"]))
    S = summarize(rows, twins["sess"][-1])
    return {"made": dt.datetime.now(G.ET).strftime("%Y-%m-%d %H:%M ET"), "since": SINCE, "bars_to": twins["sess"][-1],
            "live_ledger_to": last_live, "pc_days": len(glob.glob(os.path.join(ROOT, "data", "pc_days", "????-??-??"))),
            "feed_archive": bool(feed_dir and os.path.isdir(feed_dir)), "causes": CAUSES, "rows": rows, **S}


def _daily_meta() -> dict:
    try:
        d = json.load(open(os.path.join(ROOT, "research", "livegap", "daily.json"), encoding="utf-8"))
        return {"last_day": d.get("last_day")}
    except Exception:
        return {}


def _twin(twins, r):
    for t in twins["atlas"] + twins["lit"]:
        if int(t["entry_t"]) == int(r["entry_t"]):
            return t
    return {"r": 0, "risk": 0}


def judge(r, bot, lives, texts, stored, last_live):
    """-> (status, cause, evidence, live_usd) for one lane x signal."""
    acct, t0, d = r["acct"], int(r["entry_t"]), 1 if r["side"] == "LONG" else -1
    for lv in lives:
        if lv["acct"] != acct or abs(int(lv["entry_t"]) - t0) > MATCH_S or lv["dir"] != d:
            continue
        if lv.get("bot") and lv["bot"] != bot:
            continue
        how = f", exit {str(lv['k']).strip()}" if lv.get("k") else ""
        return "taken", None, f"live row ({lv['src']}): {lv.get('q')} micros, ${lv.get('usd')}{how}", lv.get("usd")
    st = stored.get((acct, r["day"], str(r["when"])[-5:]))
    if st and st[0] == "taken":
        return "taken", None, st[2], st[3]
    kind, mc, ev = r.get("kind"), str(r.get("cause") or ""), str(r.get("evidence") or "")
    if kind == "NOT LIVE":
        return "missed", "not_live_yet", ev[:240], 0.0
    if kind == "BY DESIGN":
        if r["lane"] == "LIT" and acct != "z50k":
            return "missed", "unknown", "LIT on this lane is not sized by the replay and no live row: not measured", 0.0
        return "by_rule", "rule_block", f"{mc}: {ev}"[:240], None
    if st:                                            # the stored day-folder audit is more specific than a window
        return ("by_rule" if st[1] == "rule_block" else "missed"), st[1], st[2], 0.0
    if kind == "MISSED" and not mc.startswith("no live row"):
        txt = f"{mc} | {ev}"
        c = classify(txt, "data_gap" if "gap" in mc else "unknown")
        if mc.startswith("PC bot off"):
            c = "pc_off"
        return "missed", c, txt[:300], 0.0
    hits = [(tt, x) for tt, x in texts if t0 - 120 <= tt <= t0 + 1200 and classify(x) != "unknown"]
    if hits:
        tt, x = min(hits, key=lambda h: abs(h[0] - t0))
        c = classify(x)
        return ("by_rule" if c == "rule_block" else "missed"), c, f"the PC's own record: {x[:240]}", 0.0
    if r["day"] > (last_live or ""):
        return "missed", "unseen", f"after the newest live ledger in the cloud ({last_live}): not a proven miss", 0.0
    return "missed", "unknown", "no live row and no record of why (the PC's day folder for this day is not in the cloud)", 0.0


def summarize(rows, bars_to: str | None = None) -> dict:
    def agg(rs):
        by = collections.OrderedDict((c, {"n": 0, "usd": 0.0, "left": 0.0, "dodged": 0.0}) for c in CAUSES)
        for x in rs:
            c = x["cause"] or "taken"
            v = x["missed_usd"] if c != "rule_block" else x["rule_usd"]
            if c == "taken":
                v = float(x.get("live_usd") or 0.0)
            b = by[c]
            b["n"] += 1
            b["usd"] = round(b["usd"] + v, 2)
            if c != "taken":
                b["left" if v > 0 else "dodged"] = round(b["left" if v > 0 else "dodged"] + v, 2)
        return {k: v for k, v in by.items() if v["n"]}
    main = [x for x in rows if x["main"]]
    weeks = collections.OrderedDict()
    w0, w1 = week_of(SINCE), week_of(bars_to or max([x["day"] for x in main] or [SINCE]))
    while w0 <= w1:                                   # every week, also the ones with no backtest signal
        weeks[w0] = {"signals": 0, "taken": 0, "missed_usd": 0.0, "by_cause": collections.Counter(),
                     "usd_by_cause": collections.defaultdict(float)}
        w0 = (dt.date.fromisoformat(w0) + dt.timedelta(days=7)).isoformat()
    for x in main:
        w = weeks.setdefault(x["week"], {"signals": 0, "taken": 0, "missed_usd": 0.0, "by_cause": collections.Counter(),
                                         "usd_by_cause": collections.defaultdict(float)})
        w["signals"] += 1
        w["taken"] += x["status"] == "taken"
        if x["status"] != "taken":
            w["by_cause"][x["cause"]] += 1
            w["usd_by_cause"][x["cause"]] = round(w["usd_by_cause"][x["cause"]] + (x["missed_usd"] or x["rule_usd"]), 2)
            if x["cause"] in MISS:
                w["missed_usd"] = round(w["missed_usd"] + x["missed_usd"], 2)
    for w in weeks.values():
        w["by_cause"], w["usd_by_cause"] = dict(w["by_cause"]), dict(w["usd_by_cause"])
    miss = [x for x in main if x["cause"] in MISS]
    gap = collections.defaultdict(lambda: {"n": 0, "usd": 0.0})     # taken trades: live minus the twin at the lane's size
    for x in rows:
        if x["status"] == "taken" and x.get("slip_usd") is not None:
            k = ("hand close / moved stop" if re.search(r"HAND|MOVED|by hand|closed it", x["evidence"], re.I) else "fills / size")
            k = ("main " if x["main"] else "other lanes ") + k
            gap[k]["n"] += 1
            gap[k]["usd"] = round(gap[k]["usd"] + x["slip_usd"], 2)
    return {"taken_gap": dict(gap), "main": {"signals": len(main), "taken": sum(x["status"] == "taken" for x in main), "by_cause": agg(main),
                     "real_miss_usd": round(sum(x["missed_usd"] for x in miss), 2),
                     "left_on_table": round(sum(x["missed_usd"] for x in miss if x["missed_usd"] > 0), 2),
                     "dodged": round(sum(x["missed_usd"] for x in miss if x["missed_usd"] < 0), 2)},
            "other_lanes": agg([x for x in rows if not x["main"]]), "weeks": weeks}


# ------------------------------------------------------------------------------------------------------------ rates
def rates() -> dict:
    """Backtest signals per week: 2026 Jan-Jun / Jul-Oct 18 / the live weeks (LIT one run; ATLAS month by month: engine/second.run
    returns a recent window only, so one long run under-counts)."""
    import pandas as pd
    from engine import second
    from tools import livegap as G
    lit, _ = G.lit_twin(since="2026-01-01")
    d5a = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    d1a = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    cfg, atl = second.load_cfg(), []
    end = dt.date.fromisoformat(max(t["day"] for t in lit)) + dt.timedelta(days=1)
    a = dt.date(2026, 1, 1)
    while a < end:
        b = min(dt.date(a.year + (a.month == 12), a.month % 12 + 1, 1), end)
        lo = int(dt.datetime.combine(a, dt.time(), G.ET).timestamp())
        hi = int(dt.datetime.combine(b, dt.time(), G.ET).timestamp())
        d5 = d5a[(d5a.time >= lo - 86400 * 45) & (d5a.time < hi)].reset_index(drop=True)
        d1 = d1a[(d1a.time >= lo - 86400 * 3) & (d1a.time < hi)].reset_index(drop=True)
        r = second.run(d5, one_min=d1, now=int(d5.time.max()) + 300, cfg=cfg, lit=[])
        for k in G.ATLAS_MEMBERS:
            for t in (r["strategies"].get(k) or {}).get("trades") or []:
                if a.isoformat() <= t["day"] < b.isoformat() and t.get("exit_kind") not in (None, "OPEN"):
                    atl.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"])})
        a = b
    atl.sort(key=lambda t: t["entry_t"])
    busy, kept = 0, []
    for t in atl:
        if t["entry_t"] >= busy:
            busy = t["exit_t"]
            kept.append(t)
    out = {}
    for name, f, z in (("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Oct 18", "2026-07-01", "2026-10-18"),
                       ("live weeks (Oct 19 on)", SINCE, end.isoformat())):
        wk = ((dt.date.fromisoformat(z) - dt.date.fromisoformat(f)).days + 1) / 7
        nl = sum(f <= t["day"] <= z for t in lit)
        na = sum(f <= t["day"] <= z for t in kept)
        out[name] = {"weeks": round(wk, 1), "lit": round(nl / wk, 2), "atlas": round(na / wk, 2), "total": round((nl + na) / wk, 2)}
    return out


def live_per_week() -> dict:
    """Unique live signals a week (any lane, LIT / ATLAS) from trades.json + the stored audits' traded rows."""
    T = json.load(open(os.path.join(ROOT, "tools", "web_public", "trading", "trades.json"), encoding="utf-8"))
    sig = set()
    for t in T.get("trades") or []:
        if t.get("src") == "live" and t.get("day", "") >= SINCE and str(t.get("bot", "")).lower() not in HIDDEN:
            sig.add((t["bot"], int(t["t"]) // 900))
    c = collections.Counter(week_of(dt.datetime.fromtimestamp(k[1] * 900).date().isoformat()) for k in sig)
    return dict(sorted(c.items()))


# ------------------------------------------------------------------------------------------------------------ output
def web_card(R: dict) -> dict:
    """The small file the dashboard reads (no evidence text, no ids)."""
    m = R["main"]
    keep = ("bot", "member", "lane", "day", "when", "side", "twin_exit", "twin_r", "qty", "twin_usd", "status", "cause", "missed_usd",
            "live_usd")
    return {"v": 1, "made": R["made"], "since": R["since"], "bars_to": R["bars_to"], "live_ledger_to": R["live_ledger_to"],
            "what": "Every backtest signal of LIT and ATLAS since Oct 19 on its main lane: taken live or not, why, and the backtest $ "
                    "at the live size (+ = left on the table, - = a loser dodged). Research only.",
            "causes": CAUSES, "signals": m["signals"], "taken": m["taken"], "real_miss_usd": m["real_miss_usd"],
            "left_on_table": m["left_on_table"], "dodged": m["dodged"], "by_cause": m["by_cause"], "weeks": R["weeks"],
            "taken_gap": R["taken_gap"], "live_per_week": R.get("live_per_week"), "rates": R.get("rates"), "rows": [{k: x.get(k) for k in keep} for x in R["rows"] if x["main"]]}


def report(R: dict) -> str:
    L = [f"MISSED-SIGNAL LEDGER since {R['since']} (bars to {R['bars_to']}, live ledger to {R['live_ledger_to']})"]
    m = R["main"]
    L.append(f"main lanes: {m['signals']} backtest signals, {m['taken']} taken; real misses net ${m['real_miss_usd']:+,.2f} "
             f"(left on table ${m['left_on_table']:,.2f}, dodged ${m['dodged']:,.2f})")
    for c, v in m["by_cause"].items():
        L.append(f"  {CAUSES[c]:52s} {v['n']:3d}  ${v['usd']:+10,.2f}")
    L.append("by week (Mon): signals / taken / real-miss $ / causes")
    for w, v in R["weeks"].items():
        L.append(f"  {w}  {v['signals']:2d} / {v['taken']:2d}  ${v['missed_usd']:+9,.2f}  {v['by_cause']}")
    L.append("signal rows (main lane):")
    for x in R["rows"]:
        if x["main"]:
            L.append(f"  {x['when']} {x['bot']:5s} {x['member']:4s} {x['side']:5s} {str(x['twin_exit']):7s} {float(x['twin_r'] or 0):+.2f}R "
                     f"q{x['qty']} ${float(x['twin_usd'] or 0):+8.2f} | {x['status']:7s} {x['cause'] or '':12s} {x['evidence'][:90]}")
    L.append("taken trades, live minus backtest: " + "; ".join(f"{k} {v['n']}: ${v['usd']:+,.2f}" for k, v in R["taken_gap"].items()))
    L.append("other lanes by cause:")
    for c, v in R["other_lanes"].items():
        L.append(f"  {CAUSES[c]:52s} {v['n']:3d}  ${v['usd']:+10,.2f}")
    if R.get("rates"):
        L.append("backtest signals a week: " + "; ".join(f"{k}: LIT {v['lit']} + ATLAS {v['atlas']} = {v['total']}"
                                                         for k, v in R["rates"].items()))
    return "\n".join(L)


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, default=str)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--twins", default=None)
    ap.add_argument("--feed-dir", default=os.path.join(ROOT, "research", "feed_archive"))
    ap.add_argument("--rates", action="store_true")
    ap.add_argument("--print", action="store_true", dest="dry")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--web", default=WEB)
    a = ap.parse_args()
    tw = json.load(open(a.twins, encoding="utf-8")) if a.twins else None
    R = build(tw, a.feed_dir)
    R["live_per_week"] = live_per_week()
    if a.rates:
        R["rates"] = rates()
    elif os.path.exists(a.out):                       # keep the last measured rates (they move slowly)
        try:
            R["rates"] = json.load(open(a.out, encoding="utf-8")).get("rates")
        except Exception:
            pass
    print(report(R))
    if not a.dry:
        _write(a.out, R)
        _write(a.web, web_card(R))
        print(f"-> {os.path.relpath(a.out, ROOT)} + {os.path.relpath(a.web, ROOT)}")


if __name__ == "__main__":
    main()
