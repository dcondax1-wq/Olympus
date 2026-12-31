// Google's Gemini watches public videos from the owner's own browser: his own list (one Obsidian note each) and the LIT videos (exact rules) (owner 12-29: "find a way to watch the videos"; the menu for a
// cloud key does not show in the apps). His key: this device's localStorage only, sent only to generativelanguage.googleapis.com, never in a link
// or in the answers. Nothing else leaves the page; the answers go back by his own copy / paste. What Google writes is shown as text, never as HTML.
// A job runs on Google's side ("background"), its id is kept, so a locked phone or a closed page picks it up again (Google keeps it 1 day).
// On his computer the core does the same without a page (core/tools_video.py); both use list.json and write the same note (notes.js).
import { answer, day, ids, note, path, plain } from './notes.js?v=2';
const API = new URLSearchParams(location.search).get('mock') && /^(localhost|127\.0\.0\.1)$/.test(location.hostname) ? location.origin + '/mock' : 'https://generativelanguage.googleapis.com/v1beta';
const FAST = API.endsWith('/mock'), POLL = FAST ? 60 : 8000, REST = FAST ? 80 : 65000, DAY = 23 * 3600e3, STUCK = 40 * 60e3, SIDE = 2;
const MODELS = ['gemini-helium', 'gemini-3.8-flash'], KEY = 'lit.videos.key', STORE = 'lit.videos.v1', MSTORE = 'videos.mine.v1';
const $ = (id) => document.getElementById(id), nap = (ms) => new Promise((ok) => setTimeout(ok, ms));
const ls = { get(k) { try { return localStorage.getItem(k); } catch (_) { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch (_) { /* full or blocked: this visit still works */ } }, del(k) { try { localStorage.removeItem(k); } catch (_) { /* */ } } };
const json = (s) => { try { return JSON.parse(s); } catch (_) { return null; } };
const { ask: ASK, fields: FIELDS, videos: VIDEOS } = await (await fetch('videos.json?v=2')).json();
const BOOK = await (await fetch('list.json?v=1')).json(), YT = FAST ? API + '/yt' : 'https://www.youtube.com';
const S = Object.assign({ answers: {}, jobs: {} }, json(ls.get(STORE)) || {}), M = Object.assign({ list: [], answers: {}, jobs: {}, sent: {}, day: '', sec: 0 }, json(ls.get(MSTORE)) || {});
const drop = (set, id) => { delete set.S.jobs[id]; set.save(); };
// the two lists: what is asked, how an answer is kept
const LIT = { S, state: {}, models: MODELS, say: 'say', list: () => VIDEOS, save: () => ls.set(STORE, JSON.stringify(S)), body: () => ({ ask: ASK }), keep: (v, a, model) => { S.answers[v.id] = { model, a: Object.fromEntries(FIELDS.map((k) => [k, a[k] == null ? 'missing from the answer' : a[k]])) }; return true; } };
const MINE = { S: M, state: {}, models: BOOK.models.slice(0, 3), say: 'msay', list: () => M.list, save: () => ls.set(MSTORE, JSON.stringify(M)), body: () => ({ ask: BOOK.ask, extra: { generation_config: { thinking_level: 'low' }, response_format: { type: 'text', mime_type: 'application/json', schema: BOOK.schema } } }),
  keep: (v, raw, model) => { const a = answer(raw), now = new Date(); if (!a) return false; v.subject = v.subject || a.subject || 'Other'; v.title = v.title || 'Video ' + v.id; M.answers[v.id] = { model, a, day: `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}` }; if (M.day !== day(now)) { M.day = day(now); M.sec = 0; } M.sec += a.length; hand(v); return true; } };
const FULL = () => M.day === day(Date.now()) && M.sec >= BOOK.hours * 3600;
let memKey = '', running = false, stop = '', lock = null;
const jarvisKey = () => { const v = json(ls.get('jarvis.smart')), k = v && v.keys && v.keys.gemini; return typeof k === 'string' ? k.trim() : ''; };   // already pasted into JARVIS on this device
const key = () => memKey || (ls.get(KEY) || '').trim() || jarvisKey();
const count = (set = LIT) => set.list().filter((v) => set.S.answers[v.id]).length, left = (set) => set.list().length - count(set);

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
  marks(LIT, 'list'); const k = count(MINE), all = M.list.length;
  while ($('mlist').children.length < all) row('mlist', M.list[$('mlist').children.length]);
  marks(MINE, 'mlist'); $('mgo').hidden = !has || k === all; $('mgo').disabled = running; $('mgo').textContent = running ? 'Watching…' : `Watch ${all - k} video${all - k === 1 ? '' : 's'}`;
  $('mdone').hidden = !k; $('mcopy').textContent = `Copy ${k === 1 ? 'the note' : `the ${k} notes`}`; $('first').hidden = BOOK.videos.every((v) => M.list.some((x) => x.id === v.id)); $('first').textContent = `Add the first list (${BOOK.videos.length})`;
  const h = Math.max(0, BOOK.hours - (M.day === day(Date.now()) ? M.sec / 3600 : 0)); $('hours').hidden = !k; $('hours').textContent = `About ${h.toFixed(1)} of ${BOOK.hours} free hours left today on this device.`;
}
function row(ol, v) { const li = document.createElement('li'), a = document.createElement('span'), b = document.createElement('b'); a.textContent = v.title || v.id; li.append(a, b); $(ol).append(li); }
function marks(set, ol) { set.list().forEach((v, i) => { const li = $(ol).children[i], s = set.S.answers[v.id] ? (set.S.sent && set.S.sent[v.id] ? (set.S.sent[v.id] === 2 ? 'Waits for Obsidian' : 'In Obsidian') : 'Done') : set.state[v.id] || (set.S.jobs[v.id] ? 'Started' : 'Waiting'); li.className = set.S.answers[v.id] ? 'ok' : /^(No|Google)/.test(s) ? 'no' : ''; li.lastChild.textContent = s; if (v.title) li.firstChild.textContent = v.title; }); }
function say(t, bad, set = LIT) { $(set.say).textContent = t; $(set.say).className = bad ? 'bad' : ''; }
const mark = (set, id, t) => { set.state[id] = t; paint(); };

async function patient(fn) {   // a dropped line (locked phone, no signal) waits and tries again; Google's own answers pass through
  for (let i = 0; ; i++) try { return await fn(); } catch (e) { if (!(e instanceof TypeError) || i > 40) throw e; await nap(POLL); }
}
const dry = {};   // models whose day is used up; a new tap asks them again
async function one(set, v) {
  const J = set.S.jobs, { ask, extra } = set.body(); let why = 'No answer', limited = '';
  for (const model of set.models.filter((m) => dry[m] !== day(Date.now()))) {
    for (let tries = 0; tries < 3; tries++) try {
      let j = J[v.id];
      if (j && (Date.now() - j.t > DAY)) { delete J[v.id]; j = null; }
      if (!j) {
        mark(set, v.id, 'Starting');
        const body = { model, input: [{ type: 'video', uri: 'https://www.youtube.com/watch?v=' + v.id, processing: 'auto' }, { type: 'text', text: ask }], background: true };
        const x = await patient(() => call('/interactions', { ...body, ...extra }).catch((e) => { if (extra && e.status === 400 && /response_format|schema|generation_config|thinking/i.test(e.message)) return call('/interactions', body); throw e; }));
        if (!x.id) throw new Error('Google gave no job number');
        j = J[v.id] = { id: x.id, t: Date.now(), model }; set.save();
      }
      mark(set, v.id, 'Watching');
      let x = await patient(() => call('/interactions/' + encodeURIComponent(j.id)));
      while (x.status === 'in_progress') { if (stop) return; if (Date.now() - j.t > STUCK) break; await nap(POLL); x = await patient(() => call('/interactions/' + encodeURIComponent(j.id))); }
      drop(set, v.id);
      const m = /\{[\s\S]*\}/.exec(wrote(x)), a = m && json(m[0]);
      if (a && set.keep(v, a, j.model)) { set.save(); mark(set, v.id, 'Done'); return; }
      const w = wrong(x); if (x.status !== 'completed' && isLimit(0, w)) throw new Limit(w);
      why = x.status === 'completed' ? 'No rules in the answer' : 'Google could not watch it'; break;
    } catch (e) {
      if (e instanceof BadKey) throw e;
      if (e instanceof Limit) { limited = e.message; drop(set, v.id); if (/per ?day|daily/i.test(limited)) { dry[model] = day(Date.now()); break; } if (tries === 2) break; mark(set, v.id, 'Short wait'); await nap(REST); if (stop) return; continue; }
      if (e.status === 404 && J[v.id]) { drop(set, v.id); continue; }   // Google forgot the job: start it again
      drop(set, v.id); why = e instanceof TypeError ? 'No connection' : 'Google said no'; console.warn(v.id, model, e.message); break;
    }
  }
  if (limited || set.models.every((m) => dry[m] === day(Date.now()))) throw new Limit(limited || 'daily');
  mark(set, v.id, why);
}

async function run(set = LIT) {
  if (running || !key()) return;
  const all = () => set.list().length, end = set === LIT ? 'Copy the answers and paste them to Claude.' : 'The notes are below.', bye = "Google's free limit is used for today. Come back after 3 AM ET and tap " + (set === LIT ? 'Keep going.' : 'Watch.');
  running = true; stop = ''; for (const m of Object.keys(dry)) delete dry[m]; say('Checking the key…', false, set); paint();
  try {
    await call('/models?pageSize=1');
    say('Working. Leave this page open; if your phone locks, just come back to it.', false, set);
    try { lock = await navigator.wakeLock.request('screen'); } catch (_) { /* not offered here */ }
    const had = new Set(), next = () => { const L = set.list().filter((v) => !set.S.answers[v.id] && !had.has(v.id)), v = L.find((x) => set.S.jobs[x.id]) || L[0]; if (v) had.add(v.id); return v; };   // what Google already started first; links added meanwhile come along
    await Promise.all(Array.from({ length: SIDE }, async () => { let v; while (!stop && (v = next())) { try { if (set === MINE && FULL() && !set.S.jobs[v.id]) throw new Limit('daily'); await one(set, v); } catch (e) { stop = stop || (e instanceof Limit ? 'limit' : e instanceof BadKey ? 'key' : 'other'); mark(set, v.id, 'Waiting'); } } }));
    const n = count(set), rest = all() - n;
    if (stop === 'key') say('Google refused the key. Remove it and paste it again.', true, set);
    else if (stop === 'limit') say(`${n} of ${all()} done. ${bye}`, false, set);
    else if (!rest) say(`All ${n} are done. ${end}`, false, set);
    else say(`${n} of ${all()} done. ${rest} did not work. Tap ${set === LIT ? 'Keep going' : 'Watch'} to try those again.`, false, set);
  } catch (e) {
    say(e instanceof BadKey ? 'Google says that key is not right. Remove it and paste it again.' : e instanceof Limit ? bye : 'No connection to Google. Check your internet and tap again.', true, set);
  }
  running = false; try { if (lock) lock.release(); } catch (_) { /* */ } lock = null; paint();
}

// ---- his own videos
async function add(L) {   // [{id, title, channel, subject}]; title and channel come from YouTube's own oEmbed
  const fresh = L.filter((v) => !M.list.some((x) => x.id === v.id)), gone = [];
  await Promise.all(fresh.filter((v) => !v.title).map(async (v) => { try { const r = await fetch(`${YT}/oembed?format=json&url=${encodeURIComponent('https://www.youtube.com/watch?v=' + v.id)}`); if ([400, 403, 404].includes(r.status)) { gone.push(v.id); return; } if (r.ok) { const j = await r.json(); v.title = String(j.title || ''); v.channel = String(j.author_name || ''); } } catch (_) { /* Google will say */ } }));
  const ok = fresh.filter((v) => !gone.includes(v.id) && !M.list.some((x) => x.id === v.id)); M.list.push(...ok); MINE.save(); paint();
  say([`${ok.length} added.`, L.length - fresh.length ? `${L.length - fresh.length} already here.` : '', gone.length ? `${gone.length} not public or not there.` : '', key() ? '' : 'Paste your Google key above to start.'].filter(Boolean).join(' '), false, MINE); return ok.length;
}
const whole = (v) => { const r = M.answers[v.id]; return { ...v, a: r.a, model: r.model, day: r.day }; };
// The seam to his vault: renaissance/os/journal.js (OlyJournal.note adds its own front lines, so ours go along as a hidden comment: the computer reads them to not watch a video twice), or any script that sets
// window.OLY_NOTES = { put(path, text) -> Promise<true> }. Until one is there the notes wait here with a copy button.
async function put(v) {
  const p = path(v), t = note(v), J = window.OlyJournal;
  if (window.OLY_NOTES) return (await window.OLY_NOTES.put(p, t)) === true ? 1 : 0;
  if (!J || !J.note) return 0;
  const r = await J.note(p, t.replace(/^---\n([\s\S]*?)\n---\n/, '%%\n$1\n%%\n'), { tags: ['video', ...v.a.tags], source: `https://www.youtube.com/watch?v=${v.id}` });
  return r && r.ok ? (r.waiting ? 2 : 1) : 0;                            // 2 = that script keeps it on this device until the vault can be reached
}
async function hand(v) { try { const n = M.sent[v.id] ? 0 : await put(whole(v)); if (n) { M.sent[v.id] = n; MINE.save(); paint(); } } catch (_) { /* it waits */ } }
const handAll = async () => { for (const v of M.list) if (M.answers[v.id] && !M.sent[v.id]) await hand(v); };
const notes = () => M.list.filter((v) => M.answers[v.id]).map(whole).map((v) => `<!-- ${path(v)} -->\n${note(v)}`).join('\n');
const one1 = () => { const L = M.list.filter((v) => M.answers[v.id]); return L.length === 1 ? note(whole(L[0])) : notes(); };

const line = (x) => (typeof x === 'string' ? x : JSON.stringify(x));
function answers() {
  const D = VIDEOS.filter((v) => S.answers[v.id]);
  return `LIT videos watched by Google: ${D.length} of ${VIDEOS.length}\n` + D.map((v) => { const r = S.answers[v.id]; return `\n### ${v.title} | ${v.id} | ${r.model}\n` + FIELDS.map((k) => `${k}: ${line(r.a[k])}`).join('\n'); }).join('\n') + '\n';
}
async function copy(t, set, where, box) {
  try { await navigator.clipboard.writeText(t); say(`Copied. Paste it ${where}.`, false, set); } catch (_) { const o = $(box); o.value = t; o.hidden = false; o.focus(); o.select(); say('Press and hold in the box, then Select All and Copy.', false, set); }
}
async function file(t, called, type) {
  const f = new File([t], called, { type });
  try { if (navigator.canShare && navigator.canShare({ files: [f] }) && matchMedia('(pointer:coarse)').matches) { await navigator.share({ files: [f] }); return; } } catch (e) { if (e.name === 'AbortError') return; }
  const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = f.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 30e3);
}

for (const v of VIDEOS) row('list', v);
$('keyform').addEventListener('submit', (e) => { e.preventDefault(); const k = $('key').value.replace(/\s+/g, ''); if (!k) { say('Paste the key first.', true); return; } memKey = k; ls.set(KEY, k); $('key').value = ''; paint(); run(left(MINE) ? MINE : LIT); });
$('forget').addEventListener('click', () => { memKey = ''; ls.del(KEY); stop = stop || 'other'; say('Key removed from this device.'); paint(); });
$('go').addEventListener('click', () => run(LIT)); $('copy').addEventListener('click', () => copy(answers(), LIT, 'in your chat with Claude', 'out')); $('file').addEventListener('click', () => file(answers(), 'LIT video answers.txt', 'text/plain'));
$('mgo').addEventListener('click', () => run(MINE)); $('mcopy').addEventListener('click', () => copy(one1(), MINE, 'into Obsidian', 'mout')); $('mfile').addEventListener('click', () => file(one1(), 'Video notes.md', 'text/markdown'));
$('first').addEventListener('click', () => add(BOOK.videos.map((v) => ({ ...v }))));
$('addform').addEventListener('submit', async (e) => { e.preventDefault(); const L = ids($('links').value), s = plain($('about').value, 40); if (!L.length) { say('I see no YouTube video link in there.', true, MINE); return; } if (await add(L.map((id) => ({ id, title: '', channel: '', subject: s })))) { $('links').value = ''; if (key() && !running) run(MINE); } });
addEventListener('oly-notes', handAll); addEventListener('load', () => setTimeout(() => { if (!window.OLYMPUS_KEY) handAll(); }, 1500));   // the vault door came up later
document.addEventListener('visibilitychange', async () => { if (document.visibilityState === 'visible' && running) try { lock = await navigator.wakeLock.request('screen'); } catch (_) { /* */ } });
paint();
if (window.OLYMPUS_KEY) $('core').hidden = false; else handAll();
if (key() && (Object.keys(S.jobs).length || Object.keys(M.jobs).length)) run(Object.keys(M.jobs).length ? MINE : LIT);   // Google already has work for us: pick it up
