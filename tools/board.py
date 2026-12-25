#!/usr/bin/env python3
"""BOARD for Claude (owner 2026-11-17: "I don't want to keep being a middleman between you and the bot"). docs/BOARD.md.

  python tools/board.py read                 everything a new Claude session needs, under 40 lines: every account (plan, stage,
                                             balance, room, to pass, locked?, last event, source + age), the newest events, owner
                                             notes not answered, what waits on the owner, when the PC last reported (STALE said plainly)
  python tools/board.py read --offline       the same from the repo only (no git fetch, no ntfy)
  python tools/board.py read --json          the board as JSON
  python tools/board.py note "text" [--acct atlas] [--answers all|id,id] [--kind claude_note|plan_changed]
                                             a Claude note in data/board/shared.jsonl (TRACKED): it ships to the bot with the next
                                             update (the PC pulls the repo) and shows on the Board page; --answers marks owner notes done
  python tools/board.py owner "ATLAS 26,946.10 passed" [--acct atlas]
                                             something the owner told Claude in chat, so the bot and the page see it too (marked "via chat")
  python tools/board.py publish [--offline]  rewrite tools/web_public/board/board.json (the published, privacy-safe copy)

Sources: the `heartbeat` branch (git fetch origin heartbeat; heartbeat.json "board" + its time), the public ntfy status feed
(tools/web_public/status_feed.json: the PC's lite live.json, "brd" + the account cards), data/board/shared.jsonl, the plan
tools/web_public/business/accounts.json. Read only, except note / owner / publish, which write only the two files above.
Never trades, arms or routes anything.
PC silent past ntfy's 12-hour cache (day-1218-moneylive: the read fell back to the plan's Nov 17 numbers, $3,807 to pass, while
the PC's last post said $1,544): an account with no PC number in this read shows the PC's LAST REPORT, research/lab/last_report.json
(names, plans and numbers only; kept by tools/money/acct_now.py --save and the money tools, newer numbers only), labelled
"PC last report" with its own time, so the board and the money pages (tools/money/acct_now.py) always show the same numbers.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import board_events as B  # noqa: E402

PUBLISHED = os.path.join(ROOT, "tools", "web_public", "board", "board.json")
STATUS_FEED = os.path.join(ROOT, "tools", "web_public", "status_feed.json")
LAST_REPORT = os.path.join(ROOT, "research", "lab", "last_report.json")   # day-1218-moneylive: the PC's last account numbers
LAST_FIELDS = ("name", "plan", "stage", "balance", "room", "floor", "to_pass", "first_at_min", "payouts_n")
REMOTES = ("origin", "olympus")
CARD_KEY = {"lit": "zlarior", "atlas": "atlas"}            # the PC's board cards -> accounts.json keys (BLITZ stays hidden)
MAX_LINES = 40


# ------------------------------------------------------------------------------------------------ sources
def fetch_hb(remotes=REMOTES) -> dict:
    """The newest heartbeat.json of the heartbeat branch over the remotes. {"present": False, "reason"} when none."""
    from engine import heartbeat
    best = {"present": False, "reason": "no heartbeat branch"}
    for r in remotes:
        try:
            hb = heartbeat.read(cwd=ROOT, remote=r)
        except Exception as e:  # noqa: BLE001
            hb = {"present": False, "reason": f"{e.__class__.__name__}"}
        if hb.get("present") and (not best.get("present") or float(hb.get("t") or 0) > float(best.get("t") or 0)):
            best = {**hb, "remote": r}
    return best


def fetch_lite(get=None) -> dict | None:
    """The newest PC status post (kind le-live) on the public ntfy topic with its ext blocks merged in (brd, mf, ...), or None."""
    try:
        from tools import pc_silent_check as P
        with open(STATUS_FEED, encoding="utf-8") as fh:
            feed = json.load(fh)
        ok, msgs = P.poll(str(feed.get("ntfy") or "https://ntfy.sh").rstrip("/"), str(feed.get("topic") or ""), since="12h", get=get)
    except Exception:  # noqa: BLE001
        return None
    from tools import pc_feed                      # the core post + its newest ext post(s) merged (the old single post as it was)
    from tools import status_sign as S             # day-security 2026-11-20: anyone can post to the public topic
    vk = S.feed_vks(STATUS_FEED)                  # day-guard2: every pinned key ("vk" + "vks"); a signed rotation post adds its new key
    if ok and not vk:
        msgs = only_pc_key(msgs)                   # day-noleak: no pinned vk yet -> the key that signed the PC's posts for hours wins
    KEY_CANDIDATE.clear()
    if ok and vk:
        KEY_CANDIDATE.update(S.candidate(msgs, S.accepted(msgs, vk)) or {})   # the 3-hour window: a new PC key, never trusted alone
    lite = pc_feed.pick(S.filter_msgs(msgs, vk)) if ok else None    # never a future-dated post; with a pinned vk only signed ones
    if isinstance(lite, dict) and vk:
        _SIGNED[id(lite)] = lite                   # kept beside the post, never in it (the post's own keys stay exactly as posted)
    return lite


_SIGNED: dict = {}                                 # posts fetch_lite checked against the pinned vk (held, so an id is never reused)
FOREIGN = {"n": 0, "last_t": None}                 # status posts dropped by only_pc_key (another machine's key), this process
KEY_CANDIDATE: dict = {}                           # status_sign.candidate: no pinned key for 3 h+, one other key steady for 3 h+


PC_KEY_MIN_POSTS, PC_KEY_MIN_SPAN_S = 3, 30 * 60
PC_KEY_WINDOW_S = 3 * 3600


def only_pc_key(msgs) -> list:
    """day-noleak 2026-11-26 (a cloud sandbox posted a real-looking "DISABLED: bot stopped" to the public topic, read as the PC's):
    with no pinned vk, the key that signed the most posts (at least 3, over 30+ min: the PC posts every 15 min for hours) is the
    PC's; a core status post (kind le-live) NOT signed by it (unsigned, as a Linux sandbox posts, or another key) and any post
    signed by another key are dropped and counted in FOREIGN (gather() says so). No such key (an unsigned PC, or a quiet topic) =
    the messages exactly as before. Never raises."""
    try:
        from tools import status_sign as S
        # red team 2026-11-26: count only the newest PC_KEY_WINDOW_S of posts, so a NEW PC key (key file re-made after a reinstall)
        # takes over within ~1.5 h instead of the old key's long history out-voting the real PC for half a day
        ts = [float((m or {}).get("time") or 0) for m in msgs or [] if isinstance(m, dict)]
        newest = max(ts) if ts else 0.0
        cnt = S.svk_counts([m for m in msgs or [] if isinstance(m, dict) and float(m.get("time") or 0) >= newest - PC_KEY_WINDOW_S])
        main = max(cnt.items(), key=lambda kv: kv[1]["n"]) if cnt else None
        if not main or main[1]["n"] < PC_KEY_MIN_POSTS or main[1]["last"] - main[1]["first"] < PC_KEY_MIN_SPAN_S:
            return list(msgs or [])
        keep, drop = [], []
        for m in msgs or []:
            txt = (m or {}).get("message") if isinstance(m, dict) else None
            txt = txt if isinstance(txt, str) else ""
            try:
                kind = (json.loads(txt) or {}).get("kind") if txt.startswith("{") else None
            except (ValueError, AttributeError):
                kind = None
            mine = bool(txt) and S.verify_text(txt, main[0])
            # the core status post (kind le-live) is always signed by the PC (it carries svk): unsigned or another key = not the PC.
            # ext / bars posts may go unsigned when too big: only a post signed by ANOTHER key is dropped there.
            if not mine and (kind == "le-live" or '"sg":"' in txt):
                drop.append(m)
            else:
                keep.append(m)
        if drop:
            FOREIGN["n"] += len(drop)
            FOREIGN["last_t"] = max(float((d or {}).get("time") or 0) for d in drop)
        return keep
    except Exception:  # noqa: BLE001
        return list(msgs or [])


def signed(lite) -> bool:
    return isinstance(lite, dict) and _SIGNED.get(id(lite)) is lite


UNSIGNED = "ntfy-unsigned"
UNSIGNED_NOTE = ("ntfy status feed is NOT signed yet (anyone can post there): its events, owner notes and Decide taps are "
                 "marked [ntfy-unsigned] and not counted as owner notes; act on them only after the owner confirms in chat")


def _unsigned(evs: list) -> list:
    """Events read from an unsigned public post: labelled, and never an open owner note (board_events skips data.via)."""
    out = []
    for e in evs or []:
        e = dict(e)
        e["src"] = UNSIGNED
        e["data"] = {**B._d(e.get("data")), "via": UNSIGNED}
        out.append(e)
    return out


def bot_stopped(lite: dict | None) -> str:
    """'' when the PC's bot runs live; else why its numbers are its paper twin's (pc.running false, or the paper adapter)"""
    pc = B._d(B._d(lite).get("pc"))
    if not pc:
        return ""
    if pc.get("running") is False:
        return "bot stopped: paper numbers"
    return "bot on the paper adapter: paper numbers" if str(pc.get("adapter") or "").lower() == "paper" else ""


def lite_live(lite: dict | None, plan_accounts=None) -> dict:
    """{plan key: {balance, room, floor, to_pass, stage, t, name}} from the PC's live numbers: the board cards (lit, atlas) and
    every PC account of "accounts" (b25k_2 ...). Matched to the plan by the PC id / Name (engine/board_events.plan_key), never
    by plan size (2026-11-18: the new 25K eval had landed on ATLAS's row). A PC account the plan lacks keeps its own row."""
    out = {}
    lite = B._d(lite)
    bd = B._d(lite.get("board"))
    pa = plan_accounts if plan_accounts is not None else B.plan().get("accounts")
    t = B._f(bd.get("data_t")) or B._f(bd.get("t")) or B._f(lite.get("t"))
    for ck, key in CARD_KEY.items():
        c = B._d(bd.get(ck))
        if c and B._f(c.get("balance")) is not None:
            st = str(c.get("status") or "").lower()
            k = B.plan_key(pa, ck, "") or key
            out[k] = {"balance": c.get("balance"), "room": c.get("room"), "floor": c.get("floor"), "to_pass": c.get("to_target"), "t": t,
                      "name": c.get("name"), "plan": c.get("plan"),
                      # e6-minfirst: an absent flag stays None (= min-first until payout #1, engine/mffu_view); the payouts count rides along
                      "first_at_min": B._d(c.get("funded")).get("first_at_min"), "payouts_n": B._d(c.get("funded")).get("payouts_n"),
                      "stage": "funded" if st == "funded" or c.get("stage") == "funded" else "failed" if st in ("failed", "lost") else "eval"}
    at = B._f(lite.get("t")) or t
    for a in lite.get("accounts") or []:
        a = B._d(a)
        if not a.get("id") or a.get("kind") not in ("eval", "funded") or a.get("source") in ("cloud", "pc_blitz") or a.get("id") == "acct_c":
            continue
        e = B._d(a.get("eval"))
        if B._f(e.get("balance")) is None:
            continue
        k = B.plan_key(pa, a.get("id"), a.get("name"))
        lit = B._d(bd.get("lit"))
        if not k and lit and B._f(lit.get("balance")) == B._f(e.get("balance")) and B._f(lit.get("floor")) == B._f(e.get("floor")):
            k = B.plan_key(pa, "lit", "") or CARD_KEY["lit"]     # the bot's main account = the lit card (a plan without "pc" ids)
        k = k or str(a["id"])
        if k in out:                                         # the board card of the same account (same numbers): keep the card
            continue
        st = str(e.get("status") or "").lower()
        out[k] = {"balance": e.get("balance"), "room": e.get("room"), "floor": e.get("floor"), "to_pass": e.get("to_target"),
                  "t": B._f(B._d(a.get("conn")).get("t")) or at, "name": a.get("name"), "plan": a.get("plan"),
                  "stage": "funded" if a.get("kind") == "funded" else "failed" if st == "failed" else "eval"}
    # wave-newaccts 2026-12-02: a trimmed post has no "accounts" (the Rapid EOD 25K and the 25K #2 read PLAN ONLY / blank while
    # they traded): the lifecycle block "life" still has every lane's balance + stage (engine/lifecycle: rapid, rapid2, x:b25k_2),
    # so a new Rapid shows on the Board from its first post. Balance + stage + $ to pass (MFFU 25K +$1,500 / 50K +$3,000).
    # wave-newaccts-rt: engine/lifecycle never drops a row (only `--clear`), so a removed / replaced account keeps its last
    # balance there forever. A post WITH "accounts" already lists every live account: the life block adds nothing (only ghosts).
    # A trimmed post: only the accounts its "mf" block still lists (the PC's current ids), when it has one.
    mf_ids = {str(B._d(r).get("id")) for r in (B._d(lite.get("mf")).get("a") or []) if B._d(r).get("id")}
    tr = trimmed_accounts(lite, pa, at)                  # day-1218-moneylive: the "pr" block's room for the life rows below
    for lk, v in ({} if lite.get("accounts") else B._d(B._d(lite.get("life")).get("acc"))).items():
        v = B._d(v)
        bal = B._f(v.get("bal"))
        pid = str(lk).split(":", 1)[-1]
        if bal is None or pid in ("lit", "atlas", "acct_c", "blitz") or pid.startswith("fleet") or (mf_ids and pid not in mf_ids):
            continue
        k = B.plan_key(pa, pid, v.get("label")) or pid
        if k in out:
            continue
        stg = str(v.get("stage") or "").lower()
        stage = "funded" if stg in ("funded", "payout_ready") else "failed" if stg in ("failed", "lost") else \
            "passed" if stg == "passed" else "eval"
        size = 50000.0 if "50k" in str(v.get("label") or "").lower() else 25000.0 if "25k" in str(v.get("label") or "").lower() else None
        to_pass = 0.0 if stage == "passed" else max(0.0, round(size * 1.06 - bal, 2)) if size and stage == "eval" else None
        # day-1218-moneylive: the life block has no room; the same post's "pr" lines do (Zlarior 25K #2 "floor $457 away": the board
        # read "-" and the money plans replayed the 25K #2 as a fresh $1,000-room eval)
        rm = B._f(B._d(tr.get(k)).get("room")) if stage in ("eval", "funded") and B._d(tr.get(k)).get("stage") == stage else None
        out[k] = {"balance": bal, "room": rm, "floor": round(bal - rm, 2) if rm is not None and stage == "eval" else None,
                  "to_pass": to_pass, "t": at, "name": v.get("label"), "plan": None, "stage": stage}
    for k, v in tr.items():                              # night-payday 12-15: a post with neither "accounts" nor "life"
        if k not in out:
            out[k] = v
    return out


def trimmed_accounts(lite: dict | None, plan_accounts=None, t=None) -> dict:
    """night-payday 2026-12-15: the trimmed status post (no "accounts", no "life") still carries every real account in three small
    blocks: "nt" (NinjaTrader rows [acct, pc id, ..., balance, ...]), "mf" (pc id -> lane name) and "pr" (engine/payout_ready: per lane
    name the room "rm" and $ to pass "ps" / to the next payout "nx"). Before this the board showed only Zlarior + ATLAS (the cards),
    the 25K #2 without numbers and the Rapid EOD 25K as PLAN ONLY while all three traded. {plan key or pc id: live row}; the
    NinjaTrader account number never leaves this function."""
    lite = B._d(lite)
    pa = plan_accounts if plan_accounts is not None else B.plan().get("accounts")
    t = t or B._f(lite.get("t"))
    names = {str(B._d(r).get("id")): str(B._d(r).get("nm") or "") for r in (B._d(lite.get("mf")).get("a") or []) if B._d(r).get("id")}
    pr = {}
    for r in B._d(lite.get("pr")).get("a") or []:
        r = B._d(r)
        if r.get("nm"):
            pr[B._name_tokens(r["nm"])] = r
    out = {}
    for row in B._d(lite.get("nt")).get("a") or []:
        if not isinstance(row, (list, tuple)) or len(row) < 5:
            continue
        pid, bal = str(row[1] or ""), B._f(row[4])
        if not pid or bal is None or pid in ("lit", "acct_c") or "blitz" in pid or pid.startswith("fleet"):
            continue
        name = names.get(pid) or ""
        p = B._d(pr.get(B._name_tokens(name))) if name else {}
        k = B.plan_key(pa, pid, name) or pid
        if k in out:
            continue
        st = str(p.get("s") or "").lower()
        stage = "funded" if st == "funded" or "funded" in name.lower() else "failed" if st in ("failed", "lost") else \
            "passed" if st == "passed" else "eval"
        room = B._f(p.get("rm"))
        out[k] = {"balance": bal, "room": room, "floor": round(bal - room, 2) if room is not None and stage == "eval" else None,
                  "to_pass": B._f(p.get("ps")) if stage == "eval" else None, "t": B._f(B._d(lite.get("nt")).get("t")) or t,
                  "name": name or pid, "plan": plan_of(name), "stage": stage}
    return out


def plan_of(name: str):
    """The MFFU plan a lane name says ("Rapid EOD 25K #2" -> "MFFU Rapid EOD 25K"), so a PC account accounts.json lacks still gets
    MFFU's start / target on the Board (engine/board_events.RULES); None when the name says no size."""
    n = str(name or "").lower()
    size = "50K" if "50k" in n else "25K" if "25k" in n else ""
    if not size:
        return None
    return f"MFFU {'Rapid EOD' if 'rapid' in n else 'Builder'} {size}" + (" (funded)" if "funded" in n else "")


def published() -> dict:
    try:
        with open(PUBLISHED, encoding="utf-8") as fh:
            j = json.load(fh)
        return j if isinstance(j, dict) else {}
    except (OSError, ValueError):
        return {}


def last_report(path: str | None = None, now=None) -> dict | None:
    """day-1218-moneylive: the PC's last reported account numbers (research/lab/last_report.json, save_last_report) ->
    {"t": newest, "rows": {plan key: {name, plan, stage, balance, room, floor, to_pass, ..., "t"}}}, or None (no file, no row,
    unreadable). A row from the future (> 5 min ahead of now) or a hidden bot's is never used."""
    try:
        with open(path or LAST_REPORT, encoding="utf-8") as fh:
            j = json.load(fh)
    except (OSError, ValueError):
        return None
    now = float(now or time.time())
    rows = {}
    for k, r in (B._d(j).get("rows") or {}).items():
        r, t = B._d(r), B._f(B._d(r).get("t"))
        if not k or B._f(r.get("balance")) is None or not t or t > now + 300 or re.search(r"blitz|acct_c", str(k), re.I):
            continue
        rows[str(k)] = {**{f: r[f] for f in LAST_FIELDS if r.get(f) is not None}, "t": t}
    return {"t": max(r["t"] for r in rows.values()), "rows": rows} if rows else None


def save_last_report(board: dict, path: str | None = None) -> dict:
    """Keep a gathered board's PC numbers (rows whose source is the PC: live, its board rows or its last report) in
    research/lab/last_report.json for the hours the PC is silent past ntfy's 12-hour cache. Only when they are NEWER than the
    file's (the whole set is replaced, so an account the PC dropped does not linger). Privacy-safe: names, plans, stages and
    numbers, never an account id, the last 4 digits or a hidden bot. -> {"saved": bool, "t", "n", "why", "path"}"""
    path = path or LAST_REPORT
    rows = {}
    for r in B._d(board).get("accounts") or []:
        r = B._d(r)
        k, t = str(r.get("key") or ""), B._f(r.get("src_t"))
        if not k or not str(r.get("src") or "").startswith("PC") or B._f(r.get("balance")) is None or not t \
                or re.search(r"blitz|acct_c", k + " " + str(r.get("name") or ""), re.I):
            continue
        rows[k] = {**{f: r.get(f) for f in LAST_FIELDS if r.get(f) not in (None, "")}, "t": int(t)}
    out = {"saved": False, "t": max((r["t"] for r in rows.values()), default=None), "n": len(rows), "path": path}
    if B._d(board).get("bot_stopped"):                       # 2026-12-24: a stopped bot can post its paper twin's balance: never keep it
        return {**out, "why": "the bot is stopped (paper numbers): the last real report stays"}
    if not rows:
        return {**out, "why": "no PC numbers in this board"}
    old = last_report(path, now=time.time() + 10 ** 9) or {}
    if (old.get("t") or 0) >= out["t"]:
        return {**out, "why": f"the file already holds the PC's report of {B.et_text(old['t'])} (same or newer)"}
    doc = {"v": 1, "kind": "olympus-last-report", "t": out["t"], "asof": B.et_text(out["t"]),
           "about": "The PC's last reported account numbers (tools/board.py gather), kept for the hours the PC is silent past ntfy's "
                    "12-hour cache: the board and the money pages (tools/money/acct_now.py) show these, labelled 'PC last report'. "
                    "Names, plans and numbers only.",
           "rows": dict(sorted(rows.items()))}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(path + ".tmp", path)
    return {**out, "saved": True, "why": f"kept the PC's report of {B.et_text(out['t'])}"}


def gather(offline: bool = False, hb=None, lite=None, now=None, last=None) -> dict:
    """The board as Claude sees it from the cloud: every source merged, the PC's live numbers when they are the newest.
    last (day-1218-moneylive): the PC's last report for accounts no source of this read has a PC number for. None = read
    research/lab/last_report.json, but only when this call reads its own sources (a caller passing hb / lite gets exactly those);
    False = never; a dict = that report (tests)."""
    own = hb is None and lite is None
    now = int(now or time.time())
    notes = []
    if hb is None:
        hb = {"present": False, "reason": "offline"} if offline else fetch_hb()
    if lite is None and not offline:
        lite = fetch_lite()
    plan_doc = B.plan()
    pcb = B._d(hb.get("board")) if hb.get("present") else {}
    ev_hb = pcb.get("events") or []
    ev_nt, live_nt = B.from_status(B._d(B._d(lite).get("brd")))
    if lite is not None and not signed(lite):
        ev_nt = _unsigned(ev_nt)
        notes.append(UNSIGNED_NOTE)
    if KEY_CANDIDATE.get("vk"):
        notes.append(f"NO pinned key signed a PC post for 3 h+, but key {KEY_CANDIDATE['vk'][:6]}... signed {KEY_CANDIDATE['n']} posts over "
                     f"{(KEY_CANDIDATE['last'] - KEY_CANDIDATE['first']) / 3600:.1f} h: if the owner reinstalled / changed the PC, pin it "
                     f"(python tools/status_sign.py pin {KEY_CANDIDATE['vk'][:12]}, commit, publish); until then its posts are NOT believed")
    if FOREIGN["n"]:
        notes.append(f"ignored {FOREIGN['n']} status post(s) NOT signed by the PC's key (newest "
                     f"{B.et_text(FOREIGN['last_t']) if FOREIGN['last_t'] else '?'}): a sandbox / copy of the repo, NOT the owner's PC")
    live = {}
    for r in pcb.get("accounts") or []:                     # the PC's own rows (its emit()s), as of its heartbeat
        if isinstance(r, dict) and r.get("key") and r.get("src") in ("PC", "PC live") and B._f(r.get("balance")) is not None:
            live[r["key"]] = {**{f: r.get(f) for f in ("balance", "room", "floor", "to_pass")}, "t": r.get("src_t") or hb.get("t")}
    for k, v in live_nt.items():                            # the PC's own board rows (plan + events on the PC): only where no live card
        if k not in live and (B._f(v.get("t")) or 0) >= 0:
            live[k] = {**v, "src": "PC board"}
    stop = bot_stopped(lite)
    if stop:                                                 # finder round 2026-11-20: a stopped bot posts its PAPER twin's numbers (the 50K's
        notes.append(f"{stop}: the PC's account numbers are not used; the last LIVE ones are shown")   # room $1,771 vs the real $1,025)
        for k, v in live.items():
            v["stopped"] = stop
    lite_age = now - (B._f(B._d(lite).get("t")) or 0) if lite else None
    if stop and lite_age is not None and lite_age > B.STALE_S:
        # night-hygiene 2026-12-05: the stopped flag of an OLD post is old news and the plan's balance is the cloud paper twin's ($49,193 vs the
        # last PC-reported $51,927): where no PC live row exists, show the last PC-reported number (its age rides in "t"), STALE flag kept
        for k, v in lite_live(lite, plan_doc.get("accounts")).items():
            if k not in live and v.get("stage") in ("eval", "funded"):
                live[k] = {**v, "src": "PC last report", "stopped": stop}
        notes.append(f"{stop} and the PC's post is {int(lite_age // 60)} min old: accounts without a live row show the last PC-reported balance")
    for k, v in ({} if stop else lite_live(lite, plan_doc.get("accounts"))).items():   # the PC's live account numbers win over both
        if (B._f(v.get("t")) or 0) >= (B._f(B._d(live.get(k)).get("t")) or 0) or B._d(live.get(k)).get("src") == "PC board":
            live[k] = v
    # day-1218-moneylive: past ntfy's 12-hour cache a silent PC left only the plan's numbers (Zlarior "$3,807 to pass" from Nov 17
    # while the PC's last post said $1,544): every account without a PC number here shows the PC's last report, with its own time
    lk = last if isinstance(last, dict) else (last_report(now=now) if last is None and own else None)
    # 2026-12-24: a STOPPED bot's own board rows ("PC board") are its plan file, not the accounts: blank balances (all 5 read "-") or an
    # old one (ATLAS $26,946 "PASSED"). The saved last real report wins over them.
    used = [k for k in sorted(B._d(B._d(lk).get("rows")))
            if k not in live or (stop and live[k].get("src") in ("PC board", "PC last report"))]
    for k in used:
        v = lk["rows"][k]
        live[k] = {**{f: v.get(f) for f in LAST_FIELDS}, "t": v["t"], "src": "PC last report"}
    if used:
        t0 = min(float(lk["rows"][k]["t"]) for k in used)
        notes.append(f"no PC numbers in this read for {len(used)} account(s): they show the PC's last report ({B.et_text(t0)}, "
                     f"{B.ago(now - t0)}; research/lab/last_report.json), not live numbers")
    events = B.merge(published().get("events") or [], ev_hb, ev_nt, B.load(plan_doc=plan_doc))
    hb_t = B._f(hb.get("t")) if hb.get("present") else None
    rep_t = B._f(B._d(B._d(lite).get("reporter")).get("t"))
    lite_t = B._f(B._d(lite).get("t"))
    pc_t = max([x for x in (hb_t, rep_t, lite_t) if x] or [0]) or None
    via = "heartbeat" if pc_t and pc_t == hb_t else ("ntfy" if pc_t else "")
    if not hb.get("present"):
        notes.append(f"heartbeat branch: {hb.get('reason') or 'not read'}")
    if lite is None and not offline:
        notes.append("ntfy status feed: nothing in the last 12 h")
    board = B.public(B.build(events=events, plan_doc=plan_doc, live=live, pc={"t": pc_t, "via": via}, now=now, src="cloud"))
    if stop:
        board["bot_stopped"] = stop
    board["sources"] = {"heartbeat_t": int(hb_t) if hb_t else None, "ntfy_t": int(rep_t or lite_t) if (rep_t or lite_t) else None,
                        "plan_updated": plan_doc.get("updated"), "notes": notes}
    if lite is not None:                                     # night-botlight: the phone's bot light, same rules (tools/pc_feed.light)
        from tools import pc_feed
        board["light"] = pc_feed.light(lite, now)
    return board


# ------------------------------------------------------------------------------------------------ the 40 lines
DECISIONS = os.path.join(ROOT, "tools", "web_public", "business", "decisions.json")


def decide_open(path: str | None = None):
    """Ids of the Decide card's open questions (business/decisions.json, Claude keeps it), or None when the file is missing."""
    try:
        with open(path or DECISIONS, encoding="utf-8") as fh:
            j = json.load(fh)
    except (OSError, ValueError):
        return None
    return [str(d.get("id")) for d in (j.get("items") or []) if isinstance(d, dict) and d.get("status", "open") == "open"]


def todos(path: str | None = None, today: str | None = None):
    """The ONE to-do list (decisions.json "todo", max 5; an item steps off after its "until" day, ET), or None when it has none."""
    try:
        with open(path or DECISIONS, encoding="utf-8") as fh:
            t = json.load(fh).get("todo")
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(t, list):
        return None
    if not today:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        today = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    return [x for x in t if isinstance(x, dict) and x.get("what") and not (x.get("until") and str(x["until"]) < today)][:5]


def todo_text(x: dict) -> str:
    """One to-do as one line: what (by when): the click."""
    return str(x["what"]) + (f" ({x['by']})" if x.get("by") else "") + (f": {x['do']}" if x.get("do") else "")


def lines(board: dict, now=None) -> list:
    now = int(now or time.time())
    pc = B._d(board.get("pc"))
    out = []
    head = f"BOARD {B.et_text(now)} | "
    if pc.get("t"):
        age = now - int(pc["t"])
        head += f"PC last reported {B.et_text(pc['t'])} ({B.ago(age)}, via {pc.get('via') or '?'})"
        head += ": STALE, PC SILENT. Live numbers below are old or from the plan." if age > B.STALE_S else ": fresh"
    elif any(str(r.get("src") or "").startswith("PC") for r in board.get("accounts") or []):
        head += ("PC silent here (no heartbeat, nothing on ntfy in 12 h): STALE, PC SILENT. Accounts show the PC's last report "
                 "(see each source), not live numbers.")
    else:
        head += "PC never reported here: STALE, PC SILENT. Numbers below are the plan / owner-typed only."
    if board.get("bot_stopped"):
        head += f" | {str(board['bot_stopped']).upper()}: not the accounts' truth; the last LIVE numbers are shown"
    out.append(head)
    bl = B._d(board.get("light"))
    if bl.get("text"):                                       # night-botlight: what the pill on every Olympus page shows
        out.append(f"BOT LIGHT [{bl.get('lvl')}] {bl['text']}")
    for n in B._d(board.get("sources")).get("notes") or []:
        out.append("  (" + n + ")")
    out.append("ACCOUNTS  name | plan | stage | balance | room | to pass | source, age | last event")
    for r in board.get("accounts") or []:
        stage = r.get("chip") or r.get("stage")
        if r.get("locked") and stage != "locked":
            stage += " + LOCKED"
        if r.get("plan_only"):
            stage = "PLAN ONLY (" + str(stage) + ", no PC numbers)"
        elif r.get("not_in_plan"):
            stage += " (PC account, not in accounts.json yet)"
        src = r.get("src") or "PLAN"
        if r.get("age_s") is not None:
            src += f", {B.ago(r['age_s'])}"
        last = B._d(r.get("last"))
        lt = f"{B.day_text(last['t'])} {last.get('kind')}: {B.clean(last.get('text'), 60)}" if last.get("t") else "-"
        bal = B.usd(r.get("balance"))
        if "funded" in str(r.get("chip") or r.get("stage") or "").lower():   # MFFU sim-funded starts at $0 (CLAUDE.md): profit = balance;
            # print time only (audit D7): the stored / published row keeps the PC's own number
            from engine.mffu_view import money_view, payout_line
            mv = money_view(r.get("balance"), r.get("floor"), r.get("room"), True, f"{r.get('plan') or ''} {r.get('name') or ''}",
                            first_at_min=r.get("first_at_min"), payouts_n=r.get("payouts_n"))
            if mv.get("balance") is not None:   # e6-minfirst: "First payout: $250 at $1,350 ($467 to go). Then $1,000 at $2,100."
                bal = f"{B.usd(mv['balance'])} (MFFU from $0, floor {B.usd(mv['floor'])}. {payout_line(mv)})"
        out.append(f"  {r.get('name')} | {r.get('plan') or '-'} | {stage} | {bal} | {B.usd(r.get('room'))} | "
                   f"{B.usd(r.get('to_pass'))} | {src} | {lt}")
    evs = [e for e in board.get("events") or [] if e.get("kind") != "balance" or e.get("src") != "bot"][:10]
    out.append(f"NEWEST EVENTS ({len(evs)} shown, newest first)" if evs else "NEWEST EVENTS: none yet")
    for e in evs:
        out.append(f"  {B.et_text(e.get('t'))} {e.get('acct') or 'pc'} {e.get('kind')} [{B.SRC_LABEL.get(e.get('src'), e.get('src'))}]: "
                   f"{B.clean(e.get('text'), 110)}")
    on = board.get("open_notes") or []
    out.append(f"OWNER NOTES NOT ANSWERED: {len(on)}" + (" (answer: python tools/board.py note \"...\" --answers all)" if on else ""))
    for e in on[-5:]:
        out.append(f"  [{e.get('id')}] {B.et_text(e.get('t'))} {e.get('acct') or ''}: {B.clean(e.get('text'), 110)}")
    dec = decide_open()
    if dec is not None:
        out.append(f"DECIDE CARD: {len(dec)} open (tools/web_public/business/decisions.json; a tap arrives above as 'Decide <id>: YES/NO/LATER'; "
                   "apply it by the CLAUDE.md rules, then set its status)" + (": " + ", ".join(dec[:7]) if dec else ""))
    td = todos()
    w = [todo_text(x) for x in td] if td is not None else board.get("waiting") or []
    out.append(f"WAITING ON THE OWNER ({'decisions.json todo' if td is not None else 'accounts.json decisions, plan ' + str(board.get('plan_updated') or '?')}): {len(w)}")
    for x in w[:5]:
        out.append("  - " + B.clean(x, 160))
    return out[:MAX_LINES]


# ------------------------------------------------------------------------------------------------ writes
def _clean_public(text: str) -> str:
    try:
        from tools import site_privacy
        return site_privacy.clean_string(B.clean(text))
    except Exception:  # noqa: BLE001
        return B.clean(text)


def write_note(text: str, kind: str = "claude_note", acct: str = "", answers=None, src: str = "claude", via: str | None = None,
               path: str | None = None, now=None) -> dict | None:
    """Append one note to data/board/shared.jsonl (tracked). Text privacy-cleaned first (it ships with the repo)."""
    data = {}
    if answers:
        data["answers"] = list(answers)
    if via:
        data["via"] = via
    if kind == "owner_note":
        p = B.owner_parse(text, B.plan().get("accounts"))
        acct = acct or p.pop("acct", "")
        p.pop("acct", None)
        data.update(p)
    rec = B.make(kind, acct, _clean_public(text), data or None, src=src, t=now)
    if rec is None:
        return None
    return B.append(rec, path or B.shared_file())


def publish(board: dict, path: str = PUBLISHED) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc = {k: v for k, v in board.items() if k not in ("sources", "light")}   # the light is "now" only (the pill reads ntfy live)
    doc["about"] = "The Board: what the bot, the owner and Claude know. Privacy-safe copy (python tools/board.py publish)."
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The Board: read it, add a Claude note, publish the safe copy.")
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("read")
    r.add_argument("--offline", action="store_true")
    r.add_argument("--json", action="store_true")
    r.add_argument("--no-data-notes", action="store_true", help="print the DATA line but post no Board note for a stale file")
    n = sub.add_parser("note")
    n.add_argument("text")
    n.add_argument("--acct", default="")
    n.add_argument("--answers", default="")
    n.add_argument("--kind", default="claude_note", choices=("claude_note", "plan_changed"))
    n.add_argument("--obsidian-answered", action="store_true", help="also mark the owner's Obsidian phone notes read (tools/obsidian_push.py)")
    o = sub.add_parser("owner")
    o.add_argument("text")
    o.add_argument("--acct", default="")
    p = sub.add_parser("publish")
    p.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    cmd = a.cmd or "read"
    if cmd == "read":
        b = gather(offline=getattr(a, "offline", False))
        dh_line, dh_rows = None, []
        try:                                         # day-brief 2026-11-20: data health (tools/data_health.py)
            from tools import data_health as DH
            dh_rows = DH.check()
            dh_line = DH.line(dh_rows)
            posted = DH.note_stale(dh_rows, write=not getattr(a, "no_data_notes", False))
            if posted and not getattr(a, "no_data_notes", False):
                dh_line += f" (Board note posted for {len(posted)} newly stale file{'s' if len(posted) > 1 else ''})"
            elif not posted and DH.note_fresh(dh_rows, write=not getattr(a, "no_data_notes", False)) and not getattr(a, "no_data_notes", False):
                dh_line += " (Board note: data fresh again, the stale note is cleared)"
        except Exception as e:  # noqa: BLE001
            dh_line = f"DATA  health check failed ({e.__class__.__name__})"
        try:                                         # day-1215-obsidian: the owner's phone notes (tools/obsidian_push.py)
            from tools import obsidian_push as OP
            ob_lines = OP.board_lines(offline=getattr(a, "offline", False))
        except Exception as e:  # noqa: BLE001
            ob_lines = [f"OBSIDIAN  phone notes: check failed ({e.__class__.__name__})"]
        try:                                         # JARVIS Phase 3 (12-20): fix requests sent from the phone (tools/jarvis_inbox.py; UNVERIFIED hints)
            from tools import jarvis_inbox as JI
            jr_lines = JI.board_lines(offline=getattr(a, "offline", False))
        except Exception as e:  # noqa: BLE001
            jr_lines = [f"PHONE REQUESTS  check failed ({e.__class__.__name__})"]
        if getattr(a, "json", False):
            print(json.dumps({**b, "data_health": dh_rows, "obsidian": ob_lines, "phone_requests": jr_lines}, indent=1, ensure_ascii=False))
        else:
            print("\n".join(lines(b) + ([dh_line] if dh_line else []) + ob_lines + jr_lines))
        return 0
    if cmd in ("note", "owner"):
        if cmd == "note":
            ans = None
            if a.answers == "all":
                ans = [e["id"] for e in B.open_notes(B.merge(published().get("events") or [], B.load()))]
            elif a.answers:
                ans = [x.strip() for x in a.answers.split(",") if x.strip()]
            rec = write_note(a.text, kind=a.kind, acct=a.acct, answers=ans)
        else:
            rec = write_note(a.text, kind="owner_note", acct=a.acct, src="owner", via="chat")
        if cmd == "note" and getattr(a, "obsidian_answered", False):
            from tools import obsidian_push as OP
            OP.mark_read()
        if rec is None:
            print("not saved")
            return 1
        path = publish(gather(offline=True))
        print(f"saved {rec['kind']} [{rec['id']}] in {os.path.relpath(B.shared_file(), ROOT)}; board copy {os.path.relpath(path, ROOT)}. "
              "It reaches the bot with the next update (commit + ship).")
        return 0
    if cmd == "publish":
        path = publish(gather(offline=a.offline))
        print("wrote " + os.path.relpath(path, ROOT))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
