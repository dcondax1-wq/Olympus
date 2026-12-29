"""ONE MESSAGE, EVERYTHING CHECKED (owner 2026-12-20: "when I get back, I need one message that will run everything again").

The owner sends "Back - run everything" (.claude/skills/run-everything/SKILL.md). This prints, from the PC's newest status post
(the same ntfy feed the phone's bot light reads): the PC, the live data, one line per account (in NinjaTrader / armed / 7-day
clock), then THE ONE next click, worst first, or ALL GREEN. Same rules as the bot light (renaissance/botlight.js: an armed account
NinjaTrader does not list cannot get a trade; 'bars stale' = market open and the PC's FEED verdict) and the 7-day clock (engine/
clock7 "k7"). Read-only: never sends a command, never arms, never places an order.

    python3 tools/run_everything.py                  # the live post (tools/web_public/status_feed.json)
    python3 tools/run_everything.py --post f.json [--now EPOCH] [--json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")

NAMES = {"lit": "Zlarior 50K", "b25k_2": "Zlarior 25K #2", "atlas": "ATLAS 25K", "rapid": "Rapid EOD 25K",
         "rapid2": "Rapid EOD 25K #2", "rapid3": "Rapid EOD 25K #3"}
ORDER = ["lit", "b25k_2", "atlas", "rapid", "rapid2", "rapid3"]
AR_ID = {"lit": ["mffu50k_eval", "lit"]}          # "ar" key -> the ids NinjaTrader rows / k7 rows use (botlight NT_ID)
SILENT_S = 20 * 60                                # the PC posts every ~15 min (botlight: late / silent)

CLICK = {
    "pc": "Check the PC is on and awake, then in the bot folder double-click tools\\bat\\BOTS_BACK.bat (or TRADE_HOME.bat -> M -> 7): "
          "it opens NinjaTrader, waits for live bars, starts the bot. Log in to NinjaTrader if it asks.",
    "bot": "In the bot folder double-click tools\\bat\\BOTS_BACK.bat (or TRADE_HOME.bat -> M -> 7): it opens NinjaTrader if closed, "
           "waits for live bars, starts the bot.",
    # a bot HE stopped (or a long-off PC) does not come back armed: Stop clears data/autostart.json and BOTS_BACK never arms a
    # real account (docs/BOTS_BACK.md). Not armed = no keep-alive. START_BOT never lifts a pause (data/entry_pause.json stays).
    "start": "In the bot folder double-click START_BOT.bat: it opens NinjaTrader (log in), then you type your live phrase. "
             "Check NinjaTrader lists all your accounts. Start it by 2:45 PM ET (3:15 PM is the last moment that can still work): the keep-alives run 3:33-3:48 PM by themselves. "
             "A pause stays on: only the keep-alive trades. (BOTS_BACK.bat does not re-arm a bot you stopped.)",
    "connect": "In NinjaTrader: Connections -> click every connection that is not connected.",
    "reload": "Right-click the MNQ 5-minute chart -> Reload NinjaScript (or remove and re-add LE_BarFeed on it).",
    "autostart": "In NinjaTrader: Connections -> Configure -> tick 'Connect on startup' on every connection -> OK (once; then a "
                 "restart reconnects by itself).",
    "update": "When no trade is open, double-click UPDATE.bat in the bot folder (about 5 minutes; the bot restarts and re-arms "
              "itself, as on 12-15).",
}
SIM_FIX = "d25a891cb"     # engine/pc_checklist: 'Connect on startup' ignores Simulation / Playback (the owner's MFFU accounts
                          # run on NinjaTrader's Simulation connection, which has no Configure): older PC code = false alarm
BEHIND_DAYS = 2           # the PC's code older than this (and newer code waiting) = one UPDATE.bat


def code_info(sha) -> dict:
    """The PC's git commit (ck.up.v) against this checkout's HEAD: {"sha", "days" (age of the PC's commit), "behind"
    (commits), "sim_fix" (has SIM_FIX)}; {} when git cannot tell (unknown commit, no git)."""
    import subprocess
    sha = str(sha or "").strip()
    if not sha or not all(c in "0123456789abcdef" for c in sha.lower()):
        return {}
    def git(*a):
        return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, timeout=20)
    try:
        t = git("log", "-1", "--format=%ct", sha)
        if t.returncode != 0 or not t.stdout.strip():
            return {}
        n = git("rev-list", "--count", f"{sha}..HEAD")
        fx = git("merge-base", "--is-ancestor", SIM_FIX, sha)
        return {"sha": sha, "days": round((time.time() - int(t.stdout.strip())) / 86400, 1),
                "behind": int(n.stdout.strip() or 0) if n.returncode == 0 else None, "sim_fix": fx.returncode == 0}
    except Exception:  # noqa: BLE001
        return {}


def back_after_off(today: str, off_days, heard: str | None = None) -> bool:
    """The bot has not run since a planned-off stretch: he stopped it himself before it, so BOTS_BACK.bat would start it NOT armed
    (docs/BOTS_BACK.md) and no account would get its keep-alive: START_BOT.bat is the click (rehearsal of Mon 12-28, wave 12-26).
    True when an off day lies in the 2 days before `today`, or anywhere between the PC's last post (`heard`) and today."""
    try:
        t = dt.date.fromisoformat(today)
        lo = t - dt.timedelta(days=2)
        if heard:
            lo = min(lo, max(dt.date.fromisoformat(heard), t - dt.timedelta(days=30)))
        return any(lo <= dt.date.fromisoformat(str(d)[:10]) < t for d in off_days or [])
    except (TypeError, ValueError):
        return False


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def _l(x) -> list:
    return x if isinstance(x, list) else []


def _hidden() -> tuple:
    try:
        from engine import hidden_bots
        return tuple(str(h).lower() for h in hidden_bots.hidden())
    except Exception:  # noqa: BLE001
        return ()


def _off_days() -> list:
    try:
        return [str(x) for x in _l(json.load(open(os.path.join(ROOT, "tools", "web_public", "pc_off.json"), encoding="utf-8")).get("days"))]
    except Exception:  # noqa: BLE001
        return []


def _wd(day) -> str:
    try:
        d = dt.date.fromisoformat(str(day)[:10])
        return f"{d:%a} {d:%m-%d}"
    except Exception:  # noqa: BLE001
        return str(day or "?")


def _hm(t) -> str:
    try:
        return dt.datetime.fromtimestamp(int(t), ET).strftime("%a %H:%M ET")
    except Exception:  # noqa: BLE001
        return "?"


def _act(c: dict, now: int):
    """The keep-alive's day, re-counted here with today's engine/clock7 (a PC that has not updated yet still posts the old evening
    day: Sun 12-20 18:45 'Tue 12-22' for the Mon 12-21 keep-alive); the PC's own word when the re-count cannot run."""
    try:
        from engine import clock7 as C
        hard = dt.date.fromisoformat(str(c.get("hard"))[:10])
        if c.get("base") == "start":
            r = C.row(str(c.get("id")), str(c.get("nm") or ""), None, (hard - dt.timedelta(days=6)).isoformat(), now)
        else:
            r = C.row(str(c.get("id")), str(c.get("nm") or ""), c.get("lf"), None, now)
        if r and r.get("hard") == c.get("hard"):
            return r.get("act") or c.get("act")
    except Exception:  # noqa: BLE001
        pass
    return c.get("act")


def power_line(post, now: int) -> str:
    """The PC's own Windows log (report "pw", 'x' = came back without a clean shutdown): two or more in 3 days = the bot can die in the
    middle of a trade or before the keep-alive. Information only: no click fixes it, so it never blocks ALL GREEN. "" = nothing to say."""
    ts = sorted({int(r[0]) for r in _l(_d(post).get("pw")) if isinstance(r, (list, tuple)) and len(r) == 2
                 and isinstance(r[0], (int, float)) and not isinstance(r[0], bool) and str(r[1])[:1] == "x" and 0 <= now - r[0] <= 3 * 86400})
    if len(ts) < 2:
        return ""
    return (f"PC POWER: it came back {len(ts)} times in 3 days without a clean shutdown (last {_hm(ts[-1])}): a held power button, a wall "
            "switch, a power cut or a crash. If the bot is on when it happens, it stops")


def check(post, now=None, off_days=None, hide=None, code=None) -> dict:
    """Pure: the newest PC post (None = nothing heard in the feed window) -> {"pc", "data", "accounts": [...], "autostart",
    "issues": [...], "next": the one click (or ""), "then": [later clicks], "green": bool}. Never raises.
    code = code_info(the PC's ck.up.v) ({} = unknown): an old PC gets the UPDATE.bat click, and its 'Connect on startup' flag is
    ignored when its code predates SIM_FIX (the owner's NinjaTrader has no Configure for Simulation)."""
    try:
        return _check(post, now, off_days, hide, code)
    except Exception as e:  # noqa: BLE001
        return {"pc": f"could not read the PC post ({e.__class__.__name__})", "data": "", "accounts": [], "autostart": None,
                "issues": ["unreadable post"], "next": CLICK["pc"], "then": [], "green": False}


def _check(post, now, off_days, hide, code=None) -> dict:
    now = int(now or time.time())
    hide = tuple(hide) if hide is not None else _hidden()
    off_days = list(off_days) if off_days is not None else _off_days()
    today = dt.datetime.fromtimestamp(now, ET).date().isoformat()
    L = _d(post)
    out = {"pc": "", "data": "", "accounts": [], "autostart": None, "issues": [], "next": "", "then": [], "green": False,
           "power": power_line(L, now)}
    clicks = []

    def need(key, why):
        out["issues"].append(why)
        if CLICK[key] not in clicks:
            clicks.append(CLICK[key])

    t = L.get("t") or _d(L.get("pc")).get("t")
    age = now - int(t) if isinstance(t, (int, float)) else None
    # wave 12-26: the first day after days he switched the PC off (Mon 12-28): his Stop cleared the armed state, so BOTS_BACK would
    # bring back an unarmed bot = no keep-alive on the last day. START_BOT is right there, and leaves a running bot alone.
    back = (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat() in off_days
    if not L or age is None or age >= SILENT_S:
        heard = f"last heard {_hm(t)}" if age is not None else "nothing heard in the last 70 minutes"
        if today in off_days:
            out.update(pc=f"PC off today (your choice), {heard}", green=False)
            out["issues"].append("PC off (planned)")
            out["next"] = "Turn the PC on, then " + CLICK["start"][0].lower() + CLICK["start"][1:]
            return out
        out["pc"] = f"PC SILENT, {heard}"
        need("pc", "the PC is not posting")
        if back:
            clicks[:] = ["Turn the PC on, then " + CLICK["start"][0].lower() + CLICK["start"][1:]]
        out["next"], out["then"] = clicks[0], clicks[1:]
        if back_after_off(today, off_days, dt.datetime.fromtimestamp(int(t), ET).date().isoformat() if age is not None else None):
            out["next"] = "Turn the PC on, then " + CLICK["start"][0].lower() + CLICK["start"][1:]
        return out

    rp, pc = _d(L.get("reporter")), _d(L.get("pc"))
    probs = [str(p) for p in _l(rp.get("problems"))]
    mkt = rp.get("market_open")
    off = []
    if pc.get("running") is False or "bot_stopped" in probs:
        off.append("bot stopped")
    if rp.get("server") is False or "bot_down" in probs:
        off.append("bot server down")
    if rp.get("nt") is False or "nt_down" in probs:
        off.append("NinjaTrader closed")
    elif rp.get("nc") == 0:
        off.append("NinjaTrader disconnected")
    out["pc"] = (f"PC post {_hm(t)} ({max(0, age) // 60} min old) · " + ("Bot OFF: " + ", ".join(off) if off else "Bot ON")
                 + " · market " + ("open" if mkt is True else "shut" if mkt is False else "unknown"))
    try:                                            # owner 12-21: LIT paused on purpose (engine/lit_pause) = info, never an issue
        from engine.lit_pause import BANNER as _LPB, in_post as _lp_in
        if _lp_in(L):
            out["lit_paused"] = _LPB
    except Exception:  # noqa: BLE001
        pass
    try:                                            # fix wave 12-22: all trading paused by the owner (post "ep"): info, never an issue
        from engine.entry_pause import from_post as _ep_head
        eh = _ep_head(L)
        if eh:
            out["paused"] = eh
            out.pop("lit_paused", None)
    except Exception:  # noqa: BLE001
        pass
    # the server answers and the bot stays off = his Stop; so is a bot that has not run since his days off
    stopped = bool(off) and (("bot stopped" in off and "bot server down" not in off) or
                             ("bot server down" in off and back_after_off(today, off_days)))
    for o in off:
        need("connect" if o == "NinjaTrader disconnected" else "start" if stopped or back else "bot", o)

    pv = _d(L.get("pc_verdict"))
    stale = mkt is True and (str(pv.get("code") or "") == "FEED" or "feed_stale" in probs)
    price = L.get("price")
    why = str(pv.get("reason") or "FEED STALE: no fresh NinjaTrader bars").split(". ")[0].split(", no new entries")[0][:120]
    out["data"] = (f"FROZEN at {price} ({why})" if stale
                   else f"live (price {price})" if mkt is True else f"market shut (last price {price})")

    ar = _d(L.get("ar"))
    keys = [k for k in ar if isinstance(ar.get(k), list) and not any(h and h in str(k).lower() for h in hide)]
    # finder 12-25: a stopped bot (or one that came back without an account) posts only the bots it loaded, while the 7-day list (k7)
    # still has every account: those get a row too, or an account on its last day is simply missing from his Monday checklist.
    k7ids = [str(_d(r).get("id")) for r in _l(_d(L.get("k7")).get("a")) if _d(r).get("id")]
    known = {i for k in keys for i in AR_ID.get(k, [k])}
    unloaded = [next((k for k, ids in AR_ID.items() if i in ids), i) for i in k7ids
                if i not in known and not any(h and h in i.lower() for h in hide)]
    keys += [k for k in dict.fromkeys(unloaded) if k not in keys]
    keys.sort(key=lambda k: ORDER.index(k) if k in ORDER else 99)
    rows = _l(_d(L.get("nt")).get("a"))
    nti = {str(r[1]) for r in rows if isinstance(r, list) and len(r) > 1 and r[1] is not None}
    k7 = {str(_d(r).get("id")): _d(r) for r in _l(_d(L.get("k7")).get("a"))}
    lost = []
    for k in keys:
        v = _l(ar.get(k))
        on, armed = bool(v[:1] and v[0]), bool(len(v) > 1 and v[0] and v[1])
        ids = AR_ID.get(k, [k])
        listed = (any(i in nti for i in ids)) if nti else None
        c = next((k7[i] for i in ids if i in k7), {})
        clock = ""
        if c.get("hard"):
            left = c.get("left")
            clock = (f"7-day: last day {_wd(c['hard'])}" + (" (TODAY)" if left == 0 else " (PASSED)" if isinstance(left, int) and left < 0
                     else f" ({left} day{'s' if left != 1 else ''})" if isinstance(left, int) else ""))
            act = _act(c, now)
            if act and c.get("on") is not False:
                clock += f", keep-alive {_wd(act)} 3:33 PM"
            elif c.get("on") is False:
                clock += ", keep-alive OFF"
        acct = {"key": k, "name": NAMES.get(k, k), "on": on, "armed": armed, "listed": listed, "clock": clock,
                "lvl": str(c.get("lvl") or "")}
        out["accounts"].append(acct)
        if armed and listed is False:
            lost.append(acct["name"])
        if on and not armed:
            out["issues"].append(f"{acct['name']} is on but not armed (your phrase arms it; Claude never does)")
        if k in unloaded and not off:
            out["issues"].append(f"{acct['name']}: the bot is on without this account, so no keep-alive can reach it"
                                 + (f" (last day {_wd(c['hard'])})" if c.get("hard") else "") + ": tell Claude")
        if c.get("lvl") == "bad" and (listed is False or c.get("on") is False):
            out["issues"].append(f"{acct['name']}: 7-day clock red and no keep-alive can reach it: it needs one filled trade by "
                                 f"{_wd(c.get('hard'))} (1 MNQ by hand, in and out, before 4:05 PM ET)")
    if lost or stale:
        why = []
        if stale:
            why.append("no live data")
        if lost:
            why.append("NinjaTrader does not list " + " and ".join(lost))
        if lost or not nti:
            need("connect", "; ".join(why))
        else:                                       # every account listed, yet no bars: the chart's feed script
            need("reload", "no live data with every account listed")
    # 'Connect on startup' is never an ask (owner 2026-12-15 screenshot + 2026-12-21 "It's not there I'm telling you"): his
    # NinjaTrader has no Connections > Configure (MFFU runs on the Simulation connection, which comes up with NinjaTrader's own
    # login). The PC's config.xml flag reads a connection he cannot see or tick, so it is neither printed nor clicked.
    out["autostart"] = None
    code = _d(code)
    if code.get("days") is not None and code["days"] >= BEHIND_DAYS and (code.get("behind") or 0) > 0:
        out["issues"].append(f"the PC runs code from {code['days']:.0f} days ago ({code['behind']} updates waiting; the daily "
                             "auto-update has not run)")
        clicks.append(CLICK["update"])
    if stale and CLICK["connect"] in clicks and CLICK["reload"] not in clicks:
        clicks.insert(clicks.index(CLICK["connect"]) + 1, "If the price is still frozen 5 minutes later: " + CLICK["reload"][0].lower() + CLICK["reload"][1:])
    out["next"], out["then"] = (clicks[0], clicks[1:]) if clicks else ("", [])
    out["green"] = not out["issues"]
    return out


def render(r: dict) -> str:
    lines = [r.get("pc") or "", "Data: " + (r.get("data") or "?")]
    if r.get("lit_paused"):
        lines.append(f"{r['lit_paused']} (intended; resume: tools/bat/LIT_RESUME.bat)")
    if r.get("paused"):
        lines.append(f"{r['paused']}: no strategy trades, by your choice (only your own words turn trading back on)")
    if r.get("accounts"):
        lines.append("Accounts:")
        for a in r["accounts"]:
            lst = "?" if a["listed"] is None else ("yes" if a["listed"] else "NO")
            lines.append(f"  {a['name']:<17} in NinjaTrader {lst:<3} · armed {'yes' if a['armed'] else 'NO':<3}"
                         + (f" · {a['clock']}" if a["clock"] else ""))
    if r.get("autostart") is not None:
        lines.append("Connect on startup: " + ("on" if r["autostart"] else "OFF"))
    if r.get("power"):
        lines.append(r["power"])
    if r.get("green"):
        lines.append("ALL GREEN: nothing to click.")
    else:
        for i in r.get("issues") or []:
            lines.append("  ! " + i)
        if r.get("next"):
            lines.append("NEXT CLICK: " + r["next"])
        for i, t in enumerate(r.get("then") or [], 2):
            lines.append(f"THEN ({i}): {t}")
    return "\n".join(x for x in lines if x)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--post", help="a saved PC post (JSON) instead of the live feed")
    ap.add_argument("--now", type=int, help="epoch seconds (tests)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.post:
        try:
            post = json.load(open(a.post, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            post, err = None, str(e)
    else:
        from tools import truth_check as T
        try:
            cfg = json.load(open(os.path.join(ROOT, "tools", "web_public", "status_feed.json"), encoding="utf-8"))
        except Exception:  # noqa: BLE001
            cfg = None
        post, _err = T.pc_post(cfg)
    r = check(post, a.now, code=code_info(_d(_d(_d(post).get("ck")).get("up")).get("v")))
    print(json.dumps(r, indent=1) if a.json else render(r))
    return 0 if r.get("green") else 1


if __name__ == "__main__":
    sys.exit(main())
