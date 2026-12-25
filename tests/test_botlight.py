"""The bot light on every Olympus page (night-botlight 2026-12-13, owner: "I need a way to see at all times whether it's on"):
tools/web_public/renaissance/botlight.js (+ one <div data-botlight> and one script tag per page).

    python -X utf8 -m tests.test_botlight          (~1-2 min; no network: a local HTTPS fake of ntfy's JSON stream, everything else aborted)
    BOTLIGHT_SHOTS=<dir> ...                        also saves the Home screenshots (ON / late / OFF / the detail sheet, 390x844 @2x)

a. static: every Olympus page (home, trading, planner, agency, more, mffu, money, activity, bots) has the placeholder + the script; the
   script is text only (no innerHTML), storage in try / catch, no outside host but ntfy's default, graphite colors + a light variant
   on CSS variables ([data-theme=light]), a reduced-motion block, 44 px taps, a VoiceOver label, the honest note; small (<= 40 KB).
b. node: model() = ON / late (nx + 5 min) / not heard (40 min) / OFF (stop, bot stopped, server down, NinjaTrader closed or disconnected,
   nothing armed) / amber (some accounts not armed, bars stale in the session); an old post without nx = 15 min; BLITZ never counted;
   fold(): the newest core wins, an older or future-dated one never does, the ext lends restarts + the last trade + NinjaTrader's
   connection; detail(): next check-in, every account, NinjaTrader, price, battery / charger, the last sleep / restart.
c. browser 390x844 on a local HTTPS fake ntfy that keeps the stream open: Home ON, LIVE flip to OFF the moment a post lands (no reload),
   late, not heard, NinjaTrader disconnected; the detail sheet opens (dialog, rows, Escape closes, focus back on the pill); a stream that
   drops falls back to a poll that still finds the new post; the stream closes while the page is hidden and reopens on show; with a pinned
   key (status_feed.json vk) a forged unsigned "stop" post is ignored and a signed one counts; every page carries the pill (0 page errors,
   no sideways scroll, >= 44 px, labelled); the planner's light theme gets the light pill.
"""
from __future__ import annotations

import http.server
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
REN = os.path.join(WEB, "renaissance")
check = AK.check
PAGES = ("home", "trading", "planner", "agency", "more", "mffu", "money", "activity", "bots")
TOPIC = "fixture-botlight-topic-5e6f7a8b"
NOW = int(time.time())


def contrast_on_white(rgb):
    lin = [(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(x) / 255 for x in re.findall(r"\d+", rgb)[:3])]
    return 1.05 / (.2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2] + .05)


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


def static():
    js = read("botlight.js")
    for pg in PAGES:
        h = read(pg + ".html")
        check(f"a. {pg}.html: one bot light placeholder (44 px reserved: no layout shift) + the shared script",
              h.count("<div data-botlight") == 1 and re.search(r'<div data-botlight style="[^"]*min-height:44px', h)
              and h.count('<script src="botlight.js?v=') == 1)
    hosts = sorted(set(re.findall(r"https?://[^\s\"'`)<>]+", js)))
    check("a. botlight.js: text only (no innerHTML / insertAdjacentHTML), storage in try / catch, no outside host but ntfy's default",
          "innerHTML" not in js and "insertAdjacentHTML" not in js and "try { localStorage.setItem(KEY" in js
          and "try { const j = JSON.parse(localStorage.getItem(KEY" in js and hosts == ["https://ntfy.sh"], hosts)
    low = js.lower()
    check("a. graphite (#121518 cards, #3b3e41 outline, #7a7d80 focus, mint #77db89 ON; no violet, owner 2026-12-15) + amber / red; light variant on CSS variables "
          "([data-theme=light] and a light page), reduced motion, 44 px", all(c in low for c in ("#121518", "#3b3e41", "#7a7d80", "#77db89"))
          and not re.search(r"#(16131e|3e255e|4d2e76|9d59ee)", js, re.I)
          and "[data-theme=light] .bl-pill" in js and "--bl-bg" in js and "prefers-reduced-motion" in js and "min-height:44px" in js
          and not re.search(r"#(8b5a2b|a0522d|6b8e23|808000|556b2f)", js, re.I))
    check("a. live: ntfy's JSON stream (since the last post), a 60 s poll when it drops, nothing while hidden (visibilitychange)",
          "/json?since=" in js and "json?poll=1&since=" in js and "POLL_MS = 60000" in js and "visibilitychange" in js and "pagehide" in js)
    check("a. VoiceOver: the pill is a button with an aria-label + a polite live region; the sheet is a modal dialog with a 44 px close",
          "setAttribute('aria-label', m.aria)" in js and "'aria-live', 'polite'" in js and "'aria-modal', 'true'" in js and "min-width:44px;min-height:44px" in js)
    check("a. the honest note: every 15 min and instantly on a stop / start", "The PC posts every 15 min" in js and "instantly when the bot stops or starts" in js)
    # day-1222-f-truth: 34 -> 40 KB for the entry pause (the GUARD event read in the core post, sticky until its date; ~4 KB)
    check("a. small: <= 40 KB (one shared file, its CSS inside)", len(js.encode("utf-8")) <= 40 * 1024, len(js.encode("utf-8")))


HARNESS = r"""
const B = require(process.argv[2]); const now = +process.argv[3];
const core = (x) => ({ kind: 'le-live', t: now - 100, nx: 900, price: 26688.25, psym: 'MNQ 03-27', model_state: 'LIT: waiting for the London sweep',
  pc: { running: true }, reporter: { t: now - 100, server: true, nt: true, nc: 1, market_open: true, problems: [] },
  ar: { lit: [1, 1], atlas: [1, 1], rapid: [1, 1], rapid2: [1, 1], b25k_2: [1, 1], blitz: [1, 0] }, pb: [1, 100], pw: [[now - 7200, 'w'], [now - 7300, 's']], ...x });
const rep = (x) => ({ t: now - 100, server: true, nt: true, nc: 1, market_open: true, problems: [], ...x });
const m = (c, ago) => { const r = B.model(c, now - ago, now); return { lvl: r.lvl, text: r.text, aria: r.aria }; };
const o = {
  on: m(core({}), 180), late: m(core({}), 22 * 60), rth: m(core({ nx: 600 }), 16 * 60), rthOk: m(core({ nx: 600 }), 14 * 60), silent: m(core({}), 47 * 60),
  oldPost: m(core({ nx: undefined }), 19 * 60), oldLate: m(core({ nx: undefined }), 21 * 60),
  stop: m(core({ stop: [now - 30, 'stopped on the PC (Stop or STOP_BOT)'], pc: { running: false } }), 30),
  stopped: m(core({ pc: { running: false } }), 60), server: m(core({ reporter: rep({ server: false, problems: ['bot_down'] }) }), 60),
  ntc: m(core({ reporter: rep({ nt: false, problems: ['nt_down'] }) }), 60), nc0: m(core({ reporter: rep({ nc: 0 }) }), 60),
  none: m(core({ ar: { lit: [1, 0], atlas: [1, 0] } }), 60), partial: m(core({ ar: { lit: [1, 1], atlas: [1, 0] } }), 60),
  stale: m(core({ reporter: rep({ problems: ['feed_stale'] }) }), 60), closedStale: m(core({ reporter: rep({ market_open: false, problems: ['feed_stale'] }) }), 60),
  offLate: m(core({ reporter: rep({ nc: 0 }) }), 30 * 60), wait: m(null, 0),
};
const nt3 = { t: now, a: [['6016', 'mffu50k_eval', 'F'], ['6019', 'b25k_2', 'F'], ['6018', 'atlas', 'F']] };
const nt5 = { t: now, a: [...nt3.a, ['6020', 'rapid', 'F'], ['6021', 'rapid2', 'F']] };
o.ntLost = m(B.slim(core({ nt: nt3 })), 180); o.ntAll = m(B.slim(core({ nt: nt5 })), 180);
o.ntIds = B.slim(core({ nt: nt3 })).nti;
o.lostRows = B.detail({ core: B.slim(core({ nt: nt3 })), heardT: now - 60, ext: {}, mode: 'live' }, now).rows.filter((r) => /Rapid|ATLAS/.test(r.k)).map((r) => [r.k, r.v, r.lvl]);
const st = { core: null, heardT: 0, ext: {} };
const msg = (id, t, j) => ({ id, time: t, event: 'message', message: JSON.stringify(j) });
const f1 = B.fold(st, msg('a', now - 900, core({ t: now - 905 })), core({ t: now - 905 }), now);
const f2 = B.fold(st, msg('b', now - 60, core({ t: now - 65, nx: 600 })), core({ t: now - 65, nx: 600 }), now);
const f3 = B.fold(st, msg('c', now - 1200, core({ t: now - 1205, stop: [now - 1205, 'x'] })), core({ t: now - 1205, stop: [now - 1205, 'x'] }), now);
const f4 = B.fold(st, msg('d', now + 3600, core({ t: now + 3600, stop: [now, 'forged'] })), core({ t: now + 3600, stop: [now, 'forged'] }), now);
const ext = { kind: 'le-live-ext', part: 0, x: { brd: { ev: [[now - 5000, 'bot_started', '', 'Bot running (PC server started)'], [now - 90000, 'weekly_review', '', 'Weekly review']] },
  ck: { nt: [1, 0, 1] }, board_trades: [{ acct: 'lit', side: 'short', entry_t: now - 9000, exit_t: now - 8000, usd: 605.4 }, { acct: 'atlas', side: 'long', entry_t: now - 20000, exit_t: now - 19000, usd: -120 }] } };
const f5 = B.fold(st, msg('e', now - 70, ext), ext, now);
o.fold = { f1, f2, f3, f4, f5, heardT: st.heardT, nx: st.core.nx, stop: st.core.stop || null, ev: st.ext.ev, tr: st.ext.tr, ckn: st.ext.ckn };
const d = B.detail({ core: { ...st.core, reporter: { ...st.core.reporter, nc: undefined } }, heardT: st.heardT, ext: st.ext, mode: 'live' }, now);
o.detail = d.rows;
o.accts = B.accounts(core({})).map((a) => a.name);
console.log(JSON.stringify(o));
"""


def node_part():
    exe = shutil.which("node")
    if not exe:
        check("b. node is installed", False)
        return
    tmp = tempfile.mkdtemp(prefix="botlight-")
    try:
        h = os.path.join(tmp, "h.cjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, os.path.join(REN, "botlight.js"), str(NOW)], capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("b. node harness runs", False, r.stderr[-800:])
        return
    o = json.loads(r.stdout)
    check("b. ON: green 'Bot ON · 5/5 armed · heard 3 min ago' (BLITZ, the hidden paper bot, never counted)",
          o["on"]["lvl"] == "ok" and o["on"]["text"] == "Bot ON · 5/5 armed · heard 3 min ago" and "5 of 5 accounts armed" in o["on"]["aria"], o["on"])
    check("b. Late: amber 'Late · last heard 22 min ago' once nx (15 min) + 5 min passed; RTH nx 10 min -> late at 16 min, not at 14",
          o["late"] == {**o["late"], "lvl": "late", "text": "Late · last heard 22 min ago"} and o["rth"]["lvl"] == "late" and o["rthOk"]["lvl"] == "ok", (o["late"], o["rth"], o["rthOk"]))
    check("b. an old post without nx: 15 min + 5 (ON at 19 min, late at 21)", o["oldPost"]["lvl"] == "ok" and o["oldLate"]["lvl"] == "late", (o["oldPost"], o["oldLate"]))
    check("b. not heard 40+ min: red 'Not heard for 47 min'", o["silent"]["lvl"] == "bad" and o["silent"]["text"] == "Not heard for 47 min", o["silent"])
    offs = {k: o[k] for k in ("stop", "stopped", "server", "ntc", "nc0", "none")}
    check("b. OFF (red): the stopping post, bot stopped, bot server down, NinjaTrader closed / disconnected, nothing armed",
          all(v["lvl"] == "bad" and v["text"].startswith("Bot OFF · ") for v in offs.values())
          and o["stop"]["text"] == "Bot OFF · stopped" and o["nc0"]["text"] == "Bot OFF · NinjaTrader disconnected" and o["ntc"]["text"] == "Bot OFF · NinjaTrader closed"
          and o["none"]["text"] == "Bot OFF · 0/2 armed" and o["server"]["text"] == "Bot OFF · bot server down", offs)
    check("b. amber: some accounts not armed ('1/2 armed'), bars stale in the session; stale with the market closed is no problem",
          o["partial"]["lvl"] == "warn" and "1/2 armed" in o["partial"]["text"] and o["stale"]["lvl"] == "warn" and "bars stale" in o["stale"]["text"]
          and o["closedStale"]["lvl"] == "ok", (o["partial"], o["stale"], o["closedStale"]))
    check("b. an OFF post that is also old says its age; no post yet = 'Checking', never green", o["offLate"]["text"] == "Bot OFF · NinjaTrader disconnected · 30 min ago"
          and o["wait"]["lvl"] == "wait", (o["offLate"], o["wait"]))
    f = o["fold"]
    check("b. fold: the newest core wins (nx 600), an older one (even a 'stop') never does, a post dated 1 h ahead is ignored; the ext lends "
          "restarts (not a weekly review), the newest trade, NinjaTrader's connection", f["f1"] and f["f2"] and not f["f3"] and not f["f4"] and f["f5"]
          and f["heardT"] == NOW - 60 and f["nx"] == 600 and f["stop"] is None and len(f["ev"]) == 1 and f["ev"][0][1] == "bot_started"
          and f["tr"]["acct"] == "lit" and f["tr"]["usd"] == 605.4 and f["ckn"] == [1, 0, 1], f)
    rows = {r["k"]: r for r in o["detail"]}
    check("b. detail: last heard, next check-in (by the post's nx), live, bot, server, every account by name, NinjaTrader (the ext's "
          "connection when the core has none), price + contract + age, what it does, the last trade in $, the last restart, PC power, the last sleep",
          {"Last heard", "Next check-in", "This phone", "Bot", "Bot server", "Zlarior 50K", "Zlarior 25K #2", "ATLAS 25K", "Rapid EOD 25K", "Rapid EOD 25K #2",
           "NinjaTrader", "Price", "Doing", "Last trade", "Last restart", "PC power", "Last sleep / restart"} <= set(rows)
          and "BLITZ" not in json.dumps(o["detail"]).upper().replace("BLITZ_", "")
          and rows["NinjaTrader"]["v"] == "open · NOT connected" and rows["NinjaTrader"]["lvl"] == "bad" and "MNQ 03-27" in rows["Price"]["v"]
          and "+$605" in rows["Last trade"]["v"] and "SHORT closed" in rows["Last trade"]["v"] and "Bot running (PC server started)" in rows["Last restart"]["v"]
          and rows["PC power"]["v"] == "charger in · battery 100%" and rows["Last sleep / restart"]["v"].startswith("the PC went to sleep")
          and rows["Next check-in"]["v"].startswith("by ") and "in 9 min" in rows["Next check-in"]["v"], o["detail"])
    check("b. finder 12-19: NinjaTrader's own account list (the post's nt rows, ids only): 5/5 armed but only 3 listed = amber "
          "'Bot ON · 2 not in NinjaTrader' naming both Rapids; all 5 listed = green '5/5 armed'; the Rapid rows say NOT in NinjaTrader",
          o["ntLost"]["lvl"] == "warn" and o["ntLost"]["text"] == "Bot ON · 2 not in NinjaTrader · heard 3 min ago"
          and "does not list Rapid EOD 25K and Rapid EOD 25K #2" in o["ntLost"]["aria"]
          and o["ntAll"]["lvl"] == "ok" and o["ntAll"]["text"] == "Bot ON · 5/5 armed · heard 3 min ago"
          and o["ntIds"] == ["mffu50k_eval", "b25k_2", "atlas"]
          and ["ATLAS 25K", "running · armed", "ok"] in o["lostRows"]
          and sum(1 for r in o["lostRows"] if r[1].startswith("armed · NOT in NinjaTrader") and r[2] == "late") == 2, (o["ntLost"], o["ntAll"], o["ntIds"], o["lostRows"]))
    check("b. account names in the owner's order", o["accts"] == ["Zlarior 50K", "Zlarior 25K #2", "ATLAS 25K", "Rapid EOD 25K", "Rapid EOD 25K #2"], o["accts"])


# ------------------------------------------------------------------------------------------------ the fake ntfy (HTTPS, kept-open stream)
class FakeNtfy:
    def __init__(self):
        self.msgs, self.cond, self.n = [], threading.Condition(), 0
        self.open, self.drop_gen, self.reqs = 0, 0, []

    def add(self, lite, t=None, priv=None):
        text = json.dumps(lite, separators=(",", ":"))
        if priv:
            from tools import status_sign as SS
            text = SS.sign_text(text, priv)
        with self.cond:
            self.n += 1
            self.msgs.append({"id": f"msg{self.n:06d}x", "time": int(t or time.time()), "event": "message", "topic": TOPIC, "message": text})
            self.cond.notify_all()

    def reset(self):
        with self.cond:
            self.msgs = []
            self.drop_gen += 1
            self.cond.notify_all()

    def drop(self):
        with self.cond:
            self.drop_gen += 1
            self.cond.notify_all()


def fake_handler(F: FakeNtfy):
    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def log_message(self, *a):
            pass

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            F.reqs.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if u.path != f"/{TOPIC}/json":
                return
            since = (q.get("since") or [""])[0]

            def after(lst):
                ids = [m["id"] for m in lst]
                return lst[ids.index(since) + 1:] if since in ids else list(lst)
            try:
                with F.cond:
                    out, gen = after(F.msgs), F.drop_gen
                    sent = len(F.msgs)
                for m in out:
                    self.wfile.write((json.dumps(m) + "\n").encode())
                self.wfile.flush()
                if q.get("poll"):
                    return
                F.open += 1
                try:
                    self.wfile.write((json.dumps({"id": "open1", "time": int(time.time()), "event": "open", "topic": TOPIC}) + "\n").encode())
                    self.wfile.flush()
                    while True:
                        with F.cond:
                            F.cond.wait(timeout=10)
                            if F.drop_gen != gen:
                                return
                            new, sent = F.msgs[sent:], len(F.msgs)
                        for m in new or [{"id": "ka", "time": int(time.time()), "event": "keepalive", "topic": TOPIC}]:
                            self.wfile.write((json.dumps(m) + "\n").encode())
                        self.wfile.flush()
                finally:
                    F.open -= 1
            except (BrokenPipeError, ConnectionResetError, ssl.SSLError, OSError):
                return
    return H


def serve_ntfy(F, tmp):
    key, crt = os.path.join(tmp, "k.pem"), os.path.join(tmp, "c.pem")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-keyout", key, "-out", crt,
                    "-days", "2", "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1"], check=True, capture_output=True, timeout=60)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), fake_handler(F))
    srv.daemon_threads = True
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(crt, key)
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"https://127.0.0.1:{srv.server_address[1]}"


def lite(**x):
    t = x.pop("t", int(time.time()) - 60)
    b = {"v": 1, "kind": "le-live", "lite": True, "t": t, "nx": 900, "day_pnl": 0, "price": 26688.25, "psym": "MNQ 03-27",
         "model_state": "LIT: waiting for the London sweep (entries from 02:00 ET)",
         "pc": {"running": True, "position": False, "model_state": "fixture"}, "pc_verdict": {"code": "TRADING", "label": "FIXTURE", "level": "good", "t": t},
         "reporter": {"t": t, "server": True, "nt": True, "nc": 1, "market_open": True, "problems": []},
         "ar": {"lit": [1, 1], "atlas": [1, 1], "rapid": [1, 1], "rapid2": [1, 1], "b25k_2": [1, 1]}, "pb": [1, 100]}
    for k, v in x.items():
        b[k] = {**b[k], **v} if isinstance(v, dict) and isinstance(b.get(k), dict) else v
    return b


PILL = """() => { const b = document.querySelector('.bl-pill'); if (!b) return null; const r = b.getBoundingClientRect();
  return { lvl: b.dataset.lvl, live: b.dataset.live, text: b.textContent, aria: b.getAttribute('aria-label'), w: r.width, h: r.height, x: r.x, right: r.right,
           vis: getComputedStyle(b).visibility !== 'hidden' && r.width > 0, bg: getComputedStyle(b).backgroundColor, color: getComputedStyle(b).color }; }"""


def browser():
    shots = os.environ.get("BOTLIGHT_SHOTS")
    tmp = tempfile.mkdtemp(prefix="botlight-tls-")
    F = FakeNtfy()
    nsrv, nbase = serve_ntfy(F, tmp)
    feed = {"ntfy": nbase, "topic": TOPIC}
    from tools import status_sign as SS
    priv, vk = SS.keygen()
    srv, origin = AK.serve(overrides={"/status_feed.json": json.dumps(feed), "/home.json": None, "/money/truth.json": None, "/pc_off.json": json.dumps({"v": 1, "days": []})})   # 12-18: no planned PC-off day here (the real list holds today; tests/test_pc_off_site.py covers it)
    srv2, origin2 = AK.serve(overrides={"/status_feed.json": json.dumps({**feed, "vk": vk}), "/home.json": None, "/money/truth.json": None, "/pc_off.json": json.dumps({"v": 1, "days": []})})

    def page(br, org=origin, theme=None):
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, ignore_https_errors=True)
        if theme:
            ctx.add_init_script("try { localStorage.setItem('ren.planner.v2', JSON.stringify({prefs: {theme: '%s'}})); localStorage.setItem('ren.planner.theme', '%s'); } catch (e) {}" % (theme, theme))   # night-planner keeps the theme in ren.planner.theme
        off = []

        def route(r):
            u = r.request.url
            if u.startswith(org) or u.startswith(nbase):
                r.continue_()
            else:
                off.append(u)
                r.abort()
        ctx.route("**/*", route)
        p = ctx.new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
        return ctx, p, errs

    def wait_lvl(p, lvl, ms=8000):
        p.wait_for_function("(l) => { const b = document.querySelector('.bl-pill'); return b && b.dataset.lvl === l; }", arg=lvl, timeout=ms)
        return p.evaluate(PILL)

    def shot(p, name):
        if shots:
            os.makedirs(shots, exist_ok=True)
            p.screenshot(path=os.path.join(shots, name + ".png"))

    try:
        with AK.browser() as br:
            # ON, then a live flip
            F.reset()
            F.add(lite(t=int(time.time()) - 125), t=int(time.time()) - 120)
            ctx, p, errs = page(br)
            p.goto(f"{origin}/renaissance/home.html", wait_until="load")
            r = wait_lvl(p, "ok")
            p.wait_for_function("document.querySelector('.bl-pill').dataset.live === '1'", timeout=8000)
            r = p.evaluate(PILL)
            check("c. Home ON: green 'Bot ON · 5/5 armed · heard 2 min ago', listening live (stream open), >= 44 px, inside the screen, labelled",
                  r["text"] == "Bot ON · 5/5 armed · heard 2 min ago" and r["live"] == "1" and r["h"] >= 43.5 and r["x"] >= 0 and r["right"] <= 390
                  and "5 of 5 accounts armed" in r["aria"] and F.open >= 1, (r, F.open))
            p.wait_for_timeout(400)
            shot(p, "home_on")
            t0 = time.time()
            F.add(lite(t=int(time.time()), pc={"running": False}, stop=[int(time.time()), "stopped on the PC (Stop or STOP_BOT)"], nx=900))
            r = wait_lvl(p, "bad", 5000)
            took = time.time() - t0
            check("c. LIVE: the PC's stopping post flips the light to red 'Bot OFF · stopped' within 3 s, no reload, no poll",
                  r["text"] == "Bot OFF · stopped" and took < 3 and r["live"] == "1", (r, round(took, 2)))
            shot(p, "home_off_stopped")
            # the detail sheet
            p.click(".bl-pill")
            p.wait_for_selector(".bl-sheet", state="visible", timeout=3000)
            sh = p.evaluate("""() => { const s = document.querySelector('.bl-sheet'), r = s.getBoundingClientRect();
              return { role: s.getAttribute('role'), modal: s.getAttribute('aria-modal'), h2: s.querySelector('h2').textContent, focus: document.activeElement.className,
                       rows: [...s.querySelectorAll('.bl-rows li')].map((li) => li.querySelector('.k').textContent + ': ' + li.querySelector('.v').textContent),
                       note: s.querySelector('.bl-note').textContent, w: r.width, sw: document.documentElement.scrollWidth,
                       x: [...s.querySelectorAll('button, a')].map((e) => e.getBoundingClientRect()).every((b) => b.height >= 43.5) }; }""")
            joined = " | ".join(sh["rows"])
            check("c. tap = the detail sheet: a modal dialog, focus on its close button, the stop + its words, next check-in, every account, NinjaTrader, "
                  "price, PC power, the honest note, 44 px buttons, no sideways scroll",
                  sh["role"] == "dialog" and sh["modal"] == "true" and sh["h2"] == "Bot OFF" and sh["focus"] == "bl-x"
                  and "Stopped: stopped on the PC (Stop or STOP_BOT)" in joined and "Next check-in: by " in joined and "Zlarior 50K: armed, but the bot is stopped" in joined
                  and "NinjaTrader: open · connected" in joined and "Price: 26,688.25 (MNQ 03-27)" in joined and "PC power: charger in · battery 100%" in joined
                  and "This phone: listening live" in joined and "every 15 min" in sh["note"] and sh["x"] and sh["sw"] <= 391, sh)
            shot(p, "home_sheet_off")
            p.keyboard.press("Escape")
            p.wait_for_selector(".bl-veil", state="hidden", timeout=2000)
            check("c. Escape closes the sheet, focus back on the pill", p.evaluate("document.activeElement.classList.contains('bl-pill')"))
            # the stream drops: a poll still finds the next post
            F.add(lite(t=int(time.time())), t=int(time.time()))
            F.drop()
            r = wait_lvl(p, "ok", 6000)
            check("c. back ON (the next post), the stream dropped -> it polls (and retries the stream later)", r["text"].startswith("Bot ON"), r)
            p.wait_for_function("document.querySelector('.bl-pill').dataset.live === '0'", timeout=4000)
            n0 = len([x for x in F.reqs if "poll=1" in x])
            F.add(lite(t=int(time.time()), reporter={"nc": 0}), t=int(time.time()))
            p.evaluate("window.BOTLIGHT && 0")
            # hidden -> the stream / polls stop; shown -> live again
            p.evaluate("Object.defineProperty(document, 'hidden', { value: true, configurable: true }); document.dispatchEvent(new Event('visibilitychange'))")
            p.wait_for_timeout(700)
            open_hidden = F.open
            p.evaluate("Object.defineProperty(document, 'hidden', { value: false, configurable: true }); document.dispatchEvent(new Event('visibilitychange'))")
            r = wait_lvl(p, "bad", 6000)
            p.wait_for_function("document.querySelector('.bl-pill').dataset.live === '1'", timeout=6000)
            check("c. hidden: no stream open; shown again: the stream reopens at once and brings the post it missed (NinjaTrader disconnected)",
                  open_hidden == 0 and r["text"] == "Bot OFF · NinjaTrader disconnected" and n0 >= 1, (open_hidden, r, n0))
            check("c. Home: 0 page errors, no sideways scroll, only the local site + the (fake) ntfy", not errs and AK.no_sideways(p), errs[:3])
            ctx.close()
            # late / not heard
            for name, ago, lvl, text in (("late", 22 * 60, "late", "Late · last heard 22 min ago"), ("silent", 47 * 60, "bad", "Not heard for 47 min")):
                F.reset()
                F.add(lite(t=int(time.time()) - ago - 5), t=int(time.time()) - ago)
                ctx, p, errs = page(br)
                p.goto(f"{origin}/renaissance/home.html", wait_until="load")
                r = wait_lvl(p, lvl)
                check(f"c. Home {name}: '{text}'", r["text"] == text and not errs, (r, errs[:2]))
                p.wait_for_timeout(300)
                shot(p, "home_" + name)
                if name == "late":
                    p.click(".bl-pill")
                    p.wait_for_selector(".bl-sheet", state="visible", timeout=3000)
                    v = p.evaluate("[...document.querySelectorAll('.bl-rows li')].map((li) => li.textContent).join(' | ')")
                    check("c. late sheet: 'Next check-in' says overdue by how long", "overdue by 7 min" in v, v)
                    shot(p, "home_sheet_late")
                ctx.close()
            # a pinned key: a forged unsigned stop is ignored, a signed post counts
            F.reset()
            F.add(lite(t=int(time.time()) - 60), t=int(time.time()) - 60, priv=priv)
            ctx, p, errs = page(br, org=origin2)
            p.goto(f"{origin2}/renaissance/home.html", wait_until="load")
            wait_lvl(p, "ok")
            p.wait_for_function("document.querySelector('.bl-pill').dataset.live === '1'", timeout=8000)
            F.add(lite(t=int(time.time()), pc={"running": False}, stop=[int(time.time()), "forged"]), t=int(time.time()))
            p.wait_for_timeout(1500)
            r1 = p.evaluate(PILL)
            F.add(lite(t=int(time.time()), reporter={"nc": 0}), t=int(time.time()), priv=priv)
            r2 = wait_lvl(p, "bad", 5000)
            check("c. pinned key (status_feed.json vk): a forged UNSIGNED 'stop' on the public topic is ignored; the PC's signed post counts",
                  r1["lvl"] == "ok" and r2["text"] == "Bot OFF · NinjaTrader disconnected", (r1, r2))
            ctx.close()
            # every page
            F.reset()
            F.add(lite(t=int(time.time()) - 60), t=int(time.time()) - 60)
            for pg in PAGES:
                ctx, p, errs = page(br)
                p.goto(f"{origin}/renaissance/{pg}.html", wait_until="load")
                try:
                    r = wait_lvl(p, "ok")
                except Exception:  # noqa: BLE001
                    r = p.evaluate(PILL)
                check(f"c. {pg}.html 390x844: the pill ON, visible, >= 44 px, labelled, inside the screen; 0 page errors; no sideways scroll",
                      r and r["lvl"] == "ok" and r["vis"] and r["h"] >= 43.5 and r["right"] <= 390 and r["aria"].startswith("Bot ON") and not errs
                      and AK.no_sideways(p), (r, errs[:3]))
                ctx.close()
            ctx, p, errs = page(br, theme="light")
            p.add_init_script("try { localStorage.setItem('ren.theme', 'light'); } catch (e) {}")   # 12-25: the planner opens dark, like its approved picture
            p.goto(f"{origin}/renaissance/planner.html", wait_until="load")
            r = wait_lvl(p, "ok")
            light = p.evaluate("document.documentElement.getAttribute('data-theme')")
            check("c. the planner's light theme ([data-theme=light]): dark text (contrast 7:1 or better) straight on the white page, no pill (home wave 12-25)",
                  light == "light" and r["bg"] in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)") and contrast_on_white(r["color"]) >= 7
                  and p.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(255, 255, 255)", (light, r))
            ctx.close()
    finally:
        srv.shutdown()
        srv2.shutdown()
        F.drop()
        nsrv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    static()
    node_part()
    if "--no-browser" not in sys.argv:
        browser()
    AK.finish()
