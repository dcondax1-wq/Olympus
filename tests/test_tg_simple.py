"""engine/tg_simple.py (night-tgsimple 2026-12-05): Telegram = ONE entry per signal (all accounts), ONE result per signal, the
daily recap, the Friday week result (each a picture + a short caption), the owner's command replies, ONE bot-down-in-a-trade
alarm. Offline: fake HTTP, temp files, no network.

    python -X utf8 -m tests.test_tg_simple        (~10 s)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.pop("LE_TG_SIMPLE", None)

from engine import alert_bus as AB  # noqa: E402
from engine import notify as N  # noqa: E402
from engine import png_chart as PC  # noqa: E402
from engine import tg_simple as TS  # noqa: E402

RES: list = []
TOKEN = "1234567" + "89:" + "AAH" + "x" * 32
CHAT = "987654321"
TOPIC = "olympus-private-" + "q" * 12
SAMPLES = os.environ.get("TG_SIMPLE_SAMPLES", "")


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


class Net:
    def __init__(self, edit_ok=True):
        self.calls, self.n, self.edit_ok = [], 0, edit_ok
        self.lock = threading.Lock()

    def __call__(self, method, url, body, headers, timeout):
        ch = "telegram" if "api.telegram.org" in url else "ntfy"
        with self.lock:
            self.n += 1
            n = self.n
            self.calls.append((ch, url.rsplit("/", 1)[-1], body, dict(headers or {})))
        if ch == "telegram":
            if "editMessage" in url and not self.edit_ok:
                return 400, json.dumps({"ok": False, "description": "message can't be edited"})
            return 200, json.dumps({"ok": True, "result": {"message_id": 700 + n}})
        return 200, json.dumps({"id": f"nt{n}"})

    def tg(self, method=None):
        return [c for c in self.calls if c[0] == "telegram" and (method is None or c[1] == method)]


def caption_of(call) -> str:
    body = call[2]
    if call[3].get("Content-Type", "").startswith("multipart"):
        raw = body.decode("utf-8", "replace")
        m = re.search(r'name="caption"\r\n\r\n(.*?)\r\n--', raw, re.S)
        if m:
            return m.group(1)
        m = re.search(r'name="media"\r\n\r\n(.*?)\r\n--', raw, re.S)
        return json.loads(m.group(1)).get("caption", "") if m else ""
    j = json.loads(body)
    return j.get("text") or j.get("caption") or ""


def png_in(call) -> bool:
    return b"\x89PNG" in call[2]


class Box:
    def __init__(self, edit_ok=True):
        self.dir = tempfile.mkdtemp(prefix="tgs_")
        self.net = Net(edit_ok)
        self.saved = (AB.STATE_PATH, AB.LOG_PATH, AB._HTTP, AB._SLEEP, N.INSTANT_PATH, TS.GATHER_S, TS._NOW, TS.RESULT_WAIT_S)
        AB.STATE_PATH = os.path.join(self.dir, "data", "alert_bus_sent.json")
        AB.LOG_PATH = os.path.join(self.dir, "data", "alert_bus.jsonl")
        N.INSTANT_PATH = os.path.join(self.dir, "data", "instant.json")
        AB._HTTP = self.net
        AB._SLEEP = lambda s: None
        TS.GATHER_S = 0.6
        self.cfg = {"telegram": {"token": TOKEN, "chat_id": CHAT}, "discord": None, "ntfy": True, "webpush": False}
        self.keep_ntfy = AB.send_ntfy
        AB.send_ntfy = lambda title, body, silent, tags="": (f"ntfy:{title[:30]}", "ok")

    def close(self):
        (AB.STATE_PATH, AB.LOG_PATH, AB._HTTP, AB._SLEEP, N.INSTANT_PATH, TS.GATHER_S, TS._NOW, TS.RESULT_WAIT_S) = self.saved
        AB.send_ntfy = self.keep_ntfy
        shutil.rmtree(self.dir, ignore_errors=True)


T0 = 1764945060          # Fri 2025-12-05 09:31 ET (any time: only differences matter)
ACCTS = [("Zlarior 50K", 3), ("Zlarior 25K", 2), ("Rapid 25K #1", 2), ("Rapid 25K #2", 2)]


def ev_entry(name, qty, t, side="LONG", contract="MNQ", entry=21450.0, stop=21430.0, target=21610.0, key=None):
    return {"kind": "entry", "key": key or f"fill:{int(t)}:{name}", "account": name, "side": side, "qty": qty, "contract": contract,
            "price": entry, "stop": stop, "target": target, "t": t, "web": {"key": key or f"fill:{int(t)}:{name}"}}


def ev_exit(name, usd, reason, t, side="LONG", key=None):
    return {"kind": "exit", "key": key or f"out:{int(t)}:{name}", "account": name, "side": side, "usd": usd, "reason": reason,
            "t": t, "web": {"key": key or f"out:{int(t)}:{name}"}}


def deliver_all(b, evs, gap=0.05):
    out, ths = [], []
    for e in evs:
        th = threading.Thread(target=lambda e=e: out.append(AB.deliver(e, cfg=b.cfg)))
        th.start()
        ths.append(th)
        time.sleep(gap)
    for th in ths:
        th.join(30)
    return out


# ------------------------------------------------------------------------------------------------ the tests
def t_money():
    lo, wi = TS.leg_money({"qty": 3, "contract": "MNQ", "entry": 21450, "stop": 21430, "target": 21610})
    check("$ math MNQ: 3 MNQ, 20 pts stop / 160 pts target = -$120 / +$960", (lo, wi) == (-120.0, 960.0), str((lo, wi)))
    lo, wi = TS.leg_money({"qty": 1, "contract": "NQ", "entry": 21450, "stop": 21430, "target": 21610})
    check("$ math NQ: 1 NQ = $20 a point: -$400 / +$3,200", (lo, wi) == (-400.0, 3200.0), str((lo, wi)))
    lo, wi = TS.leg_money({"qty": 2, "contract": "MNQ", "entry": 21450, "stop": 21470, "target": 21290})
    check("$ math SHORT: the same signs", (lo, wi) == (-80.0, 640.0), str((lo, wi)))
    check("names: no account id / last-4 in a message", TS.clean("Zlarior 50K ...4821") == "Zlarior 50K"
          and "123456" not in TS.clean("MFFUEVBLDR123456") and TS.clean("Rapid 25K #2") == "Rapid 25K #2")


def t_group4():
    b = Box()
    try:
        res = deliver_all(b, [ev_entry(n, q, T0 + i) for i, (n, q) in enumerate(ACCTS)])
        photos = b.net.tg("sendPhoto")
        sends = [c for c in b.net.tg() if c[1].startswith("send")]
        check("entry: 4 accounts -> ONE Telegram message (a photo)", len(sends) == 1 and len(photos) == 1,
              str([c[1] for c in b.net.tg()]))
        cap = caption_of(photos[0]) if photos else ""
        check("entry caption: headline + each account + total", cap.startswith("🟢 +$2,880 if it wins, −$360 if it loses: LONG on Zlarior 50K")
              and "Zlarior 50K +$960 / −$120 (3 MNQ)" in cap and "Rapid 25K #2 +$640 / −$80 (2 MNQ)" in cap
              and "NQ 21,450 · stop 21,430 · target 21,610" in cap and len(cap) <= 1024, cap)   # fix wave 12-22: the $ first
        check("entry picture: a PNG in the same message", bool(photos) and png_in(photos[0]))
        check("entry: every account's delivery has a Telegram receipt (no extra ntfy copy)",
              all(r.get("ok") and "telegram" in r["receipts"] and "ntfy" not in r["receipts"] for r in res), str(res))
        # the result: 3 at the target, one closed by hand
        res2 = deliver_all(b, [ev_exit("Zlarior 50K", 960, "target", T0 + 900), ev_exit("Zlarior 25K", 640, "target", T0 + 901),
                               ev_exit("Rapid 25K #1", 320, "closed by hand", T0 + 902), ev_exit("Rapid 25K #2", 640, "target", T0 + 903)])
        photos = b.net.tg("sendPhoto")
        check("result: 4 closes -> ONE more message", len([c for c in b.net.tg() if c[1].startswith("send")]) == 2, str(len(photos)))
        cap = caption_of(photos[-1]) if len(photos) == 2 else ""
        check("result caption: total, reason, per-account $, a hand close says so",
              cap.startswith("✅ +$2,560 won (target), LONG") and "Rapid 25K #1 +$320 (closed by hand)" in cap
              and "Zlarior 50K +$960" in cap, cap)
        check("result: a picture with it", len(photos) == 2 and png_in(photos[-1]))
        check("result: every close delivered (held ones count, no ntfy copy)", all(r.get("ok") and "ntfy" not in r["receipts"] for r in res2),
              str(res2))
    finally:
        b.close()


def t_loss_hand():
    b = Box()
    try:
        deliver_all(b, [ev_entry("Zlarior 50K", 3, T0, side="SHORT", entry=21450, stop=21470, target=21290),
                        ev_entry("Zlarior 25K", 2, T0 + 1, side="SHORT", entry=21450, stop=21470, target=21290)])
        deliver_all(b, [ev_exit("Zlarior 50K", -120, "stop", T0 + 600, side="SHORT"),
                        ev_exit("Zlarior 25K", -40, "closed by hand", T0 + 300, side="SHORT")])
        cap = caption_of(b.net.tg("sendPhoto")[-1])
        check("loss result: ❌, the total, the stop, the hand close", cap.startswith("❌ −$160 lost (stop), SHORT") and
              "Zlarior 25K −$40 (closed by hand)" in cap and "Zlarior 50K −$120" in cap, cap)
    finally:
        b.close()


def t_overdue():
    b = Box()
    try:
        deliver_all(b, [ev_entry("Zlarior 50K", 3, T0), ev_entry("Zlarior 25K", 2, T0 + 1)])
        AB.deliver(ev_exit("Zlarior 50K", 960, "target", T0 + 900), cfg=b.cfg)
        n0 = len(b.net.tg())
        TS.flush_overdue(b.cfg, now=time.time() + TS.RESULT_WAIT_S + 5)       # e.g. after a restart: the held result is not lost
        cap = caption_of(b.net.tg()[-1]) if len(b.net.tg()) > n0 else ""
        check("an account still open 20 min after the first close: the result goes, it says 'still open'",
              cap.startswith("✅ +$960 so far (target), LONG") and "Zlarior 25K still open" in cap, cap)
        AB.deliver(ev_exit("Zlarior 25K", -80, "closed by hand", T0 + 2000), cfg=b.cfg)
        cap = caption_of(b.net.tg()[-1])
        check("... its close later: one short line", cap.startswith("❌ −$80 (closed by hand): Zlarior 25K"), cap)
    finally:
        b.close()


def t_late():
    b = Box()
    try:
        deliver_all(b, [ev_entry("Zlarior 50K", 3, T0), ev_entry("Zlarior 25K", 2, T0 + 1)])
        n0 = len(b.net.tg())
        AB.deliver(ev_entry("Rapid 25K #1", 2, T0 + 60), cfg=b.cfg)       # after the message went, inside 90 s
        new = b.net.tg()[n0:]
        check("late joiner: the SAME message is edited (no new message)", [c[1] for c in new] == ["editMessageMedia"], str([c[1] for c in new]))
        check("late joiner: the edited caption lists it + the new total", "Rapid 25K #1 +$640 / −$80 (2 MNQ)" in caption_of(new[0])
              and caption_of(new[0]).startswith("🟢 +$2,240 if it wins, −$280 if it loses"), caption_of(new[0]) if new else "")
    finally:
        b.close()
    b = Box(edit_ok=False)
    try:
        deliver_all(b, [ev_entry("Zlarior 50K", 3, T0)])
        n0 = len(b.net.tg())
        AB.deliver(ev_entry("Rapid 25K #1", 2, T0 + 120), cfg=b.cfg)
        new = [c for c in b.net.tg()[n0:] if c[1].startswith("send")]
        check("late joiner, Telegram will not edit: ONE short add-on line", len(new) == 1 and caption_of(new[0]).startswith("➕ +$640 / −$80: Rapid 25K #1 joined"),
              str([caption_of(c) for c in new]))
    finally:
        b.close()


def t_atlas():
    b = Box()
    try:
        deliver_all(b, [ev_entry("Zlarior 50K", 3, T0), ev_entry("ATLAS 25K funded", 1, T0 + 1, entry=21440, stop=21410, target=21500),
                        ev_entry("Zlarior 25K", 2, T0 + 2)])
        caps = [caption_of(c) for c in b.net.tg("sendPhoto")]
        check("ATLAS: its own message, LIT's accounts in LIT's", len(caps) == 2 and any("on ATLAS 25K funded" in c and "Zlarior" not in c
              for c in caps) and any("on Zlarior 50K + Zlarior 25K" in c and "ATLAS" not in c for c in caps), str(caps))
        check("ATLAS: a strategy of its own", TS.strategy({"account": "ATLAS 25K funded"}) == "ATLAS"
              and TS.strategy({"account": "Zlarior 50K"}) == "LIT" and TS.strategy({"account": "Rapid 25K", "key": "out:1:acctr"}) == "ATLAS")
    finally:
        b.close()


def t_suppressed():
    b = Box()
    try:
        others = [
            {"kind": "brief", "key": "guard:brief:2025-12-05", "title": "Morning brief", "body": "PC ok.", "notify_type": "morning_brief"},
            {"kind": "report", "key": "cond:feed_stale", "title": "Feed stale", "body": "No bars for 5 min.", "notify_type": "problems"},
            {"kind": "report", "key": "auto:update:ok:1", "title": "Updated", "body": "pc abc.", "notify_type": "problems"},
            {"kind": "report", "key": "life:passed:z50", "title": "Zlarior 50K passed", "body": "Target reached.", "notify_type": "account_status"},
            {"kind": "payout_ready", "key": "payout:atlas", "account": "ATLAS 25K funded", "amount": 1000, "balance": 27100},
            {"kind": "report", "key": "ka:ok:1", "title": "Keep-alive", "body": "filled.", "notify_type": "account_status"},
            {"kind": "report", "key": "research:x", "title": "Research", "body": "new idea", "notify_type": "problems"},
            {"kind": "problem", "key": "cond:no_stop:z50", "title": "No stop on your trade", "body": "Zlarior 50K.", "dual": True},
            {"kind": "report", "key": "digest:2025-12-05", "title": "Digest", "body": "x", "silent": True},
        ]
        for e in others:
            r = AB.deliver(e, cfg=b.cfg)
            check(f"suppressed on Telegram, still delivered elsewhere: {e['key']}", "telegram" not in r["receipts"] and r.get("ok"), str(r))
        check("nothing of those reached Telegram", not b.net.tg(), str([c[1] for c in b.net.tg()]))
        check("the old direct senders (engine/alerts, cloud_monitor): only test / asked", not AB.chat_allows("entry")
              and not AB.chat_allows("result") and AB.chat_allows("asked") and AB.chat_allows("test"))
        r = AB.deliver({"kind": "remote", "key": "remote:status:1", "title": "Status", "body": "Bot running, flat."}, cfg=b.cfg)
        check("a reply to the owner's own command still goes to Telegram", "telegram" in r["receipts"], str(r))
        r = AB.deliver({"kind": "test", "key": "", "title": AB.TEST_TITLE, "body": AB.TEST_BODY}, cfg=b.cfg)
        check("TEST_ALERT still goes to Telegram", "telegram" in r["receipts"], str(r))
        from engine import alerts
        check("engine/alerts' per-account entry: not to Telegram", not alerts._chat_class_ok("entry") and alerts._chat_class_ok("test"))
    finally:
        b.close()


def t_alarm():
    b = Box()
    try:
        down = {"kind": "bot_stopped", "key": "cond:bot_down", "title": "Bot stopped: Zlarior", "body": "NinjaTrader disconnected."}
        r = AB.deliver(down, cfg=b.cfg)
        check("bot down while flat: NOT on Telegram (ntfy / app)", "telegram" not in r["receipts"] and r.get("ok"), str(r))
        deliver_all(b, [ev_entry("Zlarior 50K", 3, T0)])
        n0 = len(b.net.tg())
        r1 = AB.deliver(dict(down, key="cond:bot_down:1"), cfg=b.cfg)
        r2 = AB.deliver(dict(down, key="hang:open:2", title="Bot down", body="server hung 6 min"), cfg=b.cfg)
        new = b.net.tg()[n0:]
        check("bot down WITH a trade open: ONE Telegram alarm", len(new) == 1 and caption_of(new[0]).startswith("🚨"), str([caption_of(c) for c in new]))
        check("... and its other channel still gets every copy", r1.get("ok") and r2.get("ok") and "ntfy" in r2["receipts"], str((r1, r2)))
        check("a back-to-normal is never the alarm", not TS.is_alarm({"kind": "report", "key": "back:bot_down", "title": "Back to normal"}))
    finally:
        b.close()


def t_summaries():
    b = Box()
    try:
        day_card = {"type": "day", "date": "FRI DEC 05", "total": 1920, "rows": [
            {"name": "Zlarior 50K", "today": 960, "week": 1500, "month": 2400, "trades": 1, "to_pass": 600, "room": 1800, "mll": 2000},
            {"name": "Zlarior 25K ...4821", "today": 640, "week": 900, "month": 900, "trades": 1, "to_pass": 860, "room": 900, "mll": 1000},
            {"name": "Rapid 25K #1", "today": 320, "week": 320, "month": 320, "trades": 1}], "days": [("MO01", 200), ("FR05", 1920)]}
        r = AB.deliver({"kind": "daily", "key": "guard:day:2025-12-05", "title": "Day Fri Dec 05: +$1,920", "body": "x",
                        "notify_type": "daily_summary", "report": True, "card": day_card}, cfg=b.cfg)
        ph = b.net.tg("sendPhoto")
        cap = caption_of(ph[-1]) if ph else ""
        check("daily recap: ONE photo + caption on Telegram", "telegram" in r["receipts"] and len(ph) == 1 and png_in(ph[0]), str(r))
        check("daily caption: total, trades, each account, no last-4", cap.startswith("📊 +$1,920 on Fri Dec 05, 3 trades")
              and "Zlarior 25K +$640" in cap and "4821" not in cap, cap)
        nocard = {"type": "day", "date": "MON DEC 08", "total": 0, "rows": [{"name": "Zlarior 50K", "today": 0, "trades": 0}]}
        check("daily, no-trade day: one short line", TS.summary_text({"card": nocard}, "daily") == "📊 $0 on Mon Dec 08: no trades",
              TS.summary_text({"card": nocard}, "daily"))
        wk = {"type": "week", "title": "WEEK DEC 01 - DEC 05", "total": 2400, "rows": [{"name": "Zlarior 50K", "week": 1500},
              {"name": "Rapid 25K #1", "week": 900}], "bots": [{"name": "LIT", "live": 4, "twin": 4, "wins_live": 3, "wins_twin": 3}],
              "daily": [("MON", 200, 200), ("TUE", None, None), ("WED", -280, -280), ("THU", 560, 560), ("FRI", 1920, 1920)],
              "wins": 3, "losses": 1}
        r = AB.deliver({"kind": "report", "key": "guard:week:2025-12-01", "title": "Week Dec 01-Dec 05: +$2,400", "body": "x",
                        "notify_type": "weekly_report", "report": True, "card": wk}, cfg=b.cfg)
        ph = b.net.tg("sendPhoto")
        cap = caption_of(ph[-1]) if ph else ""
        check("weekly: ONE photo + caption", "telegram" in r["receipts"] and len(ph) == 2 and png_in(ph[-1]), str(r))
        check("weekly caption: total, won / lost, each account", cap.startswith("📅 +$2,400 this week (Dec 01 - Dec 05), 3 won / 1 lost")
              and "Rapid 25K #1 +$900" in cap, cap)
        png = TS.summary_png({"card": day_card}, "daily")
        check("daily picture bytes", isinstance(png, bytes) and png[:4] == b"\x89PNG")
        png = TS.summary_png({"card": wk}, "weekly")
        check("weekly picture bytes", isinstance(png, bytes) and png[:4] == b"\x89PNG")
        # a picture that cannot be drawn: the text still goes
        keep = TS.summary_png
        TS.summary_png = lambda ev, k: None
        try:
            AB.deliver({"kind": "daily", "key": "guard:day:2025-12-04", "title": "Day", "notify_type": "daily_summary", "report": True,
                        "card": day_card}, cfg=b.cfg)
        finally:
            TS.summary_png = keep
        check("no picture: the text alone (sendMessage)", b.net.tg()[-1][1] == "sendMessage")
    finally:
        b.close()


def t_schedule():
    from tools import pc_guard as G
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")

    def ts(y, m, d, hh, mm):
        return int(dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp())

    snap = {"t": 0, "hb_age": 60, "hb": {}, "live": {}}
    keep = G.owner_cards
    G.owner_cards = lambda s: [("lit", {"today_pnl": 0.0, "week_pnl": 0.0, "trades_today": 0, "mll": 2000, "room": 2000})]
    try:
        wd = [len(G.day_summary(snap, ts(2026, 12, d, 16, 15), {})) for d in (7, 8, 9, 10, 11)]
        check("daily recap: once each weekday at the close (16:15 ET)", wd == [1, 1, 1, 1, 1], str(wd))
        check("daily recap: not before the close (15:50) / not on Saturday",
              not G.day_summary(snap, ts(2026, 12, 8, 15, 50), {}) and not G.day_summary(snap, ts(2026, 12, 12, 16, 15), {}))
        k = G.day_summary(snap, ts(2026, 12, 8, 16, 15), {})[0]["key"]
        check("daily recap: no duplicate after a restart (the key is in the saved state)",
              not G.day_summary(snap, ts(2026, 12, 8, 16, 30), {k: 1}))
        check("daily recap on a no-trade day still goes", bool(G.day_summary(snap, ts(2026, 12, 9, 16, 15), {})))
        tmp = tempfile.mkdtemp(prefix="tgs_rev_")
        rp = os.path.join(tmp, "reviews.jsonl")
        open(rp, "w").write("")
        wk = [len(G.weekly_report(snap, ts(2026, 12, d, 16, 15), {}, reviews_path=rp)) for d in (7, 8, 9, 10, 11)]
        check("weekly: Friday at the close only", wk == [0, 0, 0, 0, 1], str(wk))
        k = G.weekly_report(snap, ts(2026, 12, 11, 16, 15), {}, reviews_path=rp)[0]["key"]
        check("weekly: no duplicate after a restart", not G.weekly_report(snap, ts(2026, 12, 11, 16, 45), {k: 1}, reviews_path=rp))
        shutil.rmtree(tmp, ignore_errors=True)
    finally:
        G.owner_cards = keep


def t_switch():
    check("the switch: default ON", TS.on({}, env={}))
    check("the switch: notify_settings tg_simple false = off", not TS.on({"tg_simple": False}, env={}))
    check("the switch: LE_TG_SIMPLE=0 = off", not TS.on({}, env={"LE_TG_SIMPLE": "0"}))
    real = N.merge(json.load(open(os.path.join(ROOT, "notify_settings.json"), encoding="utf-8")))
    check("the repo's notify_settings.json: tg_simple on, recap 16:10", real.get("tg_simple") is True and real["daily_summary_at"] == "16:10")


def t_pictures():
    g = TS.demo_groups()["lit"]
    png = TS.group_png(g, "entry", bars_fn=lambda a, b: [])
    check("entry picture without bars: still a picture", isinstance(png, bytes) and png[:4] == b"\x89PNG")
    bars, p = [], 21440.0
    for i in range(36):
        t = T0 - 3 * 3600 + i * 300
        bars.append((t, p, p + 6, p - 5, p + 2))
        p += 1.5
    png2 = TS.group_png(g, "entry", bars_fn=lambda a, b: bars)
    check("entry picture with the 5-minute chart", isinstance(png2, bytes) and png2[:4] == b"\x89PNG" and len(png2) > len(png))
    gx = json.loads(json.dumps(g))
    for n, v in zip(gx["legs"], (960, 640, 320, 640)):
        gx["legs"][n].update(closed=True, usd=v, reason="target" if v != 320 else "closed by hand", exit_px=21610, t_exit=T0 + 900)
    png3 = TS.group_png(gx, "exit", bars_fn=lambda a, b: bars)
    check("result picture", isinstance(png3, bytes) and png3[:4] == b"\x89PNG")
    if SAMPLES:
        os.makedirs(SAMPLES, exist_ok=True)
        for nm, data in (("1_entry.png", png2), ("2_result.png", png3)):
            open(os.path.join(SAMPLES, nm), "wb").write(data)


def main() -> int:
    for f in (t_money, t_group4, t_loss_hand, t_overdue, t_late, t_atlas, t_suppressed, t_alarm, t_summaries, t_schedule, t_switch, t_pictures):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{f.__name__} raised {e.__class__.__name__}: {e}", False)
    n, ok = len(RES), sum(RES)
    print(f"\ntg_simple: {ok}/{n} " + ("ALL PASS" if ok == n else "FAILED"))
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
