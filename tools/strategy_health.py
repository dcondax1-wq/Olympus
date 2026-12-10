"""ORACLE strategy health monitor (AEGIS Doc 1, LIT-R04): is each strategy still behaving like its backtest? WARNINGS ONLY.

Rules + thresholds are pre-registered in research/aegis/health/SPEC.md (committed before the first run; never tuned after).
Nothing here switches, sizes, arms or stops a bot; it never edits live_model*.json, second_model.json or an engine file.

    python -X utf8 tools/strategy_health.py            # -> tools/web_public/aegis/data/health.json (site, the JSON contract)
                                                       #    + research/aegis/health/health_full.json + HEALTH.md (write-up)
    python -X utf8 tools/strategy_health.py --print    # the plain table only, nothing written
    options: --out FILE (the site json), --research-dir DIR, --no-cache, --date YYYY-MM-DD

Strategies: LIT (Zlarior) and the ATLAS members EMA / MACD / S/R. Two streams each, the last 40 completed signals of each:
  backtest (shadow)  the registered baseline re-run on the newest bars in the repo (tools/prometheus_nightly.baseline_trades,
                     cached): every signal the rules gave, armed or not
  live               the broker fills the PC logged, from repo files only (tools/web_public/trading/trades.json src live,
                     data/pc_days via tools/live_trades.py, non-backtest rows of data/lit_journal.jsonl, board "trade" rows);
                     copies of one decision on several accounts = ONE signal ($ = fleet sum); a copy on a LIT account with an
                     ATLAS member's exact entry / stop / target is that member's signal (ATLAS runs on every account)
Six checks per stream (SPEC.md): expectancy < 0, realized PF < 1.0, entry latency > 1 bar vs the backtest twin (LIT 60 s on
1-minute-entry days, else 300 s), median MFE below the reference P25 of rolling-40 medians, signals a week in the last 40
sessions below the reference P10, live-vs-backtest deterioration (>= 5 pairs, mean live-twin R <= -0.25 and >= 60% worse).
MFE is measured the same way for both streams: the best excursion from the entry bar's open (1-minute bars where they
exist, else 5-minute) until the exit bar, divided by the stop distance, so a contract roll's price shift cannot fake it.

Also shown, never acted on (round 2, 2026-12-10):
  litbase lines   research/aegis/litbase/lines.json (the litbase lane, round 3 = its real shape): overall status / action /
                  probably_broken / say + lines[] {id (alarm_10, watch_20, confirm_30, broken_next10), n, red_below_r, amber_below_r,
                  red_below_usd, action, twin{trades, of, sum_r, net_usd, since, status}, live{...}}; RED / AMBER = warning,
                  OK = ok, PENDING = info; skipped quietly when absent
  feed archive    research/feed_archive/ (tools/feed_archive.py): the PC's own board trades from its status posts, listed for the
                  days no repo trade file has yet (they carry no prices, so they never enter the six checks); a fill tagged LIT
                  is shown as an ATLAS member only when the ATLAS account opened that member's trade the same minute and side
                  (or the PC's ATLAS board line says that member went that way at that minute), else "unattributed".
                  Round 3: while the repo is public the archive lives in the scratchpad only (tools/feed_archive.py gate), so
                  pass --feed-archive DIR (or set FEED_ARCHIVE_DIR); the repo folder is the default
  eval pass chance research/aegis/fleet/results.json (the AEGIS fleet lane, today's policy P0): the 50K eval's chance to pass in a
                  2026 Jul-Oct-like market vs a 2021-25-like (bad) one; a pinned copy of that lane's numbers when the file is absent
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import prometheus_nightly as PN  # noqa: E402

SITE_OUT = os.path.join(ROOT, "tools", "web_public", "aegis", "data", "health.json")
RESEARCH = os.path.join(ROOT, "research", "aegis", "health")
WINDOW, MIN_N, FREQ_SESS = 40, 10, 40
MFE_PCT, FREQ_PCT = 25, 10
PAIR_MIN, PAIR_MEAN, PAIR_SHARE = 5, -0.25, 0.60
MATCH_S = 30 * 60
TOL_1M, TOL_5M = 60, 300
REF = {"lit": ("2026-01-01", PN.REGISTERED_END), "ema": ("2021-10-01", PN.REGISTERED_END),
       "macd": ("2021-10-01", PN.REGISTERED_END), "sr": ("2021-10-01", PN.REGISTERED_END),
       "atlas": ("2021-10-01", PN.REGISTERED_END)}
NAMES = {"lit": "LIT (Zlarior)", "ema": "ATLAS EMA", "macd": "ATLAS MACD", "sr": "ATLAS S/R", "atlas": "ATLAS (3 members pooled)"}
POOL = {"atlas": ("ema", "macd", "sr")}
MEMBER = {"EMA": "ema", "MACD": "macd", "MD": "macd", "S/R": "sr", "SR": "sr"}
LITBASE = os.path.join(ROOT, "research", "aegis", "litbase", "lines.json")
FEED_ARCHIVE = os.environ.get("FEED_ARCHIVE_DIR") or os.path.join(ROOT, "research", "feed_archive")
FLEET = os.path.join(ROOT, "research", "aegis", "fleet", "results.json")
FLEET_ROW = "P0|fp250|h126"          # today's policy: every account takes every signal of its book at its own size
FLEET_EVAL = "Z50"                   # the Builder 50K eval ($1,435 to go when the fleet lane ran)
# Pinned from night-aegis-fleet 2a962d81f research/aegis/fleet/results.json (1,000 paths, 2026-12-10T04:24Z), used only when
# that file is not in the checkout; the file wins once it lands.
FLEET_PIN = {"src": "night-aegis-fleet 2a962d81f (pinned copy)", "generated": "2026-12-10T04:24:28Z", "n": 1000,
             "H1": {"pass21": 84.9, "pass42": 93.5, "fail21": 4.3, "fail42": 5.7, "pass_6mo": 94.1, "med_pass": 8.0},
             "H2": {"pass21": 79.4, "pass42": 86.9, "fail21": 8.0, "fail42": 11.4, "pass_6mo": 88.2, "med_pass": 7.0},
             "REF": {"pass21": 30.9, "pass42": 36.8, "fail21": 42.5, "fail42": 57.8, "pass_6mo": 37.9, "med_pass": 10.0}}
MARKETS = {"H2": "normal (2026 Jul-Oct-like)", "H1": "good (2026 Jan-Jun-like)", "REF": "bad (2021-25-like)"}
WAIT_RX = re.compile(r"\b(EMA|MACD|S/R|SR)\b\s*:.*?\b(long|short)\s+(\d{1,2}:\d\d)\s*ET", re.I)   # the ATLAS board's per-member line
LB_WARN = {"watch", "warn", "warning", "hit", "tripped", "breached", "broken", "probably_broken", "probably broken", "bad", "red",
           "amber", "fail", "failed", "crossed"}
LB_OK = {"ok", "fine", "clear", "green", "pass", "passed", "not_hit", "not hit", "inside", "healthy"}
LIVE_SOURCES = ("tools/web_public/trading/trades.json", "data/pc_days/*/trades.jsonl.gz", "data/lit_journal.jsonl (non-backtest rows)",
                "data/board/shared.jsonl (kind trade)")


# ------------------------------------------------------------------------------------------------ live rows
def _num(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def norm_live(row: dict, src: str) -> dict | None:
    """One account's live fill (trades.json / live_trades.py shape) -> a flat row, or None when it is not a usable trade."""
    bot = str(row.get("bot") or "").upper()
    m = str(row.get("m") or "").upper()
    strat = "lit" if bot == "LIT" else MEMBER.get(m) if bot == "ATLAS" else None
    t = row.get("t") or row.get("entry_t")
    e, s = _num(row.get("e", row.get("entry_px"))), _num(row.get("s", row.get("stop_px")))
    if strat is None or not t or e is None or s is None:
        return None
    side = str(row.get("side") or "").upper()
    d = 1 if side == "LONG" else -1 if side == "SHORT" else int(row.get("dir") or 0)
    if d == 0:
        return None
    return {"strategy": strat, "acct": str(row.get("ak") or row.get("acct") or "?"), "day": str(row.get("day") or PN.trading_day(int(t))),
            "entry_t": int(t), "exit_t": int(row["xt"]) if row.get("xt") else (int(row["exit_t"]) if row.get("exit_t") else None),
            "dir": d, "entry_px": e, "stop_px": s, "target_px": _num(row.get("tg", row.get("target_px"))),
            "exit_px": _num(row.get("x", row.get("exit_px"))), "exit": str(row.get("k") or row.get("exit") or "").upper(),
            "r": _num(row.get("r")), "usd": _num(row.get("usd", row.get("pnl"))) or 0.0, "risk_pts": abs(e - s), "src": src}


def live_rows(sources: dict | None = None) -> tuple:
    """Every live fill in the repo -> (rows, notes). sources = {name: list of raw rows} replaces the repo reading (tests)."""
    notes = []
    if sources is None:
        sources = {}
        doc = PN.repo_json("tools/web_public/trading/trades.json")
        if isinstance(doc, dict):
            sources["trades.json"] = [t for t in doc.get("trades") or [] if t.get("src") == "live"]
            notes.append(f"trades.json: {len(sources['trades.json'])} live account fills (built {doc.get('built_from') or '?'}, "
                         f"data branch to {(doc.get('data_branch') or {}).get('to', '?')})")
        else:
            notes.append("trades.json: not readable")
        try:
            from tools import live_trades
            got = live_trades.load(live_trades.PC_DAYS) if os.path.isdir(live_trades.PC_DAYS) else []
        except Exception as e:  # noqa: BLE001 - optional source
            got, _ = [], notes.append(f"data/pc_days: not read ({e.__class__.__name__})")
        sources["pc_days"] = got
        notes.append(f"data/pc_days: {len(got)} fills" if got else "data/pc_days: none pulled in this checkout")
        jr = []
        jp = os.path.join(ROOT, "data", "lit_journal.jsonl")
        if os.path.exists(jp):
            for line in open(jp, encoding="utf-8"):
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if str(r.get("source")) != "backtest":
                    jr.append({"bot": "LIT", "t": r.get("entry_t"), "xt": r.get("exit_t"), "dir": r.get("dir"), "side": r.get("side"),
                               "e": r.get("entry_px"), "s": r.get("stop_px"), "tg": r.get("target_px"), "x": r.get("exit_px"),
                               "k": r.get("exit"), "r": r.get("r"), "usd": r.get("pnl"), "day": r.get("day"), "ak": "journal"})
        sources["lit_journal"] = jr
        notes.append(f"lit_journal.jsonl: {len(jr)} non-backtest rows")
        br = []
        bp = os.path.join(ROOT, "data", "board", "shared.jsonl")
        if os.path.exists(bp):
            for line in open(bp, encoding="utf-8"):
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("kind") == "trade" and isinstance(r.get("data"), dict):
                    br.append(r["data"])
        sources["board"] = br
        notes.append(f"board: {len(br)} trade rows")
    rows = []
    for name, raw in sources.items():
        for r in raw:
            n = norm_live(r, name)
            if n:
                rows.append(n)
    return rows, notes


def _lb_block(b) -> dict | None:
    if not isinstance(b, dict):
        return None
    return {"trades": _num(b.get("trades")), "of": _num(b.get("of")), "sum_r": _num(b.get("sum_r")), "net_usd": _num(b.get("net_usd")),
            "since": str(b["since"])[:10] if b.get("since") else None, "status": str(b.get("status") or "").strip().upper()[:20] or "?"}


LB_RANK = {"RED": 3, "AMBER": 2, "OK": 1}


def _lb_level(st: str) -> str:
    st = (st or "").lower()
    return "warn" if st in LB_WARN else "ok" if st in LB_OK else "info"


def litbase(path: str = LITBASE) -> dict | None:
    """The litbase lane's LIT lines (research/aegis/litbase/lines.json, branch night-aegis-litbase 2026-12-10): top level status /
    action / probably_broken / say, lines[] {id, label, n, red_below_r, amber_below_r, red_below_usd, action, twin{...}, live{...}}
    with twin / live = {trades, of, sum_r, net_usd, since, status OK|AMBER|RED|PENDING}. None when missing or not that shape.
    A line's status = the worse of its twin and live states (PENDING when neither has enough trades). Warnings only (LIT-R04)."""
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(doc, dict) or not isinstance(doc.get("lines"), list):
        return None
    lines = []
    for ln in doc["lines"]:
        if not isinstance(ln, dict) or not ln.get("id"):
            continue
        tw, lv = _lb_block(ln.get("twin")), _lb_block(ln.get("live"))
        states = [b["status"] for b in (tw, lv) if b]
        worst = max(states, key=lambda x: LB_RANK.get(x, 0)) if states else str(ln.get("status") or "?").upper()
        if states and LB_RANK.get(worst, 0) == 0:
            worst = "PENDING" if "PENDING" in states else worst
        lines.append({"id": str(ln["id"])[:40], "label": str(ln.get("label") or ln["id"])[:140], "n": _num(ln.get("n")),
                      "red_r": _num(ln.get("red_below_r")), "amber_r": _num(ln.get("amber_below_r")), "red_usd": _num(ln.get("red_below_usd")),
                      "action": str(ln.get("action") or "")[:120], "twin": tw, "live": lv, "status": worst[:20],
                      "level": _lb_level(worst), "generated": str(doc.get("generated") or "")[:25]})
    if not lines:
        return None
    st = str(doc.get("status") or "").strip().upper()[:20] or "?"
    return {"generated": str(doc.get("generated") or "")[:25], "status": st, "level": _lb_level(st),
            "action": str(doc.get("action") or "")[:120], "probably_broken": doc.get("probably_broken") is True,
            "say": str(doc.get("say") or "")[:300], "lines": lines}


def litbase_lines(path: str = LITBASE) -> list:
    """The lines alone ([] when the file is missing or not in the litbase lane's shape)."""
    lb = litbase(path)
    return lb["lines"] if lb else []


def _lb_side(b: dict | None, n) -> str:
    if not b:
        return "-"
    if b["status"] == "PENDING":
        return f"PENDING ({b['trades']:.0f} of {n or b['of']:.0f} trades)" if b["trades"] is not None and (n or b["of"]) else "PENDING"
    r = "-" if b["sum_r"] is None else f"{b['sum_r']:+.2f}R"
    return f"{b['status']} {r} ({_usd(b['net_usd'])})" + (f" since {b['since']}" if b.get("since") else "")


def eval_pass(path: str = FLEET) -> dict | None:
    """The 50K eval's pass chances per market from the fleet lane (today's policy). The file when present, else FLEET_PIN; None
    when the file is there but unreadable or lacks the row (never guess)."""
    if not os.path.exists(path):
        return dict(FLEET_PIN)
    try:
        doc = json.load(open(path, encoding="utf-8"))
        row = doc["rows"][FLEET_ROW]
        out = {"src": os.path.relpath(path, ROOT).replace(os.sep, "/") if path.startswith(ROOT) else path,
               "generated": doc.get("generated"), "n": doc.get("n")}
        for m in MARKETS:
            z = row[m]["evals"][FLEET_EVAL]
            out[m] = {k: float(z[k]) for k in ("pass21", "pass42", "fail21", "fail42", "pass_6mo", "med_pass")}
        return out
    except Exception:  # noqa: BLE001 - a broken file = no card, not a crash
        return None


def archive_trades(d: str = FEED_ARCHIVE, after_day: str = "") -> list:
    """The PC's closed live board trades from the feed archive's status posts (x.board_trades), one per (account slot, key, entry),
    for days after after_day. Each gets as_strategy: the ATLAS member (record), the member the ATLAS account opened the same minute
    and side (a LIT-tagged fill), or "unattributed" (a LIT-tagged fill with no such twin: no LIT backtest twin can be checked
    without prices)."""
    try:
        from tools import feed_archive as FA
        files = FA.day_files(d)
    except Exception:  # noqa: BLE001 - optional source
        return []
    got, said = {}, set()
    for p in files:
        try:
            rows = FA.read_day(p)
        except ValueError:
            continue
        for r in rows:
            m = r.get("msg") if isinstance(r.get("msg"), dict) else {}
            wait = ((m.get("board") or {}).get("atlas") or {}).get("waiting") if isinstance(m.get("board"), dict) else None
            for seg in str(wait or "").split(";"):            # "EMA: Done for today (1 trade a day): short 03:05 ET -> stop -1.02R"
                w = WAIT_RX.search(seg)
                if w and MEMBER.get(w.group(1).upper()):
                    said.add((FA.day_of(r["time"]), MEMBER[w.group(1).upper()], w.group(2).upper(), w.group(3).zfill(5)))
            x = m.get("x")
            for t in (x.get("board_trades") if isinstance(x, dict) else None) or []:
                if not isinstance(t, dict) or t.get("src") != "live" or t.get("open") or not t.get("entry_t"):
                    continue
                day = str(t.get("day") or PN.trading_day(int(t["entry_t"])))
                if day <= after_day:
                    continue
                got[(t.get("acct"), t.get("key"), int(t["entry_t"]))] = dict(t, day=day)   # the newest post's copy wins
    trades = sorted(got.values(), key=lambda t: (t["entry_t"], str(t.get("acct"))))
    for t in trades:
        mem = MEMBER.get(str(t.get("member") or "").upper())
        if mem:
            t["as_strategy"], t["why"] = mem, "the record names the ATLAS member"
            continue
        twin = next((u for u in trades if u is not t and MEMBER.get(str(u.get("member") or "").upper())
                     and int(u["entry_t"]) // 60 == int(t["entry_t"]) // 60 and u.get("side") == t.get("side")), None)
        hm = PN.et_hm(int(t["entry_t"]))
        line = next((w for w in sorted(said) if w[0] == t["day"] and w[2] == str(t.get("side")).upper() and w[3] == hm), None)
        if twin:
            t["as_strategy"] = MEMBER[str(twin["member"]).upper()]
            t["why"] = f"ATLAS {twin['member']} opened the same minute and side on the ATLAS account"
        elif line:
            t["as_strategy"] = line[1]
            t["why"] = f"the PC's ATLAS board line says {NAMES[line[1]].split()[-1]} went {line[2].lower()} at {hm} ET that day"
        else:
            t["as_strategy"], t["why"] = "unattributed", "tagged LIT by the board; no LIT backtest twin can be checked (no prices, bars end earlier)"
    return trades


def signals(rows: list) -> list:
    """Account copies -> one signal each: same entry minute, side, stop and target. An ATLAS member copy wins the label."""
    groups = {}
    for r in sorted(rows, key=lambda x: x["entry_t"]):
        key = (r["entry_t"] // 60, r["dir"], round(r["stop_px"], 2), round(r["target_px"] or 0.0, 2))
        groups.setdefault(key, []).append(r)
    out = []
    for key, G in groups.items():
        # the same fill read from two sources (trades.json and pc_days) counts once per account
        seen, uniq = set(), []
        for r in G:
            k = (r["acct"], r["entry_t"])
            if k not in seen:
                seen.add(k)
                uniq.append(r)
        labels = [r["strategy"] for r in uniq]
        strat = next((s for s in labels if s != "lit"), "lit")
        rs = [r["r"] for r in uniq if r["r"] is not None]
        ex = [r["exit_t"] for r in uniq if r["exit_t"]]
        out.append({"strategy": strat, "day": uniq[0]["day"], "entry_t": min(r["entry_t"] for r in uniq),
                    "exit_t": max(ex) if ex else None, "dir": key[1], "entry_px": uniq[0]["entry_px"], "stop_px": uniq[0]["stop_px"],
                    "target_px": uniq[0]["target_px"], "risk_pts": uniq[0]["risk_pts"], "exit": uniq[0]["exit"],
                    "r": round(sum(rs) / len(rs), 3) if rs else None, "usd": round(sum(r["usd"] for r in uniq), 2),
                    "accounts": len(uniq), "relabelled": strat != "lit" and "lit" in labels,
                    "sources": sorted({r["src"] for r in uniq})})
    return sorted(out, key=lambda x: x["entry_t"])


# ------------------------------------------------------------------------------------------------ bars + MFE
class BarSet:
    """1m (where present) and 5m NQ bars: open/high/low arrays for the MFE walk."""

    def __init__(self, b1=None, b5=None):
        import numpy as np
        import pandas as pd
        if b5 is None:
            b5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time", "open", "high", "low"])
        if b1 is None:
            p1 = os.path.join(ROOT, "data", "NQ_1m.csv")
            b1 = pd.read_csv(p1, usecols=["time", "open", "high", "low"]) if os.path.exists(p1) else b5.iloc[:0]
        self.f = {}
        for tf, df, step in (("1m", b1, 60), ("5m", b5, 300)):
            df = df.sort_values("time").drop_duplicates("time")
            self.f[tf] = (df["time"].values.astype("int64"), df["open"].values.astype(float), df["high"].values.astype(float),
                          df["low"].values.astype(float), step)
        self.np = np

    def mfe_r(self, entry_t, exit_t, d, risk_pts):
        """Best excursion (in R) from the entry bar's open to the exit bar; None when the bars do not cover it."""
        np = self.np
        if not entry_t or not exit_t or not risk_pts or risk_pts <= 0:
            return None
        for tf in ("1m", "5m"):
            t, o, h, lo, step = self.f[tf]
            if not len(t) or entry_t < t[0] or entry_t > t[-1] + step:
                continue
            k0 = int(np.searchsorted(t, entry_t, side="right")) - 1
            if k0 < 0 or entry_t - t[k0] >= step:
                continue                                   # no bar at the entry minute in this file: try the coarser one
            k1 = max(k0, int(np.searchsorted(t, exit_t, side="right")) - 1)
            ref = o[k0]
            fav = (h[k0:k1 + 1].max() - ref) if d == 1 else (ref - lo[k0:k1 + 1].min())
            return round(float(max(fav, 0.0)) / float(risk_pts), 3)
        return None


# ------------------------------------------------------------------------------------------------ checks
def pct(vals, q):
    import numpy as np
    v = [x for x in vals if x is not None]
    return round(float(np.percentile(v, q)), 3) if v else None


def median(vals):
    import numpy as np
    v = [x for x in vals if x is not None]
    return round(float(np.median(v)), 3) if v else None


def ref_mfe_p25(ref_trades: list) -> float | None:
    """P25 of the medians of every 40 consecutive reference trades' MFE."""
    m = [t["mfe"] for t in ref_trades]
    meds = [median(m[i - WINDOW:i]) for i in range(WINDOW, len(m) + 1)]
    return pct(meds, MFE_PCT)


def ref_freq_p10(ref_trades: list, ref_sess: list) -> float | None:
    """P10 of the signals in every run of 40 consecutive reference sessions, as signals a week."""
    if len(ref_sess) < FREQ_SESS:
        return None
    cnt = {}
    for t in ref_trades:
        cnt[t["day"]] = cnt.get(t["day"], 0) + 1
    per = [cnt.get(d, 0) for d in ref_sess]
    run, sums = sum(per[:FREQ_SESS]), []
    sums.append(run)
    for i in range(FREQ_SESS, len(per)):
        run += per[i] - per[i - FREQ_SESS]
        sums.append(run)
    return round(pct(sums, FREQ_PCT) / (FREQ_SESS / 5.0), 2)


def check(level, value, rule, note=""):
    return {"level": level, "value": value, "rule": rule, "note": note}


def window_checks(W: list, sess_window: list, covered: bool, mfe_p25, freq_p10) -> dict:
    """The four window checks (expectancy, PF, MFE, frequency) on one stream's last signals."""
    n = len(W)
    rs = [t["r"] for t in W if t["r"] is not None]
    out = {}
    if n < MIN_N:
        why = f"only {n} signal(s) of the {MIN_N} needed"
        out["expectancy"] = check("insufficient", round(sum(rs) / len(rs), 3) if rs else None, "mean R < 0", why)
        out["pf"] = check("insufficient", None, "PF < 1.0", why)
        out["mfe"] = check("insufficient", median([t.get("mfe") for t in W]), f"median MFE < P25 {mfe_p25}", why)
    else:
        mean_r = round(sum(rs) / len(rs), 3)
        gw, gl = sum(x for x in rs if x > 0), -sum(x for x in rs if x < 0)
        pf = round(gw / gl, 2) if gl > 0 else 99.0
        out["expectancy"] = check("warn" if mean_r < 0 else "ok", mean_r, "mean R < 0")
        out["pf"] = check("warn" if pf < 1.0 else "ok", pf, "PF < 1.0")
        mm = median([t.get("mfe") for t in W])
        out["mfe"] = check("insufficient" if mm is None or mfe_p25 is None else ("warn" if mm < mfe_p25 else "ok"), mm,
                           f"median MFE < P25 {mfe_p25} R")
    k = sum(1 for t in W if t["day"] in set(sess_window)) if sess_window else 0
    tpw = round(k / (len(sess_window) / 5.0), 2) if sess_window else None
    if not covered or freq_p10 is None:
        out["frequency"] = check("insufficient", tpw, f"signals/week < P10 {freq_p10}",
                                 "this stream does not cover the last 40 sessions" if not covered else "no reference")
    else:
        out["frequency"] = check("warn" if tpw < freq_p10 else "ok", tpw, f"signals/week < P10 {freq_p10}")
    return out


def match(live: list, bt: list) -> list:
    """Each live signal -> its backtest twin (same strategy and side, entry within 30 min, same trading day, nearest)."""
    pairs, used = [], set()
    for s in live:
        best = None
        for i, b in enumerate(bt):
            if i in used or b["dir"] != s["dir"] or b["day"] != s["day"] or b.get("strategy", s.get("strategy")) != s.get("strategy", b.get("strategy")):
                continue
            gap = abs(b["entry_t"] - s["entry_t"])
            if gap <= MATCH_S and (best is None or gap < best[0]):
                best = (gap, i)
        if best:
            used.add(best[1])
            b = bt[best[1]]
            tol = b.get("entry_tf_s") or TOL_5M
            slip = None
            if s["entry_px"] is not None and b["entry_px"] is not None:
                slip = round((s["entry_px"] - b["entry_px"]) * s["dir"] / 0.25, 1) + 0.0  # ticks worse (+) or better (-), never -0
            pairs.append({"day": s["day"], "live_t": s["entry_t"], "twin_t": b["entry_t"], "latency_s": s["entry_t"] - b["entry_t"],
                          "tol_s": tol, "slip_ticks": slip, "live_r": s["r"], "twin_r": b["r"],
                          "diff_r": round(s["r"] - b["r"], 3) if s["r"] is not None and b["r"] is not None else None,
                          "live_usd": s["usd"], "accounts": s["accounts"]})
        else:
            pairs.append({"day": s["day"], "live_t": s["entry_t"], "twin_t": None, "live_r": s["r"], "live_usd": s["usd"],
                          "accounts": s["accounts"], "note": "no backtest twin within 30 min"})
    return pairs


def pair_checks(pairs: list, live_first_day: str | None, bt: list) -> dict:
    P = [p for p in pairs if p.get("twin_t") is not None]
    out = {}
    if not P:
        out["latency"] = check("insufficient", None, "> 1 bar after the twin", "no matched live signal")
    else:
        late = [p for p in P if p["latency_s"] > p["tol_s"]]
        worst = max(P, key=lambda p: p["latency_s"])
        out["latency"] = check("warn" if late else "ok", worst["latency_s"], "> 1 bar after the twin",
                               f"{len(late)} of {len(P)} matched signals late; worst {worst['latency_s']} s on {worst['day']}"
                               + (f"; entry price vs twin: {', '.join(str(p['slip_ticks']) for p in P if p['slip_ticks'] is not None)} ticks" if P else ""))
    D = [p["diff_r"] for p in P if p.get("diff_r") is not None]
    if len(D) < PAIR_MIN:
        out["live_vs_backtest"] = check("insufficient", round(sum(D) / len(D), 3) if D else None,
                                        f">= {PAIR_MIN} pairs, mean live-twin R <= {PAIR_MEAN}, >= {int(PAIR_SHARE * 100)}% worse",
                                        f"{len(D)} matched pair(s)")
    else:
        mean = round(sum(D) / len(D), 3)
        worse = sum(1 for x in D if x < -0.05) / len(D)
        bad = mean <= PAIR_MEAN and worse >= PAIR_SHARE
        out["live_vs_backtest"] = check("warn" if bad else "ok", mean, f"mean live-twin R <= {PAIR_MEAN} and >= {int(PAIR_SHARE * 100)}% worse",
                                        f"{len(D)} pairs, {worse:.0%} worse")
    missed = [b for b in bt if live_first_day and b["day"] >= live_first_day
              and not any(p.get("twin_t") == b["entry_t"] for p in pairs)]
    out["unmatched"] = {"live_without_twin": sum(1 for p in pairs if p.get("twin_t") is None),
                        "twin_without_live": len(missed), "twin_without_live_days": [b["day"] for b in missed][-10:]}
    return out


# ------------------------------------------------------------------------------------------------ build
def strategy_block(name, bt_all, live_all, sess, bars):
    a, z = REF[name]
    for t in bt_all:
        t["mfe"] = bars.mfe_r(t["entry_t"], t["exit_t"], t["dir"], t["risk_pts"])
    for t in live_all:
        t["mfe"] = bars.mfe_r(t["entry_t"], t["exit_t"], t["dir"], t["risk_pts"])
    ref_t = [t for t in bt_all if a <= t["day"] <= z]
    ref_s = [d for d in sess if a <= d <= z]
    p25, p10 = ref_mfe_p25(ref_t), ref_freq_p10(ref_t, ref_s)
    last40 = sess[-FREQ_SESS:]
    done_bt = [t for t in bt_all if t.get("exit_t")]
    done_live = [t for t in live_all if t.get("exit_t")]
    W_bt, W_live = done_bt[-WINDOW:], done_live[-WINDOW:]
    live_first = done_live[0]["day"] if done_live else None
    live_cov = bool(live_first) and len([d for d in sess if d >= live_first]) >= FREQ_SESS
    st_bt = window_checks(W_bt, last40, True, p25, p10)
    st_live = window_checks(W_live, last40, live_cov, p25, p10)
    pairs = match(done_live, done_bt)
    st_live.update(pair_checks(pairs, live_first, done_bt))
    warns = [f"backtest {k}" for k, v in st_bt.items() if isinstance(v, dict) and v.get("level") == "warn"]
    warns += [f"live {k}" for k, v in st_live.items() if isinstance(v, dict) and v.get("level") == "warn"]

    def money(T):
        return round(sum(t["usd"] or 0.0 for t in T), 0)

    return {"name": NAMES[name], "reference": {"from": a, "to": z, "trades": len(ref_t), "sessions": len(ref_s),
                                               "mfe_p25_r": p25, "freq_p10_per_week": p10},
            "backtest": {"n": len(W_bt), "from": W_bt[0]["day"] if W_bt else None, "to": W_bt[-1]["day"] if W_bt else None,
                         "net_usd": money(W_bt), "checks": st_bt},
            "live": {"n_total": len(done_live), "n": len(W_live), "from": live_first, "to": W_live[-1]["day"] if W_live else None,
                     "net_usd": money(W_live), "accounts_copies": sum(t["accounts"] for t in done_live),
                     "relabelled_from_lit_accounts": sum(1 for t in done_live if t.get("relabelled")), "checks": st_live,
                     "pairs": pairs[-WINDOW:]},
            "warnings": warns}


def attribute(sig: list, bt: dict) -> list:
    """The PC's board tags EVERY trade on a LIT account as LIT, ATLAS combo trades included (engine/live_board.py, lead 12-10):
    a "lit" label from a LIT account is not proof. Each LIT-labelled signal is checked against the backtest twins:
      a LIT twin (same day and side, entry within 30 min; the closer stop wins a tie)   -> LIT ("lit twin")
      else an ATLAS member twin                                                          -> that member ("atlas twin")
      else                                                                               -> "unattributed" (counted for no strategy)
    A signal the record itself names as an ATLAS member (bot ATLAS + m) keeps it ("record")."""
    out = []
    for s in sig:
        s = dict(s)
        if s["strategy"] != "lit":
            s["attributed_by"] = "record" if not s.get("relabelled") else "record (an ATLAS-account copy)"
            out.append(s)
            continue
        best = None
        for name, T in bt.items():
            for b in T:
                if b["day"] != s["day"] or b["dir"] != s["dir"]:
                    continue
                gap = abs(b["entry_t"] - s["entry_t"])
                if gap > MATCH_S:
                    continue
                stop_d = abs((b.get("stop_px") or 0) - (s.get("stop_px") or 0)) if b.get("stop_px") and s.get("stop_px") else 1e9
                key = (0 if name == "lit" and stop_d <= 1.0 else 1, stop_d, gap)
                if best is None or key < best[0]:
                    best = (key, name)
        if best is None:
            s["strategy"], s["attributed_by"] = "unattributed", "no backtest twin: the record's 'LIT' tag is not trusted (combo accounts)"
        elif best[1] == "lit":
            s["attributed_by"] = "lit twin"
        else:
            s["strategy"], s["attributed_by"] = best[1], f"ATLAS {best[1].upper()} twin (tagged LIT by the PC)"
            s["relabelled"] = True
        out.append(s)
    return out


def build(use_cache=True, today=None, live_sources=None, bt_doc=None, bars=None, log=print, litbase=LITBASE, archive=FEED_ARCHIVE,
          fleet=FLEET) -> dict:
    bt_doc = bt_doc or PN.baseline_trades(use_cache, log)
    sess = bt_doc["sessions"]
    rows, notes = live_rows(live_sources)
    sig = attribute(signals(rows), {k: v for k, v in bt_doc["trades"].items() if k in ("lit", "ema", "macd", "sr")})
    unatt = [x for x in sig if x["strategy"] == "unattributed"]
    bars = bars or BarSet()
    today = today or dt.datetime.now(PN.ET).date().isoformat()
    out = {}
    for name in NAMES:
        members = POOL.get(name, (name,))
        bt = sorted([dict(t) for m in members for t in bt_doc["trades"].get(m, [])], key=lambda t: t["entry_t"])
        lv = [dict(t) for t in sig if t["strategy"] in members]
        out[name] = strategy_block(name, bt, lv, sess, bars)
    last_bar = PN.trading_day(bt_doc["last_bar_t"])
    return {"v": 1, "date": today, "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "data_last_bar": last_bar, "spec": "research/aegis/health/SPEC.md", "strategies": out,
            "live_notes": notes, "live_signals_total": len(sig), "live_account_fills": len(rows),
            "unattributed": [{"day": x["day"], "entry_et": PN.et_hm(x["entry_t"]), "side": "LONG" if x["dir"] == 1 else "SHORT",
                              "usd": x["usd"], "accounts": x["accounts"]} for x in unatt],
            "attribution": {x: sum(1 for y in sig if y.get("attributed_by", "").startswith(x)) for x in ("record", "lit twin", "ATLAS", "no backtest twin")},
            "litbase": litbase_lines(litbase) if litbase else [],
            "litbase_overall": {k: v for k, v in (_lb_doc(litbase) or {}).items() if k != "lines"} or None,
            "archive_trades": archive_trades(archive, max([x["day"] for x in sig] + [""])) if archive else [],
            "archive_where": _where(archive),
            "eval_pass": eval_pass(fleet) if fleet else None,
            "fingerprint": bt_doc.get("fp")}


def _lb_doc(path):
    return litbase(path) if path else None


def _where(d) -> str:
    """Where the feed archive was read: the repo folder, or 'the scratchpad copy' (the repo is public: tools/feed_archive.py gate)."""
    if not d:
        return ""
    a, r = os.path.realpath(d), os.path.realpath(ROOT)
    return os.path.relpath(a, r).replace(os.sep, "/") + "/" if a.startswith(r + os.sep) else "the scratchpad copy; the repo is public"


# ------------------------------------------------------------------------------------------------ outputs
def _usd(x):
    return "-" if x is None else (f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}")


LABEL = {"expectancy": "Expectancy (mean R)", "pf": "Realized PF", "mfe": "Median MFE (R)", "frequency": "Signals / week (last 40 sessions)",
         "latency": "Entry latency vs twin (s)", "live_vs_backtest": "Live minus twin (mean R)"}


def site_json(full: dict) -> dict:
    """The AEGIS lane envelope (night brief JSON contract), plain words, $ amounts, no owner names or account ids."""
    S = full["strategies"]
    n_warn = {k: len(v["warnings"]) for k, v in S.items()}
    live_n = {k: v["live"]["n_total"] for k, v in S.items()}
    cards = []
    for k, v in S.items():
        bt = v["backtest"]
        w = v["warnings"]
        cards.append({"label": v["name"], "value": f"{len(w)} warning{'s' if len(w) != 1 else ''}" if w else "no warning",
                      "note": (", ".join(w) + ". " if w else "") + f"Backtest last {bt['n']} signals {bt['from']}..{bt['to']}: {_usd(bt['net_usd'])}"
                              + (" (LIT size rule, $800 risk)" if k == "lit" else " (fixed $250 risk)") + f"; live signals in the repo: {live_n[k]}.",
                      "level": "warn" if w else "ok"})
    cards.append({"label": "Live signals on record", "value": str(full["live_signals_total"]),
                  "note": f"{full['live_account_fills']} account fills = {full['live_signals_total']} decisions (copies counted once). "
                          f"Live checks need {MIN_N}+ signals: most say 'not enough yet'.", "level": "info"})
    un = full.get("unattributed") or []
    arch = full.get("archive_trades") or []
    aun = [t for t in arch if t.get("as_strategy") == "unattributed"]
    listed = [u["day"] + " " + u["entry_et"] + " " + _usd(u["usd"]) for u in un] + \
             [t["day"] + " " + PN.et_hm(t["entry_t"]) + " " + _usd(_num(t.get("usd"))) + " (feed archive)" for t in aun]
    cards.append({"label": "Unattributed live signals", "value": str(len(un) + len(aun)),
                  "note": ("The PC tags every trade on a LIT account as LIT, ATLAS combo trades too; a 'LIT' fill with no LIT backtest twin "
                           "is counted for no strategy" + (f": {', '.join(listed[:4])}." if listed else ".")),
                  "level": "warn" if listed else "info"})
    ev = full.get("eval_pass")
    if ev:
        g, b = ev["H2"], ev["REF"]
        cards.append({"label": "50K eval pass chance, normal market", "value": f"{g['pass_6mo']:.1f}%",
                      "note": f"within 6 months in a 2026 Jul-Oct-like market (60 days: pass {g['pass42']:.1f}%, fail {g['fail42']:.1f}%; "
                              f"Jan-Jun-like {ev['H1']['pass_6mo']:.1f}%). Fleet lane, today's policy.", "level": "ok"})
        cards.append({"label": "50K eval pass chance, bad market", "value": f"{b['pass_6mo']:.1f}%",
                      "note": f"if the market trades like 2021-25 (60 days: pass {b['pass42']:.1f}%, fail {b['fail42']:.1f}%). What the "
                              "health warnings above are for: they flag that market early.", "level": "warn"})
    lb = full.get("litbase") or []
    lbo = full.get("litbase_overall") or None
    if lbo:
        cards.append({"label": "LIT lines (litbase lane)", "value": lbo["status"] + (" - probably broken" if lbo["probably_broken"] else ""),
                      "note": (lbo["action"] + ". " if lbo["action"] else "") + lbo["say"] + ". Warning only: nothing changes by itself (LIT-R04).",
                      "level": lbo["level"]})
    for ln in lb:
        red = "-" if ln["red_r"] is None else f"{ln['red_r']:+.2f}R"
        cards.append({"label": f"LIT line: {ln['id']}"[:48], "value": ln["status"],
                      "note": f"{ln['label']}: backtest twin {_lb_side(ln['twin'], ln['n'])}; live {_lb_side(ln['live'], ln['n'])}. "
                              f"Red below {red} (about {_usd(ln['red_usd'])}). {ln['action']}. Warning only (LIT-R04).", "level": ln["level"]})
    cards.append({"label": "Bars end", "value": full["data_last_bar"],
                  "note": "The cloud's newest futures bar: the shadow stream stops there until the PC pushes again.",
                  "level": "warn" if len(PN.sessions_between(full["data_last_bar"], full["date"])) > PN.STALE_SESSIONS else "ok"})
    rows = []
    for k, v in S.items():
        for stream in ("backtest", "live"):
            ch = v[stream]["checks"]
            for c in ("expectancy", "pf", "mfe", "frequency", "latency", "live_vs_backtest"):
                if c not in ch:
                    continue
                x = ch[c]
                rows.append([v["name"], stream, LABEL[c], "-" if x["value"] is None else str(x["value"]), x["level"].upper(),
                             (x.get("note") or x["rule"])[:140]])
    pairs = []
    single = {k: v for k, v in S.items() if k not in POOL}      # the pooled ATLAS view repeats its members' signals
    for k, v in single.items():
        for p in v["live"]["pairs"]:
            pairs.append([v["name"], p["day"], PN.et_hm(p["live_t"]), PN.et_hm(p.get("twin_t")) or "none",
                          "-" if p.get("latency_s") is None else str(p["latency_s"]),
                          "-" if p.get("slip_ticks") is None else str(p["slip_ticks"]),
                          "-" if p.get("live_r") is None else f"{p['live_r']:+.2f}", "-" if p.get("twin_r") is None else f"{p['twin_r']:+.2f}",
                          _usd(p.get("live_usd")), str(p.get("accounts"))])
    lit = S["lit"]
    allp = [p for v in single.values() for p in v["live"]["pairs"] if p.get("twin_t") is not None]
    late = [p for p in allp if p["latency_s"] > p["tol_s"]]
    slips = {k: [p["slip_ticks"] for p in v["live"]["pairs"] if p.get("slip_ticks") is not None] for k, v in S.items()}
    atlas_slip = [x for k in ("ema", "macd", "sr") for x in slips[k]]
    missed = {v["name"]: v["live"]["checks"]["unmatched"]["twin_without_live"] for v in single.values()}
    if not allp:
        lat_txt = ("No live signal could be matched to a backtest twin yet, so entry latency is not measured.", "evidence")
    elif late:
        lat_txt = (f"{len(late)} of {len(allp)} matched live signals entered more than 1 bar after the backtest twin (worst "
                   f"{max(p['latency_s'] for p in late)} s): the entry-delay research says 2 bars late cut LIT Jul-Dec $8,454 -> $2,443.", "evidence")
    else:
        lat_txt = (f"All {len(allp)} matched live signals entered on the backtest twin's own bar (latency 0 s): the 'entry 2 bars late' "
                   "risk from the entry-delay research is not showing in the few trades on record.", "evidence")
    findings = [
        {"text": f"The repo holds {full['live_signals_total']} live decisions ({full['live_account_fills']} account fills) across LIT and ATLAS, "
                 f"from the PC's last trades export. That is far below the {WINDOW}-signal window: live expectancy, PF and MFE checks say "
                 "'not enough yet' for weeks, and only the backtest (shadow) stream can be judged today.", "kind": "evidence"},
        {"text": f"LIT backtest last {lit['backtest']['n']} signals ({lit['backtest']['from']}..{lit['backtest']['to']}): "
                 f"{'; '.join(LABEL[c] + ' ' + str(lit['backtest']['checks'][c]['value']) + ' ' + lit['backtest']['checks'][c]['level'].upper() for c in ('expectancy', 'pf', 'mfe', 'frequency'))}.",
         "kind": "math"},
        {"text": lat_txt[0], "kind": lat_txt[1]},
        {"text": "Attribution: the PC's board (engine/live_board.py) tags EVERY trade on a LIT account as LIT, ATLAS combo trades "
                 "included (Dec 9's two '50K LIT' losses, -$240.79 and -$155.40, were ATLAS; LIT took no trade that day). So a 'LIT' "
                 "fill counts as LIT only when a LIT backtest twin exists; with an ATLAS member twin it counts for that member; with "
                 f"neither it is 'unattributed' and counted nowhere. This run: {full.get('attribution', {}).get('lit twin', 0)} LIT by twin, "
                 f"{full.get('attribution', {}).get('ATLAS', 0)} re-attributed to ATLAS, {len(un)} unattributed. A tagging fix is coming "
                 "on another branch.", "kind": "evidence"},
        {"text": "The repo's live rows carry the bar time the PC logged, not the broker's acknowledgement time: true order latency "
                 "(signal -> submit -> ack -> fill) needs HERMES timestamps from the PC.", "kind": "unverified"},
    ]
    if atlas_slip:
        findings.append({"text": f"ATLAS live entries vs the backtest twin's price: {', '.join(f'{x:+.0f}' for x in atlas_slip)} ticks "
                                 f"(+ = worse; mean {sum(atlas_slip) / len(atlas_slip):+.1f}). LIT: {', '.join(f'{x:+.0f}' for x in slips['lit']) or 'none'} ticks. "
                                 "Each tick is $0.50 a micro; the twin's R already includes its own modelled costs, so the live-minus-twin "
                                 "R column is what the gap costs.", "kind": "evidence"})
    if any(missed.values()):
        findings.append({"text": "Backtest signals since each strategy's first live fill with no live fill: "
                                 + ", ".join(f"{k} {n}" for k, n in missed.items() if n)
                                 + ". Usually the bot was busy (one position per account, LIT 1 a day, ATLAS block) or not armed; "
                                   "the PC's own skip log would say which.", "kind": "evidence"})
    lt = [p for v in single.values() for p in v["live"]["pairs"]]
    a9 = [t for t in arch if t["day"] == "2026-12-09"]
    if a9:
        findings.append({"text": f"Dec 9 from the feed archive (the PC's own status posts, {full.get('archive_where') or 'research/feed_archive/'}): "
                                 + "; ".join(f"{t.get('acct')} {str(t.get('key'))} {PN.et_hm(t['entry_t'])} ET {t.get('side')} "
                                             f"{t.get('qty')} MNQ {_usd(_num(t.get('usd')))} -> "
                                             + (NAMES.get(t["as_strategy"], t["as_strategy"])) for t in a9)
                                 + ". A 'LIT' fill counts for an ATLAS member only when the ATLAS account opened that member the same "
                                   "minute and side; the rest stay unattributed (no prices in the posts, bars end "
                                 + full["data_last_bar"] + "). None of them enters the six checks.", "kind": "evidence"})
    elif not any(p["day"] >= "2026-12-09" for p in lt) and full["date"] >= "2026-12-09":
        findings.append({"text": "The two Dec 9 ATLAS losses (EMA 03:05 ET short, MACD 09:30 ET short, about -$1,094 across the fleet per "
                                 "the night brief) are not in any repo trade file yet: the PC cannot push. They are not counted here.",
                         "kind": "unverified"})
    findings += [
        {"text": "Shadow signals (recorded even when a bot is off) come from: (1) this backtest twin on the newest bars, every night "
                 "in the cloud; (2) the PC's own paper ledger (engine/second.run records every ATLAS member signal, routed or not; "
                 "the data branch trades.jsonl.gz rows tagged mode paper) once the PC can push again; (3) the cloud's LIT paper twin "
                 "(research/odeon/cloud_trades.json).", "kind": "hypothesis"},
    ]
    if ev:
        findings.append({"text": f"50K eval pass chance (AEGIS fleet lane, {ev['n']} simulated paths, today's policy P0, {ev['src']}): "
                                 + "; ".join(f"{MARKETS[m]} {ev[m]['pass_6mo']:.1f}% within 6 months, {ev[m]['pass42']:.1f}% pass / "
                                             f"{ev[m]['fail42']:.1f}% fail within 60 days" for m in ("H2", "H1", "REF"))
                                 + ". A model of the eval rules on resampled trades, not a promise; the bad-market row uses LIT's 5m "
                                   "entries (2021-25 has no 1m LIT).", "kind": "math"})
    if lb:
        findings.append({"text": "LIT's litbase lines (research/aegis/litbase/lines.json, " + (lb[0]["generated"] or "no date") + "): "
                                 + (f"overall {lbo['status']} ({lbo['action']}); " if lbo else "")
                                 + "; ".join(f"{ln['id']} {ln['status']} (twin {_lb_side(ln['twin'], ln['n'])}, live {_lb_side(ln['live'], ln['n'])})"
                                             for ln in lb)
                                 + ". Warnings only: the owner decides; no rule, size or arming changes by itself (LIT-R04).",
                         "kind": "evidence"})
    n_w = sum(n_warn.values()) + sum(1 for ln in lb if ln["level"] == "warn")
    status = "done" if full["live_signals_total"] >= MIN_N else "partial"
    head = (f"{n_w} health warning{'s' if n_w != 1 else ''} across LIT and ATLAS (warnings only, no bot was changed); "
            f"only {full['live_signals_total']} live signals exist, so mostly the backtest twin can be judged.")
    return {"v": 1, "lane": "health", "title": "Strategy health (ORACLE)", "generated": full["generated"], "status": status,
            "headline": head, "verdict": "WARNINGS ONLY: watch, no change (owner decides)" if n_w else "HEALTHY ON WHAT CAN BE MEASURED",
            "cards": cards,
            "tables": [{"title": "Six checks, last 40 signals per stream (WARN / OK / INSUFFICIENT)",
                        "columns": ["Strategy", "Stream", "Check", "Value", "State", "Rule / note"], "rows": rows},
                       {"title": "Live signals vs their backtest twin",
                        "columns": ["Strategy", "Day", "Live entry ET", "Twin entry ET", "Latency s", "Price vs twin, ticks", "Live R", "Twin R", "Live $ (fleet)", "Accounts"],
                        "rows": pairs}]
                      + ([{"title": "PC board trades from the feed archive (days no trade file has yet; not in the checks)",
                           "columns": ["Day", "Entry ET", "Account", "Board tag", "Side", "Qty", "R", "$", "Counted as", "Why"],
                           "rows": [[t["day"], PN.et_hm(t["entry_t"]), str(t.get("acct")), str(t.get("key")), str(t.get("side")),
                                     str(t.get("qty")), "-" if _num(t.get("r")) is None else f"{_num(t.get('r')):+.2f}", _usd(_num(t.get("usd"))),
                                     NAMES.get(t["as_strategy"], t["as_strategy"]), t["why"]] for t in arch]}] if arch else [])
                      + ([{"title": "50K eval pass chance by market (AEGIS fleet lane, today's policy)",
                           "columns": ["Market", "Pass 30 d", "Fail 30 d", "Pass 60 d", "Fail 60 d", "Pass 6 mo", "Median sessions to pass"],
                           "rows": [[MARKETS[m], f"{ev[m]['pass21']:.1f}%", f"{ev[m]['fail21']:.1f}%", f"{ev[m]['pass42']:.1f}%",
                                     f"{ev[m]['fail42']:.1f}%", f"{ev[m]['pass_6mo']:.1f}%", f"{ev[m]['med_pass']:.0f}"]
                                    for m in ("H2", "H1", "REF")]}] if ev else [])
                      + ([{"title": "LIT litbase lines (warnings only)",
                           "columns": ["Line", "Label", "Red below", "Amber below", "Backtest twin", "Live", "Status", "Action"],
                           "rows": [[ln["id"], ln["label"], ("-" if ln["red_r"] is None else f"{ln['red_r']:+.2f}R") + f" ({_usd(ln['red_usd'])})",
                                     "-" if ln["amber_r"] is None else f"{ln['amber_r']:+.2f}R", _lb_side(ln["twin"], ln["n"]),
                                     _lb_side(ln["live"], ln["n"]), ln["status"], ln["action"]] for ln in lb]}] if lb else []),
            "findings": findings,
            "next": ["Get the PC pushing again (owner's GitHub sign-in): the live stream and the shadow stream both stop at the last push.",
                     "HERMES: record signal, submit, ack and fill times on the PC so entry latency is measured, not inferred from bar times.",
                     "Store the PC's paper ledger (every member signal, armed or not) on the data branch so live shadow signals reach 40 sooner."],
            "files": ["research/aegis/health/SPEC.md", "research/aegis/health/HEALTH.md", "research/aegis/health/health_full.json",
                      "tools/strategy_health.py", "tools/prometheus_nightly.py"]
                     + ((["research/feed_archive"] if (full.get("archive_where") or "").startswith("research/") else [])
                        + ["tools/feed_archive.py"] if arch else [])
                     + (["research/aegis/fleet/results.json"] if ev and os.path.exists(FLEET) else [])
                     + (["research/aegis/litbase/lines.json"] if lb and os.path.exists(LITBASE) else [])}


def health_md(full: dict, site: dict) -> str:
    L = [f"# Strategy health (ORACLE) {full['date']}", "", site["headline"], "",
         f"Rules: `{full['spec']}` (pre-registered). Bars end {full['data_last_bar']}. Warnings only: nothing here changes a bot.", "",
         "| Strategy | Backtest window | Backtest $ | Live signals | Warnings |", "|---|---|---:|---:|---|"]
    for k, v in full["strategies"].items():
        b = v["backtest"]
        L.append(f"| {v['name']} | {b['n']} signals {b['from']}..{b['to']} | {_usd(b['net_usd'])} | {v['live']['n_total']} | {', '.join(v['warnings']) or 'none'} |")
    L += ["", "## Checks", "", "| " + " | ".join(site["tables"][0]["columns"]) + " |", "|" + "---|" * len(site["tables"][0]["columns"])]
    L += ["| " + " | ".join(r) + " |" for r in site["tables"][0]["rows"]]
    L += ["", "## Live vs twin", "", "| " + " | ".join(site["tables"][1]["columns"]) + " |", "|" + "---|" * len(site["tables"][1]["columns"])]
    L += ["| " + " | ".join(r) + " |" for r in site["tables"][1]["rows"]]
    for tb in site["tables"][2:]:
        L += ["", f"## {tb['title']}", "", "| " + " | ".join(tb["columns"]) + " |", "|" + "---|" * len(tb["columns"])]
        L += ["| " + " | ".join(r) + " |" for r in tb["rows"]]
    L += ["", "## Reference (the registered period of the backtest)", ""]
    for k, v in full["strategies"].items():
        r = v["reference"]
        L.append(f"- {v['name']}: {r['from']}..{r['to']}, {r['trades']} trades over {r['sessions']} sessions; MFE P25 of rolling-40 medians "
                 f"{r['mfe_p25_r']} R; signals/week P10 of rolling 40 sessions {r['freq_p10_per_week']}.")
    L += ["", "## Findings", ""] + [f"- [{f['kind']}] {f['text']}" for f in site["findings"]]
    L += ["", "## Live sources read", ""] + [f"- {n}" for n in full["live_notes"]] + [""]
    return "\n".join(L)


def write_all(full: dict, site_path=SITE_OUT, research_dir=RESEARCH) -> list:
    site = site_json(full)
    out = []
    for path, body in ((site_path, json.dumps(site, ensure_ascii=False, separators=(",", ":"))),
                       (os.path.join(research_dir, "health_full.json"), json.dumps(full, indent=1, default=str)),
                       (os.path.join(research_dir, "HEALTH.md"), health_md(full, site))):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        os.replace(tmp, path)
        out.append(path)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=SITE_OUT)
    ap.add_argument("--research-dir", default=RESEARCH)
    ap.add_argument("--date", default=None)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--print", action="store_true")
    ap.add_argument("--feed-archive", default=FEED_ARCHIVE, help="the feed archive folder (default research/feed_archive or "
                    "$FEED_ARCHIVE_DIR; the scratchpad copy while the repo is public)")
    ap.add_argument("--fleet", default=FLEET, help="the AEGIS fleet lane's results.json (pinned copy when absent)")
    ap.add_argument("--litbase", default=LITBASE, help="the litbase lane's lines.json (default research/aegis/litbase/lines.json)")
    a = ap.parse_args(argv)
    full = build(use_cache=not a.no_cache, today=a.date, archive=a.feed_archive, fleet=a.fleet, litbase=a.litbase)
    site = site_json(full)
    if a.print:
        print(health_md(full, site))
    else:
        for p in write_all(full, a.out, a.research_dir):
            print("wrote", os.path.relpath(p, ROOT))
    print("ORACLE health:", site["headline"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
