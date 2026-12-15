"""KALSHI CLOUD PAPER: the K8 clock bets in PAPER from a Claude cloud session, no PC, no key (day-kalshicloud 2026-12-10;
owner: "get Kalshi started again, that's your goal, without me or the PC, 100%").

What it does, per half day (weekdays, the same holiday skips as the PC's engine/kalshi_clock.windows):
  am  05:15-05:30 ET  gold DOWN (live leg), silver DOWN (paper-only leg)   (06:15 ET Mar 15-26, 2027: London 10:15 rules)
  pm  16:00-16:15 ET  silver DOWN (paper-only leg)
      16:45-17:00 ET  gold UP, silver UP (live legs)
It sleeps until each window opens + 20 s, reads the real market + order book from Kalshi's PUBLIC endpoints (GET only, no key,
no account), and records the paper bet exactly as kalshi_clock would size it (side_quote / walk / contracts / fee / leg_limits,
re-read at +30 s and +40 s when the book is too thin), then puts the LIVE legs through kalshi_clock.check_order with this
ledger standing in for the live one (the $55 stops: day -$8, week -$13.75, -$19.25 from the best, 3 bets a day, 70c cap, the
kill rule) so a stop shows up as a 'skip' row with the reason. After the close it polls the public market until it has a result
(at most ~20 min) and appends won/lost + net $. Never raises on network trouble: a 'nodata' row, and on to the next leg.

It never sends an order, never reads a key, never calls an authenticated endpoint, never touches the live switch.
Real money still needs the owner's key + phrase on the PC (engine/kalshi_live, the phone page); Claude never arms live.

  python -X utf8 tools/kalshi_cloud.py --run am|pm [--commit] [--dry-run]   one half day (safe to start early, safe to run twice)
  python -X utf8 tools/kalshi_cloud.py --status                              plain summary
  python -X utf8 tools/kalshi_cloud.py --commit [--dry-run] [--no-pages]     commit ONLY the ledger + site file onto pc and push,
                                                                            then put the site file on the live site (kalshi/cloud_paper.json)
Ledger (append-only rows): research/kalshi_cloud/ledger.json. Site file: tools/web_public/kalshi/cloud_paper.json.
Tests: python -X utf8 -m tests.test_kalshi_cloud
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import kalshi_clock as C   # noqa: E402  (pure functions + constants only: the PC bot's rules, untouched)
from engine import kalshi_live as KL   # noqa: E402  (pure helpers only: norm_market / norm_book / et_dt / money)

LEDGER = os.path.join(ROOT, "research", "kalshi_cloud", "ledger.json")
INCIDENTS = os.path.join(ROOT, "research", "kalshi_cloud", "incidents.json")   # tools/kalshi_health.py (gaps, no data, unsettled)
SITE = os.path.join(ROOT, "tools", "web_public", "kalshi", "cloud_paper.json")
STATE_DIR = os.path.join(ROOT, "research", "kalshi_cloud")     # leg_limits looks here for a clock_adapt.json (none = no shrink)
API = KL.API_BASE                                              # https://api.elections.kalshi.com/trade-api/v2 (public reads)
REPO_URL = "https://github.com/dcondax1-wq/Olympus.git"
BRANCH = "pc"
PAGES_URL = "https://github.com/dcondax1-wq/dcondax1-wq.github.io.git"   # the live site (the Kalshi page reads only its own copy)
PAGES_REL = "kalshi/cloud_paper.json"
UA = "olympus-kalshi-cloud-paper/1"
HALVES = {"am": (0, 12), "pm": (12, 24)}
MAX_WAIT_S = 3 * 3600          # a run started more than 3 h before its first window does not wait (start it nearer the time)
SETTLE_POLL_S = 30
SETTLE_MAX_AFTER_CLOSE_S = 20 * 60
GIVE_UP_S = 3 * 86400          # the public result stays readable: a bet left open by a dead session is settled by the next run
SITE_ROWS = 30
COMMIT_TRAILER = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


class NoData(Exception):
    def __init__(self, msg, status=None):
        super().__init__(msg)
        self.status = status


# ================================================================================================ public reads (GET only)
RETRY_WAITS = (0.5, 1.5)        # a transient failure (429, 5xx, timeout, network) is read again twice: ~2 s, inside the 10-45 s slot


def _get_once(path, timeout):
    req = urllib.request.Request(API + path, headers={"Accept": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise NoData(f"HTTP {e.code}", e.code) from None
    except Exception as e:  # noqa: BLE001  (timeouts, DNS, proxy, bad JSON: all 'no data')
        raise NoData(f"{e.__class__.__name__}: {str(e)[:80]}") from None


def http_get(path, timeout=10, once=_get_once, sleep=time.sleep, waits=RETRY_WAITS):
    """One public Kalshi read. Plain GET, no key, no signature, no cookies. Raises NoData on any failure.
    Transient failures (429 / 5xx / no answer) are retried after `waits` (night-1215-kalshi); a 4xx like 404 is final at once."""
    for i in range(len(waits) + 1):
        try:
            return once(path, timeout)
        except NoData as e:
            final = e.status is not None and 400 <= e.status < 500 and e.status != 429
            if final or i == len(waits):
                raise
            sleep(waits[i])


# ================================================================================================ ledger (append-only)
def load(path=LEDGER) -> list:
    d = KL._jread(path, {}) or {}
    return [r for r in (d.get("rows") or []) if isinstance(r, dict) and r.get("key")]


def save(rs, path=LEDGER):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    head = json.dumps({"v": 1, "about": "K8 clock bets, cloud PAPER (tools/kalshi_cloud.py): append-only rows; public data only, "
                       "no account, no orders"})[:-1]
    with open(tmp, "w", encoding="utf-8") as fh:          # one row a line: an append is a one-line diff in git
        fh.write(head + ', "rows": [\n' + ",\n".join(json.dumps(r, separators=(",", ":")) for r in rs) + "\n]}\n")
    os.replace(tmp, path)


def merge(a, b) -> list:
    """Union of two ledgers by row key (the first copy of a key wins), ordered by time: two sessions never lose a row."""
    seen, out = set(), []
    for r in list(a) + list(b):
        if r.get("key") in seen:
            continue
        seen.add(r.get("key"))
        out.append(r)
    return sorted(out, key=lambda r: (KL._f(r.get("t"), 0.0), str(r.get("key"))))


def fold(rs) -> list:
    """The entry rows (bet / skip / nodata) with their result row merged in (result, pnl, settled_t)."""
    res = {r.get("of"): r for r in rs if r.get("kind") == "result"}
    out = []
    for r in rs:
        if r.get("kind") not in ("bet", "skip", "nodata"):
            continue
        x = dict(r)
        g = res.get(r["key"])
        if g:
            x.update(result=g.get("result"), pnl=g.get("pnl"), market_result=g.get("market_result"), settled_t=g.get("t"))
        else:
            x.setdefault("result", None)
            x.setdefault("pnl", None)
        out.append(x)
    return out


def clock_rows(folded, live_only=True) -> list:
    """The cloud bets in the shape kalshi_clock's stats / drawdown / kill rule read (status open / settled / unsettled)."""
    out = []
    for r in folded:
        if r.get("kind") != "bet" or (live_only and not r.get("live_leg")):
            continue
        res = r.get("result")
        st = "settled" if res in ("won", "lost") else ("unsettled" if res == "unknown" else "open")
        out.append({"day": r.get("day"), "leg": r.get("leg"), "ticker": r.get("ticker"), "status": st,
                    "result": res if res in ("won", "lost", "unknown") else None, "pnl": r.get("pnl"), "cost": r.get("cost"),
                    "fee": r.get("fee"), "price": r.get("price"), "n": r.get("n"), "open_t": r.get("open_t")})
    return out


# ================================================================================================ the stops (kalshi_clock's own rules)
def kill_view(cr, cfg) -> tuple:
    """(killed?, words) = kalshi_clock.kill_state on this ledger (written to a scratch clock_live.json so it is the same code)."""
    with tempfile.TemporaryDirectory() as d:
        C.save_rows(C.paths(d)["clock_live"], cr)
        return C.kill_state(state_dir=d, cfg=cfg)


def gate_view(cr, cfg, now) -> dict:
    """What ClockLoop.live_view gives check_order, built from the cloud ledger as if it were armed (same formulas)."""
    day = KL.et_day(now)
    lr = [r for r in cr if r.get("day") == day]

    def worst(sel):
        return sum(KL._f(r.get("pnl"), 0.0) for r in sel if r.get("result") in ("won", "lost")) \
            - sum(KL._f(r.get("cost"), 0.0) + KL._f(r.get("fee"), 0.0) for r in sel if r.get("result") is None and r.get("status") in C.OPEN_ST)
    wk = C.week_of(day)
    wr = [r for r in cr if wk <= str(r.get("day") or "") <= day]
    killed, kwhy = kill_view(cr, cfg)
    open_all = sum(KL._f(r.get("cost"), 0.0) + KL._f(r.get("fee"), 0.0) for r in cr if r.get("result") is None and r.get("status") in C.OPEN_ST)
    settled = sum(KL._f(r.get("pnl"), 0.0) for r in cr if r.get("result") in ("won", "lost"))
    return {"now": now, "cfg": cfg, "kill": False, "live": True, "why": "", "stopped": False, "killed": killed, "kill_why": kwhy,
            "paused": False, "bets_today": len([r for r in lr if r.get("status") in C.OPEN_ST + ("settled",)]),
            "tickers_today": {r.get("ticker") for r in lr}, "day_worst": worst(lr), "week_worst": worst(wr),
            "balance": round(KL._f(cfg.get("bankroll_usd"), 55.0) + settled - open_all, 2), "dd_now": C.drawdown(cr), "open_all": open_all}


def stops(rs, cfg, now) -> dict:
    """The stops' state in plain numbers (kalshi_clock.kill_distances on this ledger)."""
    cr = clock_rows(fold(rs))
    with tempfile.TemporaryDirectory() as d:
        C.save_rows(C.paths(d)["clock_live"], cr)
        k = C.kill_distances(state_dir=d, cfg=cfg, now=now)
        killed, why = C.kill_state(state_dir=d, cfg=cfg)
    return {"day": k["day"], "week": k["week"], "drawdown": k["drawdown"], "win_rate": k["win_rate"], "avg_price": k["avg_price"],
            "killed": killed, "kill_words": why, "bankroll": cfg.get("bankroll_usd")}


# ================================================================================================ one leg at +20 s (pure)
def decide(lid, open_t, market_j, book_j, book_t, cfg, rs, last=True, state_dir=STATE_DIR):
    """The paper row for leg `lid` from one public read, sized and checked exactly like kalshi_clock.ClockLoop.entry + check_order.
    None = the book cannot fill half the bet under the cap yet and this was not the last try (read again 10 s later)."""
    leg = C.LEG[lid]
    lim = C.leg_limits(cfg, lid, state_dir)
    tk = C.ticker(leg["series"], open_t)
    m = KL.norm_market(market_j)
    yes, no = KL.norm_book(book_j)
    ask, depth, lv = C.side_quote(yes, no, leg["side"])
    live_leg = lid in cfg["live_legs"]
    stake = lim["stake"] if lim["enabled"] else cfg["stake_usd"]
    want = C.contracts(stake, ask)
    got, cost, worst = C.walk(lv, stake, lim["cap"])
    day = KL.et_day(open_t)
    row = {"key": f"{day}:{lid}", "kind": "bet", "day": day, "leg": lid, "name": leg["name"], "live_leg": live_leg, "ticker": tk,
           "side": leg["side"], "open_t": open_t, "open_et": KL.et_dt(open_t).strftime("%H:%M"), "t": round(book_t, 1),
           "t_et": KL.et_dt(book_t).strftime("%H:%M:%S"), "ask": ask, "depth": depth, "stake": stake, "src": "cloud"}
    if m.get("status") != "active" or ask is None:
        return dict(row, kind="skip", why="market not open" if m.get("status") != "active" else "no ask")
    if ask > lim["cap"] + 1e-9:
        return dict(row, kind="skip", why=f"ask {ask * 100:.0f}c above the {lim['cap'] * 100:.0f}c cap")
    if got < max(1, math.ceil(want * cfg["min_fill_share"] - 1e-9)):
        if not last:
            return None
        return dict(row, kind="skip", why=f"book too thin: {got} of {want} contracts under the cap")
    f = C.fee(cost / got, got)
    row.update(n=got, price=round(cost / got, 4), worst=worst, cost=cost, fee=f, risk=round(cost + f, 2))
    if live_leg and not lim["enabled"]:
        return dict(row, kind="skip", why=f"leg off ({lim.get('why') or 'not a live leg'})")
    if live_leg:
        o = {"ticker": tk, "side": leg["side"], "count": got, "cost": cost, "worst": worst, "ask": ask, "open_t": open_t,
             "book_t": book_t, "market": m, "stake": lim["stake"], "cap": lim["cap"]}
        ok, code, words = C.check_order(o, gate_view(clock_rows(fold(rs)), cfg, book_t))
        if not ok:
            return dict(row, kind="skip", code=code, why=words)
    return row


def result_row(r, market_j, now) -> dict | None:
    """The result row of bet `r` once the public market has a result (yes / no), else None."""
    m = KL.norm_market(market_j)
    if m.get("result") not in ("yes", "no"):
        return None
    won = m["result"] == r["side"]
    pnl = round((r["n"] if won else 0.0) - KL._f(r.get("cost"), 0.0) - KL._f(r.get("fee"), 0.0), 2)
    return {"key": r["key"] + ":result", "kind": "result", "of": r["key"], "day": r.get("day"), "leg": r.get("leg"),
            "ticker": r.get("ticker"), "market_result": m["result"], "result": "won" if won else "lost", "pnl": pnl,
            "t": round(now, 1), "t_et": KL.et_dt(now).strftime("%H:%M:%S")}


# ================================================================================================ the calendar
def half_windows(day: dt.date, half: str, cfg) -> list:
    """[(open epoch, [leg ids])] of one ET day in that half (weekdays, the PC's holiday skips): kalshi_clock.windows split at noon."""
    lo, hi = HALVES[half]
    return [(t, ids) for t, ids in C.windows(day, cfg) if lo <= KL.et_dt(t).hour < hi]


def skip_note(day: dt.date, half: str, cfg) -> str:
    if day.weekday() >= 5:
        return f"{day:%a %b} {day.day} is a weekend: no Kalshi clock bets"
    every = [lid for lid in cfg["paper_legs"] if HALVES[half][0] <= KL.et_dt(C.leg_open(C.LEG[lid], day)).hour < HALVES[half][1]]
    if every and all(C.skipped(C.LEG[lid], day) for lid in every):
        return f"{day:%a %b} {day.day}: a market holiday for this half (the PC skips it too)"
    return f"{day:%a %b} {day.day}: no {half} window"


# ================================================================================================ the runner
class Runner:
    def __init__(self, ledger=LEDGER, site=SITE, cfg=None, clock=time.time, sleep=time.sleep, get=http_get, say=print,
                 state_dir=STATE_DIR):
        self.ledger, self.site, self.clock, self.sleep, self.get, self.say = ledger, site, clock, sleep, get, say
        self.state_dir = state_dir
        self.cfg = cfg or C.load_config(state_dir=state_dir)[0]

    def wait_until(self, t):
        while True:
            left = t - self.clock()
            if left <= 0:
                return
            self.sleep(min(left, 60.0))

    def append(self, row):
        rs = load(self.ledger)
        if any(r.get("key") == row["key"] for r in rs):
            return False
        rs.append(row)
        save(rs, self.ledger)
        write_site(rs, self.cfg, self.clock(), self.site)
        return True

    def read(self, tk):
        return self.get(f"/markets/{tk}"), self.get(f"/markets/{tk}/orderbook")

    def window(self, open_t, ids):
        """One window: a row for every leg not in the ledger yet (bet / skip / nodata)."""
        have = {r.get("key") for r in load(self.ledger)}
        todo = [lid for lid in ids if f"{KL.et_day(open_t)}:{lid}" not in have]
        for lid in ids:
            if lid not in todo:
                self.say(f"  {C.LEG[lid]['name']}: already in the ledger today (not bet again)")
        if not todo:
            return
        delay = self.cfg["entry_delay_s"]
        if self.clock() > open_t + C.SLOT[1]:
            for lid in todo:
                self.row_out(self.base_row(lid, open_t, "skip", "missed: the runner started after the window's 10-45 s entry slot"))
            return
        for k, extra in enumerate(C.TRIES):
            at = open_t + delay + extra
            if at > open_t + C.SLOT[1]:
                break
            self.wait_until(at)
            last = k == len(C.TRIES) - 1 or at + 10 > open_t + C.SLOT[1]
            left = []
            for lid in todo:
                tk = C.ticker(C.LEG[lid]["series"], open_t)
                try:
                    mj, bj = self.read(tk)
                except NoData as e:
                    if last:
                        why = (f"no market on Kalshi for {tk} ({e})" if e.status == 404 else f"no data from Kalshi ({e})")
                        self.row_out(self.base_row(lid, open_t, "skip" if e.status == 404 else "nodata", why))
                    else:
                        left.append(lid)
                    continue
                try:
                    row = decide(lid, open_t, mj, bj, self.clock(), self.cfg, load(self.ledger), last=last, state_dir=self.state_dir)
                except Exception as e:  # noqa: BLE001  (an odd answer from Kalshi never stops the run)
                    row = self.base_row(lid, open_t, "nodata", f"could not read the answer ({e.__class__.__name__})")
                if row is None:
                    left.append(lid)
                    continue
                self.row_out(row)
            todo = left
            if not todo:
                return

    def base_row(self, lid, open_t, kind, why):
        leg, day, now = C.LEG[lid], KL.et_day(open_t), self.clock()
        return {"key": f"{day}:{lid}", "kind": kind, "day": day, "leg": lid, "name": leg["name"], "live_leg": lid in self.cfg["live_legs"],
                "ticker": C.ticker(leg["series"], open_t), "side": leg["side"], "open_t": open_t,
                "open_et": KL.et_dt(open_t).strftime("%H:%M"), "t": round(now, 1), "t_et": KL.et_dt(now).strftime("%H:%M:%S"),
                "why": why, "src": "cloud"}

    def row_out(self, row):
        if not self.append(row):
            return
        if row["kind"] == "bet":
            self.say(f"  PAPER BET {row['name']}: {row['n']} {'UP' if row['side'] == 'yes' else 'DOWN'} at {row['price'] * 100:.0f}c "
                     f"= {KL.money(row['cost'])} + fee {KL.money(row['fee'])} ({row['ticker']}, ask {row['ask'] * 100:.0f}c at {row['t_et']} ET)"
                     + ("" if row.get("live_leg") else " [paper-only leg]"))
        else:
            self.say(f"  {row['kind'].upper()} {row['name']}: {row.get('why')}")

    def settle(self, until=None):
        """Poll the public market of every open bet (any day) until it has a result; stop at `until` (epoch) or when none is left."""
        while True:
            now = self.clock()
            open_ = [r for r in fold(load(self.ledger)) if r.get("kind") == "bet" and r.get("result") is None]
            if not open_:
                return
            due = [r for r in open_ if now >= KL._f(r.get("open_t"), 0.0) + C.SETTLE_AFTER_S]
            for r in due:
                try:
                    g = result_row(r, self.get(f"/markets/{r['ticker']}"), self.clock())
                except NoData as e:
                    self.say(f"  {r['name']}: no data on the result yet ({e})")
                    g = None
                except Exception as e:  # noqa: BLE001  (an odd answer: try again later)
                    self.say(f"  {r['name']}: could not read the result ({e.__class__.__name__})")
                    g = None
                if g:
                    self.row_out_result(g)
                elif now - KL._f(r.get("open_t"), 0.0) > GIVE_UP_S:
                    self.row_out_result({"key": r["key"] + ":result", "kind": "result", "of": r["key"], "day": r.get("day"),
                                         "leg": r.get("leg"), "ticker": r.get("ticker"), "result": "unknown", "pnl": None,
                                         "t": round(now, 1), "why": "no result from Kalshi within 3 days"})
            still = [r for r in fold(load(self.ledger)) if r.get("kind") == "bet" and r.get("result") is None]
            if not still:
                return
            nxt = min(KL._f(r.get("open_t"), 0.0) + C.SETTLE_AFTER_S for r in still)
            at = max(self.clock() + SETTLE_POLL_S, nxt) if nxt <= self.clock() else nxt
            if until is None or at > until:
                self.say(f"  {len(still)} bet(s) not settled yet (the next settle pass or run picks them up)")
                return
            self.wait_until(at)

    def row_out_result(self, g):
        if not self.append(g):
            return
        name = C.LEG.get(g.get("leg"), {}).get("name", g.get("leg"))
        self.say(f"  RESULT {name}: {str(g['result']).upper()}" + (f" {KL.money(g['pnl'], True)}" if g.get("pnl") is not None else ""))

    def run(self, half) -> int:
        now = self.clock()
        day = KL.et_dt(now).date()
        wins = [(t, ids) for t, ids in half_windows(day, half, self.cfg)]
        self.say(f"Kalshi K8 cloud PAPER, {half}, {KL.et_text(now)} (public data, no orders)")
        if not wins:
            self.say("  " + skip_note(day, half, self.cfg))
        elif wins[0][0] - now > MAX_WAIT_S:
            self.say(f"  the first window opens at {KL.et_dt(wins[0][0]):%H:%M} ET, more than {MAX_WAIT_S // 3600} h away: start nearer the time")
            wins = []
        for t, ids in wins:
            try:
                self.settle(until=t + self.cfg["entry_delay_s"] - 15)     # the 16:00 bet settles (16:15:40) before the 16:45 entry
            except Exception as e:  # noqa: BLE001
                self.say(f"  settling hit an error ({e.__class__.__name__}); on to the window")
            self.say(f"{KL.et_dt(t):%H:%M} ET window: " + ", ".join(C.LEG[x]["name"] for x in ids))
            try:
                self.window(t, ids)
            except Exception as e:  # noqa: BLE001  (never let one window stop the next)
                self.say(f"  the window hit an error ({e.__class__.__name__}: {str(e)[:80]}); on to the next")
        last_close = max((t + 900 for t, _ in wins), default=now)
        try:
            self.settle(until=last_close + SETTLE_MAX_AFTER_CLOSE_S)
        except Exception as e:  # noqa: BLE001
            self.say(f"  settling hit an error ({e.__class__.__name__}); the next run settles the rest")
        write_site(load(self.ledger), self.cfg, self.clock(), self.site)
        for line in status_lines(load(self.ledger), self.cfg, self.clock()):
            self.say(line)
        return 0


# ================================================================================================ summary + site file
def totals(folded, live_only) -> dict:
    sel = [r for r in folded if (r.get("live_leg") or not live_only)]
    done = [r for r in sel if r.get("kind") == "bet" and r.get("result") in ("won", "lost")]
    w = sum(1 for r in done if r["result"] == "won")
    risk = sum(KL._f(r.get("risk"), 0.0) for r in done)
    net = round(sum(KL._f(r.get("pnl"), 0.0) for r in done), 2)
    return {"bets": len(done), "won": w, "lost": len(done) - w, "won_pct": round(100 * w / len(done), 1) if done else None,
            "net_usd": net, "risked_usd": round(risk, 2), "per_dollar": round(net / risk, 3) if risk else None,
            "open": len([r for r in sel if r.get("kind") == "bet" and r.get("result") is None]),
            "skipped": len([r for r in sel if r.get("kind") == "skip"]), "nodata": len([r for r in sel if r.get("kind") == "nodata"])}


def site_row(r) -> dict:
    keep = ("day", "leg", "name", "live_leg", "kind", "ticker", "side", "open_et", "t_et", "ask", "n", "price", "cost", "fee", "risk",
            "result", "pnl", "why")
    return {k: r.get(k) for k in keep if r.get(k) is not None}


def write_site(rs, cfg, now, path=SITE):
    f = fold(rs)
    out = {"v": 1, "updated": KL.iso(now), "updated_et": KL.et_text(now),
           "about": "Kalshi K8 clock bets in PAPER from a Claude cloud session (no PC, no key, public prices). Real money needs the "
                    "owner's key + phrase on the PC.",
           "live_legs": totals(f, True), "all_legs": totals(f, False), "stops": stops(rs, cfg, now),
           "rows": [site_row(r) for r in sorted(f, key=lambda r: KL._f(r.get("t"), 0.0))[-SITE_ROWS:]]}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, path)
    return out


def status_lines(rs, cfg, now) -> list:
    f = fold(rs)
    L, A, S = totals(f, True), totals(f, False), stops(rs, cfg, now)

    def line(t):
        if not t["bets"]:
            return f"no settled bets yet ({t['open']} open, {t['skipped']} skipped, {t['nodata']} no data)"
        return (f"{t['bets']} bets, {t['won']} won ({t['won_pct']:.0f}%), net {KL.money(t['net_usd'], True)} on {KL.money(t['risked_usd'])} "
                f"risked; {t['open']} open, {t['skipped']} skipped, {t['nodata']} no data")
    out = [f"Kalshi K8 cloud paper ({KL.et_text(now)})",
           f"  Live legs (what the $55 rule would bet): {line(L)}",
           f"  All 5 legs (incl. paper-only silver): {line(A)}",
           f"  Stops: today -{KL.money(S['day']['used'])} of -{KL.money(S['day']['stop'])} | week -{KL.money(S['week']['used'])} of "
           f"-{KL.money(S['week']['stop'])} | from best -{KL.money(S['drawdown']['used'])} of -{KL.money(S['drawdown']['stop'])} | "
           + ("KILLED: " + S["kill_words"] if S["killed"] else "kill rule OK (" + S["kill_words"].replace("live", "cloud") + ")")]
    today = KL.et_day(now)
    tr = [r for r in f if r.get("day") == today]
    out.append(f"  Today ({today}): " + ("no rows" if not tr else f"{len(tr)} row(s)"))
    for r in tr:
        if r.get("kind") == "bet":
            res = ("open" if r.get("result") is None else f"{r['result'].upper()} {KL.money(r.get('pnl'), True)}" if r.get("pnl") is not None
                   else str(r.get("result")))
            out.append(f"    {r['open_et']} {r['name']}: {r['n']} at {r['price'] * 100:.0f}c, {KL.money(r.get('risk'))} risked -> {res}")
        else:
            out.append(f"    {r['open_et']} {r['name']}: {r['kind']} ({r.get('why')})")
    return out


# ================================================================================================ commit ONLY the two files onto pc
def _git(args, env=None, run=subprocess.run):
    return run(["git", "-C", ROOT] + list(args), capture_output=True, text=True, env=env)


def commit(dry=False, say=print, run=subprocess.run, ledger=LEDGER, site=SITE, cfg=None, extra=None) -> bool:
    """Commit the ledger + site file on top of the latest pc (fetched) and push. Only those two files change: the commit is built
    with a scratch index (read-tree pc + the two blobs), so whatever else this checkout holds never reaches pc. pc's ledger rows
    are merged in first (union by key), so two sessions never drop each other's rows. Fetch + build + push, retried once."""
    cfg = cfg or C.load_config(state_dir=STATE_DIR)[0]
    if extra is None:                                  # the health log rides along with the real ledger (night-1215-kalshi)
        extra = [INCIDENTS] if ledger == LEDGER and os.path.exists(INCIDENTS) else []
    files = (ledger, site) + tuple(extra)
    rel = [os.path.relpath(p, ROOT).replace(os.sep, "/") for p in files]
    for attempt in (1, 2):
        f = _git(["fetch", "-q", REPO_URL, BRANCH], run=run)
        if f.returncode != 0:
            say(f"git fetch failed (try {attempt}): {f.stderr.strip()[:160]}")
            continue
        base = _git(["rev-parse", "FETCH_HEAD"], run=run).stdout.strip()
        theirs = _git(["show", f"{base}:{rel[0]}"], run=run)
        try:
            their_rows = [r for r in (json.loads(theirs.stdout).get("rows") or []) if isinstance(r, dict) and r.get("key")] \
                if theirs.returncode == 0 else []
        except ValueError:
            their_rows = []
        rs = merge(their_rows, load(ledger))
        if not dry:                                        # a dry run changes no file
            save(rs, ledger)
            write_site(rs, cfg, time.time(), site)
        L = totals(fold(rs), True)
        A = totals(fold(rs), False)
        msg = (f"Kalshi cloud paper: {KL.et_day(time.time())} ({L['bets']} live-leg bets {KL.money(L['net_usd'], True)}; "
               f"all legs {A['bets']} bets {KL.money(A['net_usd'], True)})\n\n"
               f"Only {', '.join(rel)} (tools/kalshi_cloud.py --commit).\n\n"
               + COMMIT_TRAILER)
        if dry:
            lines = []
            for p, r in zip(files, rel):
                was = _git(["rev-parse", "-q", "--verify", f"{base}:{r}"], run=run).stdout.strip()
                now = _git(["hash-object", p], run=run).stdout.strip() if os.path.exists(p) else ""
                lines.append(f"  {r}: " + ("missing here" if not now else "new file" if not was else "unchanged" if was == now else "changed"))
            say(f"DRY RUN: would commit on top of pc {base[:9]} ({len(rs)} ledger rows after merging pc's {len(their_rows)}):\n"
                + "\n".join(lines) + f"\n--- message ---\n{msg}\n--- then: git push {REPO_URL} <commit>:refs/heads/{BRANCH}")
            return True
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, GIT_INDEX_FILE=os.path.join(d, "index"))
            if not _git(["config", "user.email"], run=run).stdout.strip():
                env.update(GIT_AUTHOR_NAME="Olympus cloud paper", GIT_AUTHOR_EMAIL="noreply@anthropic.com",
                           GIT_COMMITTER_NAME="Olympus cloud paper", GIT_COMMITTER_EMAIL="noreply@anthropic.com")
            _git(["read-tree", base], env=env, run=run)
            for p, r in zip(files, rel):
                sha = _git(["hash-object", "-w", p], run=run).stdout.strip()
                _git(["update-index", "--add", "--cacheinfo", f"100644,{sha},{r}"], env=env, run=run)
            tree = _git(["write-tree"], env=env, run=run).stdout.strip()
            if tree == _git(["rev-parse", f"{base}^{{tree}}"], run=run).stdout.strip():
                say("nothing new to commit (pc already has these rows)")
                return True
            c = _git(["commit-tree", tree, "-p", base, "-m", msg], env=env, run=run)
            if c.returncode != 0:
                say(f"git commit-tree failed: {c.stderr.strip()[:160]}")
                return False
            p = _git(["push", REPO_URL, f"{c.stdout.strip()}:refs/heads/{BRANCH}"], run=run)
            if p.returncode == 0:
                say(f"pushed {c.stdout.strip()[:9]} to {BRANCH} (the two Kalshi cloud files only)")
                return True
            say(f"git push refused (try {attempt}): {p.stderr.strip()[:160]}")
    return False


def pull_pc_rows(ledger=LEDGER, say=print, run=subprocess.run):
    """Best effort: merge pc's ledger rows into the local one before a run (so a leg pc already has is never bet twice)."""
    try:
        if _git(["fetch", "-q", REPO_URL, BRANCH], run=run).returncode != 0:
            return
        rel = os.path.relpath(ledger, ROOT).replace(os.sep, "/")
        t = _git(["show", f"FETCH_HEAD:{rel}"], run=run)
        if t.returncode == 0:
            theirs = [r for r in (json.loads(t.stdout).get("rows") or []) if isinstance(r, dict) and r.get("key")]
            save(merge(theirs, load(ledger)), ledger)
        if ledger == LEDGER:                              # the incident log too: keep pc's first_seen / resolved history
            i = _git(["show", f"FETCH_HEAD:{os.path.relpath(INCIDENTS, ROOT).replace(os.sep, '/')}"], run=run)
            if i.returncode == 0:
                from tools import kalshi_health as H
                theirs = [x for x in (json.loads(i.stdout).get("incidents") or []) if isinstance(x, dict) and x.get("id")]
                H.save_log(H.merge_logs(theirs, H.load_log(INCIDENTS)), time.time(), INCIDENTS)
    except Exception as e:  # noqa: BLE001
        say(f"(could not read pc's ledger: {e.__class__.__name__}; going on with the local one)")


def synced_clock(date_fn=None, say=print):
    """time.time corrected to Kalshi's clock like the PC's ClockLoop.sync (kalshi_clock.http_date / offset_from: one public GET
    of /exchange/status, its Date header). Off by under 1 s or unknown = the machine's clock as is."""
    try:
        off = C.offset_from(*(date_fn or C.http_date)())
    except Exception:  # noqa: BLE001
        off = None
    if off is None or abs(off) < 1.0:
        return time.time
    say(f"(this machine's clock is {off:+.1f} s off Kalshi's: corrected)")
    return lambda: time.time() - off


def run_lock(half):
    """One --run per half at a time on this machine (an open lock file; released when the process ends). None = taken."""
    try:
        import fcntl
    except ImportError:          # not Linux / macOS: no lock (the ledger check still stops a second bet on a leg)
        return True
    fh = open(os.path.join(tempfile.gettempdir(), f"kalshi_cloud_{half}.lock"), "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    return fh


def pages_push(site=SITE, say=print, run=subprocess.run, url=PAGES_URL) -> bool:
    """Put the site file on the live site too (kalshi/cloud_paper.json ONLY), so the Kalshi page's cloud card shows today's rows
    without waiting for a full site publish. A sparse, blob-less shallow clone in a temp folder (the site repo is ~160 MB), commit only
    that path, push; a refused push: pull --rebase, push once more. Never raises: a failure is one line, pc already has the rows."""
    if not os.path.exists(site):
        say(f"site copy: no {os.path.relpath(site, ROOT)} here, nothing to put on the site")
        return False
    try:
        with tempfile.TemporaryDirectory() as d:
            def g(*a):
                return run(["git", "-C", d] + list(a), capture_output=True, text=True)
            c = run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", url, d], capture_output=True, text=True)
            if c.returncode != 0:
                say(f"site copy: clone failed ({(c.stderr or '').strip()[:120]}); the Kalshi page catches up at the next site publish")
                return False
            g("sparse-checkout", "set", "--no-cone", PAGES_REL)
            dst = os.path.join(d, PAGES_REL)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(site, dst)
            g("add", "--", PAGES_REL)
            if not (g("diff", "--cached", "--name-only", "--", PAGES_REL).stdout or "").strip():
                say("site copy: unchanged, nothing to push")
                return True
            who = [] if (g("config", "user.email").stdout or "").strip() else \
                ["-c", "user.name=Olympus cloud paper", "-c", "user.email=noreply@anthropic.com"]
            if run(["git", "-C", d] + who + ["commit", "-q", "-m", f"kalshi cloud paper: {PAGES_REL}", "--", PAGES_REL],
                   capture_output=True, text=True).returncode != 0:
                say("site copy: commit failed")
                return False
            for attempt in (1, 2):
                if g("push", "-q", "origin", "HEAD").returncode == 0:
                    say(f"site copy: pushed {PAGES_REL} to the live site")
                    return True
                g("pull", "--rebase", "-q")
            say("site copy: push refused twice; the Kalshi page catches up at the next site publish")
            return False
    except Exception as e:  # noqa: BLE001 - the site copy is a convenience; pc already has the rows
        say(f"site copy failed ({e.__class__.__name__}: {str(e)[:80]})")
        return False


def health_pass(say=print):
    """After a run: tools/kalshi_health scans the ledger for missed windows / no data / unsettled bets, updates the incident log
    (research/kalshi_cloud/incidents.json, committed with the ledger) and prints the open ones. Never fails the run."""
    try:
        from tools import kalshi_health as H
        now = time.time()
        cfg = C.load_config(state_dir=STATE_DIR)[0]
        log, new, gone = H.update(H.load_log(INCIDENTS), H.scan(H.load_rows(LEDGER), now, cfg), now)
        for x in log:
            if x["id"] in new and x["kind"] == "missed":
                try:
                    x["est"] = H.estimate(x, cfg, http_get)
                except Exception as e:  # noqa: BLE001
                    x["est"] = {"error": e.__class__.__name__}
        H.save_log(log, now, INCIDENTS)
        for line in H.report([], log, now):
            say(line)
        return log
    except Exception as e:  # noqa: BLE001
        say(f"(health check skipped: {e.__class__.__name__}: {str(e)[:80]})")
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Kalshi K8 clock bets in PAPER from the cloud (public data, never an order)")
    ap.add_argument("--run", choices=sorted(HALVES), help="run today's am or pm windows (sleeps until each opens + 20 s)")
    ap.add_argument("--status", action="store_true", help="plain summary")
    ap.add_argument("--commit", action="store_true", help="commit + push ONLY the ledger and the site file onto pc")
    ap.add_argument("--dry-run", action="store_true", help="with --commit: show the commit, do not make or push it")
    ap.add_argument("--no-pages", action="store_true", help="with --commit: do not also put cloud_paper.json on the live site")
    a = ap.parse_args(argv)
    if not (a.run or a.status or a.commit):
        ap.print_help()
        return 2
    if a.run:
        lock = run_lock(a.run)
        if lock is None:
            print(f"another --run {a.run} is going on this machine: not starting a second one")
            return 0
        if a.commit and not a.dry_run:
            pull_pc_rows()
        Runner(clock=synced_clock()).run(a.run)
        health_pass()
    if a.status and not a.run:
        cfg = C.load_config(state_dir=STATE_DIR)[0]
        for line in status_lines(load(), cfg, time.time()):
            print(line)
    if a.commit:
        ok = commit(dry=a.dry_run)
        if ok and not a.dry_run and not a.no_pages:
            pages_push()                                   # the live Kalshi page's copy; its failure never fails the run
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
