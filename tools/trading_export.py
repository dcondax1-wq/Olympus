"""TRADING exporter (night-trading, 2026-11-17): the small trade file the Trading page (tools/web_public/trading/) reads.

Writes tools/web_public/trading/trades.json: every 2026 trade of the two shown bots, one compact row each, with its source said
plainly. Read-only: nothing here decides, sizes or routes a trade. BLITZ is hidden (owner 2026-11-15) and never exported.

Sources (futures only, never Yahoo):
  BACKTEST  LIT    research/lab/backtest_live.json "trades" (the live-settings replay, normal sizing: $800 risk up to a 20-pt stop)
            ATLAS  research/second/ema_best.json, md_best.json, sr_best.json (the three members' research trades, their own sizes)
  PAPER     LIT    research/odeon/cloud_trades.json live.ledger (the cloud's paper twin of Zlarior, a snapshot of the dashboard branch)
  LIVE      LIT    research/odeon/cloud_trades.json accounts[] (the PC's closed MFFU eval trades from its heartbeat)
            ALL    data/pc_days/<day>/trades.jsonl.gz (tools/live_trades.py: the PC's data branch, engine/datapipe.py, pulled by
                   tools/data_pull.py or --fetch): every live trade of every account, keyed per account ("ak": z50k Zlarior 50K,
                   z25k2 Zlarior 25K #2, atlas25f ATLAS funded 25K, rapid25 Rapid 25K; no account digits: the repo is public). No branch
                   yet (before the PC's first upload) = no such rows: the file is built from the rest, nothing fails
  replay    tools/web_public/odeon/trades.json ids: a row whose trade Odeon can play gets "odeon" = that reel id
  twin      a LIVE row gets the PAPER trade with the same entry minute ("twin"), and the BACKTEST trade within 10 minutes when there is one
The page adds the PC's newest trades at run time (the ntfy feed's board_trades + "at" per account, ../home.json board.trades);
this file is the history.
Same inputs give the same bytes (no clock, sorted keys, fixed rounding).

  python tools/trading_export.py            # -> tools/web_public/trading/trades.json
  python tools/trading_export.py --check    # exit 1 when the file is stale
  python tools/trading_export.py --fetch    # first git fetch olympus data + copy the day folders (tools/live_trades.fetch_days)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import live_trades as LT  # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "trading", "trades.json")
BT = os.path.join(ROOT, "research", "lab", "backtest_live.json")
CLOUD = os.path.join(ROOT, "research", "odeon", "cloud_trades.json")
ODEON = os.path.join(ROOT, "tools", "web_public", "odeon", "trades.json")
ATLAS = (("EMA", "research/second/ema_best.json"), ("MACD", "research/second/md_best.json"), ("S/R", "research/second/sr_best.json"))
ET = ZoneInfo("America/New_York")
FROM = "2026-01-01"
ATLAS_FUNDED = "2026-11-18"        # the funded 25K's first day, at $0; ledger rows before it are the test account it came from
PERIODS = {"h1": "2026 H1 (picked on)", "h2": "2026 H2 (check)"}


def _load(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _d(x):
    return x if isinstance(x, dict) else {}


def pc_truth(L: dict | None = None, now: float | None = None) -> dict | None:
    """night-1217 (lead: "trades.json shows Zlarior 50K at -$100 while the PC report says +$1,553"): the PC's own number per EVAL account
    from its newest status post (tools/truth_check.truth_of: NinjaTrader's balance), as {"t": when the PC said it, "a": {ak: {"pnl":
    balance - the eval's start}}}. The cloud never gets every fill (combo-lane fills, hand closes, days it never pulled), so the trade list
    alone under-counts; the file carries the PC's truth "as of" its time. Funded accounts (MFFU restarts them at $0 mid-file), a stopped
    bot (paper numbers) and never-bought slots are left out. L = None reads the public status topic (network); None when no post."""
    from tools import truth_check as TC
    if L is None:
        try:
            L, _why = TC.pc_post(_load(os.path.join(ROOT, "tools", "web_public", "status_feed.json"), {}) or {})
        except Exception:  # noqa: BLE001 - offline / no topic: the file keeps its last known truth
            return None
    if not isinstance(L, dict) or TC.bot_stopped(L):
        return None
    t = TC._f(_d(L.get("reporter")).get("t")) or TC._f(L.get("t"))
    if not t:
        return None
    a = {}
    for k, row in (TC.truth_of(L, float(now or t)) or {}).items():
        row = _d(row)
        if k in TC.NOT_BOUGHT or row.get("funded") or row.get("stopped") or not isinstance(row.get("balance"), (int, float)):
            continue
        start = 50000.0 if TC.ACCTS[k]["plan"] in ("builder50k", "rapideod50") else 25000.0
        a[TC.AK[k]] = {"pnl": round(float(row["balance"]) - start, 2)}
    return {"t": int(t), "a": a, "src": "the PC's status post: NinjaTrader balance - the eval's start"} if a else None


def r2(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return round(v, 2) if v == v else None


def et(t: int):
    return dt.datetime.fromtimestamp(int(t), ET)


def row(bot, acct, src, t: dict, member=""):
    e_t = int(t["t"])
    d = et(e_t)
    side = "SHORT" if str(t["side"]).upper().startswith("S") or t.get("dir") == -1 else "LONG"
    risk = r2(t.get("risk_usd"))
    return {"id": f"{src}.{bot.lower()}.{d:%Y-%m-%d_%H%M}_{side.lower()}{'_' + re.sub(r'[^a-z]', '', member.lower()) if member else ''}",
            "bot": bot, "acct": acct, "src": src, "m": member, "day": t.get("day") or f"{d:%Y-%m-%d}", "hm": f"{d:%H:%M}",
            "t": e_t, "xt": int(t["xt"]) if t.get("xt") else None, "side": side, "q": int(t.get("q") or 1),
            "e": r2(t.get("e")), "s": r2(t.get("s")), "tg": r2(t.get("tg")), "x": r2(t.get("x")),
            "k": str(t.get("k") or "").upper()[:12], "usd": r2(t.get("usd")) or 0.0, "r": r2(t.get("r")), "risk": risk}


def backtest_lit(bt: dict) -> list:
    out = []
    for t in bt.get("trades") or []:
        if str(t.get("day")) < FROM or not t.get("entry_t"):
            continue
        out.append(row("LIT", "zlarior", "backtest", {"t": t["entry_t"], "xt": t.get("exit_t"), "side": t["side"], "day": t["day"],
                                                     "q": t.get("qty_total") or t.get("qty"), "e": t.get("entry"), "s": t.get("stop"),
                                                     "tg": t.get("target"), "x": t.get("exit_price"), "k": t.get("exit"),
                                                     "usd": t.get("pnl"), "r": t.get("r"), "risk_usd": t.get("risk_usd")}))
    return out


def backtest_atlas() -> list:
    out = []
    for member, path in ATLAS:
        d = _load(os.path.join(ROOT, path), {}) or {}
        for t in d.get("trades") or []:
            if str(t.get("day")) < FROM or not t.get("entry_t") or not t.get("exit_t"):
                continue
            risk = abs(float(t["entry"]) - float(t["stop"])) * 2 * int(t.get("qty") or 1)
            out.append(row("ATLAS", "atlas", "backtest", {"t": t["entry_t"], "xt": t["exit_t"], "side": "SHORT" if int(t["dir"]) < 0 else "LONG",
                                                         "day": t["day"], "q": t.get("qty"), "e": t["entry"], "s": t["stop"], "tg": t["target"],
                                                         "x": t["exit"], "k": t.get("exit_kind"), "usd": t.get("pnl_usd"), "r": t.get("r"),
                                                         "risk_usd": risk}, member))
    return out


def cloud(c: dict):
    data = (c or {}).get("data") or {}
    led = (data.get("live") or {}).get("ledger") or []
    led = list(led.values()) if isinstance(led, dict) else led
    paper, live = [], []
    for v in led:
        if v.get("entry_t") and v.get("exit_ts") and v.get("exit_px") is not None:
            paper.append(row("LIT", "zlarior", "paper", {"t": v["entry_t"], "xt": v["exit_ts"], "side": v["side"], "day": v.get("day"),
                                                        "q": v.get("qty"), "e": v.get("entry_px"), "s": v.get("stop_px"), "tg": v.get("target_px"),
                                                        "x": v.get("exit_px"), "k": v.get("exit"), "usd": v.get("usd"), "r": v.get("R"),
                                                        "risk_usd": (v.get("risk_pts") or 0) * 2 * (v.get("qty") or 1)}))
    for acc in data.get("accounts") or []:
        if acc.get("kind") == "paper" or "paper" in str(acc.get("name", "")).lower() or "blitz" in str(acc.get("name", "")).lower():
            continue
        acct = "atlas" if re.search(r"25k|atlas", str(acc.get("name", "")), re.I) else "zlarior"
        for t in acc.get("trades") or []:
            if t.get("entry_t") and t.get("exit_t") and t.get("exit_px") is not None:
                live.append(row("LIT" if acct == "zlarior" else "ATLAS", acct, "live",
                                {"t": t["entry_t"], "xt": t["exit_t"], "side": t["side"], "day": t.get("day"), "q": t.get("qty"),
                                 "e": t.get("entry"), "s": t.get("stop"), "tg": t.get("target"), "x": t.get("exit_px"), "k": t.get("exit"),
                                 "usd": t.get("pnl"), "r": t.get("r"), "risk_usd": (t.get("risk_pts") or 0) * 2 * (t.get("qty") or 1)}))
    m = re.search(r"as of (\d{9,11})", str((c or {}).get("source") or ""))
    return paper, live, (int(m.group(1)) if m else None)


def branch_live(pc_days: str | None = None) -> tuple:
    """(rows, info) of the PC's data branch copies (data/pc_days): every closed live trade per account; ([], None) when none"""
    d = pc_days or LT.PC_DAYS
    rows = []
    for t in LT.load(d):
        r = row(t["bot"], "atlas" if t["bot"] == "ATLAS" else "zlarior", "live", {**t, "risk_usd": t.get("risk_usd")}, t.get("m") or "")
        r["id"] = f"live.{t['ak']}.{r['id'].split('.', 2)[2]}"
        r.update({"ak": t["ak"], "an": t["an"], "data": 1})   # never the account digits: the repo is public
        if t.get("book") is not None:                         # the account's real result; the bot's wrong book beside it (LT.BOOK_ONLY)
            r.update({"book": r2(t["book"]), "note": t["note"]})
        rows.append(r)
    ds = LT.days(d)
    return rows, ({"days": len(ds), "from": ds[0], "to": ds[-1], "bars": sorted(LT.bar_days(d))[-60:]} if ds else None)


def default_ak(r) -> str:
    return r.get("ak") or ("atlas25f" if r["bot"] == "ATLAS" else "z50k")


def build(pc_days: str | None = None) -> dict:
    bt = _load(BT, {}) or {}
    lit, atl = backtest_lit(bt), backtest_atlas()
    paper, live, snap_t = cloud(_load(CLOUD, {}) or {})
    for r in live:                                  # the old heartbeat rows: the 50K eval (Zlarior) / ATLAS's account
        r.update({"ak": default_ak(r), "an": LT.acct_name(default_ak(r))})
    dlive, dinfo = branch_live(pc_days)
    have = {(r["ak"], r["t"] // 60) for r in dlive}
    live = dlive + [r for r in live if (r["ak"], r["t"] // 60) not in have]   # the data branch wins; the heartbeat fills older days
    reels = {}
    for t in (_load(ODEON, {}) or {}).get("trades") or []:
        src = {"real": "live"}.get(t.get("src"), t.get("src"))
        e_t = int((t.get("entry") or {}).get("t") or 0)
        reels[(src, t.get("bot"), e_t, t.get("ak") or "")] = t.get("id")
        reels.setdefault((src, t.get("bot"), e_t, ""), t.get("id"))
    rows = lit + atl + paper + live
    for r in rows:
        r["odeon"] = reels.get((r["src"], r["bot"], r["t"], r.get("ak") or "")) or (reels.get((r["src"], r["bot"], r["t"], "")) if not r.get("data") else None)
    by_t = {(p["bot"], p["t"] // 60): p for p in paper}
    for r in live:
        tw = {}
        p = by_t.get((r["bot"], r["t"] // 60))
        if p:
            tw["paper"] = {"usd": p["usd"], "r": p["r"], "k": p["k"], "q": p["q"], "side": p["side"]}
        b = next((x for x in (lit if r["bot"] == "LIT" else atl) if abs(x["t"] - r["t"]) <= 600), None)
        if b:
            tw["backtest"] = {"usd": b["usd"], "r": b["r"], "k": b["k"], "q": b["q"], "side": b["side"]}
        r["twin"] = tw or None
    rows.sort(key=lambda r: (r["t"], r["src"], r["bot"], r["m"]))
    seen, uniq = set(), []
    for r in rows:
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        uniq.append(r)
    upto, accts = {}, {}
    for r in uniq:
        k = f"{r['src']}_{r['bot'].lower()}"
        upto[k] = max(upto.get(k, ""), r["day"])
        if r["src"] == "live":
            a = accts.setdefault(r["ak"], {"name": r["an"], "bot": r["bot"], "n": 0, "from": r["day"], "to": r["day"]})
            a["n"] += 1
            a["to"] = max(a["to"], r["day"])
    for r in uniq:
        r.pop("data", None)
    ref = {}
    for key, name in PERIODS.items():
        p = (bt.get("periods") or {}).get(name)
        if p:
            ref[key] = {k: p.get(k) for k in ("from", "to", "trades", "per_week", "win_pct", "pf", "net", "max_dd", "best_day", "worst_day", "per_month")}
    return {"v": 1, "app": "trading", "from": FROM, "n": len(uniq), "trades": uniq, "upto": upto, "cloud_t": snap_t, "accts": accts,
            "data_branch": dinfo,
            "lit_ref": ref, "built_from": (bt.get("meta") or {}).get("built"),
            "sources": {"backtest": "BACKTEST: LIT = research/lab/backtest_live.json (the live-settings replay, normal size: $800 risk up to a "
                                    "20-pt stop); ATLAS = research/second/*_best.json (the 3 members' research trades). Replays on TradingView "
                                    "CME NQ1! futures bars, costs in. Not money made.",
                        "paper": "PAPER: the cloud's paper twin of Zlarior (research/odeon/cloud_trades.json, the dashboard branch's ledger).",
                        "live": "LIVE: the PC's real MFFU trades per account: the data branch's daily upload (every trade, "
                                "tools/live_trades.py), the old heartbeat snapshot before it, and at run time the PC's 15-minute feed."}}


def strategy_of(r: dict, live: list) -> tuple:
    """night-payday 12-15 (lead): (the strategy that FIRED a live fill, its ATLAS member). A row's "bot" used to be its ACCOUNT's bot,
    so the ATLAS signals the Zlarior accounts take (the combo lane: Dec 2 02:30 MACD, Dec 4 10:15 S/R, Dec 9 03:05 EMA / 09:30 MACD)
    were summed as LIT: "LIT -$1,760" = paper -$1,538 + real LIT signals -$992 + ATLAS signals +$770. A fill is ATLAS when it carries
    an ATLAS member, sits on an ATLAS account, enters the same minute + side as a live ATLAS-member fill, or the live-gap journal
    names it as a combo-lane fill (combo_rows); else LIT."""
    if r.get("m"):
        return "ATLAS", r["m"]
    acct_bot = (LT.ACCOUNTS.get(r.get("ak") or "") or (None, None))[1]
    k = (int(r.get("t") or 0) // 60, r.get("side"))
    twin = next((x for x in live if x is not r and x.get("m") and (int(x.get("t") or 0) // 60, x.get("side")) == k), None)
    if twin:
        return "ATLAS", twin["m"]
    if acct_bot == "ATLAS":
        return "ATLAS", ""
    m = combo_rows().get((r.get("ak"), r.get("day"), r.get("hm"), r.get("side")))
    if m is not None:
        return "ATLAS", m
    return "LIT", ""


_COMBO = None


def combo_rows() -> dict:
    """12-25: {(account, day, "HH:MM", side): member} of the combo-lane fills the live-gap journal names (kind COMBO). Dec 22 04:10 was
    ATLAS's MACD signal on both Zlarior accounts, but the funded 25K did not take it, so no fill carried the member and -$171.80 went to LIT."""
    global _COMBO
    if _COMBO is None:
        _COMBO = {}
        try:
            with open(os.path.join(ROOT, "research", "livegap", "journal.jsonl"), encoding="utf-8") as f:
                for line in f:
                    try:
                        j = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(j, dict) and j.get("kind") == "COMBO" and j.get("bot") == "ATLAS":
                        m = re.search(r"ATLAS (MACD|EMA|S/?R)\b", str(j.get("detail") or ""))
                        _COMBO[(j.get("account"), j.get("day"), j.get("when"), j.get("side"))] = {"SR": "S/R"}.get(m.group(1), m.group(1)) if m else ""
        except OSError:
            pass
    return _COMBO


REAL_DAYS = [   # what NinjaTrader really paid where the bot's book differs or the fill never reached the cloud (12-26, research/handoff/2026-12-07/weird/REPORT.md)
    # Dec 2: the owner moved the funded account's stop to breakeven, out at -$1; the bot booked the model's +$676.20 target (every other account hit it; "sr" = the signal's own R, what the bot-health light judges)
    {"ak": "atlas25f", "t": 1796196600, "set": {"usd": -1.0, "r": -0.01, "k": "BE", "x": 27258.0, "sr": 7.77, "book": 676.2,
     "note": "Stop moved to breakeven by hand: the account made about -$1. The bot's own book said +$676.20."}},
    # Nov 20: the funded account's best day, never uploaded (balance $25,401.38 that day = -$112.80 + $514.18)
    {"ak": "atlas25f", "t": 1795164300, "add": {"acct": "atlas", "ak": "atlas25f", "an": "ATLAS funded 25K", "bot": "ATLAS", "day": "2026-11-20", "e": 26380.75,
     "hm": "03:45", "id": "live.atlas25f.2026-11-20_0345_short_ema", "k": "TARGET", "m": "EMA", "odeon": None, "q": 1, "r": 6.63, "risk": 77.5, "s": 26419.5,
     "side": "SHORT", "src": "live", "t": 1795164300, "tg": 26122.75, "twin": None, "usd": 514.18, "x": 26122.75, "xt": 1795176603}},
]


def real_days(b: dict) -> dict:
    """REAL_DAYS on the merged file: a booked row that is not what the account made is corrected, a real fill the cloud never got is added."""
    for f in REAL_DAYS:
        row = next((r for r in b["trades"] if r.get("src") == "live" and r.get("ak") == f["ak"] and int(r.get("t") or 0) // 60 == f["t"] // 60), None)
        if row and f.get("set"):
            row.update(f["set"])
        elif row is None and f.get("add") and f["ak"] in b.get("accts", {}):
            b["trades"].append(dict(f["add"]))
            ac = b["accts"][f["ak"]]
            ac["n"] += 1
            ac["from"], ac["to"] = min(ac["from"], f["add"]["day"]), max(ac["to"], f["add"]["day"])
    b["trades"].sort(key=lambda r: (r["t"], r["src"], r["bot"], r.get("m") or ""))
    b["n"] = len(b["trades"])
    return b


def money(rows: list, accts: dict, pt: dict | None = None) -> dict:
    """The REAL money of the file: src="live" rows only (backtest and paper are never money), by the strategy that fired each fill and
    by account. The booked $ is the PC ledger's: the model's exit price, copied to every account that took the signal (the cloud gets
    no per-account exit fill), so an account's sum can differ from its balance; tools/truth_check.py compares the two.
    night-1217: pt = the file's "pc_truth" (pc_truth()): each eval account's row also carries the PC's own number, pc_usd = NinjaTrader
    balance - the eval's start (the truth), pc_t = when the PC said it, unlisted = pc_usd - usd (real $ of fills this file never got:
    combo-lane fills, hand closes, days the cloud never pulled)."""
    by_s, by_a, pap = {}, {}, {"n": 0, "usd": 0.0}
    for r in rows:
        u = float(r.get("usd") or 0)
        if r.get("src") == "paper":
            pap["n"] += 1
            pap["usd"] = round(pap["usd"] + u, 2)
        if r.get("src") != "live":
            continue
        s = by_s.setdefault(r["bot"], {"n": 0, "usd": 0.0})
        s["n"] += 1
        s["usd"] = round(s["usd"] + u, 2)
        test = r.get("ak") == "atlas25f" and r["day"] < ATLAS_FUNDED     # the passed test account's trades are not the funded account's money
        a = by_a.setdefault("atlas25e" if test else r.get("ak") or "?", {"name": "ATLAS 25K test (passed)" if test else r.get("an"), "n": 0, "usd": 0.0, "LIT": 0.0, "ATLAS": 0.0, "from": r["day"], "to": r["day"]})
        a["n"] += 1
        a["usd"] = round(a["usd"] + u, 2)
        a[r["bot"]] = round(a.get(r["bot"], 0.0) + u, 2)
        a["from"], a["to"] = min(a["from"], r["day"]), max(a["to"], r["day"])
    pa = _d(_d(pt).get("a"))
    pct = int(_d(pt).get("t") or 0)
    for ak, v in sorted(pa.items()):
        v = _d(v)
        if not isinstance(v.get("pnl"), (int, float)) or isinstance(v.get("pnl"), bool) or not pct:
            continue
        a = by_a.setdefault(ak, {"name": LT.acct_name(ak), "n": 0, "usd": 0.0, "LIT": 0.0, "ATLAS": 0.0, "from": None, "to": None})
        a["pc_usd"], a["pc_t"] = round(float(v["pnl"]), 2), pct
        a["unlisted"] = round(a["pc_usd"] - a["usd"], 2)
    out = {"basis": "src=live rows only (real MFFU fills), by the strategy that fired each fill and by account; backtest and paper are not money",
           "by_strategy": by_s, "by_account": by_a, "paper_not_money": pap,
           "caveat": "booked $ = the PC ledger's model exit price, the same $ on every account that took the signal; the balance is the truth"}
    if pa and pct:
        out["pc_note"] = ("pc_usd = the PC's NinjaTrader balance - the eval's start (the truth) as of pc_t; unlisted = real $ of fills "
                          "this file never got (combo-lane fills, hand closes, days the cloud never pulled)")
    return out


def scrub(bundle: dict) -> dict:
    """ASCEND 3.7 (audit finding 13, 2026-12-09): the file is public, so no live row may carry a PC slot id. Every live row's "ak" goes
    through live_trades.public_key (acctb25k_2x -> z25k2; an unknown id -> an opaque "new_xxxxxx"), its "an" / "id" follow, rows that
    now share an id are kept once, and "accts" is rebuilt from the rows. Also scrubs the account digits (a4). Same input, same output."""
    b = json.loads(json.dumps(bundle))
    seen, rows = set(), []
    for r in b.get("trades") or []:
        if r.get("src") == "live":                    # an older file whose row still carries the bot's wrong book (LT.BOOK_ONLY)
            r = LT.true_fill(r)
        if r.get("src") == "live" and r.get("ak"):
            nk = LT.public_key(r["ak"]) or "new_000000"
            if nk != r["ak"]:
                if str(r.get("id") or "").startswith(f"live.{r['ak']}."):
                    r["id"] = f"live.{nk}." + str(r["id"])[len(f"live.{r['ak']}."):]
                r["ak"] = nk
            r["an"] = LT.acct_name(nk)
        r.pop("a4", None)
        if r.get("id") in seen:
            continue
        seen.add(r.get("id"))
        rows.append(r)
    live = [r for r in rows if r.get("src") == "live"]
    for r in live:                                   # night-payday: "bot" = the strategy that fired the fill, the account stays in ak / an
        r["bot"], m = strategy_of(r, live)
        if m and not r.get("m"):
            r["m"] = m
    lit_min = {(int(r.get("t") or 0) // 60, r.get("side")) for r in live if r["bot"] == "LIT"}
    rows = [r for r in rows if not (r.get("src") == "paper" and (int(r.get("t") or 0) // 60, r.get("side")) in lit_min)]   # the paper twin of a real fill
    upto = {}
    for r in rows:
        k = f"{r.get('src')}_{str(r.get('bot')).lower()}"
        upto[k] = max(upto.get(k, ""), r.get("day") or "")      # a row without a day (an old backtest row) never stops the export
    if b.get("upto") is not None:
        b["upto"] = {**{k: v for k, v in b["upto"].items() if not k.startswith(("live_", "paper_"))}, **upto}
    b["trades"] = rows
    b["n"] = len(rows)
    accts = {}
    for r in rows:
        if r.get("src") == "live" and r.get("ak"):
            ac = accts.setdefault(r["ak"], {"name": r.get("an"), "bot": (LT.ACCOUNTS.get(r["ak"]) or (None, None))[1] or r.get("bot"),
                                            "n": 0, "from": r["day"], "to": r["day"]})
            ac["n"] += 1
            ac["from"], ac["to"] = min(ac["from"], r["day"]), max(ac["to"], r["day"])
    b["accts"] = accts
    b["money"] = money(rows, accts, b.get("pc_truth"))
    return b


def dump(bundle: dict) -> str:
    return json.dumps(scrub(bundle), sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="exit 1 when trades.json would change")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--fetch", action="store_true", help="first make the PC's last 5 finished sessions complete in data/pc_days/ (asks the PC "
                    "over ntfy for a missing / mid-session / incomplete day: tools/live_trades.fetch_days)")
    ap.add_argument("--pc", action="store_true", help="read the PC's newest status post for each eval account's balance truth (on with --fetch)")
    ap.add_argument("--pc-days", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--pc-post", default=None, help=argparse.SUPPRESS)       # tests: a merged status post file instead of the network
    a = ap.parse_args(argv)
    post = None
    if a.fetch and a.pc_days is None:
        # day-1220-dataflow: the PC's newest status post names each account's last fill day; a finished session whose folder is missing,
        # was packed mid-session or lacks such a fill is asked from the PC again before the rebuild (tools/live_trades.fetch_days)
        try:
            from tools import truth_check as TC
            post, _why = TC.pc_post(_load(os.path.join(ROOT, "tools", "web_public", "status_feed.json"), {}) or {})
        except Exception:  # noqa: BLE001 - offline: the day folders are checked on their own
            post = None
        print(LT.fetch_days(fills=LT.pc_fills(post))[1])
    text = dump(build(a.pc_days))
    old_live = [t for t in ((_load(a.out, {}) or {}).get("trades") or []) if t.get("src") == "live"]
    if a.pc_days is None and old_live:
        # day-stalefiles 2026-12-03: the cloud only holds the PC's last few days (data/pc_days/, ntfy answers), so a rebuild has FEWER live
        # rows per account than the file: carry the older real rows forward (by id, no digits) instead of dropping them
        # day-alarms 2026-12-15: this used to KEEP the whole old file whenever the rebuild had fewer live rows than it (a container
        # without data/pc_days, or one whose pull held fewer days than the file), so trades.json froze for 10 days while the PC traded.
        # Now every run merges: the rebuild's rows (newest days) + the file's older real rows, once each (by id and by account+minute).
        b = json.loads(text)
        have = {t.get("id") for t in b["trades"]}
        have_min = {(t.get("ak"), int(t.get("t") or 0) // 60) for t in b["trades"] if t.get("src") == "live"}
        lost = [t for t in old_live if t.get("id") not in have and (t.get("ak"), int(t.get("t") or 0) // 60) not in have_min]
        ob = (_load(a.out, {}) or {}).get("data_branch") or None
        if ob and (not b.get("data_branch") or str(ob.get("to") or "") > str(b["data_branch"].get("to") or "")):
            b["data_branch"] = ob                          # no newer PC day folders here: keep what the file already knew
            text = dump(b)
        elif ob and b.get("data_branch") and str(ob.get("from") or "9") < str(b["data_branch"].get("from") or ""):
            # day-1220-dataflow: this container holds only the last few PC days: the file's span stays from its first day (a pull of
            # 5 days said "days 5 from 12-14" over 58 days of history)
            nb = b["data_branch"]
            extra = sum(1 for d in nb.get("bars") or [] if d > str(ob.get("to") or ""))
            b["data_branch"] = {**nb, "from": ob["from"], "days": int(ob.get("days") or 0) + max(extra, 1 if nb.get("to", "") > ob.get("to", "") else 0),
                                "bars": sorted(set(ob.get("bars") or []) | set(nb.get("bars") or []))[-60:]}
            text = dump(b)
        if lost:
            for t in lost:
                t.pop("a4", None)
            b["trades"] = sorted(b["trades"] + lost, key=lambda r: (r["t"], r["src"], r["bot"], r.get("m") or ""))
            b["n"] = len(b["trades"])
            b["accts"] = {}
            for r in b["trades"]:
                if r.get("src") == "live" and r.get("ak"):
                    ac = b["accts"].setdefault(r["ak"], {"name": r.get("an"), "bot": r["bot"], "n": 0, "from": r["day"], "to": r["day"]})
                    ac["n"] += 1
                    ac["from"], ac["to"] = min(ac["from"], r["day"]), max(ac["to"], r["day"])
            for r in b["trades"]:
                k = f"{r['src']}_{r['bot'].lower()}"
                b["upto"][k] = max(b["upto"].get(k, ""), r["day"])
            text = dump(b)
    if a.pc_days is None:
        text = dump(real_days(json.loads(text)))
    # night-1217: the PC's balance truth per eval account ("as of" the PC's post). Online runs (--fetch / --pc) read it fresh; every other
    # run keeps the file's last known one (with its own time), so a plain rebuild never drops it and --check stays byte-stable
    pt = None
    if a.pc_post:
        pt = pc_truth(_load(a.pc_post, None))
    elif a.fetch or a.pc:
        pt = pc_truth(post) if post else pc_truth()
    old_pt = (_load(a.out, {}) or {}).get("pc_truth")
    if pt is None and isinstance(old_pt, dict) and old_pt.get("a"):
        pt = old_pt
    if pt:
        b = json.loads(text)
        b["pc_truth"] = pt
        text = dump(b)
    if a.check:
        try:
            with open(a.out, encoding="utf-8") as fh:
                same = fh.read() == text
        except OSError:
            same = False
        print("trades.json is current" if same else "trades.json is STALE: run python tools/trading_export.py")
        return 0 if same else 1
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    b = json.loads(text)
    print(f"wrote {a.out}: {b['n']} trades ({', '.join(f'{k} to {v}' for k, v in sorted(b['upto'].items()))})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
