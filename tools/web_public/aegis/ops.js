// Ops & Data (ES module): ARGUS = the PC's live state from the PC status feed (../pc_feed.js, window.PC_FEED), as separate signals (opscore.js);
// CHRONOS = data/coverage.json and ATHENA = data/market_state.json through the generic renderer. ?fixture=1 reads the .fixture.json twins and a
// demo PC post (labelled). window.OPS is the test hook (setLive(post) lays in a post without the network).
import * as C from './opscore.js';
import * as R from './researchcore.js';
import { loadLane, renderLane, chip } from './research.js';
const $ = (id) => document.getElementById(id);
const q = new URLSearchParams(location.search), FIX = q.get('fixture') === '1';
const S = { ready: false, lite: null, source: '' };
const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); };
function h(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
function list(ul, rows) {
  clear(ul);
  if (!rows.length) { ul.appendChild(h('li', 'info', 'Nothing to show.')); return; }
  for (const r of rows) { const li = h('li', r.level); li.dataset.sig = r.id; li.appendChild(h('b', '', r.label)); li.appendChild(h('span', 'v', r.value)); if (r.note) li.appendChild(h('small', '', r.note)); ul.appendChild(li); }
}
const DEMO_LITE = { v: 1, kind: 'le-live', lite: true, t: 1790000000, pc: { running: true, position: null }, pc_verdict: { code: 'OK' },
  reporter: { t: 1790000060, server: true, nt: true, market_open: true, problems: [] }, ar: { lit: [1, 1], atlas: [1, 0] },
  argus: { state: 'DEGRADED', incidents: [{ t: 1789990000, text: 'Demo incident (fixture, not real): 5-minute bars late', cls: 'data' }] } };

export function paint(lite, nowS, label) {
  S.lite = lite || null;
  const a = C.argusSignals(lite, nowS);
  list($('argusRows'), a.rows); list($('argusArm'), a.arm);
  if (a.none) list($('argusRows'), [{ id: 'none', label: 'PC status', value: 'no post reachable', level: 'warn', note: 'The status feed did not answer (offline, or the phone is blocking it). Nothing is guessed; try again later.' }]);
  const box = $('argusBox'); box.hidden = !a.argus;
  if (a.argus) {
    clear($('argusState')); $('argusState').appendChild(chip(a.argus.state, a.argus.level)); $('argusState').appendChild(h('span', 'rs-note', a.argus.known ? ' watchdog state' : ' (unknown state word)'));
    list($('argusInc'), a.argus.incidents.map((x, i) => ({ id: 'inc' + i, label: x.cls ? x.cls : 'incident', value: x.t ? C.span(Math.max(0, (nowS || Date.now() / 1000) - x.t)) + ' ago' : '', level: 'warn', note: x.text })));
  } else { clear($('argusInc')); }
  $('argusSrc').textContent = label || (a.none ? 'No PC post reachable.' : 'Source: the PC status post' + (a.age != null ? ', looked ' + C.span(a.age) + ' ago.' : '.'));
  const f = $('argusFlag'), bad = a.rows.filter((r) => r.level === 'bad');
  f.hidden = !bad.length; f.textContent = bad.length ? 'Needs attention: ' + bad.map((r) => r.label).join(', ') : '';
}
async function getFeed() {
  const F = window.PC_FEED; if (!F || !F.fetchLatest) return null;
  try { return await Promise.race([F.fetchLatest({ feedUrl: new URL('../status_feed.json', location.href).href }), new Promise((r) => setTimeout(() => r(null), 5000))]); } catch (_) { return null; }
}
async function boot() {
  $('demo').hidden = !FIX;
  const [cov, mk, lite] = await Promise.all([loadLane('coverage', FIX), loadLane('market_state', FIX), FIX ? Promise.resolve(DEMO_LITE) : getFeed()]);
  paint(lite, FIX ? 1790000100 : null, FIX ? 'FIXTURE: a demo PC post, not the real PC.' : null);
  renderLane($('coverage'), cov, { name: 'CHRONOS coverage', file: 'tools/web_public/aegis/data/coverage.json', fixture: FIX });
  renderLane($('market'), mk, { name: 'ATHENA market state', file: 'tools/web_public/aegis/data/market_state.json', fixture: FIX });
  $('status').textContent = FIX ? 'Fixture view (not real).' : lite ? 'PC post read.' : 'The PC feed did not answer.';
  S.ready = true;
  try { const O = window.OLYMPUS; if (O && O.ready) O.ready(); } catch (_) { /* the veil lifts by itself */ }
}
window.OPS = { ready: () => S.ready, setLive: (p, now) => paint(p, now), state: () => S.lite };
boot();
