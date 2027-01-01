"""The button robot (team wave 12-25, lane t-buttons): taps everything that can be tapped on every Olympus page, the way a thumb does,
and says what each tap did. A tap that does NOTHING is a dead button.

    python -X utf8 tools/button_robot.py                          every page in renaissance/rooms.js + every page those link to
    python -X utf8 tools/button_robot.py --pages renaissance/home.html,nq/live.html      only these (no hop to linked pages)
    python -X utf8 tools/button_robot.py --lane t-home            only the pages of one lane
    python -X utf8 tools/button_robot.py --linked                 only the pages those link to (the second half, its own time budget)
    options: --motion (animations on; default is Reduce Motion)  --jobs 5  --budget 330 (seconds, then what is left is listed as NOT TESTED)  --live-data (missing data files are read from the
             published site, read only)  --theme light|dark  --out DIR (default research/design/team-1225/buttons)  --web DIR

How it works
  1. The site is served from the disk to an iPhone 16 Pro size browser (402 x 874, touch, reduced motion, intros off).
  2. NOTHING leaves the machine: every request to another host is answered here (ntfy with an empty reply, the rest refused) and the
     browser cannot even look another host up. A link that leaves the site is checked for a well-formed address only, never opened.
  3. Every link: does the page exist, is it a redirect stub that leads nowhere, does its #part exist there.
  4. Every control (links, buttons, tabs, switches, fields, folded sections, anything with a click handler or a hand cursor) gets a real
     touch at a point where it is really on top. A sheet, tab or menu that opens is a new state: its own controls are tapped too (up to
     3 deep), each time from a freshly loaded page with an empty memory.
  5. What counts as an answer: a page move, a changed page, a new tab, a download, a dialog, a file picker, sound, share, copy, a saved
     setting, a request, a scroll, focus in a field. The page's own background changes (clocks, tickers) and a press look that goes away do not.
  6. A tap with no answer is tried a second time on a fresh page with a before / after picture: only then is it called dead.
  Rows of the same kind (a table with 300 rows) are sampled once there are more than 8: 3 per state; the links among them are all checked for their address.

Verdicts: ok | dead | covered (something else is on top) | broken link | error (the tap threw) | on already (the tab you are on) | off
(disabled) | behind (page under an open sheet: right) | picture
(a chart: only its points answer, the robot tapped between them) | small (works, but under 44 px). BROKEN.md lists the bad ones by the lane that owns the page; results.json (only with --out elsewhere: it holds live numbers) has every tap.
A page that moves by itself can make a dead button look alive: that is why Reduce Motion is the default and --motion only a second look.
Exit code 1 when anything is dead, covered or broken.
"""
from __future__ import annotations

import argparse
import base64
import collections
import functools
import glob
import http.server
import io
import json
import multiprocessing as mp
import multiprocessing.connection
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.app_crawl import Quiet  # noqa: E402  (the crawler's quiet static handler)

WEB = os.path.join(ROOT, "tools", "web_public")
LIVE = "https://dcondax1-wq.github.io/"
OUT = os.path.join(ROOT, "research", "design", "team-1225", "buttons")
VIEW = {"width": 402, "height": 874}          # iPhone 16 Pro
SILENT = {"request", "saved", "speech"}          # happened behind the screen: alone it is no answer the owner can see
MAX_DEPTH = 3
FAMILY, MANY = 3, 8                           # more than 8 rows of one kind in a state: 3 of them are tapped
JOB_S = 80                                    # a job longer than this = a frozen page
CHUNK = 14                                    # taps per job: a long page is shared by several workers
ASSET = re.compile(r"\.(json|css|js|png|jpe?g|svg|webp|gif|mp4|m4a|mp3|ico|webmanifest|pdf|csv|txt|md|zip|ics|scriptable)$", re.I)
SCHEMES = ("mailto", "tel", "sms", "shortcuts", "scriptable", "obsidian", "facetime", "webcal", "calshow", "googlecalendar", "googlegmail", "app-prefs")

# ------------------------------------------------------------------------------------------------ who owns a page (docs/TEAM_WAVE_1225.md)
OWNERS = [
    (r"^renaissance/hubs/(terrain|vol|calendar|brain|liquidity)\b", "t-hubs-a"),
    (r"^renaissance/hubs/", "t-hubs-b"),
    (r"^(index\.html$|renaissance/(index|home\w*|today)\.html|settings/)", "t-home"),
    (r"^(renaissance/(trading|activity|livechart)|nq/index|nq/$|nq/nqdesk)", "t-trading"),
    (r"^(renaissance/bots|nq/(brains?|live|alerts|pchealth)\b|pc/|kalshi)", "t-bots"),
    (r"^nq/(terminal|flow3d|replay|trainer)", "t-terminal"),
    (r"^(renaissance/mffu|nq/(accounts|payouts|week)\b|journal/|research/)", "t-accounts"),
    (r"^(renaissance/(money|portfolio)|ledger/|business/)", "t-money"),
    (r"^(renaissance/(data|graph|brainview|observatory)|dataroom|deepfield/|memelab/|nq/(market|orderflow))", "t-dataroom"),
    (r"^(renaissance/(more|night|super|memory|os/)|jarvis/|videos/|widget/)", "t-jarvis"),
    (r"^renaissance/planner", "t-planner"),
    (r"^(renaissance/agency|agency/)", "t-agency"),
    (r"^renaissance/(personal|google-setup)", "t-personal"),
]


def owner(page):
    return next((lane for pat, lane in OWNERS if re.search(pat, page)), "no lane (captain)")


# ------------------------------------------------------------------------------------------------ pages and links on disk
def rooms_pages(web=WEB):
    s = open(os.path.join(web, "renaissance", "rooms.js"), encoding="utf-8").read()
    data = json.loads(re.search(r"/\*ROOMS\*/(.*?)/\*END ROOMS\*/", s, re.S).group(1))
    out = ["renaissance/home.html"]
    for room in data:
        for it in room["items"]:
            f = resolve("renaissance/home.html", it["href"])[0]
            if f and f not in out:
                out.append(f)
    return out


def resolve(page, href):
    """(file under the site, #part) of a link on `page`; (None, reason) when it leaves the site"""
    u = urllib.parse.urlsplit(urllib.parse.urljoin("http://site.local/" + page, href.strip()))
    if u.netloc != "site.local":
        return None, u.geturl()
    p = urllib.parse.unquote(u.path).lstrip("/")
    if p == "" or p.endswith("/"):
        p += "index.html"
    return p, urllib.parse.unquote(u.fragment)


@functools.lru_cache(maxsize=None)
def _html(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            return fh.read()
    except OSError:
        return ""


def stub_target(path):
    """where a redirect page leads ('' = this is a real page)"""
    h = _html(path)
    if len(h) > 6000:
        return ""
    m = re.search(r'http-equiv=["\']?refresh["\']?[^>]*url=([^"\'>\s]+)', h, re.I) or re.search(r'location\.replace\(\s*["\']([^"\']+)["\']\s*[);+]', h)
    body = re.sub(r"<head\b.*?</head>|<script\b.*?</script>|<style\b.*?</style>", "", h, flags=re.S | re.I)
    return m.group(1) if m and len(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip()) < 300 else ""


def check_link(page, href, web=WEB, exists=None):
    """'' when the address is good, else what is wrong with it (in plain words). Never opens anything."""
    href = (href or "").strip()
    if href in ("", "#", "#top") or href.lower().startswith("javascript:"):
        return ""                                           # a button in a link's clothes: the tap decides
    sch = urllib.parse.urlsplit(href).scheme.lower()
    if sch in ("http", "https"):
        u = urllib.parse.urlsplit(href)
        if u.hostname in ("127.0.0.1", "localhost"):
            return ""
        return "" if u.hostname and "." in u.hostname and " " not in href and "undefined" not in href and "null" not in u.path.split("/") else f"bad outside address {href[:80]}"
    if sch in ("mailto", "tel", "sms"):
        return "" if re.search(r"[\w.+-]+@[\w-]+\.\w+", href) or re.search(r"\d{3}", href) or re.match(r"(mailto|sms):[?&]", href) else f"empty {sch} link"
    if sch in SCHEMES + ("blob", "data"):
        return ""
    if sch:
        return f"unknown address type {href[:60]}"
    f, frag = resolve(page, href)
    if f is None:
        return ""
    exists = exists or (lambda p: os.path.isfile(os.path.join(web, p)))
    seen = set()
    while True:
        if not exists(f):
            if not os.path.splitext(f)[1] and exists(f + "/index.html"):
                f += "/index.html"
            elif not os.path.splitext(f)[1] and exists(f + ".html"):
                f += ".html"
            else:
                return f"page does not exist: {f}"
        to = stub_target(os.path.join(web, f)) if f.endswith(".html") else ""
        if not to or f in seen:
            return ""
        seen.add(f)
        g, _ = resolve(f, to)
        if g is None or "'" in to:
            return ""
        f = g


def linked_pages(page, web=WEB):
    h = re.sub(r"<!--.*?-->", "", _html(os.path.join(web, page)), flags=re.S)
    return [u for u in re.findall(r'<a\b[^>]*\bhref="([^"]+)"', h)]


def as_page(page, href, web=WEB):
    """the real page a link opens (redirects followed), or None"""
    if urllib.parse.urlsplit(href).scheme or href.startswith("#"):
        return None
    f, _ = resolve(page, href)
    for _ in range(4):
        if not f or ASSET.search(f):
            return None
        p = os.path.join(web, f)
        if not os.path.isfile(p):
            return None
        to = stub_target(p)
        if not to:
            return f if f.endswith(".html") else None
        f = resolve(f, to)[0]
    return None


# ------------------------------------------------------------------------------------------------ the local site
class Site(Quiet):
    live, cache, misses = False, {}, None

    def do_GET(self):
        path = self.translate_path(self.path)
        if self.live and not os.path.exists(path) and re.search(r"\.(json|jsonl|md|txt|csv|png|jpe?g|webp)$", path):
            rel = urllib.parse.urlsplit(self.path).path.lstrip("/")
            if rel not in self.cache:
                try:
                    with urllib.request.urlopen(LIVE + rel, timeout=15) as r:
                        self.cache[rel] = (r.status, r.headers.get("Content-Type", "application/json"), r.read())
                except Exception:  # noqa: BLE001
                    self.cache[rel] = (404, "", b"")
            st, typ, body = self.cache[rel]
            if st == 200:
                self.send_response(200)
                self.send_header("Content-Type", typ)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except OSError:
                    pass
                return
        try:
            super().do_GET()
        except (BrokenPipeError, ConnectionResetError):
            pass


def serve(web, live=False):
    H = type("H", (Site,), {"live": live, "cache": {}})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=web))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


# ------------------------------------------------------------------------------------------------ in the page
INIT = r"""(() => {
  const W = window, B = W.__br = { fx: [], amb: new Map(), log: [], on: false, clicky: new WeakSet(), t0: 0, first: 0 };
  const top = (() => { try { return W.top === W; } catch (e) { return false; } })();
  const fx = (n) => { if (B.on) { B.fx.push(n); if (!B.first) B.first = performance.now(); } };
  const add = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (t, f, o) { if (t === 'click' && this instanceof Element) B.clicky.add(this); return add.call(this, t, f, o); };
  /* software 3D at full speed starves the taps: about 14 frames a second is plenty for a robot */
  const RAF = W.requestAnimationFrame.bind(W), CAF = W.cancelAnimationFrame.bind(W);
  const frames = new Map();                                            // our id -> the browser's own: a page that cancels a frame (Pause) must really stop
  W.requestAnimationFrame = (f) => { const i = setTimeout(() => frames.set(i, RAF((t) => { frames.delete(i); f(t); })), 55); return i; };
  W.cancelAnimationFrame = (i) => { clearTimeout(i); if (frames.has(i)) { CAF(frames.get(i)); frames.delete(i); } };
  const wrap = (o, k, n) => { try { const g = o[k]; if (typeof g !== 'function') return; o[k] = function (...a) { fx(n); return g.apply(this, a); }; } catch (e) { /* */ } };
  const stub = (o, k, n, v) => { try { Object.defineProperty(o, k, { configurable: true, writable: true, value: (...a) => { fx(n); return v(a); } }); } catch (e) { /* */ } };
  stub(W, 'open', 'new tab', (a) => { B.opened = String(a[0] || ''); return null; });
  stub(navigator, 'share', 'share sheet', () => Promise.resolve());
  stub(navigator, 'canShare', 'share sheet', () => true);
  try { if (navigator.clipboard) { stub(navigator.clipboard, 'writeText', 'copied', () => Promise.resolve()); stub(navigator.clipboard, 'write', 'copied', () => Promise.resolve()); } } catch (e) { /* */ }
  stub(document, 'execCommand', 'copied', () => true);                       // the real one can hang a headless browser
  wrap(W, 'fetch', 'request'); wrap(XMLHttpRequest.prototype, 'send', 'request');
  wrap(HTMLMediaElement.prototype, 'play', 'plays'); wrap(HTMLMediaElement.prototype, 'pause', 'pauses');
  if (W.AudioScheduledSourceNode) wrap(W.AudioScheduledSourceNode.prototype, 'start', 'sound');
  for (const n of ['AudioBufferSourceNode', 'OscillatorNode']) if (W[n] && Object.prototype.hasOwnProperty.call(W[n].prototype, 'start')) wrap(W[n].prototype, 'start', 'sound');
  if (W.speechSynthesis) { wrap(W.speechSynthesis, 'speak', 'speaks'); wrap(W.speechSynthesis, 'cancel', 'speech'); }
  wrap(Element.prototype, 'requestFullscreen', 'full screen');
  wrap(Storage.prototype, 'setItem', 'saved'); wrap(Storage.prototype, 'removeItem', 'saved');
  wrap(history, 'pushState', 'moved'); wrap(history, 'replaceState', 'moved'); wrap(history, 'back', 'went back');
  add.call(W, 'hashchange', () => fx('moved'));
  add.call(document, 'scroll', () => fx('scrolled'), true);
  for (const t of ['input', 'change', 'toggle']) add.call(document, t, () => fx('switched'), true);
  if (!top) return;
  /* a jump to another app (scriptable:, shortcuts:, calshow:) is written down and stopped: a half-open one hangs the browser */
  if (W.navigation) navigation.addEventListener('navigate', (e) => { const u = e.destination.url; if (!/^(https?|about|blob|data):/.test(u)) { fx('opens an app'); B.opened = u; if (e.cancelable) e.preventDefault(); } });
  /* every change of the page: [node, what, value before]; a change that goes back to what it was (a press look) is no answer */
  const what = (m) => (m.type === 'attributes' ? 'a:' + m.attributeName : m.type);
  const start = () => {
    new MutationObserver((l) => {
      const now = performance.now();
      for (const m of l) {
        const w = what(m);
        if (!B.on) { let s = B.amb.get(m.target); if (!s) B.amb.set(m.target, s = new Set()); s.add(w); continue; }
        if (B.amb.get(m.target) && B.amb.get(m.target).has(w)) continue;
        if (m.type === 'childList' && ![...m.addedNodes, ...m.removedNodes].some((n) => n.nodeType === 1 || (n.nodeType === 3 && n.data.trim()))) continue;
        B.log.push([m.target, w, m.type === 'attributes' ? m.target.getAttribute(m.attributeName) : m.type === 'characterData' ? m.target.data : null, m.oldValue, m.addedNodes, m.removedNodes]);
        if (!B.first) B.first = now;
      }
    }).observe(document, { subtree: true, childList: true, attributes: true, characterData: true, attributeOldValue: true, characterDataOldValue: true });
  };
  start();
  const SEL = 'a[href], button, summary, select, textarea, input:not([type=hidden]), label[for], [role=button], [role=link], [role=tab], [role=switch], [role=radio], [role=checkbox], [role=menuitem], [role=option], [onclick]';
  const txt = (e) => (e.getAttribute('aria-label') || (e.innerText || '').trim() || e.title || e.placeholder || e.value || (e.querySelector && e.querySelector('img[alt]') || {}).alt || e.id || (e.getAttribute('class') || '')).toString().replace(/\s+/g, ' ').trim().slice(0, 60);
  const shown = (e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && (!e.checkVisibility || e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) && !e.closest('[inert],[aria-hidden=true]'); };
  const fam = (e) => e.tagName + '.' + (e.getAttribute('class') || '').replace(/\d+/g, '#').split(/\s+/).slice(0, 2).join('.') + '<' + (e.parentElement ? e.parentElement.tagName + '.' + (e.parentElement.getAttribute('class') || '').split(/\s+/)[0] : '');
  const isOn = (e) => /^(true|page|step|location)$/.test(e.getAttribute('aria-selected') || '') || /^(page|true|step|location)$/.test(e.getAttribute('aria-current') || '') || (e.getAttribute('aria-pressed') === 'true') || (e.getAttribute('aria-checked') === 'true') || /(^|\s)(on|active|sel|selected|is-on|is-active|current|cur)(\s|$)/.test(e.getAttribute('class') || '') || (e.type === 'radio' && e.checked);
  B.list = () => {
    const set = new Set(document.querySelectorAll(SEL));
    for (const e of document.body ? document.body.querySelectorAll('*') : []) {
      if (set.has(e) || e.ownerSVGElement) continue;
      const own = B.clicky.has(e) || typeof e.onclick === 'function';
      const hand = getComputedStyle(e).cursor === 'pointer' && (!e.parentElement || getComputedStyle(e.parentElement).cursor !== 'pointer');
      if (!own && !hand) continue;
      if (e.closest('a[href],button,label,summary,[role=button],[role=tab]')) continue;                 // part of a control already listed
      if (!hand && (e.querySelector('a[href],button,input,select,[role=button]') || e.tagName === 'BODY' || e.tagName === 'MAIN')) continue;   // a container that listens for its children
      const r = e.getBoundingClientRect(); if (!hand && r.width * r.height > 0.6 * innerWidth * innerHeight) continue;
      set.add(e);
    }
    B.keep = !B.old; if (B.keep) B.old = new WeakSet();              // the first look at a state: what comes later is new, a changed label is not
    const n = {}, out = []; B.map = new Map();
    for (const e of set) {
      if (!shown(e) || (e.tagName === 'A' && /^#/.test(e.getAttribute('href') || '') && /^skip\b/i.test(txt(e)))) continue;      // the keyboard's skip link lives off screen
      if (e.tagName === 'LABEL' && e.control && set.has(e.control) && shown(e.control)) continue;
      const lab = txt(e), dt = ['data-tab', 'data-view', 'data-go', 'data-act', 'data-k', 'data-id'].map((a) => e.getAttribute(a) || '').join(',');
      const href = e.tagName === 'A' ? e.getAttribute('href') : null;
      let k = [e.tagName.toLowerCase(), e.id, e.id ? '' : lab.replace(/[\d.,:+-]+/g, '#').slice(0, 40), dt, href || ''].join('|');
      n[k] = (n[k] || 0) + 1; if (n[k] > 1) k += '|' + n[k];
      B.map.set(k, e);
      const r = e.getBoundingClientRect(), s = getComputedStyle(e);
      const born = !B.old.has(e); if (B.keep) B.old.add(e);
      out.push({ k, born, lab, href, tag: e.tagName.toLowerCase(), type: e.type || '', role: e.getAttribute('role') || '', id: e.id, cls: (e.getAttribute('class') || '').slice(0, 60), fam: fam(e), on: isOn(e), popup: /true|menu|dialog/.test(e.getAttribute('aria-haspopup') || ''),
        off: !!e.disabled || e.getAttribute('aria-disabled') === 'true' || s.pointerEvents === 'none', w: Math.round(r.width), h: Math.round(r.height), soft: !e.matches(SEL), blank: e.target === '_blank', dl: e.hasAttribute('download'),
        inline: e.tagName === 'A' && s.display === 'inline' && !!e.closest('p,li,td,small,dd,figcaption') });
    }
    return out;
  };
  const name = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + ((e.getAttribute('class') || '') ? '.' + e.getAttribute('class').trim().split(/\s+/).slice(0, 2).join('.') : '');
  B.aim = async (k) => {
    if (!B.map) B.list();
    let e = B.map.get(k);
    if (!e || !e.isConnected) { B.list(); e = B.map.get(k); }
    B.tgt = e;
    if (!e) return { gone: 1 };
    const inView = (r) => r.top >= 4 && r.bottom <= innerHeight - 4 && r.left >= 0 && r.right <= innerWidth;
    if (!inView(e.getBoundingClientRect())) e.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
    const beat = () => new Promise((r) => RAF(() => RAF(r)));
    await beat();
    if (!shown(e)) return { gone: 1 };
    const inp = e.control || e, mine = (t) => !!t && (e.contains(t) || t === inp || (t.closest && t.closest('label') && t.closest('label').control === e));
    let r, cx, cy, hit = null, over = null;
    const spots = e.type === 'range' ? [[.8, .5], [.3, .5]] : [[.5, .5], [.25, .5], [.75, .5], [.5, .25], [.5, .75], [.12, .2], [.88, .2], [.12, .8], [.88, .8]];   // a slider's middle may be where it already is
    const probe = () => {
      r = [...e.getClientRects()].sort((a, b) => b.width * b.height - a.width * a.height)[0] || e.getBoundingClientRect(); cx = r.left + r.width / 2; cy = r.top + r.height / 2; over = null;
      for (const [fx0, fy] of spots) {
        const x = r.left + r.width * fx0, y = r.top + r.height * fy; if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) continue;
        const t = document.elementFromPoint(x, y);
        if (mine(t)) { hit = [x, y]; return; }
        if (t && !over) over = t;
      }
    };
    probe();
    for (const block of ['center', 'start', 'end']) { if (hit) break; e.scrollIntoView({ block, inline: 'center', behavior: 'instant' }); await beat(); probe(); }
    if (!hit) { scrollTo({ top: 0, behavior: 'instant' }); await beat(); probe(); }     // under a bar: scroll it clear, as a thumb would
    const layer = (n) => { for (; n && n !== document.documentElement; n = n.parentElement) if (n.tagName === 'DIALOG' || getComputedStyle(n).position === 'fixed') return n; return null; };
    const behind = !hit && !!over && !!layer(over) && layer(over) !== layer(e);
    const at = (dx, dy) => { const x = cx + dx, y = cy + dy; return x < 0 || y < 0 || x >= innerWidth || y >= innerHeight ? false : mine(document.elementFromPoint(x, y)); };
    const wide = r.width >= 43.5 || (at(-21, 0) && at(21, 0)), tall = r.height >= 43.5 || (at(0, -21) && at(0, 21));      // a bigger invisible touch area counts
    return { hit, behind, over: hit ? null : over ? name(over) : 'off screen', small: !(wide && tall), w: Math.round(r.width), h: Math.round(r.height), box: [r.left, r.top, r.width, r.height], center: !!hit && hit[0] === cx && hit[1] === cy };
  };
  B.fill = (k) => {
    const e = B.map.get(k); if (!e || !/^(BUTTON|INPUT)$/.test(e.tagName) || (e.tagName === 'INPUT' && e.type !== 'submit')) return;
    const Q = 'input:not([type]),input[type=text],input[type=search],input[type=number],input[type=email],input[type=tel],input[type=url],input[type=date],input[type=time],textarea';
    let box = e.closest('form'); for (let n = e.parentElement, i = 0; !box && n && i < 3; n = n.parentElement, i++) if (n.querySelector(Q)) box = n;
    if (!box) return;
    for (const f of box.querySelectorAll(Q)) {
      if (f.value || f.disabled || f.readOnly) continue;
      f.value = { number: f.min || '1', email: 'a@example.com', tel: '5550100', url: 'https://example.com', date: '2027-01-04', time: '09:00' }[f.type] || 'test';
      f.dispatchEvent(new Event('input', { bubbles: true })); f.dispatchEvent(new Event('change', { bubbles: true }));
    }
  };
  B.arm = () => { B.fx = []; B.log = []; B.first = 0; B.opened = ''; B.t0 = performance.now(); B.url = location.href; B.foc = document.activeElement; B.on = true; };
  B.read = () => {
    const e = [...new Set(B.fx)];
    const start = new Map();
    let changed = 0;
    for (const [t, w, , old, a, rm] of B.log) {
      if (w === 'childList') { for (const x of a) if (x.isConnected && !(x.nodeType === 3 && !x.data.trim()) && !/^(SCRIPT|LINK|STYLE|META)$/.test(x.nodeName) && !/ripple|press/i.test((x.getAttribute && x.getAttribute('class')) || '')) changed++; for (const x of rm) if (!x.isConnected && !/ripple|press/i.test((x.getAttribute && x.getAttribute('class')) || '') && !(x.nodeType === 3 && !x.data.trim())) changed++; continue; }
      let m = start.get(t); if (!m) start.set(t, m = {}); if (!(w in m)) m[w] = old;
    }
    for (const [t, m] of start) for (const w in m) { const now = w[0] === 'a' ? t.getAttribute(w.slice(2)) : t.data; if ((now || '') !== (m[w] || '') && t.isConnected) changed++; }
    if (changed) e.push('page changed');
    if (location.href !== B.url) e.push('moved');
    const f = document.activeElement; if (f && (f !== B.foc || f === B.tgt) && /^(INPUT|TEXTAREA|SELECT)$/.test(f.tagName)) e.push('field ready');
    return { e, ms: B.first ? Math.round(B.first - B.t0) : null, opened: B.opened, changed };
  };
  B.off = () => { B.on = false; B.log = []; };
})()"""


def norm(info):
    return {k: info[k] for k in ("k", "lab", "href", "tag", "role", "id", "cls", "w", "h", "soft")}


class Tab:
    """one page in one state: a fresh context, the page, the taps that lead to the state"""

    def __init__(self, br, base, page, path, opt):
        self.base, self.page = base, page
        self.nav, self.errs, self.http, self.extra, self.ready = [], [], [], [], False
        self.ctx = br.new_context(viewport=VIEW, device_scale_factor=1, is_mobile=True, has_touch=True, reduced_motion="no-preference" if opt.get("motion") else "reduce", service_workers="block", accept_downloads=False)
        self.ctx.set_default_timeout(20000)
        self.ctx.add_init_script(INIT)
        if not opt.get("motion"):
            self.ctx.add_init_script("try { localStorage.setItem('oly.motion', 'still'); } catch (e) { /* no storage */ }")          # the pages follow his word about motion, not the browser's (renaissance/motion.js)
        if opt.get("theme"):
            self.ctx.add_init_script("try{if(!localStorage.getItem('ren.theme'))localStorage.setItem('ren.theme',%s)}catch(e){}" % json.dumps(opt["theme"]))
        # only page moves and outside requests come through here: every other file goes straight to the local site (3x faster loads)
        self.ctx.route(re.compile(re.escape(base) + r"([^?#]*(/|\.html?)|([^?#]*/)?[^?#./]*)([?#].*)?$"), self.route)
        self.ctx.route(re.compile(r"^(?!data:|blob:|about:|" + re.escape(base) + ")"), self.route)
        self.ctx.route_web_socket(re.compile(".*"), lambda ws: None)               # a socket that never answers: nothing leaves
        self.p = p = self.ctx.new_page()
        p.on("pageerror", lambda e: self.errs.append(str(e)[:200]) if not re.search(r"Service worker is disabled because the context is sandboxed|Transition was (aborted|skipped)", str(e)) else None)   # both made by the robot: its worker block, its stopped page moves
        p.on("console", lambda m: self.errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
        p.on("response", lambda r: self.http.append(f"{r.status} {urllib.parse.urlsplit(r.url).path}") if r.status >= 400 and r.url.startswith(base) and "favicon" not in r.url else None)
        p.on("dialog", lambda d: (self.extra.append("dialog"), d.dismiss()))
        p.on("filechooser", lambda f: self.extra.append("file picker"))
        p.on("download", lambda d: self.extra.append("download"))
        self.ctx.on("page", lambda q: self.extra.append("new tab") if q != p else None)
        t = time.time()
        p.goto(base + page, wait_until="domcontentloaded", timeout=30000)
        try:
            p.wait_for_load_state("load", timeout=9000)
        except Exception:  # noqa: BLE001
            pass
        self.settle(2.6)
        self.load_s = round(time.time() - t, 1)
        p.evaluate("__br.amb.clear()")                   # what moves by itself is learned from here on, not from the page being drawn
        self.ready = True
        self.load_errs, self.load_http = list(self.errs), list(self.http)
        self.state_ok = True
        if path:
            p.evaluate("__br.list()")                   # what was there before the taps: only what they bring up belongs to this state
        for k in path:
            a = p.evaluate("(k) => __br.aim(k)", k)
            if not a.get("hit"):
                self.state_ok = False
                break
            p.touchscreen.tap(*a["hit"])
            self.settle(1.2)
        if path:
            p.evaluate("__br.amb.clear()")              # what the opening taps drew is not background

    def route(self, r):
        q = r.request
        u = q.url
        if u.startswith(self.base):
            if self.ready and q.is_navigation_request():
                main = True
                try:
                    main = q.frame.parent_frame is None
                except Exception:  # noqa: BLE001
                    pass
                if main:
                    self.nav.append(u)
                    return r.fulfill(status=204, body="")          # the move is written down, the page stays where it is
            return r.continue_()
        if u.startswith(("data:", "blob:", "about:")):
            return r.continue_()
        if q.is_navigation_request():
            self.nav.append(u)
            return r.fulfill(status=204, body="")
        if "ntfy.sh" in u:
            return r.fulfill(status=200, body="{}", headers={"access-control-allow-origin": "*"})
        return r.abort()

    def settle(self, top):
        """until the number of elements stands still for 300 ms (never longer than `top` seconds)"""
        end, last, same = time.time() + top, None, 0
        while time.time() < end and same < 2:
            self.p.wait_for_timeout(150)
            try:
                n = self.p.evaluate("document.getElementsByTagName('*').length")
            except Exception:  # noqa: BLE001
                n = None
            same = same + 1 if n == last else 0
            last = n

    def close(self):
        try:
            self.ctx.close()
        except Exception:  # noqa: BLE001
            pass

    def tap(self, k, slow=False):
        """one real touch -> {verdict parts}"""
        p = self.p
        a = p.evaluate("(k) => __br.aim(k)", k)
        if a.get("gone") or not a.get("hit"):
            return a
        clip = None
        if slow:                                                    # the second try: a picture before and after, on a page that stands still
            p.evaluate("(k) => __br.fill(k)", k)                    # an empty form has nothing to save or ask: write something first
            p.wait_for_timeout(700)
            clip = lambda: p.screenshot(timeout=8000)  # noqa: E731
            s0, s1 = clip(), (p.wait_for_timeout(500), clip())[1]
        else:
            p.wait_for_timeout(60)
        self.nav, self.extra, e0 = [], [], len(self.errs)
        p.evaluate("__br.arm()")
        p.touchscreen.tap(*a["hit"])
        r = None
        for ms in ((120, 200, 500) if not slow else (400, 1200)):
            p.wait_for_timeout(ms)
            r = p.evaluate("__br.read()")
            if self.nav or self.extra or set(r["e"]) - SILENT:
                break
        eff = list(dict.fromkeys((["goes to"] if self.nav else []) + self.extra + r["e"]))
        if slow and not set(eff) - SILENT:
            still = 1 - _diff(s0, s1)
            if _diff(s1, clip()) > 0.002 and still > 0.9995:
                eff.append("picture changed")
        p.evaluate("__br.off()")
        return {**a, "eff": eff, "ms": r["ms"], "nav": self.nav[0] if self.nav else r["opened"], "errs": self.errs[e0:e0 + 3], "changed": r["changed"]}


def _diff(a, b):
    """share of pixels that differ clearly between two pictures"""
    import numpy as np
    from PIL import Image
    x, y = (np.asarray(Image.open(io.BytesIO(i)).convert("RGB")).astype(int) for i in (a, b))
    return 1.0 if x.shape != y.shape else float((abs(x - y).max(axis=2) > 24).mean())


# ------------------------------------------------------------------------------------------------ the worker
def run_job(br, base, job, opt):
    """job = {page, path, keys (None: look first)}. -> {rows, seen: controls of this state, more: controls not tapped yet, states}"""
    page, path, born = job["page"], job["path"], time.time()
    res = {"page": page, "path": path, "rows": [], "states": [], "rest": [], "first": job["keys"] is None}
    tab = Tab(br, base, page, path, opt)
    try:
        if not tab.state_ok:
            res["lost"] = True
            return res
        ctl = tab.p.evaluate("__br.list()")
        if job["keys"] is None:
            known = set(job["known"])
            fam, todo, skipped = collections.Counter(), [], 0
            size = collections.Counter(c["fam"] for c in ctl)
            for c in ctl:
                if c["k"] in known or (path and not c["born"]):
                    continue
                fam[c["fam"]] += 1
                if size[c["fam"]] > MANY and fam[c["fam"]] > FAMILY and not (c["id"] and c["tag"] == "button"):
                    c["sampled"] = True
                    skipped += 1
                todo.append(c)
            res["controls"], res["title"] = todo, tab.p.title()
            res["load"] = {"errs": tab.load_errs[:6], "http": sorted(set(tab.load_http))[:12], "s": tab.load_s, "controls": len(ctl), "sampled": skipped,
                           "wide": tab.p.evaluate("document.scrollingElement.scrollWidth") - VIEW["width"]}
            keys = [c["k"] for c in todo if not c.get("sampled")]
            keys, res["rest"] = keys[:CHUNK], keys[CHUNK:]
        else:
            keys = job["keys"]
        info = {c["k"]: c for c in ctl}
        base_set = set(info)
        fresh = True

        def again():
            nonlocal tab, fresh
            tab.close()
            tab = Tab(br, base, page, path, opt)
            tab.p.evaluate("__br.list()")
            fresh = True

        for i, k in enumerate(keys):
            if time.time() > opt["end"] or time.time() - born > 40:                # out of time, or a heavy page: another job goes on from here
                res["rest"] += keys[i:]
                break
            c = info.get(k) or {"k": k, "lab": k.split("|")[2], "href": None, "tag": k.split("|")[0], "role": "", "id": "", "cls": "", "w": 0, "h": 0, "soft": False}
            row = {**norm(c), "page": page, "path": path}
            sch = urllib.parse.urlsplit(c["href"] or "").scheme
            if c.get("off"):
                res["rows"].append({**row, "v": "off"})
                continue
            if c["href"] and sch and sch != "javascript":                    # leaves the site: the address only, never opened
                a = tab.p.evaluate("(k) => __br.aim(k)", k)
                if not a.get("hit") and not a.get("gone") and not fresh:
                    again()
                    a = tab.p.evaluate("(k) => __br.aim(k)", k)
                res["rows"].append({**row, "v": "ok" if a.get("hit") or a.get("gone") else "behind" if path and a.get("behind") else "covered", "eff": ["outside link"], "over": a.get("over"), "small": a.get("small") and not c["inline"]})
                continue
            try:
                t = tab.tap(k)
                if (t.get("gone") or not t.get("hit") or not set(t["eff"]) - SILENT) and not c.get("on"):
                    again()                                                  # from a fresh page, slowly, with pictures
                    t = tab.tap(k, slow=True)
                    fresh = False
            except Exception as e:  # noqa: BLE001
                res["rows"].append({**row, "v": "robot error", "why": str(e)[:160]})
                again()
                continue
            if t.get("gone"):
                res["rows"].append({**row, "v": "gone"})
                continue
            row.update(small=bool(t.get("small")) and not c.get("inline"), w=t["w"], h=t["h"])
            if not t.get("hit"):
                res["rows"].append({**row, "v": "behind" if path and (t.get("behind") or (c["soft"] and t["over"] == "off screen")) else "covered", "over": t["over"]})
                again()
                continue
            v = "ok" if set(t["eff"]) - SILENT else ("on already" if c.get("on") else "dead")
            if v == "dead" and c["soft"] and c["tag"] in ("svg", "canvas"):
                v = "picture"
            if t["errs"]:
                v = "error"
            res["rows"].append({**row, "v": v, "eff": t["eff"], "ms": t["ms"], "nav": t["nav"].replace(base, "") if t["nav"] else "", "errs": t["errs"]})
            fresh = False
            if t["eff"] or t["errs"]:
                try:
                    now = tab.p.evaluate("__br.list()")
                    ks = {x["k"] for x in now}
                except Exception:  # noqa: BLE001
                    again()
                    continue
                new = {x["k"] for x in now if x["born"]} - base_set
                if new and not t["nav"] and len(path) < MAX_DEPTH:
                    res["states"].append({"path": path + [k], "new": sorted(new)})
                if ks != base_set or t["changed"] > 6:
                    again()
    finally:
        tab.close()
    return res


def family(pid):
    """a process of ours and everything it started (Linux /proc; elsewhere just itself)"""
    out = [pid]
    for p in out:
        try:
            for t in os.listdir(f"/proc/{p}/task"):
                with open(f"/proc/{p}/task/{t}/children") as fh:
                    out += [int(x) for x in fh.read().split()]
        except OSError:
            pass
    return out


def worker(pipe, base, opt):
    import signal
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    from playwright.sync_api import sync_playwright
    from tests.browser_kit import chrome_exe
    args = ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--mute-audio", "--no-proxy-server",
            "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1"]
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=chrome_exe(), args=args)
        while True:
            job = pipe.recv()
            if job is None:
                break
            t = time.time()
            try:
                r = run_job(br, base, job, opt)
            except Exception as e:  # noqa: BLE001
                r = {"page": job["page"], "path": job["path"], "rows": [], "states": [], "rest": job["keys"] or [], "fail": str(e)[:200], "first": job["keys"] is None}
                if not br.is_connected():
                    br = pw.chromium.launch(executable_path=chrome_exe(), args=args)
            r["s"] = round(time.time() - t, 1)
            pipe.send(r)
        br.close()


# ------------------------------------------------------------------------------------------------ the lead
def crawl(pages, web=WEB, jobs=5, budget=330, live=False, theme=None, hop=True, log=print, motion=False):
    srv = serve(web, live)
    base = f"http://127.0.0.1:{srv.server_port}/"
    t0 = time.time()
    opt = {"end": t0 + budget, "theme": theme, "motion": motion}
    ctxm = mp.get_context("spawn")
    crew = []

    def hire():
        mine, theirs = ctxm.Pipe()
        p = ctxm.Process(target=worker, args=(theirs, base, opt), daemon=True)
        p.start()
        theirs.close()
        crew.append({"proc": p, "pipe": mine, "job": None, "t": 0})

    def fire(w):
        """a page whose script never gives control back freezes its worker: stop that one (and only its own browser)"""
        for pid in family(w["proc"].pid)[1:]:
            try:
                os.kill(pid, 9)
            except OSError:
                pass
        w["proc"].kill()
        w["proc"].join(3)
        crew.remove(w)
    for _ in range(jobs):
        hire()
    P, first, second, left, kinds = {}, collections.deque(), collections.deque(), [], collections.Counter()

    def add_page(f, frm=None):
        if f in P:
            return
        if frm:                                                    # 4,800 generated lead pages are one template: 2 of a kind are enough
            kind = os.path.dirname(os.path.dirname(f)) if f.endswith("/index.html") and f.count("/") > 2 else os.path.dirname(f) if f.count("/") > 1 else f
            kinds[kind] += 1
            if kinds[kind] > (2 if kind in ("agency/f", "agency/audit") else 12):
                return
        P[f] = {"page": f, "lane": owner(f), "from": frm, "rows": [], "links": {}, "known": set(), "claimed": set(), "states": 0, "load": None, "fails": []}
        queue_of(f).append({"page": f, "path": [], "keys": None, "known": []})
    queue_of = lambda f: second if P[f]["from"] else first  # noqa: E731    (the pages he opens from the menu go first)
    for f in pages:
        add_page(f)
    roots = set(P)
    if hop:
        for f in list(P):
            for u in linked_pages(f, web):
                g = as_page(f, u, web)
                if g:
                    add_page(g, f)
    try:
        while first or second or any(w["job"] for w in crew):
            for w in crew:
                if not w["job"] and (first or second):
                    j = (first or second).popleft()
                    if j["keys"] is None:
                        j["known"] = sorted(P[j["page"]]["known"])
                    w["job"], w["t"] = j, time.time()
                    w["pipe"].send(j)
            got = [w for w in crew if w["job"]]
            ready = mp.connection.wait([w["pipe"] for w in got], timeout=2)
            r = None
            for w in got:
                j = w["job"]
                frozen = time.time() - w["t"] > min(JOB_S, max(25, opt["end"] + 25 - w["t"]))
                if w["pipe"] in ready:
                    try:
                        r = w["pipe"].recv()
                        w["job"] = None
                        break
                    except (EOFError, OSError):
                        frozen = True
                if frozen:
                    fire(w)
                    hire()
                    r = {"page": j["page"], "path": j["path"], "rows": [], "states": [], "rest": [], "fail": f"the page froze the robot for {time.time() - w['t']:.0f} s", "first": j["keys"] is None, "s": round(time.time() - w["t"])}
                    left.append((j["page"], len(j["keys"] or []) or "a whole state"))
                    log(f"FROZEN {j['page']} path {j['path']} keys {(j['keys'] or [])[:3]}")
                    break
            if r is None:
                continue
            pg = P[r["page"]]
            pg["rows"] += r["rows"]
            if r.get("fail"):
                pg["fails"].append(r["fail"])
                if not r["path"] and r["first"] and len(pg["fails"]) < 2 and time.time() < opt["end"]:
                    first.appendleft({"page": r["page"], "path": [], "keys": None, "known": []})
            if r.get("load"):
                pg["states"] += 1
                if not r["path"]:
                    pg["load"], pg["title"] = r["load"], r["title"]
                for c in r["controls"]:
                    pg["known"].add(c["k"])
                    if c["href"]:
                        pg["links"].setdefault(c["href"], c["lab"])
                        g = as_page(r["page"], c["href"], web) if hop and r["page"] in roots else None
                        if g:
                            add_page(g, r["page"])
            late = time.time() > opt["end"]
            if r["rest"]:
                if late:
                    left.append((r["page"], len(r["rest"])))
                else:
                    queue_of(r["page"]).extend({"page": r["page"], "path": r["path"], "keys": r["rest"][i:i + CHUNK]} for i in range(0, len(r["rest"]), CHUNK))
            for s in r["states"]:
                new = [k for k in s["new"] if k not in pg["known"] and k not in pg["claimed"]]
                if new and not late and len(s["path"]) <= (1 if pg["from"] else MAX_DEPTH) and pg["states"] < (4 if pg["from"] else 24):
                    pg["claimed"].update(new)
                    queue_of(r["page"]).append({"page": r["page"], "path": s["path"], "keys": None, "known": []})
            if late:
                left += [(j["page"], len(j["keys"] or []) or "a whole state") for q in (first, second) for j in q]
                first.clear()
                second.clear()
            bad = sum(x["v"] in BAD for x in r["rows"])
            log(f"{time.time() - t0:5.0f}s {r['page'][:44]:44s} depth {len(r['path'])} taps {len(r['rows']):3d} bad {bad} ({r['s']} s){' FAIL ' + r['fail'] if r.get('fail') else ''}")
    finally:
        for w in list(crew):
            try:
                w["pipe"].send(None)
            except OSError:
                pass
        for w in list(crew):
            w["proc"].join(4)
            if w["proc"].is_alive():
                fire(w)
        srv.shutdown()
    for f, pg in P.items():
        pg["bad_links"] = sorted((h, lab, why) for h, lab in pg["links"].items() for why in [check_link(f, h, web)] if why)
        pg.pop("known")
        pg.pop("claimed")
        seen, rows = set(), []
        for x in pg["rows"]:                                   # a control met in two states counts once (the worst verdict stays)
            rows.append(x) if x["k"] not in seen else None
            seen.add(x["k"])
        pg["rows"] = rows
    return {"pages": P, "left": left, "seconds": round(time.time() - t0), "when": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}


BAD = ("dead", "covered", "error", "robot error")


def merge(files):
    """several runs in one list, later runs win: a page tapped again replaces its older taps, control by control"""
    out = {"pages": {}, "left": [], "seconds": 0, "when": ""}
    for f in files:
        with open(f, encoding="utf-8") as fh:
            r = json.load(fh)
        out["seconds"] += r["seconds"]
        out["when"] = max(out["when"], r["when"])
        for page, p in r["pages"].items():
            old = out["pages"].get(page)
            if old:
                rows = {x["k"]: x for x in old["rows"]}
                rows.update({x["k"]: x for x in p["rows"]})
                p = {**p, "rows": list(rows.values()), "load": p["load"] or old["load"], "bad_links": p["bad_links"] or ([] if p["load"] else old["bad_links"])}
            out["pages"][page] = p
    out["left"] = [(f, "all") for f, p in out["pages"].items() if not p["rows"]]
    return out


def no_money(t):
    return re.sub(r"[-+]?\$[\d,.]+", "$..", t)                 # the list is committed to a public repo


def label(x):
    lab = no_money((x["lab"] or x["id"] or x["cls"] or x["tag"]).replace("|", "/").replace("`", ""))
    where = x["tag"] + ("#" + x["id"] if x["id"] else "." + x["cls"].split()[0] if x["cls"].split() else "")
    via = " after " + " > ".join('"' + (k.split("|")[2] or k.split("|")[1] or k.split("|")[0])[:26] + '"' for k in x["path"]) if x["path"] else ""
    return f'"{lab[:48]}" (`{where}`){no_money(via)}'


def verdict(x):
    if x["v"] == "dead":
        return "does NOTHING he can see" + (f" (only: {', '.join(x['eff'])})" if x.get("eff") else "") + (" (not a real button, but it shows a hand / listens for a tap)" if x["soft"] else "")
    if x["v"] == "covered":
        return "cannot be tapped: it sits outside the screen" if x.get("over") == "off screen" else f"cannot be tapped: `{x.get('over')}` is on top"
    if x["v"] == "error":
        return "the tap throws: " + "; ".join(x["errs"])[:170]
    return "robot could not finish: " + x.get("why", "")


def totals(res):
    c = collections.Counter(x["v"] for p in res["pages"].values() for x in p["rows"])
    c["broken link"] = sum(len(p["bad_links"]) for p in res["pages"].values())
    c["small"] = sum(1 for p in res["pages"].values() for x in p["rows"] if x.get("small") and x["v"] not in ("off", "gone"))
    c["load error"] = sum(len(p["load"]["errs"]) for p in res["pages"].values() if p["load"])
    c["taps"] = sum(len(p["rows"]) for p in res["pages"].values())
    return c


def report(res):
    c = totals(res)
    out = ["# Button robot: what is dead or broken, by lane", "",
           f"{res['when']} · {len(res['pages'])} pages · {c['taps']} controls checked in {res['seconds']} s · **{c['dead']} dead · {c['covered']} covered · "
           f"{c['error']} throw an error · {c['broken link']} broken links** · {c['small']} under 44 px · {c['robot error']} the robot could not finish", "",
           "Rerun one lane: `python -X utf8 tools/button_robot.py --live-data --lane <lane> --out /tmp/robot`. A false alarm is possible where only a 3D canvas reacts: look before you change.", ""]
    lanes = collections.defaultdict(list)
    for p in res["pages"].values():
        lanes[p["lane"]].append(p)
    for lane in sorted(lanes):
        body, small, loads = [], [], []
        for p in sorted(lanes[lane], key=lambda p: p["page"]):
            lines = [f"  - {label(x)}: {verdict(x)}" for x in p["rows"] if x["v"] in BAD]
            lines += [f'  - link "{lab[:40]}" -> `{h[:90]}`: {why}' for h, lab, why in p["bad_links"]]
            if p["fails"] and not p["load"]:
                lines.append(f"  - the page did not open in the robot: {p['fails'][0]}")
            if p["load"]:
                lines += [f"  - error while loading: {e}" for e in p["load"]["errs"]]
                miss = [h for h in p["load"]["http"] if not h.endswith(".json")]
                lines += [f"  - missing file: {h}" for h in miss]
                if p["load"]["wide"] > 1:
                    lines.append(f"  - the page is {p['load']['wide']} px wider than the screen")
            if lines:
                body += [f"- **{p['page']}**"] + lines
            s = [x for x in p["rows"] if x.get("small") and x["v"] not in ("off", "gone")]
            if s:
                small.append(f"  - {p['page']}: " + ", ".join(f'"{no_money(x["lab"] or x["id"] or x["tag"])[:22]}" {x["w"]}x{x["h"]}' for x in s[:8]) + (f" and {len(s) - 8} more" if len(s) > 8 else ""))
        n = sum(line.startswith("  - ") for line in body)
        out += [f"## {lane}: {n} to fix", ""] + (body or ["- nothing dead or broken"])
        if small:
            out += ["- Under 44 px (works, hard to hit):"] + small
        out.append("")
    if res["left"]:
        agg = collections.Counter(p for p, _ in res["left"])
        out += ["## Not tested (time ran out)", "", "- " + ", ".join(sorted(agg)), ""]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pages")
    ap.add_argument("--lane")
    ap.add_argument("--merge", nargs="+", metavar="results.json", help="no run: put several runs' results.json into one list")
    ap.add_argument("--linked", action="store_true", help="only the pages the menu's pages link to")
    ap.add_argument("--motion", action="store_true", help="with the animations on (default: Reduce Motion)")
    ap.add_argument("--web", default=WEB)
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--budget", type=float, default=330)
    ap.add_argument("--live-data", action="store_true")
    ap.add_argument("--theme", choices=["light", "dark"])
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--name", default="BROKEN.md")
    a = ap.parse_args(argv)
    pages, hop = (a.pages.split(","), False) if a.pages else (rooms_pages(a.web), True)
    if a.lane:
        pages, hop = [f for f in dict.fromkeys(pages + [g for f in pages for u in linked_pages(f, a.web) for g in [as_page(f, u, a.web)] if g]) if owner(f) == a.lane], False
    if a.linked:
        menu, kinds = pages, collections.Counter()
        pages, hop = [], False
        for g in dict.fromkeys(g for f in menu for u in linked_pages(f, a.web) for g in [as_page(f, u, a.web)] if g and g not in menu):
            kinds[os.path.dirname(g)] += 1
            if not g.startswith("agency/audit/") or kinds["agency/audit"] <= 2:
                pages.append(g)
    res = merge(a.merge) if a.merge else crawl(pages, a.web, a.jobs, a.budget, a.live_data, a.theme, hop, motion=a.motion)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, a.name), "w", encoding="utf-8") as fh:
        fh.write(report(res))
    if os.path.abspath(a.out) != OUT:                      # every tap with its label: live numbers, so never into the public repo
        with open(os.path.join(a.out, "results.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, separators=(",", ":"), ensure_ascii=False)
    c = totals(res)
    print(dict(c), f"{res['seconds']} s ->", os.path.join(a.out, a.name))
    return 1 if c["dead"] + c["covered"] + c["error"] + c["broken link"] else 0


if __name__ == "__main__":
    sys.exit(main())
