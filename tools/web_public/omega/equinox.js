// EQUINOX: sessions + world + calendar (Omega, helper VAULT, 2026-12-08). Session intelligence + the economic observatory; NOT the
// ATLAS trading bot. Read only.
//   The world clock: a 24-hour ring around the owner's painted globe, "now" fixed at the top; the session arcs move as real time passes
//   (redrawn every 30 s from the clock, nothing else). Session hours are the exchanges' own in their own time zones, turned into New York
//   time for each date, so every DST switch (US, UK; Japan has none) lands right.
//   Files: nq/econ_calendar.json (+ data/econ_calendar.json when published), nq/brief.json (VIX / VXN band, the bots' entry windows),
//   nq/december.json (roll day, early close / closed days).
import { boot, getJSON, fmt, fresh, esc, tsec } from './kit.js';
import { etTime, evidence, waiting, onTap, hud, until, etEpoch, clean, hiddenBot, todayET, WAIT } from './vlib.js';

const $ = (s) => document.querySelector(s);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const ET = 'America/New_York';

boot({ art: 'bg-atlas', nav: 'more', back: 'gateway.html', backLabel: 'More', motes: 'blue',
  glows: [[50, 36, 200, 'v'], [50, 12, 160, 'v', 2], [20, 30, 110, 'g', 3], [80, 30, 110, 'g', 1]] });

// ------------------------------------------------------------------ time zones
const dtfs = {};
function parts(t, tz) {
  const f = dtfs[tz] || (dtfs[tz] = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', weekday: 'short' }));
  const o = {}; for (const p of f.formatToParts(new Date(t * 1000))) o[p.type] = p.value;
  return { y: +o.year, mo: +o.month, d: +o.day, h: +o.hour % 24, mi: +o.minute, s: +o.second, wd: o.weekday, ymd: `${o.year}-${o.month}-${o.day}` };
}
/** wall time (YYYY-MM-DD, HH:MM) in tz -> epoch s (two passes of the offset: right on both sides of a DST switch) */
function zoned(ymd, hm, tz) {
  const [y, mo, d] = ymd.split('-').map(Number), [h, mi] = hm.split(':').map(Number), want = Date.UTC(y, mo - 1, d, h, mi) / 1000;
  let t = want;
  for (let i = 0; i < 3; i++) { const p = parts(t, tz), got = Date.UTC(p.y, p.mo - 1, p.d, p.h, p.mi) / 1000; t += want - got; }
  return t;
}
const addDays = (ymd, n) => { const t = new Date(ymd + 'T12:00:00Z'); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); };
const wdOf = (ymd) => new Date(ymd + 'T12:00:00Z').getUTCDay();          // 0 Sun .. 6 Sat
const hmET = (t) => { try { return new Date(t * 1000).toLocaleTimeString('en-US', { timeZone: ET, hour: 'numeric', minute: '2-digit' }); } catch (e) { return ''; } };
const hmIn = (t, tz) => { try { return new Date(t * 1000).toLocaleTimeString('en-GB', { timeZone: tz, hour: '2-digit', minute: '2-digit' }); } catch (e) { return ''; } };

// the exchanges' hours (definitions, not data): local open / close, local weekdays
const SES = [
  // lead 2026-12-08: the Tokyo exchange closes 15:30 since 2024-11-05; named Tokyo so it never reads against Titan's futures 'Asia' block (18:00-02:00 ET)
  { id: 'asia', name: 'Tokyo', where: 'Tokyo exchange hours', tz: 'Asia/Tokyo', open: '09:00', close: '15:30', days: [1, 2, 3, 4, 5], c: 'v' },
  { id: 'london', name: 'London', where: 'London', tz: 'Europe/London', open: '08:00', close: '16:30', days: [1, 2, 3, 4, 5], c: 'c' },
  { id: 'ny', name: 'New York', where: 'cash session (RTH)', tz: ET, open: '09:30', close: '16:00', days: [1, 2, 3, 4, 5], c: 'g' },
  { id: 'brk', name: 'CME break', where: 'Globex daily halt', tz: ET, open: '17:00', close: '18:00', days: [1, 2, 3, 4], c: 'r' },
];
function occ(s, now) {
  const base = parts(now, s.tz).ymd, out = [];
  for (let k = -2; k <= 3; k++) {
    const day = addDays(base, k);
    if (!s.days.includes(wdOf(day))) continue;
    out.push({ s, day, a: zoned(day, s.open, s.tz), b: zoned(day, s.close, s.tz) });
  }
  return out;
}
function statusOf(s, now) {
  const o = occ(s, now), cur = o.find((x) => x.a <= now && now < x.b), nx = o.find((x) => x.a > now);
  return { cur, nx, all: o };
}
/** CME Globex for NQ: Sun 18:00 ET to Fri 17:00 ET, a 17:00-18:00 halt Mon-Thu; a holiday from nq/december.json closes or shortens a day */
function globex(now, D) {
  const p = parts(now, ET), wd = wdOf(p.ymd), min = p.h * 60 + p.mi;
  const day = D ? arr(D.days).find((x) => x.day === p.ymd) : null;
  if (day && day.market === 'closed') return { open: false, why: 'CME closed today (holiday)', src: 'nq/december.json' };
  if (day && day.market === 'early' && day.halt && min >= +day.halt.slice(0, 2) * 60 + +day.halt.slice(3)) return { open: false, why: `early close at ${day.halt} ET today`, src: 'nq/december.json' };
  if (wd === 6 || (wd === 5 && min >= 17 * 60) || (wd === 0 && min < 18 * 60)) return { open: false, why: 'weekend: Globex reopens Sunday 6:00 PM ET' };
  if (wd >= 1 && wd <= 4 && min >= 17 * 60 && min < 18 * 60) return { open: false, why: 'the daily CME break (5:00 to 6:00 PM ET)' };
  return { open: true, why: 'Globex open' };
}

// ------------------------------------------------------------------ the dial (Immersive): 24 h around "now"
const R = { arc: 98, tick: 110, lab: 123 };
let DIAL_EV = [];         // calendar releases + the roll moment shown on the ring (filled once the files load)
const pt = (deg, r) => { const a = (deg - 90) * Math.PI / 180; return [Math.cos(a) * r, Math.sin(a) * r]; };
const ang = (t, now) => ((t - now) / 86400) * 360;
function arcPath(d1, d2, r) {
  const [x1, y1] = pt(d1, r), [x2, y2] = pt(d2, r);
  return `M${x1.toFixed(1)} ${y1.toFixed(1)}A${r} ${r} 0 ${d2 - d1 > 180 ? 1 : 0} 1 ${x2.toFixed(1)} ${y2.toFixed(1)}`;
}
function dialSVG(now) {
  let g = `<circle r="${R.tick + 4}" class="eq-ring"/><circle r="${R.arc}" class="eq-track"/>`;
  const t0 = Math.floor(now / 3600) * 3600;
  for (let i = -12; i <= 12; i++) {
    const t = t0 + i * 3600, d = ang(t, now);
    if (d < -180 || d > 180) continue;
    const h = parts(t, ET).h, major = h % 6 === 0, [x1, y1] = pt(d, R.tick - (major ? 6 : 3)), [x2, y2] = pt(d, R.tick + 2);
    g += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" class="eq-tk${major ? ' mj' : ''}"/>`;
    if (h % 3 === 0 && Math.abs(d) > 9) { const [lx, ly] = pt(d, R.lab); g += `<text x="${lx.toFixed(1)}" y="${(ly + 3.5).toFixed(1)}" class="eq-hl${major ? ' mj' : ''}">${h === 0 ? '12a' : h === 12 ? '12p' : h > 12 ? h - 12 + 'p' : h + 'a'}</text>`; }
  }
  for (const s of SES) for (const o of occ(s, now)) {
    let d1 = ang(o.a, now), d2 = ang(o.b, now);
    if (d2 < -180 || d1 > 180) continue;
    d1 = Math.max(-179.5, d1); d2 = Math.min(179.5, d2);
    if (d2 - d1 < 0.5) continue;
    g += `<path d="${arcPath(d1, d2, R.arc)}" class="eq-arc ${s.c}${o.a <= now && now < o.b ? ' on' : ''}"/>`;
  }
  // the published calendar's events (and the roll moment) inside the 24 h window: a diamond on the ring, red = high impact
  for (const e of DIAL_EV) {
    const d = ang(e.t, now);
    if (d < -178 || d > 178) continue;
    const [x, y] = pt(d, R.arc), k = e.impact === 'high' ? 'hi' : e.impact === 'roll' ? 'rl' : 'md';
    g += `<rect x="${(x - 4).toFixed(1)}" y="${(y - 4).toFixed(1)}" width="8" height="8" transform="rotate(45 ${x.toFixed(1)} ${y.toFixed(1)})" class="eq-ev ${k}"/>`;
  }
  const [nx, ny] = pt(0, R.arc - 14);
  g += `<line x1="0" y1="${(-R.arc - 12).toFixed(1)}" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}" class="eq-now-l"/><path d="M0 ${-R.tick - 6} l-6 -9 h12z" class="eq-now-t"/>`;
  return `<svg viewBox="-134 -134 268 268" width="268" height="268" aria-hidden="true">${g}</svg>`;
}
const dial = hud({ w: 860, h: 1859, spacer: $('.eq-band'), bottom: 1010, labels: [{ x: 434, y: 676, html: dialSVG(Date.now() / 1000), cls: 'eq-dial' }] });

// ------------------------------------------------------------------ now + sessions (both modes)
let D = null, B = null;
function tick() {
  const now = Date.now() / 1000, p = parts(now, ET), gx = globex(now, D);
  $('#clock').textContent = hmET(now);
  const cur = SES.filter((s) => s.id !== 'brk').map((s) => ({ s, st: statusOf(s, now) })).filter((x) => x.st.cur);
  $('#state').innerHTML = `<span class="o-badge ${gx.open ? 'mint' : 'red'}">${gx.open ? 'futures open' : 'futures closed'}</span> ` +
    esc(cur.length ? cur.map((x) => x.s.name).join(' + ') + ' session' : gx.open ? 'between the big sessions' : gx.why) +
    `<small>${esc(p.wd)} ${esc(etTime(p.ymd))} · ${esc(gx.why)}${gx.src ? ' · ' + esc(gx.src) : ''}</small>`;
  const next = SES.map((s) => ({ s, st: statusOf(s, now) })).map((x) => ({ s: x.s, t: x.st.cur ? x.st.cur.b : x.st.nx && x.st.nx.a, ev: x.st.cur ? 'closes' : 'opens' }))
    .filter((x) => x.t).sort((a, b) => a.t - b.t)[0];
  $('#next').textContent = next ? `Next: ${next.s.name} ${next.ev} in ${until(next.t)} (${hmET(next.t)} ET)` : '';
  $('#sessions').innerHTML = SES.map((s) => {
    const st = statusOf(s, now), o = st.cur || st.nx;
    if (!o) return '';
    return `<div class="o-row eq-srow" data-id="${s.id}"><i class="eq-dot ${s.c}"></i><div class="t"><div>${esc(s.name)}${s.tz === ET ? ` <span class="dim">· ${esc(s.where)}</span>` : ''}</div>
      <small>${esc(hmET(o.a))} – ${esc(hmET(o.b))} ET${s.tz !== ET ? ` · ${esc(s.where)} ${esc(s.open)}–${esc(s.close)}` : ''}</small></div>
      <b class="eq-st ${st.cur ? 'up' : ''}">${st.cur ? 'open · ' + esc(until(st.cur.b)) + ' left' : 'in ' + esc(until(o.a))}</b></div>`;
  }).join('') + botRows();
  dial.set(0, dialSVG(now));
  const bw = document.getElementById('botw'); if (bw) onTap(bw, botEvidence);
}
function botRows() {
  const bots = arr(B && B.bots).filter((x) => x && !hiddenBot(`${x.id} ${x.name}`) && arr(x.windows).length);
  if (!bots.length) return `<div class="o-row"><i class="eq-dot w"></i><div class="t"><div class="dim">Bot entry windows</div><small>${esc(WAIT)}: nq/brief.json</small></div></div>`;
  return `<div class="o-row eq-brow" id="botw"><i class="eq-dot w"></i><div class="t"><div>Bot entry windows <span class="dim">· nq/brief.json</span></div><small>${bots.map((x) => `<span class="eq-bw">${esc(clean(x.name))} ${esc(arr(x.windows).map((w) => `${w.from}–${w.to}`).join(', '))}</span>`).join('')}</small></div></div>`;
}
function botEvidence() {
  const bots = arr(B && B.bots).filter((x) => x && !hiddenBot(`${x.id} ${x.name}`));
  evidence('Bot entry windows', bots.map((x) => [clean(x.name), `${arr(x.windows).map((w) => `${w.from}–${w.to}`).join(', ')} ET · ${x.state || ''} · max ${x.max_trades ?? '?'} trade(s)`])
    .concat([['File', 'nq/brief.json'], ['Built', etTime(B && B.built_at)]]), 'Times in New York time. The bots follow their coded rules; this page only shows them.');
}
$('#sesNote').textContent = 'The exchanges\' own hours, turned into New York time for each date (DST-correct).' +
  (document.documentElement.getAttribute('data-mode') === 'terminal' ? '' : ' The ring round the globe is the next and last 12 hours, now at the top; a diamond is a calendar release (red high, gold medium) or the contract roll (blue).');

// ------------------------------------------------------------------ calendar
function calendar(K, K2) {
  const box = $('#cal');
  if (!K && !K2) { waiting(box, 'nq/econ_calendar.json did not load'); return; }
  const now = Date.now() / 1000, seen = new Set(), ev = [];
  for (const [src, F] of [['nq/econ_calendar.json', K], ['data/econ_calendar.json', K2]]) {
    for (const e of arr(F && F.events)) {
      const key = `${e.date} ${e.time} ${String(e.title || '').toLowerCase()}`;
      if (seen.has(key)) continue; seen.add(key);
      const t = etEpoch(e.date, e.time);
      if (t != null && t > now - 6 * 3600) ev.push({ ...e, t, file: src });
    }
  }
  ev.sort((a, b) => a.t - b.t);
  DIAL_EV = ev.filter((e) => e.impact === 'high' || e.impact === 'medium').map((e) => ({ t: e.t, impact: e.impact })).concat(DIAL_EV.filter((e) => e.impact === 'roll'));
  const builtT = K && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(String(K.built || '')) ? etEpoch(K.built.slice(0, 10), K.built.slice(11, 16)) : tsec(K && K.built);
  fresh($('#calAge'), builtT, 3 * 86400, 'built');
  if (!ev.length) { box.innerHTML = `<div class="o-empty">No upcoming event in the calendar file (it covers ${esc(K && K.from || '?')} to ${esc(K && K.to || '?')}).</div>`; }
  else {
    let last = '';
    box.innerHTML = ev.slice(0, 14).map((e, k) => {
      const head = e.date !== last ? `<div class="eq-day">${esc(new Date(e.date + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'long', month: 'short', day: 'numeric' }))}${e.date === todayET() ? ' · today' : ''}</div>` : '';
      last = e.date;
      const past = e.t <= now;
      return head + `<div class="o-row eq-crow${past ? ' past' : ''}" data-k="${k}"><div class="eq-ct o-num">${esc(e.time || '')}</div><div class="t"><div>${esc(clean(e.title))}</div><small>${esc(past ? 'done' : 'in ' + until(e.t))} · ${esc(String(e.src || e.file).slice(0, 60))}</small></div><span class="bz-imp eq-imp ${e.impact === 'high' ? 'hi' : e.impact === 'medium' ? 'md' : ''}">${esc(e.impact || '?')}</span></div>`;
    }).join('');
    box.querySelectorAll('.eq-crow').forEach((r) => onTap(r, () => {
      const e = ev[+r.dataset.k];
      evidence(clean(e.title), [['When', `${e.date} ${e.time} ET`], ['Countdown', e.t > Date.now() / 1000 ? until(e.t) : 'done'], ['Impact', e.impact], ['Kind', e.kind], ['Where from', clean(e.src)], ['File', e.file], ['File built', String((K && K.built) || '')]]);
    }));
  }
  $('#calNote').textContent = K ? `The calendar file covers ${K.from || '?'} to ${K.to || '?'}; built ${K.built || '?'}. Times are ET.${K2 ? '' : ''}` : '';
}

// ------------------------------------------------------------------ volatility
function vol(Bf) {
  const M = (Bf && Bf.market) || {}, box = $('#vol');
  if (!Bf || (!M.vix && !M.vxn)) { box.innerHTML = `<div class="o-stat"><span>VIX</span><b class="v-waitv">${WAIT}</b></div><div class="o-stat"><span>VXN</span><b class="v-waitv">${WAIT}</b></div>`; return; }
  const cell = (x, n) => x && num(x.value) != null
    ? `<div class="o-stat"><span>${n} · ${esc(x.date ? etTime(x.date) : '')}</span><b class="o-num">${esc(x.value.toFixed(2))}</b><i class="${/high/i.test(x.band || '') ? 'down' : /elev/i.test(x.band || '') ? 'gold' : ''}">${esc(x.band || '')}${num(x.day_move_pts) != null ? ' · day move ±' + esc(fmt.int(x.day_move_pts)) + ' pts' : ''}</i></div>`
    : `<div class="o-stat"><span>${n}</span><b class="v-waitv">${WAIT}</b></div>`;
  box.innerHTML = cell(M.vix, 'VIX') + cell(M.vxn, 'VXN');
  fresh($('#volAge'), Bf.built_at, 12 * 3600, 'brief');
  $('#volNote').textContent = `Bands and the expected NQ day move from nq/brief.json${num(M.atr_pts) != null ? ` · NQ ATR ${fmt.int(M.atr_pts)} pts` : ''}. ${arr(Bf.data && Bf.data.stale).map(clean).join(' ')}`;
}

// ------------------------------------------------------------------ roll + holiday hours
function roll(Df) {
  const box = $('#roll');
  if (!Df) { waiting(box, 'nq/december.json did not load'); return; }
  const S = Df.summary || {}, rd = S.roll_day, day = arr(Df.days).find((x) => x.day === rd), m = day && /contract roll:[^;]*/i.exec(String(day.bots || ''));
  const odd = arr(Df.days).filter((x) => x.market && x.market !== 'open');
  const rt = rd ? etEpoch(rd, '00:00') : null;
  if (rt) DIAL_EV = DIAL_EV.filter((e) => e.impact !== 'roll').concat([{ t: rt, impact: 'roll' }]);
  fresh($('#rollAge'), Df.made, 7 * 86400, 'plan');
  box.innerHTML = (rd ? `<div class="eq-roll"><div><span class="eq-k">Roll day</span><b>${esc(etTime(rd))}</b></div><div class="eq-rc">${rt && rt > Date.now() / 1000 ? 'in ' + esc(until(rt)) : 'done'}</div></div>` +
      (m ? `<p class="eq-rt">${esc(clean(m[0].replace(/^contract roll:\s*/i, '')))}</p>` : '') : `<div class="o-empty">No roll day in the plan file.</div>`) +
    (odd.length ? `<div class="eq-hol">${odd.map((x) => `<span><b>${esc(etTime(x.day))}</b> ${esc(x.market === 'closed' ? 'CME closed' : x.market === 'early' ? 'early close ' + (x.halt || '') + ' ET' : x.market)}</span>`).join('')}</div>` : '') +
    `<small class="v-src">nq/december.json · ${esc(Df.month || '')} plan · made ${esc(String(Df.made || '?'))}</small>`;
}

(async () => {
  tick();
  setInterval(tick, 30000);
  // data/ is never published (lead 2026-12-08: asking for it was a 404 on every open); only nq/econ_calendar.json is real on the site
  const [K, Bf, Df] = await Promise.all(['nq/econ_calendar.json', 'nq/brief.json', 'nq/december.json'].map((f) => getJSON(f))), K2 = null;
  B = Bf; D = Df;
  calendar(K, K2); vol(Bf); roll(Df);
  tick();
  dial.place();
})();
