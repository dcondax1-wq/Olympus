/* Market Replay: one session, future hidden. Bars come from the site's own replay files (nq/replay). What is not known yet is never put on the page. */
import { h, fill, page, load, sessions, seg, empty, src, num, signed, pct, day, hmm, ny, isNum, kind, board, alpha, wilson } from './_kit.js';
const BASE = '../../nq/replay/', KEY = 'deepfield.replay.v1';
const clock = m => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`;
/** 5-minute bars into bigger ones, only from bars already shown */
export function group(b, tf) { if (tf === 5) return b; const o = []; for (const x of b) { const k = Math.floor(x[0] / (tf * 60)), l = o[o.length - 1]; if (l && l.k === k) { l[2] = Math.max(l[2], x[2]); l[3] = Math.min(l[3], x[3]); l[4] = x[4]; } else { const n = x.slice(); n.k = k; o.push(n); } } return o; }
/** levels that could be drawn at bar n, from the bars up to n only */
export function levels(all, n, meta) {
  const b = all.slice(0, n), on = b.filter((_, i) => meta[i].pre), or = b.filter((_, i) => meta[i].m >= 570 && meta[i].m < 600 && !meta[i].pre), rth = meta[n - 1] && !meta[n - 1].pre, L = [];
  if (on.length) { L.push(['Overnight high', Math.max(...on.map(x => x[2]))], ['Overnight low', Math.min(...on.map(x => x[3]))]); }
  if (rth && or.length) { L.push(['Open', or[0][1]]); if (meta[n - 1].m >= 595) L.push(['30-min high', Math.max(...or.map(x => x[2]))], ['30-min low', Math.min(...or.map(x => x[3]))]); }
  return L;
}
export function facts(S, i, nowMin) { const out = { known: [], locked: {} }; for (const f of S.feats) { const k = hmm(f.knownAt); if (k == null || !S.has(f.id) || f.id === 'px_open') continue; if (k <= nowMin) { const v = S.get(i, f.id); if (isNum(v)) out.known.push({ f, v, k }); } else (out.locked[f.knownAt] = out.locked[f.knownAt] || []).push(f.label); } return out; }
/** the bots' log was written afterwards: drop the part that says how it ended */
export const unspoil = e => e.kind === 'setup' ? `${e.side || ''} setup looked at`.trim() : String(e.text || e.kind);
let stopAll = null;
/** the bar that ends the session: the 15:55 bar, or the last one recorded when the file stops earlier (then short = its end time) */
export function lastBar(meta) { const i = meta.findIndex(x => !x.pre && x.m >= 955); if (i >= 0) return { i, short: null }; const z = meta.length - 1; if (z < 0 || meta[z].pre) return { i: -1, short: null }; const m = meta[z].m + 5; return { i: z, short: `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}` }; }
export default {
  id: 'replay', title: 'Market Replay',
  async mount(el, ctx) {
    let dead = false, timer = 0, bd = null; stopAll = () => { dead = true; clearInterval(timer); document.removeEventListener('keydown', key); if (bd) bd.stop(); };
    const root = page('replay', 'Market Replay', 'Go back to a morning you already know the ending of, and find out what you would have known.'); el.append(root);
    const [ix, S] = await Promise.all([load(BASE + 'index', { store: null }), sessions(ctx)]); if (dead) return;
    const days = ((ix && ix.days) || []).map(d => d.day).sort().reverse(); if (!days.length) { root.append(empty('No replay bars found', 'This page plays the 5-minute bars in the site\'s replay folder, and it could not read them.')); return; }
    const q = new URLSearchParams(location.hash.split('?')[1] || ''), st = { day: days.includes(q.get('d')) ? q.get('d') : days[0], n: 1, tf: 5, sp: 2, span: innerWidth < 700 ? 72 : 150, bars: [], meta: [], ev: [], call: null };
    const sel = h('select', { 'aria-label': 'Session', onchange: () => open(sel.value) }, days.map(d => h('option', { value: d }, day(d)))); sel.value = st.day;
    const time = h('output.rp-time'), px = h('span.rp-px'), wrap = h('div.rp-chart'), scrub = h('input.rp-scrub', { type: 'range', min: 1, max: 1, value: 1, 'aria-label': 'Time in the session', oninput: () => { pause(); seek(+scrub.value); } });
    const play = h('button.rp-play', { type: 'button', 'aria-label': 'Play', onclick: () => timer ? pause() : run() }), feed = h('div.rp-feed'), know = h('div.rp-know'), call = h('div.rp-call');
    const b1 = (t, l, f) => h('button.ap-btn', { type: 'button', 'aria-label': l, onclick: f }, t);
    root.append(h('div.ap-bar', sel, seg([[5, '5m'], [15, '15m'], [30, '30m']], 5, v => { st.tf = v; bd.redraw(); }, 'Bar size'), b1('Surprise me', 'Random day', () => { const d = days[Math.floor(Math.random() * days.length)]; sel.value = d; open(d); })),
      h('div.rp-grid', h('div.rp-stage', h('div.rp-top', time, px), wrap, scrub,
        h('div.rp-ctl', b1('‹', 'Back one bar', () => { pause(); seek(st.n - st.tf / 5); }), play, b1('›', 'Forward one bar', () => { pause(); seek(st.n + st.tf / 5); }), seg([[1, '1×'], [2, '2×'], [5, '5×'], [12, '12×']], 2, v => { st.sp = v; if (timer) run(); }, 'Speed')),
        h('div.rp-jump', [['8:30', 510], ['9:30', 570], ['10:00', 600], ['12:00', 720], ['Close', 960]].map(([t, m]) => b1(t, 'Jump to ' + t, () => { pause(); seek(at(m)); }))), call), h('aside.rp-side', know), feed),
      src(kind('recorded'), ' 5-minute NQ bars from the site\'s replay files, New York time. Bars are not drawn, and facts are not shown, before their time. Keys: space plays, arrows step.'));
    bd = board(wrap, draw, 'NQ candles up to the replay time');
    const at = m => { const i = st.meta.findIndex(x => !x.pre2 && x.m >= m); return i < 0 ? st.bars.length : Math.max(1, i); };
    const nowMin = () => { const m = st.meta[st.n - 1]; return m ? (m.pre2 ? 0 : m.m + 5) : 0; };
    function pause() { clearInterval(timer); timer = 0; play.textContent = '▶'; play.setAttribute('aria-label', 'Play'); }
    function run() { clearInterval(timer); if (st.n >= st.bars.length) seek(at(570)); timer = setInterval(() => { seek(st.n + 1); if (st.n >= st.bars.length) pause(); }, 1000 / st.sp); play.textContent = '❚❚'; play.setAttribute('aria-label', 'Pause'); }
    function seek(n) { st.n = Math.max(1, Math.min(st.bars.length, Math.round(n))); scrub.value = st.n; scrub.style.setProperty('--p', st.n / st.bars.length * 100 + '%'); side(); bd.redraw(); }
    function key(e) { if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) && e.target !== scrub) return; if (e.key === ' ') { if (e.target.tagName === 'BUTTON') return; e.preventDefault(); timer ? pause() : run(); } else if (e.key === 'ArrowRight' && e.target !== scrub) { pause(); seek(st.n + 1); } else if (e.key === 'ArrowLeft' && e.target !== scrub) { pause(); seek(st.n - 1); } }
    document.addEventListener('keydown', key);
    async function open(d) {
      pause(); st.day = d; const j = await load(BASE + d, { store: null }); if (dead || st.day !== d) return; if (!j || !j.bars) { fill(know, empty('That day did not load', 'Try another date.')); return; }
      st.bars = j.bars; st.meta = j.bars.map(b => { const t = ny(b[0]); return { m: t.m, pre2: t.d < d, pre: t.d < d || t.m < 570 }; }); st.ev = (j.events || []).filter(e => !/blitz/i.test(JSON.stringify(e))); st.i = S ? S.find(d) : -1; scrub.max = st.bars.length; st.call = null; st.sig = ''; seek(at(570));
    }
    function draw(b, g, c) {
      const all = st.bars.slice(0, st.n); if (!all.length) return; const v = group(all, st.tf), R = 68, B = 20, W = b.w - R, H = b.h - B, cnt = Math.min(st.span, Math.round(st.span)), room = Math.round(cnt * .12), cw = W / cnt, sh = v.slice(-(cnt - room)), LV = levels(st.bars, st.n, st.meta);
      let hi = Math.max(...sh.map(x => x[2])), lo = Math.min(...sh.map(x => x[3])); const pad = (hi - lo) * .12 || 5; hi += pad; lo -= pad; const Y = p => (hi - p) / (hi - lo) * H, X = i => (i + .5) * cw;
      g.font = `11px ${c.mono}`; g.textBaseline = 'middle'; const step = [5, 10, 20, 25, 50, 100, 200, 250, 500].find(q => (hi - lo) / q < 7) || 1000;
      for (let p = Math.ceil(lo / step) * step; p < hi; p += step) { g.fillStyle = alpha(c.line, .8); g.fillRect(0, Math.round(Y(p)), W, 1); g.fillStyle = c.dim; g.fillText(num(p, 0), W + 8, Y(p)); }
      let lastx = -99; sh.forEach((x, i) => { const t = ny(x[0]); if (t.m % (cw * 12 > 40 && st.tf === 5 ? 60 : 180) === 0 && X(i) - lastx > 44) { lastx = X(i); g.fillStyle = c.dim; g.textAlign = 'center'; g.fillText(t.hm.replace(/^0/, ''), X(i), H + 11); g.textAlign = 'left'; } if (t.m === 570) { g.fillStyle = alpha(c.blue, .55); g.fillRect(Math.round(X(i) - cw / 2), 0, 1, H); } });
      g.fillStyle = alpha(c.violet, .05); const fx = sh.length * cw; g.fillRect(fx, 0, W - fx, H); g.save(); g.beginPath(); g.rect(fx, 0, W - fx, H); g.clip(); g.strokeStyle = alpha(c.violet, .16); g.beginPath(); for (let q = -H; q < W - fx; q += 9) { g.moveTo(fx + q, H); g.lineTo(fx + q + H, 0); } g.stroke(); g.restore();
      const used = []; for (const [n, p] of LV) { if (p > hi || p < lo) { const top = p > hi; let ey = top ? 9 : H - 9; while (used.some(u => Math.abs(u - ey) < 14)) ey += top ? 15 : -15; used.push(ey); g.font = `11px ${c.sans}`; const tx = `${top ? '▲' : '▼'} ${n} ${num(p, 0)}`, tw = g.measureText(tx).width; g.fillStyle = alpha(c.panel, .85); g.fillRect(4, ey - 8, tw + 8, 16); g.fillStyle = c.dim; g.fillText(tx, 8, ey); continue; } g.strokeStyle = alpha(c.blue, .6); g.setLineDash([2, 4]); g.beginPath(); g.moveTo(0, Y(p)); g.lineTo(W, Y(p)); g.stroke(); g.setLineDash([]); let ty = Y(p) - 8; if (used.every(u => Math.abs(u - ty) > 13)) { used.push(ty); g.font = `11px ${c.sans}`; const tw = g.measureText(n).width; g.fillStyle = alpha(c.panel, .85); g.fillRect(4, ty - 7, tw + 8, 14); g.fillStyle = c.blue; g.fillText(n, 8, ty); } }
      const bw = Math.max(1, Math.min(14, cw * .68)); sh.forEach((x, i) => { const up = x[4] >= x[1]; g.fillStyle = up ? c.good : c.bad; g.fillRect(Math.round(X(i) - .5), Y(x[2]), 1, Math.max(1, Y(x[3]) - Y(x[2]))); const y0 = Y(Math.max(x[1], x[4])); g.fillRect(X(i) - bw / 2, y0, bw, Math.max(1, Y(Math.min(x[1], x[4])) - y0)); });
      const l = v[v.length - 1][4]; g.fillStyle = c.blue; g.fillRect(W, Y(l) - 9, R, 18); g.fillStyle = c.bg; g.font = `600 11px ${c.mono}`; g.fillText(num(l, 2), W + 3, Y(l));
    }
    const calls = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } };
    function side() {
      const nm = nowMin(), last = st.bars[st.n - 1], m = st.meta[st.n - 1], end = st.n >= st.bars.length || nm >= 960, oi = st.meta.findIndex(x => !x.pre), op = oi >= 0 && st.n > oi ? st.bars[oi][1] : null;
      time.textContent = m.pre2 ? `Evening before, ${clock((m.m + 5) % 1440)}` : clock(nm); px.textContent = op ? `${signed(last[4] - op, 2)} pts from the open` : `${num(last[4], 2)}, before the open`;
      const { i: cIdx, short } = lastBar(st.meta), done = cIdx >= 0 && st.n > cIdx, C = calls()[st.day], close = done ? st.bars[cIdx][4] : null;
      const sig = [st.day, done, C && C.side, op != null, S && st.i >= 0 ? S.feats.filter(f => hmm(f.knownAt) <= nm).length : 0, st.ev.filter(e => e.t < last[0] + 300).length].join('|');
      if (sig === st.sig) return; st.sig = sig;
      const mk = way => { const a = calls(), now = st.bars[st.n - 1]; a[st.day] = { side: way, px: now[4], at: clock(nowMin()), t: now[0] }; try { localStorage.setItem(KEY, JSON.stringify(a)); } catch (e) { /* private mode */ } st.sig = ''; side(); };
      if (C && done) { const mvd = close - C.px, ok = C.side === 'up' ? mvd > 0 : mvd < 0; C.ok = ok; const all = calls(); all[st.day] = C; try { localStorage.setItem(KEY, JSON.stringify(all)); } catch (e) { /* */ } const sc = Object.values(all).filter(v => v.ok != null), rt = sc.filter(v => v.ok).length; fill(call, h('p', h('b', { 'data-tone': ok ? 'good' : 'bad' }, ok ? 'Right. ' : 'Wrong. '), `You said ${C.side} at ${C.at}; ${short ? `at ${short}, where this recording ends, it was` : 'it closed'} ${signed(mvd, 2)} points from there.`), h('p.dim', `Your calls so far: ${rt} right of ${sc.length}. `, kind('yours'), ' Kept on this phone only.')); }
      else if (C) fill(call, h('p', `Your call is in: ${C.side} from ${num(C.px, 2)} at ${C.at}. Play to ${short ? `${short}, where this recording ends,` : 'the close'} to score it.`));
      else if (!done && op != null) fill(call, h('p', short ? `Where is it at ${short}? This recording ends there.` : 'Where does it close from here?'), h('div.rp-two', h('button.ap-btn', { type: 'button', 'data-tone': 'good', onclick: () => mk('up') }, '▲ Higher'), h('button.ap-btn', { type: 'button', 'data-tone': 'bad', onclick: () => mk('down') }, '▼ Lower')));
      else fill(call, done ? h('p.dim', short ? `The recording ends at ${short}. Rewind to make a call.` : 'The session is over. Rewind before the close to make a call.') : h('p.dim', 'You can make a call once the market opens at 9:30.'));
      const evs = st.ev.filter(e => e.t < last[0] + 300); fill(feed, h('h2', 'What the bots logged so far'), evs.length ? h('ul', evs.slice(-8).reverse().map(e => h('li', h('time', e.hm), h('span', h('b', e.bot === 'ATLAS' ? 'The ATLAS bot' : e.bot === 'LIT' ? 'Zlarior' : e.bot || ''), ' ', unspoil(e))))) : h('p.dim', 'Nothing yet at this time.'));
      if (!S || st.i < 0) { fill(know, h('h2', 'Known at this moment'), h('p.dim', 'This day is not in the session table yet, so there are no facts to show beside the bars.')); return; }
      const F = facts(S, st.i, nm), rk = x => { const v = S.rows.slice(0, st.i).map(r => S.get(r, x.f.id)).filter(isNum); return v.length > 60 && !/0\/1|-1/.test(x.f.unit || '') ? v.filter(y => y < x.v).length / v.length : null; };
      const hot = F.known.map(x => ({ ...x, r: rk(x) })).filter(x => x.r != null).sort((a, b) => Math.abs(b.r - .5) - Math.abs(a.r - .5)).slice(0, 7), odds = (() => { const c = nm >= 630 ? ['ib_ret_atr', 'rest1030_atr', '10:30'] : nm >= 600 ? ['or30_ret_atr', 'rest1000_atr', '10:00'] : null; if (!c || !S.has(c[1])) return null; const v = S.get(st.i, c[0]); if (!isNum(v) || !v) return null; const r = S.rows.slice(0, st.i).filter(r => isNum(S.get(r, c[0])) && S.get(r, c[0]) > 0 === v > 0 && isNum(S.get(r, c[1]))), k = r.filter(x => S.get(x, c[1]) > 0 === v > 0).length; return { n: r.length, k, t: c[2], up: v > 0, any: (z => z.filter(x => S.get(x, c[1]) > 0 === v > 0).length / z.length)(S.rows.slice(0, st.i).filter(x => isNum(S.get(x, c[1])))), ci: wilson(k, r.length) }; })();
      fill(know, h('h2', 'Known at this moment', h('small', `${F.known.length} facts`)),
        h('ul.rp-facts', hot.map(x => h('li', h('span', x.f.label), h('b', num(x.v)), h('i', { style: { '--p': x.r * 100 + '%' }, title: '' }), h('small', x.r >= .5 ? `higher than ${pct(x.r)} of earlier days` : `lower than ${pct(1 - x.r)} of earlier days`)))),
        odds && h('p.ap-say', `By ${odds.t} it was ${odds.up ? 'up' : 'down'}. On ${odds.n} earlier days like that it kept going the same way to the close ${pct(odds.k / odds.n)} of the time (likely ${pct(odds.ci[0])} to ${pct(odds.ci[1])}); on any day the rest went ${odds.up ? 'up' : 'down'} ${pct(odds.any)}.`),
        Object.keys(F.locked).length ? h('div.rp-lock', Object.entries(F.locked).sort().map(([t, l]) => h('span', h('b', t.replace(/^0/, '')), ` ${l.length} more fact${l.length > 1 ? 's' : ''}`))) : null);
    }
    pause(); open(st.day);
  },
  unmount() { if (stopAll) stopAll(); stopAll = null; }
};
