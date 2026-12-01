"""day-335-ofyear 2026-12-01: the order-flow year reaches the cloud by LAST CALL (engine/ofbackfill: a "bf" ask = a standing
order on the PC, its pages go in the hour before ntfy's own reset, flat only) + OFP2 pages (engine/ofpack varint columns) + the
cloud's harvest of ANY signed page (tools/of_backfill --harvest). In-process fake ntfy (tests.test_of_backfill.Hub), synthetic
days, no network, nothing in data/.
    python -X utf8 -m tests.test_of_lastcall
"""
from __future__ import annotations

import gzip
import json
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"), flush=True)


def _tb():
    import importlib
    return importlib.import_module("tests.test_of_backfill")


# ------------------------------------------------------------------------------------------------ a. why nothing came (the old math)
def diagnosis_checks():
    from engine import ofbackfill as BF
    TB = _tb()
    reset = TB.ts(2026, 12, 1, 18, 19)                          # ntfy.sh said reset_at 23:19 UTC on 2026-12-01
    rows = []
    for hh, used in ((17, 5), (19, 25), (21, 40), (23, 55)):    # an evening ask, the PC at ~8.5 posts an hour
        now = TB.ts(2026, 11, 30, hh, 30)
        q = {"remaining": 250 - used, "used": used, "limit": 250, "reset_at": reset, "att_left": 20_900_000, "att_file": 2_097_152}
        rows.append(BF.budget(now, q, {}, 1_850_000)["pages"])
    check("a. the old way: an evening ask (17:30 / 19:30 / 21:30 / 23:30 ET) = 0 pages every time (MIN_RATE x hours left + 43 >= 250)",
          rows == [0, 0, 0, 0], rows)
    now = reset - 600                                           # 10 min before the reset: ~210 used, 40 left
    q = {"remaining": 40, "used": 210, "limit": 250, "reset_at": reset, "att_left": 20_900_000, "att_file": 2_097_152}
    b_old, b_lc = BF.budget(now, q, {}, 1_850_000), BF.budget(now, q, {}, 1_850_000, lastcall=True)
    check("a. ... even 10 min before the reset with 40 messages unused (lost at the reset): the old math sends 0",
          b_old["pages"] == 0, b_old)
    keep = BF.lc_keep(now, reset, b_lc["math"]["projected"])
    check("a. LAST CALL there: pages = 40 - (12 trade alerts + 1.5 x projection + 3 answers), within DAY_MAX + attachment room",
          b_lc["pages"] == min(40 - keep, BF.MAX_PAGES, (q["att_left"] - BF.STORE_KEEP) // 1_850_000) and b_lc["pages"] >= 9
          and keep == BF.LC_FLOOR + 3 + BF.ANSWER_RESERVE, (b_lc, keep))
    check("a. after them ntfy keeps >= the trade alerts' 12 + the projected posts to the reset",
          q["remaining"] - b_lc["pages"] >= BF.LC_FLOOR + b_lc["math"]["projected"], b_lc["math"])


# ------------------------------------------------------------------------------------------------ b. the last-call budget
def budget_checks():
    from engine import ofbackfill as BF
    TB = _tb()
    reset = TB.ts(2026, 12, 2, 18, 19)
    q = {"remaining": 60, "used": 190, "limit": 250, "reset_at": reset, "att_left": 20_900_000, "att_file": 2_097_152}
    out = BF.budget(reset - 5400, q, {}, 1_850_000, lastcall=True)
    check("b. a last call 90 min before the reset (outside its hour): 0 pages", out["pages"] == 0 and "hour" in out["why"], out)
    out = BF.budget(reset - 30, q, {}, 1_850_000, lastcall=True)
    check("b. never in the last LC_END_S before the reset (clock skew)", out["pages"] == 0, out)
    q = {**q, "remaining": 45}
    b60 = BF.budget(reset - 3000, q, {}, 1_850_000, lastcall=True)
    m = b60["math"]
    check("b. 50 min before: keeps 32 (pc_report's status-tick floor) + 1.5 x projection + 3",
          m["lc_keep"] == BF.LC_KEEP + int(-(-m["projected"] * BF.LC_SAFETY // 1)) + BF.ANSWER_RESERVE
          and q["remaining"] - b60["pages"] >= BF.LC_KEEP + m["projected"], m)
    b10 = BF.budget(reset - 600, q, {}, 1_850_000, lastcall=True)
    check("b. 10 min before: the floor steps down to the trade alerts' 12, more pages", b10["pages"] > b60["pages"]
          and b10["math"]["lc_keep"] < m["lc_keep"], (b10["pages"], b60["pages"]))
    q = {**q, "remaining": 60}
    utc = __import__("datetime").datetime.fromtimestamp(reset - 600, __import__("datetime").timezone.utc).strftime("%Y-%m-%d")
    capd = BF.budget(reset - 600, q, {"bf_sent": [{"utc": utc}] * BF.DAY_MAX}, 1_850_000, lastcall=True)
    check("b. DAY_MAX still binds a last call", capd["pages"] == 0, capd)
    full = BF.budget(reset - 600, {**q, "att_left": 3_000_000}, {}, 1_850_000, lastcall=True)
    check("b. the attachment room (20 MiB in flight) still binds a last call", full["pages"] == 0, full)
    check("b. unknown count -> 0 pages", BF.budget(reset - 600, None, {}, 1_850_000, lastcall=True)["pages"] == 0)
    low = BF.budget(reset - 600, {**q, "remaining": 18}, {}, 1_850_000, lastcall=True)
    check("b. 18 left 10 min before: nothing (the floor + projection + answers need them)", low["pages"] == 0, low)


# ------------------------------------------------------------------------------------------------ c. the order + the hook + the child
def flow_checks(td):
    from engine import datafeed as DF, ofbackfill as BF
    import importlib
    import pandas as pd
    TB = _tb()
    OB = importlib.import_module("tools.of_backfill")
    dp = os.path.join(td, "dp")
    days = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2026-06-01", periods=30)]
    TB.make_days(dp, days)
    one = sum(os.path.getsize(os.path.join(dp, "days", days[0], "of", f)) for f in DF.OF_FILES)
    max_zip = int(one * 3.2)
    reset = TB.ts(2026, 12, 2, 18, 19)                       # Wed: ntfy's day resets 18:19 ET
    hub = TB.Hub(limit=250, used=150, reset_at=reset)
    env = {"LE_DATAFEED_BASE": hub.base, "LE_DATAFEED_TOPIC": "lctest"}
    out = os.path.join(td, "cloud")
    os.makedirs(out)
    import shutil
    for d in days[-4:]:                                      # the cloud holds the 4 newest days already
        shutil.copytree(os.path.join(dp, "days", d, "of"), os.path.join(out, d, "of"))
    w = os.path.join(td, "feed")
    keep = (DF.http, DF.parse_answer, BF.flat_reason)
    keep_env = dict(os.environ)
    flat = {"why": None}
    try:
        DF.http = hub.http
        os.environ.update(env)
        real_parse = keep[1]
        DF.parse_answer = lambda m, now=None, base=None, vk="pinned": real_parse(m, now, base, vk=None)
        BF.flat_reason = lambda root=None: flat["why"]
        # 1. the cloud asks Wed 16:30 ET (after the session); the PC's normal math sends nothing (the day's posts still ahead)
        hub.now = TB.ts(2026, 12, 2, 16, 30)
        OB.ask_and_collect(out, wait_min=0, pages=12, now_fn=lambda: hub.now)
        ran = []

        def spawn_sync(work):
            req = json.load(open(os.path.join(work, "pending.json")))
            ran.append((req, DF.answer(req, hub.now, work=work, env=env, http_fn=hub.http, dp_work=dp, max_zip=max_zip,
                                       sleep=lambda s: setattr(hub, "now", hub.now + s))))
            return 4242
        hub.used = 205                                       # ~16:30 ET: 45 left, the evening's posts still ahead
        orig = BF.answer_bf
        BF.answer_bf = lambda *a, **k: orig(*a, **{**k, "build": lambda: {"made": 0}})
        try:
            DF.maybe_answer(hub.now, env=env, say=lambda *_: None, work=w, spawn_fn=spawn_sync, http_fn=hub.http)
        finally:
            BF.answer_bf = orig
        st = json.load(open(os.path.join(w, "state.json")))
        a0 = ran[0][1] if ran else {}
        check("c. the ask is answered at once by the normal math: 0 pages, no message spent (no room)",
              a0.get("pages") == 0 and hub.used == 205, (a0, hub.used))
        check("c. ... and it is now the PC's standing order (the cloud's bitmap: 4 days held)",
              (st.get("bf_order") or {}).get("id") == ran[0][0]["id"] and len(BF.have_days(st["bf_order"])) == 4, st.get("bf_order"))
        os.remove(os.path.join(w, "running.json")) if os.path.exists(os.path.join(w, "running.json")) else None
        # 2. the hook every 5 min: not due before the hour, not when a position is open, due at 17:30 ET (49 min before the reset)
        st["bf_sample"] = {"t": hub.now, "used": hub.used, "reset_at": reset, "own": 0}
        json.dump(st, open(os.path.join(w, "state.json"), "w"))
        n0 = len(ran)
        hub.now = TB.ts(2026, 12, 2, 17, 5)
        DF.maybe_answer(hub.now, env=env, say=lambda *_: None, work=w, spawn_fn=spawn_sync, http_fn=hub.http)
        check("c. 17:05 ET (74 min before the reset): no last call yet", len(ran) == n0, len(ran))
        hub.now = TB.ts(2026, 12, 2, 18, 0)
        flat["why"] = "an open MNQ leg in data/ninjatrader_state_acctb.json (protected)"
        DF.maybe_answer(hub.now, env=env, say=lambda *_: None, work=w, spawn_fn=spawn_sync, http_fn=hub.http)
        check("c. a position open on ANY account: no last call (fails closed)", len(ran) == n0, len(ran))
        flat["why"] = None
        hub.used = 208                                       # 42 left at 18:00 ET (19 min before the reset): room for 2 pages
        st = json.load(open(os.path.join(w, "state.json")))
        st["bf_sample"] = {"t": hub.now - 60, "used": hub.used, "reset_at": reset, "own": 0}
        json.dump(st, open(os.path.join(w, "state.json"), "w"))
        r = DF.maybe_answer(hub.now, env=env, say=lambda *_: None, work=w, spawn_fn=spawn_sync, http_fn=hub.http)
        req, a1 = ran[-1] if len(ran) > n0 else ({}, {})
        check("c. 18:00 ET, flat, order open: the hook starts the LAST CALL (the order as a 'bf' request, lc)",
              bool(r) and r.get("lc") and req.get("lc") and req.get("id") == ran[0][0]["id"], (r, req))
        pages = [json.loads(m["message"]) for m in hub.msgs if '"what":"bf"' in (m.get("message") or "") and '"page"' in m["message"]]
        sent = sorted(d for p in pages for d in days if p["from"] <= d <= p["to"])
        check("c. the last call sent pages: lc, signed meta fields, ntfy's reset (nr), OFP2, never a day the cloud holds",
              a1.get("pages", 0) == 2 and all(p.get("lc") == 1 and p.get("nr") == reset and p["enc"] == "ofp2" for p in pages)
              and not set(sent) & set(days[-4:]), (a1, [(p.get("page"), p.get("from"), p.get("to")) for p in pages]))
        left = hub.limit - hub.used
        check("c. after the last call ntfy keeps >= the status ticks' 32 + the projected posts (status + alerts never starved)",
              left >= BF.LC_KEEP + 3, left)
        st = json.load(open(os.path.join(w, "state.json")))
        check("c. the order remembers the days it sent", set((st["bf_order"].get("sent") or {}).keys()) == set(sent), st["bf_order"])
        # 3. 5 min later: within LC_GAP_S -> no second child; 12 min later, ntfy count lower -> the child sends nothing, NO held line
        n1, m1 = len(ran), len(hub.msgs)
        hub.now += 300
        DF.maybe_answer(hub.now, env=env, say=lambda *_: None, work=w, spawn_fn=spawn_sync, http_fn=hub.http)
        check("c. a 2nd last call waits LC_GAP_S (10 min)", len(ran) == n1, len(ran))
        hub.now += 420
        hub.used = hub.limit - 16
        st = json.load(open(os.path.join(w, "state.json")))
        st["bf_sample"] = {"t": hub.now - 60, "used": hub.used, "reset_at": reset, "own": 0}
        json.dump(st, open(os.path.join(w, "state.json"), "w"))
        DF.maybe_answer(hub.now, env=env, say=lambda *_: None, work=w, spawn_fn=spawn_sync, http_fn=hub.http)
        check("c. a last call with no room: no page and NO message at all (silence costs nothing)",
              len(ran) == n1 + 1 and ran[-1][1].get("pages") == 0 and len(hub.msgs) == m1, (ran[-1][1], len(hub.msgs) - m1))
        # 4. the next evening (new ntfy day): the rest goes, no day twice
        reset2 = reset + 86400
        hub.reset_at, hub.used, hub.now = reset2, 200, reset2 - 700
        st = json.load(open(os.path.join(w, "state.json")))
        st["bf_sample"] = {"t": hub.now - 60, "used": hub.used, "reset_at": reset2, "own": 0}
        json.dump(st, open(os.path.join(w, "state.json"), "w"))
        DF.maybe_answer(hub.now, env=env, say=lambda *_: None, work=w, spawn_fn=spawn_sync, http_fn=hub.http)
        pages = [json.loads(m["message"]) for m in hub.msgs if '"what":"bf"' in (m.get("message") or "") and '"page"' in m["message"]]
        sent2 = [d for p in pages for d in days if p["from"] <= d <= p["to"]]
        check("c. the next evening's last call sends the REST: every missing day exactly once over the two nights",
              sorted(sent2) == sorted(days[:-4]) and len(sent2) == len(set(sent2)) and len(pages) > 2, (len(sent2), len(days) - 4))
        # 5. the cloud harvests with NO ask (it does not know the order's id): every page still on the topic (< 3 h)
        hub.now += 1800
        before = set(OB.of_days(out))
        r = OB.ask_and_collect(out, wait_min=0, pages=12, now_fn=lambda: hub.now, ask=False)
        after = OB.of_days(out)
        check("c. cloud harvest (no ask): the pages still on ntfy are collected, signed + sha256 checked",
              r["pages"] >= 1 and set(after) - before and r.get("nr") == reset2, (r, len(after)))
        same = all(TB.raw_of(os.path.join(out, d)) == TB.raw_of(os.path.join(dp, "days", d)) for d in set(after) - before)
        check("c. every harvested day = the PC's, byte for byte", same)
        check("c. --status names the last-call window in ET + the harvest deadline", "harvest by" in OB.lastcall_line(r.get("nr")))
        # 6. a new ask replaces the order (the cloud's truth) but keeps the days sent < 3 h ago as sent
        st = json.load(open(os.path.join(w, "state.json")))
        old_sent = dict(st["bf_order"]["sent"])
        newreq = {"id": "bfnew0001", "t": hub.now, "since": "2026-01-01", **BF.have_bitmap(after)}
        BF.adopt(st, newreq, hub.now)
        recent = {d for d, t in old_sent.items() if hub.now - t < BF.ATT_LIFE_S}
        check("c. a newer ask replaces the order; days still on ntfy (< 3 h) stay sent, older ones may go again",
              st["bf_order"]["id"] == "bfnew0001" and set(st["bf_order"]["sent"]) == recent and len(recent) < len(old_sent),
              (len(recent), len(old_sent)))
        check("c. an older ask never replaces a newer order", not BF.adopt(st, {"id": "bfold0001", "t": hub.now - 999}, hub.now))
        st["bf_order"]["t"] = hub.now - BF.ORDER_TTL_S - 1
        check("c. an order older than 8 days is closed (no last call)", BF.lastcall_due(st, hub.now, lambda: None)[0] is False)
        # 7. the cloud's ask fails (its shared ntfy address is out of messages): the harvest still runs
        hub.used = hub.limit
        out3 = os.path.join(td, "cloud3")
        os.makedirs(out3)
        hub.now = reset2 - 300
        r3 = OB.ask_and_collect(out3, wait_min=0, pages=12, now_fn=lambda: hub.now)
        check("c. a failed cloud ask (429) still harvests the pages on the topic", r3.get("ask_failed") and r3["pages"] >= 1
              and OB.of_days(out3), r3)
        # 8. never in the weekday session, even with an order + the hour (a reset at 05:00 ET falls in the session)
        st = json.load(open(os.path.join(w, "state.json")))
        st["bf_order"]["t"] = TB.ts(2026, 12, 3, 4, 0)
        st["bf_sample"] = {"reset_at": TB.ts(2026, 12, 3, 5, 0)}
        st.pop("bf_lc_t", None)
        check("c. never in the weekday session (01:50-16:00 ET)",
              BF.lastcall_due(st, TB.ts(2026, 12, 3, 4, 30), lambda: None) == (False, "the session"))
    finally:
        DF.http, DF.parse_answer, BF.flat_reason = keep
        os.environ.clear()
        os.environ.update(keep_env)


# ------------------------------------------------------------------------------------------------ d. OFP2
def ofp2_checks():
    from engine import ofpack
    rnd = random.Random(11)
    vals = [rnd.choice((0, 1, -1, 127, 128, -129, 2 ** 40, -(2 ** 63), 2 ** 70)) + rnd.randint(-5, 5) for _ in range(3000)]
    check("d. varint round trip (zigzag, negatives, > 64-bit)", ofpack._unvarints(ofpack._varints(vals), len(vals)) == vals)
    rows = ["bar,k,b,a,u"] + [f"{i // 9},{i % 9},{rnd.randint(0, 300)},{rnd.randint(0, 300)},0" for i in range(9000)]
    rows += ["9999,007,1,1,0", "10000,-0,1,1,0"]                              # odd tokens: those columns travel as text
    csv = ("\n".join(rows) + "\n").encode()
    files = {"days/2026-07-01/of/NQ_fp5m.csv.gz": gzip.compress(csv), "days/2026-07-01/of/NQ_meta.json": b'{"v":1}'}
    b2, b1 = ofpack.pack(files), ofpack.pack(files, v=1)
    check("d. OFP2 lossless (odd tokens kept as text), smaller than OFP1, version tags",
          ofpack.contents(b2)["days/2026-07-01/of/NQ_fp5m.csv.gz"] == csv and len(b2) < len(b1)
          and ofpack.version(b2) == 2 and ofpack.version(b1) == 1, (len(b2), len(b1)))
    lv = ["bar,k,b,a,u"]
    for bar in range(900):                                                     # like NQ_fp5m: levels from 0 up inside each bar
        for k in sorted({0, *rnd.sample(range(1, 200), 12)}):
            lv.append(f"{bar},{k},{rnd.randint(0, 300)},{rnd.randint(0, 300)},0")
    meta, streams = ofpack.enc_csv(("\n".join(lv) + "\n").encode(), v2=True)
    check("d. OFP2 picks the cheapest mode per integer column (price levels: delta inside their bar)", meta["k"] == "vvvvv"
          and streams[1][0] == 2 and streams[0][0] == 1, (meta["k"], streams[0][:1], streams[1][:1]))
    bad = bytearray(b2)
    bad[len(bad) // 2] ^= 0x41
    try:
        ofpack.unpack(bytes(bad))
        hit = False
    except ValueError:
        hit = True
    check("d. a damaged OFP2 page is refused", hit)
    for blob, what in ((b"OFP2" + b"\x00" * 40, "garbage after the magic"), (b"OFP3xxxx", "an unknown version")):
        try:
            ofpack.unpack(blob)
            hit = False
        except ValueError:
            hit = True
        check(f"d. {what} is refused", hit)


# ------------------------------------------------------------------------------------------------ e. the store's remote
def remote_checks(td):
    import importlib
    OB = importlib.import_module("tools.of_backfill")
    repo = os.path.join(td, "rr")
    subprocess.run(["git", "init", "-q", repo], check=True)
    check("e. no Olympus remote: the store goes to the Olympus URL (never a clone's other origin)", OB.remote_for(repo) == OB.REMOTE)
    subprocess.run(["git", "-C", repo, "remote", "add", "origin", "https://github.com/someone/old-repo"], check=True)
    subprocess.run(["git", "-C", repo, "remote", "add", "olympus", "https://github.com/dcondax1-wq/olympus"], check=True)
    check("e. the remote whose URL is dcondax1-wq/olympus is used (any case)", OB.remote_for(repo) == "olympus", OB.remote_for(repo))


def rt_checks(td):
    """red team (day-of-year-rt): a last-call child stops under the hook's stale lock; a held line never names a state file."""
    from engine import datafeed as DF, ofbackfill as BF
    import pandas as pd
    TB = _tb()
    dp = os.path.join(td, "rt_dp")
    days = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2026-06-01", periods=6)]
    TB.make_days(dp, days)
    one = sum(os.path.getsize(os.path.join(dp, "days", days[0], "of", f)) for f in DF.OF_FILES)
    check("g. LC_RUN_S < the hook's stale lock (two last-call children never overlap)", BF.LC_RUN_S < DF.STALE_LOCK_S - 60)
    reset = TB.ts(2026, 12, 2, 18, 19)
    hub = TB.Hub(limit=250, used=100, reset_at=reset)
    env = {"LE_DATAFEED_BASE": hub.base, "LE_DATAFEED_TOPIC": "rttest"}
    w = os.path.join(td, "rt_feed")
    os.makedirs(w, exist_ok=True)
    hub.now = reset - 1800
    t = [1000.0]
    req = {"id": "bfrt0001", "since": "2026-01-01", "t": hub.now - 60, "what": "bf", "pages": 12, "lc": True}
    out = BF.answer_bf(req, hub.now, w, env, hub.http, dp, int(one * 3.2), [], sleep=lambda s: t.__setitem__(0, t[0] + s),
                       clock=lambda: (t.__setitem__(0, t[0] + BF.LC_RUN_S + 1), t[0])[1], flat_fn=lambda: None)
    check("g. a last call past LC_RUN_S sends nothing and says why", out.get("pages") == 0 and "time is up" in str(out.get("why")),
          out)
    # a normal ask while an account is open: the public held line says 'not flat', never the account's state file name
    hub2 = TB.Hub(limit=250, used=10, reset_at=TB.ts(2026, 12, 2, 23, 0))
    hub2.now = TB.ts(2026, 12, 2, 20, 0)
    env2 = {"LE_DATAFEED_BASE": hub2.base, "LE_DATAFEED_TOPIC": "rttest2"}
    w2 = os.path.join(td, "rt_feed2")
    os.makedirs(w2, exist_ok=True)
    req2 = {"id": "bfrt0002", "since": "2026-01-01", "t": hub2.now - 60, "what": "bf", "pages": 12}
    BF.answer_bf(req2, hub2.now, w2, env2, hub2.http, dp, int(one * 3.2), [], sleep=lambda s: None, clock=lambda: 0.0,
                 build=lambda: {}, flat_fn=lambda: "an open MNQ leg in data/ninjatrader_state_myacct123.json (filled)")
    held = [m.get("message") or "" for m in hub2.msgs]
    check("g. a held line posted while not flat names no account / state file (local log only)",
          held and any("not flat" in h for h in held) and not any("ninjatrader_state" in h or "myacct123" in h for h in held), held)


def safety_checks():
    users = subprocess.run(["git", "grep", "-l", "ofbackfill\\|ofpack", "--", "engine/live.py", "engine/lit_live.py", "server.py",
                            "engine/ninjatrader.py", "engine/account_b.py", "engine/account_c.py", "engine/blitz.py"],
                           cwd=ROOT, capture_output=True, text=True).stdout.strip()
    check("f. no live-loop file imports the backfill / the pack", users == "", users)
    src = open(os.path.join(ROOT, "engine", "ofbackfill.py"), encoding="utf-8").read()
    check("f. the reserves the brief names are unchanged (MIN_RATE 9, ALERT_RESERVE 40, DAY_MAX 30)",
          "MIN_RATE = 9.0" in src and "ALERT_RESERVE = 40" in src and "DAY_MAX = 30" in src)


def main():
    with tempfile.TemporaryDirectory() as td:
        diagnosis_checks()
        budget_checks()
        flow_checks(td)
        ofp2_checks()
        remote_checks(td)
        rt_checks(td)
        safety_checks()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
