"""PC report: the bots' reporting to the phone without GitHub (owner 2026-11-12, "we need to get these bots running again").
Runs ON THE MAIN PC every 15 minutes (Task Scheduler task "OlympusPCReport", installed by tools/bat/BOTS_BACK.bat), stdlib only on top of
the repo's own engine code (read-only use: engine/live_publish.build, engine/go.market_open). Free: ntfy.sh, no account.

  1. read     the bot's own last heartbeat on this PC (logs/pc_hb/heartbeat.json in GitHub-free mode, else the copy the bot keeps
              in logs/heartbeat_last.json), whether the bot server answers (http://127.0.0.1:8766), NinjaTrader and the bar feed.
  2. status   the live.json the phone already reads (engine/live_publish.build: kind "le-live", pc, pc_verdict, board.lit /
              atlas / blitz, accounts), cut to a LITE copy under 4 KB, posted to the public ntfy status topic of
              tools/web_public/status_feed.json (the site reads it with tools/web_public/pc_feed.js). Split (2026-11-18): the core
              (kind "le-live": heartbeat t, verdict, cards, accounts) on the hour's cadence; the extras (brd, life, mf, pc.glance,
              kalshi_rewards, ...) in up to 2 "le-live-ext" posts just before it, when their news changed or to refresh them.
              day-fastpost 2026-11-30 ("fast posts" below): a 60-s tick (--tick, from the bot server's report keeper) posts at
              once when money changed (a position, today's $, armed, the bot stopped) and keeps the RTH core every 10 min;
              readers merge them (pc_feed.js / tools/pc_feed.py). PUBLIC: no PC name, no login,
              broker account ids cut to the last 4 digits, no folder, no email (public(), tools/site_privacy.py, docs/PRIVACY.md). Its "t" is the bot's own
              heartbeat time (never "now"), so an old report always looks old; "reporter" says what this PC saw just now.
  3. alerts   phone pushes on YOUR private ntfy topic (made here once, kept in %USERPROFILE%\\.olympus\\ntfy.json, never in the
              repo), $ first (engine/notify.py, notify_settings.json: per type on / off, quiet hours): trade opened
              "Zlarior 50K SHORT opened | risk $368 | target +$1,432", closed "Zlarior 50K closed +$605 | day +$605 | room $1,750"
              per account (Zlarior 50K, ATLAS 25K, BLITZ 25K; entry: side, micros, entry /
              stop / target, $ risk at the stop and its share of the drawdown left; exit: how it ended, +/- $ and R, drawdown
              left, today's $; a trade that opened and closed between two runs gets one push with both), FEED STALE, bot down,
              NinjaTrader closed, and "back to normal". Once per event; a problem repeats at most every 3 hours. The first run
              only records what is already there. The fill check (tools/fill_check.py, read-only: the bots' own state files):
              each NinjaTrader trade's real fill against the live loop's plan; a flag (wrong size, no stop at NinjaTrader,
              slippage over 2 ticks, bracket price off, costs above plan, an entry that never filled) is one high-priority
              push at any hour, and the trade's own push ends with "Fill check OK" or the flags.
              Olympus first (2026-11-19, docs/NOTIFICATIONS.md): when a phone turned on notifications in Olympus, each alert goes to
              it as Web Push (engine/push.app_send, the PC's own key; the core post carries that key as "wp"); the ntfy copy only
              when no phone took it, so one phone never gets the same alert twice.
  4. chart    the NQ page's live chart (owner 2026-11-18): the latest NQ 5-minute bars from this PC's NinjaTrader (LE_BarFeed's files)
              + every open trade and today's closed trades per account (by label, never an id), one small post of kind "le-bars"
              on its own public topic (the status topic + "-bars"): at most 24 a day (hourly candles in the bots' hours on runs
              without an ext post, at once after an entry / exit / stop move; bars_step, BARS_* below).
Nothing here starts, stops, arms or routes anything; no order, no live_model*.json, no engine/ file is changed. Every failure is
soft (logged, exit 0). Tests: tests/test_bots_back.py (fake http, fake files, never the real network).

  python tools/pc_report.py              one run (read, status, alerts) and the six-line card
  python tools/pc_report.py --card       only the six-line card (reads, sends nothing)
  python tools/pc_report.py --dry-run    one run that sends nothing: prints what it would send
  python tools/pc_report.py --setup      make your alert topic when there is none, print it
  python tools/pc_report.py --test       send one test push to your alert topic
  python tools/pc_report.py --tick       the 60-s fast tick: an event post when money changed, else the cadence post when due
  python tools/pc_report.py --bars       only the NQ chart post (from the last run's live.json; same pacing; for a 5-minute task)
  python tools/pc_report.py --pulse --stopping --why "..."   the stopping bot's last post (the phone's bot light turns red at once)
Local files (gitignored): data/pc_report/ (last.json, state.json, status.json, status_ext.json, live.json, bars.json, report_log.jsonl).
"""
from __future__ import annotations
try:  # no black console flashes from child processes on Windows (engine/nowindow.py)
    import os as _nw_os, sys as _nw_sys
    _nw_root = _nw_os.path.dirname(_nw_os.path.dirname(_nw_os.path.abspath(__file__)))
    if _nw_root not in _nw_sys.path:
        _nw_sys.path.append(_nw_root)
    import engine.nowindow  # noqa: F401
except Exception:
    pass

import argparse
import datetime as dt
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

WORK_DEFAULT = os.path.join(ROOT, "data", "pc_report")
STATUS_FEED = os.path.join(ROOT, "tools", "web_public", "status_feed.json")
NTFY_DEFAULT = "https://ntfy.sh"
PORT_DEFAULT = int(os.environ.get("PORT") or 8766)
KALSHI_RW_LITE = ("kind", "paper_only", "updated", "days", "reward", "fill_pnl", "net", "fills", "markets", "per100_day")   # the card's keys
MAX_STATUS_BYTES = 3800          # ntfy turns a message over 4,096 bytes into a file attachment: stay under it, with room for the
                                 # signature + public key (_signed: ~190 bytes, day-security2 2026-11-20; was 3900)
# the split (owner 2026-11-18): the core "le-live" post every run, the extras in "le-live-ext" posts (tools/pc_feed.py merges them)
EXT_KIND = "le-live-ext"
EXT_PARTS = 2                    # at most 2 ext posts a run (ntfy.sh free: a few hundred messages a day per IP)
ROT_EVERY = 3                    # night-argus (lead 2026-12-10): the blocks the 2 parts cut WHOLE (upd / sh / hd ... on Dec 9) ride a 3rd
                                 # "rotating" ext part (part 2, "rot": 1) on every ROT_EVERY-th ext post: +9 posts a weekday (day_budget)
EXT_EVERY_S = 2640               # the ext goes every 3rd 15-minute run (44 min), or at once when its news changed (ext_hash). Was every 2nd (29 min) until
                                 # 2026-11-20: 96 core + 96 ext + 24 chart posts a day left no room under ntfy's 250 for the other programs and the alerts
EXT_TAIL = ("ofw", "ofn", "ofh", "ofe")   # wave1211 of-edge (<= 90 B, nightly): after even EXT_LAST, so it never moves a block; cut -> the rotating part
                                 # night-ofhunt 2026-12-14: "ofh" (the hunt pack, <= 160 B, nightly) the same way, just before "ofe"
                                 # night-1215-ofnew: "ofn" (order-flow filters round 2, <= 160 B, nightly) the same way, before "ofh"
                                 # day-1215-flow: "ofw" (the FLOW pack: 8 taught footprint setups, <= 160 B, nightly) the same way, before "ofn"
EXT_ORDER = ("rc", "ck", "bzl", "op", "rd", "fl", "brd", "life", "mf", "k7", "pr", "board_trades", "at", "fq", "zl", "learn", "lab", "glance", "pps", "pyc", "recon", "kalshi_rewards", "kalshi_k1", "kalshi_live", "ap", "bg", "ofp", "ofl")   # "at": engine/feed_trades; "ofp": the OF pillar's PAPER bot (engine/oflive.paper_tiny, <= 300 B)
# "bzl" rides right after "ck" (research-blitzlab 2026-12-02): it is ~120 B (~400 B once graduated), and in its old place near the end the
# full 2-part ext dropped it from 8 of 12 posts on 2026-12-02 (from 08:26 ET on, all of them): the cloud never saw BLITZ's forward count
# and engine.blitz_grad decide (card_from_feed) could never find a graduation. tests.test_blitz_lane f4.
# "pr" (payout readiness, engine/payout_ready; the phone's payout card tools/web_public/nq/prcore.js + hcmodel.js rings) rides right
# after "k7" (night-argus 2026-12-10, lead): as the first of EXT_LAST it was cut from 15 of 15 ext posts on Dec 9, so the payout card
# never rendered. Its cuts (prc 1-3: numbers, then shorter lines) make room before a later block goes; what no longer fits the 2 parts
# rides the ROTATING 3rd part (ROT_EVERY below), not nowhere.
EXT_LAST = ("hd", "bf", "glog", "bx", "upd")   # hd (night-holdclose, ~120 B): hand-close $ + downtime this month (leftover room)   # pr: payout readiness (moved, above) (red-team wave-mffurules-rt 2026-12-02: no phone card reads it yet, so it takes only the room
                                  # the other blocks leave; placed before "glance" it pushed ap / ofp / kalshi_live / abl / sg out of the real 11-30 posts)
                                  # upd (w8-tgquiet 2026-12-03): the dashboard's Updates spot (engine/updates_feed.public: newest first,
                                  # <= 15 lines {t, lvl, k, txt}, an 'ok' line on top when nothing is wrong); cut to 8 / 4 / 2 / 1 lines.
                                  # red team w8-tgquiet-rt: LAST (leftover room only). Placed before bf it pushed bf / glog / bx (cards the
                                  # Brain page reads today) out of a 60-70% full ext; no site card reads upd yet (the lead adds one; then
                                  # it can move up, with tests.test_updates_feed's "adding upd cuts no block" check kept green)
                                  # bf: the Brain app feed (engine/brain_feed, day-brain-feed 2026-11-24; <= 2 KB, cut 1400/900, then out)     # red-team 2026-11-21: the Brain's long thought stream takes only the room every other block left (cut 5/3, then out)
# "zl": ZEUS learned, the nightly line (engine/zeus_learn.read_tiny, <= 220 bytes) -> the ZEUS page's "ZEUS learned" card
CORE_KEYS = ("eh", "v", "kind", "lite", "src", "t", "every_s", "host", "model_state", "price", "psym", "day_pnl", "pc_verdict", "pc", "reporter",
             "board", "accounts", "trimmed", "wp", "ar", "pulse", "p4", "ab", "df", "nt", "ods", "wb", "cv", "ex", "yd", "pw", "pb",
             "nx", "stop", "dg", "ep", "nb", "bk")   # ep (fix wave 12-22): the active entry pause {until, ka}, ~35 B, never cut; wp: the phone app's push set-up (engine/push.app_block: public keys, ~230 bytes)
# ods (night-of 2026-12-07): POSEIDON drive-stack verdict computed on the PC (engine/of_drivestack, ~140 B) in the CORE: the 2-part ext is
#   full (tr, pr, bf, upd ... are cut from every post on 12-06), and this is the only road its full-year answer has to the cloud; it is the
#   FIRST thing _fit_core drops (never a money line)
# cv (night-chronos 2026-12-10): the CHRONOS archive's coverage (tools/chronos.read_tiny, ~100 B: dates archived, last date, ok / warn /
#   missing / gap dates of the last 30, archive GB, paused) in the CORE, so the cloud sees the archive without git; _fit_core drops it FIRST
# yd (night-ydtruth 2026-12-10): yesterday's $ (tools/morning_brief.yday_tiny, ~64 B: {d, f, u, n, s}, no label / id) for the phone's
#   Trading footer, which summed the ext "at" trade lists (cut from every ext post on Dec 10; and they undercount: Dec 9 -$672 vs -$1,094
#   by the balances). In the CORE, not the ext: the ext goes every 90 min off-hours and the site polls a 70-minute window (no ext merged
#   ~20 min of every 90 in the evening / weekend), and ext part 0 was full to ~8 B on Dec 10 (+64 B there moved abl / hd out). Never in
#   _fit_core's steps (a money line): the 64 B come out of the refill's last room (ods "k" / cv first); the last-resort core keeps it
# wb (day-wsbrain 2026-12-07): the Market Brain brief (engine/wsbrain.tiny, <= 200 B: slot, session, range label + pts, risk, headline)
#   in the CORE: DISPLAY ONLY (the bot never reads it); the ext is full, so the core is its only road; _fit_core drops it before ods
# nt (day-nttruth 2026-12-01): NinjaTrader's OWN word per account (engine/nt_truth.tiny: position, unrealized / cash / today's realized $,
#   last 4 digits only, <= 360 bytes) in the CORE: the phone shows it next to the bot's record and says so when the two differ
# ab (day-atlasmiss 2026-11-27): ATLAS's account B position record + today's skip reasons (engine/account_b.status_tiny, <= ~320 bytes)
#   in the CORE, so every 15-minute post says why ATLAS's own account did not take a member's signal
# p4 (day-zerotouch2): the four pillars' states [LIT, ATLAS, BLITZ, Order Flow] in the CORE (~40 bytes: the phone always knows what runs)
# nx / stop (night-botlight 2026-12-13): seconds to the next scheduled post / [t, why] on a stopping bot's last post (the phone's bot light,
#   "bot light" section below); reporter.nc = NinjaTrader connected 1 / 0 (absent = unknown)
# ar: {glance bot id: [on, armed]} in the CORE (split(): the glance itself rides the ext, up to 44 min old); pulse: the time of a state-change post (engine/state_pulse.py)
BRD_BYTES = 1200
HB_STALE_S = 900                 # the bot beats every 5 min: older than 15 min = the bot is not reporting
BAR_STALE_S = 300                # the last 1-minute bar older than 5 min while the market is open = FEED STALE
REMIND_S = 3 * 3600
OLD_EVENT_S = 6 * 3600           # a trade older than this when first seen is recorded, not pushed (the PC was off)
SEEN_KEEP = 400
LOG_KEEP = 500
HTTP_TIMEOUT_S = 15
UA = "olympus-pc-report/1"
CARD_KEYS = ("id", "name", "plan", "method", "badge", "source", "configured", "balance", "floor", "room", "mll", "to_target",
             "target_balance", "profit", "today_pnl", "week_pnl", "status", "session", "sessions", "dll", "dll_used", "trades_today",
             "max_day", "room_frac", "paused", "off")
POS_KEYS = ("side", "qty", "entry", "stop", "target", "be", "entry_t", "unrealized_r")
TRADE_KEYS = ("acct", "src", "key", "member", "day", "entry_t", "exit_t", "side", "qty", "exit", "r", "usd", "open")   # src: paper rows stay paper
WORDS = ("amber", "anchor", "apple", "arrow", "aspen", "atlas", "autumn", "badger", "bamboo", "banjo", "basil", "beacon", "birch",
         "bison", "blaze", "breeze", "brook", "cactus", "camel", "canyon", "cedar", "cobalt", "comet", "coral", "cotton", "crane",
         "crystal", "dahlia", "delta", "desert", "dolphin", "dove", "eagle", "ember", "falcon", "fern", "fjord", "flint", "forest",
         "fox", "galaxy", "garnet", "glacier", "granite", "harbor", "hazel", "heron", "hickory", "honey", "indigo", "iris", "island",
         "ivory", "jade", "jasmine", "juniper", "kayak", "kestrel", "lagoon", "lantern", "lemon", "lily", "lotus", "lynx", "maple",
         "marble", "meadow", "mesa", "meteor", "mint", "moose", "nectar", "nova", "oak", "ocean", "olive", "onyx", "orchid", "otter",
         "panda", "pearl", "pepper", "pine", "planet", "plum", "polar", "poppy", "prairie", "quartz", "rain", "raven", "reef",
         "ridge", "river", "robin", "ruby", "saffron", "sage", "salmon", "sapphire", "sequoia", "shadow", "sierra", "silver",
         "sparrow", "spruce", "storm", "summit", "sunset", "swan", "thunder", "tiger", "topaz", "tulip", "tundra", "velvet",
         "violet", "walnut", "willow", "winter", "wolf", "zephyr")


# ------------------------------------------------------------------------------------------------ small helpers
def now_s() -> int:
    return int(time.time())


def read_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def write_json(path, obj, compact=False):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        if compact:
            json.dump(obj, fh, separators=(",", ":"), default=str, ensure_ascii=False)
        else:
            json.dump(obj, fh, indent=1, default=str, ensure_ascii=False)
    os.replace(tmp, path)


def num(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def money(x) -> str:
    v = num(x)
    if v is None:
        return "-"
    return ("-" if v < 0 else "") + "${:,.0f}".format(abs(v))


def signed_money(x) -> str:
    v = num(x)
    if v is None:
        return "-"
    return ("+" if v >= 0 else "-") + "${:,.0f}".format(abs(v))


def ago(sec) -> str:
    s = num(sec)
    if s is None:
        return "never"
    s = max(0, int(s))
    if s < 90:
        return "just now"
    if s < 5400:
        return f"{s // 60} min ago"
    if s < 172800:
        return f"{s // 3600} h ago"
    return f"{s // 86400} days ago"


def span(sec) -> str:
    """'40 s', '7 min', '3 h', '5 days' (a duration, no 'ago')."""
    s = num(sec)
    if s is None:
        return "?"
    s = max(0, int(s))
    if s < 90:
        return f"{s} s"
    if s < 5400:
        return f"{s // 60} min"
    if s < 172800:
        return f"{s // 3600} h"
    return f"{s // 86400} days"


def et_text(t) -> str:
    """'Thu 10:12 ET' (zoneinfo with the tzdata package from requirements.txt; UTC when it is missing)."""
    v = num(t)
    if v is None:
        return "-"
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.fromtimestamp(v, ZoneInfo("America/New_York")).strftime("%a %H:%M ET")
    except Exception:
        return dt.datetime.fromtimestamp(v, dt.timezone.utc).strftime("%a %H:%M UTC")


def _title_header(s) -> str:
    """day-notify2: the ntfy Title with its emoji (RFC 2047 UTF-8, ntfy decodes it); plain ASCII titles stay as they are."""
    try:
        from engine import msg_style
        return msg_style.header(str(s or "")[:120])
    except Exception:  # noqa: BLE001
        return ascii_only(s)


def ascii_only(s) -> str:
    """HTTP header values (the ntfy Title) must be plain ASCII."""
    return str(s or "").encode("ascii", "replace").decode("ascii").replace("?", "-")[:120]


def olympus_dir(env=None) -> str:
    try:
        from engine import nogithub
        return nogithub.olympus_dir(env)
    except Exception:
        env = os.environ if env is None else env
        return env.get("OLYMPUS_HOME") or os.path.join(env.get("USERPROFILE") or os.path.expanduser("~"), ".olympus")


def inside_repo(path: str) -> bool:
    try:
        a, b = os.path.realpath(path), os.path.realpath(ROOT)
        return os.path.commonpath([a, b]) == b
    except ValueError:
        return False


# ------------------------------------------------------------------------------------------------ config (outside the repo)
def make_topic(rng=None) -> str:
    """Your private alert topic: three words and four digits, easy to type on the phone ('nq-amber-falcon-river-7291').
    About 36 bits: unguessable in practice for a paper bot's alerts (anyone who knows it can read and post to it)."""
    rng = rng or secrets.SystemRandom()
    return "nq-" + "-".join(rng.choice(WORDS) for _ in range(3)) + "-" + "".join(str(rng.randrange(10)) for _ in range(4))


def status_feed(path: str | None = None) -> dict:
    """The public status channel the site reads: {"ntfy", "topic"} from tools/web_public/status_feed.json."""
    d = read_json(path or STATUS_FEED, {}) or {}
    return {"ntfy": str(d.get("ntfy") or NTFY_DEFAULT).rstrip("/"), "topic": str(d.get("topic") or "").strip()}


def load_cfg(env=None, feed_path: str | None = None) -> dict:
    """{"ntfy", "topic" (alerts, private), "status_topic" (public), "path", "on"}. Never raises."""
    d = olympus_dir(env)
    p = os.path.join(d, "ntfy.json")
    c = read_json(p, {}) or {}
    feed = status_feed(feed_path)
    return {"ntfy": str(c.get("ntfy") or feed["ntfy"] or NTFY_DEFAULT).rstrip("/"), "topic": str(c.get("topic") or "").strip(),
            "status_topic": str(c.get("status_topic") or feed["topic"] or "").strip(), "path": p,
            "on": c.get("on", True) is not False, "tested": c.get("tested"), "dir": d}


def ensure_topic(env=None, rng=None, feed_path: str | None = None) -> dict:
    cfg = load_cfg(env, feed_path)
    if cfg["topic"]:
        return cfg
    if inside_repo(cfg["dir"]):
        raise RuntimeError("the ntfy settings folder must be outside the repo")
    os.makedirs(cfg["dir"], exist_ok=True)
    cur = read_json(cfg["path"], {}) or {}
    cur.update(topic=make_topic(rng), ntfy=cur.get("ntfy") or NTFY_DEFAULT, made=now_s())
    write_json(cfg["path"], cur)
    try:
        os.chmod(cfg["path"], 0o600)
    except OSError:
        pass
    return load_cfg(env, feed_path)


def mark_tested(cfg: dict):
    cur = read_json(cfg["path"], {}) or {}
    cur["tested"] = {"topic": cfg.get("topic"), "t": now_s()}
    write_json(cfg["path"], cur)


# ------------------------------------------------------------------------------------------------ network (one place, fakeable)
def _may_post(kind: str, url=None) -> bool:
    """day-noleak 2026-11-26: only the owner's PC posts for real (a sandbox's report reached the public topic). Never raises."""
    try:
        from engine import pc_identity
        return pc_identity.may_post(kind, url=url)
    except Exception:  # noqa: BLE001
        return os.name == "nt"                       # red team 2026-11-26: fail-OPEN on Windows (the PC), closed elsewhere


def default_http(method, url, body=None, headers=None, timeout=HTTP_TIMEOUT_S):
    """-> (status, text). Never raises."""
    if os.environ.get("LE_PR_NO_NET") == "1":
        return 0, "network off (LE_PR_NO_NET=1)"
    if method != "GET" and not _may_post("pc_report post", url):
        return 0, "dry run: not the owner's PC (engine/pc_identity)"
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("User-Agent", UA)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(20000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:                                     # owner 12-15: ntfy's refusal says WHICH limit ({"code": 42901, "error": ...})
            return e.code, e.read(400).decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            return e.code, ""
    except Exception as e:
        return 0, e.__class__.__name__


# ---- STATUS SIGN ---- (tools/status_sign.py, day-security2 2026-11-20): every PUBLIC post (status core, ext, chart bars) carries the
# PC's ECDSA signature, so the site and Claude's board can tell the PC's posts from a stranger's. Trade alerts (private topic, phone
# app) are never touched. Anything wrong (no `cryptography`, no key, a write error, too big) = the body goes out exactly as before.
SIGN_MAX_BYTES = 4000            # a signed post stays a message (ntfy: 4,096); over it the post goes unsigned, as before
SIGN_STATE = {"why": None}       # the last reason a public post went unsigned (shown in the run record), None = signed


def _signed(body, core: bool = False, real: bool = True) -> str:
    """The exact text + ,"sg":"..."}; the core also carries "svk" (the public key, so it can be pinned once from the PC's own
    posts). real=False (a test's fake http): only with LE_STATUS_SIGN_KEY set, never the PC's own key. Never raises."""
    b = str(body)
    try:
        if os.environ.get("LE_STATUS_SIGN", "1") == "0":
            SIGN_STATE["why"] = "off (LE_STATUS_SIGN=0)"
            return b
        if not real and not os.environ.get("LE_STATUS_SIGN_KEY"):
            return b
        from tools import status_sign as _ss
        k = _ss.load_key()
        if not k and real and not os.environ.get("LE_STATUS_SIGN_KEY"):
            _ss.ensure_key()                         # once: <home>/.olympus/status_sign.json (0600); prints only the public key
            k = _ss.load_key()
        if not k or not (b.startswith("{") and b.endswith("}")):
            SIGN_STATE["why"] = "no key" if not k else "not a JSON object"
            return b
        t = b
        if core:
            t = b[:-1] + ',"svk":"' + _ss.vk_of(k) + '"}'
        out = _ss.sign_text(t, k)
        if len(out.encode("utf-8")) > SIGN_MAX_BYTES:
            out = _ss.sign_text(b, k)                # without svk (the ext / an earlier core carried it)
        if len(out.encode("utf-8")) > SIGN_MAX_BYTES:
            SIGN_STATE["why"] = "too big to sign"
            return b
        SIGN_STATE["why"] = None
        pins = _ss.feed_vks() if real else []
        if pins and _ss.vk_of(k) not in pins and not _ss.rotation_pending():
            # redteam 2026-11-21: a new key (new PC / Windows profile) under a pinned vk: every post is signed but the phone and
            # board.py drop them all. Still posted; the run record says why (rec["unsigned"]).
            SIGN_STATE["why"] = "this PC's key is not the pinned vk: the phone drops these posts (re-pin: python tools/status_sign.py check)"
        return out
    except Exception as e:  # noqa: BLE001
        SIGN_STATE["why"] = e.__class__.__name__
        return b


def ntfy_post(base, topic, body, title=None, priority=None, tags=None, http=None, style=None) -> tuple:
    """POST a message to an ntfy topic. -> (ok, why). style = {"key", "notify_type"} for a phone alert (day-notify-fix): the post
    becomes the ONE sentence (engine/msg_style, no Title header) like every other alert; None = the words as given (the status
    posts, machine data). LE_TG_PRETTY=0 = the old words."""
    if not topic:
        return False, "no topic"
    if isinstance(style, dict) and str(os.environ.get("LE_TG_PRETTY", "1")).strip() != "0":
        try:
            from engine import msg_style
            title, body = msg_style.ntfy_parts(*msg_style.lines({"kind": "report", "report": True, **style}, title or "", body or ""))
        except Exception:  # noqa: BLE001
            pass
    h = {"Content-Type": "text/plain; charset=utf-8"}
    if title:
        h["Title"] = _title_header(title)
    if priority:
        h["Priority"] = str(priority)
    if tags:
        h["Tags"] = ascii_only(tags)
    st, txt = (http or default_http)("POST", f"{base.rstrip('/')}/{topic}", str(body).encode("utf-8"), h)
    if 200 <= int(st or 0) < 300:
        return True, "ok"
    if st == 429:
        return False, "ntfy.sh rate limit " + ntfy_limit_words(txt)
    return False, f"ntfy answered {st or 'nothing'} {str(txt)[:60]}".strip()


def ntfy_limit_words(txt) -> str:
    """owner 12-15: which ntfy.sh limit refused a post (its JSON "code"): 42901 = too many requests a minute from this internet
    address (every page / phone on the same Wi-Fi polling ntfy counts), 42908 = the day's messages. Never raises."""
    try:
        code = int((json.loads(txt or "{}") or {}).get("code") or 0)
    except Exception:  # noqa: BLE001
        code = 0
    if code == 42901:
        return "42901 (too many requests a minute from this internet address): the post is retried"
    if code == 42908:
        return "42908 (too many messages today): next run tries again"
    return f"{code or ''} (too many messages today): next run tries again".replace("  ", " ").strip()


CORE_RETRY_WAITS = (8, 15, 25)   # owner 12-15: a refused / dropped core post is tried again ~8, 23 and 48 s later (the sign of life)


def post_retry(send, waits=CORE_RETRY_WAITS, sleep=time.sleep) -> tuple:
    """send() -> (ok, why); tried again after each wait while ntfy refuses it (429: its request bucket refills one every 5 s) or
    nothing answered (a Wi-Fi blip). -> (ok, why, tries). Never raises."""
    ok, why, n = False, "", 0
    for i in range(len(waits) + 1):
        n += 1
        try:
            ok, why = send()
        except Exception as e:  # noqa: BLE001
            ok, why = False, e.__class__.__name__
        if ok or i >= len(waits):
            break
        w = str(why or "")
        if not (w.startswith("ntfy.sh rate limit") or w.startswith("ntfy answered nothing")):
            break
        sleep(waits[i])
    return ok, why, n


def ntfy_quota(base, http=None) -> dict | None:
    """ntfy.sh's OWN count for this PC's internet address today (GET <base>/v1/account, anonymous: limits.messages, stats.messages /
    messages_remaining). Every program on the PC that posts to ntfy (the report, trade alerts, Kalshi, the data feed, learning, self-heal ...)
    is in it, which this file's own counter cannot see. A GET is not a message. None when ntfy does not say. Never raises."""
    try:
        st, txt = (http or default_http)("GET", f"{str(base or NTFY_DEFAULT).rstrip('/')}/v1/account", None, {"Accept": "application/json"}, 8)
        if int(st or 0) != 200:
            return None
        j = json.loads(txt)
        stats, lim = _d(j.get("stats")), _d(j.get("limits"))
        used, left = num(stats.get("messages")), num(stats.get("messages_remaining"))
        if used is None or left is None:
            return None
        return {"used": int(used), "remaining": int(left), "limit": int(num(lim.get("messages")) or used + left), "reset_at": num(stats.get("reset_at"))}
    except Exception:  # noqa: BLE001
        return None


def quota_holds(q: dict | None, n_posts: int) -> bool:
    """True when n_posts more (+ this run's core status post) would eat into the reserve kept for trade alerts, by ntfy's own count."""
    return bool(q) and int(q.get("remaining") or 0) - int(n_posts) - 1 < TRADE_ALERT_RESERVE


SERVER_PING_TIMEOUT_S = 8          # f1-srvflag 2026-12-02: 4 s once was too short for a busy / just-restarted bot (a false "server down")
SERVER_RETRY_SLEEP_S = 2


def _ok_json(st, txt) -> bool:
    if st != 200:
        return False
    try:
        return bool(json.loads(txt).get("ok"))
    except Exception:  # noqa: BLE001
        return False


def server_up(port=PORT_DEFAULT, http=None) -> bool:
    """The bot server answers on this PC. f1-srvflag (2026-12-02 22:00 ET a running bot was posted as "server down"): /api/health/ping
    (a sync route that also reads the heartbeat's status: slow under load), then the bare async /api/health/alive (the hang guard's
    ping: answered by the event loop itself), then the ping once more after SERVER_RETRY_SLEEP_S. Any one = up. Never raises."""
    get = http or default_http
    base = f"http://127.0.0.1:{port}"
    try:
        if _ok_json(*get("GET", base + "/api/health/ping", None, None, SERVER_PING_TIMEOUT_S)):
            return True
        if _ok_json(*get("GET", base + "/api/health/alive", None, None, 4)):
            return True
        if SERVER_RETRY_SLEEP_S:
            time.sleep(SERVER_RETRY_SLEEP_S)
        return _ok_json(*get("GET", base + "/api/health/ping", None, None, SERVER_PING_TIMEOUT_S))
    except Exception:  # noqa: BLE001
        return False


HB_VOUCH_S = 180                  # at most this old (and at most 2 beats + 30 s) a heartbeat vouches the server process is alive


def server_hb(hb, hb_age, src) -> bool:
    """The bot's OWN fresh heartbeat (logs/pc_hb, written by the server process itself) says it runs: running true, at most
    min(HB_VOUCH_S, 2 beats + 30 s) old (a crashed server stops beating: after that it is down again). The 'heartbeat truth' that
    wins over a failed port probe (f1-srvflag)."""
    if not isinstance(hb, dict) or src != "pc_hb" or hb_age is None or not hb.get("running"):
        return False
    return 0 <= hb_age <= min(HB_VOUCH_S, 2 * int(num(hb.get("every_s")) or 60) + 30)


PROBE_VOUCH_MAX_S = 300           # red team D1: the heartbeat vouches for at most this long a run of failed probes (> hang_guard's
PROBE_FILE = "probe.json"         # 150 s): a hung event loop keeps the heartbeat THREAD beating running=True, so past it = down again


def probe_window(snap: dict, work: str) -> dict:
    """Keeps when the port probe started failing (work/probe.json "fail_since") and withdraws the heartbeat's vouch once the
    failures last longer than PROBE_VOUCH_MAX_S. A probe that answers clears it. Changes snap in place; never raises."""
    try:
        p = os.path.join(work, PROBE_FILE)
        t = int(snap.get("t") or time.time())
        if snap.get("server"):
            if os.path.exists(p):
                write_json(p, {"fail_since": None, "ok_t": t})
            return snap
        rec = read_json(p, {}) or {}
        since = int(num(rec.get("fail_since")) or 0) or t
        if since > t:
            since = t
        if not num(rec.get("fail_since")):
            write_json(p, {"fail_since": since})
        snap["probe_fail_s"] = t - since
        if snap.get("server_hb") and t - since > PROBE_VOUCH_MAX_S:
            snap["server_hb"] = False
    except Exception:  # noqa: BLE001
        pass
    return snap


# ------------------------------------------------------------------------------------------------ what the PC sees
def read_heartbeat(root: str = ROOT) -> tuple:
    """(payload or None, last push {"at", "ok"} or None, source "pc_hb" | "last" | None): the newest of the two copies."""
    cands = []
    local = read_json(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), None)
    if isinstance(local, dict) and num(local.get("t")):
        cands.append((num(local["t"]), local, "pc_hb"))
    last = read_json(os.path.join(root, "logs", "heartbeat_last.json"), {}) or {}
    pl = last.get("payload") if isinstance(last, dict) else None
    if isinstance(pl, dict) and num(pl.get("t")):
        cands.append((num(pl["t"]), pl, "last"))
    push = last.get("push") if isinstance(last, dict) and isinstance(last.get("push"), dict) else None
    if not cands:
        return None, push, None
    _t, pl, src = max(cands, key=lambda x: x[0])
    return pl, push, src


LOCAL_LIVE_TIMEOUT_S = 4
LOCAL_LIVE_MAX = 256 * 1024


def local_live(port=PORT_DEFAULT, http=None) -> dict | None:
    """The bot server's own live.json (GET 127.0.0.1:<port>/api/site/live.json: engine/live_publish.build of the running bot), or None
    (not 200, not JSON, not kind "le-live", no t). 4 s timeout. Never raises."""
    url = f"http://127.0.0.1:{port}/api/site/live.json"
    try:
        if http is not None:
            st, txt = http("GET", url, None, None, LOCAL_LIVE_TIMEOUT_S)
        else:
            req = urllib.request.Request(url, method="GET")
            req.add_header("User-Agent", UA)
            with urllib.request.urlopen(req, timeout=LOCAL_LIVE_TIMEOUT_S) as r:
                st, txt = r.status, r.read(LOCAL_LIVE_MAX).decode("utf-8", "replace")
        if int(st or 0) != 200:
            return None
        j = json.loads(txt)
        return j if isinstance(j, dict) and j.get("kind") == "le-live" and num(j.get("t")) else None
    except Exception:  # noqa: BLE001
        return None


def nt_running(env=None):
    """True / False on Windows (tasklist), None elsewhere. LE_PR_T_NT=1|0 for tests."""
    env = os.environ if env is None else env
    if env.get("LE_PR_T_NT") in ("0", "1"):
        return env["LE_PR_T_NT"] == "1"
    if os.name != "nt":
        return None
    try:
        import subprocess
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq NinjaTrader.exe", "/NH"], capture_output=True, text=True, timeout=20)
        return "NinjaTrader.exe" in (r.stdout or "")
    except Exception:
        return None


def market_open(now=None, env=None) -> bool:
    env = os.environ if env is None else env
    if env.get("LE_PR_T_MARKET") in ("0", "1"):
        return env["LE_PR_T_MARKET"] == "1"
    try:
        from engine import go
        from zoneinfo import ZoneInfo
        t = dt.datetime.fromtimestamp(now or time.time(), ZoneInfo("America/New_York"))
        return bool(go.market_open(t))
    except Exception:
        return True


def entry_hours(now=None) -> bool:
    """Weekday 01:50-15:30 ET: the bots' entry hours (a stopped bot then matters). Never on a CME holiday closure or after an
    early halt (redteam 2026-11-20: a bot stopped on Christmas or Thanksgiving afternoon was a "Bot stopped" alarm)."""
    try:
        from zoneinfo import ZoneInfo
        t = dt.datetime.fromtimestamp(now or time.time(), ZoneInfo("America/New_York"))
        if not (t.weekday() < 5 and 110 <= t.hour * 60 + t.minute <= 930):
            return False
        try:
            from engine.cme_calendar import halted
            return not halted(t.timestamp())
        except Exception:
            return True
    except Exception:
        return False


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def mode_of(hb: dict | None) -> str | None:
    """'paper' | 'Sim' | 'LIVE' from the heartbeat (the bot's own account block). None without a heartbeat."""
    if not isinstance(hb, dict):
        return None
    acct = _d(_d(hb.get("health")).get("account"))
    if (hb.get("adapter") or acct.get("adapter")) in (None, "paper"):
        return "paper"
    return "LIVE" if acct.get("is_live") else "Sim"


OP_MAX_AGE_S = 3 * 86400        # day-atlasmiss: an order problem older than this is not news any more
OP_SKIP = ("ninjatrader_state_simcheck.json",)
OP_LANES = {"": "lit", "acctb": "atlas"}
# e6-hideblitz: BLITZ is hidden on the public feed: its own lane, account C (engine/account_c tag "acctc_") and BLITZ on each Rapid
# (engine/rapid_blitz tags "acctrb", "acctrb2", "acctrb3")
OP_HIDDEN = re.compile(r"blitz|^acctc(?:_|$)|^acctrb\d*(?:_|$)", re.I)


def order_problems(root: str = ROOT, now=None) -> dict | None:
    """day-atlasmiss (2026-12-02: ATLAS funded's entry / stop problem was invisible from the cloud): the last order problem of each
    NinjaTrader lane (engine/ninjatrader._note_problem, saved in data/ninjatrader_state*.json as "order_problem": an entry rejected /
    cancelled / never filled, a bracket leg lost, a stop moved by hand) -> {lane: [t, reason]}, newest 5, last 3 days, no account
    ids (the adapter masks the account name and long digit runs; lane names are file tags with digit runs masked). None = none."""
    try:
        import glob as _glob
        now = int(now or time.time())
        rows = []
        for p in _glob.glob(os.path.join(root, "data", "ninjatrader_state*.json")):
            name = os.path.basename(p)
            tag = name[len("ninjatrader_state"):-len(".json")].strip("_")
            if name in OP_SKIP or name.startswith("_") or "blitz" in name.lower() or OP_HIDDEN.search(tag):   # BLITZ stays hidden
                continue
            op = _d(read_json(p, {})).get("order_problem")
            if not isinstance(op, dict) or not op.get("text"):
                continue
            t = int(num(op.get("t")) or 0)
            if not t or now - t > OP_MAX_AGE_S:
                continue
            lane = OP_LANES.get(tag) or re.sub(r"\d{3,}", "#", tag)[:16]
            rows.append((t, lane, re.sub(r"\d{6,}", "#", str(op["text"]))[:100]))
        rows.sort(reverse=True)
        return {lane: [t, txt] for t, lane, txt in rows[:5]} or None
    except Exception:  # noqa: BLE001
        return None


def hold_block(root: str = ROOT, now=None, op=None) -> dict | None:
    """night-holdclose (2026-12-07): the NQ home's "Hold or close?" + "Missed $" cards' numbers, ~120 bytes, no ids:
      hc  [settled $, still-open $, n] of this ET month's hand closes (data/handclose.json totals.month, tools/handclose_cost.py;
          + = the hand closes cost money vs the bot's own stop / target)
      dn  engine/uptime.month_down of the PC's own uptime store (logs/uptime_pc.json): {m, win_h, off_h, bot_h, feed_h} + ref = the
          order problems this month among the last ones per lane ("op")
    None when neither is there. Never raises."""
    try:
        now = int(now or time.time())
        out = {}
        mo = _d(_d(read_json(os.path.join(root, "data", "handclose.json"), {})).get("totals")).get("month")
        if isinstance(mo, dict) and mo.get("cost") is not None:
            out["hc"] = [round(num(mo.get("cost")) or 0.0), round(num(mo.get("open_cost")) or 0.0), int(num(mo.get("n")) or 0)]
        from engine import uptime as _up
        dn = _up.month_down(read_json(os.path.join(root, "logs", "uptime_pc.json"), None), now)
        if dn:
            m0 = _up._et(now).replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp()
            dn["ref"] = sum(1 for v in _d(op).values() if isinstance(v, list) and v and (num(v[0]) or 0) >= m0)
            out["dn"] = dn
        return out or None
    except Exception:  # noqa: BLE001
        return None


def gather(now=None, root: str = ROOT, env=None, http=None, port=PORT_DEFAULT, feed_problem=None, argus_write: bool = False) -> dict:
    """One look at the PC. Never raises. feed_problem() -> None (fresh) or why (tests pass a fake; default
    engine/go.feed_problem reads LE_BarFeed's files). argus_write: a real (not dry) run saves ARGUS's record + incidents
    (engine/argus.evaluate); --card / --dry-run only read it."""
    now = int(now or time.time())
    hb, push, src = read_heartbeat(root)
    hb_t = int(num(_d(hb).get("t")) or 0) or None
    snap = {"t": now, "hb": hb, "hb_t": hb_t, "hb_age": (now - hb_t) if hb_t else None, "hb_src": src, "hb_push": push,
            "server": server_up(port, http), "nt": nt_running(env), "market_open": market_open(now, env),
            "entry_hours": entry_hours(now), "mode": mode_of(hb)}
    feed = _d(_d(_d(hb).get("health")).get("feed"))
    bar_age = num(feed.get("age_1m_s"))
    snap["server_hb"] = (not snap["server"]) and server_hb(hb, snap["hb_age"], src)   # probe failed, the bot's own beat says it runs
    if not snap["server"]:                 # day-deadman 2026-12-08: the cloud was blind for a whole day; a tiny masked "why" rides the core
        try:                               # (reporter.why, <= 200 chars: last log error, exit codes, hang frame, supervisor, dead-man)
            from engine import deadman as _dm
            snap["why"] = _dm.why_down(root, now, sup=_dm.sup_state(root)[0])
        except Exception:  # noqa: BLE001
            snap["why"] = None
    snap["bar_age"] = (bar_age + snap["hb_age"]) if (bar_age is not None and snap["hb_age"] is not None) else None
    snap["feed_flag"] = bool(feed.get("stale")) or bool(feed.get("entries_blocked") and "stale" in str(feed.get("block") or "").lower())
    fresh_hb = snap["hb_age"] is not None and snap["hb_age"] <= HB_STALE_S
    snap["local_feed"] = None
    if not fresh_hb:                       # no fresh word from the bot: look at LE_BarFeed's own files
        try:
            if feed_problem is None:
                from engine import go
                feed_problem = go.feed_problem
            snap["local_feed"] = feed_problem() or "fresh"
        except Exception as e:
            snap["local_feed"] = f"not readable ({e.__class__.__name__})"
    snap["live"] = None
    if hb:
        try:
            from engine import live_publish
            snap["live"] = live_publish.build(hb, now=hb_t or now, hb_last=push, every_s=num(hb.get("every_s")) or 300)
        except Exception as e:
            snap["live_error"] = f"{e.__class__.__name__}: {str(e)[:120]}"
    if snap["server"]:
        try:                                # audit D3 (2026-11-22): the running bot's own live.json (rebuilt every ~15 s) when it is newer
            lv = local_live(port, http)     # than the 5-minute heartbeat file; hb_t / hb_age stay the heartbeat's (the PC-silent rules)
            if lv and (num(lv.get("t")) or 0) > (hb_t or 0):
                snap["live"], snap["live_t"] = lv, int(num(lv["t"]))
        except Exception:  # noqa: BLE001
            pass
    snap["nt_folder"] = _nt_folder(root, env)     # day-nttruth: NinjaTrader's own files for the "nt" block (None = the real folder, "" = none)
    snap["tpa_path"] = os.path.join(root, "data", "tp_alerts.jsonl")   # day-tpalert: the "your call" alerts log (week block)
    snap["op"] = order_problems(root, now)   # day-atlasmiss: the last order problem per NinjaTrader lane (ext block "op")
    snap["hd"] = hold_block(root, now, snap.get("op"))   # night-holdclose: hand-close $ + downtime this month (ext block "hd", ~120 B)
    snap["alerts_pc"] = _telegram_on(root)
    snap["alert_bus"] = _bus_active()       # Telegram / Discord through engine/alert_bus (ALERTS_SETUP.bat): a route of its own
    try:                                    # self-heal (engine/self_heal.py, night-selfheal): fixed / needs you + what grows on disk, <= 300 bytes
        from engine import self_heal as _sh
        snap["sh"] = _sh.read_tiny(root, now)
    except Exception:
        snap["sh"] = None
    try:                                    # real fills vs the live loop's plan (tools/fill_check.py, read-only: the bots' own files)
        from tools import fill_check
        snap["fills"] = fill_check.reviews(root, now)
    except Exception as e:
        snap["fills"] = []
        snap["fills_error"] = f"{e.__class__.__name__}: {str(e)[:120]}"
    try:                                    # live vs the backtest twin (tools/trade_watch.py, read-only: fill_audit's report.json)
        from tools import trade_watch
        snap["watch"] = trade_watch.flags(root, now)
    except Exception as e:
        snap["watch"] = []
        snap["watch_error"] = f"{e.__class__.__name__}: {str(e)[:120]}"
    try:                                    # night-risk: ZEUS circuit breaker (live vs twin ADVICE) + the runaway-order throttle trips
        from engine import circuit_breaker, msg_throttle
        snap["risk"] = circuit_breaker.flags(root, now) + msg_throttle.flags(root, now)
    except Exception as e:
        snap["risk"] = []
        snap["risk_error"] = f"{e.__class__.__name__}: {str(e)[:120]}"
    try:                                    # today's NQ 5m bars for the Brain feed's market phase (engine/brain_feed.market; the chart's own files)
        f = bar_files(root)
        m5 = read_bar_tail(f["m5"], 300) if f["m5"] else []
        m1 = read_bar_tail(f["m1"], 30) if f["m1"] else []
        snap["bf_bars"], snap["bf_root"] = chart_bars(m5, m1, int(now))[0][-300:], root
        if f.get("src") == "nt" and snap.get("nt_folder") != "":   # night-argus: the last completed 1m / 5m bar NinjaTrader wrote
            snap["ag_bars"] = {"m1": m1[-1][0] if m1 else None, "m5": m5[-1][0] if m5 else None, "px": m1[-1][4] if m1 else None,
                               "src": "nt"}
        # day-ascend-chart (docs/NQ_PRICE_TRUTH.md): the contract the status post's "price" is on = the LE_BarFeed / LE_Feed chart LIT
        # reads (the same files): "psym" in the core post, so the phone never compares a Dec price with a Mar chart across the roll
        sym = f.get("sym") if f.get("src") == "nt" else None
        snap["psym"] = str(sym).strip()[:24] if sym and str(sym).strip() else None
    except Exception:  # noqa: BLE001
        snap["bf_bars"], snap["bf_root"] = None, root
    # the order-flow study's one result line (engine/tickrec autopilot writes data/orderflow_note.json; plain JSON, no import)
    snap["research"] = [x for x in [read_json(os.path.join(root, "data", "orderflow_note.json"), None),
                                    read_json(os.path.join(root, "data", "orderflow_battery_note.json"), None)]   # day-ofmax: the battery's look line
                        if isinstance(x, dict) and x.get("key")]
    snap["ods"] = read_json(os.path.join(root, "logs", "orderflow", "drivestack_tiny.json"), None)   # night-of 2026-12-07: POSEIDON drive-stack
    # full-year verdict computed ON the PC (engine/of_drivestack.pc_nightly, ~140 B): reaches the cloud even while the tick year cannot
    snap["ofc"] = read_json(os.path.join(root, "logs", "orderflow", "ofcands_tiny.json"), None)   # day-ofstrat: the order-flow
    # strategy test on the PC's tick year (engine/of_cands: of2 candidates + TRIDENT, <= 200 B): rides the core inside "ods" as "c"
    snap["ofk"] = read_json(os.path.join(root, "logs", "orderflow", "ofcont_tiny.json"), None)   # day-ofcont: the order-flow
    # CONTINUATION pack on the PC's tick year (engine/of_cont_night, <= 160 B): rides the core inside "ods" as "k"
    snap["ofe"] = read_json(os.path.join(root, "logs", "orderflow", "ofedge_tiny.json"), None)   # wave1211 of-edge: order flow at every
    # LIT / ATLAS backtest entry + 6 HC / DF variants on the PC's tick year (engine/of_edge_night, <= 90 B): ext block "ofe" (leftover room)
    snap["ofh"] = read_json(os.path.join(root, "logs", "orderflow", "ofhunt_tiny.json"), None)   # night-ofhunt: 6 practitioner order-flow
    # rules + price twins on the PC's tick year (engine/of_hunt_night, <= 160 B; "dp" = days with a DOM file): ext block "ofh" (leftover room)
    snap["ofn"] = read_json(os.path.join(root, "logs", "orderflow", "ofnew_tiny.json"), None)   # night-1215-ofnew: 4 order-flow
    # SKIP rules on the frozen LIT / ATLAS ledger on the PC's tick year (engine/of_new_night, <= 160 B): ext block "ofn" (leftover room)
    snap["ofw"] = read_json(os.path.join(root, "logs", "orderflow", "offlow_tiny.json"), None)   # day-1215-flow: 8 taught order-flow
    # setups (scale-out) + price twins on the PC's tick year (engine/of_flow_night, <= 160 B): ext block "ofw" (leftover room)
    snap["cv"] = read_json(os.path.join(root, "data", "chronos_tiny.json"), None)   # night-chronos: the archive's coverage line (plain JSON, no import)
    snap["ex"] = read_json(os.path.join(root, "data", "export_all_tiny.json"), None)   # day-1221-exportall: EXPORT_ALL progress (~80 B)
    snap["wb"] = read_json(os.path.join(root, "data", "wsbrain_tiny.json"), None)   # day-wsbrain: the Market Brain brief (engine/wsbrain.tiny; plain JSON, no import)
    snap["tr"] = read_json(os.path.join(root, "data", "tickrec_tiny.json"), None)   # day-pillars 2026-11-24: the order-flow tick count (engine/tickrec.write_tiny; plain JSON, no import)
    try:                                    # the Kalshi rewards PAPER card (tools/kalshi_rewards_paper.py public summary, < 1 KB)
        from engine import live_publish as _lpk
        snap["kalshi_rewards"] = _lpk.kalshi_rewards_card(now, os.path.join(root, "data", "kalshi_rewards", "summary.json"))
    except Exception:
        snap["kalshi_rewards"] = None
    try:                                    # the Kalshi K1 rules PAPER card (tools/kalshi_paper.py public summary, <= 200 bytes)
        from tools import kalshi_paper as _kp
        snap["kalshi_k1"] = _kp.read_card(os.path.join(root, "data", "kalshi_k1", "summary.json"), now)
    except Exception:
        snap["kalshi_k1"] = None
    try:                                    # the Kalshi K8 live/paper card (engine/kalshi_live.read_card, <= 200 bytes; None / off = not sent)
        from engine import kalshi_live as _kl
        snap["kalshi_live"] = _kl.read_card(now)
    except Exception:
        snap["kalshi_live"] = None
    try:                                    # ZEUS edge light (tools/edge_pc.py: the PC's daily edge_health --pc result, <= 120 bytes)
        from tools import edge_pc as _ep
        snap["eh"] = _ep.read_tiny(os.path.join(root, "data", "edge", "tiny.json"), now=now)
    except Exception:
        snap["eh"] = None
    try:                                    # big-ofpipe: the Order Flow pillar's PAPER bot today (engine/oflive.paper_tiny, <= 300 bytes)
        from engine import oflive as _ofl
        snap["ofp"] = _ofl.paper_tiny(root, now=now)
    except Exception:
        snap["ofp"] = None
    try:                                    # day-ofready2: the order-flow LANE on the practice (Sim) account (engine/oflive.lane_tiny, <= 400 B)
        from engine import oflive as _ofl2
        snap["ofl"] = _ofl2.lane_tiny(root, now=now)
    except Exception:
        snap["ofl"] = None
    try:                                    # day-blitz-sim: BLITZ's Sim practice lane + its graduation tracker (engine/blitz_lane.lane_tiny, ~300 B)
        from engine import blitz_lane as _bzl
        snap["bzl"] = _bzl.lane_tiny(root, now=now)
    except Exception:
        snap["bzl"] = None
    try:                                    # h2-payoutcard: ATLAS funded payout plan from NinjaTrader's cash (engine/payout_card.read_tiny, <= 260 B)
        from engine import payout_card as _pyc
        snap["pyc"] = _pyc.read_tiny(root, now=now)
    except Exception:
        snap["pyc"] = None
    try:                                    # h2-passprotocol: the Builder evals vs their targets + the pass guard (engine/pass_protocol, <= 200 B)
        from engine import pass_protocol as _pps
        snap["pps"] = _pps.read_tiny(root, now=now)
    except Exception:
        snap["pps"] = None
    try:                                    # h2-reconcile: the nightly NinjaTrader-vs-bot check (engine/nt_recon.read_tiny, <= ~300 B)
        from engine import nt_recon as _rec
        snap["recon"] = _rec.read_tiny(root, now=now)
    except Exception:
        snap["recon"] = None
    try:                                    # night-ydtruth: yesterday's $ = the morning brief's total (NinjaTrader's balance change per
        from tools import morning_brief as _mb   # account, engine/nt_recon.day_rows), core block "yd" (~64 B, every post): the phone's
        snap["yd"] = _mb.yday_tiny(snap, now, root=root)   # Trading footer (read only, ~15 ms with a full board log)
    except Exception:  # noqa: BLE001
        snap["yd"] = None
    try:                                    # 12-11: why the PC went quiet: its last power events (engine/ops_checks.power_tiny,
        from engine import ops_checks as _opc  # <= 4 x [t, code], ~80 B, core "pw"; wevtutil at most every 10 min; Windows only)
        snap["pw"] = _opc.power_tiny(now, path=os.path.join(root, "logs", "power_events.json"))
    except Exception:  # noqa: BLE001
        snap["pw"] = None
    try:                                    # 12-11 evening: charger in or on battery + battery % (core "pb" = [ac, pct], ~12 B):
        from engine import ops_checks as _opc  # the never-sleep settings are "plugged in" only, so this says if the quiet nights are
        snap["pb"] = _opc.power_source()       # the battery (GetSystemPowerStatus, read only, instant; None off Windows)
    except Exception:  # noqa: BLE001
        snap["pb"] = None
    try:                                    # night-pcsilence: the net watch's outage line + the server keeper's last tick ("dg")
        from engine import net_watch as _nw
        snap["nw"] = _nw.tiny(root, now=now)
    except Exception:  # noqa: BLE001
        snap["nw"] = None
    snap["kp"] = read_json(os.path.join(root, "data", "pc_report", "keeper.json"), {}) or {}
    snap["hg"] = hang_tiny(os.path.join(root, "data", "pc_report"), now=now)    # owner 12-15: the last hung run, where it hung
    try:                                    # the report guard's last fix within 24 h (engine/report_guard.py, the 5-min task)
        from engine import report_guard as _rg
        snap["gd"] = _rg.tiny(root, now=now)
    except Exception:  # noqa: BLE001
        snap["gd"] = None
    try:                                    # night-1215: ARGUS v2's last look (engine/argus/watchdog.tiny) for "dg" -> "a2"
        from engine.argus import watchdog as _a2
        snap["a2"] = _a2.tiny(read_json(os.path.join(root, "logs", "argus", "v2_state.json"), {}) or {})
    except Exception:  # noqa: BLE001
        snap["a2"] = None
    try:                                    # night-1227: the Noise band practice's tiny line (fake money, numbers only)
        from engine import noise_lane as _nbl
        snap["nb"] = _nbl.tiny(root)
    except Exception:  # noqa: BLE001
        snap["nb"] = None
    try:                                    # night-1229: the Book B practice's tiny line (fake money, numbers only)
        from engine import book_lane as _bkl
        snap["bk"] = _bkl.tiny(root, now)
    except Exception:  # noqa: BLE001
        snap["bk"] = None
    try:                                    # day-of-ready: POSEIDON's Sim lane + graduation progress (engine/of_grad.tiny, stdlib, <= ~160 B):
        from engine import of_grad as _ofg     # rides ck (never cut), because "ofl" is the last ext block and gets cut
        snap["og"] = _ofg.tiny(root, now=now)
    except Exception:
        snap["og"] = None
    try:                                    # ZEUS learned (engine/zeus_learn.py: the nightly line, <= 220 bytes, the ZEUS page card)
        from engine import zeus_learn as _zl
        snap["zl"] = _zl.read_tiny(os.path.join(root, "logs", "learn", "tiny.json"), now=now)
    except Exception:
        snap["zl"] = None
    try:                                    # the website money pipeline (agency/pipeline.py: counts + $ only, no names/phones/ids), refreshed each report
        from agency import pipeline as _ap
        if os.path.normcase(os.path.realpath(root)) == os.path.normcase(os.path.realpath(ROOT)):   # night-hermetic: a test's fake root
            try:                                                                                  # never rewrites the real card
                _ap.write_card(_ap.build_card())
            except Exception:
                pass
        snap["ap"] = _ap.read_card()
    except Exception:
        snap["ap"] = None
    try:                                    # the Fleet line (engine/fleet_mgr: labels + counts + the next money move, <= 200 bytes, no ids)
        from engine import fleet_mgr as _fm
        snap["fl"] = _fm.read_tiny()
    except Exception:
        snap["fl"] = None
    snap["bg"] = None                       # big-shadow: the buy gate + shadow eval (engine/buy_gate, display only; OFF unless
    if os.path.normcase(os.path.realpath(root)) == os.path.normcase(os.path.realpath(ROOT)):   # data/buy_gate.json shows it)
        try:
            from engine import buy_gate as _bg
            if _bg.SE.shown():
                snap["bg"] = _bg.tiny(_bg.refresh(now=now))
        except Exception:  # noqa: BLE001
            snap["bg"] = None
    snap["ck_local"] = None                 # day-zerotouch2: the phone's PC checklist, this PC's own part (engine/pc_checklist.local)
    if os.path.normcase(os.path.realpath(root)) == os.path.normcase(os.path.realpath(ROOT)):   # a test's fake root never reads the real PC
        try:
            from engine import pc_checklist as _pcc
            snap["ck_local"] = _pcc.local(root, now)
        except Exception:  # noqa: BLE001
            snap["ck_local"] = None
    try:                                    # READY / NOT READY (engine/readiness, day-ready 2026-11-22): the last verdict, <= 200 bytes, plain words, no ids
        from engine import readiness as _rd
        snap["rd"] = _rd.rd(_rd.read_last(os.path.join(root, "data", "ready_last.json"), now=now))
    except Exception:
        snap["rd"] = None
    try:                                    # night-argus: ONE health state from separate signals (engine/argus.py; observe + report only):
        from engine import argus as _ag     # reporter.ag in the core post (~150 bytes), every state change in logs/argus/incidents.jsonl
        snap["ag"] = _ag.evaluate(root, snap, now, env=env, write=argus_write)
    except Exception:  # noqa: BLE001
        snap["ag"] = None
    snap["k7_last"] = None                  # fix wave 12-22: the 7-day clocks this reporter last posted (keepalive_risk's fallback
    try:                                    # when the bot's heartbeat is gone): data/pc_report/status_ext.json "k7"
        for e in read_json(os.path.join(root, "data", "pc_report", "status_ext.json"), []) or []:
            a = _d(_d(_d(e).get("x")).get("k7")).get("a") if isinstance(e, dict) else None
            if isinstance(a, list) and a:
                snap["k7_last"] = a
    except Exception:  # noqa: BLE001
        snap["k7_last"] = None
    try:                                    # fix wave 12-22: the owner's ACTIVE entry pause ({"until": "YYYY-MM-DD", "ka": keep-alive on}),
        from engine import entry_pause as _ep   # the bot's own file (data/entry_pause.json under root); None = no pause
        snap["ep"] = _ep.post_block(now, os.path.join(root, "data", _ep.NAME))
    except Exception:  # noqa: BLE001
        snap["ep"] = None
    return snap


def _bus_active() -> bool:
    try:
        from engine import alert_bus as _ab
        return bool(_ab.active())
    except Exception:  # noqa: BLE001
        return False


def _telegram_on(root) -> bool:
    c = read_json(os.path.join(root, "data", "alerts.json"), {}) or {}
    return bool((c.get("telegram_token") and c.get("telegram_chat")) or c.get("discord_webhook"))


# ------------------------------------------------------------------------------------------------ the lite status (site shape)
def _card(c) -> dict | None:
    if not isinstance(c, dict) or c.get("error"):
        return None
    out = {k: c.get(k) for k in CARD_KEYS if c.get(k) is not None}
    w = c.get("window")
    if isinstance(w, dict):
        out["window"] = {"open": bool(w.get("open")), "text": str(w.get("text") or "")[:60]}
    p = c.get("position")
    if isinstance(p, dict):
        out["position"] = {k: p.get(k) for k in POS_KEYS if p.get(k) is not None}
    if isinstance(c.get("waiting"), str):
        out["waiting"] = c["waiting"][:80]
    return out


def _size(o) -> int:
    return len(json.dumps(o, separators=(",", ":"), default=str, ensure_ascii=False).encode("utf-8"))


def conditions(snap: dict) -> dict:
    """{code: plain sentence} of what is wrong right now (only what matters at this hour)."""
    out = {}
    mo, hb_age = snap.get("market_open"), snap.get("hb_age")
    # a real eval is never resumed by tools/bat/BOTS_BACK.bat (paper / Sim only): tools/bat/GO_LIVE_EVAL.bat brings it back and you type the phrase
    back = ("Double-click tools/bat/GO_LIVE_EVAL.bat on the PC (it brings the bot back; you type the phrase)." if snap.get("mode") == "LIVE"
            else "Double-click tools/bat/BOTS_BACK.bat on the PC.")
    if mo and not snap.get("server") and not snap.get("server_hb"):
        out["bot_down"] = "The bot server on the PC is not answering. " + back
    elif mo and (hb_age is None or hb_age > HB_STALE_S):
        out["bot_down"] = ("The bot has not reported for " + (span(hb_age) if hb_age is not None else "a long time") + ". " + back)
    elif snap.get("entry_hours") and snap.get("hb") is not None and not _d(snap["hb"]).get("running"):
        out["bot_stopped"] = "The bot server runs but the bot is stopped in entry hours. " + back
    if mo and snap.get("nt") is False:
        out["nt_down"] = "NinjaTrader is not running on the PC: open it and log in."
    elif mo and "bot_down" not in out and (snap.get("feed_flag") or (snap.get("bar_age") is not None and snap["bar_age"] > BAR_STALE_S)):
        out["feed_stale"] = ("FEED STALE: no fresh NinjaTrader bars" + (f" (last 1-minute bar {span(snap['bar_age'])} old)"
                             if snap.get("bar_age") is not None else "") + ", no new entries. Re-add LE_BarFeed on the MNQ 5-minute chart.")
    return out


def verdict_now(snap: dict, base: dict | None) -> dict | None:
    """The heartbeat's verdict, cut; DOWN / FEED when the reporter sees worse right now (its own t)."""
    v = {k: (base or {}).get(k) for k in ("code", "label", "level", "reason", "in_session", "hb_age_s", "t")} if isinstance(base, dict) else None
    if v and isinstance(v.get("reason"), str):
        v["reason"] = v["reason"][:140]
    cond = conditions(snap)
    if "bot_down" in cond:
        return {"code": "DOWN", "label": "BOT DOWN", "level": "bad", "reason": cond["bot_down"][:140], "t": snap["t"]}
    if "nt_down" in cond or "feed_stale" in cond:
        return {"code": "FEED", "label": "FEED STALE", "level": "bad", "reason": (cond.get("nt_down") or cond["feed_stale"])[:140], "t": snap["t"]}
    return v


def _ep_block(v) -> dict | None:
    """The post's "ep" block from the snapshot's pause: {"until": "YYYY-MM-DD", "ka": bool} or None (anything else). Pure."""
    if not isinstance(v, dict) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v.get("until") or "")):
        return None
    return {"until": str(v["until"]), "ka": v.get("ka") is True}


def full(snap: dict) -> dict:
    """Everything the site may read from the PC, uncut and before the privacy pass: the core (kind "le-live", lite True, t = the
    bot's own heartbeat time or None, pc, pc_verdict, board.lit / atlas / blitz cards + lines + the last trades, accounts without
    trade lists, reporter = what this PC saw at reporter.t) and the extra blocks that ride in the ext post (EXT_TOP + pc.glance):
    brd (engine/board_events.status_block), life (engine/lifecycle hb block, cut), mf (engine/mffu_view.compact), kalshi_rewards."""
    L = snap.get("live") if isinstance(snap.get("live"), dict) else {}
    pc = _d(L.get("pc"))
    bd = _d(L.get("board"))
    hb = _d(snap.get("hb"))
    out = {"v": 1, "kind": "le-live", "lite": True, "src": "pc_report", "t": snap.get("live_t") or snap.get("hb_t"), "every_s": L.get("every_s") or hb.get("every_s"),
           "host": L.get("host") or hb.get("host"), "model_state": L.get("model_state"), "price": L.get("price"), "day_pnl": L.get("day_pnl"),
           **({"psym": snap["psym"]} if snap.get("psym") else {}),
           "pc_verdict": verdict_now(snap, L.get("pc_verdict")),
           "pc": {k: pc.get(k) for k in ("running", "adapter", "position", "model_state", "host", "model", "present", "t", "age_s", "silent", "every_s",
                                         "glance")
                  if pc.get(k) is not None} if pc else {"present": False},
           "reporter": {"t": snap["t"], "epv": 1, "server": bool(snap.get("server") or snap.get("server_hb")), "nt": snap.get("nt"), "market_open": snap.get("market_open"),
                        "mode": snap.get("mode"), "hb_src": snap.get("hb_src"), "problems": sorted(conditions(snap)),
                        **({"why": str(snap["why"])[:200]} if snap.get("why") and not snap.get("server") else {}),
                        **({"nc": int(bool(_d(snap.get("ck_local")).get("nt_conn")))}       # night-botlight: NinjaTrader connected (1 / 0)
                           if _d(snap.get("ck_local")).get("nt_conn") in (True, False) else {}),
                        **({"ag": snap["ag"]} if isinstance(snap.get("ag"), dict) else {})}}   # night-argus: state + signal ages + sha
    if bd and not bd.get("error"):
        b = {k: bd.get(k) for k in ("v", "kind", "t", "data_t", "where", "today", "host", "running", "level") if bd.get(k) is not None}
        for key in ("lit", "atlas", "blitz"):
            c = _card(bd.get(key))
            if c:
                b[key] = c
        b["lines"] = [{"level": x.get("level"), "text": str(x.get("text") or "")[:120]} for x in (bd.get("lines") or [])[:3] if isinstance(x, dict)]
        b["trades"] = [{k: t.get(k) for k in TRADE_KEYS if t.get(k) is not None} for t in (bd.get("trades") or [])[:3] if isinstance(t, dict)]
        out["board"] = b
    accts = []
    for a in L.get("accounts") or []:
        if not isinstance(a, dict) or not a.get("id"):
            continue
        ev = {k: _d(a.get("eval")).get(k) for k in ("start_balance", "balance", "profit", "to_target", "target_balance", "floor", "room", "mll",
                                                     "dll", "dll_used", "today", "session", "status") if _d(a.get("eval")).get(k) is not None}
        accts.append({"id": a["id"], "name": a.get("name"), "plan": a.get("plan"), "kind": a.get("kind"), "source": a.get("source"),
                      "badge": a.get("badge"), "conn": {k: _d(a.get("conn")).get(k) for k in ("present", "t", "running", "connected", "host")},
                      "eval": ev, "pnl": a.get("pnl"), "running": a.get("running"), "trades": [], "days": [],
                      # audit D2: Trading Home holds an account that is off / locked / not armed (optional: an old PC sends none)
                      **{k: a.get(k) for k in ("enabled", "locked", "armed") if a.get(k) is not None}})
    if accts:
        out["accounts"] = accts
    try:                                           # the Board's cut (engine/board_events.status_block: events + account rows); the ext
        from engine import board_events            # post has room for more events than the old single post (700 bytes)
        out["brd"] = board_events.status_block(max_bytes=BRD_BYTES)
    except Exception:  # noqa: BLE001
        pass
    try:                                           # the Brain page's longer thought stream (engine/brain_glance.logs: 8 lines a bot)
        from engine import brain_glance
        gl = brain_glance.logs(hb)
        if gl:
            out["glog"] = gl
    except Exception:  # noqa: BLE001
        pass
    try:                                           # day-thoughtlog: keep the WHOLE day's ATLAS / OF thoughts on the PC (data/thoughts/<day>.jsonl,
        from engine import thoughtlog               # deduped + capped, ids masked) for the day zip; this report task only, never the poll loop
        thoughtlog.collect(hb)
    except Exception:  # noqa: BLE001
        pass
    rc = rc_block(hb.get("remote"))
    if rc:
        out["rc"] = rc
    try:                                           # day-brains-feed: the brain x-ray (engine/brain_xray: each strategy's gates, number vs rule, the
        from engine import brain_xray               # skipped setups + why, the next trade's size; read-only, no ids), after every block (EXT_LAST)
        bx = brain_xray.build(hb)
        if bx:
            out["bx"] = bx
    except Exception:  # noqa: BLE001
        pass
    try:                                           # the Brain app feed (engine/brain_feed: think / next / levels a bot + market; read-only)
        from engine import brain_feed
        bf = brain_feed.build(hb, bars=snap.get("bf_bars"), root=snap.get("bf_root"), now=snap.get("t"))
        if bf:
            out["bf"] = bf
    except Exception:  # noqa: BLE001
        pass
    life = _life(hb.get("life"))
    if life:
        out["life"] = life
    if isinstance(snap.get("op"), dict) and snap["op"]:   # day-atlasmiss: {lane: [t, reason]} the last order problem per lane (ext)
        out["op"] = snap["op"]
    if isinstance(snap.get("hd"), dict) and snap["hd"]:   # night-holdclose: the NQ home's Hold or close? / Missed $ cards (ext, EXT_LAST)
        out["hd"] = snap["hd"]
    if isinstance(snap.get("sh"), dict):     # self-heal's one line (engine/self_heal.read_tiny): rides an ext post, after EXT_ORDER
        out["sh"] = snap["sh"]
    try:                                     # day-atlasmiss: account B's position record + today's skip reasons (core, every post)
        from engine import account_b as _ab
        ab = _ab.status_tiny(snap.get("ab_path"), now=snap.get("t"))
        lt = _ab.lanes_tiny(snap.get("ab_dir"), now=snap.get("t"), root=snap.get("ab_root"))   # day-moneyaudit: every ATLAS lane
        if lt and "cb" in lt:
            ab = {**(ab or {}), "cb": lt.pop("cb")}         # the combo switch's accounts (last 4): core, ~20 bytes
        try:                                 # wave1211 shield-shadow: ATLAS shield SW1 PAPER shadow (engine/atlas_shield.tiny, <= 60 B:
            from engine import atlas_shield as _ash          # on, 40-trade line R, n, tagged, would-skip, their $); core with ab
            sw = _ash.tiny(snap.get("ab_dir"), path=snap.get("ash_log"), now=snap.get("t"))
            if sw:
                ab = {**(ab or {}), "sw": sw}
        except Exception:  # noqa: BLE001
            pass
        if ab:
            out["ab"] = ab
        if lt and lt.get("ln"):
            out["abl"] = lt["ln"]                           # the Rapid / combo ATLAS lanes: open record + today's skips (ext)
    except Exception:  # noqa: BLE001
        pass
    try:                                     # day-answerfix: the data channel's health (engine/datafeed.tiny: last poll, held / error, running
        from engine import datafeed as _df   # child, ntfy's own day count) in the CORE, so a silent answer channel says why
        dfi = _df.tiny(snap.get("df_work"), now=snap.get("t"))
        if dfi:
            out["df"] = dfi
    except Exception:  # noqa: BLE001
        pass
    try:                                     # day-ledgerfix: the last 01:55 / 09:00 ET armed + routed check (engine/live_guard.arm_tiny)
        from engine import live_guard as _lg
        arm = _lg.arm_tiny()
        if arm:
            out["arm"] = arm
    except Exception:  # noqa: BLE001
        pass
    try:                                     # day-tpalert: this week's "your call" alerts (engine/tp_alert.week_tiny, ~50 bytes, ext post):
        from engine import tp_alert as _tpa  # n alerts, c closed, o open, hyp = $ if taken at the alert, act = $ held to the bot's exit
        if snap.get("tpa_path"):             # gather() sets it (this root's log); a hand-made test snapshot: none
            tpa = _tpa.week_tiny(snap.get("tpa_path"), now=snap.get("t"))
            if tpa:
                out["tpa"] = tpa
    except Exception:  # noqa: BLE001
        pass
    try:                                     # red team 2026-12-10: a damaged archive line never stops the status post
        cv = snap.get("cv")                  # night-chronos: CHRONOS coverage (core, ~100 B, dropped first); older than 3 days = not posted
        if isinstance(cv, dict) and cv.get("t") and (snap.get("t") or time.time()) - float(cv["t"]) <= 3 * 86400:
            cv = {k: cv[k] for k in ("n", "l", "ok", "w", "x", "g", "gb", "p", "e") if k in cv}
            if len(json.dumps(cv, separators=(",", ":"))) <= 160:
                out["cv"] = cv
    except Exception:  # noqa: BLE001
        pass
    try:                                     # day-1221-exportall: EXPORT_ALL.bat progress {s stage, p %, q queued, e error, v verdict}
        ex = snap.get("ex")                  # (core, <= 120 B, dropped first with cv); older than 3 days = not posted
        if isinstance(ex, dict) and ex.get("t") and (snap.get("t") or time.time()) - float(ex["t"]) <= 3 * 86400:
            ex = {k: ex[k] for k in ("s", "p", "q", "e", "v") if k in ex}
            if len(json.dumps(ex, separators=(",", ":"))) <= 120:
                out["ex"] = ex
    except Exception:  # noqa: BLE001
        pass
    if isinstance(snap.get("wb"), dict) and snap["wb"].get("h"):   # day-wsbrain: the Market Brain brief (core, <= 200 B, dropped first)
        wb = {k: snap["wb"].get(k) for k in ("s", "d", "r", "x", "k", "h", "t") if snap["wb"].get(k) is not None}
        if len(json.dumps(wb, separators=(",", ":"))) <= 220:
            out["wb"] = wb
    if isinstance(snap.get("tr"), dict):     # the order-flow tick count (engine/tickrec.tiny): gathered since day-pillars but never posted
        out["tr"] = {k: snap["tr"].get(k) for k in ("on", "d", "of", "bf", "o", "l")}
        out["tr"].update({k: snap["tr"][k] for k in ("h", "e") if snap["tr"].get(k) is not None})   # day-ofready: tick-day holes, bf_errors
    try:                                     # day-zerotouch2: the phone's PC checklist + one line per pillar (engine/pc_checklist)
        from engine import pc_checklist as _pcc
        try:                               # day-blitzready: the BLITZ paper lane's report (engine/blitz_paper.py), plain JSON, paper only
            from engine import blitz_paper as _bpl
            _bp = _bpl.compact()
            _bp = {**_bp, "fresh": _bpl.fresh(_bp)} if _bp else None
        except Exception:  # noqa: BLE001
            _bp = None
        ck = _pcc.block(snap.get("ck_local"), glance=pc.get("glance"), blitz=L.get("blitz") or bd.get("blitz"), tr=snap.get("tr"), bp=_bp,
                        sh=snap.get("sh"), nt_running=snap.get("nt"), server=snap.get("server"), hb_up=snap.get("server_hb"),
                        running=pc.get("running") if pc else None, bl=snap.get("bzl"), og=snap.get("og"))
        out["ck"] = ck
        out["p4"] = [p[1] for p in ck.get("pl") or []]
    except Exception:  # noqa: BLE001
        pass
    try:                                           # the MFFU-style account page (engine/mffu_view.py: start, days, trades, best day, equity)
        from engine import mffu_view
        mf = mffu_view.compact(L)
        if mf:
            out["mf"] = mf
    except Exception:  # noqa: BLE001
        pass
    try:                                           # the MFFU 7-day clock per account (engine/clock7: last fill, MFFU's last day,
        from engine import clock7                  # keep-alive on / off) for the NQ page's clock card and Jarvis; no "t" (the
        k7 = clock7.build(out.get("mf"), hb.get("keepalive"), snap.get("t"))   # post's own t dates it; ext_hash stays still)
        if k7:
            out["k7"] = {"a": [{k: v for k, v in r.items() if v is not None} for r in k7["a"]]}
    except Exception:  # noqa: BLE001
        pass
    try:                                           # every real account's last trades (engine/feed_trades: the Trading page's LIVE rows)
        from engine import feed_trades
        at = feed_trades.compact(L)
        if at:
            out["at"] = at
    except Exception:  # noqa: BLE001
        pass
    try:                                           # fills vs plan (engine/feed_fills, night-botgap): the journal's "Fills vs plan" card
        from engine import feed_fills
        fq = feed_fills.compact(hb.get("exec"), snap.get("fills"), snap.get("t"))
        if fq:
            out["fq"] = fq
    except Exception:  # noqa: BLE001
        pass
    try:                                     # day-nttruth: NinjaTrader's own position + $ per account (core; None = NinjaTrader reports nothing)
        if "nt_folder" in snap and snap["nt_folder"] != "":   # gather() sets it; "" = a test's own root: never this PC's NinjaTrader files
            from engine import nt_truth as _ntt
            ntb = _ntt.tiny(snap.get("nt_folder"), now=snap.get("t"), ids=_ntt.broker_ids(L))
            if ntb:
                out["nt"] = ntb
            # day-autotruth: the board cards' + accounts' balance / profit / today / room = NinjaTrader's own numbers whenever its
            # row for that account is fresh ("src": "nt"); else the bot's book ("src": "bot"). Reporting only: sizing never reads it
            from engine import nt_money as _ntm
            _ntm.overlay(out, L, folder=snap.get("nt_folder"), now=snap.get("t"))
    except Exception:  # noqa: BLE001
        pass
    try:                                     # wave-mffurules: Payout readiness (engine/payout_ready: per account $ to pass / to the next payout
        from engine import payout_ready as _pr   # request / to every MFFU rule limit + one plain line; after the NinjaTrader overlay; no ids)
        pr = _pr.build(out, now=snap.get("t"))
        if pr:
            out["pr"] = pr
    except Exception:  # noqa: BLE001
        pass
    if isinstance(snap.get("kalshi_rewards"), dict):   # the Kalshi page's "Rewards test (paper)" card (tools/kalshi_rewards_paper.py)
        # only what the card reads (~180 bytes, no per-series rows); it rides an ext post (EXT_ORDER)
        out["kalshi_rewards"] = {k: snap["kalshi_rewards"].get(k) for k in KALSHI_RW_LITE if snap["kalshi_rewards"].get(k) is not None}
    if isinstance(snap.get("kalshi_k1"), dict):        # the Kalshi page's "K1 rules (paper)" card (tools/kalshi_paper.py), <= 200 bytes, ext post
        out["kalshi_k1"] = snap["kalshi_k1"]
    if isinstance(snap.get("kalshi_live"), dict) and snap["kalshi_live"].get("st") != "off":   # Kalshi K8 live/paper card, <= 200 bytes
        out["kalshi_live"] = snap["kalshi_live"]
    if isinstance(snap.get("eh"), dict):     # the ZEUS edge chip (tools/edge_pc.read_tiny, <= 120 bytes; tools/web_public/edge_chip.js)
        out["eh"] = snap["eh"]
    if isinstance(snap.get("zl"), dict):     # ZEUS learned (engine/zeus_learn.read_tiny, <= 220 bytes): rides an ext post (EXT_ORDER)
        out["zl"] = snap["zl"]
    if isinstance(snap.get("ofp"), dict):    # big-ofpipe: the OF pillar's PAPER bot (paper only, never a real trade): rides an ext post
        out["ofp"] = snap["ofp"]
    if isinstance(snap.get("ods"), dict):    # night-of: POSEIDON drive-stack verdict on the PC's own order-flow days (v W/P/F, sd summary days,
        out["ods"] = {k: snap["ods"].get(k) for k in ("v", "sd", "s", "n", "pf", "net", "pm", "dd", "fn", "fnet", "l", "t")}   # paper research
    if isinstance(snap.get("ofc"), dict):    # day-ofstrat: the order-flow strategy test verdict (engine/of_cands.tiny, <= 200 B) extends the
        out["ods"] = {**(out.get("ods") or {}), "c": {k: v for k, v in snap["ofc"].items() if k in OFC_KEYS}}   # ods block (no new key)
    if isinstance(snap.get("ofk"), dict):    # day-ofcont: the continuation pack's verdict (engine/of_cont_night.tiny, <= 160 B), same block
        ofk = {k: v for k, v in snap["ofk"].items() if k in OFK_KEYS and isinstance(v, (str, int, list))}
        if ofk and len(json.dumps(ofk, separators=(",", ":"), default=str)) <= 200:    # a damaged file can never fatten the core
            out["ods"] = {**(out.get("ods") or {}), "k": ofk}
    if isinstance(snap.get("ofe"), dict):    # wave1211 of-edge (engine/of_edge_night.tiny, <= 90 B): rides an ext post (not EXT_ORDER: leftover
        ofe = {k: v for k, v in snap["ofe"].items() if k in OFE_KEYS and isinstance(v, (str, int, list))}   # room, else the rotating part)
        if ofe and len(json.dumps(ofe, separators=(",", ":"), default=str)) <= 120:    # a damaged file can never fatten the post
            out["ofe"] = ofe
    if isinstance(snap.get("ofh"), dict):    # night-ofhunt (engine/of_hunt_night.tiny, <= 160 B): rides an ext post like "ofe" (leftover
        ofh = {k: v for k, v in snap["ofh"].items() if k in OFH_KEYS and isinstance(v, (str, int, list))}   # room, else the rotating part)
        if ofh and len(json.dumps(ofh, separators=(",", ":"), default=str)) <= 200:    # a damaged file can never fatten the post
            out["ofh"] = ofh
    if isinstance(snap.get("ofn"), dict):    # night-1215-ofnew (engine/of_new_night.tiny, <= 160 B): rides an ext post like "ofh"
        ofn = {k: v for k, v in snap["ofn"].items() if k in OFN_KEYS and isinstance(v, (str, int, list))}
        if ofn and len(json.dumps(ofn, separators=(",", ":"), default=str)) <= 200:    # a damaged file can never fatten the post
            out["ofn"] = ofn
    if isinstance(snap.get("ofw"), dict):    # day-1215-flow (engine/of_flow_night.tiny, <= 160 B): rides an ext post like "ofn"
        ofw = {k: v for k, v in snap["ofw"].items() if k in OFW_KEYS and isinstance(v, (str, int, list))}
        if ofw and len(json.dumps(ofw, separators=(",", ":"), default=str)) <= 200:    # a damaged file can never fatten the post
            out["ofw"] = ofw
    if isinstance(snap.get("ofl"), dict):    # day-ofready2: the order-flow lane on the Sim account (the OF control room's "ofl")
        out["ofl"] = snap["ofl"]
    if isinstance(snap.get("bzl"), dict):    # day-blitz-sim: BLITZ practice (Sim) lane today + forward n / PF / net / DD / slip / gate state
        out["bzl"] = snap["bzl"]
    if isinstance(snap.get("pyc"), dict):    # h2-payoutcard: ATLAS funded payout plan (NinjaTrader-checked): rides an ext post
        out["pyc"] = snap["pyc"]
    if isinstance(snap.get("pps"), dict):    # h2-passprotocol: evals vs target + the pass guard (business/pass.html): rides an ext post
        out["pps"] = snap["pps"]
    if isinstance(snap.get("recon"), dict):  # h2-reconcile: last night's bot-vs-NinjaTrader $ check per account (labels only): rides an ext post
        out["recon"] = snap["recon"]
    yd = snap.get("yd")                      # night-ydtruth: yesterday's $ (tools/morning_brief.yday_tiny): only its 5 known fields, no text
    if isinstance(yd, dict) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(yd.get("d"))) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(yd.get("f"))) \
            and isinstance(yd.get("u"), int) and isinstance(yd.get("n"), int) and yd.get("s") in ("b", "m", "t"):
        out["yd"] = {k: yd[k] for k in ("d", "f", "u", "n", "s")}
    if isinstance(snap.get("nb"), dict):      # night-1227: the Noise band practice (fake money; engine/noise_lane.tiny, numbers only, ~90 B)
        out["nb"] = {k: snap["nb"].get(k) for k in ("on", "n", "e", "w", "s", "u", "x", "d", "er")}
    if isinstance(snap.get("bk"), dict):      # night-1229: the Book B practice (fake money; engine/book_lane.tiny, numbers only, ~150 B)
        out["bk"] = {k: snap["bk"].get(k) for k in ("on", "n", "e", "w", "s", "u", "x", "d", "er", "r", "nl", "mf", "lv", "ft")}
    pw = snap.get("pw")                      # 12-11: the PC's last power events (shape-checked: [int, short code] only, no text)
    if isinstance(pw, list) and pw and all(isinstance(r, list) and len(r) == 2 and isinstance(r[0], int) and isinstance(r[1], str)
                                           and re.fullmatch(r"[swxdb]\d{0,3}|a[01]|u[A-Za-z0-9_.-]{0,20}", r[1]) for r in pw[:4]):
        out["pw"] = [list(r) for r in pw[:4]]
    pb = snap.get("pb")                      # 12-11 evening: [ac 0/1/None, battery % 0-100/None] only (shape-checked)
    if isinstance(pb, list) and len(pb) == 2 and pb[0] in (0, 1, None) and not isinstance(pb[0], bool) \
            and (pb[1] is None or (isinstance(pb[1], int) and not isinstance(pb[1], bool) and 0 <= pb[1] <= 100)) and pb != [None, None]:
        out["pb"] = [pb[0], pb[1]]
    dg = dg_block(snap)                      # night-pcsilence: poll / LIT ms, last errors, post health, keeper, net watch (masked)
    if dg:
        out["dg"] = dg
    if isinstance(snap.get("rd"), dict):     # READY / NOT READY verdict (engine/readiness.rd, <= 200 bytes; no time inside: the ext hash stays still)
        out["rd"] = snap["rd"]
    if isinstance(snap.get("fl"), dict):     # the Fleet line (engine/fleet_mgr.tiny): rides an ext post (EXT_ORDER)
        out["fl"] = {k: snap["fl"].get(k) for k in ("s", "n", "sl")}
    if isinstance(snap.get("bg"), dict):     # big-shadow: the buy gate line (engine/buy_gate.tiny, < 400 bytes): rides an ext post
        out["bg"] = snap["bg"]
    if isinstance(snap.get("ap"), dict):     # the Money pipeline card (agency/pipeline.read_card): rides an ext post (EXT_ORDER)
        out["ap"] = snap["ap"]
    try:                                     # Olympus phone notifications (2026-11-19): the PC's PUBLIC push key + box key + its phones'
        from engine import push as _push     # short ids (engine/push.app_block); the phone subscribes with them. Core, never cut.
        if _push.app_block_ok(snap.get("wp")):
            out["wp"] = snap["wp"]
    except Exception:  # noqa: BLE001
        pass
    for k in ("learn", "lab"):                     # the learning loop / ZEUS Lab notes when the reporter's snapshot has them
        if isinstance(snap.get(k), dict):
            out[k] = snap[k]
    if snap.get("pulse"):                          # a state-change post (engine/state_pulse.py): when, so readers know it is one
        out["pulse"] = int(snap["pulse"])
    ep = _ep_block(snap.get("ep"))                 # fix wave 12-22: the active entry pause, and the model line says it (not "ATLAS trading")
    if ep:
        out["ep"] = ep
        try:
            from engine import entry_pause as _ep
            h = _ep.headline(ep)
            for o in (out, _d(out.get("pc"))):
                ms = str(o.get("model_state") or "").replace(" - ATLAS trading", "")
                if h and isinstance(o.get("model_state"), str) and not ms.startswith(_ep.HEAD_PREFIX):
                    o["model_state"] = f"{h} | {ms}"[:200] if ms else h
        except Exception:  # noqa: BLE001
            pass
    st = snap.get("stop")                          # night-botlight: the stopping bot's last post ([t, plain why <= 60 chars], pulse_once stopping)
    if isinstance(st, list) and len(st) == 2 and num(st[0]):
        out["stop"] = [int(st[0]), re.sub(r"[^A-Za-z0-9 _.,:()'/+-]", "", str(st[1] or ""))[:60]]
    try:                                           # w8-tgquiet: the Updates spot (what the alert bus keeps off Telegram + what this
        from engine import updates_feed as _uf     # reporter sees wrong right now; privacy: ids / hidden bots / BLITZ out)
        upd = _uf.public(_uf.read(path=snap.get("upd_path")) if snap.get("upd_path") is not False else [],
                         now=snap.get("t"), problems=conditions(snap))
        if upd:
            out["upd"] = upd
    except Exception:  # noqa: BLE001
        pass
    return {k: v for k, v in out.items() if v is not None}


def rc_block(r) -> dict | None:
    """The phone remote control, cut for the public topic (day-notifyfix 2026-11-23: a 'status' reached no phone and the cloud
    could not see whether the PC even read it): on, last command + id + status + time, where its phone notice went (channel
    names and ok / FAILED only), the control commit the PC last read, the fetch error. No topic, no token, no URL. <= ~300 bytes."""
    r = _d(r)
    if not r:
        return None
    n = _d(r.get("notice"))
    out = {"on": bool(r.get("on")), "id": str(r.get("id") or "")[:64] or None, "last": str(r.get("last") or "")[:80] or None,
           "st": r.get("status"), "t": r.get("t"), "seen": str(_d(r.get("seen")).get("commit") or "")[:10] or None,
           "seen_t": _d(r.get("seen")).get("t"), "err": str(r.get("error") or "")[:80] or None,
           "n": ({"ok": bool(n.get("ok")), "line": str(n.get("line") or "")[:160], "t": n.get("t")} if n else None)}
    return {k: v for k, v in out.items() if v is not None}


def _life(b) -> dict | None:
    """The heartbeat "life" block (engine/lifecycle.Book.hb_block), cut for the public topic: stage per account, last 2 events.
    Account keys go through the privacy pass too (an extra account's key can hold an id)."""
    b = _d(b)
    if not b.get("acc") and not b.get("ev"):
        return None
    try:
        from tools import site_privacy
        ck = site_privacy.clean_string
    except Exception:  # noqa: BLE001
        return None
    acc = {ck(str(k))[:24]: {x: _d(r).get(x) for x in ("label", "stage", "since", "bal") if _d(r).get(x) is not None}
           for k, r in _d(b.get("acc")).items()}
    ev = [{x: _d(e).get(x) for x in ("t", "stage", "title") if _d(e).get(x) is not None} for e in (b.get("ev") or [])[-2:] if isinstance(e, dict)]
    return {"acc": acc, "ev": ev}


OFC_KEYS = ("v", "t", "s", "l", "h", "p", "LF", "DF", "HC", "S")   # engine/of_cands.tiny
OFE_KEYS = ("n", "e", "v", "p")   # wave1211 of-edge: engine/of_edge_night.tiny
OFH_KEYS = ("v", "s", "o", "dp", "p", "AB", "DE", "SZ", "VB", "PD", "LV")   # night-ofhunt: engine/of_hunt_night.tiny
OFK_KEYS = ("v", "t", "s", "l", "p", "IB", "SG", "OD", "TD", "AC", "VW")   # day-ofcont: engine/of_cont_night.tiny
OFW_KEYS = ("v", "s", "o", "dp", "p", "HCX", "DFX", "AJ", "AS", "AK", "EX", "VC", "PB")   # day-1215-flow: engine/of_flow_night.tiny
OFN_KEYS = ("v", "n", "d", "LVP", "LEX", "LVA", "LOR", "AVP", "AEX", "AVA", "AOR", "q", "B", "C")   # night-1215-ofnew: engine/of_new_night.tiny


def _drop_ofc(o: dict) -> None:
    """day-ofstrat: drop the order-flow strategy line (core "ods" -> "c"); an "ods" left empty goes with it."""
    ods = o.get("ods")
    if isinstance(ods, dict):
        ods.pop("c", None)
        if not ods:
            o.pop("ods", None)


def _drop_ofk(o: dict) -> None:
    """day-ofcont: drop the continuation pack line (core "ods" -> "k") first of all; an "ods" left empty goes with it."""
    ods = o.get("ods")
    if isinstance(ods, dict):
        ods.pop("k", None)
        if not ods:
            o.pop("ods", None)


def _refill(out: dict, orig: dict, max_bytes: int) -> None:
    """day-ofstrat: the cuts run in order until the core fits, so one big late cut (the accounts block: on the real PC it went from
    EVERY core post, 55 of 55 in the 12 h to 2026-12-07 12:30 ET, leaving ~1 KB free) also took every small block cut before it
    (wb, ods, df, board lines ...), which then never reached the phone. Put them back into that leftover room, MOST important first
    (the reverse of the cut order), each only if the post stays <= max_bytes. The accounts block and NinjaTrader's lean rows are
    never put back (cut for size). core_sig / fingerprint read none of these blocks: no extra post."""
    def put(par, key, val):
        if not isinstance(par, dict) or val is None or key in par:
            return
        par[key] = val
        if _size(out) > max_bytes:
            par.pop(key, None)
    ob = _d(orig.get("board"))
    put(out, "eh", orig.get("eh"))
    for k in ("atlas", "blitz"):
        put(_d(out.get("board")).get(k), "window", _d(ob.get(k)).get("window"))
    for k in ("lit", "atlas", "blitz"):
        put(_d(out.get("board")).get(k), "waiting", _d(ob.get(k)).get("waiting"))
    put(out.get("board"), "lines", ob.get("lines"))
    put(out, "df", orig.get("df"))
    put(out, "nb", orig.get("nb"))                 # night-1227: the practice run's numbers have no other road to the cloud
    put(out, "bk", orig.get("bk"))                 # night-1229: the same for the Book B practice
    ods0 = orig.get("ods") if isinstance(orig.get("ods"), dict) else None
    if ods0:
        put(out, "ods", {k: v for k, v in ods0.items() if k not in ("c", "k")} or None)
    put(out, "wb", orig.get("wb"))
    for ck in ("c", "k"):                          # day-ofcont: "k" (continuation pack) is put back last: it was cut first
        if ods0 and ck in ods0:
            if "ods" in out:
                put(out["ods"], ck, ods0[ck])
            else:
                put(out, "ods", {ck: ods0[ck]})
    put(out, "pb", orig.get("pb"))                 # 12-11 evening: charger / battery (~12 B) back first: the likeliest answer
    put(out, "dg", orig.get("dg"))                 # night-pcsilence: the silence diagnosis back before pw
    put(out, "pw", orig.get("pw"))                 # 12-11: the power-events line (cut first) back into room left
    put(out, "ex", orig.get("ex"))                 # day-1221-exportall: the export progress (cut with cv) back into room left
    put(out, "cv", orig.get("cv"))                 # red team 2026-12-10: the archive line (cut first) back last, only into room left;
    #                                                was never put back, and the accounts cut happens in every real post: cv never arrived


def _fit_core(out: dict, max_bytes: int) -> dict:
    """The core post under max_bytes: board lines, waiting texts, windows go first; the accounts block only after them."""
    nt0 = out.get("nt")                            # day-nttruth: the last-resort core keeps NinjaTrader's rows (lean)
    orig = json.loads(json.dumps(out, default=str))   # day-ofstrat: _refill puts back what fits in the room a later cut left
    steps = [lambda o: o.pop("pw", None),              # 12-11: the power-events line (a diagnosis aid) goes first
             lambda o: o.pop("dg", None),              # night-pcsilence: the silence diagnosis (poll / LIT ms, errors, net watch) next
             lambda o: o.pop("ex", None),              # day-1221-exportall: the export progress line goes first
             lambda o: o.pop("cv", None),              # night-chronos: the archive's coverage line goes before anything else
             lambda o: o.pop("pb", None),              # 12-11 evening: charger / battery (~12 B) after the bigger diagnosis lines
             _drop_ofk,                                # day-ofcont: the continuation pack line ("ods" -> "k") goes first of all
             _drop_ofc,                                # day-ofstrat: the order-flow strategy test line ("ods" -> "c") goes next
             lambda o: o.pop("bk", None),              # night-1229: the Book B practice line, just before the noise one
             lambda o: o.pop("nb", None),              # night-1227: the Noise band practice line (put back first of the small ones)
             lambda o: o.pop("wb", None),              # day-wsbrain: the display-only Market Brain brief goes next
             lambda o: o.pop("ods", None),             # night-of: the order-flow research line goes first of all
             lambda o: o.pop("df", None),              # red team #48: the data channel's health goes first (never the money lines)
             lambda o: _d(o.get("board")).pop("lines", None),
             lambda o: [_d(_d(o.get("board")).get(k)).pop("waiting", None) for k in ("lit", "atlas", "blitz")],
             lambda o: [_d(_d(o.get("board")).get(k)).pop("window", None) for k in ("atlas", "blitz")],
             lambda o: o.pop("eh", None),            # the edge chip (tiny) goes before the accounts block
             lambda o: _nt_lean(o.get("nt")),        # day-nttruth: NinjaTrader's rows lose their ages + the cash of accounts the bot does not trade
             lambda o: o.pop("accounts", None),
             lambda o: _nt_lean(o.get("nt"), cash=True),   # day-autotruth: the bot's accounts' cash only when the post is still over
             lambda o: o.pop("nt", None)]            # NinjaTrader's truth goes after the bot's accounts block (it is what the phone trusts)
    for st in steps:
        if _size(out) <= max_bytes:
            break
        st(out)
        out["trimmed"] = True
    if out.get("trimmed") and _size(out) <= max_bytes:
        _refill(out, orig, max_bytes)
    if _size(out) > max_bytes:                     # last resort: the essentials only
        bb = _d(out.get("board"))
        out = {"v": 1, "kind": "le-live", "lite": True, "src": "pc_report", "t": out.get("t"), "trimmed": True, "pc": out.get("pc"),
               "pc_verdict": {k: _d(out.get("pc_verdict")).get(k) for k in ("code", "label", "level")},
               "reporter": out.get("reporter"), **({"wp": out["wp"]} if out.get("wp") else {}),
               **({"ar": out["ar"]} if out.get("ar") else {}), **({"pulse": out["pulse"]} if out.get("pulse") else {}),
               **({"stop": out["stop"]} if out.get("stop") else {}),
               **({"ep": out["ep"]} if out.get("ep") else {}),
               **({"yd": out["yd"]} if isinstance(out.get("yd"), dict) else {}),
               **({"nt": nt0} if isinstance(nt0, dict) else {}),
               "board": {"t": bb.get("t"), "data_t": bb.get("data_t"),
                         **{k: {x: _d(bb.get(k)).get(x) for x in ("id", "name", "room", "mll", "balance", "today_pnl", "status", "profit", "src")}
                            for k in ("lit", "atlas", "blitz") if bb.get(k)}}}
    return out


def _nt_lean(nt, cash: bool = False) -> None:
    """The "nt" block's rows leaner, in place (engine/nt_truth: [l4, id, p, u, c, r, dt]): the row ages and the cash of accounts the
    bot does not trade (id None) go; cash=True (the post is still over size after the accounts block went): every row's cash too.
    day-autotruth: until 2026-12-01 every row's cash went at the first squeeze, though it is the account's real balance (~6 bytes)."""
    for r in _d(nt).get("a") or []:
        if isinstance(r, list) and len(r) >= 7:
            r[6] = None
            if cash or r[1] is None:
                r[4] = None


def _nt_pos(o) -> list:
    """[[l4, id, position], ...] of the "nt" block: what NinjaTrader says is open (fingerprint / core_sig)."""
    return [list(r[:3]) for r in (_d(_d(o).get("nt")).get("a") or []) if isinstance(r, list) and len(r) >= 3]


def _cuts(key: str) -> list:
    """Ways to make one ext block smaller, least loss first (the last one = leave it out)."""
    def glance(n):
        def f(v):
            from engine import brain_glance
            brain_glance.fit(v, n)
        return f
    def k7cut(v):                          # the 7-day clock: the plan's act day and the cautious deadline go first
        for r in (v.get("a") or []) if isinstance(v, dict) else []:
            if isinstance(r, dict):
                r.pop("act", None)
                r.pop("dl", None)
    def glog(n):
        def f(v):
            from engine import brain_glance
            brain_glance.cut_logs(v, n)
        return f
    def bfit(n):
        def f(v):
            from engine import brain_feed
            brain_feed.fit(v, n)
        return f
    def bxfit(n):                          # day-brains-feed: the brain x-ray shrinks (texts, older setups, checks) before it is left out
        def f(v):
            from engine import brain_xray
            brain_xray.fit(v, n)
        return f
    def eq(n):
        def f(v):
            from engine import mffu_view
            mffu_view.cut_eq(v, n)
        return f
    def ev(n):
        return lambda v: v.__setitem__("ev", (v.get("ev") or [])[:n]) if isinstance(v, dict) else None
    def first(n):
        return lambda v: v.__delitem__(slice(n, None)) if isinstance(v, list) else None
    def at(n):
        def f(v):
            from engine import feed_trades
            feed_trades.cut(v, n)
        return f
    def fq(n):
        def f(v):
            from engine import feed_fills
            feed_fills.cut(v, n)
        return f
    def prc(n):                            # wave-mffurules: Payout readiness keeps its plain lines, the numbers go first
        def f(v):
            from engine import payout_ready
            payout_ready.cut(v, n)
        return f
    def k8(*keys):                     # day-kalshi 2026-11-20: the K8 card's extras go before the whole Kalshi block would be cut
        def f(v):
            if isinstance(v, dict) and isinstance(v.get("k8"), dict):
                for key in keys:
                    v["k8"].pop(key, None)
        return f
    return {"kalshi_live": [k8("lg", "ls"), k8("e", "dy", "kk", "al", "pn")], "glance": [glance(1000), glance(600)], "glog": [glog(5), glog(3)], "bf": [bfit(1400), bfit(900)], "bx": [bxfit(900), bxfit(500)], "k7": [k7cut], "mf": [eq(4), eq(0)], "brd": [ev(3), ev(1), ev(0)], "life": [ev(0)],
            "board_trades": [first(1)], "upd": [first(8), first(4), first(2), first(1)], "at": [at(2), at(1)], "fq": [fq(2), fq(0)], "pr": [prc(2), prc(3)]}.get(key, [])


def split(out: dict, max_bytes: int = MAX_STATUS_BYTES, parts: int | None = None) -> tuple:
    """full() -> (core, [ext ...]), each post under max_bytes, each through the privacy pass. The ext blocks go in EXT_ORDER into
    at most EXT_PARTS posts; a block too big for any is cut (_cuts), then left out ("cut" lists it)."""
    return _split(out, max_bytes, parts)[:2]


def split3(out: dict, max_bytes: int = MAX_STATUS_BYTES) -> tuple:
    """split() + the ROTATING 3rd ext part: (core, [ext ...], rot | None). rot = {"part": EXT_PARTS, "rot": 1, "x": {...}}: the
    blocks the 2 parts left out WHOLE ("cut" and in no part), uncut first, then through their own cuts, in post order, under
    max_bytes. It rides every ROT_EVERY-th ext post (run_once / fast_tick); the readers keep the newest ext of each part
    (tools/pc_feed.merge, pc_feed.js parseLatest), so its blocks stay until the next one (2 h at most)."""
    return _split(out, max_bytes, None, rot=True)


def _split(out: dict, max_bytes: int = MAX_STATUS_BYTES, parts: int | None = None, rot: bool = False) -> tuple:
    parts = EXT_PARTS if parts is None else parts
    core = json.loads(json.dumps(out, default=str))
    x = {k: core.pop(k) for k in list(core) if k not in CORE_KEYS}
    g = _d(core.get("pc")).pop("glance", None)
    if g:
        x["glance"] = g
        ar = armed_core(g)
        if ar:                                     # night-truth / audit D1: on + armed per bot ride every core post (~60 bytes)
            core["ar"] = ar
    tr = _d(core.get("board")).pop("trades", None)  # the last 3 trades: history, not the heartbeat (pc_feed lays them back in board)
    if tr:
        x["board_trades"] = tr
    if isinstance(x.get("pr"), dict):              # night-argus: the posts carry only what a phone card reads (nm, s, lv, ln, nx, ps, pn,
        for r in _d(x["pr"]).get("a") or []:       # rm, pa: prcore.js, hcmodel.js rings, todaycore.js "$X payout ready" + room): dl / mc /
            if isinstance(r, dict):                # dy / bd / ef / src go (no phone reads them; the PC's own full block is unchanged).
                for k in ("dl", "mc", "dy", "bd", "ef", "src"):   # red team 2026-12-10: payout_ready.cut level 1 also dropped "pa",
                    r.pop(k, None)                 # so a funded account's ready payout read "$0 to the first payout" on the Today card
    orig = json.loads(json.dumps(x, default=str)) if rot else {}   # the rotating part starts from the uncut blocks
    core = _fit_core(core, max_bytes)
    base = {"v": 1, "kind": EXT_KIND, "src": "pc_report", "t": out.get("t"), "rt": _d(out.get("reporter")).get("t")}
    packs, cut = [{}], []
    order = ([k for k in EXT_ORDER if k in x] + sorted(k for k in x if k not in EXT_ORDER + EXT_LAST + EXT_TAIL)
             + [k for k in EXT_LAST if k in x] + [k for k in EXT_TAIL if k in x])
    for k in order:
        v, steps, placed = x[k], _cuts(k), False
        while not placed:
            for i, p in enumerate(packs):
                if _size({**base, "part": 9, "of": 9, "x": {**p, k: v}}) <= max_bytes:
                    p[k], placed = v, True
                    break
            if not placed and len(packs) < parts and _size({**base, "part": 9, "of": 9, "x": {k: v}}) <= max_bytes:
                packs.append({k: v})
                placed = True
            if not placed:
                if not steps:
                    if k not in cut:                   # night-argus: listed once (a cut-then-dropped block was listed twice)
                        cut.append(k)
                    break
                steps.pop(0)(v)
                if k not in cut:
                    cut.append(k)
    packs = [p for p in packs if p]
    exts = [{**base, "part": i, "of": len(packs), "x": p} for i, p in enumerate(packs)]
    if cut and exts:
        exts[-1]["cut"] = cut
        # day-brains-feed: the "cut" list itself can push the last post over max_bytes (it was sized without it): the lowest-priority
        # block of that post goes too, until it fits
        while _size(exts[-1]) > max_bytes and len(exts[-1]["x"]) > 1:
            k = max(exts[-1]["x"], key=lambda z: order.index(z) if z in order else -1)
            exts[-1]["x"].pop(k)
            if k not in cut:
                cut.append(k)
    rp = {}
    if rot:                                        # night-argus: the blocks left out WHOLE ride the rotating 3rd part
        rbase = {**base, "part": parts, "of": parts + 1, "rot": 1}
        riding = {k for e in exts for k in _d(e.get("x"))}
        for k in [k for k in order if k in cut and k not in riding and k in orig]:
            v, steps = orig[k], _cuts(k)
            while True:
                if _size({**rbase, "x": {**rp, k: v}}) <= max_bytes:
                    rp[k] = v
                    break
                if not steps:
                    break
                steps.pop(0)(v)
    rext = {**rbase, "x": rp} if rp else None
    try:                                           # the public labels of every account in the whole post (core + parts): a part's id text
        from tools import site_privacy as _sp      # becomes its label even when its mf rows travel in another part (no last-4 public)
        labels = _sp._labels({"c": core, "x": exts + ([rext] if rext else [])})
    except Exception:  # noqa: BLE001
        labels = None
    pub = public(core, labels)
    wp = core.get("wp")
    if isinstance(pub, dict) and isinstance(wp, dict):
        try:                                       # public keys and hex ids only (app_block_ok): posted as made, never re-masked
            from engine import push as _push
            if _push.app_block_ok(wp):
                pub["wp"] = wp
        except Exception:  # noqa: BLE001
            pass
    return pub, [public(e, labels) for e in exts], (public(rext, labels) if rext else None)


def armed_core(glance) -> dict:
    """{bot id: [on 1/0, armed 1/0]} of the brain glance (engine/brain_glance: its armed rule), for the core post's "ar"."""
    out = {}
    for b in _d(glance).get("bots") or []:
        if isinstance(b, dict) and b.get("id"):
            out[str(b["id"])[:16]] = [int(bool(b.get("on"))), int(bool(b.get("armed")))]
    return out


def lite(snap: dict, max_bytes: int = MAX_STATUS_BYTES) -> dict:
    """The core post (kind "le-live") the site reads (tools/web_public/live.js LIVE.apply, board.js, truth.js), under max_bytes.
    It goes to a PUBLIC topic: public() takes out the PC name, logins, broker account ids and folders (tests.test_public_build_privacy e)."""
    return split(full(snap), max_bytes)[0]


def posts(snap: dict, max_bytes: int = MAX_STATUS_BYTES) -> tuple:
    """(core, [ext ...]) of one run: what run_once posts (exts first, then the core). tools/pc_feed.merge puts them together."""
    return split(full(snap), max_bytes)


def merged(snap: dict, max_bytes: int = MAX_STATUS_BYTES) -> dict:
    """What a reader sees after this run's posts (tools/pc_feed.merge of the core and its ext): the old single-post shape."""
    from tools import pc_feed
    core, exts = posts(snap, max_bytes)
    return pc_feed.merge(core, exts)


LIVE_KEYS = ("usd", "r", "R", "pnl", "unrealized_usd", "usd_now", "now_usd", "mfe", "mae", "last", "px")


def _news_of(k, v):
    """One ext block as news: an OPEN trade's live $ / R (they move every run while it is open) left out, so only an entry, an exit, a moved
    stop / target or a new day moves the hash (engine/mffu_view.py: "only what changes when a trade closes or a day ends"). The live $ still
    rides in the posted block and in the core (nqdash3 2026-11-20: an open ATLAS short made every 15-minute run an ext run)."""
    if k == "at" and isinstance(v, dict):                     # engine/feed_trades: tr = [entry_t, exit_t, dir, qty, entry, stop, target, kind, usd, r]
        a = []
        for row in v.get("a") or []:
            if isinstance(row, dict):
                row = {**row, "tr": [(x[:8] if isinstance(x, list) and len(x) >= 2 and x[1] is None else x) for x in row.get("tr") or []]}
            a.append(row)
        return {**{x: y for x, y in v.items() if x != "t"}, "a": a}
    if k in ("ofe", "ofh", "ofn", "ofw") and isinstance(v, dict):           # wave1211 of-edge / night-ofhunt: a finished nightly answer is news; its
        return {x: y for x, y in v.items() if x != "p"}       # progress "p" never is
    if k == "hd" and isinstance(v, dict):                     # night-holdclose: a new hand close is news; the downtime hours (they grow every
        return {"hc": v.get("hc")}                            # run) never are (ntfy's day quota)
    if k == "board_trades" and isinstance(v, list):
        return [({x: y for x, y in t.items() if x not in LIVE_KEYS} if isinstance(t, dict) and (t.get("open") is True or str(t.get("exit") or "").upper() == "OPEN") else t)
                for t in v]
    if k == "ofl" and isinstance(v, dict):                    # day-ofready2: the switch, the account, a new / closed Sim trade is news
        return {x: v.get(x) for x in ("on", "account", "used", "day")} | {"tr": [(t.get("t"), t.get("status")) for t in v.get("trades") or []]}
    if k == "bzl" and isinstance(v, dict):                    # day-blitz-sim: a new / closed Sim trade, the switch or the gate state is news
        return {x: v.get(x) for x in ("on", "account", "day", "n", "o", "sk", "f", "g")}
    if k == "ofp" and isinstance(v, dict):                    # big-ofpipe: only a new / closed PAPER trade (or a new day) is news,
        return {x: v.get(x) for x in ("d", "n", "o")}            # never its R, line, level reads or run time (ntfy's day quota)
    if k == "upd" and isinstance(v, list):                   # w8-tgquiet: a new / changed line is news, never its time or a number in it
        return [[x.get("k"), x.get("lvl"), re.sub(r"\d+", "#", str(x.get("txt") or ""))] for x in v if isinstance(x, dict)]
    if k == "ck" and isinstance(v, dict) and isinstance(v.get("clk"), list):
        v = {**v, "clk": v["clk"][:1]}                       # the clock's drift moves every run: only ok / not ok is news
    if isinstance(v, dict):
        drop = CLOCK_KEYS | (ACCRUAL_KEYS.get(k) or set())
        return {a: b for a, b in v.items() if a not in drop}
    return v


# 2026-11-20 09:45 ET (the PC went silent: ntfy's per-IP day cap spent): the Kalshi blocks carry a clock ("updated" / "u") and paper sums that
# grow every 15 minutes, so every run was an ext run (2 posts) all night and morning. A clock is never news; a paper accrual is not either
# (a new fill is: "fills" / "fill_pnl" stay in). The ext still refreshes every 2nd run (EXT_EVERY_S) with the newest numbers.
CLOCK_KEYS = {"t", "updated", "u", "built", "rt"}
ACCRUAL_KEYS = {"kalshi_rewards": {"days", "net", "reward", "per100_day", "fill_pnl"}, "kalshi_k1": {"days"}, "kalshi_live": {"days"},
                "sh": {"free", "line"}}       # paper marks, free disk space: never news on their own


def ext_hash(exts) -> str:
    """The ext's news (block times, the brain glance and an open trade's live $ / R left out: _news_of): a new hash = post the ext now, not at
    the next EXT_EVERY_S."""
    import hashlib
    keep = [{k: _news_of(k, v) for k, v in _d(e.get("x")).items() if k not in ("glance", "glog", "bf", "bx")} for e in exts or []]
    # audit D1 (2026-11-22): a bot turning on / off, armed / disarmed or its "why not armed" is news (the Brain page waited up to 44 min);
    # the glance's other fields (levels, logs, texts, $) still are not
    keep.append([[b.get("id"), bool(b.get("on")), bool(b.get("armed")), b.get("nar")]
                 for e in exts or [] for b in (_d(_d(e.get("x")).get("glance")).get("bots") or []) if isinstance(b, dict)])
    return hashlib.sha1(json.dumps(keep, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


def public(out: dict, labels=None) -> dict:
    """The PUBLIC topic's privacy pass (tools/site_privacy.public_status, docs/PRIVACY.md): no PC name, no login, no broker account
    id (last 4 digits only), no personal folder, no email. If it cannot run, only the bare status goes out, never the raw cut."""
    try:
        from tools import site_privacy
        return site_privacy.public_status(out, labels=labels)
    except Exception:  # noqa: BLE001
        return {k: out[k] for k in ("v", "kind", "lite", "src", "t", "every_s", "trimmed") if k in out}


# ------------------------------------------------------------------------------------------------ the NQ page's live chart (le-bars)
# Owner 2026-11-18, "Live chart + our trades: NQ chart with every entry, stop and target drawn on it" (tools/web_public/nq/nqchart.js).
# Its own small post, kind "le-bars", on its OWN public topic (the status topic + "-bars"; status_feed.json "bars_topic" overrides): the
# core / ext posts, their 3,900-byte caps, their since=latest and the 70-minute window every page polls stay exactly as they were.
#   bars    LE_BarFeed's <ROOT>_5m.csv (the chart the bot decides on: engine/ninjatrader.NinjaTraderBars.root_for, MNQ first) + the 5m
#           bar still forming, built from <ROOT>_1m.csv; the bot's own archive data/nt_bars/NQ_5m.csv when that folder has none.
#           Packed small: p0 = the first open in ticks, then 4 tick deltas a bar (open - previous close, high - open, open - low,
#           close - open); t0 + 5 minutes a bar ("g" lists the bars that start elsewhere: the 17:00 halt). The oldest go first.
#   trades  every open trade and the day's closed trades of the real MFFU accounts (engine/feed_trades rules: never BLITZ, never the
#           cloud paper twin), each named by its label (tools/live_trades.ACCOUNTS: Zlarior 50K, Zlarior 25K #2, ATLAS funded 25K,
#           Rapid 25K), never by an id or digits: side, micros, entry, stop, target, times, exit price, $.
# The budget (lead 2026-11-18): ntfy.sh's free tier takes ~250 messages a UTC day per IP (reset 00:00 UTC, measured) and the status
# posts already use ~210, so the chart adds AT MOST BARS_DAY_MAX = 24 posts a UTC day, trade levels before candles:
#   trade levels  an entry, an exit or a stop / target move (the trades block changed): posted on that run (>= 5 min after the last
#                 chart post), in any open-market hour, up to the whole 24
#   candles       only in the bots' hours (weekday 01:50-16:10 ET), about hourly (59 min after the last chart post), only on a run that
#                 sent no ext post (it rides the 15-minute cycle: a run never sends more than an ext run does), at most 18 a day
#                 (BARS_DAY_MAX - BARS_TRADE_RESERVE: 6 always left for the trade levels)
#   never         market closed, nothing changed, bars stale, after a 429 that UTC day, once this PC counted NTFY_DAY_CAP -
#                 BARS_DAY_MAX posts that day (core + ext + pushes + chart)
# A full day: 15 hourly candle posts + 2-6 trade-level posts = ~17-21 (tests.test_pc_bars b simulates whole days). Posted AFTER the
# core and the pushes, so it never takes their room. Every step is soft: a failure here never touches the other posts.
BARS_KIND = "le-bars"
BARS_TOPIC_SUFFIX = "-bars"
BARS_STATE = "bars.json"         # data/pc_report/bars.json: the last chart post + today's post counts (gitignored with the folder)
BARS_TF = 300                    # 5-minute bars
BARS_MAX = 180                   # 15 hours: the bots' whole day (LIT from 02:00 ET) at 15:55 ET; under 3,900 bytes the oldest go first
BARS_MIN = 12                    # fewer bars than this: no post
BARS_TAIL_BYTES = 96 * 1024      # only the end of a bar file is read (~2,000 lines)
BARS_TICK = 0.25                 # NQ / MNQ
BARS_GAP_CANDLES_S = 3540        # candles: about hourly (the 4th 15-minute run), in the bots' hours only
BARS_BUSY_GRACE_S = 900          # nqdash3 2026-11-20: an open trade changes the ext's news every run (its live $ in "at"), so every run was a
                                 # busy run and the candles never went (04:15 -> none at 05:15 / 05:30 / 05:45 with ATLAS short open). Once the
                                 # candles are 74 min old they go on a busy run too (one extra post that run; the daily caps still hold)
BARS_GAP_TRADE_S = 300           # a trade opened / closed / moved: at once, but never twice in 5 minutes
NTFY_DAY_CAP = 250               # ntfy.sh free: messages a UTC day per IP (measured 2026-11-18; the status posts use ~210)
BARS_DAY_MAX = 24                # chart posts a UTC day, all kinds (lead 2026-11-18: "at most ~24 a day")
BARS_TRADE_RESERVE = 6           # of those, always left for the trade levels: candles stop at 18 a day
BARS_DAY_ALL_MAX = NTFY_DAY_CAP - BARS_DAY_MAX   # 226: no chart post once this PC counted this many posts today (the status first)
# Trade alerts first (owner 2026-11-20: entry + exit pushes "exactly when a trade is taken and closed"): the instant entry / exit
# alerts (engine/notify.instant_entry / instant_exit, from the bot's own process) count in this PC's day too (engine/notify.ntfy_today),
# and the extra status posts + the chart stop TRADE_ALERT_RESERVE posts before ntfy's cap, so those posts never use up the last room
# a trade alert needs (the core status post still goes every run: it is the PC's sign of life).
TRADE_ALERT_RESERVE = 12


def instant_today(now) -> int:
    """This UTC day's instant trade alerts on ntfy (engine/notify.ntfy_today). 0 when unknown. Never raises."""
    try:
        from engine import notify as _n
        return int(_n.ntfy_today(now))
    except Exception:  # noqa: BLE001
        return 0


def day_used(work: str, now) -> int:
    """This PC's ntfy posts this UTC day: the report's own (bars.json "all") + the instant trade alerts. Never raises."""
    try:
        st = read_json(os.path.join(work, BARS_STATE), {}) or {}
        cnt = _d(_d(st.get("days") if isinstance(st, dict) else {}).get(_utc_day(now)))
        return int(num(cnt.get("all")) or 0) + instant_today(now)
    except Exception:  # noqa: BLE001
        return 0
BARS_STALE_S = 900               # the newest price older than this while the market is open: no post (the core says FEED STALE)
BARS_TRADES = 12                 # closed trades in one post at most (the newest)


def _utc_day(t) -> str:
    return dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%d")


def _cme_day(t) -> str:
    """The CME trading day of a unix time: 18:00 ET opens the next day (the engine's rule, engine/ninjatrader._trading_day)."""
    try:
        from zoneinfo import ZoneInfo
        d = dt.datetime.fromtimestamp(float(t), ZoneInfo("America/New_York")) + dt.timedelta(hours=6)
    except Exception:  # noqa: BLE001  (no tzdata: New York winter time)
        d = dt.datetime.fromtimestamp(float(t), dt.timezone.utc) + dt.timedelta(hours=1)
    return d.strftime("%Y-%m-%d")


def bars_hours(now=None) -> bool:
    """Weekday 01:50-16:10 ET: the bots' day (entries from 01:50, flat by 15:55, the last exits and the day's close)."""
    try:
        from zoneinfo import ZoneInfo
        t = dt.datetime.fromtimestamp(now or time.time(), ZoneInfo("America/New_York"))
        return t.weekday() < 5 and 110 <= t.hour * 60 + t.minute <= 970
    except Exception:  # noqa: BLE001
        return True


def bars_topic(cfg: dict | None = None, feed_path: str | None = None) -> str:
    """The public chart topic: status_feed.json "bars_topic", else the status topic + "-bars" ("" without a status topic)."""
    feed = read_json(feed_path or STATUS_FEED, {}) or {}
    t = str(_d(feed).get("bars_topic") or "").strip()
    if t and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", t):
        return t
    st = str(_d(cfg).get("status_topic") or status_feed(feed_path)["topic"] or "").strip()
    return st + BARS_TOPIC_SUFFIX if re.fullmatch(r"[A-Za-z0-9_-]{1,59}", st) else ""


def read_bar_tail(path, max_rows: int = 2000, tail_bytes: int = BARS_TAIL_BYTES) -> list:
    """[(t, open, high, low, close)] of the newest rows of a bar CSV, oldest first: LE_BarFeed's "time,open,high,low,close,volume"
    (no header, time = the bar's OPEN in unix seconds) or the bot's archive (the same with a header). Stdlib only, the file's end
    only; a header, a junk line and a torn last line (no newline yet: NinjaTrader is still writing it) are skipped; one row a time
    (the last wins); high / low widened to hold open and close. Never raises."""
    rows = {}
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - tail_bytes))
            text = fh.read().decode("utf-8", "replace")
    except (OSError, TypeError, ValueError):
        return []
    lines = text.split("\n")
    if size > tail_bytes:
        lines = lines[1:]                          # the first line was cut by the seek
    if not text.endswith(("\n", "\r")):
        lines = lines[:-1]                         # torn: the next run has it whole
    for ln in lines:
        parts = ln.strip().split(",")
        if len(parts) < 5:
            continue
        try:
            t = int(float(parts[0]))
            o, h, l, c = (float(x) for x in parts[1:5])
        except ValueError:
            continue
        if t <= 0 or not all(0 < v < 1e7 for v in (o, h, l, c)):
            continue
        rows[t] = (t, o, max(h, o, c, l), min(l, o, c, h), c)
    return [rows[t] for t in sorted(rows)][-max(1, int(max_rows)):]


def bar_files(root: str = ROOT, nt_folder: str | None = None) -> dict:
    """Where the chart's bars come from: {"m5", "m1": paths or None, "sym": the chart's contract ("MNQ 12-26") or root, "src": "nt"
    (LE_BarFeed's files in Documents\\NinjaTrader 8\\le_feed) | "archive" (the bot's data/nt_bars/) | None}. nt_folder: the NinjaTrader
    8 folder (None = the real one, engine/ninjatrader.default_folder; "" = never, for a test with its own root). Never raises."""
    out = {"m5": None, "m1": None, "sym": None, "src": None}
    if nt_folder != "":
        try:
            from engine import ninjatrader as NT
            feed = NT.NinjaTraderBars(folder=nt_folder or None)
            m5, m1 = feed.file_for("NQ", 5), feed.file_for("NQ", 1)
            if m5 or m1:
                out.update(m5=m5, m1=m1, src="nt")
                try:
                    out["sym"] = feed.chart_instrument("NQ") or feed.root_for("NQ")
                except Exception:  # noqa: BLE001
                    out["sym"] = feed.root_for("NQ")
                return out
        except Exception:  # noqa: BLE001
            pass
    arch = os.path.join(root, "data", "nt_bars")
    m5, m1 = os.path.join(arch, "NQ_5m.csv"), os.path.join(arch, "NQ_1m.csv")
    if os.path.isfile(m5) or os.path.isfile(m1):
        out.update(m5=m5 if os.path.isfile(m5) else None, m1=m1 if os.path.isfile(m1) else None, src="archive", sym="NQ")
    return out


def chart_bars(m5: list, m1: list, now: int, tf: int = BARS_TF) -> tuple:
    """(bars, forming, data_t): the closed 5-minute bars, then the ones the 1-minute bars after them build (the newest still forming
    while now is inside it); a 1-minute-only chart builds them all (as engine/ninjatrader does). data_t = the newest price's time (the
    last 1m bar's close, else the last 5m bar's), never later than now."""
    bars = list(m5 or [])
    end = bars[-1][0] + tf if bars else None
    rest = [r for r in (m1 or []) if end is None or r[0] >= end]
    agg = {}
    if rest:
        base = end if end is not None else rest[0][0] // tf * tf
        for t, o, h, l, c in rest:
            k = base + (t - base) // tf * tf
            a = agg.get(k)
            agg[k] = (k, a[1], max(a[2], h), min(a[3], l), c) if a else (k, o, h, l, c)
    built = [agg[k] for k in sorted(agg)]
    forming = bool(built) and now < built[-1][0] + tf
    data_t = rest[-1][0] + 60 if built else (bars[-1][0] + tf if bars else None)
    return bars + built, forming, (min(int(data_t), int(now)) if data_t else None)


def _side(x) -> int:
    s = str(_d(x).get("side") or "").strip().upper()
    if s.startswith("S"):
        return -1
    if s.startswith(("L", "B")):
        return 1
    d = num(_d(x).get("dir"))
    return -1 if d is not None and d < 0 else 1


def _px2(v):
    x = num(v)
    return None if x is None else round(x, 2)


def _qty(v):
    x = num(v)
    return int(round(x)) if x else None


def _chart_accounts(L: dict) -> list:
    """[(key, label, bot, badge, account row or None)]: the real MFFU accounts of the PC's live.json (engine/feed_trades rules: eval /
    funded from the PC, never BLITZ, never the cloud paper twin), named by tools/live_trades.ACCOUNTS (an account it does not know:
    "Account 1 25K", key "x1"), never by its id. ATLAS from the board (account B's routed trades) when no account row is ATLAS's."""
    try:
        from tools import live_trades as LT
        key_of, names = LT.acct_key, {k: (v[0], v[1]) for k, v in LT.ACCOUNTS.items()}
    except Exception:  # noqa: BLE001
        key_of, names = (lambda a, b=None: None), {}
    try:
        from engine import feed_trades as FT
        real = FT._real
    except Exception:  # noqa: BLE001
        def real(a):
            return bool(a.get("id")) and a.get("kind") in ("eval", "funded") and a.get("source") not in ("cloud", "pc_blitz")
    out, extra = [], 0
    for a in _d(L).get("accounts") or []:
        a = _d(a)
        try:
            if not real(a):
                continue
        except Exception:  # noqa: BLE001
            continue
        k = key_of(a.get("id"))
        if not k:
            continue
        if k in names:
            label, bot = names[k]
        else:
            extra += 1
            m = re.search(r"(\d+K)", str(a.get("plan") or ""))
            k, label, bot = f"x{extra}", f"Account {extra}" + (f" {m.group(1)}" if m else ""), None
        if any(r[0] == k for r in out):
            continue
        bot = bot or ("ATLAS" if "atlas" in str(a.get("strategy") or "").lower() else "LIT")
        if k in ("rapid25", "rapid2", "rapid3"):    # a Rapid is named by its size (the 1st / 2nd Rapid may be a 25K or a 50K)
            m = re.search(r"(25|50)K", f"{a.get('plan') or ''} {a.get('name') or ''}")
            if m:
                label = f"Rapid {m.group(1)}K"
        out.append((k, label, bot, _badge(a.get("badge")), a))
    r1 = next((r for r in out if r[0] == "rapid25"), None)
    out = [(r[0], r[1] + " #2", *r[2:]) if r[0] == "rapid2" and r1 is not None and r1[1] == r[1] else r for r in out]
    same = {r[1] for r in out if r[0] in ("rapid25", "rapid2")}
    out = [(r[0], r[1] + " #3", *r[2:]) if r[0] == "rapid3" and any(x.startswith(r[1]) for x in same) else r for r in out]
    if not any(r[0] == "atlas25f" for r in out):
        bd = _d(_d(L).get("board"))
        card = _d(bd.get("atlas"))
        rows = [t for t in bd.get("trades") or [] if _d(t).get("acct") == "atlas" and _d(t).get("src") == "live"]
        if rows or num(_d(card.get("position")).get("entry_t")):
            label, bot = names.get("atlas25f", ("ATLAS funded 25K", "ATLAS"))
            out.append(("atlas25f", label, bot or "ATLAS", _badge(card.get("badge")), None))
    return out


def _badge(b) -> str | None:
    """LIVE / SIM / PAPER (the account's own word), nothing else: a free-text badge never reaches the public post."""
    b = str(b or "").strip().upper()
    return ("LIVE" if b == "LIVE ACCOUNT" else b) if b in ("LIVE", "LIVE ACCOUNT", "SIM", "PAPER") else None


def _open_row(k, p) -> dict | None:
    p = _d(p)
    et_ = num(p.get("entry_t"))
    if not et_ or str(p.get("exit") or p.get("exit_kind") or "").upper() not in ("", "OPEN") or num(p.get("exit_t")):
        return None
    row = {"k": k, "s": _side(p), "q": _qty(p.get("qty")), "t": int(et_), "e": _px2(p.get("entry")), "sl": _px2(p.get("stop")),
           "tp": _px2(p.get("target"))}
    if p.get("be"):
        row["be"] = 1
    return {a: b for a, b in row.items() if b is not None}


def _closed_row(k, t) -> dict | None:
    t = _d(t)
    et_ = num(t.get("entry_t"))
    why = t.get("exit") if isinstance(t.get("exit"), str) else t.get("exit_kind")
    if not et_ or t.get("open") is True or str(why or "").upper() == "OPEN":
        return None
    xt = num(t.get("exit_t"))
    xp = t.get("exit_px") if t.get("exit_px") is not None else t.get("exit") if isinstance(t.get("exit"), (int, float)) else None
    usd = num(t.get("pnl")) if t.get("pnl") is not None else num(t.get("usd"))
    r = num(t.get("r") if t.get("r") is not None else t.get("R"))
    row = {"k": k, "s": _side(t), "q": _qty(t.get("qty")), "t": int(et_), "e": _px2(t.get("entry")), "xt": int(xt) if xt else None,
           "x": _px2(xp), "usd": None if usd is None else round(usd, 2), "r": None if r is None else round(r, 2),
           "why": re.sub(r"[^A-Z0-9_ -]", "", str(why or "").upper())[:12] or None, "day": str(t.get("day") or "")[:10] or None}
    return {a: b for a, b in row.items() if b is not None}


def chart_trades(L: dict, now: int, since=None, n_closed: int = BARS_TRADES) -> tuple:
    """({key: [label, bot, badge]}, open, closed) for the chart: every open trade of each real account (its position, or an open
    routed ATLAS trade) and its closed trades of today's CME day or exited since `since` (the first bar), the newest n_closed,
    oldest first. One row a trade (an open position that is also a closed row is closed). Never raises."""
    accts, opens, closed = {}, [], []
    try:
        L = _d(L)
        today = _cme_day(now)
        bd = _d(L.get("board"))
        for k, label, bot, badge, a in _chart_accounts(L):
            if a is not None:
                pos, rows = [a.get("position")], list(a.get("trades") or [])
            else:                                      # ATLAS's account B from the board
                pos = [_d(bd.get("atlas")).get("position")]
                rows = [t for t in bd.get("trades") or [] if _d(t).get("acct") == "atlas" and _d(t).get("src") == "live"]
                pos += [t for t in rows if _d(t).get("open") is True]
            cl = {}
            for t in rows:
                r = _closed_row(k, t)
                if not r:
                    continue
                last = r.get("xt") or r["t"]
                if (r.get("day") or _cme_day(last)) == today or _cme_day(last) == today or (since and last >= since):
                    r.pop("day", None)
                    cl[r["t"]] = r
            op = {}
            for p in pos:
                r = _open_row(k, p)
                if r and r["t"] not in cl and r["t"] not in op:
                    op[r["t"]] = r
            if cl or op:
                accts[k] = [label, bot] + ([badge] if badge else [])
                closed += cl.values()
                opens += op.values()
        closed = sorted(closed, key=lambda r: (r.get("xt") or r["t"], r["t"]))[-max(0, int(n_closed)):]
        opens = sorted(opens, key=lambda r: r["t"])
        used = {r["k"] for r in opens + closed}
        accts = {k: v for k, v in accts.items() if k in used}
    except Exception:  # noqa: BLE001
        return {}, [], []
    return accts, opens, closed


def _bar_size(o) -> int:
    return len(json.dumps(o, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def pack_bars(bars, opens=(), closed=(), accts=None, now=None, data_t=None, sym=None, forming=False, day=None, trades_t=None,
              max_bytes: int = MAX_STATUS_BYTES) -> dict | None:
    """The "le-bars" post (through the privacy pass) under max_bytes, or None (no bars / cannot fit):
      {"v": 1, "kind": "le-bars", "src": "pc_report", "t": the newest price's time, "rt": when the PC looked, "tt": the trades' time
       (the bot's heartbeat), "sym", "tf": 300, "tick": 0.25, "t0": the first bar's open time, "p0": its open in ticks, "n": bars,
       "b": [o - prev close, high - o, o - low, close - o] x n in ticks (the first bar's prev close = p0), "g": [[i, t], ...] the bars
       that do not start tf after the one before, "f": 1 the last bar is still forming, "day": today's CME day,
       "ac": {key: [label, bot, badge]}, "open": [{k, s (1 long / -1 short), q, t, e, sl, tp, be}],
       "closed": [{k, s, q, t, e, xt, x, usd, r, why}]}
    The oldest bars go first (never below BARS_MIN); then the oldest closed trades ("cut": how many)."""
    try:
        bars = [b for b in (bars or []) if b and len(b) >= 5][-BARS_MAX:]
        if len(bars) < BARS_MIN:
            return None
        now = int(now or time.time())
        accts, opens, closed = dict(accts or {}), list(opens or []), list(closed or [])
        today = day or _cme_day(now)

        def build(bs, cl, cut=0):
            p0 = round(bs[0][1] / BARS_TICK)
            flat, gaps, prev_c, prev_t = [], [], p0, None
            for i, (t, o, h, l, c) in enumerate(x[:5] for x in bs):
                O, H, Lo, C = (round(v / BARS_TICK) for v in (o, h, l, c))
                flat += [O - prev_c, max(0, H - O), max(0, O - Lo), C - O]
                if prev_t is not None and int(t) != prev_t + BARS_TF:
                    gaps.append([i, int(t)])
                prev_c, prev_t = C, int(t)
            # a closed trade that ended before the first bar is only kept when it is today's
            cl = [r for r in cl if (r.get("xt") or r["t"]) >= int(bs[0][0]) or _cme_day(r.get("xt") or r["t"]) == today]
            used = {r["k"] for r in opens + cl}
            post = {"v": 1, "kind": BARS_KIND, "src": "pc_report", "t": int(data_t or int(bs[-1][0]) + BARS_TF), "rt": now,
                    "tt": int(trades_t) if num(trades_t) else None, "sym": str(sym)[:24] if sym else None, "tf": BARS_TF,
                    "tick": BARS_TICK, "t0": int(bs[0][0]), "p0": p0, "n": len(bs), "b": flat, "g": gaps or None,
                    "f": 1 if forming else None, "day": today, "ac": {k: v for k, v in accts.items() if k in used} or None,
                    "open": opens or None, "closed": cl or None, "cut": cut or None}
            return {k: v for k, v in post.items() if v is not None}

        lo, hi = BARS_MIN, len(bars)                   # the most bars that fit (binary search on the newest kept)
        if _bar_size(build(bars, closed)) > max_bytes:
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if _bar_size(build(bars[-mid:], closed)) <= max_bytes:
                    lo = mid
                else:
                    hi = mid - 1
            bars = bars[-lo:]
        cut = 0
        while _bar_size(build(bars, closed, cut)) > max_bytes and closed:
            closed, cut = closed[1:], cut + 1          # still too big at BARS_MIN bars: the oldest closed trades go
        post = public(build(bars, closed, cut))
        while _bar_size(post) > max_bytes and len(bars) > BARS_MIN:
            bars = bars[1:]                            # the privacy pass made it longer (it never should): one bar more
            post = public(build(bars, closed, cut))
        ok = _bar_size(post) <= max_bytes and post.get("kind") == BARS_KIND and post.get("n") and isinstance(post.get("b"), list)
        return post if ok else None
    except Exception:  # noqa: BLE001
        return None


def unpack_bars(post) -> list:
    """[(t, open, high, low, close)] of a "le-bars" post, oldest first ([] for anything else). The reader's side, for the tests and
    tools; tools/web_public/nq/nqbars.js unpack() is its JS twin."""
    try:
        p = _d(post)
        if p.get("kind") != BARS_KIND:
            return []
        tf, tick, n, b = int(p.get("tf") or BARS_TF), float(p.get("tick") or BARS_TICK), int(p["n"]), list(p["b"])
        if n <= 0 or len(b) != 4 * n:
            return []
        gaps = {int(i): int(t) for i, t in p.get("g") or []}
        out, prev_c, t = [], int(p["p0"]), int(p["t0"])
        for i in range(n):
            do, dh, dl, dc = (int(x) for x in b[4 * i:4 * i + 4])
            if i:
                t = gaps.get(i, t + tf)
            o = prev_c + do
            out.append((t, o * tick, (o + dh) * tick, (o - dl) * tick, (o + dc) * tick))
            prev_c = o + dc
        return out
    except Exception:  # noqa: BLE001
        return []


def bars_post(L: dict | None, now: int, root: str = ROOT, nt_folder: str | None = None) -> dict | None:
    """The chart post of right now: the PC's NinjaTrader bars (bar_files) + the trades of the PC's live.json L, through the privacy
    pass, under MAX_STATUS_BYTES. None without enough bars. Never raises."""
    try:
        f = bar_files(root, nt_folder)
        m5 = read_bar_tail(f["m5"], BARS_MAX + 12) if f["m5"] else []
        m1 = read_bar_tail(f["m1"], BARS_MAX * 5 + 12) if f["m1"] else []
        bars, forming, data_t = chart_bars(m5, m1, int(now))
        bars = bars[-BARS_MAX:]
        if len(bars) < BARS_MIN:
            return None
        accts, opens, closed = chart_trades(L or {}, int(now), since=bars[0][0])
        return pack_bars(bars, opens, closed, accts, now=now, data_t=data_t, sym=f["sym"], forming=forming, day=_cme_day(now),
                         trades_t=_d(L).get("t"))
    except Exception:  # noqa: BLE001
        return None


def _bars_hashes(post) -> tuple:
    import hashlib

    def h(o):
        return hashlib.sha1(json.dumps(o, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]
    p = _d(post)
    return h([p.get(k) for k in ("t0", "p0", "n", "b", "g", "f", "sym")]), h([p.get(k) for k in ("ac", "open", "closed")])


def bars_due(state: dict | None, post: dict | None, now: int, market_open_now: bool, busy_run: bool = False, remaining=None) -> tuple:
    """(due, why): whether the chart post goes now (the budget in the block comment above; why "a trade changed" = a trade-level
    post, "hourly candles" = a candle post). busy_run: this run already sent an ext post (candles wait; trade levels never do)."""
    st = _d(state)
    if not market_open_now:
        return False, "market closed"
    day = _utc_day(now)
    cnt = _d(_d(st.get("days")).get(day))
    if st.get("blocked") == day:
        return False, "ntfy.sh limit reached today (429): back tomorrow"
    if int(num(cnt.get("bars")) or 0) >= BARS_DAY_MAX:
        return False, f"{BARS_DAY_MAX} chart posts today (the daily share)"
    if int(num(cnt.get("all")) or 0) + int(num(cnt.get("inst")) or 0) >= min(BARS_DAY_ALL_MAX, NTFY_DAY_CAP - TRADE_ALERT_RESERVE):
        return False, f"{min(BARS_DAY_ALL_MAX, NTFY_DAY_CAP - TRADE_ALERT_RESERVE)} posts today: the status and the pushes first"
    if remaining is not None and int(remaining) - 1 < TRADE_ALERT_RESERVE:
        return False, f"ntfy says {int(remaining)} posts left today: the rest is kept for trade alerts"
    if not post:
        return False, "no NinjaTrader bars on this PC"
    age = int(now) - int(num(post.get("t")) or 0)
    if age > BARS_STALE_S:
        return False, f"the newest bar is {span(age)} old"
    hb, ht = _bars_hashes(post)
    if hb == st.get("hb") and ht == st.get("ht"):
        return False, "unchanged"
    gap = int(now) - int(num(st.get("t")) or 0)
    if ht != st.get("ht"):                          # trade levels first: an entry, an exit, a moved stop / target
        return (True, "a trade changed") if gap >= BARS_GAP_TRADE_S else (False, f"a trade changed: next in {span(BARS_GAP_TRADE_S - gap)}")
    if not bars_hours(now):
        return False, "candles only in the bots' hours (01:50-16:10 ET)"
    if int(num(cnt.get("candles")) or 0) >= BARS_DAY_MAX - BARS_TRADE_RESERVE:
        return False, f"{BARS_DAY_MAX - BARS_TRADE_RESERVE} candle posts today (the rest is kept for trade levels)"
    if gap < BARS_GAP_CANDLES_S:
        return False, f"candles next in {span(BARS_GAP_CANDLES_S - gap)}"
    if busy_run and gap < BARS_GAP_CANDLES_S + BARS_BUSY_GRACE_S:
        return False, "this run sent the ext post: the candles go on the next run"
    return True, "hourly candles"


def _nt_folder(root: str, env=None):
    """The NinjaTrader folder the chart reads: LE_PR_T_NTDIR (tests), else the real one only for the real repo (a test's own root
    never reads this PC's NinjaTrader files)."""
    env = os.environ if env is None else env
    if env.get("LE_PR_T_NTDIR") is not None:
        return env["LE_PR_T_NTDIR"]
    try:
        return None if os.path.realpath(root) == os.path.realpath(ROOT) else ""
    except (OSError, ValueError):
        return ""


def bars_step(work: str, cfg: dict, L: dict | None, now: int, market_open_now: bool, dry: bool = False, http=None, say=print,
              root: str = ROOT, nt_folder: str | None = None, other_posts: int = 0, limited: bool = False,
              feed_path: str | None = None, busy_run: bool = False, remaining=None) -> dict:
    """One chart turn of a report run: count this run's other posts, build the post, post it to the chart topic when due (bars_due;
    busy_run = this run sent an ext post), keep the state (data/pc_report/bars.json: the last post, per UTC day the counts "all" (every
    post of this PC), "bars" (chart posts), "candles" (the candle-only ones)). -> {"posted", "why", "bytes", "n"}. Never raises; never
    writes in a dry run."""
    res = {"posted": False, "why": ""}
    try:
        p = os.path.join(work, BARS_STATE)
        st = read_json(p, {}) or {}
        st = st if isinstance(st, dict) else {}
        day, keep = _utc_day(now), _utc_day(int(now) - 3 * 86400)
        days = {k: dict(v) for k, v in _d(st.get("days")).items() if isinstance(v, dict) and str(k) >= keep}
        cnt = days.setdefault(day, {})
        cnt["all"] = int(num(cnt.get("all")) or 0) + max(0, int(other_posts or 0))
        inst = instant_today(now)                    # the bot's instant trade alerts today (they keep their room)
        if inst:
            cnt["inst"] = inst
        st["days"] = days
        if limited:                                    # the core or a push met ntfy's daily cap this run: no chart today
            st["blocked"] = day
        topic = bars_topic(cfg, feed_path)
        if not topic:
            res["why"] = "no status topic"
        else:
            post = bars_post(L, int(now), root, nt_folder) if market_open_now else None
            due, why = bars_due(st, post, int(now), market_open_now, busy_run=bool(busy_run), remaining=remaining)
            res["why"] = why
            if due:
                body = json.dumps(post, separators=(",", ":"), ensure_ascii=False)
                res.update(bytes=len(body.encode("utf-8")), n=post.get("n"))
                if dry:
                    say(f"[dry] chart bars ({post.get('n')} bars, {len(post.get('open') or [])} open, {len(post.get('closed') or [])} closed, "
                        f"{res['bytes']} bytes) -> {cfg.get('ntfy')}/{topic}")
                else:
                    ok, w = ntfy_post(cfg.get("ntfy") or NTFY_DEFAULT, topic, _signed(body, real=http is None), priority="min", http=http)
                    if ok:
                        hb, ht = _bars_hashes(post)
                        st.update(t=int(now), hb=hb, ht=ht, n=post.get("n"), bytes=res["bytes"])
                        cnt["bars"] = int(num(cnt.get("bars")) or 0) + 1
                        if why == "hourly candles":
                            cnt["candles"] = int(num(cnt.get("candles")) or 0) + 1
                        cnt["all"] += 1
                        res["posted"] = True
                        res["kind"] = "trades" if why == "a trade changed" else "candles"
                    else:
                        res["why"] = "chart: " + w
                        if "rate limit" in w:
                            st["blocked"] = day
        if not dry:
            write_json(p, st)
    except Exception as e:  # noqa: BLE001
        res["why"] = f"chart failed softly: {e.__class__.__name__}"
    return res


# ------------------------------------------------------------------------------------------------ alerts (events)
BOT_NAME = {"lit": "LIT", "atlas": "ATLAS", "blitz": "BLITZ"}


def _mode_note(snap) -> str:
    m = snap.get("mode")
    return {"paper": "Paper.", "Sim": "Sim account.", "LIVE": "Real account (you armed it)."}.get(m, "")


USD_PT = 2.0                     # MNQ: $2 a point a micro (every bot trades MNQ micros)
COMM_MICRO = 1.90                # engine/sizing.LIVE_COMM: the bot's commission a micro round trip
PUSH_NAME = {"lit": "Zlarior", "atlas": "ATLAS", "blitz": "BLITZ"}


def _label(acct, card=None) -> str:
    """'Zlarior 50K', 'ATLAS 25K', 'BLITZ 25K' (the size from the card's plan), else the bot's name."""
    import re
    m = re.search(r"(\d+K)", str(_d(card).get("plan") or ""))
    name = PUSH_NAME.get(acct, str(acct).upper())
    return f"{name} {m.group(1)}" if m else name


def _kind_note(acct, card, snap) -> str:
    """Which account the trade is on: Zlarior from the bot's own account block, ATLAS / BLITZ from their card's badge."""
    if acct == "lit":
        return _mode_note(snap or {})
    c = _d(card)
    b = str(c.get("badge") or "").upper()
    if c.get("real") or b == "LIVE":
        return "Real account."
    if b == "SIM":
        return "Sim account."
    return "Paper." if c.get("configured") is not False else "Paper (no account set up)."


def _pts(a, b):
    x, y = num(a), num(b)
    return None if x is None or y is None else abs(x - y)


def _px(v) -> str:
    x = num(v)
    return "-" if x is None else f"{x:,.2f}"


def risk_usd(p) -> float | None:
    """$ the trade loses at its stop, costs in: micros x stop distance x $2 + $1.90 a micro."""
    q, pts = num(_d(p).get("qty")), _pts(_d(p).get("entry"), _d(p).get("stop"))
    if not q or pts is None:
        return None
    return round(q * (pts * USD_PT + COMM_MICRO), 2)


def _r_of(t) -> float | None:
    r = num(t.get("r"))
    if r is not None:
        return r
    rk = risk_usd(t)
    u = num(t.get("usd"))
    return round(u / rk, 2) if (rk and u is not None) else None


def target_usd(p) -> float | None:
    """$ the trade makes at its target, costs in: micros x target distance x $2 - $1.90 a micro."""
    q, pts = num(_d(p).get("qty")), _pts(_d(p).get("target"), _d(p).get("entry"))
    if not q or pts is None:
        return None
    return round(q * (pts * USD_PT - COMM_MICRO), 2)


def _entry_text(p, card, closed=False) -> str:
    """'SHORT 6 micros at 25,100.25, stop 25,130.00 (29.75 pts), target 24,980.00 (120.25 pts). Risk $368 if stopped (costs
    in), 32% of the $1,145 room left.' (an open position without a stop says so; the fill check pushes it apart)"""
    q = p.get("qty")
    sp, tp = _pts(p.get("entry"), p.get("stop")), _pts(p.get("target"), p.get("entry"))
    rk = risk_usd(p)
    room = num(_d(card).get("room"))
    side = str(p.get("side") or "").upper()
    return (f"{side} {q if q is not None else '?'} micros at {_px(p.get('entry'))}"
            + (f", stop {_px(p.get('stop'))} ({sp:.2f} pts)" if sp is not None else "" if closed else ", NO STOP in the report")
            + (f", target {_px(p.get('target'))} ({tp:.2f} pts)" if tp is not None else "") + ". "
            + (f"Risk {money(rk)} if stopped (costs in)" + (f", {rk / room * 100:.0f}% of the {money(room)} room left" if room else "") + "."
               if rk is not None else ""))


def _exit_text(t, card) -> str:
    """'TARGET at 24,980.00, +$1,203 (+3.4R), Thu 10:42 ET. Room left $2,000 of $2,000.'"""
    c = _d(card)
    r = _r_of(t)
    return (f"{str(t.get('exit') or 'exit').upper()}" + (f" at {_px(t.get('exit_px'))}" if num(t.get("exit_px")) is not None else "")
            + f", {signed_money(t.get('usd'))}" + (f" ({r:+.1f}R)" if r is not None else "") + f", {et_text(t.get('exit_t') or t.get('entry_t'))}. "
            + (f"Room left {money(c.get('room'))} of {money(c.get('mll'))}." if num(c.get("room")) is not None else ""))


def _open_event(acct, p, snap=None, card=None) -> dict:
    """The entry push, $ first (owner 2026-11-17): 'Zlarior 50K SHORT opened | risk $368 | target +$1,432', then the prices,
    the risk's share of the room left and the account in the body."""
    side = str(p.get("side") or "").upper()
    rk, tg = risk_usd(p), target_usd(p)
    title = " | ".join([f"{_label(acct, card)} {side} opened".replace("  ", " ")] + ([f"risk {money(rk)}"] if rk is not None else [])
                       + ([f"target {signed_money(tg)}"] if tg is not None else []))
    body = f"{_entry_text(p, card)} {et_text(p.get('entry_t'))}. {_kind_note(acct, card, snap)}"
    return {"key": f"open:{acct}:{int(num(p['entry_t']))}", "t": int(num(p["entry_t"])), "acct": acct, "entry_t": int(num(p["entry_t"])),
            "title": title, "body": " ".join(body.split())}


def _close_event(acct, t, snap=None, card=None) -> dict:
    """The exit push, $ first: 'Zlarior 50K closed +$605 | day +$605 | room $1,750' (the trade's $, the account's $ today, the
    room left), how it ended and R in the body. "both" is the one push for a trade that opened and closed between two report
    runs (its entry and its exit in one message)."""
    c = _d(card)
    side = str(t.get("side") or "").upper()
    kind = _kind_note(acct, card, snap)
    title = " | ".join([f"{_label(acct, card)} closed {signed_money(t.get('usd'))}"]
                       + ([f"day {signed_money(c.get('today_pnl'))}"] if num(c.get("today_pnl")) is not None else [])
                       + ([f"room {money(c.get('room'))}"] if num(c.get("room")) is not None else []))
    body = f"{side} {t.get('qty') or ''} micros: {_exit_text(t, card)} {kind}"
    both = f"Opened {et_text(t.get('entry_t'))}: {_entry_text(t, card, closed=True)} Closed: {_exit_text(t, card)} {kind}"
    et_ = int(num(t["entry_t"]))
    return {"key": f"close:{acct}:{et_}", "t": int(num(t.get("exit_t")) or et_), "acct": acct, "entry_t": et_, "pair": f"open:{acct}:{et_}",
            "title": title, "body": " ".join(body.split()), "both": " ".join(both.split())}


def _fill_note(review) -> str:
    """The fill check in one sentence for a trade push ('Fill check OK: 6 of 6 filled, 1 tick worse than the plan, stop in
    place.'); '' for a paper trade or before the check knows the fill."""
    if not isinstance(review, dict):
        return ""
    try:
        from tools import fill_check
        return fill_check.short(review)
    except Exception:
        return ""


def _trade_events(snap: dict) -> list:
    """[{key, t, title, body, ...}] for every trade of each account the PC knows: opens (board.<bot>.position, open trades) and
    closes, each close after its own open (events() sends one push with both when the trade opened and closed between two
    report runs). An account's paper shadow rows (ATLAS's members while account B trades) are not its trades: left out."""
    bd = _d(_d(snap.get("live")).get("board"))
    out = []
    for key in ("lit", "atlas", "blitz"):
        p = _d(_d(bd.get(key)).get("position"))
        if num(p.get("entry_t")):
            out.append(_open_event(key, p, snap, bd.get(key)))
    for t in bd.get("trades") or []:
        if not isinstance(t, dict) or not num(t.get("entry_t")):
            continue
        acct = str(t.get("acct") or t.get("key") or "lit")
        card = _d(bd.get(acct))
        if t.get("src") == "paper" and (acct == "lit" or card.get("configured")):
            continue
        out.append(_open_event(acct, t, snap, card))
        if not t.get("open"):
            out.append(_close_event(acct, t, snap, card))
    return out


COND_TITLE = {"bot_down": "Bot down", "bot_stopped": "Bot stopped", "nt_down": "NinjaTrader closed", "feed_stale": "FEED STALE"}
COND_BACK = {"bot_down": "The bot reports again.", "bot_stopped": "The bot runs again.", "nt_down": "NinjaTrader runs again.",
             "feed_stale": "NinjaTrader bars are fresh again."}


KA_RISK_FROM = 12 * 60          # fix wave 12-22: from 12:00 ET on a keep-alive day, a stale feed / closed NinjaTrader = one alert
KA_NAMES = {"mffu50k_eval": "Zlarior 50K", "lit": "Zlarior 50K", "b25k_2": "Zlarior 25K #2", "atlas": "ATLAS 25K funded",
            "acct_b": "ATLAS 25K funded", "rapid": "Rapid", "rapid2": "Rapid #2", "rapid3": "Rapid #3"}


def _ka_name(r: dict) -> str:
    """The account's own name (owner's list), never an id: the known names first, else the row's name with ids masked."""
    aid = str(r.get("id") or "")
    aid = aid[2:] if aid.startswith("x:") else aid
    if aid in KA_NAMES:
        return KA_NAMES[aid]
    nm = str(r.get("nm") or "")
    if not nm or nm == aid or nm == r.get("id"):
        return "one of your accounts"
    try:
        from engine import notify
        return notify.mask_ids(nm)[:40]
    except Exception:  # noqa: BLE001
        return "one of your accounts"


def keepalive_risk(snap: dict, seen: dict | None = None) -> list:
    """fix wave 12-22 (owner 12-22: "keep the accounts alive with the keep-alive trades"): from 12:00 ET to the hand-trade time
    (16:05, a half day earlier), every account whose 7-day keep-alive is due TODAY (engine/clock7 row: "act" or MFFU's "hard"
    last day is today, and no fill today yet) while NinjaTrader is closed, the price feed is stale or the bot is not reporting:
    ONE high push per account and day (key "risk:keepalive:<id>:<day>", kind "problems": the same road as every report alert,
    tools/pc_report._bus_alerts -> engine/alert_bus, after engine/notify.apply) with the exact hand-trade line. Read-only: it
    places, arms and changes nothing. Never raises; [] when nothing is due."""
    try:
        import datetime as _dt
        from zoneinfo import ZoneInfo
        from engine import clock7, keepalive as KA, mffu_view
        now = int(snap.get("t") or time.time())
        e = _dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York"))
        day = KA.trading_day(now)
        if e.date().isoformat() != day or not KA.window(day):      # an evening (next session) / weekend / holiday: nothing
            return []
        hb_by = KA.hand_by(day)
        mod = e.hour * 60 + e.minute
        if not (KA_RISK_FROM <= mod < hb_by):
            return []
        why = []
        if snap.get("nt") is False:
            why.append("NinjaTrader is closed")
        hb_age = snap.get("hb_age")
        if (not snap.get("server") and not snap.get("server_hb")) or hb_age is None or hb_age > HB_STALE_S:
            why.append("the bot is not reporting")
        elif isinstance(snap.get("hb"), dict) and snap["hb"].get("running") is False:
            why.append("the bot is stopped")      # red team: a stopped bot places no keep-alive (bot_stopped only rings in entry hours)
        elif snap.get("feed_flag") or (snap.get("bar_age") is not None and snap["bar_age"] > BAR_STALE_S):
            why.append("the price feed is stale")
        if not why:
            return []
        hb = _d(snap.get("hb"))
        k7 = clock7.build(mffu_view.compact(snap.get("live")) if isinstance(snap.get("live"), dict) else None,
                          hb.get("keepalive"), now)
        rows = _d(k7).get("a") or snap.get("k7_last") or []   # red team: no heartbeat at all = the last posted clocks
        out = []
        for r in rows if isinstance(rows, list) else []:
            if not isinstance(r, dict) or r.get("lim") or r.get("lf") == day or day not in (r.get("act"), r.get("hard")):
                continue
            key = f"risk:keepalive:{r.get('id')}:{day}"
            if key in (seen or {}):
                continue
            nm = _ka_name(r)
            last = "LAST day under MFFU's 7-day rule" if r.get("hard") == day else "keep-alive day (MFFU's 7-day rule)"
            w = " and ".join(why)
            out.append({"key": key, "title": f"Keep-alive at risk: {nm}"[:120],
                        "body": (f"{w[:1].upper() + w[1:]}, and today is {nm}'s {last}. Place 1 MNQ by hand on "
                                 f"{nm} before {KA._hm(hb_by)} ET (in and out, about -{KA.money(KA.EXPECTED_COST)}).")[:600],
                        "priority": "high", "tags": "warning", "kind": "problems"})
        return out
    except Exception:  # noqa: BLE001
        return []


def events(state: dict, snap: dict) -> tuple:
    """(new state, [push messages]). state: {"seen": {key: t}, "cond": {code: {"since", "alert_t"}}, "seeded": bool}."""
    st = {"seen": dict(_d(state.get("seen"))), "cond": {k: dict(v) for k, v in _d(state.get("cond")).items() if isinstance(v, dict)},
          "seeded": bool(state.get("seeded"))}
    now = snap["t"]
    msgs = []
    revs = [r for r in snap.get("fills") or [] if isinstance(r, dict) and r.get("acct") and num(r.get("entry_t"))]
    rv_of = {(r["acct"], int(num(r["entry_t"]))): r for r in revs}
    evs = _trade_events(snap)
    closing = {e["pair"] for e in evs if e.get("pair") and e["key"] not in st["seen"]}
    for ev in evs:
        key, t = ev["key"], ev["t"]
        if key in st["seen"]:
            continue
        st["seen"][key] = now
        if key.startswith("open:") and ("close:" + key[len("open:"):] in st["seen"] or key in closing):
            continue                    # closed before (no late "opened"), or closing in this run: its close push says both
        if st["seeded"] and now - t <= OLD_EVENT_S:
            both = bool(ev.get("pair")) and ev["pair"] in closing and st["seen"].get(ev["pair"]) == now
            note = _fill_note(rv_of.get((ev.get("acct"), ev.get("entry_t"))))
            msgs.append({"key": key, "keys": [key] + ([ev["pair"]] if both else []), "title": ev["title"],
                         "body": ((ev["both"] if both else ev["body"]) + (" " + note if note else "")).strip(),
                         "priority": "high" if key.startswith("open") else "default",
                         "tags": "chart_with_upwards_trend" if key.startswith("open") else "checkered_flag", "ev_t": t})
    # real fill vs plan (tools/fill_check.py): every flag of a NinjaTrader trade, once, high priority at any hour (a real account)
    for r in revs:
        try:                            # one odd review never stops the run (the status and the other alerts still go out)
            by = {}
            for f in r.get("flags") or []:
                if isinstance(f, dict):
                    by.setdefault(f.get("code") or "flag", []).append(f)
            et_ = int(num(r["entry_t"]))
            for code, fs in by.items():
                key = f"fill:{r['acct']}:{et_}:{code}"
                if key in st["seen"]:
                    continue
                st["seen"][key] = now
                last_t = max(et_, int(num(_d(r.get("real")).get("exit_t")) or 0))
                if not st["seeded"] or now - last_t > OLD_EVENT_S:
                    continue
                try:
                    from tools import fill_check
                    title, body = fill_check.push_text(r, {**fs[0], "text": " ".join(str(x.get("text") or "") for x in fs)})
                except Exception:
                    title, body = f"{r.get('label') or r['acct']} fill check: {code}", " ".join(str(x.get("text") or "") for x in fs)
                msgs.append({"key": key, "title": title, "body": body, "priority": "high" if r.get("kind") == "LIVE" else "default",
                             "tags": "rotating_light"})
        except Exception:
            continue
    # live vs the backtest twin (tools/trade_watch.py): a missed entry, a slipped fill, a missing / misplaced stop; once, high
    for w in (snap.get("watch") or []) + (snap.get("risk") or []):     # risk: engine/circuit_breaker + engine/msg_throttle
        try:
            key = str(w["key"])
            if key in st["seen"]:
                continue
            st["seen"][key] = now
            if not st["seeded"] or now - int(num(w.get("t")) or 0) > OLD_EVENT_S:
                continue
            msgs.append({"key": key, "title": str(w.get("title") or "Trade watch")[:120], "body": str(w.get("body") or "")[:600],
                         "priority": "high", "tags": "rotating_light"})
        except Exception:
            continue
    # research results (data/orderflow_note.json): once each, normal priority, no age limit (a study can run for hours)
    for w in snap.get("research") or []:
        try:
            key = str(w["key"])
            if not key.startswith("research:") or key in st["seen"]:
                continue
            st["seen"][key] = now
            if not st["seeded"]:
                continue
            msgs.append({"key": key, "title": str(w.get("title") or "Research")[:120], "body": str(w.get("body") or "")[:600],
                         "priority": "default", "tags": "bar_chart"})
        except Exception:
            continue
    # MFFU account lifecycle (engine/lifecycle.py, the heartbeat "life" block): PASSED / LOCKED / FAILED / LOST / PAYOUT READY,
    # once each, at any hour (the account is stood down; the owner sends Claude the new account name)
    for e in _d(_d(snap.get("hb")).get("life")).get("ev") or []:
        try:
            key = str(e["push"])
            if key in st["seen"]:
                continue
            st["seen"][key] = now
            if not st["seeded"] or now - int(num(e.get("t")) or 0) > OLD_EVENT_S:
                continue
            pay = e.get("stage") == "payout_ready"
            msgs.append({"key": key, "title": str(e.get("title") or "Account")[:120], "body": str(e.get("body") or "")[:600],
                         "priority": "default" if pay else "high", "tags": "moneybag" if pay else "rotating_light"})
        except Exception:
            continue
    for m in keepalive_risk(snap, st["seen"]):    # fix wave 12-22: a keep-alive due today with NinjaTrader / the feed / the bot down
        st["seen"][m["key"]] = now
        if st["seeded"]:
            msgs.append(m)
    cond = conditions(snap)
    for code, text in cond.items():
        c = st["cond"].get(code)
        if c is None:
            st["cond"][code] = {"since": now, "alert_t": now}
            msgs.append({"key": f"cond:{code}:{now}", "title": COND_TITLE.get(code, code), "body": text, "priority": "high", "tags": "warning"})
        elif snap.get("market_open") and now - int(c.get("alert_t") or 0) >= REMIND_S and code != "bot_stopped":
            c["alert_t"] = now
            msgs.append({"key": f"cond:{code}:{now}", "title": COND_TITLE.get(code, code) + " (still)",
                         "body": text + f" Since {et_text(c.get('since'))}.", "priority": "high", "tags": "warning"})
    for code in [k for k in st["cond"] if k not in cond]:
        st["cond"].pop(code, None)
        msgs.append({"key": f"back:{code}:{now}", "title": "Back to normal", "body": COND_BACK.get(code, "Back to normal."),
                     "priority": "default", "tags": "white_check_mark"})
    # the guard pushes (tools/pc_guard.py, read-only): contract roll, eval drawdown, daily loss, quiet bot, 16:05 day summary.
    # Not on the very first run (that one only records what is already there).
    st["guard"] = dict(_d(state.get("guard")))
    if st["seeded"]:
        try:
            from tools import pc_guard
            st["guard"], gm = pc_guard.guard(st["guard"], {**snap, "cond": cond})    # cond: the 01:45 ready push names them
            msgs += gm
        except Exception:
            pass
    if not st["seeded"]:                # the first run: what is already there is only recorded, never pushed
        st["seeded"] = True
        msgs = [m for m in msgs if m["key"].startswith("cond:")]
    if len(st["seen"]) > SEEN_KEEP:
        for k in sorted(st["seen"], key=st["seen"].get)[: len(st["seen"]) - SEEN_KEEP]:
            st["seen"].pop(k, None)
    # notify_settings.json (engine/notify.py): a type switched off is dropped (its key stays seen: it never comes later), in
    # quiet hours a trade / ordinary push arrives without sound; PC silent, room low and problems keep ringing
    try:
        from engine import notify
        msgs = notify.apply(msgs, now)
    except Exception:
        pass
    return st, msgs


# ------------------------------------------------------------------------------------------------ the six-line card
def card(snap: dict, cfg: dict | None = None, last: dict | None = None) -> list:
    """[(kind OK|FIX|SKIP|.., label, text)] x6 + the NEXT sentence as the 7th item (kind NEXT)."""
    cfg = cfg or {}
    last = last or {}
    hb, L = _d(snap.get("hb")), _d(snap.get("live"))
    bd = _d(L.get("board"))
    cond = conditions(snap)
    mo = snap.get("market_open")
    rows = []
    # 1 BOTS
    if not snap.get("server"):
        rows.append(("FIX" if mo else "..", "BOTS", "the bot server is not answering" + ("" if mo else " (market closed)")))
    elif not hb:
        rows.append(("SKIP", "BOTS", "the server answers but the bot has not reported yet (give it 5 minutes)"))
    else:
        mode = snap.get("mode") or "?"
        run = bool(hb.get("running"))
        others = []
        for key in ("atlas", "blitz"):
            c = _d(bd.get(key))
            st = str(c.get("status") or "")
            badge = str(c.get("badge") or "paper").upper()
            others.append(f"{BOT_NAME[key]} " + ("not set up" if st in ("not set up", "off", "") else
                                                  {"SIM": "on Sim", "PAPER": "paper", "LIVE": "LIVE"}.get(badge, badge.lower())))
        txt = ("LIT running" if run else "LIT STOPPED") + f" ({'LIVE, armed by you' if mode == 'LIVE' else mode})" + "; " + "; ".join(others)
        if snap.get("hb_age") is not None and snap["hb_age"] > HB_STALE_S:
            rows.append(("FIX" if mo else "..", "BOTS", f"last report {ago(snap['hb_age'])}: {txt}"))
        elif not run:
            rows.append(("FIX" if snap.get("entry_hours") else "SKIP", "BOTS", txt))
        else:
            rows.append(("OK", "BOTS", txt))
    # 2 FEED
    if snap.get("nt") is False:
        rows.append(("FIX" if mo else "..", "FEED", "NinjaTrader is not running" + ("" if mo else " (market closed)")))
    elif "feed_stale" in cond:
        rows.append(("FIX", "FEED", cond["feed_stale"].split(". Re-add")[0]))
    elif snap.get("bar_age") is not None and snap.get("hb_age") is not None and snap["hb_age"] <= HB_STALE_S:
        rows.append(("OK" if mo else "..", "FEED", f"last 1-minute bar {span(snap['bar_age'])} old" + ("" if mo else " (market closed)")))
    elif snap.get("local_feed"):
        lf = snap["local_feed"]
        rows.append(("OK" if lf == "fresh" else ("FIX" if mo else ".."), "FEED", "LE_BarFeed bars fresh" if lf == "fresh" else f"LE_BarFeed: {str(lf)[:90]}"))
    else:
        rows.append(("..", "FEED", "unknown (no report from the bot)"))
    # 3 TRADE
    pos = next(((k, _d(bd.get(k)).get("position")) for k in ("lit", "atlas", "blitz") if isinstance(_d(bd.get(k)).get("position"), dict)), None)
    closed = [t for t in bd.get("trades") or [] if isinstance(t, dict) and not t.get("open")]
    closed.sort(key=lambda t: num(t.get("exit_t")) or num(t.get("entry_t")) or 0, reverse=True)
    if pos:
        p = pos[1]
        rows.append(("OK", "TRADE", f"{BOT_NAME.get(pos[0])} in a trade: {p.get('side')} {p.get('qty') or ''} at {p.get('entry')}, since {et_text(p.get('entry_t'))}"))
    elif closed:
        t = closed[0]
        r = num(t.get("r"))
        rows.append(("OK", "TRADE", f"last: {BOT_NAME.get(t.get('acct'), str(t.get('acct') or '').upper())} {t.get('side') or ''} "
                     f"{t.get('exit') or ''} {signed_money(t.get('usd'))}" + (f" ({r:+.1f}R)" if r is not None else "") + f", {et_text(t.get('exit_t'))}"))
    else:
        rows.append(("..", "TRADE", "no trade on record yet" if hb else "unknown (no report from the bot)"))
    # 4 ROOM (drawdown left)
    parts = []
    for key in ("lit", "atlas", "blitz"):
        c = _d(bd.get(key))
        if num(c.get("room")) is not None:
            parts.append(f"{BOT_NAME[key]} {money(c['room'])} of {money(c.get('mll'))}")
    low = any((num(_d(bd.get(k)).get("room")) or 1e9) < 0.25 * (num(_d(bd.get(k)).get("mll")) or 0) for k in ("lit", "atlas", "blitz"))
    rows.append((("SKIP" if low else "OK") if parts else "..", "ROOM", ("drawdown left: " + ", ".join(parts)) if parts else "unknown (no report from the bot)"))
    # 5 REPORT
    rp = []
    if cfg.get("topic"):
        lp = _d(last.get("alerts_last"))
        rp.append(f"phone alerts on ntfy topic {cfg['topic']}" + (f" (last push {ago(snap['t'] - lp['t'])})" if num(lp.get("t")) else ""))
    if num(last.get("status_t")):
        rp.append(f"site status sent {ago(snap['t'] - int(last['status_t']))}")
    gh = _github_off()
    if gh and snap.get("server") and snap.get("hb_src") == "last" and snap.get("hb_age") is not None and snap["hb_age"] <= HB_STALE_S:
        rp.append("GitHub-free mode set, the running bot still tries GitHub (restart it once when flat)")
    else:
        rp.append("GitHub off" if gh else "GitHub pushes still on (double-click tools/bat/BOTS_BACK.bat)")
    if snap.get("alerts_pc"):
        rp.append("Telegram on")
    if snap.get("alert_bus"):
        rp.append("alerts via Telegram / Discord first (alert bus)")
    if "wp" in snap and not cfg.get("topic") and not _d(snap.get("wp")).get("d") and not snap.get("alert_bus"):     # a real run knows the phones (engine/push.app_block)
        rp.insert(0, "NO PHONE ALERT ROUTE: no Olympus phone and no ntfy alert topic, so trade alerts reach nobody "
                     "(check: python -X utf8 -m engine.alert_check)")
    rep_ok = bool(cfg.get("topic")) and last.get("ok") is not False
    rows.append(("OK" if rep_ok else "SKIP", "REPORT", "; ".join(rp)))
    # 6 NEXT window
    w = _d(_d(bd.get("lit")).get("window"))
    rows.append(("OK" if w.get("text") else "..", "WINDOW", f"LIT {w['text']}" if w.get("text") else "next entry window: weekdays 02:00-15:30 ET"))
    fixes = [r for r in rows if r[0] == "FIX"]
    nxt = {"BOTS": "Double-click tools/bat/BOTS_BACK.bat again; if it stays red, double-click HEALTH_CHECK.bat and send Claude a photo.",
           "FEED": "In NinjaTrader: log in, open the MNQ 5-minute chart, right-click > Indicators > LE_BarFeed > Add.",
           "TRADE": "", "ROOM": "", "REPORT": "", "WINDOW": ""}
    if fixes:
        rows.append(("NEXT", "NEXT", nxt.get(fixes[0][1]) or "Send Claude a photo of this window."))
    elif not cfg.get("topic"):
        rows.append(("NEXT", "NEXT", "Double-click tools/bat/BOTS_BACK.bat once to make your phone alert topic."))
    else:
        if _d(cfg.get("tested")).get("topic") != cfg.get("topic"):     # red team 2026-11-23: an auto-made topic nobody subscribes to
            rows.append(("NEXT", "NEXT", f"Phone: ntfy app -> + -> topic {cfg['topic']} -> Subscribe, then TRADE_HOME.bat > T (test all alerts)."))
        else:
            rows.append(("NEXT", "NEXT", "nothing to do."))
    return rows


def _github_off() -> bool:
    try:
        from engine import nogithub
        return nogithub.active()
    except Exception:
        return False


def card_text(rows) -> str:
    out = []
    for kind, label, text in rows:
        out.append(f"  NEXT: {text}" if kind == "NEXT" else f"  [{kind}] {label:<6} {text}")
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------ one run
def log_line(work, rec):
    try:
        p = os.path.join(work, "report_log.jsonl")
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, separators=(",", ":"), default=str) + "\n")
        with open(p, "r", encoding="utf-8") as fh:
            lines = fh.readlines()
        if len(lines) > LOG_KEEP * 1.2:
            with open(p, "w", encoding="utf-8") as fh:
                fh.writelines(lines[-LOG_KEEP:])
    except Exception:
        pass


LOCK_STALE_S = 600
# night-tasks 2026-11-23: the public status topic showed two full runs every 15 min, 122 s apart (two schedulers). The run
# lock above only stops OVERLAPPING runs; this gap stops a second full run that starts within MIN_GAP_S of the last one's
# start, whoever starts it (the 15-minute task, the server's keeper, a forgotten old task). --force runs anyway.
MIN_GAP_S = 300
RUNS_KEEP = 60


def _starts_path(work: str) -> str:
    return os.path.join(work, "runs.jsonl")


def last_start(work: str) -> dict:
    """The last full run's start {"t", "by", "ppid"} (data/pc_report/runs.jsonl, newest line), {} when none. Never raises."""
    try:
        with open(_starts_path(work), encoding="utf-8") as fh:
            lines = [ln for ln in fh.read().splitlines() if ln.strip()]
        for ln in reversed(lines):
            r = json.loads(ln)
            if r.get("ran"):
                return r
    except Exception:
        pass
    return {}


def note_start(work: str, by: str, ran: bool, now=None, why: str = "") -> None:
    """One line per full-run attempt (who started it: --by task | keeper | ?, and the parent pid), the last RUNS_KEEP kept:
    the PC shows which scheduler is the extra one (tools/task_audit.py lists the tasks)."""
    try:
        p = _starts_path(work)
        rec = {"t": int(now or time.time()), "by": str(by or "?")[:20], "ppid": os.getppid(), "ran": bool(ran)}
        if why:
            rec["why"] = why[:80]
        try:
            with open(p, encoding="utf-8") as fh:
                old = [ln for ln in fh.read().splitlines() if ln.strip()][-(RUNS_KEEP - 1):]
        except OSError:
            old = []
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write("\n".join(old + [json.dumps(rec, separators=(",", ":"))]) + "\n")
        from engine.fsutil import replace as _rep
        _rep(tmp, p)
    except Exception:
        pass


def too_soon(work: str, now=None, gap_s: int = MIN_GAP_S) -> int | None:
    """Seconds since the last full run started when that is under gap_s (= skip this one), else None."""
    t = int(num(last_start(work).get("t")) or 0)
    now = int(now or time.time())
    return (now - t) if t and 0 <= now - t < gap_s else None


POST_KEYS = ("post_fails", "post_err", "post_err_t", "post_ok_t")   # night-pcsilence: the public posts' health (engine/net_watch.py)


def note_post(rec: dict, last: dict, ok: bool, why: str, t) -> None:
    """night-pcsilence 2026-12-15: last.json "t" is written by every run, posted or not, so nothing could tell a run whose posts all
    failed (the PC's network gone 12-14 19:15-22:03 ET) from a good one. ok (one post went) -> post_fails 0 + post_ok_t; a failure ->
    post_fails + 1, post_err (masked, <= 120 chars), post_err_t. engine/net_watch.py reads them. Never raises."""
    try:
        if ok:
            rec["post_fails"], rec["post_ok_t"] = 0, int(t)
            return
        rec["post_fails"] = int(num(_d(last).get("post_fails")) or 0) + 1
        try:
            from engine.deadman import mask
            why = mask(why)
        except Exception:  # noqa: BLE001
            pass
        rec["post_err"], rec["post_err_t"] = str(why or "?")[:120], int(t)
    except Exception:  # noqa: BLE001
        pass


def _int(x):
    v = num(x)
    return int(v) if v is not None else None


def dg_block(snap: dict) -> dict | None:
    """night-pcsilence: the next silence names itself. The core's "dg" (~150-250 B, cut right after pw, never a money line):
    pm / lm = the bot's last poll / LIT ms (engine/live.py health), pa = poll age s, ce = consecutive poll errors, e / et = the bot's
    last error (masked, <= 80) and when, pf / pe / pt = failed posts in a row before this one + the last post error (masked, <= 60)
    + when, ka = seconds since the server's report keeper last ticked, kr = keeper threads revived (engine/report_keeper.py),
    nw = engine/net_watch.tiny (the outage now, or the last one of 24 h: from / back / class / remedies / last remedy),
    a2 = ARGUS v2's state (engine/argus/watchdog.tiny: state letter, since, subsystem, failing beats, entries allowed)."""
    try:
        try:
            from engine.deadman import mask
        except Exception:  # noqa: BLE001
            def mask(x):
                return str(x or "")
        poll = _d(_d(_d(snap.get("hb")).get("health")).get("poll"))
        last = _d(snap.get("dg_last"))
        kp = _d(snap.get("kp"))
        t = int(num(snap.get("t")) or time.time())
        out = {"pm": _int(poll.get("poll_ms")), "lm": _int(poll.get("lit_ms")), "pa": _int(poll.get("age_s")),
               "ce": _int(poll.get("consecutive_errors")) or None,
               "e": mask(poll.get("last_error"))[:80] or None, "et": _int(poll.get("last_error_t")),
               "pf": _int(last.get("post_fails")) or None, "pe": mask(last.get("post_err"))[:60] or None,
               "pt": _int(last.get("post_err_t")),
               "ka": (t - int(num(kp.get("t")))) if num(kp.get("t")) else None, "kr": _int(kp.get("revived")) or None,
               "nw": snap.get("nw") if isinstance(snap.get("nw"), dict) else None,
               "hg": snap.get("hg") if isinstance(snap.get("hg"), str) else None,     # owner 12-15: the last hung run (where)
               "gd": snap.get("gd") if isinstance(snap.get("gd"), dict) else None,    # the report guard's last fix (engine/report_guard)
               "a2": snap.get("a2") if isinstance(snap.get("a2"), dict) else None}
        if not out["e"]:
            out["et"] = None
        if not out["pe"]:
            out["pt"] = None
        out = {k: v for k, v in out.items() if v is not None}
        return out or None
    except Exception:  # noqa: BLE001
        return None


def run_lock(work: str, now=None):
    """One report at a time (the 15-minute task and the bot server's keeper, engine/report_keeper.py, can both start one):
    the lock file's path when taken, None when another run holds it. A lock older than LOCK_STALE_S (a crashed run) is taken over."""
    now = int(now or time.time())
    os.makedirs(work, exist_ok=True)
    p = os.path.join(work, "run.lock")
    for _ in range(2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w") as fh:
                fh.write(str(now))
            _MY_LOCK[0] = p                      # the hang timer frees it (owner 12-15)
            return p
        except FileExistsError:
            try:
                if now - int(os.path.getmtime(p)) <= LOCK_STALE_S:
                    return None
                os.remove(p)
            except OSError:
                return None
        except OSError:
            return None
    return None


def run_unlock(p):
    if p:
        if _MY_LOCK[0] == p:
            _MY_LOCK[0] = None
        try:
            os.remove(p)
        except OSError:
            pass


# ---- HANG TIMER ---- (owner 2026-12-15: "the PC hasn't reported" 12-14 19:15-22:03 and 12-15 from 19:17 ET with the PC on). A run
# that hangs (a file / network / process call that never returns) held run.lock, so every later run - the 15-minute task's, the
# server keeper's 60-s tick - skipped: total silence. Now each run arms a timer: past HANG_S it writes where it hung (every
# thread's stack, data/pc_report/hang.txt; the main thread's last frames in hang.json -> the next core's dg "hg"), frees the lock
# and ends the process, so the next run starts clean (engine/report_guard.py also stops a run that this could not).
_MY_LOCK = [None]
HANG_S = {"full": 270, "tick": 100, "pulse": 100}   # the keeper stops a full run at 300 s, a tick at 120 s
HANG_AFTER_S = 480               # the after-steps of a full run (dead-man, ARGUS, the Windows audit, net watch): the task's limit is 10 min
HANG_JSON = "hang.json"


def hang_frames(text: str, n: int = 4) -> list:
    """The hung MAIN thread's last frames from a faulthandler dump: ["pc_report.py:570 nt_running", ...] (file names only, no
    folders: no user name in a post). The timer's own thread ("Current thread") is skipped. Never raises."""
    import re as _re
    try:
        blocks = _re.split(r"\n(?=(?:Current thread|Thread) 0x)", "\n" + str(text or ""))
        for b in blocks:
            b = b.strip()
            if not b or b.startswith("Current thread"):
                continue
            out = []
            for m in _re.finditer(r'File "([^"]+)", line (\d+) in (\S+)', b):
                base = _re.split(r"[\\\\/]", m.group(1))[-1]
                out.append((base + ":" + m.group(2) + " " + m.group(3))[:60])
                if len(out) >= n:
                    break
            if out:
                return out
    except Exception:  # noqa: BLE001
        pass
    return []


def arm_hang_timer(mode: str, work: str, exit_fn=None, secs=None):
    """Start the hang timer for one run (full / tick / pulse). -> the timer (cancel() at the end), None when off. Never raises."""
    try:
        if str(os.environ.get("LE_PR_HANG", "1")).strip() == "0":
            return None
        import threading as _th

        def fire():
            try:
                import faulthandler
                os.makedirs(work, exist_ok=True)
                p = os.path.join(work, "hang.txt")
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(f"t={int(time.time())} mode={mode} pid={os.getpid()}\n")
                    fh.flush()
                    faulthandler.dump_traceback(file=fh, all_threads=True)
                with open(p, "r", encoding="utf-8", errors="replace") as fh:
                    at = hang_frames(fh.read())
                write_json(os.path.join(work, HANG_JSON), {"t": int(time.time()), "mode": mode, "at": at}, compact=True)
            except Exception:  # noqa: BLE001
                pass
            finally:
                run_unlock(_MY_LOCK[0])
                (exit_fn or os._exit)(4)

        t = _th.Timer(float(secs or HANG_S.get(mode, 270)), fire)
        t.daemon = True
        t.start()
        return t
    except Exception:  # noqa: BLE001
        return None


def hang_tiny(work: str, now=None) -> str | None:
    """The last hang within 24 h for dg "hg": "<min ago>m <mode> <frame> < <frame>" (<= 90 chars), None when none. Never raises."""
    try:
        h = read_json(os.path.join(work, HANG_JSON), {}) or {}
        t = num(h.get("t"))
        now = float(now or time.time())
        if not t or now - t > 86400:
            return None
        return f"{int((now - t) // 60)}m {h.get('mode') or '?'} " + " < ".join(str(x) for x in (h.get("at") or [])[:3])[:80]
    except Exception:  # noqa: BLE001
        return None


_NO_BUS = object()


def _forget(new_state: dict, m: dict) -> None:
    """An alert that did not go: forget it so the next run tries again (conditions keep their state; a trade key is retried)."""
    if m["key"].startswith(("open:", "close:", "fill:", "watch:")):
        for k in m.get("keys") or [m["key"]]:
            new_state["seen"].pop(k, None)
    elif m["key"].startswith("guard:"):
        _d(_d(new_state.get("guard")).get("sent")).pop(m["key"], None)


def _bus_alerts(msgs, rec: dict, snap: dict, new_state: dict):
    """engine/alert_bus (owner 2026-11-21): the report's alerts go Telegram / Discord first (ntfy's private topic and the phone
    app are its fallbacks), so they never use the ntfy room the status posts need. None = the bus is off / not set up: the
    old loop runs, exactly. Waits up to 90 s for the deliveries (this is a 15-minute script, not the trading loop)."""
    try:
        from engine import alert_bus as AB
        if not AB.active():
            return None
    except Exception:  # noqa: BLE001
        return None
    done: dict = {}
    wait_s = 90
    for m in msgs:
        ev = AB.from_report(m)
        if ev.get("more_photos"):
            wait_s = 150                              # red team #45: the 16:20 run waits for the Insta card too (text, summary, card)
        r = AB.send(ev, on_done=lambda res, k=m["key"]: done.__setitem__(k, res))
        if r in ("dup", "sent"):
            done.setdefault(m["key"], {"ok": True, "receipts": {"bus": r}})
    AB.drain(wait_s)
    for m in msgs:
        res = done.get(m["key"]) or {}
        if res.get("ok"):
            rec["sent_n"] = int(rec.get("sent_n") or 0) + 1
            rec["alerts_last"] = {"t": snap["t"], "title": m["title"], "via": ",".join(_d(res.get("receipts")))}
        else:
            rec["errors"].append("alert: the alert bus could not deliver it (data/alert_bus.jsonl)")
            _forget(new_state, m)
    return True


def _app_push(m: dict) -> bool:
    """One report alert to the phone app (Olympus, engine/push.app_send with the PC's own key): True = a phone took it."""
    try:
        from engine import push as _push
        return bool(_push.app_send(_push.report_payload(m)).get("sent"))
    except Exception:  # noqa: BLE001
        return False


def _kind(m: dict) -> str:
    try:
        from engine import notify as _n
        return m.get("kind") or _n.kind_of(m.get("key"))
    except Exception:  # noqa: BLE001
        k = str(m.get("key") or "")
        return "trade_opened" if k.startswith("open:") else "trade_closed" if k.startswith("close:") else "other"


def _trade_alert(m: dict) -> bool:
    """A report alert about a trade's entry or result ("open:<acct>:<t>" / "close:<acct>:<t>"): it goes to ntfy too (2026-11-20)."""
    return _kind(m) in ("trade_opened", "trade_closed")


def _dual_alert(m: dict) -> bool:
    """An alert for BOTH phone routes (engine/notify.dual, 2026-11-20): a trade's entry / result, PASSED / FAILED / LOCKED / payout
    ready / a quiet eval (account_status), room low (when turned on), problems (bot down, NinjaTrader closed, FEED STALE, a fill
    check, a missed entry). Every other alert, "Back to normal" included: the phone app first, ntfy only when no phone took it."""
    try:
        from engine import notify as _n
        return _n.dual(_kind(m), m.get("key"))
    except Exception:  # noqa: BLE001
        return _trade_alert(m)


def _routes_mode() -> str:
    """notify_settings.json trade_routes: "both" (default) | "olympus" | "ntfy" (engine/notify.trade_routes). Never raises."""
    try:
        from engine import notify as _n
        return _n.trade_routes()
    except Exception:  # noqa: BLE001
        return "both"


def _app_had(m: dict) -> bool:
    """The bot's instant path already put this trade alert on the phone app and ntfy did not take it (engine/notify.instant_record
    app_only): the report sends only its ntfy copy (engine/notify.report_copy == "ntfy"). Per account: ATLAS's alert never counts for
    LIT's row on the same bar. The report's one "lit" row is titled the 50K, so only the 50K's own app-only alert earns that copy; an
    extra LIT account's (the 25K #2, the Rapid's LIT lane) makes notify.apply drop the row instead (skeptic 2026-11-20: it came back
    on ntfy as a false "Zlarior 50K opened / closed" with the 50K's day $ and room)."""
    try:
        from engine import notify as _n
        return _n.report_copy(m, kind=_kind(m)) == "ntfy"
    except Exception:  # noqa: BLE001
        return False


def tick_autopilot_kick(root: str = ROOT, now=None, popen=None) -> bool:
    """Start `python -m engine.tickrec autopilot` (ingest the tick recorder / backfill, run the order-flow study at 60 days)
    as its own low-priority process, only while the recorder is enabled and outside 02:00-16:05 ET on weekdays. It never runs
    inside this report, never imports the tick code, and a running autopilot holds its own lock. True = started."""
    try:
        if not bool(_d(read_json(os.path.join(root, "data", "tickrec.json"), {})).get("enabled")):
            return False
        from zoneinfo import ZoneInfo
        et = dt.datetime.fromtimestamp(now if now is not None else now_s(), ZoneInfo("America/New_York"))
        m = et.hour * 60 + et.minute
        if et.weekday() < 5 and 100 <= m < 16 * 60 + 5:     # red team: no start 01:40-02:00 either (it would run into 02:00)
            return False
        lock = os.path.join(root, "data", "tickrec_autopilot.lock")
        if os.path.exists(lock) and time.time() - os.path.getmtime(lock) < 7 * 3600:   # = engine.tickrec.LOCK_STALE_S
            return False
        import subprocess
        kw = {"cwd": root, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
        if os.name == "nt":
            kw["creationflags"] = 0x00004000 | 0x08000000          # BELOW_NORMAL_PRIORITY_CLASS | CREATE_NO_WINDOW
        (popen or subprocess.Popen)([sys.executable, "-m", "engine.tickrec", "autopilot"], **kw)
        return True
    except Exception:  # noqa: BLE001
        return False


def wsbrain_kick(root: str = ROOT, now=None, popen=None) -> bool:
    """day-wsbrain: start `python -m engine.wsbrain build --slot pre|night` (DISPLAY-ONLY brief) once per slot: pre 07:45-09:20 ET
    weekdays, night 17:20-23:30 ET Sun-Fri; its own low-priority process (this report never imports it); skipped when
    data/wsbrain.json already has this slot or a build holds data/wsbrain.lock (< 20 min). LE_WSBRAIN=0 = off. True = started."""
    try:
        if str(os.environ.get("LE_WSBRAIN", "1")).strip() == "0":
            return False
        from zoneinfo import ZoneInfo
        t = now if now is not None else now_s()
        et = dt.datetime.fromtimestamp(t, ZoneInfo("America/New_York"))
        m = et.hour * 60 + et.minute
        if et.weekday() < 5 and 7 * 60 + 45 <= m < 9 * 60 + 20:
            slot, sess = "pre", et.date()
        elif et.weekday() in (6, 0, 1, 2, 3, 4) and 17 * 60 + 20 <= m < 23 * 60 + 30:
            slot, sess = "night", et.date() + dt.timedelta(days=1)
            while sess.weekday() >= 5:
                sess += dt.timedelta(days=1)
        else:
            return False
        key = f"{sess.isoformat()}:{slot}"
        if str(_d(read_json(os.path.join(root, "data", "wsbrain.json"), {})).get("slot_key") or "") == key:
            return False
        lock = os.path.join(root, "data", "wsbrain.lock")
        if os.path.exists(lock) and time.time() - os.path.getmtime(lock) < 20 * 60:
            return False
        import subprocess
        kw = {"cwd": root, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
        if os.name == "nt":
            kw["creationflags"] = 0x00004000 | 0x08000000          # BELOW_NORMAL_PRIORITY_CLASS | CREATE_NO_WINDOW
        (popen or subprocess.Popen)([sys.executable, "-m", "engine.wsbrain", "build", "--slot", slot], **kw)
        return True
    except Exception:  # noqa: BLE001
        return False


def _alert_app(m: dict, app_push, rec: dict, t) -> bool:
    """One report alert to the phone app (run_once): True = a phone took it. Never raises."""
    try:
        ok = bool(app_push(m))
    except Exception:  # noqa: BLE001
        ok = False
    if ok:
        rec["app_sent"] = int(rec.get("app_sent") or 0) + 1
        rec["alerts_last"] = {"t": t, "title": m["title"], "via": "app"}
    return ok


def _alert_ntfy(m: dict, cfg: dict, rec: dict, t, http=None) -> bool:
    """One report alert to the private ntfy topic (run_once): True = ntfy took it; a refusal goes to rec["errors"]."""
    title, body = m["title"], m["body"]
    try:                                              # day-onesentence: the one sentence (engine/msg_style; LE_TG_PRETTY=0 = old words)
        if str(os.environ.get("LE_TG_PRETTY", "1")).strip() != "0":
            from engine import msg_style
            title, body = msg_style.ntfy_parts(*msg_style.lines({"kind": "report", "key": str(m.get("key") or ""),
                                                                 "notify_type": m.get("kind"), "card": m.get("card")}, title, body))
    except Exception:  # noqa: BLE001
        pass
    ok, why = ntfy_post(cfg["ntfy"], cfg["topic"], body, title=title, priority=m.get("priority"), tags=m.get("tags"), http=http)
    if ok:
        rec["alerts_last"] = {"t": t, "title": m["title"]}
    else:
        rec["errors"].append("alert: " + why)
    return ok


# An app-had trade copy (the phone app got it at once, ntfy refused) is retried on ntfy every 15 minutes only while the trade event
# is this recent: after ntfy's day cap a late copy would land hours later, after the reset (skeptic 2026-11-20).
APP_HAD_RETRY_S = 2 * 3600


def run_once(work: str = WORK_DEFAULT, dry: bool = False, http=None, env=None, now=None, root: str = ROOT, port=PORT_DEFAULT,
             feed_problem=None, say=print, feed_path: str | None = None, app_push=None) -> dict:
    """One run. app_push(msg) -> True when the phone app took that alert (tests); None = the real one when this PC has a phone
    (only on a real run: a test's fake http never reaches the PC's own push files)."""
    os.makedirs(work, exist_ok=True)
    cfg = load_cfg(env, feed_path)
    if not dry and http is None:
        tick_autopilot_kick(root)
        wsbrain_kick(root)
    snap = gather(now, root=root, env=env, http=http, port=port, feed_problem=feed_problem, argus_write=not dry)
    probe_window(snap, work)                 # red team D1: the heartbeat vouches for a failed probe ~5 min at most
    if app_push is None and http is None:           # Olympus phone notifications, the real run: the PC's own push key (made once)
        try:                                        # + its phones ride the core post (wp); the alerts go to the phones first
            from engine import push as _push
            snap["wp"] = _push.app_block()
            if _d(snap.get("wp")).get("d"):
                app_push = _app_push
        except Exception:  # noqa: BLE001
            pass
    last = read_json(os.path.join(work, "last.json"), {}) or {}
    rec = {"t": snap["t"], "ok": True, "hb_t": snap.get("hb_t"), "server": snap.get("server"), "problems": sorted(conditions(snap)),
           "status_t": last.get("status_t"), "alerts_last": last.get("alerts_last"), "errors": [],
           # the Launch card (tools/launch_card.report_state) reads only this file: whether alerts go out, never the topic itself
           "alerts_on": bool(cfg["topic"]) and bool(cfg["on"])}
    if "wp" in snap:                                # the routes a trade alert has (2026-11-20): Olympus phones + the private ntfy topic
        rec["alert_routes"] = {"phones": len(_d(snap.get("wp")).get("d") or []), "ntfy": rec["alerts_on"]}
    snap["dg_last"] = last                          # night-pcsilence: the "dg" block reads the last run's post health
    out_full = full(snap)
    status, exts, rot = split3(out_full)
    fp = fingerprint(out_full)
    try:                                    # the trade alerts' account names (engine/mffu_view.push_name, engine/notify.entry_message)
        from engine import mffu_view
        mffu_view.save_names(mffu_view.compact(snap.get("live")), path=os.path.join(work, "names.json"))
    except Exception:
        pass
    posted = ext_n = 0                              # this run's public posts / ext posts (the chart's daily ntfy share counts them)
    for k in ("ext_t", "ext_h", "core_sig", "fp", "ev_t", "tick_t", "ck_s", "ck_t", "x3_n", "x3_t") + LIGHT_KEYS + POST_KEYS:   # the fast ticks' record (fast_tick) is kept
        rec[k] = last.get(k)
    post_try = []                                   # night-pcsilence: (ok, why) of this run's public posts -> post_fails / post_err
    if snap.get("live"):
        write_json(os.path.join(work, "live.json"), snap["live"], compact=True)
    # status -> the public status topic (the site): the ext post(s) first when due, then the core (so since=latest is the core)
    if cfg["status_topic"] and status.get("t"):
        h = ext_hash(exts)
        sig = core_sig(status)
        # day-fastpost: the last core (this task's or a 60-s tick's) is younger than the hour's cadence and nothing a reader acts on
        # changed: no core, no ext this run (the tick posts the next one on time)
        cks = ck_sig(exts)
        ck_moved = ck_urgent(last, cks, snap["t"])                             # f1-srvflag: the phone's server flag flipped
        quiet = core_fresh(last, snap["t"]) and last.get("core_sig") == sig and last.get("fp") == fp and not ck_moved
        due = bool(exts) and not quiet and ext_due(last, h, snap["t"], cks)
        quota = None if dry else ntfy_quota(cfg["ntfy"], http=http)
        rec["ntfy_quota"] = quota
        n3 = int(num(last.get("x3_n")) or 0)          # night-argus: ext posts since the rotating 3rd part last went
        rot_go = due and rot is not None and n3 + 1 >= ROT_EVERY
        send = exts + ([rot] if rot_go else [])
        if rot_go and not dry and (day_used(work, snap["t"]) + len(send) > NTFY_DAY_CAP - TRADE_ALERT_RESERVE or quota_holds(quota, len(send))):
            rot_go, send = False, exts                # the rotating part is the first to wait
        if due and not dry and (day_used(work, snap["t"]) + len(exts) > NTFY_DAY_CAP - TRADE_ALERT_RESERVE or quota_holds(quota, len(exts))):
            due = False                               # the last room of ntfy's day stays for the trade alerts (this file's count OR ntfy's own)
            rec["ext_held"] = "ntfy budget: the last posts of the day are kept for trade alerts"
        for e in send if due else []:
            body = json.dumps(e, separators=(",", ":"), default=str, ensure_ascii=False)
            if dry:
                say(f"[dry] status ext {e.get('part')} ({len(body.encode('utf-8'))} bytes: {', '.join(_d(e.get('x')))}) -> {cfg['ntfy']}/{cfg['status_topic']}")
                continue
            ok, why = ntfy_post(cfg["ntfy"], cfg["status_topic"], _signed(body, real=http is None), priority="min", http=http)
            post_try.append((ok, why))
            if not ok:
                rec["errors"].append("status ext: " + why)
                due = False
                break
            posted += 1
            ext_n += 1
        if due and not dry:
            if ck_moved:
                rec["ck_t"] = snap["t"]
            rec["ext_t"], rec["ext_h"], rec["ck_s"] = snap["t"], h, cks
            rec["x3_n"] = 0 if rot_go else n3 + 1
            if rot_go:
                rec["x3_t"] = snap["t"]
        if num(rec.get("ext_t")):
            status["xt"] = int(rec["ext_t"])         # when the extras last went (readers merge the newest ext with this core)
        # night-botlight: the next scheduled post (the server's 60-s tick keeps the cadence; without the server only this task, 15 min)
        status["nx"] = next_post_s(snap["t"], tick_alive=bool(snap.get("server") or snap.get("server_hb")))
        body = json.dumps(status, separators=(",", ":"), default=str, ensure_ascii=False)
        repeat = not due and quiet                    # night-truth 2026-11-22 (pairs ~2 min apart), day-fastpost: the cadence's core is fresh
        if dry:
            say(f"[dry] status ({len(body.encode('utf-8'))} bytes) -> {cfg['ntfy']}/{cfg['status_topic']}"
                + (" [would be skipped: same state posted inside the cadence]" if repeat else ""))
        elif repeat:                                  # posts came in pairs ~2 min apart) saves ntfy's day
            rec["core_skipped"] = "same state posted inside the cadence"
        else:
            signed = _signed(body, core=True, real=http is None)
            ok, why, tries = post_retry(lambda: ntfy_post(cfg["ntfy"], cfg["status_topic"], signed, priority="min", http=http),
                                        waits=CORE_RETRY_WAITS if http is None else ())
            if tries > 1:
                rec["core_tries"] = tries                 # owner 12-15: the core went on the 2nd-4th try (ntfy refused / no network)
            post_try.append((ok, why))
            if SIGN_STATE.get("why") and SIGN_STATE["why"] != "off (LE_STATUS_SIGN=0)":
                rec["unsigned"] = SIGN_STATE["why"]  # posted all the same; the run record says why it went unsigned
            if ok:
                rec["status_t"], rec["core_sig"], rec["fp"] = snap["t"], sig, fp
                light_mark(rec, status, snap["t"])    # night-botlight: the phone has this light state now
                posted += 1
            else:
                rec["errors"].append("status: " + why)
            if http is None:                          # day-guard2: a key change's hand-over post (status_sign rotate), every 6 h for 14 days
                try:
                    from tools import status_sign as _ss
                    rt = _ss.rotation_due()
                    if rt:
                        ok2, why2 = ntfy_post(cfg["ntfy"], cfg["status_topic"], rt, priority="min")
                        rec["key_handover"] = "posted" if ok2 else why2
                except Exception:  # noqa: BLE001
                    pass
    elif not status.get("t"):
        rec["errors"].append("status: the bot has never reported on this PC (nothing to show)")
    if post_try and not dry:
        note_post(rec, last, any(ok for ok, _ in post_try), next((w for ok, w in post_try if not ok), ""), snap["t"])
    write_json(os.path.join(work, "status.json"), status, compact=True)
    write_json(os.path.join(work, "status_ext.json"), exts, compact=True)
    # alerts -> your private topic
    state = read_json(os.path.join(work, "state.json"), {}) or {}
    new_state, msgs = events(state, snap)
    sent = nposted = 0                              # every delivery / the alert posts that used ntfy's day (the chart's share)
    mode = _routes_mode()
    ntfy_on = bool(cfg["topic"]) and bool(cfg["on"])
    # engine/alert_bus (day-alerts 2026-11-21): set up = Telegram / Discord first (ntfy + the app its fallbacks); off = this loop, exactly
    bus_ok = _bus_alerts(msgs, rec, snap, new_state) if (not dry and http is None and app_push is not _NO_BUS) else None
    for m in (msgs if bus_ok is None else []):
        # 2026-11-20: a trade's entry / result and the important alerts (_dual_alert: PASSED / FAILED / LOCKED / payout ready, room
        # low, problems, PC silent) go to the phone app AND to ntfy (a push service's "accepted" is not proof the phone showed it);
        # every other alert: the phone app first, the ntfy copy only when no phone took it (as before). notify_settings.json
        # trade_routes "olympus" / "ntfy" puts one route first for those too (the other stays the fallback).
        dual = _dual_alert(m)
        both = dual and mode == "both"
        ntfy_first = dual and mode == "ntfy"
        trade = _trade_alert(m)
        had = trade and _app_had(m)                 # the instant path already put this trade on the phone app
        if dry:
            if app_push is not None:
                order = ("ntfy first, else the phone app (Olympus)" if ntfy_first else
                         f"the phone app (Olympus) {'and' if both else 'else'} ntfy")
                say(f"[dry] push -> {order} ({cfg['topic'] or 'no topic'}): {m['title']}: {m['body']}")
            elif ntfy_on:
                say(f"[dry] push -> {cfg['topic']}: {m['title']}: {m['body']}")
            continue
        took = had                                  # the phone app has it (at once, or in this run)
        nt = None                                   # ntfy: True / False, None = not tried
        if ntfy_first:
            nt = _alert_ntfy(m, cfg, rec, snap["t"], http) if ntfy_on else None
            if not nt and not had and app_push is not None:
                took = _alert_app(m, app_push, rec, snap["t"])
                sent += int(took)
        else:
            if not had and app_push is not None:
                took = _alert_app(m, app_push, rec, snap["t"])
                sent += int(took)
            if ntfy_on and (both or not took):
                nt = _alert_ntfy(m, cfg, rec, snap["t"], http)
        if nt:
            sent += 1
            nposted += 1
        if nt is False and (not took or (had and (both or ntfy_first) and snap["t"] - int(num(m.get("ev_t")) or snap["t"]) <= APP_HAD_RETRY_S)):
            # not on ntfy: forget it so the next run tries again (conditions keep their state; a trade key is retried). Once one
            # route took it in this run there is no retry (it would reach the phone app twice); an app-had trade copy is retried for
            # its ntfy copy only, for APP_HAD_RETRY_S
            if m["key"].startswith(("open:", "close:", "fill:", "watch:")):
                for k in m.get("keys") or [m["key"]]:
                    new_state["seen"].pop(k, None)
            elif m["key"].startswith("guard:"):
                _d(_d(new_state.get("guard")).get("sent")).pop(m["key"], None)
    if not dry:
        write_json(os.path.join(work, "state.json"), new_state)
    # the NQ page's live chart (le-bars, its own topic): after the core and the pushes, so it never takes their room; soft, and its
    # own problems stay in rec["bars"] (never in errors: the report itself is fine without it)
    try:
        rec["bars"] = bars_step(work, cfg, snap.get("live") if isinstance(snap.get("live"), dict) else {}, snap["t"],
                                bool(snap.get("market_open")), dry=dry, http=http, say=say, root=root, nt_folder=_nt_folder(root, env),
                                other_posts=0 if dry else posted + nposted, limited=any("rate limit" in str(e) for e in rec["errors"]),
                                feed_path=feed_path, busy_run=ext_n > 0, remaining=(rec.get("ntfy_quota") or {}).get("remaining"))
    except Exception as e:  # noqa: BLE001
        rec["bars"] = {"posted": False, "why": f"chart failed softly: {e.__class__.__name__}"}
    rec.update(sent=sent + int(rec.pop("sent_n", 0) or 0), queued=len(msgs), ok=not rec["errors"])
    if not dry:
        write_json(os.path.join(work, "last.json"), rec)
        log_line(work, {k: rec.get(k) for k in ("t", "ok", "hb_t", "server", "problems", "sent", "errors")})
    rec["card"] = card(snap, cfg, rec)
    return rec


CORE_MIN_GAP_S = 300             # (until day-fastpost: a core with the same core_sig under 5 min old was skipped; now the cadence: core_fresh)


def core_sig(status: dict) -> str:
    """The state a reader acts on in a core post (running, verdict, problems, armed, badges, positions, trades today, account
    status), without the times and the $ that move every minute. Same sig = nothing new for the phone."""
    st = _d(status)
    bd = _d(st.get("board"))
    pc = _d(st.get("pc"))
    rp = _d(st.get("reporter"))
    key = {"run": pc.get("running"), "pos": pc.get("position"), "v": _d(st.get("pc_verdict")).get("code"),
           "srv": rp.get("server"), "nt": rp.get("nt"), "pr": rp.get("problems"), "ar": st.get("ar"),
           "c": [[k, _d(bd.get(k)).get("badge"), _d(bd.get(k)).get("status"), _d(bd.get(k)).get("trades_today"),
                  bool(_d(bd.get(k)).get("position"))] for k in ("lit", "atlas")],
           "a": [[_d(a).get("id"), _d(a).get("badge"), _d(a).get("running"), _d(_d(a).get("eval")).get("status"),
                  bool(_d(a).get("position"))] for a in (st.get("accounts") or [])]}
    if st.get("nt"):                                   # day-nttruth: NinjaTrader's own position per account
        key["ntp"] = _nt_pos(st)
    import hashlib
    return hashlib.sha1(json.dumps(key, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:12]


def count_posts(work: str, now, n: int = 1, kind: str = "pulse") -> None:
    """n more posts of this PC today in data/pc_report/bars.json (days[utc day]["all"] + [kind]): the chart's and the ext's
    daily share (day_used) see them. Never raises."""
    try:
        p = os.path.join(work, BARS_STATE)
        st = read_json(p, {}) or {}
        st = st if isinstance(st, dict) else {}
        days = {k: dict(v) for k, v in _d(st.get("days")).items() if isinstance(v, dict)}
        cnt = days.setdefault(_utc_day(now), {})
        cnt["all"] = int(num(cnt.get("all")) or 0) + int(n)
        cnt[kind] = int(num(cnt.get(kind)) or 0) + int(n)
        st["days"] = days
        write_json(p, st)
    except Exception:  # noqa: BLE001
        pass


# ------------------------------------------------------------------------------------------------ fast posts (day-fastpost 2026-11-30)
# The phone (tools/web_public/nq/nqfeed.js) probes the status topic every 60 s while visible, so a NEW post shows within ~1 minute.
# Before this the PC posted every 15 minutes (3 messages: 2 ext + the core), so a trade opened / closed reached the page up to 15
# minutes late. Now:
#   event     the engine's tick (engine/report_keeper.py runs `pc_report.py --tick` every 60 s) posts the core AT ONCE (+ the ext
#             when its news changed) when a money field changed: fingerprint() = the bot runs / the server answers, every account's
#             armed / on, position side + qty (board cards, the brain glance's bots, the "at" account rows: an entry, an exit, a qty
#             change), today's realized $ (whole dollars). At most one event post per EVENT_GAP_S (60 s); events + the bot server's
#             state pulses (engine/state_pulse.py) share ONE daily count (data/pc_report/pulse.json, EVENT_DAY_MAX messages).
#   cadence   weekdays 09:25-16:10 ET (RTH): the core every 10 min, the ext at most every 44 min; any other hour (overnight, the
#             bots' early session, weekends): the core every 15 min (the phone calls a post older than 20 min stale: pc_feed.js
#             FRESH_S), the ext on news at most every 60 min and refreshed every 90 min (pc_feed.js keeps an ext 2 h: EXT_MAX_S).
#             The ext only rides a core post. A full run (the 15-minute task) skips its core when the last core is younger than the
#             cadence and nothing a reader acts on changed (core_sig + fingerprint): the tick and the task never double up.
#   hard cap  a tick post (event or cadence) is held once this PC counted FAST_DAY_CAP - TRADE_ALERT_RESERVE posts today
#             (day_used: report + chart + pulses + events + instant trade alerts) or ntfy's own count (GET /v1/account) leaves
#             fewer than FAST_RESERVE; the full run's core still goes (the PC's sign of life), as before.
# The day (weekday, UTC day, worst case; day_budget() simulates it, tests/test_fastpost.py):
#   core 41 (RTH 405 min / 10) + 69 (1,035 min / 15) = 110 | ext 2 parts x 26 runs = 52 + the rotating 3rd part on every 3rd
#   ext run (night-argus 2026-12-10: 26 runs -> 8, 9 when the count carries over midnight) = 60-61 | chart 24 | events + pulses 24
#   = 218-219 report posts, + 8 data-feed answers (engine/datafeed.DAILY_CAP) = 226-227 <= FAST_DAY_CAP 230, + 12 kept for trade
#   alerts = 238-239 of ntfy's 250 (was 218 / 230 before the 3rd part). tests.test_fastpost d shows the math. A weekend day: 96 + 48 + 24 + 24 + 8 = 200. (Before: 96 core + ~100 ext measured on the topic
#   2026-11-30 (52 ext messages in 12 h: the ext's news moved on half the runs) + ~20 chart + pulses + answers ~ 225.)
RTH_M = (565, 970)               # 09:25-16:10 ET, Monday-Friday
SCHEDULE = {"rth": {"core": 600, "ext_news": EXT_EVERY_S, "ext_every": EXT_EVERY_S},
            "off": {"core": 900, "ext_news": 3600, "ext_every": 5400}}
TICK_SLACK_S = 30                # a cadence post may go this much early (the 60-s tick / the task's start jitter)
EVENT_GAP_S = 60                 # at most one event post a minute (debounce)
EVENT_DAY_MAX = 24               # event messages + state pulses a UTC day (shared count: engine/state_pulse.DAY_MAX)
FAST_DAY_CAP = 230               # the whole PC's ntfy day the fast posts plan for (ntfy.sh free: NTFY_DAY_CAP 250)
FAST_RESERVE = NTFY_DAY_CAP - FAST_DAY_CAP + TRADE_ALERT_RESERVE   # 32: ntfy's own "remaining" a tick post never goes under
DATAFEED_DAY = 8                 # engine/datafeed.DAILY_CAP: the data channel's answers (same IP)


def post_kind(now) -> str:
    """'rth' (weekday 09:25-16:10 ET) or 'off' (every other hour, weekends too)."""
    try:
        from zoneinfo import ZoneInfo
        t = dt.datetime.fromtimestamp(int(now), ZoneInfo("America/New_York"))
    except Exception:  # noqa: BLE001  (no tzdata: New York winter time)
        t = dt.datetime.fromtimestamp(int(now), dt.timezone.utc) - dt.timedelta(hours=5)
    m = t.hour * 60 + t.minute
    return "rth" if t.weekday() < 5 and RTH_M[0] <= m < RTH_M[1] else "off"


def schedule(now) -> dict:
    return {"kind": post_kind(now), **SCHEDULE[post_kind(now)]}


def _pos2(p):
    p = _d(p)
    if not p:
        return None
    return [str(p.get("side") or p.get("dir") or "")[:1].upper() or None, num(p.get("qty"))]


def _usd0(x):
    v = num(x)
    return None if v is None else int(round(v))


def fingerprint(out: dict) -> str:
    """The money state of one look (full(snap), uncut: the ext cuts never move it): the bot runs, the server answers, every
    account's armed / on, position side + qty, its entries and exits (the "at" rows: entry / exit time, direction, qty), today's
    realized $ in whole dollars. A live $ of an open trade, prices, texts and times never move it."""
    o = _d(out)
    pc, bd = _d(o.get("pc")), _d(o.get("board"))
    key = {"run": bool(pc.get("running")), "pos": bool(pc.get("position")), "srv": _d(o.get("reporter")).get("server"),
           "day": _usd0(o.get("day_pnl")),
           "c": [[k, _pos2(_d(bd.get(k)).get("position")), _usd0(_d(bd.get(k)).get("today_pnl")), _d(bd.get(k)).get("trades_today"),
                  _d(bd.get(k)).get("badge")] for k in ("lit", "atlas", "blitz") if bd.get(k)],
           "acc": [[_d(a).get("id"), _pos2(_d(a).get("position")), _usd0(_d(a).get("today_pnl"))]
                   for a in (o.get("accounts") or []) if isinstance(a, dict)],
           "g": [[b.get("id"), bool(b.get("on")), bool(b.get("armed")), _pos2(b.get("pos")), _usd0(b.get("day"))]
                 for b in (_d(pc.get("glance")).get("bots") or []) if isinstance(b, dict)],
           "at": [[_d(r).get("id"), [list(x[:4]) for x in (_d(r).get("tr") or []) if isinstance(x, list)]]
                  for r in (_d(o.get("at")).get("a") or [])]}
    if o.get("nt"):                                    # day-nttruth: NinjaTrader's own position changed (a hand close at the PC = an event post)
        key["ntp"] = _nt_pos(o)
    import hashlib
    return hashlib.sha1(json.dumps(key, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:12]


def _age(last: dict, key: str, now) -> float:
    t = num(_d(last).get(key))
    return float(now) - float(t) if t else float("inf")


def core_fresh(last: dict, now) -> bool:
    """The last core post is younger than this hour's cadence (minus the tick slack)."""
    return _age(last, "status_t", now) < schedule(now)["core"] - TICK_SLACK_S


def ck_sig(exts) -> str:
    """The PC checklist's srv + need key as the ext carries it ("1|", "0|server", "1|probe"): what the phone's 'needs you' line says."""
    for e in exts or []:
        ck = _d(_d(_d(e).get("x")).get("ck"))
        if ck:
            return f"{ck.get('srv')}|{_d(ck.get('need')).get('k') or ''}"
    return ""


CK_MIN_GAP_S = 900               # red team D1: a srv flip forces the ext at most every 15 min (a flip-flop burned ntfy's day in 77 min)


def ck_urgent(last: dict, cks: str | None, now) -> bool:
    """The checklist's srv (0 <-> 1) changed since the last ext and the last forced ext is CK_MIN_GAP_S old: post the ext now.
    A need-only change (srv the same, e.g. the soft "probe" note) waits for the normal cadence."""
    prev = _d(last).get("ck_s")
    if cks is None or prev is None:
        return False
    if str(cks).split("|")[0] == str(prev).split("|")[0]:
        return False
    return int(now) - int(num(_d(last).get("ck_t")) or 0) >= CK_MIN_GAP_S


def ext_due(last: dict, h: str, now, cks: str | None = None) -> bool:
    """The ext may ride this core post: refreshed every ext_every, or its news changed and ext_news passed (both per hour kind), or
    (f1-srvflag 2026-12-02) the checklist's srv / need changed since the last ext (cks vs last ck_s): a stale "Bot server is down"
    stayed on the phone up to an hour after the server came back."""
    s, a = schedule(now), _age(last, "ext_t", now)
    if ck_urgent(last, cks, now):
        return True
    return a >= s["ext_every"] - TICK_SLACK_S or (h != _d(last).get("ext_h") and a >= s["ext_news"] - TICK_SLACK_S)


def fast_plan(last: dict, fp: str, h: str, now, pulse_st: dict | None = None, used: int = 0, has_ext: bool = True,
              cks: str | None = None, has_rot: bool = False) -> dict:
    """What one tick posts: {"post": bool, "why": "event" | "cadence" | why held, "ext": bool, "rot": bool, "n": messages}. Pure (tests).
    rot (night-argus): the rotating 3rd ext part rides a CADENCE ext post when ROT_EVERY ext posts went without it (never an event
    post: EVENT_DAY_MAX's count stays as it was); it is the first to wait when the day's room is short."""
    from engine import state_pulse as SP
    last, now = _d(last), int(now)
    cadence = not core_fresh(last, now)
    changed = bool(last.get("fp")) and fp != last.get("fp")
    room = FAST_DAY_CAP - TRADE_ALERT_RESERVE - int(used or 0)
    ext_c = bool(has_ext) and ext_due(last, h, now, cks)
    ck_moved = bool(has_ext) and ck_urgent(last, cks, now)   # f1-srvflag: a srv flip, at most every CK_MIN_GAP_S
    if changed:
        ev_ago = now - max(int(num(last.get("ev_t")) or 0), int(num(_d(pulse_st).get("post_t")) or 0))
        n_today = SP.day_count(_d(pulse_st), now)
        held = (f"event debounce: next in {EVENT_GAP_S - ev_ago} s" if ev_ago < EVENT_GAP_S else
                f"{EVENT_DAY_MAX} event posts today (the cadence carries it)" if n_today >= EVENT_DAY_MAX else None)
        if not held:
            ext = bool(has_ext) and (h != last.get("ext_h") or ext_c) and n_today + 1 + EXT_PARTS <= EVENT_DAY_MAX
            n = 1 + (EXT_PARTS if ext else 0)
            if room < n and ext:
                ext, n = False, 1
            if room >= n:
                return {"post": True, "why": "event", "ext": ext, "n": n}
            held = f"{FAST_DAY_CAP - TRADE_ALERT_RESERVE} posts today: the rest of the day is kept"
        if not cadence:
            return {"post": False, "why": held, "ext": False, "n": 0}
    if not cadence and not ck_moved:
        return {"post": False, "why": "nothing new", "ext": False, "n": 0}
    rot = bool(ext_c and has_rot and int(num(last.get("x3_n")) or 0) + 1 >= ROT_EVERY)
    n = 1 + (EXT_PARTS if ext_c else 0) + int(rot)
    if room < n and rot:
        rot, n = False, n - 1
    if room < n and ext_c:
        ext_c, n = False, 1
    if room < n:
        return {"post": False, "why": f"{FAST_DAY_CAP - TRADE_ALERT_RESERVE} posts today: the 15-minute task keeps the core going",
                "ext": False, "rot": False, "n": 0}
    return {"post": True, "why": "cadence" if cadence else "checklist", "ext": ext_c, "rot": rot, "n": n}


def day_budget(day: str = "2026-12-01", tick_s: int = 60) -> dict:
    """The worst-case posts of one weekday UTC day under SCHEDULE (the ext's news changes every time), simulated on the tick:
    {"core", "ext", "bars", "events", "report", "datafeed", "total", "cap", "holds"}."""
    t0 = int(dt.datetime.fromisoformat(day + "T00:00:00+00:00").timestamp())
    last, core = {}, 0
    ext = rot = runs = 0
    for t in range(t0, t0 + 86400, tick_s):
        if core_fresh(last, t):
            continue
        core += 1
        if ext_due(last, "news" + str(t), t):
            runs += 1
            ext += EXT_PARTS
            n3 = int(last.get("x3_n") or 0)
            if n3 + 1 >= ROT_EVERY:                # night-argus: the rotating 3rd part (worst case: something always overflows)
                ext, rot, last["x3_n"] = ext + 1, rot + 1, 0
            else:
                last["x3_n"] = n3 + 1
            last["ext_t"], last["ext_h"] = t, "news" + str(t)
        last["status_t"] = t
    report = core + ext + BARS_DAY_MAX + EVENT_DAY_MAX
    total = report + DATAFEED_DAY
    return {"core": core, "ext": ext, "ext_runs": runs, "rot": rot, "bars": BARS_DAY_MAX, "events": EVENT_DAY_MAX, "report": report,
            "datafeed": DATAFEED_DAY, "total": total, "cap": FAST_DAY_CAP,
            "holds": total <= FAST_DAY_CAP and total + TRADE_ALERT_RESERVE <= NTFY_DAY_CAP}


# ------------------------------------------------------------------------------------------------ the bot light (night-botlight 2026-12-13)
# Owner 2026-12-13 21:40 ET: "I need a way to see at all times whether it's on, not just every hour or every time it checks in". The
# phone's bot light (tools/web_public/renaissance/botlight.js, on every Olympus page) LISTENS to the status topic (ntfy's live stream), so a
# post shows the second it lands. Every core post carries:
#   nx            seconds until this PC's next scheduled post (next_post_s: the cadence above; 900 when only the 15-minute task posts,
#                 i.e. the bot server and its 60-s tick are down): the light turns amber "Late" when nx + 5 min pass with nothing new
#   reporter.nc   NinjaTrader connected (1 / 0, engine/autoresume.nt_connected via pc_checklist.local; absent = unknown)
#   stop          [t, why] on the LAST post of a stopping bot (pulse_once stopping=True: Stop on the dashboard / STOP_BOT.bat, the kill
#                 switch, the bot server shutting down; engine/state_pulse.Pulse.stopping starts it as a detached child)
# Light posts (fast_tick -> light_plan): the light's state (light_sig: bot running, server answers, NinjaTrader open / connected, bars
# stale in the session, every account's on / armed) changed and no event / cadence post carried it: posted once the new state held
# LIGHT_CONFIRM_S (two 60-s ticks: a feed flapping around the 5-minute line never posts), at most one per LIGHT_GAP_S (2 min, any event /
# pulse / light post counts), LIGHT_DAY_MAX a UTC day, INSIDE the shared EVENT_DAY_MAX pool (state_pulse.DAY_MAX); a state the phone
# already got is never posted again (last.json "lsig" = the light state of the last core post that went, whoever sent it).
# Budget (ntfy.sh free: 250 a UTC day per IP): light posts share the 24 event + pulse posts (no new worst case); a stopping post may go
# GASP_DAY_MAX (2) past that pool, at most one per LIGHT_GAP_S: weekday worst case 227 -> 229 <= FAST_DAY_CAP 230, + 12 kept for trade
# alerts = 241 <= 250 (tests/test_botlight_pc.py). Nothing here reads or changes an order, a size, a stop or the arming.
LIGHT_GAP_S = 120                # at most one light post (and one stopping post) per 2 minutes
LIGHT_CONFIRM_S = 50             # a new light state is posted once it held this long (2 ticks)
LIGHT_DAY_MAX = 8                # light posts a UTC day (inside EVENT_DAY_MAX)
GASP_DAY_MAX = 2                 # stopping posts a UTC day past the EVENT_DAY_MAX pool
TASK_EVERY_S = 900               # the 15-minute task (OlympusPCReport): the next post when the bot server's tick is down
LIGHT_KEYS = ("lsig", "lsig_p", "lsig_pt", "light_t", "light_d")   # last.json: the light's record (kept by every writer of last.json)


def next_post_s(now, tick_alive: bool = True) -> int:
    """Seconds from a core post at `now` to the next scheduled one: the first minute at which core_fresh() is over (the cadence of
    THAT minute: an RTH post at 16:05 is next at 16:20, not 16:15), or the 15-minute task's when the 60-s tick is not running."""
    if not tick_alive:
        return TASK_EVERY_S
    now = int(now)
    for k in range(60, TASK_EVERY_S + 60, 60):
        if k >= schedule(now + k)["core"] - TICK_SLACK_S:
            return k
    return TASK_EVERY_S


def light_sig(status: dict) -> dict:
    """What the phone's bot light shows of a core post (status = the core as posted, after split): {run, srv, nt, nc, stale, ar}.
    Small, stable while nothing changes (no times, no $). Pure."""
    st = _d(status)
    rp, pc = _d(st.get("reporter")), _d(st.get("pc"))
    probs = [str(x) for x in (rp.get("problems") or [])]
    ar = {str(k): [int(bool(v[0])), int(bool(v[1]))] for k, v in sorted(_d(st.get("ar")).items()) if isinstance(v, list) and len(v) >= 2}
    return {"run": pc.get("running") if pc.get("running") in (True, False) else None, "srv": rp.get("server"),
            "nt": rp.get("nt") if rp.get("nt") in (True, False) else None, "nc": rp.get("nc"),
            "stale": bool(rp.get("market_open")) and ("feed_stale" in probs or "nt_down" in probs), "ar": ar}


def light_words(old: dict | None, new: dict) -> str:
    """Plain words of a light change (the run record): 'NinjaTrader disconnected; bars stale'."""
    o, n, out = _d(old), _d(new), []
    if o.get("run") != n.get("run"):
        out.append("bot " + ("running" if n.get("run") else "stopped"))
    if o.get("srv") != n.get("srv"):
        out.append("bot server " + ("answers" if n.get("srv") else "down"))
    if o.get("nt") != n.get("nt"):
        out.append("NinjaTrader " + ("open" if n.get("nt") else "closed"))
    if o.get("nc") != n.get("nc"):
        out.append("NinjaTrader " + ("connected" if n.get("nc") else "disconnected" if n.get("nc") == 0 else "connection unknown"))
    if o.get("stale") != n.get("stale"):
        out.append("bars " + ("stale" if n.get("stale") else "fresh"))
    if o.get("ar") != n.get("ar"):
        on = [k for k, v in _d(n.get("ar")).items() if v[0]]
        out.append(f"armed {sum(1 for k in on if _d(n.get('ar'))[k][1])}/{len(on)}")
    return "; ".join(out)[:120] or "no change"


def light_day(last: dict, now) -> int:
    """Light posts this UTC day (last.json light_d = [utc day, n])."""
    d = _d(last).get("light_d")
    return int(d[1]) if isinstance(d, list) and len(d) == 2 and d[0] == _utc_day(now) and num(d[1]) else 0


def light_plan(last: dict, lsig: dict, now, n_today: int = 0, used: int = 0, pulse_t=None) -> dict:
    """Should this tick post the core for the bot light alone? Pure (tests). -> {"post": bool, "why": str, "pend": [sig, t] | None}
    last: last.json (lsig = the light state the phone last got, lsig_p / lsig_pt = a new state waiting for its confirm, light_t /
    ev_t = the last light / event post); n_today = the shared event + pulse count today (state_pulse.day_count); used = day_used();
    pulse_t = the state pulse's last post time. 'pend' = what to keep in last.json (None = clear it)."""
    last, now = _d(last), int(now)
    prev = last.get("lsig")
    if not isinstance(prev, dict):
        return {"post": False, "why": "light: first look (recorded at the next post)", "pend": None}
    if prev == lsig:
        return {"post": False, "why": "light: the phone has this state", "pend": None}
    p, pt = last.get("lsig_p"), int(num(last.get("lsig_pt")) or 0)
    if p != lsig or not pt:
        return {"post": False, "why": "light: a new state, waiting for it to hold", "pend": [lsig, now]}
    pend = [lsig, pt]
    if now - pt < LIGHT_CONFIRM_S:
        return {"post": False, "why": f"light: confirm in {LIGHT_CONFIRM_S - (now - pt)} s", "pend": pend}
    ago = now - max(int(num(last.get("light_t")) or 0), int(num(last.get("ev_t")) or 0), int(num(pulse_t) or 0))
    if ago < LIGHT_GAP_S:
        return {"post": False, "why": f"light: at most one post per {LIGHT_GAP_S // 60} min (next in {LIGHT_GAP_S - ago} s)", "pend": pend}
    if light_day(last, now) >= LIGHT_DAY_MAX:
        return {"post": False, "why": f"light: {LIGHT_DAY_MAX} light posts today (the cadence carries it)", "pend": pend}
    if int(n_today or 0) >= EVENT_DAY_MAX:
        return {"post": False, "why": f"light: {EVENT_DAY_MAX} event posts today (the cadence carries it)", "pend": pend}
    if FAST_DAY_CAP - TRADE_ALERT_RESERVE - int(used or 0) < 1:
        return {"post": False, "why": f"light: {FAST_DAY_CAP - TRADE_ALERT_RESERVE} posts today: the rest of the day is kept", "pend": pend}
    return {"post": True, "why": "light: " + light_words(prev, lsig), "pend": None}


def gasp_plan(pst: dict, now) -> dict:
    """May a stopping post go now? Pure. pst = state_pulse's pulse.json (days = event + pulse counts, gasp_t = the last stopping post,
    gasp_d = [utc day, n]). At most one per LIGHT_GAP_S, GASP_DAY_MAX a day, never past EVENT_DAY_MAX + GASP_DAY_MAX in the shared count."""
    from engine import state_pulse as SP
    pst, now = _d(pst), int(now)
    ago = now - int(num(pst.get("gasp_t")) or 0)
    if ago < LIGHT_GAP_S:
        return {"post": False, "why": f"stopping post: one went {ago} s ago"}
    gd = pst.get("gasp_d")
    n = int(gd[1]) if isinstance(gd, list) and len(gd) == 2 and gd[0] == _utc_day(now) and num(gd[1]) else 0
    if n >= GASP_DAY_MAX:
        return {"post": False, "why": f"stopping post: {GASP_DAY_MAX} today already"}
    if SP.day_count(pst, now) >= SP.DAY_MAX + GASP_DAY_MAX:
        return {"post": False, "why": "stopping post: the day's event posts are spent"}
    return {"post": True, "why": "stopping", "n": n + 1}


def light_mark(rec: dict, status: dict, now) -> None:
    """A core post went: the phone now has this light state (whoever sent it); a waiting state is settled."""
    rec["lsig"] = light_sig(status)
    rec.pop("lsig_p", None)
    rec.pop("lsig_pt", None)


def _post_status(cfg: dict, status: dict, exts: list, with_ext: bool, http=None) -> tuple:
    """The ext part(s) (when with_ext) then the core, as run_once posts them. -> (posted, ext_posted, error or None)."""
    posted = ext_n = 0
    for e in exts if with_ext else []:
        body = json.dumps(e, separators=(",", ":"), default=str, ensure_ascii=False)
        ok, why = ntfy_post(cfg["ntfy"], cfg["status_topic"], _signed(body, real=http is None), priority="min", http=http)
        if not ok:
            return posted, ext_n, "status ext: " + why
        posted += 1
        ext_n += 1
    body = json.dumps(status, separators=(",", ":"), default=str, ensure_ascii=False)
    ok, why = ntfy_post(cfg["ntfy"], cfg["status_topic"], _signed(body, core=True, real=http is None), priority="min", http=http)
    return posted + int(ok), ext_n, (None if ok else "status: " + why)


def fast_tick(work: str = WORK_DEFAULT, dry: bool = False, http=None, env=None, now=None, root: str = ROOT, port=PORT_DEFAULT,
              feed_problem=None, say=print, feed_path: str | None = None) -> dict:
    """One 60-s tick (`--tick`, engine/report_keeper.py): an EVENT post at once when the money state changed (fingerprint), else the
    hour's CADENCE post when due (fast_plan). Only the status topic: no alerts, no chart (the 15-minute run keeps those).
    -> {"post", "why", "posted", "ext", "held"}. Never raises."""
    res = {"post": False, "posted": 0, "ext": 0, "held": None}
    try:
        from engine import state_pulse as SP
        cfg = load_cfg(env, feed_path)
        if not cfg["status_topic"]:
            res["held"] = "no status topic"
            return res
        snap = gather(now, root=root, env=env, http=http, port=port, feed_problem=feed_problem, argus_write=not dry)
        probe_window(snap, work)                 # red team D1: the heartbeat vouches for a failed probe ~5 min at most
        t = snap["t"]
        if http is None:
            try:                                    # the phone app's push set-up rides every core post (as in run_once)
                from engine import push as _push
                snap["wp"] = _push.app_block()
            except Exception:  # noqa: BLE001
                pass
        snap["dg_last"] = read_json(os.path.join(work, "last.json"), {}) or {}   # night-pcsilence: the "dg" block
        out = full(snap)
        status, exts, rot = split3(out)
        if not status.get("t"):
            res["held"] = "the bot has never reported on this PC"
            return res
        last = read_json(os.path.join(work, "last.json"), {}) or {}
        fp, h = fingerprint(out), ext_hash(exts)
        pst = SP.read_state(work)
        cks = ck_sig(exts)
        plan = fast_plan(last, fp, h, t, pst, 0 if dry else day_used(work, t), bool(exts), cks, has_rot=rot is not None)
        if not plan["post"]:                     # night-botlight: the light's state alone (NinjaTrader, bars, armed) may still post
            lp = light_plan(last, light_sig(status), t, SP.day_count(pst, t), 0 if dry else day_used(work, t), _d(pst).get("post_t"))
            res["light"] = lp["why"]
            if lp["post"]:
                plan = {"post": True, "why": "light", "ext": False, "rot": False, "n": 1, "words": lp["why"]}
            elif not dry and [last.get("lsig_p"), last.get("lsig_pt")] != (lp["pend"] or [None, None]):
                cur = read_json(os.path.join(work, "last.json"), {}) or {}
                cur.pop("lsig_p", None)
                cur.pop("lsig_pt", None)
                if lp["pend"]:
                    cur["lsig_p"], cur["lsig_pt"] = lp["pend"]
                write_json(os.path.join(work, "last.json"), cur)
        res.update(post=plan["post"], why=plan["why"])
        if not plan["post"]:
            res["held"] = plan["why"]
            return res
        if not dry:
            q = ntfy_quota(cfg["ntfy"], http=http)
            if q and int(q.get("remaining") or 0) - plan["n"] < FAST_RESERVE:
                res.update(post=False, held=f"ntfy says {q.get('remaining')} posts left today: kept for the full runs and trade alerts")
                return res
        ext_t = t if plan["ext"] else num(last.get("ext_t"))
        if ext_t:
            status["xt"] = int(ext_t)
        status["nx"] = next_post_s(t)            # night-botlight: when the phone may expect the next post (this tick keeps the cadence)
        if dry:
            say(f"[dry] tick: {plan['why']} post ({'core + ext' if plan['ext'] else 'core'}) -> {cfg['ntfy']}/{cfg['status_topic']}")
            return res
        send = exts + ([rot] if plan.get("rot") and rot is not None else [])
        posted, ext_n, err = _post_status(cfg, status, send, plan["ext"], http=http)
        res.update(posted=posted, ext=ext_n)
        if posted:
            count_posts(work, t, posted, plan["why"] if plan["why"] in ("event", "light") else "fast")
        if plan["why"] in ("event", "light") and posted:       # a light post counts in the shared event + pulse pool too
            st = SP.read_state(work)
            for _ in range(posted):
                st = SP.count_one(st, t)
            SP.write_state(st, work)
        if err:
            res["held"] = err
        cur = read_json(os.path.join(work, "last.json"), {}) or {}   # the newest file (a full run may have finished meanwhile)
        if posted or err:
            note_post(cur, cur, bool(posted), err or "", t)   # night-pcsilence: one good post = the network works
        if ext_n == len(send) and plan["ext"]:
            cur.update(ext_t=t, ext_h=h, ck_s=cks, **({"ck_t": t} if ck_urgent(last, cks, t) else {}))
            n3 = int(num(cur.get("x3_n")) or 0)            # night-argus: the rotating 3rd part's count (shared with run_once)
            cur.update(x3_n=0, x3_t=t) if plan.get("rot") and rot is not None else cur.update(x3_n=n3 + 1)
        if not err:
            cur.update(status_t=t, core_sig=core_sig(status), fp=fp, tick_t=t)
            if plan["why"] == "event":
                cur["ev_t"] = t
            if plan["why"] == "light":
                cur.update(light_t=t, light_d=[_utc_day(t), light_day(cur, t) + 1])
            light_mark(cur, status, t)
            write_json(os.path.join(work, "status.json"), status, compact=True)
        write_json(os.path.join(work, "last.json"), cur)
    except Exception as e:  # noqa: BLE001
        res["held"] = f"tick failed softly: {e.__class__.__name__}"
    return res


def pulse_once(work: str = WORK_DEFAULT, why: str = "", dry: bool = False, http=None, env=None, now=None, root: str = ROOT,
               port=PORT_DEFAULT, feed_problem=None, say=print, feed_path: str | None = None, stopping: bool = False) -> dict:
    """A state-change post (engine/state_pulse.py, `--pulse`): ONLY the core status post, at once; no ext, no chart, no alerts
    (the trade alerts go at once from the bot itself), last.json "t" untouched (the 15-minute cadence and the keeper go on as
    before). Held, never sent, when this PC already sent state_pulse.DAY_MAX pulses today or ntfy's day is down to the trade
    alert reserve (this PC's count or ntfy's own). -> {"posted", "held", "bytes"}
    stopping (night-botlight, `--pulse --stopping`): the LAST post of a stopping bot (engine/state_pulse.Pulse.stopping: Stop on the
    dashboard, the kill switch, the server shutting down): the core carries "stop" [t, why] and the phone's light turns red at once;
    gasp_plan's own limits (one per 2 min, GASP_DAY_MAX a day past the shared pool) instead of the pulse's."""
    from engine import state_pulse as SP
    res = {"posted": False, "held": None}
    cfg = load_cfg(env, feed_path)
    if not cfg["status_topic"]:
        res["held"] = "no status topic"
        return res
    t = int(now or time.time())
    pst = SP.read_state(work)
    gp = gasp_plan(pst, t) if stopping else None
    if gp is not None and not gp["post"]:
        res["held"] = gp["why"]
        return res
    if gp is None and SP.day_count(pst, t) >= SP.DAY_MAX:
        res["held"] = f"ntfy budget: {SP.DAY_MAX} pulses today already"
        return res
    if not dry and day_used(work, t) + 1 > NTFY_DAY_CAP - TRADE_ALERT_RESERVE:
        res["held"] = "ntfy budget: the last posts of the day are kept for trade alerts"
        return res
    quota = None if dry else ntfy_quota(cfg["ntfy"], http=http)
    if quota_holds(quota, 0):
        res["held"] = "ntfy budget (ntfy's own count): the last posts of the day are kept for trade alerts"
        return res
    snap = gather(t, root=root, env=env, http=http, port=port, feed_problem=feed_problem, argus_write=not dry)
    probe_window(snap, work)                 # red team D1: the heartbeat vouches for a failed probe ~5 min at most
    snap["pulse"] = snap["t"]
    if stopping:
        snap["stop"] = [t, why or "the bot is stopping"]
    if http is None:
        try:                                        # the phone app's push set-up rides every core post (as in run_once)
            from engine import push as _push
            snap["wp"] = _push.app_block()
        except Exception:  # noqa: BLE001
            pass
    out_full = full(snap)
    status, _exts = split(out_full)
    last = read_json(os.path.join(work, "last.json"), {}) or {}
    if num(last.get("ext_t")):
        status["xt"] = int(last["ext_t"])
    status["nx"] = next_post_s(t, tick_alive=not stopping)   # night-botlight: a stopping server's tick stops too: the task's 15 min
    if not status.get("t"):
        res["held"] = "the bot has never reported on this PC"
        return res
    body = json.dumps(status, separators=(",", ":"), default=str, ensure_ascii=False)
    res["bytes"] = len(body.encode("utf-8"))
    if dry:
        say(f"[dry] pulse status ({res['bytes']} bytes, {why or 'a change'}) -> {cfg['ntfy']}/{cfg['status_topic']}")
        return res
    ok, w = ntfy_post(cfg["ntfy"], cfg["status_topic"], _signed(body, core=True, real=http is None), priority="min", http=http)
    if not ok:
        res["held"] = "status: " + w
        return res
    res["posted"] = True
    SP.write_state({**SP.count_one(SP.read_state(work), t), "post_t": t, "post_why": str(why)[:120],
                    **({"gasp_t": t, "gasp_d": [_utc_day(t), gp["n"]]} if gp else {})}, work)
    count_posts(work, t, 1, "gasp" if gp else "pulse")
    last = read_json(os.path.join(work, "last.json"), {}) or last   # the newest file (a tick may have written it meanwhile)
    last.update(status_t=snap["t"], core_sig=core_sig(status), fp=fingerprint(out_full), pulse_t=snap["t"])   # "t" (the run's time) is kept: the cadence
    light_mark(last, status, t)
    write_json(os.path.join(work, "last.json"), last)
    write_json(os.path.join(work, "status.json"), status, compact=True)
    return res


def send_test(cfg: dict, http=None) -> tuple:
    return ntfy_post(cfg["ntfy"], cfg["topic"], "Reporting is back: this phone gets the bots' alerts from the PC (trade opened / closed, "
                     "FEED STALE, bot down).", title="Bots back: test", priority="default", tags="white_check_mark", http=http,
                     style={"key": "test:ntfy", "kind": "test"})


def after_run(quiet: bool = True) -> None:
    """The soft hooks after a real full run (tests replace this function: they would touch the PC's real data/)."""
    try:                           # the daily digest of low-priority news (engine/alert_bus.digest_flush): once a day from 16:20 ET, silent
        from engine import alert_bus as _ab
        _ab.digest_flush()
    except Exception:
        pass
    try:                           # payout autopilot (engine/payout_autopilot): payout ready after the close, the #5 guard, the Rapid $10k day
        from engine import payout_autopilot as _pa
        _pa.tick()
        try:                       # big-payout 2026-11-26: the Money page's payout tile (engine/payout_engine, read-only plan)
            from engine import payout_engine as _pe
            _pe.write_tile()
        except Exception:
            pass
    except Exception:
        pass
    try:                           # h2-payoutcard: ATLAS funded payout from NinjaTrader's cash (one alert + one Decide card, once)
        from engine import payout_card as _pyc
        _pyc.tick()
    except Exception:
        pass
    try:                           # h2-passprotocol: nothing trades a passed eval (NinjaTrader at the target, the bot not stood down)
        from engine import pass_protocol as _pps
        _pps.tick()
    except Exception:
        pass
    try:                           # night-handcost: what the hand closes cost vs the bot's own stop / target (data/handclose.json, read only)
        from tools import handclose_cost as _hcc
        _hcc.tick()
    except Exception:
        pass
    try:                           # night-shadow: paper-shadow research run, weekdays after 16:30 ET, once a day, detached (read only, never blocks)
        from tools.shadow import run_daily as _shd
        _shd.tick()
    except Exception:
        pass
    try:                           # e2-paydetect: a funded Rapid payout seen as NinjaTrader's cash drop, asked ONCE (YES records it)
        from engine import payout_detect as _pdt
        _pdt.tick()
    except Exception:
        pass
    try:                           # h2-reconcile: snapshot after the close, reconcile after the 18:00 roll, one alert a day when off by > $5
        from engine import nt_recon as _rec
        _rec.tick()
    except Exception:
        pass
    try:                           # fleet manager (engine/fleet_mgr): one alert per account change with the next money move (advice only)
        from engine import fleet_mgr as _fm
        _fm.tick()
    except Exception:
        pass
    try:                           # MFFU rule-change watcher (tools/rules_watch.py): weekdays from 17:05 ET, once a day; alerts only on a real change
        from tools import rules_watch as _rw
        _rw.maybe_run()
    except Exception:
        pass
    try:                           # the auto trade journal (tools/journal_build.py): weekdays from 17:20 ET, once a day, into data/journal/ (gitignored)
        from tools import journal_build as _jb
        _jb.maybe_run()
    except Exception:
        pass
    # the Sunday money report (tools/weekly_money_report.py): once a week, Sunday from 17:00 ET, on your private topic; soft, never stops this run
    try:
        from tools import weekly_money_report as _wmr
        _wmr.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass
    # your day (tools/calendar_sync.py, docs/CONNECT_DAY.md): your calendars -> data/day/day.json every 15 minutes, only once
    # you connected one (tools/bat/CONNECT_DAY.bat); private, read by the phone through the PC's own link; soft, never stops this run
    try:
        from tools import calendar_sync as _cal
        _cal.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass
    # shortcuts to a moved .bat follow it (tools/bat_shortcuts.py, red team 2026-11-23: 42 .bat files went to tools\\bat): once a day
    try:
        from tools import bat_shortcuts as _bs
        _bs.fix()
    except Exception:
        pass
    # the Me hub (tools/me_hub.py, docs/ME_HUB.md): home WiFi / devices / this PC, the Apple Watch days, data/me/me.json for the phone's
    # Me hub (private, the PC's own link only) and its reminders (cards due, dates, car, a new device) on your private topic; soft
    try:
        from tools import me_hub as _me
        _me.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass
    # nightly learning (engine/learn_loop.py, docs/LEARN_LOOP.md): after 17:00 ET on weekdays and at the weekend, once a day, only
    # when flat; a detached below-normal child that backtests + runs queued experiments. Research only, never a live setting; soft
    try:
        from engine import learn_loop as _ll
        _ll.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass
    # Obsidian living sync (tools/obsidian_sync.py, docs/OBSIDIAN_SYNC.md): the bots' day, trades + pictures, research, business,
    # STATE into <vault>/OLYMPUS/Sync, only once you set a vault (data/obsidian_sync.json); at most every 10 min; soft
    try:
        from tools import obsidian_sync as _obs
        _obs.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass
    # ZEUS edge light (tools/edge_pc.py): once a day after 17:00 ET a detached low-priority `tools/edge_health.py --pc` (LIT on the
    # PC's own bars, ~30 s) -> data/edge/tiny.json = the status "eh" above. Research only, never a bot setting; LE_EDGE=0 = off; soft
    try:
        from tools import edge_pc as _ep
        _ep.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass
    # Kalshi rewards PAPER test (tools/kalshi_rewards_paper.py, owner 2026-11-17): keeps one detached low-priority child running
    # (public Kalshi data, GET only, never an order); ledger + public summary in data/kalshi_rewards/; LE_KALSHI_REWARDS=0 = off; soft
    try:
        from tools import kalshi_rewards_paper as _krp
        _krp.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass
    # Kalshi K1 rules PAPER test (tools/kalshi_paper.py: weather lock + NQ hourly model; public data, GET only, never an order);
    # same pattern: one detached child, ledger + public summary in data/kalshi_k1/; LE_KALSHI_K1=0 = off; soft
    try:
        from tools import kalshi_paper as _kp1
        _kp1.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass
    # Kalshi K8 clock bot (engine/kalshi_clock.py + engine/kalshi_live.py): keeps the paper loop running and brings the LIVE
    # loop back after a PC restart ONLY while the owner's typed phrase is on record; OFF by default; never touches the futures bot
    try:
        from engine import kalshi_live as _klv
        _klv.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass
    # self-heal (engine/self_heal.py, docs/SELF_HEAL.md), LAST: it may run pip for a few minutes. At most once an hour the known PC
    # faults get their logged remedy (stale git lock, a file in the update's way, stuck order files, stale pid, missing packages,
    # clock) + the weekly disk clean; one alert only when it could NOT fix something. Never starts, stops, arms or routes the bot; LE_SELF_HEAL=0 = off; soft
    try:
        from engine import self_heal as _sh
        _sh.maybe_run(say=(lambda *_: None) if quiet else print)
    except Exception:
        pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Report the PC bots to the phone without GitHub (ntfy.sh, free).")
    ap.add_argument("--work", default=WORK_DEFAULT)
    ap.add_argument("--port", type=int, default=PORT_DEFAULT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--card", action="store_true")
    ap.add_argument("--setup", action="store_true")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--quiet", action="store_true", help="no card (the scheduled task)")
    ap.add_argument("--again", action="store_true", help="with --test: send the test push again")
    ap.add_argument("--bars", action="store_true", help="only the NQ chart post (le-bars), from the last run's live.json")
    ap.add_argument("--pulse", action="store_true", help="only the core status post, at once (a bot state change: engine/state_pulse.py)")
    ap.add_argument("--tick", action="store_true", help="the 60-s fast tick (engine/report_keeper.py): an event post at once when an "
                    "account's position / $ / armed changed, else the hour's cadence post when due (fast_tick)")
    ap.add_argument("--why", default="", help="with --pulse: what changed (plain words, for the record)")
    ap.add_argument("--stopping", action="store_true", help="with --pulse: the stopping bot's last post (engine/state_pulse.Pulse.stopping): "
                    "the core carries 'stop' and the phone's bot light turns red at once; waits up to 45 s for a busy report run")
    ap.add_argument("--by", default="?", help="who starts this run (task | keeper): logged in data/pc_report/runs.jsonl")
    ap.add_argument("--force", action="store_true", help="run even when the last full run started under 5 min ago")
    a = ap.parse_args(argv)
    if a.pulse:                        # exit 3 = another report run is busy: the pulse tries again after its debounce
        lk = None if a.dry_run else run_lock(a.work)
        for _ in range(15 if a.stopping and not a.dry_run else 0):   # night-botlight: a stopping post has no "next time": wait for the lock
            if lk is not None:
                break
            time.sleep(3)
            lk = run_lock(a.work)
        if not a.dry_run and lk is None:
            return 3
        hang = None if a.dry_run else arm_hang_timer("pulse", a.work)
        try:
            r = pulse_once(work=a.work, why=a.why, dry=a.dry_run, port=a.port, say=(lambda *_: None) if a.quiet else print,
                           stopping=a.stopping)
        finally:
            if hang is not None:
                hang.cancel()
            run_unlock(lk)
        if not a.quiet:
            print("  [OK]  pulse posted" if r.get("posted") else f"  [..]  pulse not posted: {r.get('held')}")
        return 0
    if a.tick:                         # exit 3 = another report run is busy: the next tick tries again
        lk = None if a.dry_run else run_lock(a.work)
        if not a.dry_run and lk is None:
            return 3
        hang = None if a.dry_run else arm_hang_timer("tick", a.work)
        try:
            r = fast_tick(work=a.work, dry=a.dry_run, port=a.port, say=(lambda *_: None) if a.quiet else print)
        finally:
            if hang is not None:
                hang.cancel()
            run_unlock(lk)
        if not a.quiet:
            print(f"  [OK]  tick: {r.get('why')} post sent ({r.get('posted')} messages)" if r.get("posted")
                  else f"  [..]  tick: nothing posted ({r.get('held') or r.get('why')})")
        return 0
    if a.setup or a.test:
        try:
            cfg = ensure_topic()
        except Exception as e:
            print(f"  [FIX] could not save the alert topic: {e.__class__.__name__}: {e}")
            return 0
        print(f"  [OK]  your phone alert topic: {cfg['topic']}   (saved in {cfg['path']}, outside the repo)")
        if a.test:
            if (cfg.get("tested") or {}).get("topic") == cfg["topic"] and not a.again:
                print("  [OK]  test push was sent before for this topic (nothing sent now)")
                return 0
            ok, why = send_test(cfg)
            print("  [OK]  test push sent: it shows on the phone once you subscribed to the topic" if ok else f"  [SKIP] test push not sent: {why}")
            if ok:
                mark_tested(cfg)
        return 0
    if a.card:
        cfg = load_cfg()
        snap = gather(port=a.port)
        print(card_text(card(snap, cfg, read_json(os.path.join(a.work, "last.json"), {}) or {})))
        return 0
    if a.bars:                         # the chart post alone (a cheap 5-minute caller): the same pacing and daily share as a full run
        lk = None if a.dry_run else run_lock(a.work)
        if not a.dry_run and lk is None:
            return 0
        try:
            now = now_s()
            r = bars_step(a.work, load_cfg(), read_json(os.path.join(a.work, "live.json"), {}) or {}, now, market_open(now),
                          dry=a.dry_run, say=(lambda *_: None) if a.quiet else print)
        finally:
            run_unlock(lk)
        if not a.quiet:
            print(f"  [{'OK' if r.get('posted') else '..'}]  NQ chart: " + (f"posted {r.get('n')} bars ({r.get('bytes')} bytes)"
                                                                         if r.get("posted") else r.get("why") or "nothing to do"))
        return 0
    # ---- HALF-DAY BACKSTOP ---- (night-pcfix 2026-12-10, engine/halfday_guard.py): a position open just before a CME half-day halt
    # = ONE loud alert per slot, from OUTSIDE the bot server; alert only, never an order. Before the lock / 5-min gap (a skipped run
    # still looks). Any other day: returns at once, nothing read.
    if not a.dry_run:
        try:
            from engine import halfday_guard as _hdg
            _hdg.maybe_run(by=a.by)
        except Exception:  # noqa: BLE001
            pass
    # ---- END HALF-DAY BACKSTOP ----
    lk = None if a.dry_run else run_lock(a.work)
    if not a.dry_run and lk is None:
        if not a.quiet:
            print("  [OK]  another report run is busy right now (the 15-minute task or the bot server): nothing to do")
        return 0
    if not a.dry_run and not a.force:  # one full run per 5 min whoever starts it (two schedulers posted pairs 122 s apart)
        ago = too_soon(a.work)
        if ago is not None:
            run_unlock(lk)
            note_start(a.work, a.by, False, why=f"the last run started {ago} s ago")
            if not a.quiet:
                print(f"  [OK]  the last report run started {ago} s ago: nothing to do (one run per {MIN_GAP_S // 60} min)")
            return 0
    if not a.dry_run:
        note_start(a.work, a.by, True)
    if not a.dry_run:                  # the real report run: the morning brief may post its one Board event (tools/morning_brief.py)
        os.environ["LE_PC_REPORT"] = "1"
        # zero-setup phone alerts (night-notify 2026-11-22): the private alert topic is made here once per PC (random words +
        # digits, outside the repo), so the fast alarm, readiness and trade alerts have a phone route with NO owner setup
        try:
            if not load_cfg()["topic"]:
                ensure_topic()
        except Exception:
            pass
    hang = None if a.dry_run else arm_hang_timer("full", a.work)     # owner 12-15: a hung run never holds the lock for good
    try:
        rec = run_once(work=a.work, dry=a.dry_run, port=a.port)
        if hang is not None:           # the posts are done: the after-steps (dead-man, ARGUS, audit, net watch) get a longer timer
            hang.cancel()
            hang = arm_hang_timer("after", a.work, secs=HANG_AFTER_S)
        if not a.dry_run and a.by != "keeper":   # day-deadman 2026-12-08: the server stays down -> brought back from here
            try:                       # (engine/deadman.py: flat only, autostart + no STOP; LE_DEADMAN=0 = off). Never from the
                                       # server's own report keeper: that child lives in the server's process tree
                from engine import deadman as _dm
                _dm.maybe_run(server_up=bool(rec.get("server")) or None, say=None if a.quiet else print)
            except Exception:  # noqa: BLE001
                pass
            try:                       # night-argus: the one ARGUS action, OFF by default (data/argus.json): NinjaTrader OPENED when its
                                       # process is gone, bars stale >= 10 min and every account proven flat with no working order;
                                       # with the switch off the same check runs as a shadow ("would open"). Never from the keeper's tick
                from engine import argus as _ag
                ag_res = _ag.maybe_recover(say=None if a.quiet else print)
            except Exception:  # noqa: BLE001
                ag_res = None
            try:                       # night-argus: the READ-ONLY Windows audit (tools/win_audit.py: sleep, update hours, network
                                       # adapter power, disk, time sync, OneDrive), once a day, never 01:50-16:00 ET on a weekday,
                                       # LE_WIN_AUDIT=0 = off; its short line rides reporter.ag "w" from the next post. Changes nothing.
                                       # red team 2026-12-10: not in a run where ARGUS just opened NinjaTrader (the task's 10-min time
                                       # limit stops its process tree: no minutes of PowerShell after the open; the next run audits)
                if not (isinstance(ag_res, dict) and ag_res.get("act") == "open_nt"):
                    from tools import win_audit as _wa
                    _wa.maybe_run(say=None if a.quiet else print)
            except Exception:  # noqa: BLE001
                pass
            try:                       # night-1215 ARGUS v2: one independent look (engine/argus/watchdog.py; the OlympusArgus task looks
                from engine.argus import watchdog as _a2   # every 30 s when installed; this is the fallback). Reads + logs/argus/ only
                _a2.run_once()
            except Exception:  # noqa: BLE001
                pass
            if a.by != "netwatch":     # night-pcsilence: no good post for 20 min -> probe the network + one no-admin remedy
                try:                   # (engine/net_watch.py; the server's keeper calls it itself; never from its own report run)
                    from engine import net_watch as _nw
                    _nw.maybe_run(by=a.by or "task")
                except Exception:  # noqa: BLE001
                    pass
    finally:
        if hang is not None:
            hang.cancel()
        run_unlock(lk)
    if not a.quiet:
        print(card_text(rec["card"]))
        for e in rec.get("errors") or []:
            print(f"  [..] {e}")
    if not a.dry_run:
        after_run(a.quiet)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException as e:                         # the scheduled task never shows a crash
        print("PC report failed softly:", f"{e.__class__.__name__}: {str(e)[:200]}")
        sys.exit(0)
