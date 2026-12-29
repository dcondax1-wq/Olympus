// Google's Gemini watches the public LIT videos from the owner's own browser (owner 12-29: "find a way to watch the videos"; the menu for a
// cloud key does not show in the apps). His key: this device's localStorage only, sent only to generativelanguage.googleapis.com, never in a link
// or in the answers. Nothing else leaves the page; the answers go back by his own copy / paste. What Google writes is shown as text, never as HTML.
// A job runs on Google's side ("background"), its id is kept, so a locked phone or a closed page picks it up again (Google keeps it 1 day).
const API = new URLSearchParams(location.search).get('mock') && /^(localhost|127\.0\.0\.1)$/.test(location.hostname) ? location.origin + '/mock' : 'https://generativelanguage.googleapis.com/v1beta';
const FAST = API.endsWith('/mock'), POLL = FAST ? 60 : 8000, REST = FAST ? 80 : 65000, DAY = 23 * 3600e3, STUCK = 40 * 60e3, SIDE = 2;
const MODELS = ['gemini-helium', 'gemini-3.8-flash'], KEY = 'lit.videos.key', STORE = 'lit.videos.v1';
const $ = (id) => document.getElementById(id), nap = (ms) => new Promise((ok) => setTimeout(ok, ms));
const ls = { get(k) { try { return localStorage.getItem(k); } catch (_) { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch (_) { /* full or blocked: this visit still works */ } }, del(k) { try { localStorage.removeItem(k); } catch (_) { /* */ } } };
const json = (s) => { try { return JSON.parse(s); } catch (_) { return null; } };
const { ask: ASK, fields: FIELDS, videos: VIDEOS } = await (await fetch('videos.json?v=2')).json();
const S = Object.assign({ answers: {}, jobs: {} }, json(ls.get(STORE)) || {}), state = {};
const save = () => ls.set(STORE, JSON.stringify(S));
let memKey = '', running = false, stop = '', lock = null;
const jarvisKey = () => { const v = json(ls.get('jarvis.smart')), k = v && v.keys && v.keys.gemini; return typeof k === 'string' ? k.trim() : ''; };   // already pasted into JARVIS on this device
const key = () => memKey || (ls.get(KEY) || '').trim() || jarvisKey();
const count = () => VIDEOS.filter((v) => S.answers[v.id]).length;

class Limit extends Error {}
class BadKey extends Error {}
const isLimit = (code, msg) => code === 429 || /RESOURCE_EXHAUSTED|quota|rate limit/i.test(msg);
async function call(path, body) {
  const r = await fetch(API + path, { method: body ? 'POST' : 'GET', cache: 'no-store', headers: { 'x-goog-api-key': key(), ...(body ? { 'content-type': 'application/json' } : {}) }, body: body ? JSON.stringify(body) : undefined });
  const j = await r.json().catch(() => ({}));
  if (r.ok) return j;
  const msg = String((j.error && j.error.message) || 'Google answered ' + r.status);
  if (isLimit(r.status, msg)) throw new Limit(msg);
  if (r.status === 401 || r.status === 403 || /api key/i.test(msg)) throw new BadKey(msg);
  throw Object.assign(new Error(msg), { status: r.status });
}
const wrote = (x) => (x.steps || []).filter((s) => s.type === 'model_output').flatMap((s) => s.content || []).map((c) => c.text || '').join('') || x.output_text || '';
const wrong = (x) => JSON.stringify(x.errors || x.error || x.status || '').slice(0, 300);

function paint() {
  const n = count(), has = !!key();
  $('keyform').hidden = has; $('keyok').hidden = !has; $('forget').hidden = has && !memKey && !ls.get(KEY);
  $('go').disabled = running; $('go').hidden = !has || n === VIDEOS.length; $('go').textContent = running ? 'Watching…' : n || Object.keys(S.jobs).length ? 'Keep going' : 'Watch the videos';
  $('done').hidden = !n; $('copy').textContent = n === VIDEOS.length ? 'Copy the answers' : `Copy the ${n} finished so far`;
  $('fill').style.transform = `scaleX(${n / VIDEOS.length})`; $('bar').setAttribute('aria-valuenow', n); $('total').textContent = VIDEOS.length;
  VIDEOS.forEach((v, i) => { const li = $('list').children[i], s = S.answers[v.id] ? 'Done' : state[v.id] || (S.jobs[v.id] ? 'Started' : 'Waiting'); li.className = s === 'Done' ? 'ok' : /^(No|Google)/.test(s) ? 'no' : ''; li.lastChild.textContent = s; });
}
function say(t, bad) { $('say').textContent = t; $('say').className = bad ? 'bad' : ''; }
const mark = (id, t) => { state[id] = t; paint(); };

async function patient(fn) {   // a dropped line (locked phone, no signal) waits and tries again; Google's own answers pass through
  for (let i = 0; ; i++) try { return await fn(); } catch (e) { if (!(e instanceof TypeError) || i > 40) throw e; await nap(POLL); }
}
async function one(v) {
  let why = 'No answer', limited = '';
  for (const model of MODELS) {
    for (let tries = 0; tries < 3; tries++) try {
      let j = S.jobs[v.id];
      if (j && (Date.now() - j.t > DAY)) { delete S.jobs[v.id]; j = null; }
      if (!j) {
        mark(v.id, 'Starting');
        const x = await patient(() => call('/interactions', { model, input: [{ type: 'video', uri: 'https://www.youtube.com/watch?v=' + v.id, processing: 'auto' }, { type: 'text', text: ASK }], background: true }));
        if (!x.id) throw new Error('Google gave no job number');
        j = S.jobs[v.id] = { id: x.id, t: Date.now(), model }; save();
      }
      mark(v.id, 'Watching');
      let x = await patient(() => call('/interactions/' + encodeURIComponent(j.id)));
      while (x.status === 'in_progress') { if (stop) return; if (Date.now() - j.t > STUCK) break; await nap(POLL); x = await patient(() => call('/interactions/' + encodeURIComponent(j.id))); }
      delete S.jobs[v.id]; save();
      const m = /\{[\s\S]*\}/.exec(wrote(x)), a = m && json(m[0]);
      if (a) { S.answers[v.id] = { model: j.model, a: Object.fromEntries(FIELDS.map((k) => [k, a[k] == null ? 'missing from the answer' : a[k]])) }; save(); mark(v.id, 'Done'); return; }
      const w = wrong(x); if (x.status !== 'completed' && isLimit(0, w)) throw new Limit(w);
      why = x.status === 'completed' ? 'No rules in the answer' : 'Google could not watch it'; break;
    } catch (e) {
      if (e instanceof BadKey) throw e;
      if (e instanceof Limit) { limited = e.message; delete S.jobs[v.id]; save(); if (/per ?day|daily/i.test(limited) || tries === 2) break; mark(v.id, 'Short wait'); await nap(REST); if (stop) return; continue; }
      if (e.status === 404 && S.jobs[v.id]) { delete S.jobs[v.id]; save(); continue; }   // Google forgot the job: start it again
      delete S.jobs[v.id]; save(); why = e instanceof TypeError ? 'No connection' : 'Google said no'; console.warn(v.id, model, e.message); break;
    }
  }
  if (limited) throw new Limit(limited);
  mark(v.id, why);
}

async function run() {
  if (running || !key()) return;
  running = true; stop = ''; say('Checking the key…'); paint();
  try {
    await call('/models?pageSize=1');
    say('Working. Leave this page open; if your phone locks, just come back to it.');
    try { lock = await navigator.wakeLock.request('screen'); } catch (_) { /* not offered here */ }
    const todo = VIDEOS.filter((v) => !S.answers[v.id]).sort((a, b) => !!S.jobs[b.id] - !!S.jobs[a.id]);   // what Google already started first
    await Promise.all(Array.from({ length: SIDE }, async () => { while (todo.length && !stop) { const v = todo.shift(); try { await one(v); } catch (e) { stop = stop || (e instanceof Limit ? 'limit' : e instanceof BadKey ? 'key' : 'other'); mark(v.id, 'Waiting'); } } }));
    const n = count(), left = VIDEOS.length - n;
    if (stop === 'key') say('Google refused the key. Remove it and paste it again.', true);
    else if (stop === 'limit') say(`${n} of ${VIDEOS.length} done. Google's free limit is used for today. Come back after 3 AM ET and tap Keep going.`);
    else if (!left) say(`All ${n} are done. Copy the answers and paste them to Claude.`);
    else say(`${n} of ${VIDEOS.length} done. ${left} did not work. Tap Keep going to try those again.`);
  } catch (e) {
    say(e instanceof BadKey ? 'Google says that key is not right. Remove it and paste it again.' : e instanceof Limit ? 'Google\'s free limit is used for now. Come back after 3 AM ET and tap Keep going.' : 'No connection to Google. Check your internet and tap again.', true);
  }
  running = false; try { if (lock) lock.release(); } catch (_) { /* */ } lock = null; paint();
}

const line = (x) => (typeof x === 'string' ? x : JSON.stringify(x));
function answers() {
  const D = VIDEOS.filter((v) => S.answers[v.id]);
  return `LIT videos watched by Google: ${D.length} of ${VIDEOS.length}\n` + D.map((v) => { const r = S.answers[v.id]; return `\n### ${v.title} | ${v.id} | ${r.model}\n` + FIELDS.map((k) => `${k}: ${line(r.a[k])}`).join('\n'); }).join('\n') + '\n';
}
async function copy() {
  const t = answers();
  try { await navigator.clipboard.writeText(t); say('Copied. Paste it in your chat with Claude.'); } catch (_) { const o = $('out'); o.value = t; o.hidden = false; o.focus(); o.select(); say('Press and hold in the box, then Select All and Copy.'); }
}
async function file() {
  const f = new File([answers()], 'LIT video answers.txt', { type: 'text/plain' });
  try { if (navigator.canShare && navigator.canShare({ files: [f] }) && matchMedia('(pointer:coarse)').matches) { await navigator.share({ files: [f] }); return; } } catch (e) { if (e.name === 'AbortError') return; }
  const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = f.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 30e3);
}

for (const v of VIDEOS) { const li = document.createElement('li'), a = document.createElement('span'), b = document.createElement('b'); a.textContent = v.title; li.append(a, b); $('list').append(li); }
$('keyform').addEventListener('submit', (e) => { e.preventDefault(); const k = $('key').value.replace(/\s+/g, ''); if (!k) { say('Paste the key first.', true); return; } memKey = k; ls.set(KEY, k); $('key').value = ''; paint(); run(); });
$('forget').addEventListener('click', () => { memKey = ''; ls.del(KEY); stop = stop || 'other'; say('Key removed from this device.'); paint(); });
$('go').addEventListener('click', run); $('copy').addEventListener('click', copy); $('file').addEventListener('click', file);
document.addEventListener('visibilitychange', async () => { if (document.visibilityState === 'visible' && running) try { lock = await navigator.wakeLock.request('screen'); } catch (_) { /* */ } });
paint();
if (key() && Object.keys(S.jobs).length) run();   // Google already has work for us: pick it up
