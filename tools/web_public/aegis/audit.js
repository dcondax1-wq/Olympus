// The Audit (ES module): shows the eight lane files aegis/data/{summary,autopsy,litbase,regime,fleet,health,livegap,brainacc}.json through the generic renderer (research.js).
// ?fixture=1 reads <lane>.fixture.json instead (labelled FIXTURE). Missing file = a calm "not run yet" card. window.AUDIT is the test hook.
import * as R from './researchcore.js';
import { loadLane, renderLane, chip } from './research.js';
const $ = (id) => document.getElementById(id);
const q = new URLSearchParams(location.search), FIX = q.get('fixture') === '1';
const S = { envs: {}, key: null, ready: false };
const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); };
function h(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }

function show(id) {
  S.key = id;
  const l = R.LANES.find((x) => x.id === id) || R.LANES[0];
  renderLane($('lane'), S.envs[id], { name: l.name, file: 'tools/web_public/aegis/data/' + id + '.json', fixture: FIX });
  for (const b of document.querySelectorAll('#lanes button')) b.setAttribute('aria-pressed', b.dataset.lane === id ? 'true' : 'false');
}
function nav() {
  const box = $('lanes'); clear(box);
  for (const l of R.LANES) {
    const env = S.envs[l.id], b = h('button', 'ag-chip'); b.type = 'button'; b.dataset.lane = l.id;
    b.appendChild(h('span', '', l.name + ' '));
    b.appendChild(env ? chip(env.verdict || R.STATUS_WORDS[env.status], env.verdict ? R.verdictLevel(env.verdict) : 'info') : chip('not run yet', 'info'));
    b.addEventListener('click', () => show(l.id)); box.appendChild(b);
  }
}
async function boot() {
  $('demo').hidden = !FIX;
  const all = await Promise.all(R.LANES.map((l) => loadLane(l.id, FIX)));
  R.LANES.forEach((l, i) => { S.envs[l.id] = all[i]; });
  nav();
  const want = q.get('lane'), first = (R.LANES.find((l) => l.id === want) || R.LANES.find((l) => S.envs[l.id]) || R.LANES[0]).id;
  show(first);
  const n = R.LANES.filter((l) => S.envs[l.id]).length;
  $('status').textContent = FIX ? 'Fixture files (not real): ' + n + ' of ' + R.LANES.length + ' checks shown.' : n ? n + ' of ' + R.LANES.length + ' checks have a report.' : 'No check has produced a report yet.';
  S.ready = true;
  try { const O = window.OLYMPUS; if (O && O.ready) O.ready(); } catch (_) { /* the veil lifts by itself */ }
}
window.AUDIT = { ready: () => S.ready, show, lanes: () => R.LANES.map((l) => l.id), has: (id) => !!S.envs[id] };
boot();
