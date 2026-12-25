"""TRUTH CHECK (day-nqdash3 / Olympus 2 "data truth", 2026-11-20, owner: "Olympus as a whole better"; the bar: "true: real data + age, the same
account shows the same $ everywhere").

Read only. It never posts, places, arms or writes outside its report. Two passes:
  1. feeds: the published site's JSON (home.json, data.json, trades.json, payday.json, fleet_plan.json, brief.json, edge.json, k8.json, decisions.json,
     news_week.json, accounts.json, every nq/hubs/*.json incl. crawler.json; day-1220-dataflow) + the vault's newest Day note (repo) + the PC's 15-minute status post (ntfy, decoded with tools/pc_feed.py) = the TRUTH per account
     (balance, room, to pass / to payout, today, last trade). Flags: a feed that carries other numbers under a real account id, a feed older
     than its stated age, a planned account the PC does not list, the last trade missing from a file.
  2. pages (--pages, Chromium): every visible app of the doors at 390 x 844, after its feeds load: any $ that looks like a balance or a room
     for a plan size but is none of the truth numbers (nor a plan constant: start, buffer, target, payout line), a "DEMO" / "Example" banner
     while a real feed exists, an account name missing where the page lists accounts.

    python -X utf8 tools/truth_check.py                   # feeds only (~5 s), the live site + the live feed
    python -X utf8 tools/truth_check.py --pages           # + every page (~2-4 min, Chromium)
    python -X utf8 tools/truth_check.py --site DIR        # a local folder instead of the live site (tests)
    --feed FILE (a saved merged post instead of ntfy), --json OUT, --md OUT (default research/handoff/2026-11-20/olympus2/data/TRUTH.md)
Exit 0 always (it is a report); the summary line says how many problems.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SITE = "https://dcondax1-wq.github.io/"
MD_OUT = os.path.join(ROOT, "research", "handoff", "2026-11-20", "olympus2", "data", "TRUTH.md")
FEEDS = ["home.json", "data.json", "trading/trades.json", "business/payday.json", "business/fleet_plan.json", "nq/brief.json", "edge.json",
         "kalshi/k8.json", "business/decisions.json", "nq/news_week.json", "business/accounts.json", "status_feed.json"]
# the 4 accounts (owner's plan, business/accounts.json keys) and the ids each source uses for them
ACCTS = {"z50k": {"name": "Zlarior 50K", "pc": ("mffu50k_eval", "lit"), "plan": "builder50k", "biz": "zlarior"},
         "z25k2": {"name": "Zlarior 25K #2", "pc": ("b25k_2",), "plan": "builder25k", "biz": "fresh25"},
         "atlas": {"name": "ATLAS 25K", "pc": ("atlas", "acct_b"), "plan": "builder25k", "biz": "atlas"},
         "rapid": {"name": "Rapid EOD 25K", "pc": ("rapid",), "plan": "rapideod25", "biz": "rapid1"},
         # e6-rapid23: the 2nd / 3rd Rapid (engine/rapid slots rapid2 / rapid3), their own accounts
         "rapid2": {"name": "Rapid EOD 25K #2", "pc": ("rapid2",), "plan": "rapideod25", "biz": "rapid2"},
         "rapid3": {"name": "Rapid EOD 50K #3", "pc": ("rapid3",), "plan": "rapideod50", "biz": "rapid3"}}   # lead 12-07: a 50K slot
# the trades.json account key of each (tools/live_trades.ACCOUNTS)
# owner 2026-12-07 21:50 ET: "No, not bought" (Rapid EOD 50K #3): its PC slot exists, no account behind it
NOT_BOUGHT = {"rapid3"}
LEDGER_GAP_USD = 50.0          # night-payday: balance vs trades.json real $ per eval account; under this = rounding / commission
AK = {"z50k": "z50k", "z25k2": "z25k2", "atlas": "atlas25f", "rapid": "rapid25", "rapid2": "rapid2", "rapid3": "rapid3"}
# plan constants a page may print that are not an account's state (start, floors, buffers, targets, payout lines)
CONST = {25000, 24000, 25100, 26100, 26350, 26500, 26850, 27100, 52600, 26000, 50000, 48000, 50100, 52100, 53000, 53600, 54100, 51000, 24500, 25500, 26250}
# how old each feed may be before it is called stale (seconds)
MAX_AGE = {"pc": 20 * 60, "home.json": 6 * 3600, "data.json": 26 * 3600, "nq/brief.json": 26 * 3600, "edge.json": 30 * 3600,
           "kalshi/k8.json": 8 * 86400,   # the K8 card is a weekly-learning step (runner JOBS.md), not daily
           "trading/trades.json": 3 * 86400, "business/payday.json": 8 * 86400,   # payday: a weekly 1,000-run forecast (day-alarms 12-15), not a daily feed
           "business/fleet_plan.json": 30 * 86400,   # fleet plan: monthly (tools/freshness.SLA)
           "nq/news_week.json": 3 * 86400}
# finder 12-20: feeds that only move with a trading session get the CME's shut hours on top of their allowance (a Sunday-morning round
# called edge.json and home.json stale though no session had traded since Friday's close)
SESSION_FEEDS = ("home.json", "data.json", "nq/brief.json", "edge.json")
# day-1220-dataflow: every data hub file (nq/hubs/*.json, the nightly tools/hubs/nightly.py + the hub builders), the crawler, the live part of
# trades.json and the ZEUS Brain vault's newest Day note have an age check too (docs/DATA_FLOW.md lists each one's builder and max age).
# All of them move with the trading week, so the CME's shut hours (closed_s) are added to their allowance like the SESSION_FEEDS.
HUB_DIR = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
try:
    HUBS = sorted("nq/hubs/" + f for f in os.listdir(HUB_DIR) if f.endswith(".json"))
except OSError:
    HUBS = []
HUB_MAX_S = 30 * 3600                     # a nightly hub: one night's run (~23:30 ET) + slack
HUB_MAX = {"nq/hubs/earnings.json": 3 * 86400, "nq/hubs/rates.json": 3 * 86400,     # the earnings / rates hubs move a few times a week
           "nq/hubs/scores.json": 8 * 86400}                                         # the hub scorecard adds a graded day now and then
WHY_OLD = {"nq/hubs/orderflow.json": "the PC's nightly order-flow push (branch of-store) was never switched on: "
                                     "python -X utf8 -m engine.ofgitpush --signin on the PC, once (docs/DATA_PIPE.md)"}
VAULT_DAYS = os.path.join(ROOT, "vault", "ZEUS Brain", "Days")
VAULT_MAX_S = 30 * 3600
AGE_FEEDS = SESSION_FEEDS + tuple(HUBS) + ("trading/trades.json", "vault Day note")


def any_age(now: float, s) -> float | None:
    """now - the time a stamp names; reads every stamp shape the hub builders write: ISO with an offset ('-05:00', '-0500', 'Z'),
    'YYYY-MM-DDTHH:MM[:SS] ET', 'YYYY-MM-DD HH:MM UTC', a bare day (its end, 23:59 ET). None when it is not a time."""
    if s is None:
        return None
    t = str(s).strip()
    try:
        from zoneinfo import ZoneInfo
        et = ZoneInfo("America/New_York")
        m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})", t)
        if m:
            return now - dt.datetime.combine(dt.date.fromisoformat(t), dt.time(23, 59), et).timestamp()
        m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2})?)\s*(ET|UTC)", t)
        if m:
            x = dt.datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}")
            return now - x.replace(tzinfo=et if m.group(3) == "ET" else dt.timezone.utc).timestamp()
        t = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", t.replace("Z", "+00:00"))
        x = dt.datetime.fromisoformat(t)
        return now - (x if x.tzinfo else x.replace(tzinfo=et)).timestamp()
    except (TypeError, ValueError):
        return None


def hub_age(j, path: str, now: float) -> float | None:
    """The age of one hub file: its build time ('built' when 'asof' is only a data day: gamma, twin_days), else 'asof', else its newest
    graded day (scores.json)."""
    j = j if isinstance(j, dict) else {}
    a = str(j.get("asof") or "")
    if j.get("built") and (not a or re.fullmatch(r"\d{4}-\d{2}-\d{2}", a)):
        return any_age(now, j["built"])
    if a:
        return any_age(now, a)
    days = [str(d.get("day")) for d in (j.get("days") or []) if isinstance(d, dict) and d.get("day")]
    return any_age(now, max(days)) if days else any_age(now, j.get("built") or j.get("made"))


def vault_age(now: float, days_dir: str = VAULT_DAYS) -> tuple:
    """(age, newest day) of the ZEUS Brain vault's newest Day note (vault/ZEUS Brain/Days/Day YYYY-MM-DD.md); (None, None) without one."""
    try:
        ds = sorted(m.group(1) for f in os.listdir(days_dir) for m in [re.fullmatch(r"Day (\d{4}-\d{2}-\d{2})\.md", f)] if m)
    except OSError:
        return None, None
    return (any_age(now, ds[-1]), ds[-1]) if ds else (None, None)


def closed_s(t0: float, t1: float) -> float:
    """Seconds of [t0, t1] (unix) when the CME is shut: the weekend (Fri 17:00 -> Sun 18:00 ET), full-closure holidays (from 18:00 the
    evening before) and a half day's afternoon (halt -> 18:00), all by engine/cme_calendar. A session feed cannot move then, so these hours never count toward its age. Never raises."""
    try:
        from zoneinfo import ZoneInfo
        et = ZoneInfo("America/New_York")
        try:
            from engine import cme_calendar as _cme
        except Exception:  # noqa: BLE001
            _cme = None
        spans, d = [], dt.datetime.fromtimestamp(t0, et).date() - dt.timedelta(days=3)
        end = dt.datetime.fromtimestamp(t1, et).date() + dt.timedelta(days=1)
        while d <= end:
            if d.weekday() == 4:
                spans.append((dt.datetime.combine(d, dt.time(17, 0), et).timestamp(),
                              dt.datetime.combine(d + dt.timedelta(days=2), dt.time(18, 0), et).timestamp()))
            if d.weekday() < 5 and _cme is not None:
                try:
                    if _cme.full_closure(d):          # the trading date starts at 18:00 the evening before
                        spans.append((dt.datetime.combine(d - dt.timedelta(days=1), dt.time(18, 0), et).timestamp(),
                                      dt.datetime.combine(d + dt.timedelta(days=1), dt.time(0, 0), et).timestamp()))
                    ec = _cme.early_close(d)          # a half day (Christmas Eve 13:15): shut from the halt to 18:00
                    if ec is not None:
                        spans.append((dt.datetime.combine(d, dt.time(ec // 60, ec % 60), et).timestamp(),
                                      dt.datetime.combine(d, dt.time(18, 0), et).timestamp()))
                except Exception:  # noqa: BLE001
                    pass
            d += dt.timedelta(days=1)
        tot, last = 0.0, t0                       # the union of the shut spans inside [t0, t1] (a Friday holiday overlaps the weekend)
        for a, b in sorted(spans):
            a, b = max(a, last), min(b, t1)
            if b > a:
                tot += b - a
                last = b
        return tot
    except Exception:  # noqa: BLE001
        return 0.0


def _d(x):
    return x if isinstance(x, dict) else {}


def _l(x):
    return x if isinstance(x, list) else []


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def money(v):
    return "-" if v is None else ("-" if v < 0 else "") + "${:,.2f}".format(abs(v)).replace(".00", "")


def age_words(s):
    if s is None:
        return "age unknown"
    s = max(0, s)
    return f"{int(s // 60)} min" if s < 3600 else f"{s / 3600:.1f} h" if s < 172800 else f"{s / 86400:.1f} days"


# ------------------------------------------------------------------------------------------------ loading
def get(site: str, path: str, timeout=30):
    """(json or None, error). site = an https base or a local folder."""
    try:
        if site.startswith("http"):
            req = urllib.request.Request(site.rstrip("/") + "/" + path + f"?truth={int(time.time())}", headers={"Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8")), None
        with open(os.path.join(site, path), encoding="utf-8") as fh:
            return json.load(fh), None
    except Exception as e:  # noqa: BLE001
        return None, f"{e.__class__.__name__}: {str(e)[:80]}"


def pc_post(feed_cfg: dict | None, feed_file: str | None = None):
    """The PC's newest merged status post (tools/pc_feed.pick over a 70-minute ntfy window), or (None, why)."""
    if feed_file:
        try:
            return json.load(open(feed_file, encoding="utf-8")), None
        except Exception as e:  # noqa: BLE001
            return None, str(e)
    from tools import pc_feed as PF
    c = _d(feed_cfg)
    if not c.get("topic"):
        return None, "no status_feed.json topic"
    try:
        url = f"{str(c.get('ntfy') or 'https://ntfy.sh').rstrip('/')}/{c['topic']}/json?poll=1&since=70m"
        with urllib.request.urlopen(url, timeout=30) as r:
            msgs = [json.loads(x) for x in r.read().decode("utf-8").splitlines() if x.strip()]
        L = PF.pick(msgs)
        return (L, None) if L else (None, "no status post in the last 70 minutes")
    except Exception as e:  # noqa: BLE001
        return None, f"{e.__class__.__name__}"


# ------------------------------------------------------------------------------------------------ the truth
def bot_stopped(L: dict | None) -> str:
    """'' when the PC's bot is running live; else why its numbers are NOT the account's truth (finder round 2026-11-20: at 16:27 ET the bot
    was stopped on the paper adapter and the 50K's room read $1,771 against the real $1,025). pc.running false, or the paper adapter."""
    pc = _d(_d(L).get("pc"))
    if not pc:
        return ""
    if pc.get("running") is False:
        return "bot stopped: paper numbers"
    if str(pc.get("adapter") or "").lower() == "paper":
        return "bot on the paper adapter: paper numbers"
    return ""


def pr_row(L: dict, spec: dict) -> dict:
    """The post's "pr" row (engine/payout_ready) of one account: by the mf block's name for its PC id, else by its own name."""
    names = [str(_d(r).get("nm") or "") for r in _l(_d(L.get("mf")).get("a")) if isinstance(r, dict) and r.get("id") in spec["pc"]]
    names.append(str(spec.get("name") or ""))
    norm = lambda x: " ".join(re.findall(r"[a-z0-9#]+", x.lower()))   # noqa: E731
    want = {norm(n) for n in names if n}
    return next((_d(r) for r in _l(_d(L.get("pr")).get("a")) if isinstance(r, dict) and norm(str(r.get("nm") or "")) in want), {})


def truth_of(L: dict | None, now: float) -> dict:
    """{key: {name, balance, room, to_target, today, last: {day, usd} | None, t, age}} from the PC post. Empty without a post."""
    out = {}
    if not isinstance(L, dict):
        return out
    stop = bot_stopped(L)
    if stop:                               # the stopped bot's numbers are its paper twin's: the truth stays the last LIVE balances (life.acc)
        life = _d(_d(L.get("life")).get("acc"))
        rt0 = _f(_d(L.get("reporter")).get("t")) or _f(L.get("t")) or 0
        for k, spec in ACCTS.items():
            li = next((_d(life.get(i)) for i in (*spec["pc"], "x:" + spec["pc"][0]) if _d(life.get(i)).get("bal") is not None), None)
            if li:
                out[k] = {"name": spec["name"], "balance": _f(li.get("bal")), "room": None, "to_target": None, "today": None,
                          "funded": str(li.get("stage") or "") == "funded", "t": rt0, "age": now - rt0 if rt0 else None,
                          "stopped": stop, "src": "the last LIVE balance (life)"}
        return out
    t = _f(L.get("t")) or 0
    rt = _f(_d(L.get("reporter")).get("t")) or _f(L.get("rt")) or t
    accts = {a.get("id"): a for a in _l(L.get("accounts")) if isinstance(a, dict)}
    board = _d(L.get("board"))
    at = {a.get("id"): a for a in _l(_d(L.get("at")).get("a")) if isinstance(a, dict)}
    ntr = {r[1]: r for r in _l(_d(L.get("nt")).get("a")) if isinstance(r, list) and len(r) > 4 and r[1]}
    life = _d(_d(L.get("life")).get("acc"))
    for k, spec in ACCTS.items():
        a = next((accts[i] for i in spec["pc"] if i in accts), None)
        card = board.get("atlas") if k == "atlas" else board.get("lit") if k == "z50k" else None
        ev = _d(_d(a).get("eval"))
        bal = _f(ev.get("balance")) if a else _f(_d(card).get("balance"))
        src = ""
        if bal is None and not a:           # lead 12-07: the lite post has no accounts list: NinjaTrader's own cash (an eval's
            li = next((_d(life.get(i)) for i in (*spec["pc"], "x:" + spec["pc"][0]) if _d(life.get(i))), {})   # balance), else
            n = next((ntr[i] for i in spec["pc"] if i in ntr and _f(ntr[i][4]) is not None), None)          # the last LIVE one
            if n is not None and str(li.get("stage") or "") != "funded":     # a funded row's cash is MFFU's from-$0 profit
                bal, src = _f(n[4]), "nt"
            elif _f(li.get("bal")) is not None:
                bal, src = _f(li.get("bal")), "life"
        if bal is None:
            continue
        row = {"name": spec["name"], "balance": bal,
               "room": _f(ev.get("room")) if a else _f(_d(card).get("room")),
               "to_target": _f(ev.get("to_target")) if a else _f(_d(card).get("to_target")),
               "today": _f(ev.get("today")) if a else _f(_d(card).get("today_pnl")),
               "funded": "funded" in str(ev.get("status") or _d(card).get("status") or "").lower(), "t": rt, "age": now - rt if rt else None}
        if src:
            row["src"] = src
        if not a and not card and (row["room"] is None or row["to_target"] is None):
            # night-payday 12-15: a trimmed post's eval lanes (25K #2, Rapid EOD 25Ks) carry room / $ to pass only in the "pr" block
            # (engine/payout_ready, by lane name; mf maps the PC id to that name): the truth table showed "-" for them
            p = pr_row(L, spec)
            if p and not row["funded"]:
                row["room"] = row["room"] if row["room"] is not None else _f(p.get("rm"))
                row["to_target"] = row["to_target"] if row["to_target"] is not None else _f(p.get("ps"))
        if row["funded"]:                     # the ONE "to payout" (pc_feed.js payoutLines = the payout coach's need_more on the mf tracker)
            f = next((_d(r.get("f")) for r in _l(_d(L.get("mf")).get("a")) if isinstance(r, dict) and r.get("id") in spec["pc"] and r.get("f")), None)
            if f:
                try:
                    from engine import payout_coach as PCo
                    st = {"balance": bal, "cycle_start_balance": (bal - _f(f.get("cp"))) if _f(f.get("cp")) is not None else None, "best_day": _f(f.get("bd")),
                          "cycle_days": _f(f.get("cd")), "eligible_from": f.get("ef"), "payouts_n": _f(f.get("pn")), "room": row["room"]}
                    c = PCo.coach(st, "builder50k" if spec["plan"] == "builder50k" else "builder25k",
                                  dt.datetime.fromtimestamp(now, dt.timezone(dt.timedelta(hours=-5))).strftime("%Y-%m-%d"))
                    if c.get("ok"):
                        row["to_payout"] = 0.0 if c.get("eligible") else round(float(c.get("need_more") or 0), 2)
                except Exception:  # noqa: BLE001
                    pass
        tr = [x for i in spec["pc"] for x in _l(_d(at.get(i)).get("tr")) if isinstance(x, list) and len(x) >= 9 and x[1]]
        if tr:
            x = max(tr, key=lambda r: r[1])
            row["last"] = {"exit_t": int(x[1]), "day": dt.datetime.fromtimestamp(x[0], dt.timezone(dt.timedelta(hours=-5))).strftime("%Y-%m-%d"),
                           "usd": _f(x[8])}
        out[k] = row
    return out


# ------------------------------------------------------------------------------------------------ pass 1: the feeds
def feed_checks(site: str, now: float, feed_file: str | None = None) -> dict:
    F, errs = {}, {}
    for p in FEEDS:
        F[p], errs[p] = get(site, p)
    L, why = pc_post(F.get("status_feed.json"), feed_file)
    T = truth_of(L, now)
    probs, info = [], []

    def flag(level, where, what, wrong="", right=""):
        (probs if level != "info" else info).append({"level": level, "where": where, "what": what, "wrong": wrong, "right": right})

    if not L:
        flag("bad", "PC status post (ntfy)", f"no truth to compare with: {why}")
    elif bot_stopped(L):
        flag("warn", "PC status post", f"{bot_stopped(L)}: the bot is not running live, so its room / today / to-pass are NOT the accounts' truth; "
                                       "only the last LIVE balances are checked")
    else:
        a = now - (T[next(iter(T))]["t"] if T else (_f(L.get("t")) or now))
        if a > MAX_AGE["pc"]:
            flag("warn", "PC status post", f"the PC's report is {age_words(a)} old (it posts every 15 min)")
        # finder 12-20 18:30 ET: the PC's own verdict FEED STALE (no live NinjaTrader bars, price frozen at the Friday value since the
        # Sun 18:00 open) sat in the post while this check listed only the Rapids: no bars = no entry on ANY account. Market hours only.
        pv, rep = _d(L.get("pc_verdict")), _d(L.get("reporter"))
        if rep.get("market_open") is True and (str(pv.get("code") or "") == "FEED" or "feed_stale" in _l(rep.get("problems"))):
            flag("bad", "PC status post", "no live bars from NinjaTrader: the bot can take NO new entry on any account ("
                 + (str(pv.get("reason") or "FEED STALE")[:160]) + ")")
    # every planned account on the PC
    biz = _d(F.get("business/accounts.json"))
    planned = {r.get("key"): r for r in _l(biz.get("accounts")) if isinstance(r, dict)}
    ntl = _l(_d(_d(L).get("nt")).get("a"))
    k7r = {str(r.get("id")): r for r in _l(_d(_d(L).get("k7")).get("a")) if isinstance(r, dict) and r.get("id")}
    for k, spec in ACCTS.items():
        if k in T and T[k].get("src") == "life" and ntl and not any(isinstance(r, list) and len(r) > 1 and r[1] in spec["pc"] for r in ntl):
            c7 = _d(next((k7r[p] for p in spec["pc"] if p in k7r), None))
            lf = str(c7.get("lf") or "")[:10] if c7.get("base") == "fill" else ""
            if k in NOT_BOUGHT:
                flag("info", "PC status post", f"{spec['name']}: not bought (owner 12-07); its PC slot is still set up, nothing can trade there")
            elif lf:
                # finder 12-19 18:30 ET: both Rapids last filled 12-15 (keep-alive), then NinjaTrader reopened listing only 3 accounts:
                # an account that HAS traded and is gone from NinjaTrader's list (Account.All) = its connection is off; the keep-alive's
                # 1-micro trade cannot reach it, so the 7-day clock is at risk (was an 'info' line saying "never traded")
                hard = str(c7.get("hard") or "")[:10]
                flag("warn", "PC status post", f"{spec['name']}: NinjaTrader does not list this account now (it last filled {lf}): "
                     "no trade can reach it" + (f"; MFFU's last day for a trade is {hard}" if hard else "")
                     + ": check NinjaTrader's Accounts tab / its connection")
            else:
                flag("info", "PC status post", f"{spec['name']}: NinjaTrader shows no account behind this slot (never traded): nothing can trade there; "
                     "if it was bought, NinjaTrader can't see it")
        if k not in T and k in NOT_BOUGHT:                # owner 12-07: never bought, so its absence from the report is expected
            flag("info", "PC status post", f"{spec['name']}: not bought (owner 12-07); not in the PC's report, nothing to check")
        elif k not in T:
            st = str(_d(planned.get(spec["biz"])).get("status") or "")
            flag("info" if st in ("buying", "planned") else "warn", "PC status post",
                 f"{spec['name']} is not in the PC's report" + (f" (plan says '{st}')" if st else ""))
    # home.json: numbers under a real account id that are not the PC's
    h = _d(F.get("home.json"))
    hb = _d(h.get("board"))
    for a in _l(h.get("accounts")):
        if not isinstance(a, dict):
            continue
        k = next((kk for kk, s in ACCTS.items() if a.get("id") in s["pc"]), None)
        ev = _d(a.get("eval"))
        if k and k in T and _f(ev.get("balance")) is not None and abs(_f(ev["balance"]) - T[k]["balance"]) > 1:
            flag("bad" if a.get("badge") != "PAPER" else "warn", f"home.json accounts[id={a.get('id')}]",
                 f"{ACCTS[k]['name']}: home.json says balance {money(_f(ev['balance']))} (badge {a.get('badge')}, source {a.get('source')}); "
                 "any page that reads home.json without the PC post shows it", money(_f(ev["balance"])), money(T[k]["balance"]))
    for key, k in (("lit", "z50k"), ("atlas", "atlas")):
        c = _d(hb.get(key))
        if k in T and _f(c.get("balance")) is not None and abs(_f(c["balance"]) - T[k]["balance"]) > 1:
            flag("warn", f"home.json board.{key}", f"{ACCTS[k]['name']}: {c.get('source') or '?'} numbers ({c.get('badge') or 'no badge'})",
                 money(_f(c["balance"])), money(T[k]["balance"]))
        elif k in T and c.get("balance") is None:
            flag("info", f"home.json board.{key}", f"{ACCTS[k]['name']}: no numbers in the cloud copy (status '{c.get('status')}'): pages need the PC post")
    le = _d(_d(h.get("live")).get("eval"))
    if "z50k" in T and _f(le.get("balance")) is not None and abs(_f(le["balance"]) - T["z50k"]["balance"]) > 1:
        # lead 12-07: a block WITHOUT real: true is the cloud's paper twin by design; every page swaps in the PC's real 50K
        # (live.js / pc_feed.js eval50 -> live.eval, the twin kept as live.eval_paper), so only a "real" block that differs is wrong
        flag("warn" if le.get("real") else "info", "home.json live.eval",
             "the 50K eval block says real but is not the PC's" if le.get("real") else
             "the 50K eval block (read by older apps) is the cloud's paper twin; pages show the PC's real 50K",
             money(_f(le["balance"])), money(T["z50k"]["balance"]))
    # trades.json: the last closed trade per account
    tj = _d(F.get("trading/trades.json"))
    for k, row in T.items():
        last = row.get("last")
        if not last:
            continue
        rows = [r for r in _l(tj.get("trades")) if isinstance(r, dict) and r.get("src") == "live" and r.get("ak") == AK[k]]
        if not any(r.get("day") == last["day"] and abs((_f(r.get("usd")) or 0) - (last["usd"] or 0)) < 1 for r in rows):
            newest = max((r.get("day") or "" for r in rows), default="none")
            flag("info", "trading/trades.json", f"{row['name']}: the {last['day']} trade ({money(last['usd'])}) is not in the file yet (newest {newest}); "
                 "pages must add the PC post's trades (Trading does: feedRows)")
    # night-payday 12-15: the file's REAL money per eval account (src=live only, paper / backtest never money) vs the PC's own balance:
    # an eval started at $25,000 / $50,000, so balance - start is every real $ it made; a gap = trades missing from trades.json (the lead:
    # Nov 30 + Dec 1 on the 50K) or hand trades / fees the file never saw. Funded accounts restart at $0 mid-file: not compared.
    for k, row in T.items():
        if row.get("funded") or row.get("balance") is None or row.get("stopped"):
            continue
        start = 50000.0 if ACCTS[k]["plan"] in ("builder50k", "rapideod50") else 25000.0
        rows = [r for r in _l(tj.get("trades")) if isinstance(r, dict) and r.get("src") == "live" and r.get("ak") == AK[k]]
        if not rows and not tj:
            continue
        got = round(sum(_f(r.get("usd")) or 0.0 for r in rows), 2)
        gap = round(row["balance"] - start - got, 2)
        if abs(gap) > LEDGER_GAP_USD:
            # night-1217: the file now carries the PC's own number per eval account (tools/trading_export.pc_truth, "as of" the PC's post).
            # When that declared number still matches the PC's balance, the file is honest (its trade list is incomplete and says so by how
            # much): info. A declared number the PC has since moved past (a trade after the build) or none at all stays a warn.
            pt = _d(tj.get("pc_truth"))
            dec = _f(_d(_d(pt.get("a")).get(AK[k])).get("pnl"))
            if dec is not None and _f(pt.get("t")) and abs(dec - (row["balance"] - start)) <= LEDGER_GAP_USD:
                from zoneinfo import ZoneInfo
                when = dt.datetime.fromtimestamp(_f(pt["t"]), ZoneInfo("America/New_York")).strftime("%b %d %H:%M")
                flag("info", "trading/trades.json", f"{row['name']}: the file's {len(rows)} listed trades add to {money(got)}; it carries the PC "
                     f"balance {money(dec)} since the start as of {when} ET ({money(gap)} of fills the cloud never got)")
                continue
            flag("warn", "trading/trades.json", f"{row['name']}: the PC balance says {money(row['balance'] - start)} since the start, the file's "
                 f"{len(rows)} real trades add to {money(got)}: {money(gap)} of real P&L is not in trades.json (missing trades or hand closes)",
                 money(got), money(row["balance"] - start))
    # ages
    def iso_age(s):
        try:
            return now - dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
        except (TypeError, ValueError):
            return None

    def day_age(s):
        try:
            return now - dt.datetime.fromisoformat(str(s)[:10] + "T23:59:00+00:00").timestamp()
        except (TypeError, ValueError):
            return None
    # day-1220-dataflow: the age of trades.json = its newest LIVE trade day (upto.live_*), not the data branch's newest day folder: on 12-18
    # the folders reached 12-17 while the live rows stopped at 12-15, and this check called the file current
    live_to = max([str(v) for k, v in _d(tj.get("upto")).items() if str(k).startswith("live_") and v] or [""]) or None
    trades_to = live_to or (_d(tj.get("data_branch")).get("to") if tj.get("data_branch") else None)
    trades_age = day_age(trades_to) if trades_to else None
    fills = [str(r.get("lf")) for r in _l(_d(_d(L).get("k7")).get("a")) if isinstance(r, dict) and r.get("lf")] + \
        [str(row["last"]["day"]) for row in T.values() if _d(row.get("last")).get("day")]
    if trades_age is not None and fills and str(trades_to or "") >= max(fills):
        trades_age = 0.0                     # lead 12-07: every day the PC filled is in the file: nothing newer to add (no trade since)
    elif trades_age is not None and fills and str(trades_to or "") < max(fills):
        flag("warn", "trading/trades.json", f"the PC filled a trade on {max(fills)} but the file's newest live trade is {trades_to}: "
             "the nightly rebuild did not get the PC's newer trades (docs/DATA_FLOW.md, live trades)", str(trades_to), max(fills))
    ages = {"home.json": iso_age(h.get("built")), "data.json": iso_age(_d(F.get("data.json")).get("built")),
            "nq/brief.json": iso_age(_d(F.get("nq/brief.json")).get("built_at")), "edge.json": iso_age(_d(F.get("edge.json")).get("built")),
            "kalshi/k8.json": (now - _f(_d(F.get("kalshi/k8.json")).get("t"))) if _f(_d(F.get("kalshi/k8.json")).get("t")) else
                              iso_age(_d(F.get("kalshi/k8.json")).get("built") or _d(F.get("kalshi/k8.json")).get("updated")),   # k8_plan v1 writes 'updated' (lead 12-16)
            "trading/trades.json": trades_age,
            "business/payday.json": day_age(_d(F.get("business/payday.json")).get("date")),
            "business/fleet_plan.json": day_age(_d(F.get("business/fleet_plan.json")).get("date")),
            "nq/news_week.json": day_age(_d(F.get("nq/news_week.json")).get("built"))}
    lim = dict(MAX_AGE)
    for p in HUBS:                           # day-1220-dataflow: every data hub file, the crawler included
        j, e = get(site, p)
        errs[p] = e
        ages[p] = hub_age(j, p, now) if j is not None else None
        lim[p] = HUB_MAX.get(p, HUB_MAX_S)
    if os.path.isdir(VAULT_DAYS):            # the ZEUS Brain vault lives in the repo (vault/), not on the site
        va, vd = vault_age(now)
        ages["vault Day note"] = va
        lim["vault Day note"] = VAULT_MAX_S
        if vd:
            info.append({"level": "info", "where": "vault Day note", "what": f"newest Day note: Day {vd}", "wrong": "", "right": ""})
    for p, a in ages.items():
        if errs.get(p):
            flag("bad", p, f"could not load: {errs[p]}")
        elif a is None:
            flag("info", p, "no build time in the file")
        elif a > lim.get(p, 86400) + (closed_s(now - a, now) if p in AGE_FEEDS else 0):
            shut = closed_s(now - a, now) if p in AGE_FEEDS else 0
            flag("warn", p, f"{age_words(a)} old (allowed {age_words(lim.get(p, 86400))}"
                 + (f" + {age_words(shut)} the market was shut" if shut else "") + ")" + (f": {WHY_OLD[p]}" if p in WHY_OLD else ""))
    for s in _l(_d(_d(F.get("nq/brief.json")).get("data")).get("stale")):
        flag("info", "nq/brief.json data.stale", str(s))
    eh = _d(_d(F.get("edge.json")).get("eh"))
    if isinstance(eh.get("a"), list) and len(eh["a"]) > 3 and (day_age(eh["a"][3]) or 0) > 7 * 86400:
        flag("warn", "edge.json eh.a", f"ATLAS's edge light uses data to {eh['a'][3]} ({age_words(day_age(eh['a'][3]))} old): LEAD_WIRES nqdash3 F")
    return {"truth": T, "problems": probs, "info": info, "ages": {k: (None if v is None else int(v)) for k, v in ages.items()}, "pc": L is not None}


# ------------------------------------------------------------------------------------------------ pass 2: the pages
VISIBLE = ["", "nq/", "board/", "trading/", "aegis/", "pnyx/", "demeter/", "fates/", "kronos/", "journal/", "ledger/", "business/", "business/accounts.html",
           "business/mffu.html", "hera/", "oikos/", "chrysos/", "mercury/", "compass/", "planner/", "helios/", "clio/", "atlas/", "widget/", "gate/"]
SIZE_OF = {"builder50k": (46000, 56000), "builder25k": (23000, 29000), "rapideod25": (23000, 29000)}
MONEY_RX = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d{4,6}(?:\.\d{1,2})?)")
PAYOUT_RX = re.compile(r"to payout\s*:?\s*\$\s?([\d,]+(?:\.\d+)?)", re.I)
ROOM_RX = re.compile(r"(?:drawdown left|room left|room|cushion)\s*:?\s*\$\s?([\d,]+(?:\.\d+)?)", re.I)
NOT_STATE = re.compile(r"target|floor|buffer|start|payout line|ask at|pass at|goal|line|max|plan|limit|at \$|reach|net|\bPF\b|a month|/mo|backtest|research|"
                       r"\bH[12]\b|20\d\d|best close|above \$|under \$|over \$|\+\$|you wrote|owner_note|typed|· you\b", re.I)
# pages that must show every account's truth (data truth slice: nq/, trading/, board/)
MUST_SHOW = ("nq/", "trading/", "board/")


def page_checks(site: str, T: dict, pages=None, wait_ms=7000) -> list:
    """Each page's visible text after its feeds load: balance-like / room-like $ that match no account's truth or a plan constant."""
    from playwright.sync_api import sync_playwright
    bal_ok = {round(r["balance"]) for r in T.values()} | CONST
    room_ok = {round(r["room"]) for r in T.values() if r.get("room") is not None}
    lo, hi = 23000, 56000
    out = []
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1)
        for path in pages or VISIBLE:
            p = ctx.new_page()
            url = site.rstrip("/") + "/" + path
            row = {"page": path or "(root)", "url": url, "bad_balances": [], "bad_rooms": [], "demo": False, "names": [], "error": None, "missing": [], "bad_payout": []}
            try:
                p.goto(url, wait_until="load", timeout=45000)
                p.wait_for_timeout(wait_ms)
                txt = p.evaluate("() => document.body ? document.body.innerText : ''")
                frames = p.evaluate("() => [...document.querySelectorAll('iframe')].length")
                row["frames"] = frames
                for m in MONEY_RX.finditer(txt):
                    v = float(m.group(1).replace(",", ""))
                    if lo <= v <= hi and round(v) not in bal_ok and not any(abs(round(v) - c) <= 1 for c in bal_ok):
                        near = txt[max(0, m.start() - 40):m.end() + 12].replace("\n", " ")
                        if not NOT_STATE.search(near):
                            row["bad_balances"].append({"value": v, "context": txt[max(0, m.start() - 60):m.end() + 20].replace("\n", " ").strip()})
                for m in ROOM_RX.finditer(txt):
                    v = float(m.group(1).replace(",", ""))
                    if 50 <= v <= 3000 and room_ok and not any(abs(v - r) <= 1 for r in room_ok):
                        row["bad_rooms"].append({"value": v, "context": txt[max(0, m.start() - 40):m.end() + 20].replace("\n", " ").strip()})
                dm = re.search(r"\bDEMO\b|Example numbers|EXAMPLE", txt)
                row["demo"] = bool(dm)
                pay_ok = {round(r["to_payout"]) for r in T.values() if r.get("to_payout") is not None}
                for m in PAYOUT_RX.finditer(txt):
                    v = float(m.group(1).replace(",", ""))
                    if pay_ok and not any(abs(v - x) <= 1 for x in pay_ok):
                        row["bad_payout"].append({"value": v, "context": txt[max(0, m.start() - 50):m.end() + 10].replace("\n", " ").strip()})
                row["demo_ctx"] = txt[max(0, dm.start() - 50):dm.end() + 70].replace("\n", " ").strip() if dm else ""
                if path in MUST_SHOW:                  # my pages: every account's balance (and ATLAS's today) must be on screen
                    flat = txt.replace(",", "")
                    row["missing"] = [f"{r['name']} {money(r['balance'])}" for r in T.values() if str(int(round(r["balance"]))) not in flat
                                      and str(int(r["balance"])) not in flat]
                    row["missing"] += [f"{r['name']} today {money(r['today'])}" for r in T.values() if r.get("today") and abs(r["today"]) >= 1
                                       and str(int(round(abs(r["today"])))) not in flat and str(int(abs(r["today"]))) not in flat]
                row["names"] = [r["name"] for r in T.values() if r["name"].split(" ")[0] in txt]
            except Exception as e:  # noqa: BLE001
                row["error"] = f"{e.__class__.__name__}: {str(e)[:100]}"
            finally:
                p.close()
            out.append(row)
        br.close()
    return out


# ------------------------------------------------------------------------------------------------ report
def report_md(R: dict, now: float) -> str:
    T = R["truth"]
    lines = [f"# Truth check ({dt.datetime.fromtimestamp(now, dt.timezone.utc):%Y-%m-%d %H:%M} UTC)", "",
             "Read only (tools/truth_check.py). TRUTH = the PC's own 15-minute report; every other number is checked against it.", "",
             "## The truth now (PC report)", "", "| account | balance | room | to pass | to payout (coach) | today | last trade | age |", "|---|---|---|---|---|---|---|---|"]
    for k, r in T.items():
        last = r.get("last")
        lines.append(f"| {r['name']}{' (' + r['stopped'] + ' ignored; ' + r.get('src', '') + ')' if r.get('stopped') else ''} | {money(r['balance'])} | {money(r['room'])} | {'-' if r['funded'] else money(r['to_target'])} | {money(r.get('to_payout')) if r['funded'] else '-'} | {money(r['today'])} | "
                     f"{(last['day'] + ' ' + money(last['usd'])) if last else '-'} | {age_words(r['age'])} |")
    lines += ["", f"## Problems ({len(R['problems'])})", "", "| level | where | what | shown | should be |", "|---|---|---|---|---|"]
    for p in R["problems"]:
        lines.append(f"| {p['level']} | {p['where']} | {p['what']} | {p['wrong']} | {p['right']} |")
    lines += ["", f"## Notes ({len(R['info'])})", ""] + [f"- {p['where']}: {p['what']}" for p in R["info"]]
    if R.get("pages") is not None:
        lines += ["", "## Pages (390 x 844, after their feeds load)", "", "| page | wrong balance-like $ | wrong room $ | wrong to payout | DEMO shown | accounts named | missing (nq / trading / board) |", "|---|---|---|---|---|---|---|"]
        for p in R["pages"]:
            if p["error"]:
                lines.append(f"| {p['page']} | error: {p['error']} | | | |")
                continue
            bb = "; ".join(f"{money(x['value'])} ({x['context'][:70]})" for x in p["bad_balances"][:3]) or "-"
            rr = "; ".join(f"{money(x['value'])} ({x['context'][:60]})" for x in p["bad_rooms"][:3]) or "-"
            pp = "; ".join(f"{money(x['value'])} ({x['context'][:60]})" for x in p.get("bad_payout") or []) or "-"
            lines.append(f"| {p['page']} | {bb} | {rr} | {pp} | {('YES: ' + p.get('demo_ctx', '')[:90]) if p['demo'] else '-'} | {', '.join(p['names']) or '-'} | {'; '.join(p.get('missing') or []) or '-'} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--site", default=SITE)
    ap.add_argument("--feed", default=None)
    ap.add_argument("--pages", action="store_true")
    ap.add_argument("--only", default="", help="comma list of page paths for --pages")
    ap.add_argument("--json", default=None)
    ap.add_argument("--md", default=MD_OUT)
    ap.add_argument("--now", type=float, default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    now = a.now or time.time()
    R = feed_checks(a.site, now, a.feed)
    if a.pages:
        R["pages"] = page_checks(a.site, R["truth"], [x for x in a.only.split(",") if x] or None)
    if a.md:
        os.makedirs(os.path.dirname(a.md), exist_ok=True)
        open(a.md, "w", encoding="utf-8").write(report_md(R, now))
    if a.json:
        json.dump(R, open(a.json, "w"), indent=1, default=str)
    nb = len(R["problems"]) + sum(1 for p in R.get("pages") or [] if p["bad_balances"] or p["bad_rooms"] or p["error"] or p.get("missing") or p.get("bad_payout"))
    print(f"truth check: {len(R['truth'])} accounts in the PC report, {len(R['problems'])} feed problems, {len(R['info'])} notes"
          + (f", {sum(1 for p in R['pages'] if p['bad_balances'] or p['bad_rooms'])} pages with a wrong $" if a.pages else "") + f" -> {a.md}")
    return 0 if nb >= 0 else 1


if __name__ == "__main__":
    sys.exit(main())
