/* THE POSTS (a-social 12-26): one function draws every image and every frame of a clip: render(ctx, w, h, post, brand, T, opt).
 * T null = the still. Formats: feed 1080x1350, square 1080x1080, story 1080x1920 (top 250 / bottom 320 px stay free of words, Instagram covers
 * them), Google 1200x900. Words never sit on a moving thing. */
import { drawProp, propNames, mix, contrast, HOLIDAY_ART } from './props.js?v=1';
import { LOOK, FACE } from './look.js?v=1';

export const FORMATS = { feed: [1080, 1350, 'Feed post'], story: [1080, 1920, 'Story or Reel'], square: [1080, 1080, 'Square'], google: [1200, 900, 'Google post'] };
export const KIND = { service: 'Service', tip: 'Tip', offer: 'Offer', photo: 'Behind the scenes', faq: 'Question', check: 'Checklist', engage: 'Talk to us', season: 'Season', book: 'Book', team: 'Team', local: 'Local', review: 'Reviews', holiday: 'Holiday' };
const STILL = .3, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), out = k => 1 - (1 - clamp(k)) ** 4;

export function palette(brand) { const L = LOOK[brand.trade], s = L.sets[brand.set || 0] || L.sets[0], c = brand.colors || {}; return { bg: c.bg || s[1], ink: c.ink || s[2], main: c.main || s[3], soft: c.soft || s[4] }; }
const best = (on, ...cs) => cs.reduce((a, b) => contrast(b, on) > contrast(a, on) + .01 ? b : a);
/* the colours of one surface: the field, its type, the loud word, and what the drawing wears so it never melts into the field */
function scheme(p, surf) {
  const f = { main: p.main, soft: p.soft, ink: p.ink, bg: p.bg }[surf] || p.bg, onMain = contrast('#FFFFFF', p.main) >= 3 ? '#FFFFFF' : p.ink;
  const t = surf === 'main' ? onMain : surf === 'ink' ? p.bg : p.ink;
  const em = [p.main, p.soft, p.bg, '#FFFFFF', p.ink].find(c => c !== t && contrast(c, f) >= 3 && contrast(c, t) >= 1.35) || t;
  const pop = surf === 'main' ? (contrast(p.soft, f) > 1.7 ? p.soft : p.bg) : p.main;
  return { f, t, em, prop: { a: p.main, b: p.bg, p: pop, d: p.ink === f ? mix(p.ink, '#FFFFFF', .2) : p.ink, w: '#FFFFFF', s: surf === 'soft' ? p.bg : p.soft } };
}
export function words(h) { const o = []; let em = false; String(h || '').split(/(\*)/).forEach(s => { if (s === '*') em = !em; else s.split(/(\s+)/).forEach(w => { if (w) o.push({ w, em }); }); }); return o; }
/* wrap styled words: a word may be two pieces when the star sits inside it ("yours*?") */
function wrap(g, toks, maxW) {
  const L = [[]]; let x = 0, chunk = []; const sp = g.measureText(' ').width;
  const flush = () => { if (!chunk.length) return true; const cw = chunk.reduce((a, t) => a + g.measureText(t.w).width, 0); if (x && x + sp + cw > maxW) { L.push([]); x = 0; } if (x) x += sp; chunk.forEach((t, i) => { L[L.length - 1].push({ ...t, x }); x += g.measureText(t.w).width; }); chunk = []; return cw <= maxW; };
  let ok = true; for (const t of toks) { if (/^\s+$/.test(t.w)) ok = flush() && ok; else chunk.push(t); } ok = flush() && ok; L.forEach(l => { const e = l[l.length - 1]; l.w = e ? e.x + g.measureText(e.w).width : 0; }); return { L, ok };
}
function setFace(g, face, px) { const f = FACE[face]; g.font = `${f[1]} ${px}px "${f[0]}", "Arial Black", sans-serif`; g.letterSpacing = (px * f[3]).toFixed(2) + 'px'; }
function setBody(g, px, w = 500) { g.font = `${w} ${px}px Manrope, system-ui, sans-serif`; g.letterSpacing = (-px * .012).toFixed(2) + 'px'; }
const MEMO = new Map();
function fit(g, face, up, h, maxW, maxH, top, min = 30) {
  const key = [face, up, h, maxW | 0, maxH | 0, top | 0].join('|'); if (MEMO.has(key)) return MEMO.get(key);
  const toks = words(up ? h.toUpperCase() : h); let px = top, r; const lh = FACE[face][2] * (face === 'Anton' ? 1.13 : 1);
  for (; px > min; px *= .96) { setFace(g, face, px); r = wrap(g, toks, maxW); if (r.ok && r.L.length * px * lh <= maxH) break; }
  const v = { px, L: r.L, lh: px * lh, h: r.L.length * px * lh, w: Math.max(...r.L.map(l => l.w)) }; if (MEMO.size > 900) MEMO.clear(); if (document.fonts.status === 'loaded') MEMO.set(key, v); return v;
}
/* lines rise out of their own slot, one after the other, and leave the same way at the end of the clip */
function lines(g, L, x, y, lh, T, o = {}) {
  L.forEach((l, i) => {
    let dy = 0, a = 1; if (T != null) { const k = out((T - .015 - (o.d || 0) - i * .022) / .1), q = clamp((T - .93 - i * .006) / .05); dy = (1 - k) * lh * 1.1 - q * q * lh * 1.1; a = 1; }
    g.save(); if (T != null) { g.beginPath(); g.rect(x - 4000, y + i * lh - lh * .06, 8000, lh * 1.16); g.clip(); }
    const ox = o.center ? -l.w / 2 : 0; for (const t of l) { g.fillStyle = t.em && o.em ? o.em : o.col; g.globalAlpha = a; g.fillText(t.w, x + ox + t.x, y + i * lh + lh * (o.base || .8) + dy); } g.restore();
  });
}
function head(g, face, up, h, x, y, W, H, top, col, em, T, o = {}) { const f = fit(g, face, up, h, W, H, top); setFace(g, face, f.px); const yy = o.bottom ? y + H - f.h : o.mid ? y + (H - f.h) / 2 : y; lines(g, f.L, x, yy, f.lh, T, { col, em, center: o.center, d: o.d, base: face === 'Anton' ? .88 : .82 }); return { y: yy, h: f.h, px: f.px, w: f.w }; }
function para(g, txt, x, y, W, px, col, T, o = {}) { setBody(g, px, o.w || 500); let r = wrap(g, words(txt), W); if (o.max && r.L.length > o.max) { r.L.length = o.max; const l = r.L[o.max - 1]; if (l.length) l[l.length - 1].w = l[l.length - 1].w.replace(/[.,;:]?$/, '…'); } lines(g, r.L, x, y, px * 1.36, T, { col, center: o.center, d: o.d == null ? .05 : o.d, base: .78 }); return r.L.length * px * 1.36; }
function box(g, x, y, w, h, r, col) { g.fillStyle = col; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }
/* hair, shingles and lawn run past their box: they get the whole field in a split or a print, a round window anywhere else */
const STEAM = new Set(['croissant', 'loaf', 'cup', 'pot', 'cake', 'pole']);                    // taller than their box: a little smaller, a little lower
const BLEED = new Set(['strands', 'shingles', 'hills']);
function prop(g, brand, name, x, y, s, c, T, rot = 0, full = 0) { g.save(); g.letterSpacing = '0px'; g.translate(x, y); if (rot) g.rotate(rot); if (STEAM.has(name)) { g.translate(0, s * .1); s *= .88; } g.scale(s, s); if (BLEED.has(name) && !full) { g.beginPath(); g.arc(0, 0, .98, 0, 7); g.clip(); g.fillStyle = name === 'hills' ? mix(c.s, '#FFFFFF', .35) : c.b; g.fillRect(-1, -1, 2, 2); } drawProp(g, brand.trade, name, T == null ? STILL : T, c, name === 'candle' ? brand._hol : ''); g.restore(); }
function cover(g, im, x, y, w, h, z = 1) { const iw = im.naturalWidth || im.width, ih = im.naturalHeight || im.height, k = Math.max(w / iw, h / ih) * z; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.drawImage(im, x + (w - iw * k) / 2, y + (h - ih * k) / 2, iw * k, ih * k); g.restore(); }
/* whole sentences only, as many as fit the length: a post never stops in the middle of a thought */
const say = (b, max = 130) => { const S = String(b || '').match(/[^.!?]+[.!?]+(?=\s|$)|[^.!?]+$/g) || []; let o = (S.shift() || '').trim(); for (const x of S) { if ((o + ' ' + x.trim()).length > max) break; o += ' ' + x.trim(); } return o; };

/* which of the three drawings, which field, which layout: from the post's place in the month, so three in a row never look alike */
export const LAYOUTS = { hero: 'Big picture', split: 'Split', card: 'Card', type: 'Big words', pattern: 'Pattern' };
const BY = { service: ['hero', 'split'], season: ['hero', 'split'], tip: ['card', 'type'], check: ['list'], faq: ['bubble'], engage: ['bubble'], offer: ['ticket'], photo: ['photo'], book: ['pattern', 'hero'], team: ['pattern'], local: ['pattern', 'type'], review: ['note'], holiday: ['holiday'] };
export function defaultLook(post, i, brand) {
  const L = BY[post.k] || ['hero'], names = propNames(brand.trade), surf = ['main', 'bg', 'soft', 'bg', 'main', 'soft', 'ink', 'main', 'bg'][i % 9];
  return { layout: L[(post.n || 0) % L.length], surf, prop: post.k === 'holiday' ? (HOLIDAY_ART[post.hol] || 'star') : names[(i + Math.floor(i / 3)) % names.length] };
}

export function render(g, w, h, post, brand, T = null, opt = {}) {
  const p = palette(brand), look = post.look, S = scheme(p, look.surf), c = S.prop, F = LOOK[brand.trade].face, up = LOOK[brand.trade].up, wide = w > h, tall = h / w > 1.6;
  const u = Math.min(w, h) / 1080, M = (wide ? 64 : 76) * u, top = tall ? 260 * u : M, bot = tall ? h - 330 * u : h - M, W = w - M * 2; brand = Object.assign(Object.create(brand), { _hol: post.hol });
  g.save(); g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.globalAlpha = 1; g.fillStyle = S.f; g.fillRect(0, 0, w, h);
  const im = opt.photo, footH = 46 * u, fy = bot - footH; let lay = look.layout; if (im && lay !== 'list' && lay !== 'ticket') lay = 'photo';
  const footer = (col = S.t, y = fy) => {
    const nm = brand.name || 'Your business', site = brand.site || ''; let x = M; if (opt.logo) { const k = Math.min(footH * 1.5 / (opt.logo.naturalHeight || 1), 220 * u / (opt.logo.naturalWidth || 1)); const lw = opt.logo.naturalWidth * k, lh = opt.logo.naturalHeight * k; g.drawImage(opt.logo, x, y + footH / 2 - lh / 2, lw, lh); x += lw + 18 * u; }
    setBody(g, 30 * u, 800); g.fillStyle = col; let t = nm; const room = W * (site ? .56 : 1) - (x - M); while (g.measureText(t).width > room && t.length > 4) t = t.slice(0, -2).trimEnd() + '…'; g.fillText(t, x, y + footH * .72);
    if (site) { setBody(g, 28 * u, 500); let s = site, r = W * .42; let px = 28; while (g.measureText(s).width > r && px > 17) setBody(g, --px * u, 500); g.fillText(s, w - M - g.measureText(s).width, y + footH * .72); }
  };
  const tag = (s, x, y, bgc, col) => { setBody(g, 28 * u, 800); const tw = g.measureText(s).width; box(g, x, y, tw + 44 * u, 58 * u, 29 * u, bgc); g.fillStyle = col; g.fillText(s, x + 22 * u, y + 39 * u); return tw + 44 * u; };

  if (lay === 'hero') {
    if (wide) { prop(g, brand, look.prop, w * .77, h * .47, h * .36, c, T); head(g, F, up, post.h, M, top, w * .44, fy - top - 40 * u, 190 * u, S.t, S.em, T, { mid: 1 }); footer(); }
    else {
      const f = fit(g, F, up, post.h, W, h * (tall ? .24 : .37), (F === 'Anton' ? 250 : 178) * u), py = top + f.h + 20 * u, room = fy - 14 * u - py, s = Math.min(w * .5, room * .44);
      prop(g, brand, look.prop, w * .5 + (tall ? 0 : w * .1), py + room * .52, s, c, T); head(g, F, up, post.h, M, top, W, f.h + 2, f.px * 1.0001, S.t, S.em, T); footer();
    }
  } else if (lay === 'split') {
    const other = look.surf === 'bg' ? 'soft' : 'bg', S2 = scheme(p, other);
    if (wide) { g.save(); g.beginPath(); g.rect(w * .5, 0, w * .5, h); g.clip(); g.fillStyle = S2.f; g.fillRect(w * .5, 0, w * .5, h); prop(g, brand, look.prop, w * .75, h * .5, h * .36, S2.prop, T, 0, 1); g.restore(); head(g, F, up, post.h, M, top, w * .5 - M * 1.6, fy - top - 30 * u, 160 * u, S.t, S.em, T, { mid: 1 }); const st = brand.site; brand.site = ''; footer(); brand.site = st; }
    else {
      const cut = h * (tall ? .5 : .54); g.fillStyle = S2.f; g.fillRect(0, 0, w, cut); const ty = tall ? 150 * u : 0; g.save(); g.beginPath(); g.rect(0, 0, w, cut); g.clip(); prop(g, brand, look.prop, w / 2, (cut + ty) / 2, Math.min(w * .4, (cut - ty) * .4) * (BLEED.has(look.prop) ? 1.35 : 1), S2.prop, T, 0, 1); g.restore();
      const f = head(g, F, up, post.h, M, cut + 50 * u, W, (fy - cut - 90 * u) * (tall ? .62 : .8), (F === 'Anton' ? 190 : 140) * u, S.t, S.em, T); const left = fy - 34 * u - (f.y + f.h + 22 * u); if (left > 46 * u) { const n = Math.floor(left / (37 * 1.36 * u)); para(g, say(post.b, n * 46), M, f.y + f.h + 22 * u, W, 37 * u, S.t, T, { max: n }); }; footer();
    }
  } else if (lay === 'card' || lay === 'type') {
    const lab = post.label || KIND[post.k]; if (lay === 'type') { g.save(); g.globalAlpha = .96; prop(g, brand, look.prop, w * (wide ? .82 : .72), tall ? h * .66 : wide ? h * .6 : h * .72, u * (wide ? 215 : 240), c, T, .12); g.restore(); }
    tag(lab, M, top, S.t, S.f);
    if (lay === 'type') { const H = (tall ? h * .66 : h * .72) - 260 * u - top - 100 * u; head(g, F, up, post.h, M, top + 100 * u, wide ? W * .6 : W, wide ? fy - top - 150 * u : Math.max(H, 260 * u), (F === 'Anton' ? 290 : 200) * u, S.t, S.em, T); footer(); }
    else {
      const y0 = top + 104 * u, cw = wide ? W * .62 : W, f = head(g, F, up, post.h, M, y0, cw, h * (wide ? .36 : tall ? .19 : .25), (F === 'Anton' ? 190 : 138) * u, S.t, S.em, T), py = f.y + f.h + 26 * u, ph = para(g, post.short || post.b, M, py, cw * .97, 39 * u, S.t, T, { max: wide ? 6 : 6 });
      if (wide) prop(g, brand, look.prop, w * .81, h * .46, h * .3, c, T); else { const a = py + ph + 24 * u, room = fy - 24 * u - a; prop(g, brand, look.prop, w * .5, a + room / 2, Math.min(room * .42, w * .36), c, T); } footer();
    }
  } else if (lay === 'list') {
    const li = (post.li || []).slice(0, 5), f = head(g, F, up, post.h, M, top, W, h * (wide ? .3 : .24), (F === 'Anton' ? 190 : 136) * u, S.t, S.em, T), y0 = f.y + f.h + 44 * u, rh = Math.min((fy - 40 * u - y0) / li.length, 172 * u), cardC = look.surf === 'bg' ? '#FFFFFF' : S2bg(p, look.surf), inkC = best(cardC, p.ink, '#FFFFFF');
    li.forEach((s, i) => { const k = T == null ? 1 : out((T - .1 - i * .06) / .08) * (1 - clamp((T - .93) / .05)), y = y0 + i * rh; g.save(); g.globalAlpha = k; box(g, M, y + (1 - k) * 30 * u, W, rh - 18 * u, 26 * u, cardC); const q = T == null ? 1 : out((T - .2 - i * .09) / .06), r = 25 * u, cx = M + 60 * u, cy = y + (rh - 18 * u) / 2 + (1 - k) * 30 * u; g.lineWidth = 5 * u; g.strokeStyle = p.main; g.fillStyle = p.main; g.beginPath(); g.arc(cx, cy, r, 0, 7); q > .2 ? g.fill() : g.stroke(); if (q > .2) { g.strokeStyle = best(p.main, '#FFFFFF', p.ink); g.lineWidth = 6 * u; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(cx - 11 * u, cy + 1 * u); g.lineTo(cx - 3 * u, cy + 9 * u); g.lineTo(cx + 12 * u, cy - 9 * u); g.stroke(); }
      let px = 43; setBody(g, px * u, 700); while (g.measureText(s).width > W - 150 * u && px > 26) setBody(g, --px * u, 700); g.fillStyle = inkC; g.fillText(s, M + 112 * u, cy + px * .34 * u); g.restore(); });
    const end = y0 + rh * li.length; if (fy - end > 260 * u) prop(g, brand, look.prop, w / 2, (end + fy) / 2, (fy - end) * .4, c, T); footer();
  } else if (lay === 'bubble') {
    const cardC = look.surf === 'bg' ? p.main : '#FFFFFF', C2 = { t: best(cardC, '#FFFFFF', p.ink) }, em = [p.main, p.soft].find(x => x !== cardC && contrast(x, cardC) >= 3) || C2.t, bw = wide ? W * .62 : W, bh = wide ? fy - top - 116 * u : h * (tall ? .3 : .46), k = T == null ? 1 : out((T - .01) / .09) * (1 - clamp((T - .95) / .05));
    prop(g, brand, look.prop, wide ? w * .82 : w * .66, wide ? h * .56 : (top + bh + fy) / 2 + 10 * u, wide ? h * .26 : Math.min((fy - top - bh) * .44, w * .4), c, T);
    g.save(); g.translate(M, top + bh); g.scale(.6 + .4 * k, .6 + .4 * k); g.globalAlpha = k; g.translate(-M, -top - bh); box(g, M, top, bw, bh, 54 * u, cardC); g.fillStyle = cardC; g.beginPath(); g.moveTo(M + 90 * u, top + bh - 4 * u); g.quadraticCurveTo(M + 90 * u, top + bh + 60 * u, M + 40 * u, top + bh + 84 * u); g.quadraticCurveTo(M + 160 * u, top + bh + 70 * u, M + 190 * u, top + bh - 4 * u); g.fill();
    const room = post.k === 'engage' ? .5 : 1, f = head(g, F, up, post.h, M + 52 * u, top + 48 * u, bw - 104 * u, bh * (room === 1 ? .62 : .5) - 20 * u, (F === 'Anton' ? 190 : 140) * u, C2.t, em, T, { d: .05 }), y = f.y + f.h + 20 * u, n = Math.floor((top + bh - 36 * u - y) / (36 * 1.36 * u)); if (n > 0) para(g, say(post.b, n * 44), M + 52 * u, y, bw - 104 * u, 37 * u, C2.t, T, { d: .1, max: n }); g.restore(); footer();
  } else if (lay === 'ticket') {
    const tw = wide ? W : W, y0 = wide ? top + 10 * u : top + (tall ? 0 : 30 * u), th = wide ? fy - y0 - 50 * u : h * (tall ? .4 : .6), cardC = '#FFFFFF', cut = y0 + th * .62, em = contrast(p.main, '#FFFFFF') >= 3 ? p.main : p.ink, k = T == null ? 0 : Math.sin(T * Math.PI * 2) * .008; g.save(); g.translate(w / 2, y0 + th / 2); g.rotate(k + (wide ? 0 : -.022)); g.translate(-w / 2, -y0 - th / 2);
    g.fillStyle = 'rgba(0,0,0,.13)'; g.beginPath(); g.roundRect(M + 10 * u, y0 + 16 * u, tw, th, 34 * u); g.fill(); box(g, M, y0, tw, th, 34 * u, cardC); g.fillStyle = S.f; for (const x of [M, M + tw]) { g.beginPath(); g.arc(x, cut, 30 * u, 0, 7); g.fill(); }
    g.setLineDash([4 * u, 18 * u]); g.lineCap = 'round'; g.lineWidth = 6 * u; g.strokeStyle = mix(p.ink, '#FFFFFF', .55); g.beginPath(); g.moveTo(M + 60 * u, cut); g.lineTo(M + tw - 50 * u, cut); g.stroke(); g.setLineDash([]);
    const f = head(g, F, up, post.h, M + 60 * u, y0 + 54 * u, tw - 120 * u, th * .62 - 90 * u, (F === 'Anton' ? 220 : 160) * u, p.ink, em, T, { mid: 1 }); void f; const pr = th * .15; prop(g, brand, look.prop, M + tw - 60 * u - pr, cut + th * .19, pr, { a: p.main, b: p.bg, p: p.main, d: p.ink, w: '#FFFFFF', s: p.soft }, T); const nl = Math.floor((th * .38 - 60 * u) / (36 * 1.36 * u)); para(g, say(post.b, nl * 30), M + 60 * u, cut + 38 * u, tw - 170 * u - pr * 2, 36 * u, p.ink, T, { max: nl }); g.restore();
    if (tall) prop(g, brand, look.prop, w / 2, (y0 + th + fy) / 2 + 20 * u, (fy - y0 - th) * .4, c, T); footer();
  } else if (lay === 'photo') {
    if (im) {
      cover(g, im, 0, 0, w, h, T == null ? 1 : 1.03 + .03 * Math.sin(T * Math.PI * 2)); const f = fit(g, F, up, post.h, W - 96 * u, h * .2, (F === 'Anton' ? 130 : 96) * u), bh = f.h + 150 * u, y = bot - bh + (tall ? 0 : 20 * u); box(g, M - 20 * u, y, W + 40 * u, bh, 34 * u, p.bg); head(g, F, up, post.h, M + 28 * u, y + 40 * u, W - 96 * u, f.h + 2, f.px * 1.0001, p.ink, contrast(p.main, p.bg) >= 3 ? p.main : p.ink, T); g.save(); g.translate(28 * u, 0); const m = W; footer(p.ink, y + bh - 70 * u); void m; g.restore();
    } else {                                                                              // no photo yet: a print on the wall, honest about being a drawing
      const s = Math.min(W, (fy - top) * .66), px = w / 2 - s / 2, y = top + 6 * u, S2 = scheme(p, look.surf === 'soft' ? 'main' : 'soft'); g.save(); if (wide) g.translate(-w * .24, 0); g.translate(w / 2, y + s / 2); g.rotate(-.035 + (T == null ? 0 : .008 * Math.sin(T * Math.PI * 2))); g.translate(-w / 2, -y - s / 2); box(g, px + 10 * u, y + 18 * u, s, s, 10 * u, 'rgba(0,0,0,.16)'); box(g, px, y, s, s, 10 * u, '#FFFFFF'); g.save(); g.beginPath(); g.rect(px + 34 * u, y + 34 * u, s - 68 * u, s - 130 * u); g.clip(); g.fillStyle = S2.f; g.fillRect(px, y, s, s); prop(g, brand, look.prop, w / 2, y + s / 2 - 30 * u, s * .34, S2.prop, T, 0, 1); g.restore(); g.restore();
      wide ? head(g, F, up, post.h, w * .55, top, w * .45 - M, fy - top - 40 * u, 130 * u, S.t, S.em, T, { mid: 1 }) : head(g, F, up, post.h, M, y + s + 50 * u, W, fy - y - s - 84 * u, (F === 'Anton' ? 180 : 122) * u, S.t, S.em, T); footer();
    }
  } else if (lay === 'pattern') {
    const n = propNames(brand.trade), st = 250 * u; g.save(); for (let r = -1; r < h / st + 1; r++) for (let i = -1; i < w / st + 1; i++) { const nm = n[((i + r * 2) % n.length + n.length) % n.length]; if (nm === 'shingles' || nm === 'hills' || nm === 'strands') continue; prop(g, brand, nm, (i + (r % 2 ? .5 : 0) + .5) * st, (r + .5) * st, 82 * u, c, T, ((i * 7 + r * 5) % 5 - 2) * .1); } g.restore();
    const cardC = look.surf === 'bg' ? p.main : p.bg, tc = best(cardC, '#FFFFFF', p.ink), em = [p.main, p.soft].find(x => x !== cardC && contrast(x, cardC) >= 3) || tc, cw = wide ? W * .72 : W, ch = wide ? h * .62 : Math.min(h * .5, 700 * u), x = (w - cw) / 2, y = tall ? h * .3 : (h - ch) / 2; box(g, x + 10 * u, y + 16 * u, cw, ch, 44 * u, 'rgba(0,0,0,.18)'); box(g, x, y, cw, ch, 44 * u, cardC);
    head(g, F, up, post.h, x + 56 * u, y + 54 * u, cw - 112 * u, ch - 190 * u, (F === 'Anton' ? 230 : 160) * u, tc, em, T, { mid: 1 }); g.save(); const ob = [M, W]; g.translate(x + 56 * u - ob[0], 0); const nm = brand.site; if (cw - 112 * u < W) { setBody(g, 30 * u, 800); g.fillStyle = tc; g.fillText(brand.name || 'Your business', M, y + ch - 58 * u); setBody(g, 28 * u, 500); if (nm) { let q = 28; while (g.measureText(nm).width > cw * .4 && q > 17) setBody(g, --q * u, 500); g.fillText(nm, M + cw - 112 * u - g.measureText(nm).width, y + ch - 58 * u); } } g.restore();
  } else if (lay === 'note') {
    const nh = wide ? fy - top - 60 * u : h * (tall ? .36 : .56), y = top + (tall ? 0 : 6 * u); box(g, M + 10 * u, y + 16 * u, W, nh, 40 * u, 'rgba(0,0,0,.14)'); box(g, M, y, W, nh, 40 * u, '#FFFFFF'); const em = contrast(p.main, '#FFFFFF') >= 3 ? p.main : p.ink, f = head(g, F, up, post.h, M + 60 * u, y + 56 * u, W - 120 * u, nh * .46, (F === 'Anton' ? 200 : 140) * u, p.ink, em, T);
    const lx = M + 60 * u, L = W - 120 * u, rows = 3, y1 = f.y + f.h + 60 * u, rg = Math.min(74 * u, (y + nh - 40 * u - y1) / rows); for (let i = 0; i < rows; i++) { const yy = y1 + (i + .7) * rg; g.lineCap = 'round'; g.lineWidth = 5 * u; g.strokeStyle = mix(p.ink, '#FFFFFF', .82); g.beginPath(); g.moveTo(lx, yy); g.lineTo(lx + L * (i === 2 ? .62 : 1), yy); g.stroke(); }
    if (T == null || Math.floor(T * 12) % 2 === 0) { g.strokeStyle = em; g.lineWidth = 6 * u; g.beginPath(); g.moveTo(lx + 4 * u, y1 + .12 * rg); g.lineTo(lx + 4 * u, y1 + .58 * rg); g.stroke(); }                                                       // an empty note and a waiting cursor: never an invented review
    if (!wide) prop(g, brand, look.prop, w * .5, (y + nh + fy) / 2 + 6 * u, Math.min((fy - y - nh) * .42, w * .32), c, T); footer();
  } else {                                                                                  // holiday
    const calm = post.calm, H = calm ? { ...c, w: S.t } : c; if (!calm) { for (let i = 0; i < 26; i++) { const x = ((i * 397) % 1000) / 1000 * w, sp = 1 + (i % 2), y = ((((i * 613) % 1000) / 1000 + (T == null ? 0 : T) * sp) % 1) * (h + 80 * u) - 40 * u; g.save(); g.globalAlpha = .55; g.fillStyle = i % 3 ? mix(S.f, '#FFFFFF', .6) : S.em; g.beginPath(); g.arc(x, y, (5 + (i % 4) * 3) * u, 0, 7); g.fill(); g.restore(); } }
    if (wide) { prop(g, brand, look.prop, w * .78, h * .46, h * .3, H, T); head(g, F, up, post.h, M, top, w * .48, fy - top - 40 * u, 170 * u, S.t, S.em, T, { mid: 1 }); }
    else { const s = Math.min(w * .37, (fy - top) * .27); prop(g, brand, look.prop, w / 2, top + s * 1.12, s, H, T); const y = top + s * 2.26 + 30 * u; head(g, F, up, post.h, w / 2, y, W, fy - y - 50 * u, (F === 'Anton' ? 230 : 160) * u, S.t, S.em, T, { center: 1, mid: 1 }); } footer();
  }
  g.restore();
}
const S2bg = (p, surf) => surf === 'ink' ? mix(p.ink, '#FFFFFF', .1) : surf === 'main' ? '#FFFFFF' : '#FFFFFF';

/* ---- a checklist as a swipe post: cover, one slide per point, the last one asks to save it ---- */
export const slideCount = post => post.li ? post.li.length + 2 : 0;
export function renderSlide(g, w, h, post, brand, i, opt = {}) {
  const n = slideCount(post), names = propNames(brand.trade), pal = palette(brand), F = LOOK[brand.trade].face, up = LOOK[brand.trade].up, u = Math.min(w, h) / 1080, M = 76 * u;
  if (i === 0) { render(g, w, h, { ...post, k: 'tip', look: { layout: 'hero', surf: 'main', prop: post.look.prop } }, brand, null, { logo: opt.logo }); }
  else if (i === n - 1) { render(g, w, h, { ...post, li: null, k: 'book', h: 'Save it for *later*', look: { layout: 'pattern', surf: 'soft', prop: post.look.prop } }, brand, null, {}); return; }
  else {
    const S = scheme(pal, ['bg', 'soft'][(i - 1) % 2]); g.save(); g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.fillStyle = S.f; g.fillRect(0, 0, w, h); const big = contrast(pal.main, S.f) >= 2.2 ? pal.main : S.t;
    setFace(g, F, 420 * u); g.fillStyle = big; g.fillText(String(i), M - 14 * u, M + 350 * u); prop(g, brand, names[(names.indexOf(post.look.prop) + i + names.length) % names.length], w * .72, h * .775, w * .23, S.prop, null);
    head(g, F, up, post.li[i - 1], M, M + 400 * u, w - M * 2, h * .24, (F === 'Anton' ? 200 : 136) * u, S.t, S.em, null); setBody(g, 30 * u, 800); g.fillStyle = S.t; g.fillText(brand.name || 'Your business', M, h - M - 12 * u); g.restore();
  }
  // the dots say how far along
  const S = scheme(pal, i ? ['bg', 'soft'][(i - 1) % 2] : 'main'); g.save(); for (let k = 0; k < n; k++) { g.globalAlpha = k === i ? 1 : .35; box(g, w - M - (n - k) * 24 * u, M - 24 * u, 14 * u, 14 * u, 7 * u, S.t); } g.restore();
}

/* ---- the reel: title, three tips, a last card. 15 seconds, and the end rolls into the start ---- */
const SC = 3, IN = .38;
export function reelScenes(posts, brand, pack) {
  const names = propNames(brand.trade), use = posts.filter(p => p.k === 'tip' && !(p.ask && (brand.answers || {})[p.ask] !== 'yes')); for (const p of posts) if (use.length < 3 && p.k === 'service' && !p.ask) use.push(p); const tips = use.slice(0, 3); if (tips.length < 2) return null; const only = tips.every(p => p.k === 'tip'), nn = tips.length;
  return [{ k: 'tip', h: `${nn} ${only ? 'tips' : 'things'} from your *${pack.pro}*`, look: { layout: 'hero', surf: 'main', prop: names[0] } }, ...tips.map((p, i) => ({ ...p, label: `${i + 1} of ${nn}`, li: null, look: { layout: 'card', surf: ['bg', 'soft', 'ink'][i], prop: names[(i + 1) % names.length] } })), { k: 'book', h: 'Save it. *Send* it to a friend.', look: { layout: 'pattern', surf: 'soft', prop: names[0] } }];
}
export function renderReel(g, w, h, scenes, brand, T, opt = {}) {
  const n = scenes.length, len = n * SC, t = (T % 1) * len, i = Math.floor(t / SC) % n, local = t - i * SC, next = (i + 1) % n, one = (k, s) => render(g, w, h, scenes[k], brand, .001 + s / 6, { logo: opt.logo });
  one(i, local + IN); const q = local - (SC - IN); if (q > 0) { const e = 1 - (1 - q / IN) ** 3, y = h * (1 - e); g.save(); g.beginPath(); g.rect(0, y, w, h); g.clip(); g.translate(0, y); one(next, q); g.restore(); }
}
export const reelMs = scenes => scenes.length * SC * 1000;
