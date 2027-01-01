// os/jobs.html: the jobs he handed over, read from this device's own copy (localStorage olympus.jobs, written by jarvis/extra/jobs.js). Everything is written as text, never as markup; a link is only a https page that came with an answer.
const $ = (id) => document.getElementById(id), el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }, svg = (d) => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'go'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', d); s.append(p); return s; };
const id = new URLSearchParams(location.search).get('j') || '', box = $('job'), when = (t) => (t ? new Date(t * 1000).toLocaleString('en-US', { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '');
const list = () => { try { const d = JSON.parse(localStorage.getItem('olympus.jobs')); return d && Array.isArray(d.jobs) ? d.jobs : []; } catch (e) { return []; } };
const web = (u) => { try { const x = new URL(u); return x.protocol === 'https:' && !x.username ? x.href : ''; } catch (e) { return ''; } };
const NEED = { mac: 'Needs your Mac', pc: 'Needs your PC' }, why = (j) => (j.why && /\bMac\b|\bPC\b/.test(j.why) ? j.why : [NEED[j.where], j.why].filter(Boolean).join('. '));
function text(t) {                                                                      // numbered lines stand as a list, the rest as paragraphs
  const out = []; let ol = null;
  for (const l of String(t || '').split('\n')) { const s = l.trim(), m = /^(\d{1,2})[.)]\s+(.+)$/.exec(s); if (!s) continue; if (m) { if (!ol) out.push(ol = el('ol')); const li = el('li'); li.append(el('b', '', m[1]), el('span', '', m[2])); ol.append(li); } else if (ol && /^[-*•]/.test(s) && ol.lastChild) ol.lastChild.lastChild.textContent += `\n${s.replace(/^[-*•]\s*/, '')}`; else { ol = null; out.push(el('p', '', s.replace(/^[-*•]\s*/, ''))); } }
  return out;
}
function one(j) {
  const r = j.result, L = []; $('name').textContent = document.title = j.title; $('back').href = 'jobs.html'; $('back').lastChild.textContent = 'All jobs';
  if (!r) { L.push(el('p', 'lead', j.state === 'failed' ? j.why || 'It did not work.' : j.state === 'cancelled' ? 'You stopped this one.' : j.every ? `${j.every[0].toUpperCase()}${j.every.slice(1)}.` : why(j) || 'It starts while JARVIS is open.')); if (j.next) L.push(el('p', 'meta', `Next: ${when(j.next)}`)); if (j.all) { const ol = el('ol'); for (const s of j.steps) { const li = el('li'); li.append(el('b', '', s.done ? '✓' : '·'), el('span', '', s.t)); ol.append(li); } L.push(el('h2', '', `${j.done} of ${j.all} parts`), ol); } const past = list().filter((x) => x.of === j.id && x.result); if (past.length) L.push(el('h2', '', 'Made so far'), ...past.map(item)); return L; }
  L.push(el('p', 'lead', r.say), el('p', 'meta', [when(r.at || j.ended), r.own ? 'From your own records' : r.web ? 'From web pages' : 'From what the AI knows, not checked on a web page'].filter(Boolean).join(' · ')));
  for (const p of r.parts || []) { const T = text(p.text); if ((r.parts.length > 1 || p.text !== r.say) && T.length) L.push(el('h2', '', p.h), ...T); }
  if (r.missing && r.missing.length) L.push(el('h2', '', 'Left open'), el('p', '', `Nobody could answer: ${r.missing.join(', ')}.`));
  const S = (r.sources || []).map((s) => [web(s.url), s.title]).filter(([u]) => u); if (S.length) { const ul = el('ul', 'src'); for (const [u, t] of S) { const a = el('a', '', t || new URL(u).hostname), li = el('li'); a.href = u; a.target = '_blank'; a.rel = 'noopener noreferrer'; li.append(a); ul.append(li); } L.push(el('h2', '', 'Pages it came from'), ul); }
  return L;
}
function item(j) {
  const a = el('a', 'item'), n = j.state === 'done' && !j.seen; a.href = `jobs.html?j=${encodeURIComponent(j.id)}`; a.append(el('b', '', j.title)); const s = el('small', n ? 'new' : '', j.state === 'done' ? `${n ? 'New · ' : ''}${when(j.ended)}` : j.every ? `${j.every[0].toUpperCase()}${j.every.slice(1)}` : j.next ? when(j.next) : j.state === 'running' && j.all ? `${j.done} of ${j.all} parts` : why(j) || (j.state === 'cancelled' ? 'Stopped' : 'Starts while JARVIS is open')); a.append(s, svg('m9.5 5.5 6.5 6.5-6.5 6.5'));
  if (j.state === 'running' && j.all) { const b = el('div', 'bar'), i = el('i'); i.style.width = `${Math.round(100 * j.done / j.all)}%`; b.append(i); a.append(b); } return a;
}
function draw() {
  const A = list(), j = id && A.find((x) => x.id === id); if (j) { box.replaceChildren(...one(j)); return; }
  if (id) { box.replaceChildren(el('p', 'lead', 'This job is not on this device.')); $('back').href = 'jobs.html'; $('back').lastChild.textContent = 'All jobs'; return; }
  const L = []; for (const [h, f] of [['Running', (x) => x.state === 'running'], ['Waiting', (x) => x.state === 'waiting'], ['Set for later', (x) => x.state === 'every' || x.state === 'set'], ['Done', (x) => x.state === 'done' && x.result], ['Did not work', (x) => x.state === 'failed']]) { const P = A.filter(f).slice(0, 20); if (P.length) L.push(el('h2', '', h), ...P.map(item)); }
  box.replaceChildren(...(L.length ? L : [el('p', 'lead', 'Nothing here yet.'), el('p', 'meta', 'Tell JARVIS: research the ten best desks while I sleep.')]));
}
if (!id && /\/more\.html/.test(document.referrer)) { $('back').href = '../more.html'; $('back').lastChild.textContent = 'JARVIS'; }          // back to where he came from
draw(); addEventListener('storage', (e) => { if (e.key === 'olympus.jobs') draw(); });
