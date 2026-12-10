"""AEGIS night 2026-12-10: the cross-lane summary.

One source for research/aegis/AEGIS_SUMMARY.md and tools/web_public/aegis/data/summary.json (lane "summary", the AEGIS
site contract). The words and $ below are copied from each lane's committed output (read-only: `git show <branch>:<path>`
while the lane branch exists, the landed file after). This script adds only each lane's commit + output time and checks the
contract plus the Audit page's limits (tools/web_public/aegis/researchcore.js normalize: 12 tables, 160-char cells, ...).
Nothing here is a new test.

    python -X utf8 research/aegis/build_summary.py [--status done|partial]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT_JSON = os.path.join(REPO, "tools", "web_public", "aegis", "data", "summary.json")
OUT_MD = os.path.join(HERE, "AEGIS_SUMMARY.md")
TIERS = ("evidence", "math", "hypothesis", "unverified")

# lane -> (branch, its site JSON or main doc, short title)
LANES = [
    ("autopsy", "night-aegis-autopsy", "tools/web_public/aegis/data/autopsy.json", "Dec 9 autopsy + MACD filters"),
    ("litbase", "night-aegis-litbase", "tools/web_public/aegis/data/litbase.json", "LIT baseline, slump, outages"),
    ("regime", "night-aegis-regime", "tools/web_public/aegis/data/regime.json", "Filter tests + ATLAS real slippage"),
    ("fleet", "night-aegis-fleet", "tools/web_public/aegis/data/fleet.json", "Fleet cash, caps, stress"),
    ("livegap", "night-livegap", "tools/web_public/aegis/data/livegap.json", "Live vs backtest"),
    ("health", "night-prometheus", "tools/web_public/aegis/data/health.json", "Strategy health"),
    ("brainacc", "night-prometheus", "tools/web_public/aegis/data/brainacc.json", "Market Brain accuracy"),
    ("athena", "night-athena", "tools/web_public/aegis/data/coverage.json", "Data coverage + market state"),
    ("chronos", "night-chronos", "docs/CHRONOS.md", "PC data archive (CHRONOS)"),
    ("argus", "night-argus", "docs/ARGUS.md", "PC health watch (ARGUS)"),
    ("shipfix", "night-shipfix", "tools/ship.py", "Ship fix"),
]

# ---------------------------------------------------------------- VITAL (max 7, ranked by $ a month / risk to the accounts)
VITAL = [
    {"what": "LIT's 2026 profit is mostly untested before 2026",
     "usd": "$3,008 of $3,685 a month",
     "why": "82% of LIT's 2026 edge comes from 1-minute entries, and 1-minute NQ bars exist only for 2026. On 5-minute bars the "
            "same rules made +$7,740 in 2026 (not +$42,120) and -$157 over 2021-25. LIT may be real or a 2026 fit; only older "
            "1-minute data can tell. Its live trades do match the backtest (4 of 4, all stops).",
     "tier": "evidence", "lane": "litbase",
     "action": "Owner hands step (3 on his list): free ~15 GB on the PC, then pull NQ 1-minute 2021-25 in NinjaTrader "
               "(litbase DATA_REQUEST.md). Claude then runs the fixed check."},
    {"what": "ATLAS in a bad market hits the whole fleet",
     "usd": "$2,975 -> $775 a month",
     "why": "If ATLAS trades like 2021-25 from tomorrow, the 5 accounts make $775 a month instead of $2,975, with about 8 "
            "blow-ups per 6 months; ATLAS on 1 account then makes $1,510. Switching now costs about $1,018 a month if the market "
            "stays Jul-Oct-like. Warning line: last 40 ATLAS trades below -1.58R (about -$474). Out of sample (Oct 17-Dec 9) it stayed "
            "quiet (lowest +9.5R; 22 trades, +25.9R). Uses today's ATLAS cost (item 4).",
     "tier": "evidence", "lane": "fleet",
     "action": "Claude does it: show the 40-trade ATLAS line in the PC's health post (watch only). 'ATLAS to 1 account when "
               "it fires' needs a pre-registered re-test first."},
    {"what": "The bot was down or frozen 12-17% of trading time",
     "usd": "about $1,704 a month",
     "why": "Oct 19-Dec 9, 02:00-15:30 ET: Nov 10-13 off, Dec 8 frozen 07:36-15:30. Dec 9 evening too: NinjaTrader closed "
            "and did not log back in (2h22m blind), then the price froze 20:43-22:35. In backtest money about $1,704 a month (range "
            "$1,129-$4,583); 95% is outages, not short blips. The misses so far dodged more losers than winners: luck, not a "
            "plan. ARGUS (landed) now names the cause.",
     "tier": "evidence", "lane": "litbase + argus",
     "action": "Owner hands step (1 on his list): NinjaTrader > Connections > Configure > the MFFU connection > tick "
               "'Connect on startup' (1 minute)."},
    {"what": "ATLAS's real entry cost decides if its history is a loss",
     "usd": "2021-25: -$77,290 or +$5,294",
     "why": "The backtest charges ATLAS 11 extra ticks per entry; its 9 real signals (Nov 6-Dec 2) cost +4.9 on average (median "
            "+2.25). At that cost ATLAS 2021-25 is about break-even (+$5,294) instead of -$77,290; break-even is about +5.7 "
            "ticks, and the 95% band (-1.8 to +11.6) still reaches -$37,458. The health lane's count matches tick for tick. "
            "2026 at the measured cost: +$75,179. Not settled on 9 signals.",
     "tier": "evidence", "lane": "regime",
     "action": "Claude does it: keep the live cost numbers unchanged; re-measure at 20 signals once the PC's fills reach "
               "the cloud (item 7)."},
    {"what": "One signal goes to all 5 accounts",
     "usd": "-$1,094 on Dec 9; -$2,482 on a bad day",
     "why": "Dec 9's real loss: -$1,094 on 5 accounts from 2 ATLAS signals (EMA 03:05 short -$764, MACD 09:30 short -$329). "
            "Both were valid strategy losses, not timing bugs: the bot's code on the PC's bars gives the same trades to the "
            "tick. Because the accounts take the same signals, 1 day in 20 the fleet loses about $2,482. All 10 fleet caps "
            "tested cut cash more than blow-ups ($375-$2,780 a month less).",
     "tier": "evidence", "lane": "autopsy + fleet",
     "action": "No change (tested tonight). Claude does it: log what a fleet cap would have done on each PC order, watch "
               "only, for 2 weeks."},
    {"what": "LIT's slump is real; its alarm says look closer",
     "usd": "-$1,382 in 10 trades",
     "why": "LIT's last 10 trades (Oct 17-Dec 3) lost $1,382 with no real winner, about a 4% chance for a healthy LIT; the last "
            "20 are still +$5,452. It is not a data effect: NQ ticks give the same trades (difference -$4). The 10-trade "
            "alarm is RED (look closer, not a stop). 'Probably broken' = the next 10 trades below -4.19R (about -$1,256); "
            "then pausing LIT is the owner's call.",
     "tier": "evidence", "lane": "litbase + athena + health",
     "action": "Claude does it: the LIT lines are on the health page now; re-grade after every PC push. Only the 'probably "
               "broken' line brings an owner yes/no."},
    {"what": "The cloud has seen nothing from the PC since Dec 3",
     "usd": "blocks items 2, 4 and 6",
     "why": "The cloud's newest bars and fills are from Dec 3: live checks (7 live signals, 10+ needed), the slippage re-count, "
            "the LIT lines, the brain's grading and the PC's tick archive (claimed ~300 days; the cloud has 53 order-flow "
            "days) all wait. The repo is public, so trades must not be pushed there. The PC had 1.5 GB free disk on Dec 1.",
     "tier": "evidence", "lane": "health + athena + chronos",
     "action": "Owner hands step (2 on his list): make the repo private and add it to the cloud environment; then the lead "
               "can switch the PC's data push on (one sign-in line)."},
]

SMALL_OWNER = [
    ["-$106.40 (1 of 18 eval trades)", "Eval sizing reads the bot's own book; when it lags NinjaTrader it can size 1 micro too big "
     "(25K #2, Dec 3). Size from fresh NinjaTrader cash when higher? It can only shrink a trade; 0 change today.", "evidence",
     "owner yes/no (4b on his list)"],
    ["2h22m blind (Dec 9)", "Let ARGUS reopen a closed NinjaTrader by itself, only when every account is flat with no working order?",
     "evidence", "owner yes/no (4a on his list)"],
    ["$0 real (phantom -$155)", "The never-bought Rapid #3 slot still gets orders (Dec 4, Dec 9), never filled: Remove it on "
     "/add-account/. A slot quarantine landed tonight (alert only).", "evidence", "owner hands step (5 on his list)"],
    ["+$7 to +$13 a month", "ATLAS's first payout stays at $1,350 (his rule); $1,600 would add only $7-$13 a month.", "math",
     "no answer needed"],
]

# ---------------------------------------------------------------- one table per lane: 2-4 rows, $ first
LANE_ROWS = {
    "autopsy": [
        ["-$1,094", "Dec 9 real loss on 5 accounts (EMA -$764, MACD -$329): both VALID strategy losses, not timing bugs; NinjaTrader agrees within $0.40", "evidence"],
        ["+$1,330", "Booked vs real: on Dec 1 the books showed $0.41, NinjaTrader +$1,330 (hand closes, fixed that evening); Dec 9 books -$1,189, real -$1,093", "evidence"],
        ["-$5,658 / -$3,129", "MACD filters on Jan-Jun 2026: skip sweeps over 2.5 ATR / require LIT's inducement; 'no 09:30 bar' never fires in 2026. 0 of 3 pass", "evidence"],
        ["-$155 (phantom)", "The never-bought Rapid #3 slot still gets orders (Dec 4, Dec 9), never filled; a slot quarantine landed tonight (alert only)", "evidence"],
    ],
    "litbase": [
        ["+$42,120 vs +$7,740", "LIT 2026 with 1m entries vs the same rules on 5m bars; 2021-25 on 5m: -$157 in 5 years. PROMISING BUT UNVALIDATED", "evidence"],
        ["~$1,704 a month", "Bot down or frozen 12-17% of session time Oct 19-Dec 9, in backtest money (range $1,129-$4,583); ~95% outages, not 5-minute blips", "math"],
        ["-$1,382", "Slump Oct 17-Dec 3: 10 trades, no real winner (4.1% chance); probably broken if the next 10 lose more than 4.19R (about $1,256)", "evidence"],
        ["-$1,094 (4 trades)", "LIT's real fills Oct 28-Dec 3: 4 LIT trades, all stops, -4.08R; each one matched its backtest twin", "evidence"],
    ],
    "regime": [
        ["-$77,290 -> +$5,294", "ATLAS 2021-25 at today's cost vs the measured +4.9 ticks (9 signals); break-even at +5.7 ticks; 2026 at the measured cost +$75,179", "evidence"],
        ["-$120,464", "Slippage is most of ATLAS's 2021-25 loss at today's cost (before costs +$66,928); 64% of the loss is on calm days (VIX under 15)", "evidence"],
        ["-$3,239", "ATLAS small-stop rule (skip or half size under 15-30 pt stops): the best variant still loses on Jan-Jun 2026. REJECT", "evidence"],
        ["-$1,627 / -$434", "LIT R01 on Jan-Jun / Jul-Dec 2026 (it fixes 2021-25 only); R02, news-day rules, ATLAS 09:30 skip: REJECT; R03 not enough data", "evidence"],
    ],
    "fleet": [
        ["$2,975 a month", "Your 5 accounts' cash after MFFU's split minus new eval fees, Jul-Oct-like ($5,302 Jan-Jun-like, -$108 2021-25-like), real PC floors", "evidence"],
        ["$674 / -$47", "Month 1 over the holidays (Dec 10-Jan 8), Jul-Oct-like / if the holiday weeks trade like 2021-25", "evidence"],
        ["-$375 to -$2,780 a month", "What each of the 10 fleet caps costs: 0 of 10 pass, keep today's sizing; worst fleet day (1 in 20) -$2,482", "evidence"],
        ["$775 a month", "If ATLAS trades like 2021-25 from tomorrow; its warning line stayed quiet out of sample (Oct 17-Dec 9: 22 trades, +25.9R)", "evidence"],
    ],
    "livegap": [
        ["+$1,014", "The Dec 2 'extra' trade was ATLAS's MACD signal on the 50K combo (3 micros), not a bug; the '+$338' was the 25K #2's row", "evidence"],
        ["$0", "No double-size bug: Dec 3's 2 micros on the 50K is exactly the sizing rule on its real balance", "math"],
        ["-$106.40", "1 of 18 eval trades was sized from a low book (25K #2, Dec 3); sizing from NinjaTrader cash would only shrink trades (owner yes/no)", "evidence"],
        ["-$244 / +$124", "Of 9 'missed' rows only 2 were real: Nov 27 stuck record (missed $243.75, fixed), Dec 8 freeze (dodged a $124 loser)", "evidence"],
    ],
    "health": [
        ["$8,283", "LIT backtest, last 40 signals (Aug 11-Dec 3): +0.57R a trade, PF 2.15; 6 warnings in all (small best-move, 1.5 signals a week)", "math"],
        ["-$1,382", "LIT 10-trade alarm RED: look closer, not a stop; the 'probably broken' line waits for the next 10 trades after Dec 3", "evidence"],
        ["88.2% / 37.9%", "50K eval pass chance within 6 months: normal (Jul-Oct-like) vs 2021-25-like market (fleet model)", "math"],
        ["-$241 / -$155", "Dec 9's two '50K LIT' losses were ATLAS (EMA, MACD); combo trades now keep their strategy label (PC fix landed tonight)", "evidence"],
    ],
    "brainacc": [
        ["-", "Market Brain live since Dec 2: 10 of 26 calls right (chance about 15): too few to judge (about 15 sessions needed)", "evidence"],
        ["-", "Replay Oct 1-Dec 1 (42 sessions): 66% right vs 55% by chance; day-plan yes/no 72% vs 56% for the usual answer (Jul-Nov)", "math"],
        ["-", "No up/down-day call: the other-markets lean is a coin flip (55%); the liquidity draw is no better than the nearest level", "evidence"],
    ],
    "athena": [
        ["-$4", "LIT's slump is REAL: bar stamps are right and NQ ticks give the same 5m trades (data effect -$4 of -$1,373)", "evidence"],
        ["-", "Since Oct 16 the cloud's 'NQ' bars are the PC's MNQ chart: within 1 tick of real NQ on 6.2% of bars, volume about 5x", "evidence"],
        ["+$5,877 / -$4,052", "LIT 2021-25 made money only when VIX was 25+ and lost below; 2026 earned below 25: not a filter", "hypothesis"],
        ["-", "Order flow in the cloud: 53 day files = 42 full sessions, not ~300 days; no NQ bars before Oct 18 2021", "evidence"],
    ],
    "chronos": [
        ["$0 (read-only)", "A checked archive of the PC's own bars, ticks and order book (bronze -> silver -> manifest); it never touches orders", "evidence"],
        ["1.5 GB free", "The PC had 1.5 GB free on Dec 1: the archive keeps bars only until 15 GB is free; ES trades are deleted after 3 days", "evidence"],
        ["4.4 GB a year", "Storage estimate for everything (plan 8.9 GB); bars alone about 25 MB a year (labelled estimate)", "math"],
    ],
    "argus": [
        ["2h22m blind (Dec 9)", "NinjaTrader closed at ~20:10 ET and did not log back in, then the price froze 20:43-22:35; ARGUS names the cause and when a restart is safe", "evidence"],
        ["$0 orders", "Watch only: never starts or stops a bot, never sends an order; reopening a closed NinjaTrader is OFF until the owner says yes", "evidence"],
        ["-", "The board now counts Zlarior's trades from LIT's own count, not the 50K's ATLAS combo rows", "evidence"],
    ],
    "shipfix": [
        ["$0", "ship.py stopped every ship (46 hidden-bot files looped); now rebuild -> hide -> check once, so nightly jobs keep their commits", "evidence"],
        ["$0", "--no-push for cloud jobs (13/13 tests)", "evidence"],
    ],
}

# ---------------------------------------------------------------- every REJECT verdict tonight
REJECTED = [
    ["regime", "LIT R01: skip when the target is over 1.5x the usual move left in the day", "REJECT", "Jan-Jun -$1,627, Jul-Dec -$434 (fixes 2021-25 +$5,405)"],
    ["regime", "LIT R02: skip against a clean 2-hour move", "REJECT", "fired 2 times in 641 trades, both full-target winners"],
    ["regime", "LIT R03: order-flow sweep exhaustion", "NOT ENOUGH DATA (leaning no)", "9 checkable trades, pattern 0 of 9; re-test on the PC's full order-flow year"],
    ["regime", "News-day rules (CPI / NFP / FOMC): no entries that day, or +/-30 min around the release", "REJECT", "ATLAS Jan-Jun -$4,714; LIT Jan-Jun -$6,788"],
    ["regime", "ATLAS: no entries 09:30-09:35 ET", "REJECT", "cuts one +$851 winner in 2026; cannot be measured in 2026"],
    ["regime", "ATLAS small-stop rule: skip or half size under 15 / 20 / 25 / 30 pt stops", "REJECT", "best Jan-Jun variant -$3,239; Holm 1.0"],
    ["autopsy", "MACD F1: no entry on the 09:30 cash-open bar", "ALREADY REJECTED", "never fires in 2026"],
    ["autopsy", "MACD F2: skip sweeps deeper than 2.5 ATR", "REJECT", "Jan-Jun -$5,658 (cuts the +$3,648 and +$3,543 shorts)"],
    ["autopsy", "MACD F3: require LIT's inducement on MACD's level", "REJECT", "Jan-Jun -$3,129; would not have skipped Dec 9"],
    ["fleet", "10 fleet caps (ATLAS $300 / $500 a signal, every signal $300 / $500, ATLAS on 1-3 accounts, staggering, half size under $500 / $800 room)", "REJECT (0 of 10)", "each -$375 to -$2,780 a month Jul-Oct-like"],
]


def sh(*args):
    try:
        return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:   # noqa: BLE001
        return ""


def lane_source(branch, path):
    """(output commit, output time, status, where): the lane branch while it exists, else the landed file in this checkout."""
    head = sh("rev-parse", "--verify", "-q", "--short=9", branch)
    if head:
        sha, raw, where = sh("log", "-1", "--format=%h", "--abbrev=9", branch, "--", path), sh("show", f"{branch}:{path}"), branch
    else:
        full = os.path.join(REPO, path)
        raw = open(full, encoding="utf-8").read() if os.path.exists(full) else ""
        sha, where = sh("log", "-1", "--format=%h", "--abbrev=9", "--", path), f"{branch} (landed)"
    when = sh("log", "-1", "--format=%cI", sha) if sha else ""
    gen, status = (when[:16].replace("T", " ") + " UTC") if when else "-", "-"
    if path.endswith(".json") and raw:
        try:
            d = json.loads(raw)
            gen, status = d.get("generated", gen)[:16].replace("T", " ") + " UTC", d.get("status", "-")
        except ValueError:
            pass
    return sha or "not found", gen, status, where


def build(status):
    now = dt.datetime.now(dt.timezone.utc)
    src = {k: lane_source(b, p) for k, b, p, _ in LANES}
    cards = [{"label": f"{i}. {v['what']}", "value": v["usd"], "note": f"{v['action']} ({v['tier']})",
              "level": "bad" if i <= 3 else "warn"} for i, v in enumerate(VITAL, 1)]
    tables = [{"title": f"{title} · {src[k][0]} · {src[k][1]}", "columns": ["$", "What we found", "Tier"], "rows": LANE_ROWS[k]}
              for k, _, _, title in LANES]
    tables.append({"title": "Rejected tonight (every REJECT verdict; live bots unchanged)",
                   "columns": ["Lane", "Idea", "Verdict", "$ / why"], "rows": REJECTED})
    findings = [{"text": f"{i}. {v['what']} ({v['usd']}): {v['why']}", "kind": v["tier"]} for i, v in enumerate(VITAL, 1)]
    findings.append({"text": "Nothing live was changed tonight by any AEGIS lane: no bot, sizing, cost or risk file. Every filter "
                             "and fleet cap tested was turned down or lacked data (10 lines in 'Rejected tonight').", "kind": "evidence"})
    nxt = [f"{i}. {v['action']}" for i, v in enumerate(VITAL, 1)]
    nxt += [f"{r[3]}: {r[1]}" for r in SMALL_OWNER[:3]]
    out = {
        "v": 1, "lane": "summary", "title": "AEGIS night summary (all lanes)",
        "generated": now.isoformat(timespec="seconds"), "status": status,
        "headline": ("No live change tonight. Biggest $ questions: LIT's 2026 profit rests on 1-minute entries never tested "
                     "before 2026 ($3,008 of $3,685 a month); ATLAS in a 2021-25-like market would cut the fleet from $2,975 "
                     "to $775 a month; the bot was down or frozen 12-17% of trading time (about $1,704 a month); and ATLAS's "
                     "real entry cost decides if its history is a loss."),
        "verdict": "NO LIVE CHANGE · owner: 4 hands steps + 2 yes/no (his list) · 9 rules + 10 caps turned down",
        "cards": cards, "tables": tables, "findings": findings, "next": nxt,
        "files": ["research/aegis/AEGIS_SUMMARY.md", "research/aegis/build_summary.py"],
    }
    check(out)
    return out, src


def check(d):
    assert set(d) == {"v", "lane", "title", "generated", "status", "headline", "verdict", "cards", "tables", "findings", "next", "files"}
    assert d["status"] in ("done", "partial", "insufficient_data") and len(VITAL) <= 7
    for key, rows in LANE_ROWS.items():
        assert 2 <= len(rows) <= 4 and all(r[2] in TIERS for r in rows), key
    # the Audit page's limits (researchcore.js normalize): nothing may be cut or dropped there
    assert len(d["headline"]) <= 400 and len(d["verdict"]) <= 120 and len(d["title"]) <= 120, (len(d["headline"]), len(d["verdict"]))
    assert len(d["cards"]) <= 24 and len(d["tables"]) <= 12 and len(d["findings"]) <= 60 and len(d["next"]) <= 20
    for c in d["cards"]:
        assert set(c) == {"label", "value", "note", "level"} and c["level"] in ("ok", "warn", "bad", "info")
        assert len(c["label"]) <= 60 and len(c["value"]) <= 60 and len(c["note"]) <= 220, c
    for t in d["tables"]:
        assert len(t["title"]) <= 100 and all(len(c) <= 40 for c in t["columns"]), t["title"]
        assert all(isinstance(x, str) and len(x) <= 160 for r in t["rows"] for x in r), [x for r in t["rows"] for x in r if len(x) > 160]
        assert all(len(r) == len(t["columns"]) for r in t["rows"]), t["title"]
    assert all(f["kind"] in TIERS and len(f["text"]) <= 500 for f in d["findings"]), [len(f["text"]) for f in d["findings"]]
    assert all(len(x) <= 300 for x in d["next"])
    s = json.dumps(d, ensure_ascii=False)
    assert len(s.encode()) < 200_000
    for bad in ("6017", "@", "demetrades"):          # no account ids, no e-mails, no old-repo owner
        assert bad not in s, bad


def table_md(t, level="###"):
    return [f"{level} {t['title']}", "", "| " + " | ".join(t["columns"]) + " |", "|" + "---|" * len(t["columns"])] + \
           ["| " + " | ".join(r) + " |" for r in t["rows"]] + [""]


def md(d, src):
    L = ["# AEGIS night summary, 2026-12-10 (all lanes)", "",
         f"Built {d['generated'][:16].replace('T', ' ')} UTC from each lane's committed output (read-only), by "
         "`python -X utf8 research/aegis/build_summary.py`. Site copy: `tools/web_public/aegis/data/summary.json` (Audit page).", "",
         f"**{d['headline']}**", "", f"Verdict: {d['verdict']}", "",
         "Tiers: **evidence** = counted on real data; **math** = follows from the numbers; **hypothesis** = a guess to test; "
         "**unverified** = rests on an assumption. Backtest $ are at each lane's stated size.", "",
         "## VITAL (ranked by $ a month or risk to the accounts)", ""]
    for i, v in enumerate(VITAL, 1):
        L += [f"{i}. **{v['what']}: {v['usd']}** ({v['tier']}; lane {v['lane']})  ", f"   {v['why']}  ", f"   **Action:** {v['action']}", ""]
    L += table_md({"title": "Small owner decisions (each under $110, or no answer needed)", "columns": ["$", "What", "Tier", "Who"],
                   "rows": SMALL_OWNER}, "##")
    L += ["## Lane by lane ($ first)", ""]
    for t in d["tables"][:-1]:
        L += table_md(t)
    L += table_md(d["tables"][-1], "##")
    L += table_md({"title": "Sources", "columns": ["Lane", "Read from", "Output commit", "Output time", "Status"],
                   "rows": [[k, src[k][3], src[k][0], src[k][1], src[k][2]] for k, _, _, _ in LANES]}, "##")
    L += ["Nothing in this summary is a new test: every number is copied from the lane named next to it. Live files "
          "(live_model*.json, engine/costs.py, sizing, risk limits) were not touched by any AEGIS lane.", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", default="done", choices=("done", "partial", "insufficient_data"))
    d, src = build(ap.parse_args().status)
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    s = json.dumps(d, indent=1, ensure_ascii=False)
    open(OUT_JSON, "w", encoding="utf-8").write(s + "\n")
    open(OUT_MD, "w", encoding="utf-8").write(md(d, src))
    print(OUT_JSON, len(s.encode()), "bytes;", OUT_MD)


if __name__ == "__main__":
    main()
