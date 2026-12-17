/* Olympus colorways: a few seed colours -> every colour token the Deck (d5) uses, readable by construction
   (text 4.6:1, icons and accents 4.5:1 on their surface, WCAG AA). Shared by:
   - d5.html: applies a colorway from #cw=<base64url seed> or a message {type:'oly-cw', seed} from the picker;
   - the colorway picker page: derive + "More like this" mixes (warmer / cooler / bolder / softer);
   - node tools (tools/cw_round.js): contrast table + screenshots.  Node: const CW = require('./cw.js').
   A seed: {id, name, note, fam, canvas, surface, ink, accent, top?, bg?, faces?, sheen?, flat?}
   - canvas: the screen behind the cards; top: what the header text sits on when bg is a gradient (defaults to canvas);
   - bg: an optional CSS gradient for the screen (colours as #RRGGBB or rgba(); no url());
   - faces: optional own colour per card {trading, money, agency, planner, jarvis} (the "wallet" look). */
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make(); else root.OLYCW = make();
})(this, function () {
  'use strict';
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const HEX = /^#[0-9a-fA-F]{6}$/;
  function hex2rgb(h) {
    h = String(h).trim().replace('#', '');
    if (h.length === 3) h = h.split('').map(c => c + c).join('');
    const n = parseInt(h.slice(0, 6), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(v => v / 255);
  }
  const hx = v => Math.round(clamp(v, 0, 1) * 255).toString(16).padStart(2, '0');
  const rgb2hex = c => ('#' + c.map(hx).join('')).toUpperCase();
  const toLin = v => (v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
  const toGam = v => (v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055);
  function rgb2lab(c) {
    const r = toLin(c[0]), g = toLin(c[1]), b = toLin(c[2]);
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
      1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
      0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s];
  }
  function lab2lin(L, a, b) {
    const l = Math.pow(L + 0.3963377774 * a + 0.2158037573 * b, 3);
    const m = Math.pow(L - 0.1055613458 * a - 0.0638541728 * b, 3);
    const s = Math.pow(L - 0.0894841775 * a - 1.2914855480 * b, 3);
    return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
      -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
      -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s];
  }
  const inGamut = lin => lin.every(v => v >= -0.0005 && v <= 1.0005);
  const linHex = lin => rgb2hex(lin.map(v => toGam(clamp(v, 0, 1))));
  /* OKLCH: [lightness 0-1, chroma, hue degrees] */
  function lch(h) { const [L, a, b] = rgb2lab(hex2rgb(h)); return [L, Math.hypot(a, b), (Math.atan2(b, a) * 180 / Math.PI + 360) % 360]; }
  function fromLch(L, C, H) {
    L = clamp(L, 0, 1); C = Math.max(0, C);
    const at = c => { const r = H * Math.PI / 180; return lab2lin(L, c * Math.cos(r), c * Math.sin(r)); };
    let lin = at(C);
    if (!inGamut(lin)) { // keep lightness and hue, give up chroma until it fits sRGB
      let lo = 0, hi = C; lin = at(0);
      for (let i = 0; i < 22; i++) { const mid = (lo + hi) / 2, t = at(mid); if (inGamut(t)) { lin = t; lo = mid; } else hi = mid; }
    }
    return linHex(lin);
  }
  function mix(a, b, t) { // t of b into a, in OKLab (perceptual)
    const A = rgb2lab(hex2rgb(a)), B = rgb2lab(hex2rgb(b));
    return linHex(lab2lin(A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t));
  }
  function lum(h) { const c = hex2rgb(h).map(toLin); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; }
  function cr(a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  const WHITE = '#FFFFFF', INK = '#0B0D10';
  const inkFor = bg => (cr(WHITE, bg) >= cr(INK, bg) ? WHITE : INK);
  const isDark = bg => cr(WHITE, bg) >= cr(INK, bg);
  /* move a colour's lightness away from bg until it reads (contrast >= min); hue and chroma stay */
  function fit(c, bg, min) {
    if (cr(c, bg) >= min) return c;
    let [L, C, H] = lch(c);
    const down = !isDark(bg);
    for (let i = 0; i < 100; i++) {
      L = clamp(L + (down ? -0.01 : 0.01), 0, 1);
      const t = fromLch(L, C, H);
      if (cr(t, bg) >= min) return t;
      if (L === 0 || L === 1) break;
    }
    return down ? INK : WHITE;
  }
  /* the softest mix of ink into bg that still reads (secondary text) */
  function soft(ink, bg, min) {
    for (let k = 0.46; k > 0; k -= 0.02) { const t = mix(ink, bg, k); if (cr(t, bg) >= min) return t; }
    return ink;
  }
  function haloShadow(c, line) {
    return '0 0 0 1px ' + rgba(line || c, line ? 0.75 : 0.5) + ',0 -12px 30px -8px ' + rgba(c, 0.62) + ',0 -3px 12px -5px ' + rgba(c, 0.6) + ',0 18px 36px -16px rgba(0,0,0,.6)';
  }
  function rgba(h, a) { const c = hex2rgb(h).map(v => Math.round(v * 255)); return 'rgba(' + c.join(',') + ',' + a + ')'; }
  const hueGap = (a, b) => { const d = Math.abs(a - b) % 360; return d > 180 ? 360 - d : d; };

  const BASE = { light: { green: '#0B7A3B', red: '#B42318', amber: '#93550A' }, dark: { green: '#4CD292', red: '#FF8D82', amber: '#F0B65E' } };
  /* every token for one surface (the page, or one card's face) */
  function tokens(surface, ink, accent) {
    const dk = isDark(surface);
    if (cr(ink, surface) < 7) ink = fit(ink, surface, 7);
    const t = { surface: surface, ink: ink };
    t['surface-2'] = mix(surface, ink, dk ? 0.075 : 0.04);
    t.hair = mix(surface, ink, dk ? 0.15 : 0.11);
    t.track = mix(surface, ink, dk ? 0.17 : 0.10);
    t.off = mix(ink, surface, 0.55);
    t['ink-2'] = soft(ink, surface, 4.6);
    t.accent = fit(accent, surface, 4.5);
    t['accent-tint'] = mix(surface, t.accent, dk ? 0.22 : 0.12);
    t['on-accent'] = inkFor(t.accent);
    const B = BASE[dk ? 'dark' : 'light'];
    let amber = B.amber;
    const A = lch(t.accent), M = lch(amber);
    if (A[1] > 0.06 && hueGap(A[2], M[2]) < 30) amber = fromLch(M[0], M[1], 45); // a gold accent: "needs you" turns orange
    t.green = fit(B.green, surface, 4.6);
    t.red = fit(B.red, surface, 4.6);
    t.amber = fit(amber, surface, 4.6);
    ['green', 'red', 'amber'].forEach(n => { t[n + '-tint'] = mix(surface, t[n], dk ? (n === 'amber' ? 0.27 : 0.2) : 0.13); });
    t.focus = t.accent;
    return t;
  }

  function derive(seed) {
    const s = clean(seed);
    const v = Object.assign({ canvas: s.canvas }, tokens(s.surface, s.ink, s.accent));
    const dk = isDark(s.surface);
    const top = s.top || s.canvas;
    const hink = cr(v.ink, top) >= 4.6 ? v.ink : fit(inkFor(top), top, 4.6);
    v.hink = hink; v.hink2 = soft(hink, top, 4.6);
    v.scrim = rgba(s.canvas, dk ? 0.82 : 0.8);
    v.desk = isDark(s.canvas) ? mix(s.canvas, '#000000', 0.45) : mix(s.canvas, '#8A919C', 0.16);
    const sh = dk ? '#000000' : mix(v.ink, s.canvas, 0.15);
    if (s.flat) {
      v.shadow = '0 0 0 1px ' + v.hair;
      v['card-shadow'] = '0 0 0 1px ' + v.hair + ',0 -8px 16px -14px ' + rgba(sh, 0.3);
    } else if (dk) {
      v.shadow = '0 0 0 1px rgba(255,255,255,.06),0 8px 20px -10px rgba(0,0,0,.55)';
      v['card-shadow'] = '0 0 0 1px rgba(255,255,255,.07),0 -10px 22px -12px rgba(0,0,0,.6),0 18px 36px -16px rgba(0,0,0,.6)';
    } else {
      v.shadow = '0 0 0 1px ' + rgba(sh, 0.06) + ',0 1px 2px ' + rgba(sh, 0.06) + ',0 8px 20px -10px ' + rgba(sh, 0.18);
      v['card-shadow'] = '0 0 0 1px ' + rgba(sh, 0.07) + ',0 -10px 22px -14px ' + rgba(sh, 0.32) + ',0 18px 36px -18px ' + rgba(sh, 0.26);
    }
    if (s.outline) { // neon outline cards
      v.shadow = '0 0 0 1px ' + rgba(s.outline, 0.42);
      v['card-shadow'] = '0 0 0 1px ' + rgba(s.outline, 0.62) + ',0 -10px 24px -14px ' + rgba(s.outline, 0.45);
    }
    if (s.halo) { // the cards glow: coloured light around each card, strongest along the top edge (it lights the card behind)
      v.shadow = '0 0 0 1px ' + rgba(s.outline || s.halo, s.outline ? 0.6 : 0.3) + ',0 6px 22px -10px ' + rgba(s.halo, 0.55);
      v['card-shadow'] = haloShadow(s.halo, s.outline);
    }
    const out = { id: s.id, name: s.name, scheme: dk ? 'dark' : 'light', vars: v, bg: s.bg || null, sheen: s.sheen || false, cards: null, glows: null, halo: s.halo || null, outline: s.outline || null };
    if (s.faces) {
      out.cards = {};
      Object.keys(s.faces).forEach(id => {
        const f = s.faces[id], ink = inkFor(f);
        const c = tokens(f, ink, ink);
        c['accent-tint'] = mix(f, c.ink, 0.16); c['on-accent'] = f;
        out.cards[id] = c;
      });
    }
    if (s.glows) { // each card's own colour on its top edge and icon
      out.glows = {};
      Object.keys(s.glows).forEach(id => {
        const surf = out.cards && out.cards[id] ? out.cards[id].surface : v.surface, a = fit(s.glows[id], surf, 4.5);
        out.glows[id] = { glow: s.glows[id], accent: a, tint: mix(surf, a, isDark(surf) ? 0.22 : 0.12) };
      });
    }
    return out;
  }

  /* the CSS that paints a derived colorway over the Deck (wins over [data-theme] tokens) */
  const SKIP = { hink: 1, hink2: 1 };
  const decl = o => Object.keys(o).filter(k => !SKIP[k]).map(k => '--' + k + ':' + o[k]).join(';');
  function css(d) {
    const R = ':root[data-cw]';
    let s = R + '{' + decl(d.vars) + ';--hink:' + d.vars.hink + ';--hink2:' + d.vars.hink2 + ';color-scheme:' + d.scheme + '}';
    s += R + ' .device{background:' + (d.bg || 'var(--canvas)') + '}';
    s += R + ' .card{color:var(--ink)}';
    s += R + ' .statusbar,' + R + ' .h-brand,' + R + ' .h-greet,' + R + ' .topbar .homebtn{color:var(--hink)}';
    s += R + ' .h-date,' + R + ' .h-sum,' + R + ' .h-al-h{color:var(--hink2)}';
    s += R + ' .dots i{background:var(--hink)}';
    if (d.sheen) { // a soft light along each card's top edge: white, or the colour given (a glow)
      const top = typeof d.sheen === 'string' ? rgba(d.sheen, d.scheme === 'dark' ? 0.2 : 0.28) : (d.scheme === 'dark' ? 'rgba(255,255,255,.07)' : 'rgba(255,255,255,.6)');
      const end = typeof d.sheen === 'string' ? rgba(d.sheen, 0) : 'rgba(255,255,255,0)';
      s += R + ' .card{background-image:linear-gradient(180deg,' + top + ',' + end + ' 84px)}';
    }
    if (d.cards) Object.keys(d.cards).forEach(id => { s += R + ' #c-' + id + '{' + decl(d.cards[id]) + '}'; });
    if (d.glows) Object.keys(d.glows).forEach(id => {
      const g = d.glows[id];
      s += R + ' #c-' + id + '{--accent:' + g.accent + ';--accent-tint:' + g.tint + ';--focus:' + g.accent + (d.halo ? ';--card-shadow:' + haloShadow(g.glow, d.outline) : '') + ';background-image:linear-gradient(180deg,' +
        rgba(g.glow, d.scheme === 'dark' ? 0.26 : 0.3) + ',' + rgba(g.glow, 0) + ' 88px)}';
    });
    return s;
  }

  /* only colours and plain gradients get through (the seed may come from a URL or another page) */
  const CARD_IDS = ['trading', 'money', 'agency', 'planner', 'jarvis'];
  function clean(seed) {
    const s = seed || {}, o = {};
    o.id = String(s.id || 'cw').replace(/[^a-z0-9-]/gi, '').slice(0, 48) || 'cw';
    o.name = String(s.name || '').slice(0, 60);
    ['canvas', 'surface', 'ink', 'accent'].forEach(k => {
      if (!HEX.test(s[k] || '')) throw new Error('colorway ' + o.id + ': ' + k + ' is not #RRGGBB');
      o[k] = s[k].toUpperCase();
    });
    if (s.top) { if (!HEX.test(s.top)) throw new Error('colorway ' + o.id + ': top'); o.top = s.top.toUpperCase(); }
    if (s.bg) {
      const b = String(s.bg);
      if (!/^[a-z0-9#(),.%\s-]+$/i.test(b) || /url|image|expression|var\(/i.test(b) || b.length > 600) throw new Error('colorway ' + o.id + ': bg');
      o.bg = b;
    }
    if (s.faces) {
      o.faces = {};
      CARD_IDS.forEach(k => { if (s.faces[k]) { if (!HEX.test(s.faces[k])) throw new Error('colorway ' + o.id + ': face ' + k); o.faces[k] = s.faces[k].toUpperCase(); } });
    }
    if (s.outline) { if (!HEX.test(s.outline)) throw new Error('colorway ' + o.id + ': outline'); o.outline = s.outline.toUpperCase(); }
    if (s.halo) { if (!HEX.test(s.halo)) throw new Error('colorway ' + o.id + ': halo'); o.halo = s.halo.toUpperCase(); }
    if (s.glows) {
      o.glows = {};
      CARD_IDS.forEach(k => { if (s.glows[k]) { if (!HEX.test(s.glows[k])) throw new Error('colorway ' + o.id + ': glow ' + k); o.glows[k] = s.glows[k].toUpperCase(); } });
    }
    o.sheen = typeof s.sheen === 'string' && HEX.test(s.sheen) ? s.sheen.toUpperCase() : !!s.sheen; o.flat = !!s.flat;
    return o;
  }

  /* apply in a page (d5): one <style id="oly-cw">, html[data-cw], data-theme follows the colorway */
  function apply(seed, doc) {
    doc = doc || document;
    const d = derive(seed), H = doc.documentElement;
    let el = doc.getElementById('oly-cw');
    if (!el) { el = doc.createElement('style'); el.id = 'oly-cw'; doc.head.appendChild(el); }
    el.textContent = css(d);
    H.setAttribute('data-cw', d.id);
    H.dataset.theme = d.scheme;
    const m = doc.querySelector('meta[name="theme-color"]');
    if (m) m.setAttribute('content', d.vars.canvas);
    return d;
  }

  /* seeds travel in URLs as base64url JSON */
  function enc(seed) {
    const j = JSON.stringify(seed);
    const b = typeof Buffer !== 'undefined' ? Buffer.from(j, 'utf8').toString('base64') : btoa(unescape(encodeURIComponent(j)));
    return b.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function dec(str) {
    let b = String(str).replace(/-/g, '+').replace(/_/g, '/');
    while (b.length % 4) b += '=';
    const j = typeof Buffer !== 'undefined' ? Buffer.from(b, 'base64').toString('utf8') : decodeURIComponent(escape(atob(b)));
    return JSON.parse(j);
  }

  /* "More like this": the same colorway moved one step warmer / cooler / bolder / softer (lightness kept, so it stays readable) */
  function rot(H, target, step) { const d = ((target - H + 540) % 360) - 180; return (H + clamp(d, -step, step) + 360) % 360; }
  const MOVES = {
    warmer: (L, C, H) => (C < 0.02 ? [L, Math.max(C, 0.014), 70] : [L, C, rot(H, 55, 26)]),
    cooler: (L, C, H) => (C < 0.02 ? [L, Math.max(C, 0.014), 250] : [L, C, rot(H, 245, 26)]),
    bolder: (L, C, H) => [L, C < 0.02 ? C * 1.8 : Math.min(0.32, C * 1.45 + 0.012), H],
    softer: (L, C, H) => [L, C * 0.5, H]
  };
  const MOVE_NAMES = Object.keys(MOVES);
  function xfHex(h, f) { const [L, C, H] = lch(h); const r = f(L, C, H); return fromLch(r[0], r[1], r[2]); }
  function xfStr(str, f) {
    return str.replace(/#[0-9a-fA-F]{6}\b/g, m => xfHex(m, f))
      .replace(/rgba?\((\d+),\s*(\d+),\s*(\d+)(,\s*[\d.]+)?\)/g, (m, r, g, b, a) => {
        const h = xfHex(rgb2hex([r / 255, g / 255, b / 255]), f), c = hex2rgb(h).map(v => Math.round(v * 255));
        return 'rgba(' + c.join(',') + (a || ',1') + ')';
      });
  }
  function variant(seed, move, tag) {
    const f = MOVES[move];
    if (!f) throw new Error('move ' + move);
    const s = JSON.parse(JSON.stringify(clean(seed)));
    const inkMove = (L, C, H) => { const r = f(L, C, H); return [r[0], Math.min(r[1], 0.03), r[2]]; };
    ['canvas', 'surface', 'accent', 'top'].forEach(k => { if (s[k]) s[k] = xfHex(s[k], f); });
    s.ink = xfHex(s.ink, inkMove);
    if (s.bg) s.bg = xfStr(s.bg, f);
    if (s.faces) Object.keys(s.faces).forEach(k => { s.faces[k] = xfHex(s.faces[k], f); });
    if (typeof s.sheen === 'string') s.sheen = xfHex(s.sheen, f);
    if (s.outline) s.outline = xfHex(s.outline, f);
    if (s.halo) s.halo = xfHex(s.halo, f);
    if (s.glows) Object.keys(s.glows).forEach(k => { s.glows[k] = xfHex(s.glows[k], f); });
    s.id = (seed.id + '-' + move.slice(0, 2) + (tag || '')).slice(0, 48);
    s.name = (seed.name || seed.id) + ' · ' + move;
    s.from = seed.id;
    s.fam = seed.fam || '';
    s.note = 'Your mix: ' + move + ' than ' + (seed.name || seed.id) + '.';
    return s;
  }

  /* the contrast pairs that must read (for the check table) */
  function audit(seed) {
    const d = derive(seed), v = d.vars, s = clean(seed), rows = [];
    const add = (where, what, a, b, min) => rows.push({ where, what, ratio: Math.round(cr(a, b) * 100) / 100, min, ok: cr(a, b) >= min - 0.005 });
    add('page', 'text', v.ink, v.surface, 7); add('page', 'small text', v['ink-2'], v.surface, 4.5);
    add('page', 'accent', v.accent, v.surface, 4.5); add('page', 'icon chip', v.accent, v['accent-tint'], 3);
    add('page', 'money +', v.green, v.surface, 4.5); add('page', 'money -', v.red, v.surface, 4.5); add('page', 'needs you', v.amber, v.surface, 4.5);
    add('page', 'needs-you box', v.ink, v['amber-tint'], 4.5);
    add('header', 'title', v.hink, s.top || s.canvas, 4.5); add('header', 'small', v.hink2, s.top || s.canvas, 4.5);
    if (d.cards) Object.keys(d.cards).forEach(id => {
      const c = d.cards[id];
      add(id, 'text', c.ink, c.surface, 4.5); add(id, 'small text', c['ink-2'], c.surface, 4.5);
      add(id, 'money +', c.green, c.surface, 4.5); add(id, 'money -', c.red, c.surface, 4.5); add(id, 'icon chip', c.accent, c['accent-tint'], 3);
    });
    if (d.glows) Object.keys(d.glows).forEach(id => {
      const g = d.glows[id], surf = d.cards && d.cards[id] ? d.cards[id].surface : v.surface;
      add(id, 'edge icon', g.accent, surf, 4.5); add(id, 'edge chip', g.accent, g.tint, 3);
    });
    return rows;
  }

  return { derive, css, apply, clean, enc, dec, variant, MOVES: MOVE_NAMES, audit, mix, cr, lch, fromLch, inkFor, fit, rgba, CARD_IDS };
});
