"""OLYMPUS themes: ONE LOOK (tools/web_public/olympus/themes.js, owner 2026-12-18: "getting rid of all this old stuff ... I don't want
anything with it"). The old looks and their picker are gone: every page wears its area's Renaissance look ('night' in the area accent; Jarvis
keeps the default that paints nothing) and the ONE light / dark choice is renaissance/theme.js's ('ren.theme', tests/test_theme_switch.py).
Checks:
  a. data (node): ES5 / Safari 16 safe; one look offered (Renaissance); every old id reads as the default; no old look name and no serif /
     Didot / Mincho font stack left in the engine; every look has every token; the default's tokens equal olympus.css's; the pages load
     the engine (the apps before the kit, Jarvis / Zenith / Kalshi async) and the 3D apps take the tint
  r. retired picks (node + Chromium): a pick, a mix, the Gate's favourites, the grain layer and the head copies an older version saved are
     cleared at load and never painted; set / setMix / preview / grain store nothing; an older page in another tab writing one is cleared
     again; the next page's very first frame wears Renaissance
  b. contrast: the Renaissance look in every area accent passes WCAG AA for every text colour the pages show (page, panels, buttons)
  c. the default is today's look: the computed CSS variables equal tests/fixtures/olympus_default_vars.json
  f. the reach: the slot grid equals tools/theme_tokenize.py's; no stylesheet defines a slot; the tokenized sheets keep their fallbacks
  t2. the FIRST PAINT copies letter for letter; n. Renaissance is the default everywhere, also on a light phone
    python -X utf8 -m tests.test_olympus_themes [default] [first] [retired] [--regen]
"""
from __future__ import annotations

import functools
import glob
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
KIT = os.path.join(WEB, "olympus")
BASE = os.path.join(ROOT, "tests", "fixtures", "olympus_default_vars.json")
RES: list = []
IDS = ["night"]                      # the one look offered (owner 2026-12-18): Renaissance, each area its accent
DEFAULT_ID = "agora"                 # the default that paints nothing (Jarvis; the stylesheets' own Renaissance graphite)
AREAS = ["neutral", "trading", "money", "plan", "kalshi", "web"]
# the looks retired 2026-12-18 (and the violet OLYMPUS, 2026-12-15): an id saved on a phone or in an old link reads as the default
OLD = ["olympus", "ivory", "midnight", "terminal", "carbon", "royal", "aurora", "amber", "lime", "stocks", "editorial", "brutal", "noir", "sunset", "ocean",
       "carbonred", "forest", "rosegold", "swiss", "paperdark", "solarized", "nord", "cyber", "deco", "zen", "desert", "monoblack", "monowhite", "vapor",
       "bullion", "wallstreet", "marble", "zeus", "poseidon", "hades", "athena", "apollo", "artemis"]
APPS = {"datacity": "", "mind": "", "tree": "", "oracle": "?demo=1", "odeon": "?demo=1&autoplay=1", "fates": "",
        "hermes": "#week,demo", "prometheus": "?demo=1", "tyche": "?demo=1"}
THREE_APPS = ["datacity", "mind", "oracle", "odeon", "fates", "prometheus", "tyche"]      # tree: 2D canvas, hermes: raw WebGL
OLD_KEYS = ["olympus.theme", "olympus.theme.v", "olympus.theme.night", "olympus.theme.night.v", "olympus.themeMix", "olympus.theme.fav", "olympus.grain"]


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:700]}"), flush=True)


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


# ------------------------------------------------------------------ the data, read by running themes.js in node (no browser)
DUMP_JS = r"""
const fs = require('fs'), vm = require('vm'), src = fs.readFileSync(process.argv[1], 'utf8'), OLD = JSON.parse(process.argv[2]);
function load(seed, path, attrs) {
  const L = {}, w = { addEventListener(t, f) { L[t] = f; } }, st = {}, at = Object.assign({}, attrs || {}), ls = Object.assign({}, seed || {});
  const root = { style: { setProperty(k, v) { st[k] = v; }, removeProperty(k) { delete st[k]; }, getPropertyValue(k) { return st[k] || ''; } },
    setAttribute(k, v) { at[k] = String(v); }, getAttribute(k) { return k in at ? at[k] : null; }, hasAttribute(k) { return k in at; }, removeAttribute(k) { delete at[k]; } };
  vm.runInNewContext(src, { window: w, location: { pathname: path || '/nq/' }, document: { documentElement: root, body: null, addEventListener() {}, querySelector() { return null; } },
    localStorage: { getItem(k) { return k in ls ? ls[k] : null; }, setItem(k, v) { ls[k] = String(v); }, removeItem(k) { delete ls[k]; }, key(i) { return Object.keys(ls)[i]; }, get length() { return Object.keys(ls).length; } } });
  return { T: w.OLYMPUS_THEMES, st, at, ls, L };
}
const A = load({}, '/nq/'), T = A.T;
const area = {};
['neutral', 'trading', 'money', 'plan', 'kalshi', 'web'].forEach((a) => { const B = load({}, '/x/', { 'data-oly-area': a }); const P = B.T.paintOf('night', 'page');
  area[a] = { tokens: B.T.tokens('night', 'page'), vars: P.vars, tag: B.T.tokens('night', 'page').name }; });
// r. what an older version saved on this phone: a pick, its marks, a mix, the Gate's favourites, the grain layer, head copies of old looks
const seed = { 'olympus.theme': 'marble', 'olympus.theme.v': '2', 'olympus.theme.night': '1', 'olympus.theme.night.v': '2',
  'olympus.themeMix': JSON.stringify({ district: { trading: 'amber' }, app: { nq: 'terminal' }, of: { nq: 'trading' } }), 'olympus.theme.fav': '["aurora","editorial"]',
  'olympus.grain': '1', 'olympus.theme.look.page.marble': '{"id":"marble","scheme":"light","vars":{"--oly-th-n3":"#e6eef4"}}',
  'olympus.theme.look.stage.marble': '{"id":"marble","scheme":"dark","vars":{"--oly-th-n3":"#1a1a1a"}}', 'olympus.theme.look.page.night': '{"id":"night","scheme":"dark","vars":{"--oly-th-n3":"#0e0f11"}}',
  'olympus.theme.paint.page.nq': '{"id":"marble","vars":{}}', 'olympus.theme.paint': '{"id":"editorial","vars":{}}', 'olympus.theme.noblur': '1', 'jfx': 'high', 'ren.theme': 'light' };
const R = load(seed, '/nq/'), r = {};
r.left = Object.keys(R.ls).sort();
r.id = [R.T.id(), R.T.global(), R.T.lookFor('nq'), R.T.getMix()];
R.T.apply('page');
r.painted = [R.at['data-oly-theme'], R.at['data-oly-style'] || null, R.at['data-oly-grain'], R.st['--oly-th-n3'] || null];
r.set = [R.T.set('hades'), R.ls['olympus.theme'] || null, R.at['data-oly-theme']];
r.setMix = [R.T.setMix({ district: { trading: 'amber' }, app: { nq: 'ivory' } }), R.ls['olympus.themeMix'] || null, R.T.id()];
r.preview = [R.T.preview('zeus'), R.T.previewing(), R.at['data-oly-theme']];
r.grain = [R.T.grain(true), R.ls['olympus.grain'] || null, R.T.grain()];
r.lists = [R.T.list().map((t) => t.id), R.T.plain().map((t) => t.id), R.T.groups().map((g) => [g.id, g.themes.map((t) => t.id)])];
R.ls['olympus.theme'] = 'aurora'; R.L.storage({ key: 'olympus.theme', newValue: 'aurora' });
r.storage = [R.ls['olympus.theme'] || null, R.T.id(), R.at['data-oly-theme']];
r.after = Object.keys(R.ls).sort().map((k) => [k, /^olympus\.theme\.(look|paint)/.test(k) ? (JSON.parse(R.ls[k]) || {}).id || null : null]);
const J = load({ 'olympus.theme': 'athena', 'olympus.theme.v': '2' }, '/jarvis/');
r.jarvis = [J.T.id(), J.ls['olympus.theme'] || null];
process.stdout.write(JSON.stringify({ TOKENS: T.TOKENS, JARVIS: T.JARVIS, GRID: T.GRID, STYLE: T.STYLE, list: T.list(), all: [T.get('agora'), T.get('night')],
  old: OLD.map((id) => T.get(id).id), here: [T.id(), T.global()], area, r,
  mix0: T.mix('#7fe9ff', '#ff0000', 0), mixN: T.mix(0x02030a, '#ff0000', 0), harm0: T.harmonise('#5abdff', '#4da3ff', 0) }));
"""


def theme_data():
    try:
        out = subprocess.run(["node", "-e", DUMP_JS, os.path.join(KIT, "themes.js"), json.dumps(OLD)], capture_output=True, text=True, timeout=30)
        if out.returncode:
            print(out.stderr[-1500:])
        return json.loads(out.stdout)
    except Exception as e:                                   # no node: the data checks are skipped
        print("node not available:", e)
        return None


# ------------------------------------------------------------------ WCAG
def rgba(c):
    c = c.strip()
    if c.startswith("#"):
        h = c[1:]
        return [int(h[i:i + 2], 16) for i in (0, 2, 4)] + [1.0]
    m = re.match(r"rgba?\(([^)]*)\)", c)
    if m:
        p = [x.strip() for x in m.group(1).split(",")]
        return [float(p[0]), float(p[1]), float(p[2]), float(p[3]) if len(p) > 3 else 1.0]
    p = [x.strip() for x in c.split(",")]                    # "r,g,b" (Jarvis's --cr style)
    return [float(p[0]), float(p[1]), float(p[2]), 1.0]


def over(fg, bg):
    """fg (maybe translucent) composited over an opaque bg"""
    a = fg[3]
    return [fg[i] * a + bg[i] * (1 - a) for i in range(3)] + [1.0]


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(fg, bg):
    bg = rgba(bg) if isinstance(bg, str) else bg
    fg = over(rgba(fg) if isinstance(fg, str) else fg, bg)
    a, b = lum(fg), lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)




# ------------------------------------------------------------------ a. data + static
def test_static(data):
    js, css = read(KIT, "themes.js"), read(KIT, "olympus.css")
    bad = [p for p in (r"color-mix\(", r":has\(", r"\(\?<[=!]", r"\.at\(", r"\?\.", r"\?\?", r"=>", r"\blet\b", r"\bconst\b", r"`") if re.search(p, js)]
    check("a. themes.js is ES5 and Safari 16 safe (no arrows, let / const, template strings, ?. / ??, color-mix, :has)", not bad, bad)
    check("a. the engine keeps its one key name and the default 'agora' (an old pick under it is cleared); the storage event is handled",
          "KEY = 'olympus.theme', DEFAULT = 'agora'" in js and "addEventListener('storage'" in js)
    names = sorted(set(re.findall(r"\bname: '([^']+)'", js)))
    serif = re.findall(r"ui-serif|Georgia|Didot|Bodoni|Mincho|'New York'|Iowan|Baskerville|Times New Roman", js)
    check("a. the old looks are gone from the engine (owner 2026-12-18): only 'Default' and 'Renaissance' are defined, and no serif / Didot / Mincho font stack is left",
          names == ["Default", "Renaissance"] and not serif, (names, serif[:4]))
    if not data:
        return
    ids = [t["id"] for t in data["list"]]
    check("a. one look offered: list() = [Renaissance] (the Gate's and Jarvis's old pickers can show nothing else)",
          ids == IDS and data["list"][0]["name"] == "Renaissance" and data["r"]["lists"] == [["night"], ["night"], [["dark", ["night"]]]], (ids, data["r"]["lists"]))
    old = {i: g for i, g in zip(OLD, data["old"]) if g != DEFAULT_ID}
    check(f"a. every retired look ({len(OLD)}: Ivory, Midnight ... Glass Aurora, Editorial, Marble White, Athena ...) reads as the default: get(old id) = 'agora'",
          not old, old)
    check("a. this page's look is Renaissance ('night'); global() says the same", data["here"] == ["night", "night"], data["here"])
    toks = {t["id"]: t["tokens"] for t in data["all"]}
    toks.update({"night/" + a: v["tokens"] for a, v in data["area"].items()})
    miss = {i: [k for k in data["TOKENS"] if k not in tk] for i, tk in toks.items()}
    miss = {k: v for k, v in miss.items() if v}
    check(f"a. every look (the default, Renaissance in its {len(AREAS)} area accents) has every token ({len(data['TOKENS'])}: page, panels, lines, text, accents, glow, status,"
          " 3D fog / sky / emissive / bloom, theme-color, mix, harmony)", not miss and len(toks) == 2 + len(AREAS), miss)
    jm = [k for k in data["JARVIS"] if k not in (data["all"][1]["jarvis"] or {})]
    check("a. Renaissance carries Jarvis's whole palette; the default leaves Jarvis's own colour (jarvis null)", not jm and data["all"][0]["jarvis"] is None, jm)
    hexes = [(t["id"], k) for t in data["all"] for k in ("bg", "bg2", "text", "accent", "accent2", "glow", "fog", "sky", "emissive", "bloom", "themeColor")
             if not re.fullmatch(r"#[0-9a-f]{6}", t["tokens"][k])]
    check("a. the colour tokens the scenes take are #rrggbb (three.js setHex, the theme-color meta)", not hexes, hexes)
    d0 = data["all"][0]["tokens"]
    kit = {k: re.search(rf"--oly-{k}: ([^;]+);", css).group(1).strip() for k in ("glass", "line", "text", "dim", "shadow")}
    check("a. the default's tokens are olympus.css's own values (glass, line, text, dim, shadow), mix 0 and harmony 0",
          all(d0[k] == v for k, v in kit.items()) and d0["accent"] == "#d6dae0" and d0["mix"] == 0 and d0["harmony"] == 0, (kit, d0))
    check("a. a 0 blend returns the colour untouched, same type (the default leaves every scene and accent as it was)",
          data["mix0"] == "#7fe9ff" and data["mixN"] == 0x02030a and data["harm0"] == "#5abdff", data["mix0"])
    acc = {a: v["tokens"]["accent"] for a, v in data["area"].items()}
    check("a. each area wears its own Renaissance accent: neutral silver, trading NQ Summit gold, money mint, plan blue, kalshi teal, websites indigo",
          acc == {"neutral": "#d6dae0", "trading": "#4baff1", "money": "#77db89", "plan": "#6fa6d6", "kalshi": "#3fd3a0", "web": "#9d97f4"}, acc)
    for app in APPS:
        html = read(WEB, app, "index.html")
        i_th, i_js = html.find('<script src="../olympus/themes.js?v=o14"></script>'), html.find(f'../olympus/olympus.js?v=o44" data-app="{app}"')
        check(f"a. {app}: loads the theme engine just before the kit", 0 < i_th < i_js, (i_th, i_js))
    for app in THREE_APPS:
        code = "".join(read(p) for p in glob.glob(os.path.join(WEB, app, "*.js")))
        check(f"a. {app}: its scene takes the look's tint in one line (OLYMPUS themeScene / onTheme + tint)",
              "O?.themeScene?.(" in code or ("O?.onTheme(" in code and "O.tint(" in code)
              or ("onTheme(" in code and ("applyTheme" in code or "setAccent" in code)))
    jv = read(WEB, "jarvis", "index.html")
    check("a. Jarvis: the engine loads async (never part of the start) and the <head> paints its copy",
          '<script src="../olympus/themes.js?v=o14" id="olyThemesJs" async></script>' in jv and "('jarvis', 'page');" in jv
          and "t.apply('page', { jarvis: true, cache: true })" in jv)
    check("a. Zenith and Kalshi load the engine (async) and apply the tokens on their own surfaces",
          "s.src = 'olympus/themes.js?v=o14'" in read(WEB, "index.html") and "s.src = '../olympus/themes.js?v=o14'" in read(WEB, "kalshi", "index.html"))


# ------------------------------------------------------------------ r. retired picks (node)
def test_retired_data(data):
    if not data:
        return
    r = data["r"]
    left = [k for k in r["left"] if k in OLD_KEYS or (re.match(r"olympus\.theme\.(look|paint)", k) and not k.endswith(".night"))]
    check("r. at load, whatever an older version saved is cleared: the pick (Marble White) and its marks, the mix, the Gate's favourites, the grain layer, the head copies of old looks;"
          " the Renaissance copy, the no-blur option, the quality and the light / dark choice stay",
          not left and "olympus.theme.look.page.night" in r["left"] and "ren.theme" in r["left"] and "jfx" in r["left"] and "olympus.theme.noblur" in r["left"], r["left"])
    check("r. the look this page gets is Renaissance ('night'): id, global, lookFor('nq') with the old mix gone, getMix() = null",
          r["id"] == ["night", "night", "night", None], r["id"])
    check("r. painted: data-oly-theme night, no style of an old look (data-oly-style is Renaissance's own), the grain layer off, the graphite page",
          r["painted"][0] == "night" and r["painted"][1] in (None, "night") and r["painted"][2] == "off" and r["painted"][3], r["painted"])
    check("r. set('hades') stores nothing and keeps Renaissance; setMix(...) stores nothing; preview('zeus') shows nothing; grain(true) stays off and stores nothing",
          r["set"] == ["night", None, "night"] and r["setMix"] == [None, None, "night"] and r["preview"] == [None, None, "night"] and r["grain"] == [False, None, False],
          (r["set"], r["setMix"], r["preview"], r["grain"]))
    check("r. an older page in another tab writes an old pick: the storage event clears it again and the page stays Renaissance",
          r["storage"] == [None, "night", "night"], r["storage"])
    stale = [k for k, i in r["after"] if i is not None and i != "night"] + [k for k, i in r["after"] if k in OLD_KEYS]
    check("r. afterwards only Renaissance copies are kept on the phone (no head copy or paint copy of an old look, no old key)", not stale, r["after"])
    check("r. Jarvis keeps the default that paints nothing (its own colour) and clears an old pick too", r["jarvis"] == ["agora", None], r["jarvis"])


# ------------------------------------------------------------------ b. contrast: Renaissance in every area accent
def stops(c):
    """the colours of a CSS background (a colour, or every colour stop of a gradient)"""
    return re.findall(r"#[0-9a-fA-F]{6}|rgba?\([^)]*\)", c) or [c]


def test_contrast(data):
    if not data:
        return
    TXT = {"text": "n37", "soft": "n30", "muted": "n24", "gain": "g8", "loss": "r10", "gold as text": "a8", "warn": "warn"}
    SURF = {"page": "n3", "panel": "n4", "raised": "n5", "s4": "n7"}
    for a in AREAS:
        v, k = data["area"][a]["vars"], data["area"][a]["tokens"]
        sl = {n: v.get("--oly-th-" + n) for n in list(TXT.values()) + list(SURF.values())}
        if not all(sl.values()):
            check(f"b. Renaissance ({a}): the engine paints every text and surface slot", False, {n: c for n, c in sl.items() if not c})
            continue
        low = {}
        for tn, tk in TXT.items():
            for sn, sk in SURF.items():
                c = contrast(sl[tk], sl[sk])
                if c < 4.5:
                    low[f"{tn}/{sn}"] = round(c, 2)
        bg = rgba(k["bg"])
        panel = over(rgba(k["glass"]), bg)
        for n, c in {"text/page": contrast(k["text"], bg), "dim/page": contrast(k["dim"], bg), "text/glass": contrast(k["text"], panel), "dim/glass": contrast(k["dim"], panel)}.items():
            if c < 4.5:
                low[n] = round(c, 2)
        card = v.get("--oly-th-card-bg") or ""
        for st in stops(card):
            if st.startswith(("#", "rgb")):
                cc = over(rgba(st), rgba(sl["n3"]))
                for tn in ("text", "soft", "muted"):
                    c = contrast(sl[TXT[tn]], cc)
                    if c < 4.5:
                        low[f"{tn}/card {st}"] = round(c, 2)
        fg = v.get("--oly-th-btn-fg") or ""
        for b in stops(v.get("--oly-th-btn-bg") or ""):
            if b.startswith(("#", "rgb")) and fg:
                c = contrast(fg, rgba(b))
                if c < 4.5:
                    low[f"button text on {b}"] = round(c, 2)
        surf = [v.get(x) for x in ("--oly-th-n3", "--oly-th-n4", "--oly-th-n5", "--oly-th-n7")]
        for x, need, on in (("--oly-th-infot", 4.5, surf), ("--oly-th-info", 3, surf[:2]), ("--oly-th-ring", 3, surf[:3])):
            if v.get(x):
                c = min(contrast(v[x], s) for s in on)
                if c < need:
                    low[f"{x}"] = round(c, 2)
        check(f"b. Renaissance ({a}, accent {k['accent']}): every text colour the pages show (text, soft, muted, gains, losses, gold-as-text, warn) is >= 4.5:1 on the page,"
              " the panels, the glass and the cards; the button text too; the info blue and the focus ring read", not low, low)


# ------------------------------------------------------------------ the server: the whole site folder, nothing else
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


from tests import browser_kit as BK  # noqa: E402  (shared launch: one reused browser, load-scaled timeouts, one retry of a flaky wait)


def launch(pw):
    return BK.launch(pw, args=["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])


# the scene hook, stubbed: every themeScene / onTheme call is kept, so the test reads the colours the app handed over
# (CLEAR(): the renderer's clear colour, read into a duck Color: three's getClearColor(target) only calls target.copy)
STUB = """
window.CLEAR = () => { const s = window.__oly.scenes[0]; if (!s || !s.renderer) return null;
  const c = { copy(x) { this.v = [x.r, x.g, x.b].map((n) => Math.round(n * 1e4)).join(','); return this; } }; s.renderer.getClearColor(c); return c.v || null; };
(() => {
  window.__oly = { scenes: [], themes: 0 };
  let O;
  Object.defineProperty(window, 'OLYMPUS', { configurable: true, get: () => O, set: (v) => {
    O = v;
    const ts = v.themeScene, ot = v.onTheme;
    v.themeScene = (o) => { window.__oly.scenes.push(o); return ts(o); };
    v.onTheme = (cb) => { window.__oly.themes++; return ot((t) => { window.__oly.lastTheme = t && t.id; return cb(t); }); };
  } });
})();
"""


def ctx_page(br, origin, theme=None, extra=""):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin) else r.abort())
    # the theme is set once per tab (a reload keeps what the page chose)
    # OLYMPUS NIGHT (2026-11-20) is the owner's default: an empty or AGORA choice moves to 'night' once (themes.js stored()); these checks are about
    # the engine's own rules, so they run with that one-time switch already done (the marker): no key / 'agora' = the default that paints nothing.
    # test_night_default() checks the switch itself.
    init = ("try { sessionStorage.setItem('jarvis.booted', '1'); localStorage.setItem('jarvis.seen', JSON.stringify('j9')); localStorage.setItem('jarvis.intro', 'off'); localStorage.setItem('olympus.theme.night', '1');"
            " if (!sessionStorage.getItem('t.theme')) { sessionStorage.setItem('t.theme', '1');"
            + (f" localStorage.setItem('olympus.theme', {json.dumps(theme)});" if theme else " localStorage.removeItem('olympus.theme');") + " } } catch (e) {}")
    ctx.add_init_script(init + extra)
    p = ctx.new_page()
    p.set_default_timeout(90000)                 # a shared, loaded machine: software GL can hold the main thread for seconds
    errs: list = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    return ctx, p, errs


def real(errs):
    return [e for e in errs if "net::ERR_FAILED" not in e and "Failed to load resource" not in e]


DUMP = """(names) => { const cs = getComputedStyle(document.documentElement), out = {};
  for (const n of names) out[n] = n === '@body-bg' ? getComputedStyle(document.body).backgroundColor : n === '@body-color' ? getComputedStyle(document.body).color
    : n === '@theme-color' ? ((document.querySelector('meta[name="theme-color"]') || {}).content || '') : cs.getPropertyValue(n).trim();
  return out; }"""


def url_of(origin, name):
    return origin + ("/" if name == "zenith" else f"/{name}/{APPS.get(name, '')}")


def settle(p, name):
    if name == "jarvis":
        p.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=60000)
        p.wait_for_function("!!window.OLYMPUS_THEMES", timeout=30000)
    elif name in APPS:
        p.wait_for_function("() => window.OLYMPUS && OLYMPUS.state() === 'ready'", timeout=40000)
    else:
        p.wait_for_function("!!window.OLYMPUS_THEMES && document.documentElement.hasAttribute('data-oly-theme')", timeout=15000)
    p.wait_for_timeout(700)


# ------------------------------------------------------------------ c. the default theme is today's look
def regen_baseline(br, origin):
    """--regen: re-capture today's default look (no theme key) after an intended app restyle; the theme tests then check
    that the 'olympus' key and coming back to the default both equal it."""
    base = json.load(open(BASE, encoding="utf-8"))
    for name, want in base.items():
        ctx, p, errs = ctx_page(br, origin, None)
        try:
            p.goto(url_of(origin, name)); settle(p, name)
            base[name] = p.evaluate(DUMP, list(want))
        finally:
            ctx.close()
    json.dump(base, open(BASE, "w", encoding="utf-8"), indent=1, sort_keys=True)
    print("baseline re-captured:", len(base), "pages")


def test_default(br, origin):
    base = json.load(open(BASE, encoding="utf-8"))
    for name, want in base.items():
        for theme in (None, DEFAULT_ID):
            ctx, p, errs = ctx_page(br, origin, theme)
            try:
                p.goto(url_of(origin, name))
                settle(p, name)
                got = p.evaluate(DUMP, list(want))
                diff = {k: (want[k], got[k]) for k in want if got[k] != want[k] and not k.startswith("--stack")}
                check(f"c. {name}: {'no key' if theme is None else 'olympus.theme = agora'} -> every computed CSS variable as before the themes ({len(want)})",
                      not diff, diff)
            except Exception as e:
                check(f"c. {name}: default theme as before", False, e)
            ctx.close()




# ------------------------------------------------------------------ f. the reach: the tokenized stylesheets
sys.path.insert(0, os.path.join(ROOT, "tools"))
import theme_tokenize as TOK  # noqa: E402

TOKENIZED = ["olympus/agora.css", "olympus/agora-apps.css", "gate/gate.css", "gate/index.html", "index.html", "zenith.css", "zenith_agora.css", "polish.css",
             "nq/nq.css", "helios/helios.css", "polis/polis.css", "olympus/polis.css", "jarvis/jarvis.css", "jarvis/home3d.css", "kalshi/kalshi.css",
             "olympus/gate-nav.js", "launcher.js", "olympus/polis-life.js", "jarvis/switcher.js", "jarvis/copilot-card.js", "hub/hub.css", "hub/index.html",
             "aegis/aegis.css", "mint/mint.css", "oikos/oikos.css", "ledger/ledger.css", "planner/planner.css", "cities/world.css", "cities/agora-cities.css",
             "symposium/symposium.css", "olympus/people.css", "settings/settings.css", "olympus/olympus.css", "holo.css", "mission.css", "liveview.css",
             "statuscore.js", "realcore.js", "blitzcore.js", "zenithcore.js", "sessioncore.js", "moneynowcore.js", "boardcore.js",
             "liveview.js", "jarvis/assist-ui.js", "goals.js", "features.js", "more.js", "hub.js", "olympus/glossary-lite.js"]
LAYER = "style themes (olympus/themes.js 'style', 2026-11-14)"


def test_reach_data(data):
    if data:
        check("f. the grid of theme slots in themes.js equals tools/theme_tokenize.py's (the tool and the engine agree on every slot)",
              {k: list(v) for k, v in data["GRID"].items()} == {k: list(v) for k, v in TOK.GRID.items()}, (data["GRID"], TOK.GRID))
    defs = []
    for fp in glob.glob(os.path.join(WEB, "**", "*.css"), recursive=True) + glob.glob(os.path.join(WEB, "**", "*.html"), recursive=True):
        # Jarvis's own Classic look (jarvis/classic.css) and its light mode (jarvis.css, the ONE light / dark choice of renaissance/theme.js)
        # repaint the slots, but only inside rules scoped to <html data-jlook="classic"> / <html data-scheme="light">
        txt = re.sub(r'html:root\[data-(?:jlook="classic"|scheme="light")\][^{}]*\{[^{}]*\}', "", read(fp))
        rel = os.path.relpath(fp, WEB).replace(os.sep, "/")
        # the Renaissance area skins set the slots on purpose (renaissance/skin/<area>.css, the NQ Summit skin nq/summit.css, nq/strat.css)
        if rel.startswith("renaissance/skin/") or rel in ("nq/summit.css", "nq/strat.css"):
            continue
        if re.search(r"--oly-th-[\w-]+\s*:", txt):
            defs.append(rel)
    check("f. no stylesheet defines a theme slot (--oly-th-*): only themes.js paints them, so on the default every var(--oly-th-x, <colour>) is its fallback", not defs, defs)
    left, layer_bad = {}, {}
    for f in TOKENIZED:
        txt = read(WEB, f)
        un = TOK.untokenize(txt.split(LAYER)[0])
        if "--oly-th-" in un or "var(--oly-th-" not in txt:
            left[f] = un[un.find("--oly-th-") - 80:un.find("--oly-th-") + 60] if "--oly-th-" in un else "not tokenized"
        if LAYER in txt:
            sels = re.findall(r"(?m)^([^{}\n/][^{}]*)\{", txt.split(LAYER)[1].split("*/", 1)[1].split("\n/*", 1)[0])
            bad = [x.strip() for x in sels if not x.strip().startswith("html[data-oly-style]")]
            if bad:
                layer_bad[f] = bad
    check(f"f. {len(TOKENIZED)} stylesheets / scripts read theme slots, each with its literal as the fallback (the tool's untokenize gives back plain colours)", not left, left)
    check("f. the style layers (agora.css, gate.css, zenith_agora.css, jarvis.css) only match under <html data-oly-style>", not layer_bad, layer_bad)
    ag = read(KIT, "agora.css")
    check("f. agora.css's own tokens read the look with the Renaissance graphite as fallbacks (--ag-night, --ag-gold = silver, --ag-text, the radius, the fonts)",
          "--ag-night: var(--oly-th-n3, #101214)" in ag and "--ag-gold: var(--oly-th-a8, #d7dbe1)" in ag and "--ag-text: var(--oly-th-n37, #f3f3f5)" in ag
          and "--ag-radius: var(--oly-th-radius, 16px)" in ag and "--ag-num: var(--oly-th-num," in ag)


# ------------------------------------------------------------------ t2. no flash: the FIRST PAINT copies
FIRST_PAGES = [("gate/index.html", "('gate', 'page');"), ("hub/index.html", "(document.documentElement.getAttribute('data-oly-page') || 'hub', 'page');"),
               ("index.html", "('today', (function () {"), ("jarvis/index.html", "('jarvis', 'page');"), ("kalshi/index.html", "('kalshi', 'page');")]


def test_t2_static():
    js = read(KIT, "themes.js")
    m = re.search(r"FIRST PAINT >>>\n(.*?)\n \* <<< FIRST PAINT", js, re.S)
    snip = m.group(1) if m else "?"
    bad = [p for p, call in FIRST_PAGES if snip + call not in read(WEB, p)]
    check("t2. the pages whose engine arrives after their first frame (the Gate, the hubs, the dashboard, Jarvis, Kalshi) carry themes.js's FIRST PAINT "
          "copy letter for letter, called with their page id", m and not bad, bad)
    kal = read(WEB, "kalshi", "index.html")
    check("t2. Kalshi takes the page palette and its old token hook never clears the engine's data-oly-theme",
          "T.apply('page', { meta: true })" in kal and "e.newValue.charAt(0) !== '{'" in read(WEB, "kalshi", "kfx.js"))
    hs = read(KIT, "hero-stage.js")
    check("t2. the hero scenes (olympus/hero-stage.js) lean their painted sky, fog and light toward the look (lean(), O.onTheme, back on the default)",
          "export function lean(pal, t)" in hs and "O.onTheme((t) => paintPal(lean(appSky, t)))" in hs and "olympus:theme-default" in hs)


FIRST_JS = """(() => { const rec = window.__t2first = { first: null }; requestAnimationFrame(() => { const r = document.documentElement;
  rec.first = { theme: r.getAttribute('data-oly-theme'), style: r.getAttribute('data-oly-style'), bg: getComputedStyle(r).backgroundColor }; }); })();"""


def fresh(br, origin, init, scheme="dark"):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, service_workers="block", color_scheme=scheme, is_mobile=True, has_touch=True)
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin) else r.abort())
    ctx.add_init_script("if (!sessionStorage.getItem('t.n')) { sessionStorage.setItem('t.n', '1'); try { localStorage.clear(); " + init + " } catch (e) {} }")
    return ctx


def test_night_default(br, origin):
    """Renaissance ('night') is the look everywhere: no key, an AGORA saved before or after 2026-11-20, an old pick; never saved; Jarvis keeps the default"""
    out = {}
    def dark(c):                                  # the page: black or graphite (#000 on the money pages' obsidian, the engine's darkest grid step elsewhere)
        c = (c or "").strip().lower()
        c = "#" + "".join(x * 2 for x in c[1:]) if re.fullmatch(r"#[0-9a-f]{3}", c) else c
        m = re.match(r"#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$", c)
        return bool(m) and all(int(x, 16) <= 24 for x in m.groups())
    for case, init in (("empty", ""), ("agora before", "localStorage.setItem('olympus.theme', 'agora');"),
                       ("agora after", "localStorage.setItem('olympus.theme', 'agora'); localStorage.setItem('olympus.theme.night', '1');"),
                       ("editorial", "localStorage.setItem('olympus.theme', 'editorial'); localStorage.setItem('olympus.theme.v', '2'); localStorage.setItem('olympus.theme.night', '1');")):
        ctx = fresh(br, origin, init)
        p = ctx.new_page()
        p.goto(origin + "/ledger/", wait_until="load")
        p.wait_for_timeout(1500)
        out[case] = p.evaluate("() => [document.documentElement.getAttribute('data-oly-theme') || '', localStorage.getItem('olympus.theme'), getComputedStyle(document.documentElement).getPropertyValue('--ag-night').trim(), document.documentElement.getAttribute('data-oly-style') || '']")
        ctx.close()
    ctx = fresh(br, origin, "localStorage.setItem('olympus.theme', 'athena'); localStorage.setItem('olympus.theme.v', '2');")
    p = ctx.new_page()
    p.goto(origin + "/jarvis/", wait_until="load")
    p.wait_for_timeout(2500)
    out["jarvis"] = p.evaluate("() => [document.documentElement.getAttribute('data-oly-theme') || '', localStorage.getItem('olympus.theme'), document.documentElement.getAttribute('data-jlook') || '']")
    ctx.close()
    ctx = fresh(br, origin, "", scheme="light")
    p = ctx.new_page()
    p.goto(origin + "/ledger/", wait_until="load")
    p.wait_for_timeout(1500)
    out["light"] = p.evaluate("() => document.documentElement.getAttribute('data-oly-theme') || ''")
    ctx.close()
    check("n. Renaissance is the look on every page and never saved as a choice: no key, an AGORA saved before or after 2026-11-20 and an old pick (Editorial) all show it"
          " and the old key is gone; the Jarvis page keeps the default (Classic Jarvis stays on) and drops an old pick; a light phone gets Renaissance too",
          all(out[c][:2] == ["night", None] and out[c][3] in ("", "night") for c in ("empty", "agora before", "agora after", "editorial")) and dark(out["empty"][2])
          and out["jarvis"][0] in ("", "agora") and out["jarvis"][1:] == [None, "classic"] and out["light"] == "night", out)


SEED = {"olympus.theme": "marble", "olympus.theme.v": "2", "olympus.theme.night": "1", "olympus.theme.night.v": "2",
        "olympus.themeMix": json.dumps({"district": {"money": "stocks"}, "app": {"hub": "aurora", "ledger": "editorial"}, "of": {"ledger": "money"}}),
        "olympus.theme.fav": json.dumps(["aurora", "editorial"]), "olympus.grain": "1",
        "olympus.theme.look.page.marble": json.dumps({"id": "marble", "scheme": "light", "style": "marble", "vars": {"--oly-th-n3": "#e6eef4", "--ag-night": "#e6eef4"}}),
        "olympus.theme.look.page.aurora": json.dumps({"id": "aurora", "scheme": "dark", "style": "aurora", "vars": {"--oly-th-n3": "#0d1020"}}),
        "olympus.theme.paint": json.dumps({"id": "editorial", "vars": {"--oly-th-n3": "#e7f0f6"}})}


def test_retired_browser(br, origin):
    """an old pick saved on the phone by an older version: the first page clears it; it is never painted again, not even on a first frame"""
    seeds = " ".join("localStorage.setItem(%s, %s);" % (json.dumps(k), json.dumps(v)) for k, v in SEED.items())
    ctx = fresh(br, origin, seeds)
    ctx.add_init_script(FIRST_JS)
    p = ctx.new_page()
    errs: list = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(origin + "/ledger/", wait_until="load")
    p.wait_for_function("() => document.documentElement.getAttribute('data-oly-theme') === 'night'", timeout=30000)
    p.wait_for_timeout(600)
    o = p.evaluate("""() => { const r = document.documentElement; return { theme: r.getAttribute('data-oly-theme'), style: r.getAttribute('data-oly-style'),
        grain: !!document.querySelector('.oly-grain'), keys: Object.keys(localStorage).sort(), list: window.OLYMPUS_THEMES.list().map((t) => t.id),
        night: getComputedStyle(r).getPropertyValue('--ag-night').trim() }; }""")
    old = [k for k in o["keys"] if k in OLD_KEYS or (re.match(r"olympus\.theme\.(look|paint)", k) and not k.endswith(".night") and not re.search(r"\.night$|paint\.(page|stage)\.", k))]
    check("r. an old pick saved on the phone (Marble White, a mix with Glass Aurora / Editorial, the grain layer, the Gate's favourites): the first page clears every key,"
          " wears Renaissance (no old style, no grain layer, the graphite page) and offers only Renaissance",
          o["theme"] == "night" and o["style"] in (None, "night") and not o["grain"] and not old and o["list"] == ["night"] and o["night"].lower() != "#e6eef4", o)
    for name, path in (("hub", "/hub/index.html?h=money"), ("dashboard", "/"), ("kalshi", "/kalshi/")):
        try:
            p.goto(origin + path, wait_until="load")
            p.wait_for_function("() => window.__t2first && window.__t2first.first", timeout=30000)
            first = p.evaluate("() => window.__t2first.first")
            p.wait_for_function("() => !!window.OLYMPUS_THEMES", timeout=30000)
            p.wait_for_timeout(400)
            now = p.evaluate("() => [document.documentElement.getAttribute('data-oly-theme'), document.documentElement.getAttribute('data-oly-style')]")
            want_first = ("night",) if name == "hub" else (None, "", "night")
            check(f"r. {name}: the next page's very first frame wears Renaissance (never the old copy), and so does the page once its engine arrives",
                  first and first["theme"] in want_first and first["style"] in (None, "night") and now[0] == "night" and now[1] in (None, "night"), (first, now))
        except Exception as e:
            check(f"r. {name}: first frame after the cleanup", False, e)
    p2 = ctx.new_page()
    p2.goto(origin + "/ledger/", wait_until="load")
    p2.wait_for_function("() => document.documentElement.getAttribute('data-oly-theme') === 'night'", timeout=30000)
    p.goto(origin + "/ledger/", wait_until="load")
    p.wait_for_timeout(500)
    p.evaluate("() => { localStorage.setItem('olympus.theme', 'editorial'); localStorage.setItem('olympus.themeMix', JSON.stringify({ app: { ledger: 'aurora' } })); }")
    p2.wait_for_timeout(1200)
    o2 = p2.evaluate("() => [localStorage.getItem('olympus.theme'), localStorage.getItem('olympus.themeMix'), document.documentElement.getAttribute('data-oly-theme')]")
    check("r. an older page still open in another tab writes an old pick and a mix: this page clears them again and stays Renaissance", o2 == [None, None, "night"], o2)
    check("r. no page error while the old picks are cleared", not errs, errs[:3])
    ctx.close()


def main():
    data = theme_data()
    test_static(data)
    test_retired_data(data)
    test_contrast(data)
    test_reach_data(data)
    test_t2_static()
    if "--static" in sys.argv:
        return
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        check("browser tests skipped: no Playwright", True)
        return
    srv, origin = serve()
    only = [a for a in sys.argv[1:] if a in ("default", "first", "retired")]
    with sync_playwright() as pw:
        br = launch(pw)
        if "--regen" in sys.argv:
            regen_baseline(br, origin)
            only = only or ["-"]
        if not only or "default" in only:
            test_default(br, origin)
        if not only or "first" in only:
            test_night_default(br, origin)
        if not only or "retired" in only:
            test_retired_browser(br, origin)
        br.close()
    srv.shutdown()


if __name__ == "__main__":
    t0 = time.time()
    main()
    n = sum(RES)
    print(f"\n{n}/{len(RES)} passed in {time.time() - t0:.0f}s")
    sys.exit(0 if n == len(RES) else 1)
