/* OLYMPUS themes (2026-11-03, docs/OLYMPUS_DESIGN.md "Themes"): the palette as DATA, and the small engine that applies it.
 * ONE LOOK since 2026-12-18 (owner: "getting rid of all this old stuff ... I don't want anything with it"): the old looks and their
 * picker are gone. Every page wears its area's Renaissance look ('night', each area its accent); the ONE light / dark choice is
 * renaissance/theme.js's ('ren.theme'). An old pick saved on a phone ('olympus.theme', the mix, the grain layer) is cleared at load.
 *
 * A classic ES5 script (no module, never throws). It sets window.OLYMPUS_THEMES:
 *   list()            the one look offered: [the Renaissance look { id: 'night', name, tag, scheme, tokens, jarvis }]
 *   id() / get(id)    this page's look ('night'; 'agora' = the default that paints nothing, on Jarvis) / one theme (unknown = 'agora')
 *   tokens(id, where) the resolved palette. where = 'page' (Jarvis: the full palette, light themes light) or 'stage' (the 3D
 *                     apps, Zenith, Kalshi: surfaces that are dark by design; a light theme gives its dark 'stage' variant there)
 *   apply(where)      paints <html>: data-oly-theme / data-oly-scheme, the --oly-* tokens, color-scheme and the theme-color meta.
 *                     The default theme (AGORA) writes NOTHING inline: the stylesheets' own values (olympus.css :root, jarvis.css) are the AGORA palette.
 *   set(id)           stores nothing (retired): clears an old pick and keeps the one look; on(cb) is told (tokens, id) after a change
 *   mix(a, b, t)      blends two '#rrggbb' (or 0xrrggbb numbers; the result keeps the type of a); t = 0 returns a untouched
 *   harmonise(app, accent, t)  an app's identity colour with its hue turned toward the accent by t (0 = untouched)
 *
 * Every theme carries every token in TOKENS (tests/test_olympus_themes.py checks it). The 3D tints: fog / sky / emissive / bloom,
 * mixed into each app's own scene colours by 'mix' (0 = the app's colours untouched), and 'harmony' = how far an app's identity
 * colour leans toward the theme accent (0 = untouched). So the default theme (mix 0, harmony 0, no inline vars) changes nothing.
 *
 * FIRST PAINT (2026-11-14, team T2 "lock down the looks": no flash of AGORA, nor of the look picked before). A page whose engine arrives after
 * its first frame (the Gate, the hubs, the dashboard, Jarvis, Kalshi: themes.js async or deferred) carries this exact function inline in its
 * <head>, called with its page id and its place, e.g. ('gate', 'page'). It works out the look THIS page gets (the mix: app > hub > the one
 * look, as lookFor does) and paints the engine's copy of that look ('olympus.theme.look.<place>.<id>', written on every apply and, for every
 * look in use, on every pick), so the first frame already wears it; the engine repaints the same values when it arrives. The pages that load
 * themes.js + olympus.js synchronously in their <head> (every kit app) need nothing: they are painted before their first frame anyway.
 * tests/test_olympus_themes.py checks that each page's copy is this text, letter for letter.
 * FIRST PAINT >>>
(function (P, W) { try {
  var d = document.documentElement, ls = window.localStorage, g = ls.getItem('olympus.theme') || 'agora', m = JSON.parse(ls.getItem('olympus.themeMix') || 'null'), on = [], k;
  if (g === 'olympus' && ls.getItem('olympus.theme.v') !== '2') g = 'agora';
  if (m) { var dd = (m.of && m.of[P]) || (P === 'today' ? 'trading' : ''); g = (m.app && m.app[P]) || (dd && m.district && m.district[dd]) || g; }
  var c = g === 'agora' ? null : JSON.parse(ls.getItem('olympus.theme.look.' + W + '.' + g) || 'null');
  if (!c || !c.vars) return;
  for (k in c.vars) { d.style.setProperty(k, c.vars[k]); on.push(k); }
  if (c.jarvis && P === 'jarvis') for (k in c.jarvis) { d.style.setProperty(k, c.jarvis[k]); on.push(k); }
  d.setAttribute('data-oly-theme', g); d.setAttribute('data-oly-scheme', c.scheme === 'light' ? 'light' : 'dark'); if (c.style) d.setAttribute('data-oly-style', c.style);
  window.__olyPaint = on;
  var mt = document.querySelector('meta[name="theme-color"]'); if (mt && c.meta) { mt.setAttribute('data-oly-own', mt.getAttribute('content') || ''); mt.setAttribute('content', c.meta); }
} catch (e) { return; } })
 * <<< FIRST PAINT
 */
(function () {
  'use strict';
  if (window.OLYMPUS_THEMES) return;
  var KEY = 'olympus.theme', DEFAULT = 'agora';     // the id of the default that paints nothing (AGORA's marble is retired 2026-12-15: it reads as Renaissance)
  // the token names every theme must define (CSS ones become --oly-<name>; the 3D ones go to the scenes)
  var TOKENS = ['bg', 'bg2', 'glass', 'glass2', 'line', 'edge', 'text', 'dim', 'accent', 'accent2', 'glow', 'ok', 'bad', 'warn', 'shadow',
    'scheme', 'themeColor', 'fog', 'sky', 'emissive', 'bloom', 'mix', 'harmony'];
  var CSS = { bg: 'bg', bg2: 'bg2', glass: 'glass', glass2: 'glass2', line: 'line', edge: 'edge', text: 'text', dim: 'dim', accent: 'tone',
    accent2: 'tone2', glow: 'glow', ok: 'ok', bad: 'bad', warn: 'warn', shadow: 'shadow', fog: 'fog', sky: 'sky', emissive: 'emissive', bloom: 'bloom' };
  // Jarvis's own palette names (jarvis.css :root[data-theme]): a theme that is not the default paints them too
  var JARVIS = ['bg', 'bg2', 'pr', 'txt', 'mut', 'dim', 'dim2', 'dim3', 'c', 'c2', 'c3', 'cr', 'cr2', 'cr3', 'tint', 'neb1', 'neb2', 'neb3', 'grid', 'scan'];

  /* ------------------------------------------------------------------ the reach ramp (2026-11-14, team T1 "themes")
   * The AGORA stylesheets (agora.css, gate.css, the dashboard's sheets, Jarvis's, NQ / Helios / Polis) wrote their colours as literals.
   * tools/theme_tokenize.py rewrote each literal as var(--oly-th-<slot>, <the literal>): the literal stays the fallback, and no stylesheet
   * defines --oly-th-*, so the default theme (which paints nothing) is byte for byte today's look. A slot is the literal's family and
   * its HSL lightness on a fixed grid: n = the warm neutrals (page, panels, lines, text), a = the golds / bronzes, g = the olive greens
   * (gains), r = the terracottas (losses), warn = AGORA's sun. A theme gives, for each family, the colour each AGORA reference colour
   * becomes (REF); every grid step is the blend between the two references around it, so the whole hierarchy (page < panel < raised
   * panel < line < muted < soft < text) follows, inverted for a light theme. Each slot is painted as #rrggbb and as 'r, g, b'
   * (--oly-th-<slot>-rgb, for rgba(var(...), a)). tests/test_olympus_themes.py checks that this grid equals the tool's. */
  var GRID = { n: [0, 100, 2.5], a: [15, 90, 5], g: [15, 90, 5], r: [15, 90, 5] };
  var REF = {
    n: [['deep', '#000000'], ['bg', '#14110e'], ['panel', '#1d1914'], ['lift', '#26211b'], ['line', '#3a3228'], ['muted', '#a89c88'], ['soft', '#b2c3cf'], ['text', '#e0ebf3'], ['peak', '#ffffff']],
    a: [['deep', '#3b2c1e'], ['bronze', '#9c6b3c'], ['accent', '#4a96c8'], ['hi', '#6eb0dc'], ['pale', '#c4e1f5']],
    g: [['deep', '#3a4022'], ['fill', '#7f8a52'], ['text', '#a0ac6e'], ['pale', '#d4dcb0']],
    r: [['deep', '#4a2418'], ['fill', '#c96a4a'], ['text', '#e08a6b'], ['pale', '#f2c4b4']]
  };
  // the feel of a theme besides colour: corner radius and the heading / number fonts (agora.css, gate.css and the dashboard read them)
  var FEEL = { radius: '--oly-th-radius', radiusS: '--oly-th-radius-s', radiusL: '--oly-th-radius-l', display: '--oly-th-display', num: '--oly-th-num' };
  /** a theme from its ramp: the --oly-* tokens follow from it (page = n.bg, panels = n.panel / lift, text = n.text, dim = n.soft ...) */
  function mk(o) {
    var R = o.ramp, n = R.n, a = R.a, rgbs = function (c, al) { var x = rgbOf(c); return 'rgba(' + x[0] + ', ' + x[1] + ', ' + x[2] + ', ' + al + ')'; };
    var tk = { bg: n.bg, bg2: n.panel, glass: rgbs(n.panel, o.light ? '.92' : '.9'), glass2: rgbs(n.lift, '.97'), line: n.line, edge: rgbs(a.accent, '.42'),
      text: n.text, dim: n.soft, accent: a.accent, accent2: a.hi, glow: a.hi, ok: R.g.text, bad: R.r.text, warn: R.warn,
      shadow: o.light ? '0 6px 18px rgba(20, 44, 60, .12)' : '0 6px 18px rgba(0, 0, 0, .4)', scheme: o.scheme, themeColor: n.bg };
    for (var k in o.scene) tk[k] = o.scene[k];
    var t = { id: o.id, name: o.name, greek: o.greek || '', tag: o.tag, scheme: o.scheme, tokens: tk, ramp: R, feel: o.feel || null, jarvis: o.jarvis, plain: true, group: o.group || null };
    if (o.stage) {
      var S = o.stage, sn = S.n, sa = S.a;
      t.stageRamp = S;
      t.stage = { bg: sn.bg, bg2: sn.panel, glass: rgbs(sn.panel, '.9'), glass2: rgbs(sn.lift, '.97'), line: sn.line, edge: rgbs(sa.accent, '.42'), text: sn.text,
        dim: sn.soft, accent: sa.accent, accent2: sa.hi, glow: sa.hi, ok: S.g.text, bad: S.r.text, warn: S.warn, shadow: '0 6px 18px rgba(0, 0, 0, .4)', scheme: 'dark', themeColor: sn.bg };
    }
    return t;
  }

  /* STYLE (2026-11-14, owner via the lead: "more themes ... I know you're better than this"): beyond colour a theme can carry its page
   * background (a gradient or a pattern), its cards (background, border, shadow, backdrop blur), its titles (font, weight, case, tracking,
   * italic), its body and number fonts and its primary button. Painted as --oly-th-<name> with <html data-oly-style="<id>">; the style
   * layers (the end of agora.css, gate.css, zenith_agora.css, jarvis.css) read them only under that attribute, so the default and the
   * colour-only themes are untouched. Fonts: Inter where the phone has it, else the system sans (no download). */
  var STYLE = { page: 'page-bg', card: 'card-bg', border: 'card-border', shadow: 'card-shadow', blur: 'card-blur', weight: 'title-weight', tcase: 'title-case',
    track: 'title-track', italic: 'title-style', body: 'body', btn: 'btn-bg', btnFg: 'btn-fg', btnBorder: 'btn-border' };
  var BODY = "-apple-system, 'SF Pro Text', system-ui, 'Helvetica Neue', Arial, sans-serif";
  function hex3(c) { return rgbOf(c).join(','); }
  /** a ramp from a compact colour spec { bg, card, line, text, soft, muted, accent, up, down, warn } (light = a light page) */
  function rampFrom(c, L) {
    var panel = solid(c.card, c.bg), acc = c.accent;
    // a light page: raised panels are whiter, and the ramp's line (AGORA's line is also a surface step) is a soft rule even when the cards' border is black
    return { n: { deep: L ? c.bg : mix(c.bg, '#000000', 0.45), bg: c.bg, panel: panel, lift: L ? mix(panel, '#ffffff', 0.5) : mix(panel, c.text, 0.045),
      line: L ? (c.rule || mix(panel, c.text, 0.14)) : solid(c.line, c.bg), muted: c.muted,
      soft: c.soft, text: c.text, peak: L ? '#000000' : '#ffffff' },
      a: { deep: mix(acc, c.bg, 0.8), bronze: mix(acc, c.bg, 0.42), accent: acc, hi: L ? mix(acc, '#000000', 0.12) : mix(acc, '#ffffff', 0.18), pale: mix(acc, c.text, 0.55) },
      g: { deep: mix(c.up, c.bg, 0.78), fill: c.up, text: c.up, pale: mix(c.up, c.text, 0.5) },
      r: { deep: mix(c.down, c.bg, 0.78), fill: c.down, text: c.down, pale: mix(c.down, c.text, 0.5) }, warn: c.warn || acc };
  }
  /** a style theme: o = { id, name, tag, scheme, c: colours, s: style, stage: dark colours for the pages that stay dark (light themes only) } */
  function look(o) {
    var c = o.c, L = o.scheme === 'light', s = o.s, R = rampFrom(c, L), n = R.n, acc = c.accent;
    // each colour of the page's gradient and the cards as they show over it (Glass Aurora's teal and violet light, Sunset's ember ...): the ink floor
    // keeps every text slot readable on all of them, not only on the plain page colour (slots())
    R.surf = []; (String(s.page || '').match(/#[0-9a-fA-F]{6}/g) || []).forEach(function (st) { R.surf.push(st, solidCard(s.card || c.card, st)); });
    var dark2 = L ? mix(acc, '#000000', 0.25) : mix(acc, c.bg, 0.35), c3 = L ? mix(acc, '#000000', 0.2) : R.a.hi;
    var t = mk({ id: o.id, name: o.name, tag: o.tag, scheme: o.scheme, group: o.group, light: L, ramp: R, stage: o.stage ? rampFrom(o.stage, false) : null,
      feel: { radius: s.radius, radiusS: s.radiusS || s.radius, radiusL: s.radiusL || s.radius, display: s.title, num: s.num || null },
      scene: { fog: L ? mix(acc, '#141414', 0.85) : mix(c.bg, '#000000', 0.2), sky: L ? mix(acc, '#1c1c1c', 0.78) : mix(c.bg, acc, 0.14),
        emissive: L ? mix(acc, '#ffffff', 0.25) : acc, bloom: mix(acc, '#ffffff', 0.6), mix: 0.55, harmony: 0.3 },
      jarvis: { bg: c.bg, bg2: n.panel, pr: hex3(n.panel), txt: c.text, mut: c.muted, dim: n.lift, dim2: n.line, dim3: mix(n.line, acc, 0.4),
        c: acc, c2: dark2, c3: c3, cr: hex3(acc), cr2: hex3(dark2), cr3: hex3(L ? mix(acc, '#000000', 0.3) : R.a.pale), tint: mix(c.text, acc, 0.1),
        neb1: hex3(mix(acc, c.bg, 0.6)), neb2: hex3(mix(acc, c.bg, 0.75)), neb3: hex3(mix(c.up, c.bg, 0.7)), grid: '.03', scan: '0' } });
    t.style = { page: s.page || ('linear-gradient(' + c.bg + ', ' + c.bg + ')'), card: s.card || c.card, border: s.border || ('1px solid ' + c.line), shadow: s.shadow || 'none', blur: s.blur || 'none',
      weight: s.weight || '600', tcase: s.tcase || 'none', track: s.track || 'normal', italic: s.italic || 'normal', body: s.body || BODY,
      btn: s.btn || acc, btnFg: s.btnFg || c.bg, btnBorder: s.btnBorder || '1px solid transparent' };
    t.kind = 'style';
    t.group = o.group || (L ? 'light' : 'dark');
    return t;
  }

  /* RENAISSANCE (owner 2026-12-15: no Greek theme, no violet; each area its current theme): renaissance/base.css + home8.css graphite, Inter.
   * Keeps the id 'night'. Area accents (AREA_OF below): neutral silver, trading NQ Summit gold, money mint, plan Weekly Command blue,
   * kalshi teal, web modern.css indigo; slots() nudges text to AA. */
  var INTER = "Inter, -apple-system, 'SF Pro Text', system-ui, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif";
  var REN = { bg: '#0e0f11', card: '#16181b', line: '#2a2d31', text: '#f1f2f4', soft: '#c9cdd3', muted: '#a1a6ae', accent: '#d6dae0', up: '#77db89', down: '#e0918a', warn: '#f1984b' };
  var AREAS = {
    neutral: { tag: 'Graphite · silver · Inter · the default', c: {}, btn: 'linear-gradient(180deg, #f4f5f7, #c7cdd6)', btnFg: '#0b0c0e' },
    trading: { tag: 'NQ Summit · graphite · gold', c: { bg: '#0f1012', card: '#1a1b1e', text: '#eef0f3', soft: '#d3d6db', muted: '#a7acb3', accent: '#4baff1' }, btnFg: '#17110a' },
    money: { tag: 'Money · black · mint · gold', c: { bg: '#0b0c0d', card: '#151719', accent: '#77db89', warn: '#f1984b' }, btnFg: '#0b1a10' },
    plan: { tag: 'Weekly Command · graphite · blue', c: { accent: '#6fa6d6', up: '#7fc398' }, btn: '#326d98', btnFg: '#ffffff' },
    kalshi: { tag: 'Kalshi · graphite · teal', c: { accent: '#3fd3a0' }, btnFg: '#00140d' },
    web: { tag: 'Websites · graphite · indigo', c: { accent: '#9d97f4' }, btn: '#6259d9', btnFg: '#ffffff' }
  };
  function renLook(area) {
    var A = AREAS[area] || AREAS.neutral, c = {}, k;
    for (k in REN) c[k] = REN[k];
    for (k in A.c) c[k] = A.c[k];
    var t = look({ id: 'night', group: 'dark', name: 'Renaissance', tag: A.tag, scheme: 'dark', c: c,
      s: { page: 'linear-gradient(180deg, ' + c.bg + ', ' + c.bg + ')', card: 'linear-gradient(180deg, ' + mix(c.card, '#ffffff', 0.015) + ', ' + c.card + ')',
        border: '1px solid ' + c.line, radius: '18px', radiusS: '12px', radiusL: '22px', shadow: 'inset 0 1px 0 rgba(255, 255, 255, .035), 0 1px 2px rgba(0, 0, 0, .4)', blur: 'none',
        title: INTER, num: INTER, body: INTER, weight: '650', track: '-.01em', btn: A.btn || c.accent, btnFg: A.btnFg || c.bg } });
    // graphite, never brown: the accent family's dark steps (the tinted cards, headers and chips) are the page's own greys with a breath of the accent
    t.ramp.a.deep = mix(c.card, c.accent, 0.05); t.ramp.a.bronze = mix(c.line, c.accent, 0.3);
    t.tokens.edge = 'rgba(' + hex3(c.accent).split(',').join(', ') + ', .32)'; t.tokens.glow = c.accent;
    t.jarvis.c2 = mix(c.accent, c.bg, 0.35); t.jarvis.neb1 = hex3(mix(c.accent, c.bg, 0.85)); t.jarvis.neb2 = hex3(c.card); t.jarvis.neb3 = hex3(c.line);
    t.scene = { fog: mix(c.bg, '#000000', 0.25), sky: mix(c.bg, c.card, 0.6), emissive: c.accent, bloom: mix(c.accent, '#ffffff', 0.6), mix: 0.55, harmony: 0.3 };   // 3D scenes lean to the graphite, accents to the area's
    for (k in t.scene) t.tokens[k] = t.scene[k];
    t.area = A === AREAS[area] ? area : 'neutral';
    return t;
  }
  /* ------------------------------------------------------------------ the themes (data only) */
  var THEMES = [
    { id: 'agora', name: 'Default', greek: '', tag: 'Renaissance · each area its own accent', scheme: 'dark',
      // the default that paints nothing: Renaissance graphite since 2026-12-15 (AGORA's marble is retired). These equal olympus.css's :root
      // values. Scenes keep their own colours (mix 0). A saved 'agora' (an older version) is cleared at load (ONE LOOK below).
      tokens: { bg: '#0e0f11', bg2: '#16181b', glass: 'rgba(22, 24, 27, .88)', glass2: 'rgba(27, 29, 32, .96)', line: '#2a2d31',
        edge: 'rgba(214, 218, 224, .32)', text: '#f1f2f4', dim: '#c9cdd3', accent: '#d6dae0', accent2: '#4baff1', glow: '#d6dae0',
        ok: '#77db89', bad: '#e0918a', warn: '#f1984b', shadow: '0 6px 18px rgba(0, 0, 0, .35)', scheme: 'dark', themeColor: '#0e0f11',
        fog: '#0b0c0d', sky: '#131518', emissive: '#d6dae0', bloom: '#eef0f3', mix: 0, harmony: 0 },
      jarvis: null },
    /* RENAISSANCE (owner 2026-12-15): the default look (renLook above; the old violet OLYMPUS NIGHT is retired) */
    renLook('neutral'),
  ];

  /* ------------------------------------------------------------------ helpers */
  var d = document, root = d.documentElement, subs = [], by = {};
  for (var i = 0; i < THEMES.length; i++) by[THEMES[i].id] = THEMES[i];
  var get = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
  var put = function (k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode: this visit only */ } };
  var del = function (k) { try { localStorage.removeItem(k); } catch (e) { /* private mode */ } };
  function hexOf(c) { return typeof c === 'number' ? c : parseInt(String(c).replace('#', '').slice(0, 6), 16); }
  function rgbOf(c) { var n = hexOf(c); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
  function mix(a, b, t) {
    if (!(t > 0) || b == null) return a;                    // 0 (the default theme): the colour untouched, same type and spelling
    t = Math.min(1, t);
    var x = rgbOf(a), y = rgbOf(b), n = 0;
    for (var k = 0; k < 3; k++) n = n * 256 + Math.round(x[k] + (y[k] - x[k]) * t);
    return typeof a === 'number' ? n : '#' + ('000000' + n.toString(16)).slice(-6);
  }
  // an app's identity colour leaning toward the theme accent: its hue turns (the short way round) by t, at most MAX_TURN degrees,
  // and its own saturation and lightness stay. So Tyche stays gold and Oracle cyan in every theme, only warmer or cooler; never
  // a muddy grey (an RGB blend of opposite colours is grey) and never a different colour family.
  var MAX_TURN = 16;
  function hsl(c) {
    var x = rgbOf(c), r = x[0] / 255, g = x[1] / 255, b = x[2] / 255, mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, h = 0, s = 0, dd = mx - mn;
    if (dd) { s = dd / (1 - Math.abs(2 * l - 1)); h = mx === r ? ((g - b) / dd) % 6 : mx === g ? (b - r) / dd + 2 : (r - g) / dd + 4; h *= 60; if (h < 0) h += 360; }
    return [h, s, l];
  }
  function fromHsl(h, s, l) {
    var c = (1 - Math.abs(2 * l - 1)) * s, x = c * (1 - Math.abs((h / 60) % 2 - 1)), m = l - c / 2, r = 0, g = 0, b = 0;
    if (h < 60) { r = c; g = x; } else if (h < 120) { r = x; g = c; } else if (h < 180) { g = c; b = x; } else if (h < 240) { g = x; b = c; } else if (h < 300) { r = x; b = c; } else { r = c; b = x; }
    var n = [r, g, b].map(function (v) { return Math.max(0, Math.min(255, Math.round((v + m) * 255))); });
    return '#' + ('000000' + ((n[0] << 16) | (n[1] << 8) | n[2]).toString(16)).slice(-6);
  }
  function harmonise(app, accent, t) {
    if (!(t > 0) || accent == null) return app;
    var a = hsl(app), b = hsl(accent);
    if (b[1] < 0.15) return mix(app, accent, t);             // a grey accent (silver themes): a plain blend toward it
    var dh = ((b[0] - a[0] + 540) % 360) - 180, turn = Math.max(-MAX_TURN, Math.min(MAX_TURN, dh * Math.min(1, t)));
    return fromHsl((a[0] + turn + 360) % 360, a[1], a[2]);
  }
  function theme(id) { return by[id] || by[DEFAULT]; }

  /* ------------------------------------------------------------------ the reach ramp: slots from a theme */
  function lOf(c) { var x = rgbOf(c); return (Math.max(x[0], x[1], x[2]) + Math.min(x[0], x[1], x[2])) / 5.1; }     // HSL lightness, 0..100
  var REFL = {}, fam;
  for (fam in REF) { REFL[fam] = []; for (i = 0; i < REF[fam].length; i++) REFL[fam].push(lOf(REF[fam][i][1])); }
  function solid(c, bg) {                                    // an 'rgba(...)' token as the colour it shows over the page
    var m = /rgba?\(([^)]*)\)/.exec(String(c));
    if (!m) return c;
    var p = m[1].split(','), al = p.length > 3 ? parseFloat(p[3]) : 1, b = rgbOf(bg), n = 0;
    for (var k = 0; k < 3; k++) n = n * 256 + Math.round(parseFloat(p[k]) * al + b[k] * (1 - al));
    return '#' + ('000000' + n.toString(16)).slice(-6);
  }
  // the earlier themes (no ramp of their own): one from their tokens, so they reach the same pages
  function derive(k) {
    var light = k.scheme === 'light', bg = k.bg, txt = k.text, line = solid(k.line, bg), dim = solid(k.dim, bg), x = k.accent, ink = light ? '#000000' : '#ffffff';
    return { n: { deep: light ? bg : mix(bg, '#000000', 0.5), bg: bg, panel: solid(k.bg2, bg), lift: mix(solid(k.bg2, bg), txt, 0.05), line: line, muted: mix(dim, bg, 0.22),
      soft: dim, text: txt, peak: ink }, a: { deep: mix(x, bg, 0.75), bronze: mix(x, bg, 0.35), accent: x, hi: mix(x, ink, 0.22), pale: mix(x, txt, 0.6) },
      g: { deep: mix(k.ok, bg, 0.7), fill: k.ok, text: k.ok, pale: mix(k.ok, txt, 0.6) }, r: { deep: mix(k.bad, bg, 0.7), fill: k.bad, text: k.bad, pale: mix(k.bad, txt, 0.6) },
      warn: k.warn };
  }
  function rampOf(t, w) {
    if (t.ramp) return w === 'stage' && t.stageRamp ? t.stageRamp : t.ramp;
    return derive(tokens(t.id, w));
  }
  function at(spec, f, L) {
    var refs = REF[f], Ls = REFL[f], last = refs.length - 1;
    if (L <= Ls[0]) return spec[refs[0][0]];
    if (L >= Ls[last]) return spec[refs[last][0]];
    for (var k = 0; k < last; k++) if (L < Ls[k + 1]) return mix(spec[refs[k][0]], spec[refs[k + 1][0]], (L - Ls[k]) / (Ls[k + 1] - Ls[k]));
    return spec[refs[last][0]];
  }
  /** every slot of a ramp: { n0: '#rrggbb', ..., a0, g0, r0 ..., warn } */
  function slots(R) {
    var out = {}, f, g, n, s;
    for (f in GRID) { g = GRID[f]; n = Math.round((g[1] - g[0]) / g[2]); for (s = 0; s <= n; s++) out[f + s] = at(R[f], f, g[0] + s * g[2]); }
    out.warn = R.warn;
    /* the ink floor (2026-11-14, team T2 "lock down the looks"): every slot AGORA writes text in (n20 and up: muted, soft, text; a8 and up: the
     * golds; g7 and up: gains; r8 and up: losses; warn) stays AA (4.5:1) on the look's page, panels and raised panels, on its gradient's
     * colours (a style look's cards over each stop) and on the gold-tinted cards; and those tinted surfaces (a0-a4: the gold-tinted cards and
     * headers, g0-g3 / r0-r3: the gain / loss chips) stay far enough from the muted text to carry it. A blend between two reference colours can
     * fall a little short on a light look (AGORA's #9a8f7d sits just under its muted, so on Ivory it lands just above it) and a monochrome look
     * (Amber: its text IS its accent) tints its cards too bright: such a slot is nudged (its hue kept) until it reads. One that reads is left.
     * The deep fills (g4 / r4) carry the full ink written on them the same way. */
    // INK: 4.5:1 and a little headroom, for the tints a card or a chip lays over these surfaces (a warn row, a gain chip, a glass card)
    var INK = 4.75, page = [out.n3, out.n4, out.n5, out.n7].concat(R.surf || []);
    for (s = 20; s <= 40; s++) out['n' + s] = readable(out['n' + s], page, INK);
    var muted = [out.n24];
    for (s = 0; s <= 4; s++) { out['a' + s] = readable(out['a' + s], muted, 4.5); if (s <= 3) { out['g' + s] = readable(out['g' + s], muted, 4.5); out['r' + s] = readable(out['r' + s], muted, 4.5); } }
    var two = [out.n3, out.n4, out.a1, out.a3].concat(R.surf || []);
    for (s = 7; s <= 15; s++) { out['g' + s] = readable(out['g' + s], two, INK); if (s >= 8) { out['a' + s] = readable(out['a' + s], two, INK); out['r' + s] = readable(out['r' + s], two, INK); } }
    out.warn = readable(out.warn, two, INK);
    // the deep fills (g4 / r4: a Kalshi calendar day laid at .58 over a panel, its number in full ink) carry that ink (Nord's pale sage did not)
    out.g4 = carries(out.g4, out.n37, out.n4, 0.58, INK);
    out.r4 = carries(out.r4, out.n37, out.n4, 0.58, INK);
    return out;
  }
  /** a fill c laid at alpha a over 'under', with 'ink' written on it: c made darker (light ink) or lighter (dark ink), its hue kept, in small
   * steps until the ink reads min:1 on the blend. One that carries it is left. */
  function carries(c, ink, under, a, min) {
    var h = hsl(c), down = relLum(ink) > 0.4, l = h[2], out = c;
    for (var step = 0; step < 44 && contrastOf(ink, mix(under, out, a)) < min; step++) {
      l = down ? Math.max(0, l - 0.025) : Math.min(1, l + 0.025);
      out = fromHsl(h[0], h[1], l);
    }
    return out;
  }
  function relLum(c) { var x = rgbOf(c), s = 0, wt = [0.2126, 0.7152, 0.0722]; for (var q = 0; q < 3; q++) { var v = x[q] / 255; s += wt[q] * (v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)); } return s; }
  function contrastOf(a, b) { var x = relLum(a), y = relLum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  /** c made lighter (on dark surfaces) or darker (on light ones), its hue kept, in small steps until it reaches min:1 on every surface */
  function readable(c, bgs, min) {
    var h = hsl(c), dark = relLum(bgs[0]) < 0.25, l = h[2], out = c, step, q, ok;
    for (step = 0; step < 44; step++) {
      for (ok = true, q = 0; q < bgs.length; q++) if (contrastOf(out, bgs[q]) < min) { ok = false; break; }
      if (ok) return out;
      l = dark ? Math.min(1, l + 0.025) : Math.max(0, l - 0.025);
      out = fromHsl(h[0], h[1], l);
    }
    return out;
  }
  /* the extra slots (2026-11-14, team T2 "lock down the looks"): AGORA's aegean blue (information: --oly-th-info the fill, --oly-th-infot the text,
   * the tokenizer's 'info' family), the shadows a light look needs (AGORA's are black: --oly-th-shadow, --oly-th-e1..e3, softer and ink-tinted)
   * and the keyboard focus ring (--oly-th-ring: the look's own accent, >= 3:1 on its page and panels). Every value is checked against the look's
   * own surfaces here, so a look can never get an unreadable info line or an invisible ring. */
  function extras(R, t, sl) {
    var light = relLum(sl.n3) > 0.35, o = {}, surf = [sl.n3, sl.n4, sl.n5, sl.n7].concat(R.surf || []);
    var it = readable(light ? '#2b5f86' : '#7fa7c2', surf, 4.6), fi = readable(light ? '#3d78a4' : '#4b7a99', [sl.n3, sl.n4].concat(R.surf || []), 3);
    o['--oly-th-info'] = fi; o['--oly-th-info-rgb'] = rgbOf(fi).join(', ');
    o['--oly-th-infot'] = it; o['--oly-th-infot-rgb'] = rgbOf(it).join(', ');
    o['--oly-th-ring'] = readable(sl.a8, [sl.n3, sl.n4, sl.n5], 3);
    if (light) {
      var ink = rgbOf(sl.n37).join(', ');
      o['--oly-th-shadow'] = '0 6px 18px rgba(' + ink + ', .10)';
      o['--oly-th-e1'] = '0 1px 0 rgba(255, 255, 255, .5) inset, 0 1px 2px rgba(' + ink + ', .08), 0 2px 6px rgba(' + ink + ', .06)';
      o['--oly-th-e2'] = '0 1px 0 rgba(255, 255, 255, .5) inset, 0 1px 2px rgba(' + ink + ', .08), 0 6px 16px rgba(' + ink + ', .08), 0 14px 32px rgba(' + ink + ', .06)';
      o['--oly-th-e3'] = '0 1px 0 rgba(255, 255, 255, .5) inset, 0 2px 4px rgba(' + ink + ', .10), 0 12px 28px rgba(' + ink + ', .12), 0 28px 60px rgba(' + ink + ', .10)';
    } else o['--oly-th-shadow'] = String(t.shadow || '0 6px 18px rgba(0, 0, 0, .35)');
    return o;
  }
  /* ONE LOOK (owner 2026-12-18, "getting rid of all this old stuff ... I don't want anything with it"): the old looks and their picker are
   * gone. Every page wears its area's Renaissance look ('night' below, painted in the area accent) and the ONE light / dark choice is
   * renaissance/theme.js's ('ren.theme', Settings > Look and the top-corner button). Whatever an older version saved on this phone (a pick,
   * a mix, the Gate's favourites, the grain layer, their marks) is ignored and cleared at load (retire() below): no page paints an old look again. */
  var PREFERRED = 'night', MIXKEY = 'olympus.themeMix', GRAIN_KEY = 'olympus.grain';
  var OLD_KEYS = [KEY, 'olympus.theme.v', 'olympus.theme.night', 'olympus.theme.night.v', MIXKEY, 'olympus.theme.fav', GRAIN_KEY];
  // a page that follows the phone into light on its own: <meta color-scheme> 'light dark' (the widget page). Zenith's light mode is a choice
  // ('le.theme'), not the phone's setting: a light phone without that choice gets night there too (QA 2026-11-21: it showed AGORA's brown)
  function ownLight() { try { var m = d.querySelector('meta[name="color-scheme"]'); return (pageId() === 'today' && get('le.theme') === '"light"') || !!(m && /light/.test(m.getAttribute('content') || '')); } catch (e) { return false; } }
  function lightPhone() { try { return !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches); } catch (e) { return false; } }
  // Renaissance everywhere; only Jarvis, and a light phone on a page with its own light mode (ownLight), keep the default that paints nothing
  function stored() { return pageId() === 'jarvis' || (lightPhone() && ownLight()) ? DEFAULT : PREFERRED; }
  function implicit() { return true; }
  function readMix() { return null; }
  function pageId() {
    var a = root.getAttribute('data-oly-page'); if (a) return a;
    var sc = d.querySelector('script[data-app]'); if (sc && sc.getAttribute('data-app')) return sc.getAttribute('data-app');
    var p = String(location.pathname || '').replace(/index\.html$/, ''), m = /\/([^\/]+)\/$/.exec(p);
    return /olympus-live\.html$/.test(p) ? 'gate' : m ? m[1] : 'today';
  }
  function lookFor(p, m, g) {
    if (!m) return g;
    var a = m.app && m.app[p], dd = (m.of && m.of[p]) || (p === 'today' ? 'trading' : ''), ds = dd && m.district && m.district[dd];
    return by[a] ? a : by[ds] ? ds : g;
  }
  /* AREA: the page's catalog group (gate-catalog.js arena; Plan & Day / Me by hub), copied here for the first paint
   * (tests/test_no_greek_theme.py checks it). Not listed = neutral; <html data-oly-area> wins. */
  var AREA_OF = (function (m) { var o = {}, a, q, l; for (a in m) { l = m[a].split(' '); for (q = 0; q < l.length; q++) o[l[q]] = a; } return o; })({
    trading: 'ares helios herald delphi forum pythia kairos oracle pantheon pheme chronos nq pillars brain warroom today argus board aegis pnyx labyrinth demeter fates moirai odeon nemesis kronos trading why apollo journal kratos epilogue',
    money: 'ledger harmonia hermes hera chrysos argo plutus oikos mint mercury arbiter business widget',
    plan: 'planner mind lyceum nike arena',
    kalshi: 'kalshi dionysus sibyl kalshicity tyche',
    web: 'agency'
  });
  function pageArea() { var a = root.getAttribute('data-oly-area'); return a && AREAS[a] ? a : AREA_OF[pageId()] || 'neutral'; }
  var areaLooks = {};
  /** a look as THIS page wears it: the Renaissance look in the page's area accent (area = 'neutral' for the plain one); any other look as it is */
  function themeFor(id, area) {
    var th = theme(id); if (th.id !== PREFERRED) return th;
    var a = area === undefined ? pageArea() : area;
    return a === 'neutral' || !AREAS[a] ? th : areaLooks[a] || (areaLooks[a] = renLook(a));
  }
  // PREVIEW: retired with the picker (owner 2026-12-18); previewId stays null, so apply() always paints the page's own look
  var previewId = null;
  function effective() { return previewId || lookFor(pageId(), readMix(), stored()); }
  function tokens(id, where, area) {
    var t = themeFor(id, area), out = {}, k;
    for (k in t.tokens) out[k] = t.tokens[k];
    if (where === 'stage' && t.stage) for (k in t.stage) out[k] = t.stage[k];
    out.id = t.id; out.name = t.name; out.greek = t.greek;
    return out;
  }

  // the names a page's own first-paint copy painted before this script arrived (the <head> copies: Jarvis, the Gate, the hubs, the dashboard, Kalshi)
  var where = null, cur = null, painted = (window.__olyPaint && window.__olyPaint.slice) ? window.__olyPaint.slice() : [];
  var PAINT_KEY = 'olympus.theme.paint', LOOK_KEY = 'olympus.theme.look', NOBLUR_KEY = 'olympus.theme.noblur';
  /* NO BLUR (2026-11-14, team T2 with P2 "speed"): a look whose cards are frosted glass (Glass Aurora, Sunset, Vapor Soft: backdrop-filter blur)
   * costs a blur pass per card. noblur(true) (or <html data-oly-noblur>, or localStorage 'olympus.theme.noblur' = '1') paints the same cards
   * without the blur: each card's glass composited once over the page colour (--oly-th-card-bg solid, --oly-th-card-blur none). The look
   * stays; only the frost goes. Off by default. */
  function noBlur() { return get(NOBLUR_KEY) === '1' || !!(root.hasAttribute && root.hasAttribute('data-oly-noblur')); }
  /** what a look paints on <html> for a place ('page' | 'stage'), computed, nothing touched: { id, scheme, meta, style, vars, jarvis } */
  function paintOf(id, w, ramp, area) {
    var t = tokens(id, w, area), th = themeFor(id, area), vars = {}, k, styled = false;
    for (k in CSS) vars['--oly-' + CSS[k]] = String(t[k]);
    vars['--oly-tone-rgb'] = rgbOf(t.accent).join(', ');
    vars['--oly-glow-rgb'] = rgbOf(t.glow).join(', ');
    vars['color-scheme'] = t.scheme;
    if (ramp !== false) {
      // the reach ramp (every tokenized stylesheet), the feel (radius, heading / number fonts), the extra slots (info blue, shadows, the focus ring)
      var R = rampOf(th, w), sl = slots(R), fe = th.feel, ex = extras(R, t, sl);
      for (k in sl) { vars['--oly-th-' + k] = sl[k]; vars['--oly-th-' + k + '-rgb'] = rgbOf(sl[k]).join(', '); }
      for (k in ex) vars[k] = ex[k];
      if (fe) for (k in FEEL) if (fe[k]) vars[FEEL[k]] = fe[k];
      // a style theme's surfaces, titles and button (not on a light theme's dark stage: those pages keep the kit's own shapes)
      var sty = th.style;
      if (sty && !(w === 'stage' && th.stageRamp)) {
        for (k in STYLE) vars['--oly-th-' + STYLE[k]] = sty[k];
        if (sty.blur && sty.blur !== 'none' && noBlur()) { vars['--oly-th-card-blur'] = 'none'; vars['--oly-th-card-bg'] = solidCard(sty.card, sl.n3); }
        styled = true;
      }
    }
    var j = th.jarvis, jv = null;
    if (j && w === 'page') { jv = {}; for (k = 0; k < JARVIS.length; k++) jv['--' + JARVIS[k]] = j[JARVIS[k]]; }
    return { id: id, scheme: t.scheme, meta: t.themeColor, style: styled ? id : '', vars: vars, jarvis: jv };
  }
  // a frosted card (a translucent colour or a gradient of them) as the solid colour it shows over the page
  function solidCard(c, bg) { var m = String(c).match(/rgba?\([^)]*\)|#[0-9a-fA-F]{6}/g); return m && m.length ? solid(m[0], bg) : bg; }
  /* the look's copy for the <head>s (2026-11-14, T2: no flash of the wrong look): 'olympus.theme.look.<where>.<id>' = paintOf(id, where), written
   * whenever a look is applied and, for every look in use (the one look + each look of the mix), whenever the owner picks; a page whose engine
   * loads after its first frame (the Gate, the hubs, the dashboard, Jarvis, Kalshi) paints the copy of the look IT gets (FIRST PAINT above). */
  function putLook(w, id, P) { if (id !== DEFAULT) put(LOOK_KEY + '.' + w + '.' + id, JSON.stringify({ id: id, scheme: P.scheme, meta: P.meta, style: P.style, vars: P.vars, jarvis: P.jarvis })); }
  function inUse() {
    var u = {}, m = readMix(), k; u[stored()] = 1; if (implicit()) u[PREFERRED] = 1;
    if (m) { for (k in (m.district || {})) if (by[m.district[k]]) u[m.district[k]] = 1; for (k in (m.app || {})) if (by[m.app[k]]) u[m.app[k]] = 1; }
    return u;
  }
  function cacheLooks() {
    var u = inUse(), ws = ['page', 'stage'], id, q;
    for (id in u) if (id !== DEFAULT) for (q = 0; q < ws.length; q++) putLook(ws[q], id, paintOf(id, ws[q], undefined, 'neutral'));
    try {                                                       // the copies of looks no longer in use go (a few KB each)
      var drop = [];
      for (q = 0; q < localStorage.length; q++) { var key = localStorage.key(q); if (key && key.indexOf(LOOK_KEY + '.') === 0 && !u[key.split('.').pop()]) drop.push(key); }
      for (q = 0; q < drop.length; q++) del(drop[q]);
    } catch (e) { /* private mode */ }
  }
  /** paints <html>: the default theme writes nothing (the stylesheets' own values = today's look) */
  function apply(w, opts) {
    where = w || where || 'stage';
    var id = effective(), area = pageArea(), t = tokens(id, where, area), st = root.style, k, styled = false;
    for (k = 0; k < painted.length; k++) st.removeProperty(painted[k]);
    painted = [];
    var paint = function (name, v) { st.setProperty(name, v); painted.push(name); };
    if (id !== DEFAULT) {
      // opts.ramp = false keeps a page's own look (Zenith's own light mode): the tokens only
      var ramp = !opts || opts.ramp === undefined || (typeof opts.ramp === 'function' ? opts.ramp(t, id) : opts.ramp);
      var P = paintOf(id, where, ramp, area);
      for (k in P.vars) paint(k, P.vars[k]);
      styled = !!P.style;
      if (ramp && !previewId) putLook(where, id, themeFor(id, area) === theme(id) ? P : paintOf(id, where, ramp, 'neutral'));
      // the older per-page copy (a <head> cached before 2026-11-14 still reads it); a preview is never copied
      if (!previewId) put(PAINT_KEY + '.' + where + '.' + pageId(), JSON.stringify({ id: id, scheme: P.scheme, meta: P.meta, style: P.style, vars: P.vars }));
      if (opts && opts.jarvis && P.jarvis) for (k in P.jarvis) paint(k, P.jarvis[k]);
      if (opts && typeof opts.extra === 'function') { var x = opts.extra(t, id) || {}; for (k in x) if (x[k] != null) paint(k, String(x[k])); }
    } else if (!previewId) { del(PAINT_KEY + '.' + where + '.' + pageId()); }
    if (styled) root.setAttribute('data-oly-style', id); else root.removeAttribute('data-oly-style');
    root.setAttribute('data-oly-theme', id);
    root.setAttribute('data-oly-area', area);
    root.setAttribute('data-oly-scheme', t.scheme);
    if (opts && opts.meta && id !== DEFAULT) {
      var m = d.querySelector('meta[name="theme-color"]');
      if (m) { if (!m.hasAttribute('data-oly-own')) m.setAttribute('data-oly-own', m.getAttribute('content') || ''); m.setAttribute('content', typeof opts.meta === 'function' ? opts.meta(t) : t.themeColor); }
    } else if (opts && opts.meta) {
      var m0 = d.querySelector('meta[name="theme-color"][data-oly-own]');
      if (m0) m0.setAttribute('content', m0.getAttribute('data-oly-own'));
    }
    // a copy of what was painted, for a page that paints before this script loads (Jarvis's <head>, which never waits on it)
    if (opts && opts.cache && !previewId) {
      var vars = {};
      for (k = 0; k < painted.length; k++) vars[painted[k]] = st.getPropertyValue(painted[k]);
      if (id === DEFAULT) del(PAINT_KEY); else put(PAINT_KEY, JSON.stringify({ id: id, scheme: t.scheme, meta: t.themeColor, style: styled ? id : '', vars: vars }));
    }
    cur = id;
    return t;
  }
  var applyOpts = null;
  function emit() {
    var t = tokens(cur, where);
    for (var i = 0; i < subs.length; i++) { try { subs[i](t, cur); } catch (e) { /* one listener never stops the rest */ } }
  }

  /* ------------------------------------------------------------------ retire the old picker's leftovers (owner 2026-12-18) */
  // ONE LOOK above: a pick, a mix, the Gate's favourites and the scanline + film-grain layer were options of the old look picker. Their
  // keys are cleared once per page load, the grain layer (if an older page left one) goes, and the head copies of retired looks are
  // dropped (cacheLooks keeps only the Renaissance copies the <head>s paint from the first frame).
  function retire() {
    for (var q = 0; q < OLD_KEYS.length; q++) if (get(OLD_KEYS[q]) !== null) del(OLD_KEYS[q]);
    try {
      var drop = [], k;
      for (q = 0; q < localStorage.length; q++) {
        k = localStorage.key(q);
        if (k && k.indexOf(LOOK_KEY + '.') === 0 && k.split('.').pop() !== PREFERRED) drop.push(k);
        else if (k && (k === PAINT_KEY || k.indexOf(PAINT_KEY + '.') === 0)) { var c = null; try { c = JSON.parse(get(k) || 'null'); } catch (e) { c = null; } if (!c || c.id !== PREFERRED) drop.push(k); }
      }
      for (q = 0; q < drop.length; q++) del(drop[q]);
    } catch (e) { /* private mode */ }
  }
  function noGrain() {
    root.setAttribute('data-oly-grain', 'off');
    var el = d.querySelector('.oly-grain'); if (el && el.parentNode) el.parentNode.removeChild(el);
  }
  retire();
  noGrain();
  if (!d.body) d.addEventListener('DOMContentLoaded', noGrain);

  var API = {
    KEY: KEY, DEFAULT: DEFAULT, TOKENS: TOKENS, JARVIS: JARVIS, GRID: GRID, REF: REF,
    /** the reach ramp's slots for a theme: { n0: '#rrggbb' ... warn } (where = 'page' | 'stage') */
    slots: function (id, w) { var t = theme(id === undefined ? effective() : id); return slots(rampOf(t, w || where || 'stage')); },
    STYLE: STYLE,
    /** the old picker's calls, kept so no page throws (owner 2026-12-18): they offer only the Renaissance look and store nothing */
    groups: function () { return [{ id: 'dark', name: 'Renaissance', themes: [by[PREFERRED]] }]; },
    plain: function () { return [by[PREFERRED]]; },
    list: function () { return [by[PREFERRED]]; },
    get: function (id) { return theme(id); },
    /** this page's look; global() = the look every page gets; page() = this page's id */
    id: effective,
    global: stored,
    page: pageId,
    tokens: function (id, w) { return tokens(id === undefined ? effective() : id, w || where || 'stage'); },
    mix: mix,
    harmonise: harmonise,
    rgb: rgbOf,
    /** paint <html> for this page and keep it painted: where = 'page' | 'stage'; opts = { jarvis, cache, meta: true | fn(tokens), extra: fn(tokens, id) -> { '--app-var': value } } */
    apply: function (w, opts) { if (opts) applyOpts = opts; var t = apply(w, applyOpts); return t; },
    /** set(anything): nothing is stored any more; whatever an older page or an import saved is cleared and the Renaissance look stays */
    set: function () {
      previewId = null;
      retire();
      cacheLooks();
      if (where && effective() !== cur) { apply(where, applyOpts); emit(); }
      return effective();
    },
    getMix: readMix,
    setMix: function () { del(MIXKEY); return null; },
    preview: function () { return null; },
    previewing: function () { return null; },
    /** what a look paints for a place, computed (the <head> copy): paintOf(id, 'page' | 'stage') -> { id, scheme, meta, style, vars, jarvis } */
    paintOf: function (id, w) { return paintOf(by[id] ? id : DEFAULT, w || where || 'stage'); },
    /** the frosted-glass cards without their blur (P2's cheap path): noblur() = on?, noblur(true | false) = set it for every page (stored) */
    noblur: function (v) {
      if (v !== undefined) { if (v) put(NOBLUR_KEY, '1'); else del(NOBLUR_KEY); cacheLooks(); if (where) { apply(where, applyOpts); emit(); } }
      return noBlur();
    },
    /** the look a page gets: always the Renaissance look (the mix is retired) */
    lookFor: function (p) { return lookFor(p, null, stored()); },
    on: function (cb) { if (typeof cb === 'function') subs.push(cb); },
    /** the scanline + grain layer is retired: always off */
    grain: function () { return false; },
  };
  window.OLYMPUS_THEMES = API;
  // another tab or the Jarvis frame around this app wrote an old key (an older page still open): clear it again, keep the one look
  window.addEventListener('storage', function (e) {
    if (e.key === NOBLUR_KEY && where && cur !== DEFAULT) { apply(where, applyOpts); emit(); return; }
    if (e.key !== null && OLD_KEYS.indexOf(e.key) < 0) return;
    if (e.newValue != null || e.key === null) retire();
    noGrain();
    if (where && effective() !== cur) { apply(where, applyOpts); emit(); }
  });
})();

/* WARP (olympus/warp.js + warp.css, night-warp 2026-11-19): the world-to-world jump. Every page that loads this file gets it: in <head>
 * (every kit app) the arrival hand-off is read here before the first frame (WARP BOOT: the exact copy of warp.js's, tests.test_warp
 * checks it); then warp.js loads, async, never waited on. Without it every page still loads as before. */
(function () {
  /* WARP BOOT >>> (the copy of olympus/warp.js's) */
  function olyWarpBoot(W, d) { try {
    var r = d.documentElement, s = W.sessionStorage, p = location.pathname.replace(/index\.html?$/, ''), h;
    if (W.__olyWarpIn !== undefined || d.body) return;
    W.__olyWarpIn = null; h = JSON.parse(s.getItem('oly.warp.in') || 'null');
    if (!h || h.to !== p || !(Date.now() - h.t < 6000)) return;
    s.removeItem('oly.warp.in'); W.__olyWarpIn = h;
    r.setAttribute('data-oly-warp', h.f || 'lab'); if (h.hop) r.setAttribute('data-oly-warp-hop', ''); if (h.back) r.setAttribute('data-oly-warp-back', '');
    if (h.a) r.style.setProperty('--ow-a', h.a); if (h.b) r.style.setProperty('--ow-b', h.b); if (h.k) r.style.setProperty('--ow-k', h.k);
    var on = function (c, ms) { r.classList.add(c); setTimeout(function () { r.classList.remove(c); }, ms); };
    if (!('onpagereveal' in W)) { on('oly-warp-in', 1400); return; }
    W.addEventListener('pagereveal', function (e) {
      var v = e.viewTransition; W.__olyWarpVT = v || null;
      if (!v) { on('oly-warp-in', 1400); return; }
      try { if (v.types && v.types.add) v.types.add('oly-warp'); } catch (x) { /* the static type */ }
      var off = function () { r.classList.remove('oly-warp-vt'); }; r.classList.add('oly-warp-vt');
      v.finished.then(off, off); v.ready.then(null, off); setTimeout(off, 3000);
    }, { once: true });
  } catch (e) { /* a plain arrival */ } }
  /* <<< WARP BOOT */
  try {
    olyWarpBoot(window, document);
    var d = document, me = d.currentScript;
    if (window.OLYMPUS_WARP || !me || !me.src || d.querySelector('script[src*="olympus/warp.js"]')) return;
    var s = d.createElement('script'); s.src = new URL('warp.js?v=w5', me.src).href; s.async = true; (d.head || d.documentElement).appendChild(s);
  } catch (e) { /* plain page loads */ }
})();
