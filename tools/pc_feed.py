"""The PC status feed reader (Python twin of tools/web_public/pc_feed.js parseLatest; owner 2026-11-18 "split the ntfy post").

The PC (tools/pc_report.py) posts two kinds of message to the public ntfy status topic (status_feed.json):
  core  kind "le-live"      every run (15 min): t (the bot's heartbeat), pc, pc_verdict, reporter, board cards, accounts.
                            Always complete and small; the cloud PC-silent check (tools/pc_silent_check.feed_last) reads only this.
  ext   kind "le-live-ext"  every 2nd run, or at once when its news changed: "x" = the extra blocks (brd, life, mf, board_trades,
                            glance, kalshi_rewards, later the learning loop / ZEUS Lab notes), up to EXT_PARTS parts ("part" / "of"),
                            each under 3,900 bytes. Posted just BEFORE the core, so ntfy's since=latest is still the core.
merge(core, exts) lays each ext block into the core where the core has none ("glance" -> pc.glance, "board_trades" -> board.trades,
the rest top level), so every page sees the same shape as the old single post. Per part the newest ext wins whole. An old single
post (blocks inside, no ext) comes back unchanged. An ext older than EXT_MAX_AGE_S before the core is ignored. Stdlib only.
"ext_t" = the newest ext time used; "ext_kt" = {block: its ext's time} (night-1217: the readiness block "rd" rides an ext that can be a
run older than the core, so the watch can tell an old blocker from a current one).
  pick(msgs)          -> the merged newest status of ntfy message dicts ({"message": "<json>", "time": ...}), or None
  merge(core, exts)   -> a merged copy of core
Tests: tests/test_live_publish.py (split / merge), tests/test_board.py, tests/test_bots_back.py (the JS twin).
"""
from __future__ import annotations

import copy
import json

CORE_KIND = "le-live"
EXT_KIND = "le-live-ext"
EXT_MAX_AGE_S = 2 * 3600
NESTED = {"glance": ("pc", "glance"), "board_trades": ("board", "trades")}   # ext key -> where in the core (an existing dict only)
CORE_OWN = ("v", "kind", "lite", "src", "t", "every_s", "trimmed", "pc", "pc_verdict", "reporter", "board", "accounts", "host",
            "model_state", "price", "day_pnl", "xt", "ext_t", "ext_kt")


def _d(x):
    return x if isinstance(x, dict) else {}


def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return 0.0
    return v if v == v and v not in (float("inf"), float("-inf")) else 0.0


def rt(j, m=None) -> float:
    """When the PC looked (reporter.t / ext rt), else the ntfy time, else t."""
    j = _d(j)
    return _f(_d(j.get("reporter")).get("t")) or _f(j.get("rt")) or _f(_d(m).get("time")) or _f(j.get("t"))


def merge(core, exts=()):
    if not isinstance(core, dict):
        return core
    out = copy.deepcopy(core)
    crt = rt(core)
    seen, used, kt = set(), 0.0, {}
    for e in sorted([e for e in exts or () if isinstance(e, dict) and e.get("kind") == EXT_KIND], key=rt, reverse=True):
        et = rt(e)
        if not et or (crt and et < crt - EXT_MAX_AGE_S):
            continue
        part = e.get("part") or 0
        if part in seen:
            continue
        seen.add(part)
        for k, v in _d(e.get("x")).items():
            if k in NESTED:
                hk, kk = NESTED[k]
                host = out.get(hk)
                if isinstance(host, dict) and host.get(kk) is None:
                    host[kk] = copy.deepcopy(v)
                    used = max(used, et)
                    kt[k] = int(et)
            elif k not in CORE_OWN and out.get(k) is None:
                out[k] = copy.deepcopy(v)
                used = max(used, et)
                kt[k] = int(et)
    if used:
        out["ext_t"] = int(used)
        out["ext_kt"] = kt          # night-1217: each laid-in block's own ext time (a block can come from an older part than ext_t)
    return out


def pick(msgs):
    best, bt, exts = None, -1.0, []
    for m in msgs or []:
        if not isinstance(m, dict) or m.get("event", "message") != "message":
            continue
        try:
            j = json.loads(m.get("message") or "")
        except (ValueError, TypeError):
            continue
        if not isinstance(j, dict):
            continue
        if j.get("kind") == EXT_KIND:
            if not j.get("rt") and m.get("time"):
                j["rt"] = m["time"]
            exts.append(j)
        elif j.get("kind") == CORE_KIND and _f(j.get("t")) > 0:
            r = rt(j, m)
            if r >= bt:
                best, bt = j, r
    return merge(best, exts) if best else None


# ------------------------------------------------------------------ the bot light (night-botlight 2026-12-13; JS twin renaissance/botlight.js model)
LIGHT_NX_DEF = 900          # an old post without "nx" (seconds to the PC's next scheduled post): the 15-minute task
LIGHT_GRACE_S = 300         # late = not heard for nx + 5 min
LIGHT_SILENT_S = 2400       # not heard for 40 min = treat as off


def light(lite, now) -> dict:
    """{lvl: ok|warn|late|bad|wait, text, age, nx, why} from the newest status post (pick's result), as the phone's bot light reads it.
    Old posts without nx / reporter.nc / stop still parse (nx 900, the missing checks are skipped). Pure."""
    j = _d(lite)
    t = rt(j)
    if not j or not t:
        return {"lvl": "wait", "text": "no PC post", "age": None, "nx": LIGHT_NX_DEF, "why": []}
    rp, pc = _d(j.get("reporter")), _d(j.get("pc"))
    probs = [str(p) for p in (rp.get("problems") if isinstance(rp.get("problems"), list) else [])]
    age = max(0, int(_f(now) - t))
    nx = min(int(_f(j.get("nx"))), 3600) if _f(j.get("nx")) > 0 else LIGHT_NX_DEF
    ar = _d(j.get("ar"))
    acc = [(k, bool(v[0]), bool(v[0]) and bool(v[1] if len(v) > 1 else False)) for k, v in ar.items()
           if isinstance(v, list) and v and "blitz" not in str(k).lower()]
    on = [a for a in acc if a[1]]
    armed = [a for a in on if a[2]]
    arm = f"{len(armed)}/{len(on)} armed" if acc else ""
    st = j.get("stop")
    stopped = isinstance(st, list) and len(st) == 2 and _f(st[0]) > 0
    off = []
    if stopped:
        off.append(f"stopped ({str(st[1] or '')[:60]})" if st[1] else "stopped")
    elif pc.get("running") is False or "bot_stopped" in probs:
        off.append("bot stopped")
    if rp.get("server") is False or "bot_down" in probs:
        off.append("bot server down")
    if rp.get("nt") is False or "nt_down" in probs:
        off.append("NinjaTrader closed")
    elif rp.get("nc") == 0 and rp.get("nc") is not False:
        off.append("NinjaTrader disconnected")
    if acc and not on:
        off.append("no account on")
    elif on and not armed:
        off.append(arm)
    late, silent = age > nx + LIGHT_GRACE_S, age >= LIGHT_SILENT_S
    stale = rp.get("market_open") is True and ("feed_stale" in probs or str(_d(j.get("pc_verdict")).get("code")) == "FEED")
    heard = f"heard {age // 60} min ago"
    base = {"age": age, "nx": nx, "due": int(t + nx), "arm": arm}
    if off:
        return {**base, "lvl": "bad", "text": "Bot OFF: " + ", ".join(off) + f" ({heard})", "why": off}
    if silent:
        return {**base, "lvl": "bad", "text": f"Not heard for {age // 60} min (the PC posts every {nx // 60} min)", "why": ["not heard"]}
    if late:
        return {**base, "lvl": "late", "text": f"Late: {heard}, the next post was due {(age - nx) // 60} min ago", "why": ["late"]}
    # 12-19 finder: an armed account NinjaTrader's own list (the post's "nt" rows, by PC id) does not have cannot get a trade (the site's
    # botlight.js does the same, docs/BOTLIGHT.md); no rows = no word. The 50K's "ar" key is its bot's ('lit'), its row 'mffu50k_eval'.
    nti = [str(r[1]) for r in (_d(j.get("nt")).get("a") or []) if isinstance(r, list) and len(r) > 1 and r[1]]
    lost = [a[0] for a in armed if nti and not any(i in nti for i in ({"lit": ("mffu50k_eval", "lit")}.get(a[0]) or (a[0],)))]
    warn = ([arm] if on and len(armed) < len(on) else []) + ([f"{len(lost)} not in NinjaTrader ({', '.join(lost)})"] if lost else []) \
        + (["bars stale"] if stale else [])
    try:                                     # owner 12-21: LIT paused on purpose (engine/lit_pause): a state, not a fault
        from engine.lit_pause import BANNER as _LPB, in_post as _lp_in
        lp = [_LPB] if _lp_in(j) else []
    except Exception:  # noqa: BLE001
        lp = []
    try:                                     # fix wave 12-22: the owner's entry pause (post "ep") replaces "LIT paused - ATLAS trading"
        from engine.entry_pause import from_post as _ep_head
        eh = _ep_head(j)
        if eh:
            lp = [eh]
    except Exception:  # noqa: BLE001
        eh = None
    return {**base, "lvl": "warn" if warn else "ok", "text": " | ".join(["Bot ON"] + (warn or ([arm] if arm else [])) + lp + [heard]),
            "why": warn, **({"lit_paused": True} if lp and not eh else {}), **({"paused": eh} if eh else {})}
