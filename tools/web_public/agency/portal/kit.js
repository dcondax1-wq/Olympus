// Small shared pieces for the client pages: safe text, light/dark, the agency's own name and contact, the site drawing, the bar chart.
import { parseHours, clock, DAYS, phoneDigits, emailOk } from '../intake/intakecore.js?v=1';
import { niceMonth } from './clientcore.js?v=1';

export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];
export const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export const getJSON = (u) => fetch(u, { cache: 'no-cache' }).then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); });

const SUN = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.8v2.1M12 19.1v2.1M2.8 12h2.1M19.1 12h2.1M5.5 5.5 7 7M17 17l1.5 1.5M5.5 18.5 7 17M17 7l1.5-1.5"/></svg>';
const MOON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19.6 14.6A8 8 0 0 1 9.4 4.4a8 8 0 1 0 10.2 10.2Z"/></svg>';
export function themeButton(b) {
  const d = document.documentElement, cur = () => d.getAttribute('data-theme') || 'light';
  const draw = () => { const t = cur(), to = t === 'light' ? 'dark' : 'light'; b.innerHTML = t === 'light' ? MOON : SUN; b.setAttribute('aria-label', `Switch to ${to} mode`);
    const m = $('meta[name="theme-color"]'); if (m) m.content = t === 'light' ? '#f4f6fa' : '#0a0e17'; };
  b.onclick = () => { const t = cur() === 'light' ? 'dark' : 'light'; d.setAttribute('data-theme', t); try { localStorage.setItem('ren.theme', t); } catch { /* private mode */ } draw(); };
  draw();
}

/** the agency's own name / phone / email from showcase/brand.json; the placeholders in it never reach a client */
export async function brand() {
  let j = {}; try { j = await getJSON('../showcase/brand.json'); } catch { /* no signal */ }
  const name = String(j.name || '').trim(), ph = phoneDigits(j.phone), em = String(j.email || '').trim();
  return { name: /^your (studio|agency|name)$/i.test(name) ? '' : name, phone: ph && !/^\d{3}55501\d\d$/.test(ph) ? ph : '', email: emailOk(em) && !/@example\.(com|org|net)$/i.test(em) ? em : '' };
}
let tt = 0;
export function toast(t) {
  let e = $('#toast'); if (!e) { e = document.createElement('div'); e.id = 'toast'; e.setAttribute('role', 'status'); document.body.append(e); }
  e.textContent = t; requestAnimationFrame(() => e.classList.add('on')); clearTimeout(tt); tt = setTimeout(() => e.classList.remove('on'), 2600);
}
export async function copy(text, said = 'Copied') {
  try { await navigator.clipboard.writeText(text); toast(said); return true; } catch {
    const a = document.createElement('textarea'); a.value = text; a.style.cssText = 'position:fixed;opacity:0'; document.body.append(a); a.select();
    let ok = false; try { ok = document.execCommand('copy'); } catch { /* */ } a.remove(); toast(ok ? said : 'Could not copy on this browser'); return ok;
  }
}
export function download(name, text, type = 'application/json') {
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}

// ---- the site being built
const ART = {   // one line drawing per kind of work
  water: 'M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11ZM9 14a3 3 0 0 0 3 3', air: 'M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h8a3 3 0 1 1-3 3', bolt: 'M13 2 5 14h6l-1 8 8-12h-6Z', roof: 'M2 12 12 4l10 8M5 10v10h14V10M10 20v-6h4v6',
  leaf: 'M5 19C4 9 10 4 20 4c0 10-5 16-15 15ZM5 19 14 10', wheel: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6ZM12 3v6M12 15v6M3 12h6M15 12h6', cut: 'M6 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM8.5 7.5 20 18M8.5 16.5 20 6',
  tooth: 'M7 3c2 0 3 1 5 1s3-1 5-1c3 0 4 3 3 6-1 4-2 12-4 12s-1-7-4-7-2 7-4 7S5 13 4 9c-1-3 0-6 3-6Z', cup: 'M4 9h13v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5ZM17 10h2a2 2 0 0 1 0 6h-2M8 3v3M12 3v3', bar: 'M3 9v6M6 6v12M18 6v12M21 9v6M6 12h12', page: 'M6 3h8l4 4v14H6ZM14 3v4h4M9 12h6M9 16h6', spark: 'M12 3v5M12 16v5M3 12h5M16 12h5M12 8a4 4 0 0 0 4 4 4 4 0 0 0-4 4 4 4 0 0 0-4-4 4 4 0 0 0 4-4Z',
  paw: 'M12 12c3 0 5 3 5 5s-2 3-5 2c-3 1-5 0-5-2s2-5 5-5ZM6 10a1.6 2 0 1 0 0-.1M10 6a1.6 2 0 1 0 0-.1M15 6a1.6 2 0 1 0 0-.1M19 10a1.6 2 0 1 0 0-.1', shop: 'M4 10v10h16V10M3 10l2-6h14l2 6ZM10 20v-6h4v6',
};
const TRADE_ART = { plumber: 'water', hvac: 'air', electrician: 'bolt', roofer: 'roof', contractor: 'roof', landscaping: 'leaf', cleaning: 'spark', 'auto repair': 'wheel', detailer: 'wheel', barber: 'cut', salon: 'cut', 'med spa': 'leaf', dentist: 'tooth', restaurant: 'cup', cafe: 'cup', bakery: 'cup', gym: 'bar', 'law office': 'page', 'pet groomer': 'paw' };
export function hoursWords(h, now = new Date()) {
  const r = parseHours(h); if (!r) return ''; const i = (now.getDay() + 6) % 7, d = r[i];
  if (d.always) return 'Open 24 hours'; if (d.closed) return `${DAYS[i][1]}: closed`; return d.open ? `${DAYS[i][1]}: ${clock(d.open)} to ${clock(d.close)}` : '';
}
/** the client's own words as a phone page; build 0..5 (0 = only the plan) */
export function sitePhone(it, build, o = {}) {
  const on = (n) => (build >= n ? '' : ' off'), pic = o.photo && build >= 3, call = phoneDigits(it.phone);
  const sv = it.services.slice(0, 3).map((x) => `<div>${esc(x[0])}${x[1] ? `<small>${esc(x[1])}</small>` : ''}</div>`).join('') || '<div>Your services</div>';
  return `<div class="phone${build >= 5 ? ' live' : ''}${o.full ? ' full' : ''}" data-build="${build}" data-look="${esc(it.style || 'clean')}" role="img" aria-label="${esc(`Drawing of the website for ${it.name || 'your business'}, ${build >= 5 ? 'live' : build >= 3 ? 'nearly built' : build >= 2 ? 'first draft' : 'planned'}`)}">
<div class="url"><i></i><span>${esc(it.domain || (o.real ? 'your new address' : 'yourname.com'))}</span></div>
<div class="part hero${on(2)}${pic ? ' pic' : ''}" data-plan="Your name and photo"${pic ? ` style="background-image:url('${esc(o.photo)}')"` : ''}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ART[TRADE_ART[it.trade] || 'shop']}"/></svg>${o.logo && build >= 3 ? `<img src="${esc(o.logo)}" alt="">` : ''}<b>${esc(it.name || 'Your business')}</b></div>
${o.real && !it.tagline && build >= 3 ? '' : `<div class="part txt${on(3)}" data-plan="What you do, in one line"><span>${esc(it.tagline || 'One line about what you do')}</span></div>`}
<div class="part call${on(2)}" data-plan="Call button"><span>Call ${esc(call ? it.phone : 'now')}</span></div>
<div class="part svc${on(3)}" data-plan="Your services">${sv}</div>
<div class="part hrs${on(4)}" data-plan="Hours and map"><span>${esc(hoursWords(it.hours) || 'Opening hours')}${it.town ? `<br>${esc([it.town, it.state].filter(Boolean).join(', '))}` : ''}</span></div></div>`;
}

// ---- the bar chart: [{m:'2027-01', v:number|null}], the last month strong, the others lighter; tap a bar for its number
export function bars(el, series, name) {
  const W = 640, H = 220, B = 184, T = 28, n = series.length, slot = W / n, w = Math.min(48, slot * 0.6), got = series.filter((x) => x.v !== null);
  if (!got.length) { el.innerHTML = `<p class="soft">No ${esc(name.toLowerCase())} entered yet. The chart starts with the first real number.</p>`; return; }
  const top = Math.max(1, ...got.map((x) => x.v)); let pick = n - 1; while (pick > 0 && series[pick].v === null) pick--;
  const draw = () => {
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="group" aria-label="${esc(name)} by month"><line class="base" x1="0" x2="${W}" y1="${B + 0.5}" y2="${B + 0.5}"/>` + series.map((s, i) => {
      const x = slot * i + (slot - w) / 2, h = s.v === null ? 0 : Math.max(s.v ? 4 : 0, (s.v / top) * (B - T)), y = B - h, r = Math.min(4, h), cx = slot * i + slot / 2, sel = i === pick;
      const showM = n <= 7 || i === pick || (n - 1 - i) % 2 === 0;
      return `${h ? `<path class="b${sel ? '' : ' dim'}" d="M${x} ${B}V${y + r}Q${x} ${y} ${x + r} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + r}V${B}Z"/>` : ''}
${sel ? `<text class="v" x="${cx}" y="${y - 8}" text-anchor="middle" style="font-size:20px">${s.v === null ? 'not entered' : s.v.toLocaleString('en-US')}</text>` : s.v === null ? `<text x="${cx}" y="${B - 8}" text-anchor="middle" aria-hidden="true">-</text>` : ''}
${showM ? `<text class="${sel ? 'v' : ''}" x="${cx}" y="${B + 26}" text-anchor="middle" style="font-size:18px">${niceMonth(s.m, true)}</text>` : ''}
<rect class="hit" data-i="${i}" x="${slot * i}" y="0" width="${slot}" height="${H}" rx="8" tabindex="0" role="button" aria-label="${niceMonth(s.m)}: ${s.v === null ? 'not entered' : s.v.toLocaleString('en-US')}"/>`;
    }).join('') + '</svg>';
  };
  const go = (e) => { const i = e.target.getAttribute && e.target.getAttribute('data-i'); if (i === null || +i === pick) return; pick = +i; const f = document.activeElement && document.activeElement.classList.contains('hit'); draw(); if (f) el.querySelector(`[data-i="${pick}"]`).focus(); };
  el.onclick = go; el.onpointerover = (e) => { if (e.pointerType === 'mouse') go(e); }; el.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(e); } };
  draw();
}
