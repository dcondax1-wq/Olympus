"""LEAK LEDGER (find-leak-ledger, 2026-12-02): every $ the live accounts made differently from the backtest of the same days.
READ ONLY: never trades, routes, sizes, arms or edits live code / live_model*.json / control/. Writes research/leaks/ledger.json
(every row + totals) and tools/web_public/trading/leaks.json (the phone's small weekly card: "this week the bots leaked $X vs
the backtest: biggest = ...").

    python -X utf8 tools/leak_ledger.py            # rebuild from the files in the repo, print the tables
    python -X utf8 tools/leak_ledger.py --live     # + read the PC's newest status post (ntfy, read only): NinjaTrader's realized $
                                                   #   today per account vs the bot's booked trades -> research/leaks/nt_days.jsonl
    python -X utf8 tools/leak_ledger.py --print    # print only, write nothing

$ = live minus the backtest twin of the same trade at the account's own size, costs in. Minus = money LEAKED; plus = a WINDFALL
(live beat the backtest: a dodged loser, a lucky hand close; luck, not a plan). Every row gets ONE bucket:
  missed entry      the twin traded, the account did not (PC / bot off, feed gap)
  late entry        the fill is worse than the plan because the price moved in the 3-5 s the order took (measured fills)
  entry slippage    the fill vs the plan where the delay is not measured (the PC's fill check)
  exit slippage     the rest of a traded trade's difference (stop fills, rounding) once the entry part is taken out
  size mismatch     live micros != the account's own sizing rule
  hand intervention the owner closed / moved it by hand (NinjaTrader's realized $ is the live number), or a record his hand
                    close left stuck blocked a later trade
  not armed         the bot ran but the account was not armed
  platform error    NinjaTrader refused / a bot bug (torn state file, wrong account name)
  other             a NinjaTrader-vs-bot difference with no known cause yet (--live)
Not a leak ($0, listed): one position at a time / size 0 by the account's own rule.

Sources, oldest first; a newer source replaces an older one for the same trade (account + day + HH:MM):
  research/livegap/daily.json              tools/livegap_daily.py: twin vs live per account per day (Oct 26 -> its bars_to)
  research/missed-audit-*/rows.json        the newest missed-trade audit: every signal x lane, at the lane's own size
  research/leaks-*/evidence.json           hand closes / moves with NinjaTrader's realized $, and the PC's entry fill checks
  research/atlasfill/forensics.json        measured entry fills (ticks vs the model, latency) Nov 6-20
  research/leaks/nt_days.jsonl             --live: NinjaTrader's realized $ per account per day vs the bot's booked $
Per trade: gap = live - twin; the entry part (fill ticks x micros x $0.50) goes to late entry / entry slippage, the remainder to
the trade's own bucket ("traded" -> exit slippage). Tests: python -X utf8 -m tests.test_leak_ledger.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "research", "leaks", "ledger.json")
PHONE = os.path.join(ROOT, "tools", "web_public", "trading", "leaks.json")
NT_DAYS = os.path.join(ROOT, "research", "leaks", "nt_days.jsonl")
ET = ZoneInfo("America/New_York")
TICK_USD = 0.50                     # 1 MNQ tick a micro
NT_MIN = 20.0                       # $: a NinjaTrader-vs-bot day difference below this is commissions / rounding
BUCKETS = ("missed entry", "late entry", "entry slippage", "exit slippage", "size mismatch", "hand intervention", "not armed",
           "platform error", "other")
NAMES = {"z50k": "Zlarior 50K", "atlas25": "ATLAS 25K", "z25k2": "Zlarior 25K #2", "rapid25k": "Rapid EOD 25K"}
PC_IDS = {"mffu50k_eval": "z50k", "atlas": "atlas25", "b25k_2": "z25k2", "rapid": "rapid25k"}
MONTHS = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}


def _f(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float("inf") else None


def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def newest(pattern):
    """The newest dated research folder's file (research/missed-audit-2026-12-01/rows.json ...), None when there is none."""
    hits = sorted(glob.glob(os.path.join(ROOT, pattern)))
    return hits[-1] if hits else None


def acct_key(name: str) -> str | None:
    """'Zlarior 50K (ATLAS combo)' -> z50k, 'ATLAS funded 25K' / 'ATLAS 25K (eval ...)' -> atlas25, ... None = unknown."""
    s = str(name or "").lower()
    if s in NAMES:
        return s
    if "rapid" in s:
        return "rapid25k"
    if "25k #2" in s or "25k#2" in s or s == "z25k2":
        return "z25k2"
    if "50k" in s:
        return "z50k"                    # 'Zlarior 50K (ATLAS combo)' is the 50K, not ATLAS's own account
    if "atlas" in s:
        return "atlas25"
    if "zlarior" in s:
        return "z50k"
    return None


def hhmm(when) -> str:
    """'Tue Nov 03 15:39' / '15:39' -> '15:39'."""
    m = re.search(r"(\d{1,2}):(\d{2})", str(when or ""))
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else "??:??"


def bucket_of(cause: str) -> str | None:
    """A source's cause text -> the ledger bucket; None = not a leak (by rule / live = twin)."""
    c = str(cause or "").lower()
    if not c or "live = the lane's twin" in c or c == "traded":
        return "traded"
    if "one position" in c or "size 0" in c or "sizing 0" in c or "by rule" in c:
        return None
    if "not armed" in c or "re-set up" in c or "re-armed" in c:
        return "not armed"
    if "hand close" in c or "hand-close" in c or "by hand" in c:
        return "hand intervention"
    if "refused" in c or "torn" in c or "disarmed" in c or "bug" in c or "rejected" in c or "disconnect" in c:
        return "platform error"
    if "pc bot off" in c or "bot off" in c or "feed gap" in c or "never routed" in c or "missed" in c:
        return "missed entry"
    if "size" in c:
        return "size mismatch"
    return "other"


_ID_RX = re.compile(r"(MFFU[A-Z]*|Sim|APEX[A-Z]*|LUCID[A-Z]*)?(?:…|\.\.\.)\d{3,}|MFFU[A-Z]*\d{3,}")


def mask_ids(text):
    """'[ATLAS ...6018]' / 'MFFUSFBLDR…6018' / 'MFFUEVBLDR123456' -> '[ATLAS …]' / '…': never an account id fragment."""
    return _ID_RX.sub("…", text) if isinstance(text, str) else text


class Ledger:
    def __init__(self):
        self.trades: dict = {}          # (acct, day, HH:MM, lane) -> trade
        self.notes: list = []

    def put(self, acct, day, when, lane, *, twin, live, bucket, evidence, src, est=False, qty=None):
        evidence = mask_ids(evidence)       # landing 12-03: the repo is public; no account id digits in the ledger's evidence
        k = (acct, day, hhmm(when), str(lane or "").split(" (")[0])
        old = self.trades.get(k) or {}
        self.trades[k] = {**old, "acct": acct, "day": day, "when": hhmm(when), "lane": k[3], "twin": _f(twin), "live": _f(live),
                          "bucket": bucket, "evidence": evidence, "src": src, "est": bool(est), "qty": qty or old.get("qty")}

    def entry(self, acct, day, when, lane, ticks, qty, bucket, evidence):
        k = (acct, day, hhmm(when), str(lane or "").split(" (")[0])
        t = self.trades.setdefault(k, {"acct": acct, "day": day, "when": hhmm(when), "lane": k[3], "twin": None, "live": None,
                                       "bucket": "traded", "evidence": "", "src": "fills", "est": False, "qty": qty})
        t["entry"] = {"usd": round(-float(ticks) * int(qty) * TICK_USD, 2), "ticks": ticks, "bucket": bucket, "evidence": evidence}

    def rows(self) -> list:
        """One row per (trade, bucket) $: the entry part and the remainder."""
        out = []
        for k in sorted(self.trades, key=lambda k: (k[1], k[2], k[0])):
            t = self.trades[k]
            gap = None if t["twin"] is None or t["live"] is None else round(t["live"] - t["twin"], 2)
            e = t.get("entry")
            base = {"day": t["day"], "when": t["when"], "acct": t["acct"], "account": NAMES.get(t["acct"], t["acct"]),
                    "lane": t["lane"], "twin_usd": t["twin"], "live_usd": t["live"], "est": t["est"]}
            if e:
                out.append({**base, "bucket": e["bucket"], "usd": e["usd"], "evidence": e["evidence"], "src": "fills"})
            if t["bucket"] is None:
                out.append({**base, "bucket": "by rule", "usd": 0.0, "evidence": t["evidence"], "src": t["src"]})
                continue
            if gap is None:
                continue
            rest = round(gap - (e["usd"] if e else 0.0), 2)
            b = "exit slippage" if t["bucket"] == "traded" else t["bucket"]
            if abs(rest) >= 0.005 or b != "exit slippage":
                out.append({**base, "bucket": b, "usd": rest, "evidence": t["evidence"], "src": t["src"]})
        return out


def from_livegap(L: Ledger, path=None, before=None):
    d = _load(path or os.path.join(ROOT, "research", "livegap", "daily.json")) or {}
    n = 0
    for r in d.get("rows") or []:
        day = r.get("day")
        if before and day and day >= before:
            continue                     # the newer missed-trade audit owns these days (lane sizes, not an estimated risk)
        for x in r.get("diffs") or []:
            kind = str(x.get("kind") or "")
            det = str(x.get("detail") or "")
            if kind not in ("MISSED", "EXTRA"):
                continue                 # SLIPPED / SIZE rows of livegap are at an ESTIMATED size: measured fills replace them
            usd = _f(x.get("usd")) or 0.0
            twin = round(-usd, 2) if kind == "MISSED" else 0.0
            live = 0.0 if kind == "MISSED" else usd
            L.put(r.get("account"), day, x.get("when"), x.get("bot") or "", twin=twin, live=live,
                  bucket=bucket_of(det) or "other", evidence=det[:220], src="livegap")
            n += 1
        if not r.get("diffs") and r.get("twin_trades") and r.get("live_trades") == r.get("twin_trades"):
            L.put(r.get("account"), day, "00:00", "day", twin=r.get("twin_usd"), live=r.get("live_usd"), bucket="traded",
                  evidence="live = twin (livegap day row)", src="livegap")
    return d.get("bars_to"), n


def from_missed(L: Ledger, path=None):
    path = path or newest("research/missed-audit-*/rows.json")
    d = _load(path) if path else None
    if not d:
        return None
    for r in d.get("rows") or []:
        a = acct_key(r.get("account") or r.get("acct"))
        if a is None:
            continue
        b = bucket_of(r.get("cause"))
        L.put(a, r.get("day"), r.get("when"), r.get("lane"), twin=r.get("twin_usd"), live=r.get("live_usd"), bucket=b,
              evidence=str(r.get("evidence") or r.get("cause") or "")[:220], src=os.path.relpath(path, ROOT), qty=r.get("lane_qty"))
    return d.get("from")


def from_forensics(L: Ledger, path=None):
    d = _load(path or os.path.join(ROOT, "research", "atlasfill", "forensics.json")) or {}
    for r in d.get("fills") or []:
        a = "z50k" if r.get("bot") == "LIT" else "atlas25"
        day, t = r.get("day"), None
        # the forensics rows carry no clock time: match the trade of that account / day already in the ledger
        same = [k for k in L.trades if k[0] == a and k[1] == day]
        when = same[0][2] if len(same) == 1 else "00:00"
        lane = same[0][3] if len(same) == 1 else ("LIT" if a == "z50k" else "ATLAS")
        lat = r.get("latency_s")
        L.entry(a, day, when, lane, _f(r.get("ticks_vs_model")) or 0.0, int(r.get("qty") or 0), "late entry",
                f"filled {r.get('ticks_vs_model')} ticks past the model, {lat} s after the bar open; the price moved "
                f"{r.get('ticks_vs_open')} ticks from the open in that time (research/atlasfill/forensics.json)")


def from_evidence(L: Ledger, path=None):
    path = path or newest("research/leaks-*/evidence.json")
    d = _load(path) if path else None
    if not d:
        return
    rel = os.path.relpath(path, ROOT)
    for r in d.get("rows") or []:
        L.put(acct_key(r.get("acct")) or r.get("acct"), r.get("day"), r.get("when"), r.get("lane"), twin=r.get("twin_usd"),
              live=r.get("live_usd"), bucket=r.get("bucket") or "other", evidence=r.get("evidence") or "", src=rel,
              est=r.get("est"), qty=r.get("qty"))
    for r in (d.get("entry_fills") or {}).get("rows") or []:
        L.entry(acct_key(r.get("acct")) or r.get("acct"), r.get("day"), r.get("when"), r.get("lane"), _f(r.get("ticks")) or 0.0,
                int(r.get("qty") or 0), "entry slippage", f"{r.get('ticks')} ticks vs the plan ({r.get('src')})")


def from_nt_days(L: Ledger, path=NT_DAYS):
    """--live rows: a day whose NinjaTrader realized $ differs from the bot's booked $ by >= NT_MIN with no trade of the ledger
    explaining it -> 'other' (the owner can name the cause; a later evidence row replaces it)."""
    try:
        with open(path, encoding="utf-8") as fh:
            rows = [json.loads(x) for x in fh if x.strip()]
    except OSError:
        return
    last = {}
    for r in rows:
        last[(r.get("acct"), r.get("day"))] = r
    for (a, day), r in last.items():
        diff = _f(r.get("diff"))
        if diff is None or abs(diff) < NT_MIN:
            continue
        mine = [t for k, t in L.trades.items() if k[0] == a and k[1] == day and t["src"] != "nt_days"]
        if any(t.get("live") is not None and t["src"] != "livegap" for t in mine):
            continue                     # an evidence / audit row already carries NinjaTrader's number for that day
        L.put(a, day, "23:59", "day", twin=r.get("bot_usd"), live=r.get("nt_usd"), bucket="other", src="nt_days",
              evidence=f"NinjaTrader realized ${_f(r.get('nt_usd')):+,.2f} vs the bot's booked ${_f(r.get('bot_usd')):+,.2f} "
                       "(cause not known yet: hand move? partial? check the day)")


def live_snapshot(lite: dict, now=None) -> list:
    """The PC status post (tools/board.fetch_lite) -> [{day, acct, nt_usd, bot_usd, diff}] for today's trading day: NinjaTrader's
    realized $ today ('nt' rows: [last4, id, state, pos, cash, realized_today, ...]) vs the bot's booked trades of today ('at')."""
    from engine.live import trading_day
    now = int(now or lite.get("t") or 0)
    day = trading_day(now)
    bot = collections.defaultdict(float)
    for a in ((lite.get("at") or {}).get("a") or []):
        k = PC_IDS.get(a.get("id"))
        for tr in a.get("tr") or []:
            try:
                if trading_day(int(tr[1] or tr[0])) == day and _f(tr[8]) is not None:
                    bot[k] += float(tr[8])
            except (IndexError, TypeError, ValueError):
                continue
    out = []
    for row in ((lite.get("nt") or {}).get("a") or []):
        try:
            k = PC_IDS.get(row[1])
            rz = _f(row[5])
        except (IndexError, TypeError):
            continue
        if k is None or rz is None or str(row[2]) != "F":
            continue                     # only a FLAT account's realized $ is final for the trades it closed
        out.append({"day": day, "acct": k, "nt_usd": rz, "bot_usd": round(bot.get(k, 0.0), 2), "diff": round(rz - bot.get(k, 0.0), 2),
                    "t": now})
    return out


def week_of(day: str) -> str:
    d = dt.date.fromisoformat(day)
    return (d - dt.timedelta(days=d.weekday())).isoformat()


def summarize(rows: list, today: str | None = None) -> dict:
    by_b = collections.defaultdict(lambda: {"leaked": 0.0, "windfall": 0.0, "n": 0})
    by_w = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in rows:
        b = r["bucket"]
        if b == "by rule":
            continue
        u = float(r["usd"])
        by_b[b]["leaked" if u < 0 else "windfall"] += u
        by_b[b]["n"] += 1
        by_w[week_of(r["day"])][b] += u
    leaks = sorted((r for r in rows if r["usd"] < 0), key=lambda r: r["usd"])
    # the top leaks by cause: rows sharing a bucket + day + evidence head are one event (the 11-27 torn state hit 2 accounts)
    ev = collections.OrderedDict()
    for r in leaks:
        k = (r["bucket"], r["day"], r["when"])      # one signal = one event (the 11-27 torn state hit 2 accounts at 10:10)
        e = ev.setdefault(k, {"bucket": r["bucket"], "day": r["day"], "usd": 0.0, "accounts": [], "evidence": r["evidence"]})
        e["usd"] = round(e["usd"] + r["usd"], 2)
        if r["account"] not in e["accounts"]:
            e["accounts"].append(r["account"])
    top = sorted(ev.values(), key=lambda e: e["usd"])[:5]
    tot_l = round(sum(v["leaked"] for v in by_b.values()), 2)
    tot_w = round(sum(v["windfall"] for v in by_b.values()), 2)
    return {"buckets": {b: {k: round(v, 2) if isinstance(v, float) else v for k, v in by_b[b].items()} for b in BUCKETS if b in by_b},
            "weeks": {w: {b: round(u, 2) for b, u in sorted(v.items())} for w, v in sorted(by_w.items())},
            "leaked": tot_l, "windfall": tot_w, "net": round(tot_l + tot_w, 2), "top5": top}


def phone_card(rows: list, today: str) -> dict:
    """The phone's weekly card: this week (Mon..) leaked $, the biggest leak, and the running total since live."""
    wk = week_of(today)
    this = [r for r in rows if r["bucket"] != "by rule" and week_of(r["day"]) == wk]
    s, alls = summarize(this), summarize(rows)
    big = s["top5"][0] if s["top5"] else None
    if big:
        line = (f"This week the bots leaked ${-s['leaked']:,.0f} vs the backtest: biggest = {big['bucket']} {big['day'][5:]} "
                f"(${-big['usd']:,.0f}, {', '.join(big['accounts'])})")
    else:
        line = "This week the bots leaked $0 vs the backtest"
    if s["windfall"] > 0:
        line += f"; +${s['windfall']:,.0f} came the other way (luck, not a plan)"
    return {"v": 1, "made": dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M ET"), "week": wk, "line": line,
            "week_leaked": s["leaked"], "week_windfall": s["windfall"], "week_net": s["net"],
            "week_buckets": {b: round(v["leaked"] + v["windfall"], 2) for b, v in s["buckets"].items()},
            "since_live": {"leaked": alls["leaked"], "windfall": alls["windfall"], "net": alls["net"],
                           "top": [{"bucket": e["bucket"], "day": e["day"], "usd": e["usd"]} for e in alls["top5"][:3]]},
            "src": "tools/leak_ledger.py (live minus the backtest of the same trades, costs in; minus = leaked)"}


def build(paths=None) -> tuple:
    paths = paths or {}
    L = Ledger()
    audit_from = None
    mpath = paths.get("missed") or newest("research/missed-audit-*/rows.json")
    if mpath:
        audit_from = (_load(mpath) or {}).get("from")
    from_livegap(L, paths.get("livegap"), before=audit_from)
    from_missed(L, mpath)
    from_evidence(L, paths.get("evidence"))
    from_forensics(L, paths.get("forensics"))
    from_nt_days(L, paths.get("nt_days") or NT_DAYS)
    rows = L.rows()
    return rows, summarize(rows)


def table(rows, s) -> list:
    out = ["LEAK LEDGER: live minus the backtest of the same trades (minus = leaked, plus = windfall)", ""]
    out.append(f"{'bucket':18} {'leaked':>10} {'windfall':>10} {'rows':>5}")
    for b, v in s["buckets"].items():
        out.append(f"{b:18} {v['leaked']:>10,.2f} {v['windfall']:>10,.2f} {v['n']:>5}")
    out.append(f"{'TOTAL':18} {s['leaked']:>10,.2f} {s['windfall']:>10,.2f}   net {s['net']:+,.2f}")
    out += ["", "per week (Monday):"]
    for w, v in s["weeks"].items():
        out.append(f"  {w}: " + ", ".join(f"{b} {u:+,.0f}" for b, u in v.items()))
    out += ["", "top 5 leaks:"]
    for i, e in enumerate(s["top5"], 1):
        out.append(f"  {i}. {e['usd']:+,.2f}  {e['bucket']}  {e['day']}  {', '.join(e['accounts'])}: {e['evidence'][:110]}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", action="store_true", help="read the PC's newest status post (read only) into research/leaks/nt_days.jsonl")
    ap.add_argument("--print", action="store_true", help="print only, write nothing")
    a = ap.parse_args(argv)
    if a.live:
        try:
            from tools import board
            lite = board.fetch_lite()
            snap = live_snapshot(lite) if lite else []
            if snap and not a.print:
                os.makedirs(os.path.dirname(NT_DAYS), exist_ok=True)
                with open(NT_DAYS, "a", encoding="utf-8") as fh:
                    for r in snap:
                        fh.write(json.dumps(r) + "\n")
            print(f"PC post: {len(snap)} account(s) read" + "".join(f"\n  {r['day']} {r['acct']}: NinjaTrader {r['nt_usd']:+,.2f} vs "
                                                                     f"bot {r['bot_usd']:+,.2f}" for r in snap))
        except Exception as e:  # noqa: BLE001
            print(f"PC post not read: {e.__class__.__name__}: {e}")
    rows, s = build()
    print("\n".join(table(rows, s)))
    today = max((r["day"] for r in rows), default=dt.date.today().isoformat())
    card = phone_card(rows, today)
    print("\nphone: " + card["line"])
    if not a.print:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump({"made": card["made"], "rows": rows, **s}, fh, indent=1)
        with open(PHONE, "w", encoding="utf-8") as fh:
            json.dump(card, fh, indent=1)
        print(f"wrote {os.path.relpath(OUT, ROOT)} + {os.path.relpath(PHONE, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
