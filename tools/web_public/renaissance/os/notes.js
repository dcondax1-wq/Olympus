// His notes, on the phone (owner 2026-12-30: "How do I see the obsidian on my phone?"). Reads his PRIVATE vault with the key he typed once on this device (localStorage 'jarvis.vault'), straight from GitHub's API:
// one list of all notes, one file per note he opens. Read only: nothing here writes. What he opened stays in this device's own store (IndexedDB "oly-notes"), so it opens without a connection; Disconnect empties it.
// Every word of a note goes in as text, never as HTML; a link leaves only to https; pictures only from the vault itself.
//   #n=<path> one note   #f=<folder> one folder   (nothing) the start.   mount(host, { title(text), reading(yes) })   forget()   md(text, { link, note, image })   vaultMap(): the map of all notes (../second-brain.html draws it)
//   open(path) -> { title, path, text, src, body: elements }   one note for another page (../brain/read.js)     fresh(known: Set of paths) -> [{ path, title, date, line, links }] the notes that are newer than the map     CSS: how a note looks
const API = 'https://api.github.com', DB = 'oly-notes', PAGE = 80, BLOCKS = 220;
const h = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
export const CSS = `.nt .where{color:var(--ink2);font-size:15px;margin:-18px 0 -10px}.nt .acts{display:flex;flex-wrap:wrap;gap:10px}.nt{display:grid;gap:26px}.nt input{min-height:50px;border-radius:25px;padding:0 20px}.nl{display:grid;grid-template-columns:1fr auto;gap:2px 14px;align-items:center;min-height:58px;padding:11px 0;border-top:1px solid var(--line);text-decoration:none;color:var(--ink)}.nl b{font-weight:500;font-size:17px;overflow-wrap:anywhere}.nl small{grid-column:1;margin:0!important;color:var(--ink2);font-size:15px}.nl em{grid-column:2;grid-row:1/span 2;font-style:normal;color:var(--ink2);font-size:15px}.nl b+em{grid-row:1}.nm{display:block;position:relative;border-radius:28px;overflow:hidden;background:#000;color:#fff;text-decoration:none}.nt a.nm{color:#fff}.nm img{display:block;width:100%;height:min(74vw,380px);object-fit:cover}.nm span{position:absolute;left:0;right:0;bottom:0;padding:44px 20px 16px;background:linear-gradient(transparent,rgba(0,0,0,.72))}.nm b{display:block;font-size:20px;font-weight:600;letter-spacing:-.01em}.nm small{font-size:15px;color:#c4cfcf}.nt section>.nl:first-of-type{border-top:0}
.nn{font-size:17px;line-height:1.55;overflow-wrap:anywhere}.nn>*+*{margin-top:14px}.nn :is(h1,h2,h3,h4){font-weight:600;letter-spacing:-.015em;line-height:1.25;margin-top:30px}.nn h1{font-size:24px;letter-spacing:-.02em;margin-bottom:0}.nn h2{font-size:21px;margin-bottom:0}.nn h3{font-size:18px}.nn h4{font-size:17px}.nn :is(ul,ol){padding-left:22px;display:block}.nn ul{list-style:disc}.nn ol{list-style:decimal}.nn li+li,.nn li>:is(ul,ol){margin-top:7px}.nn li.ck{list-style:none;margin-left:-22px;padding-left:28px;position:relative}.nn li.ck::before{content:"";position:absolute;left:0;top:4px;width:16px;height:16px;border-radius:5px;border:1.5px solid var(--ink3)}.nn li.on{color:var(--ink2)}.nn li.on::before{background:var(--good);border-color:var(--good)}
.nn a{color:var(--jarvis);text-decoration:none;font-weight:500}html[data-scheme=light] .nn a{color:#6A2FD0}.nn .gone{color:var(--ink2)}.nn blockquote{margin-inline:0;margin-bottom:0;padding:14px 16px;border-radius:14px;background:var(--fill)}.nn blockquote>*+*{margin-top:8px}.nn blockquote>b:first-child{display:block}.nn pre,.nn .tb{overflow-x:auto;-webkit-overflow-scrolling:touch}.nn pre{padding:14px 16px;border-radius:14px;background:var(--fill);font:15px/1.5 ui-monospace,Menlo,monospace}.nn code{font:15px ui-monospace,Menlo,monospace;background:var(--fill2);border-radius:5px;padding:1px 5px}.nn pre code{background:none;padding:0}.nn mark{background:color-mix(in srgb,var(--jarvis) 30%,transparent);color:inherit;border-radius:4px}
.nn table{border-collapse:collapse;font-size:15px;line-height:1.4}.nn :is(td,th){text-align:left;vertical-align:top;padding:9px 16px 9px 0;border-top:1px solid var(--line);min-width:44px;max-width:260px;overflow-wrap:break-word}.nn td:not(:first-child){min-width:56px}.nn th{border-top:0;color:var(--ink2);font-weight:500}.nn hr{border:0;border-top:1px solid var(--line);margin:24px 0}.nn img{max-width:100%;border-radius:12px;display:block}.nt .none{color:var(--ink2)}`;

// ---- a note as elements
const INLINE = /(`[^`\n]+`)|(!?\[\[[^\]\n]+\]\])|(!?\[(?:[^\]\n\\]|\\.)*\]\((?:<[^>\n]*>|(?:[^()\s]|\([^()\s]*\))+)(?:\s+"[^"\n]*")?\))|(\*\*(?=\S)[^\n]+?\*\*|__(?=\S)[^\n]+?__)|(==[^=\n]+==)|(~~[^~\n]+~~)|(\*(?=[^\s*])[^*\n]+\*|\b_(?=[^\s_])[^_\n]+_\b)|(https:\/\/[^\s<>"')\]]+)|(<br\s*\/?>)|\\([\\`*_{}[\]()#+\-.!|>~=])/gi;
function inline(to, s, o) {
  let last = 0; for (const m of String(s).matchAll(INLINE)) {
    if (m.index > last) to.append(s.slice(last, m.index)); last = m.index + m[0].length; const t = m[0];
    if (m[1]) to.append(h('code', '', t.slice(1, -1)));
    else if (m[2]) { const pic = t[0] === '!', [target, ...alias] = t.slice(pic ? 3 : 2, -2).replace(/\\\|/g, '|').split('|'); if (pic && /\.(png|jpe?g|webp|gif)$/i.test(target.trim())) to.append(o.image ? o.image(target.trim()) : h('span', 'gone', target)); else wiki(to, target.trim(), alias.join('|').trim(), o); }
    else if (m[3]) { const k = /^(!?)\[((?:[^\]\\]|\\.)*)\]\((<[^>]*>|\S+)(?:\s+"[^"]*")?\)$/.exec(t), url = k ? k[3].replace(/^<|>$/g, '') : ''; if (k && /^https?:\/\//i.test(url)) to.append(out(url, k[2] || url)); else if (k && /\.md$/i.test(url)) { let p = url; try { p = decodeURIComponent(url); } catch (e) { /* as it is */ } wiki(to, p, k[2], o); } else to.append(k ? k[2] : t); }
    else if (m[4]) inline(to.appendChild(h('b')), t.slice(2, -2), o); else if (m[5]) inline(to.appendChild(h('mark')), t.slice(2, -2), o); else if (m[6]) inline(to.appendChild(h('s')), t.slice(2, -2), o); else if (m[7]) inline(to.appendChild(h('em')), t.slice(1, -1), o);
    else if (m[8]) { const u = t.replace(/[.,;:!?]+$/, ''); to.append(out(u, u), t.slice(u.length)); } else if (m[9]) to.append(h('br')); else to.append(m[10]);
  } if (last < s.length) to.append(s.slice(last)); return to;
}
const out = (url, text) => { const a = h('a', '', String(text).replace(/\\(.)/g, '$1')); a.href = url; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a; };
function wiki(to, target, alias, o) { const p = o.link && o.link(target.split(/[#^]/)[0]), a = h(p ? 'a' : 'span', p ? '' : 'gone', alias || target.split('/').pop().replace(/\.md$/i, '')); if (p) a.href = '#n=' + encodeURIComponent(p); to.append(a); }
const cells = (s) => { const C = ['']; let link = 0; s = s.trim().replace(/^\|/, ''); for (let i = 0; i < s.length; i++) { const c = s[i], two = c + (s[i + 1] || ''); if (two === '\\|') { C[C.length - 1] += '|'; i++; } else if (two === '[[' || two === ']]') { link = two === '[[' ? 1 : 0; C[C.length - 1] += two; i++; } else if (c === '|' && !link) C.push(''); else C[C.length - 1] += c; } if (C.length > 1 && !C[C.length - 1].trim()) C.pop(); return C.map((x) => x.trim()); };          // \| and the bar inside [[a|b]] do not end a cell (no lookbehind: older iPads)
/** the note's text -> a list of elements (the front matter and the %% comments %% stay out) */
export function md(text, o = {}) {
  const L = String(text || '').replace(/\r\n?/g, '\n').replace(/^---\n[\s\S]*?\n---(?:\n|$)/, '').replace(/%%[\s\S]*?%%/g, '').split('\n'), R = []; let i = 0;
  while (i < L.length) {
    const s = L[i].replace(/\s+\^[\w-]+\s*$/, ''); let m;
    if (!s.trim()) { i++; continue; }
    if ((m = /^\s*(```+|~~~+)\s*(\S*)/.exec(s))) { const B = []; for (i++; i < L.length && !L[i].trim().startsWith(m[1]); i++) B.push(L[i]); i++; R.push(/^(dataview|query|tasks|base)/.test(m[2]) ? h('p', 'none', 'This list only works in the Obsidian app.') : (() => { const p = h('pre'); p.append(h('code', '', B.join('\n'))); return p; })()); continue; }
    if ((m = /^(#{1,6})\s+(.*?)\s*#*$/.exec(s))) { R.push(inline(h('h' + Math.min(4, m[1].length)), m[2], o)); i++; continue; }
    if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(s)) { R.push(h('hr')); i++; continue; }
    if (/^\s*>/.test(s)) { const B = []; for (; i < L.length && /^\s*>/.test(L[i]); i++) B.push(L[i].replace(/^\s*> ?/, '')); const q = h('blockquote'), c = /^\[!([\w-]+)\][+-]?\s*(.*)$/.exec(B[0]); if (c) { B.shift(); inline(q.appendChild(h('b')), c[2] || c[1][0].toUpperCase() + c[1].slice(1), o); } q.append(...md(B.join('\n'), { ...o, soft: true })); R.push(q); continue; }
    if (/^\s*\|/.test(s) && /^\s*\|?[\s:|-]+\|[\s:|-]*$/.test(L[i + 1] || '') && /-/.test(L[i + 1])) { const t = h('table'), row = (x, k) => { const r = h('tr'); for (const c of cells(x)) inline(r.appendChild(h(k)), c, o); t.append(r); }; if (cells(s).some(Boolean)) row(s, 'th'); for (i += 2; i < L.length && /^\s*\|/.test(L[i]); i++) row(L[i], 'td'); const w = h('div', 'tb'); w.append(t); R.push(w); continue; }
    if (/^\s*(?:[-*+]|\d+[.)])\s+/.test(s)) {                 // a list: what stands further in belongs to the line above it
      const top = h('div'), open = [{ at: -1, el: top }]; let li = null;
      for (; i < L.length; i++) {
        const x = L[i].replace(/\s+\^[\w-]+\s*$/, ''), k = /^(\s*)([-*+]|\d+[.)])\s+(?:\[([ xX])\]\s+)?(.*)$/.exec(x);
        if (!k) { if (!x.trim()) { if (/^\s*(?:[-*+]|\d+[.)])\s+/.test(L[i + 1] || '')) continue; break; } if (/^\s/.test(x) && li) { li.said += ' ' + x.trim(); li.word.replaceChildren(); inline(li.word, li.said, o); continue; } break; }
        const at = k[1].replace(/\t/g, '    ').length; while (open.length > 1 && open[open.length - 1].at > at) open.pop(); let cur = open[open.length - 1]; if (cur.at < at) { const el = h(/\d/.test(k[2]) ? 'ol' : 'ul'); if (el.tagName === 'OL' && parseInt(k[2], 10) !== 1) el.start = parseInt(k[2], 10); (li && cur.at >= 0 ? li : cur.el).append(el); cur = { at, el }; open.push(cur); }
        li = h('li', k[3] == null ? '' : k[3] === ' ' ? 'ck' : 'ck on'); li.said = k[4]; li.word = li.appendChild(h('span')); inline(li.word, li.said, o); cur.el.append(li);
      } R.push(...top.children); continue;
    }
    if (o.note && (m = /^!\[\[([^\]|]+)(?:\|[^\]]*)?\]\]\s*$/.exec(s)) && !/\.(png|jpe?g|webp|gif)$/i.test(m[1])) { R.push(o.note(m[1].trim())); i++; continue; }
    const B = []; do B.push(L[i++].replace(/\s+\^[\w-]+\s*$/, '')); while (i < L.length && L[i].trim() && !/^\s*(?:#{1,6}\s|>|\||```|~~~|(?:[-*+]|\d+[.)])\s|!\[\[)/.test(L[i]) && !/^\s*([-*_])(\s*\1){2,}\s*$/.test(L[i])); R.push(inline(h('p'), B.join(o.soft ? '<br>' : ' '), o));
  } return R;
}

// ---- this device's own store
const db = () => new Promise((yes, no) => { const r = indexedDB.open(DB, 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => yes(r.result); r.onerror = () => no(r.error); });
const kv = async (mode, f) => { try { const d = await db(); try { return await new Promise((yes, no) => { const q = f(d.transaction('kv', mode).objectStore('kv')); q.onsuccess = () => yes(q.result); q.onerror = () => no(q.error); }); } finally { d.close(); } } catch (e) { return undefined; } };          // private mode: it works, it just remembers nothing
const read = (k) => kv('readonly', (s) => s.get(k)), keep = (k, v) => kv('readwrite', (s) => s.put(v, k));
export const forget = () => new Promise((f) => { const r = indexedDB.deleteDatabase(DB); r.onsuccess = r.onerror = r.onblocked = () => f(); });

// ---- the vault
const key = () => { try { const c = JSON.parse(localStorage.getItem('jarvis.vault') || 'null'); return c && c.token && /^[\w.-]+\/[\w.-]+$/.test(c.repo || '') ? c : null; } catch (e) { return null; } };
class Say extends Error { get said() { return this.message; } }
async function gh(path, raw) {
  const c = key(); if (!c) throw new Say('This phone is not connected any more.'); let r; try { r = await fetch(`${API}/repos/${c.repo}${path}`, { cache: 'no-store', headers: { Authorization: `Bearer ${c.token}`, Accept: raw ? 'application/vnd.github.raw+json' : 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28' } }); } catch (e) { throw new Say('There is no connection right now.'); }
  if (r.ok) return raw === 'blob' ? r.blob() : raw ? r.text() : r.json(); throw new Say(r.status === 401 ? 'GitHub did not accept the key. It may have ended: disconnect below and make a new one.' : r.status === 403 || r.status === 429 ? 'GitHub asks to wait a little. Try again in a few minutes.' : r.status === 404 ? 'The vault did not open with this key.' : `GitHub answered ${r.status}. Try again.`);
}
let F = new Map(), NAME = new Map(), at = '', stale = '';     // path -> sha; a name -> its shortest path
function index(list) { F = new Map(list); NAME = new Map(); for (const p of F.keys()) if (/\.md$/i.test(p)) { const n = p.split('/').pop().slice(0, -3).toLowerCase(), o = NAME.get(n); if (!o || p.split('/').length < o.split('/').length) NAME.set(n, p); } }
async function load() {
  const c = key(), old = await read('tree'), mine = old && c && old.repo === c.repo ? old : null; if (mine) index(mine.list);
  const go = async () => { const t = await gh(`/git/trees/${encodeURIComponent(c.branch || 'main')}?recursive=1`); if (!mine || t.sha !== mine.sha) { const list = (t.tree || []).filter((x) => x.type === 'blob' && !/(^|\/)\./.test(x.path)).map((x) => [x.path, x.sha]); index(list); await keep('tree', { repo: c.repo, sha: t.sha, list }); const live = new Set(list.map((x) => 'n:' + x[1])); for (const k of await kv('readonly', (s) => s.getAllKeys()) || []) if (String(k).startsWith('n:') && !live.has(k)) await kv('readwrite', (s) => s.delete(k)); } stale = ''; return !mine || t.sha !== mine.sha; };
  if (!mine) { await go(); return null; } return { later: go().catch((e) => { stale = e.message; return true; }) };                              // the list he had is there at once, the new one follows
}
const text = async (p) => { const s = 'n:' + F.get(p), had = await read(s); if (had != null) return had; const t = await gh(`/git/blobs/${F.get(p)}`, true); await keep(s, t); return t; };
const find = (t) => { t = String(t || '').trim(); if (!t) return null; for (const x of [t, t + '.md']) if (F.has(x) && /\.md$/i.test(x)) return x; return NAME.get(t.split('/').pop().replace(/\.md$/i, '').toLowerCase()) || null; };

// ---- the map: .olympus/map.json inside his own vault (tools/vault_map.py draws it every night), kept on this device until a newer one is there
export async function vaultMap() {
  const c = key(); if (!c) throw new Say('Connect your notes first. It takes about two minutes.'); const old = await read('map'), had = old && old.repo === c.repo ? old : null, ref = '?ref=' + encodeURIComponent(c.branch || 'main');
  try {
    let L; try { L = await gh('/contents/.olympus' + ref); } catch (e) { throw /did not open with this key/.test(e.message) ? new Say('The map is not in your vault yet. It is drawn every night.') : e; }
    const f = Array.isArray(L) && L.find((x) => x.name === 'map.json'); if (!f) throw new Say('The map is not in your vault yet. It is drawn every night.'); if (had && had.sha === f.sha) return JSON.parse(had.text);
    const t = await gh('/git/blobs/' + f.sha, true), d = JSON.parse(t); await keep('map', { repo: c.repo, sha: f.sha, text: t }); return d;
  } catch (e) { if (had) return JSON.parse(had.text); throw e; }
}

// ---- one note, and what is new, for another page (the second brain)
const picOf = (p) => (n) => { const q = [...F.keys()].filter((x) => x === n || x.endsWith('/' + n)).sort((a, b) => (b.startsWith(p.slice(0, p.lastIndexOf('/'))) ? 1 : 0) - (a.startsWith(p.slice(0, p.lastIndexOf('/'))) ? 1 : 0))[0], im = h('img'); im.alt = n.replace(/\.\w+$/, ''); if (!q) return h('span', 'gone', im.alt); gh(`/git/blobs/${F.get(q)}`, 'blob').then((b) => { im.onload = () => URL.revokeObjectURL(im.src); im.src = URL.createObjectURL(new Blob([b], { type: 'image/' + q.split('.').pop().toLowerCase().replace('jpg', 'jpeg') })); }).catch(() => im.replaceWith(h('span', 'gone', im.alt))); return im; };
const SRC = /^---\n[\s\S]*?^(?:link|source):\s*["']?(https:\/\/[^\s"']+)[\s\S]*?\n---/m, DAY = /\d{4}-\d\d-\d\d/; let ready = null;
const here = () => ready || (ready = load().catch((e) => { ready = null; throw e; }));
export async function open(p) {
  await here(); let q = F.has(p) ? p : null; if (!q) { const l = await ready; if (l && l.later) await l.later; q = F.has(p) ? p : find(p); } if (!q) throw new Say('This note is not in your vault any more.'); let t; try { t = await text(q); } catch (e) { throw new Say(e.message + ' This note was not opened on this device before.'); }
  const o = { link: find, image: picOf(q) }, whole = (n) => { const d = h('div', 'nn'), x = find(n); if (x) text(x).then((y) => d.append(...md(y, o).slice(0, BLOCKS))).catch(() => d.append(h('p', 'none', nice(x) + ' did not open.'))); return d; }, L = md(t, { ...o, note: whole }); let title = nice(q); if (L[0] && /^H[12]$/.test(L[0].tagName)) title = L.shift().textContent || title; const s = SRC.exec(t); return { title, path: q, text: t, src: s ? s[1] : '', body: L };
}
export async function fresh(known, most = 40) {
  const l = await here(); if (l && l.later) await l.later; if (stale) throw new Say(stale); const N = [...F.keys()].filter((p) => /\.md$/i.test(p) && !known.has(p)), today = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10), score = (p) => (DAY.exec(p) || ['0'])[0];
  N.sort((a, b) => (score(b) < score(a) ? -1 : score(b) > score(a) ? 1 : a < b ? -1 : 1)); const L = N.slice(0, most).map((p) => ({ path: p, title: nice(p), date: (DAY.exec(p.split('/').pop()) || [today])[0], line: '', links: [] }));
  await Promise.all(L.slice(0, 12).map(async (x) => { try { const t = await text(x.path), b = t.replace(/\r/g, '').replace(/^---\n[\s\S]*?\n---(?:\n|$)/, ''), m = /^# (.+)$/m.exec(b), d = /^(?:date|added):\s*"?(\d{4}-\d\d-\d\d)/m.exec(t.slice(0, 1500)); if (m && !DAY.test(x.title)) x.title = m[1].replace(/\[\[(?:[^\]|]*\|)?([^\]]*)\]\]/g, '$1').slice(0, 80); if (d) x.date = d[1]; const first = h('div'); first.append(...md(b.slice(0, 3000)).filter((e) => !/^H\d$/.test(e.tagName)).slice(0, 1)); x.line = first.textContent.replace(/\s+/g, ' ').trim().slice(0, 140); x.links = [...new Set([...b.matchAll(/\[\[([^\]|#\n]+)/g)].map((y) => find(y[1].replace(/\\$/, ''))).filter(Boolean))].slice(0, 20); } catch (e) { /* its name is enough */ } })); return L;
}

// ---- the screen
const nice = (p) => { const n = p.split('/').pop().replace(/\.md$/i, ''), m = /^(\d{4})-(\d\d)-(\d\d)(.*)$/.exec(n); return m ? new Date(Date.UTC(+m[1], m[2] - 1, +m[3], 12)).toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric', ...(+m[1] === new Date().getFullYear() ? {} : { year: 'numeric' }) }) + m[4] : n; };
const START = [['Claude/Claude Home.md', 'Claude', 'What was done, what is open, what waits for you'], ['Claude/MONEY.md', 'Money', 'What is due and what is paid'], ['ZEUS Brain/ZEUS Home.md', 'Trading', 'Accounts, trades, what the losses teach'], ['Video library/Library Home.md', 'Videos', 'What the YouTube videos say'], ['Claude/State now.md', 'Olympus', 'What is live right now']];
export async function mount(host, ui = {}) {
  const css = h('style', '', CSS), view = h('div', 'nt'), spots = new Map(); host.replaceChildren(css, view); let was = null, turn = 0, words = '', more = PAGE;
  const row = (href, t, small, right) => { const a = h('a', 'nl'); a.href = href; a.append(h('b', '', t)); if (small) a.append(h('small', '', small)); if (right != null) a.append(h('em', '', right)); return a; }, toNote = (p, t, s) => row('#n=' + encodeURIComponent(p), t || nice(p), s), n0 = (n) => n.toLocaleString('en-US');
  const notes = () => [...F.keys()].filter((p) => /\.md$/i.test(p)), newest = (dir) => notes().filter((p) => p.startsWith(dir) && /\/\d{4}-\d\d-\d\d\.md$/.test(p)).sort().pop();
  function longer(box, L, make) { let n = 0; const b = h('button', 'btn', 'Show more'); b.type = 'button'; const go = () => { b.remove(); for (const x of L.slice(n, n + more)) box.append(make(x)); n += more; if (n < L.length) box.append(b); }; b.onclick = go; go(); return box; }
  function dir(f) {
    const pre = f ? f + '/' : '', subs = new Map(), here = []; for (const p of notes()) if (p.startsWith(pre)) { const r = p.slice(pre.length), i = r.indexOf('/'); if (i < 0) here.push(p); else subs.set(r.slice(0, i), (subs.get(r.slice(0, i)) || 0) + 1); }
    const box = h('section'); for (const [d, n] of [...subs].sort((a, b) => a[0].localeCompare(b[0]))) box.append(row('#f=' + encodeURIComponent(pre + d), d, '', n0(n))); const dated = here.filter((p) => /\/\d{4}-/.test(p)).length > here.length / 2; here.sort((a, b) => (dated ? b.localeCompare(a) : a.localeCompare(b, 'en', { numeric: true }))); return longer(box, here, (p) => toNote(p));
  }
  function hits(q) { const W = q.toLowerCase().split(/\s+/).filter(Boolean); return notes().map((p) => { const l = p.toLowerCase(), n = nice(p).toLowerCase() + ' ' + l.split('/').pop(); return W.every((w) => l.includes(w) || n.includes(w)) ? [W.every((w) => n.includes(w)) ? (n.startsWith(W[0]) ? 0 : 1) : 2, p] : null; }).filter(Boolean).sort((a, b) => a[0] - b[0] || a[1].length - b[1].length).map((x) => x[1]); }
  function picture() { const a = h('a', 'nm'), i = h('img'), s = h('span'); a.href = '../second-brain.html'; i.src = '../assets/hs-home-a-obsidian.webp?v=5'; i.alt = ''; i.width = 900; i.height = 900; s.append(h('b', '', 'See your brain'), h('small', '', `${n0(notes().length)} notes as one living picture`)); a.append(i, s); return a; }
  function start() {
    const i = h('input'), box = h('div', 'nt'); i.type = 'search'; i.placeholder = `Find in ${n0(notes().length)} notes`; i.setAttribute('aria-label', 'Find a note'); i.autocomplete = 'off'; i.autocapitalize = 'off'; i.spellcheck = false; i.enterKeyHint = 'search'; i.value = words;
    const fill = () => { if (words.trim()) { const L = hits(words), s = h('section'); box.replaceChildren(L.length ? longer(s, L, (p) => toNote(p, '', p.includes('/') ? p.slice(0, p.lastIndexOf('/')) : '')) : h('p', 'none', `No note is called "${words.trim()}".`)); return; }
      const a = h('section'), log = newest('Claude/Log/'), day = newest('Journal/'); a.append(h('h2', '', 'Start here')); for (const [p, t, s] of START) if (F.has(p)) a.append(toNote(p, t, s)); if (day) a.append(toNote(day, 'Your day', nice(day))); if (log) a.append(toNote(log, "Claude's day", nice(log))); const b = dir(''); b.prepend(h('h2', '', 'Everything')); box.replaceChildren(...(a.children.length > 1 ? [a] : []), b); };
    i.oninput = () => { words = i.value; fill(); }; fill(); view.replaceChildren(...(stale ? [h('p', 'none', stale + ' These are the notes this phone already has.')] : []), picture(), i, box);
  }
  async function note(p, me) {
    if (!F.has(p)) { view.replaceChildren(h('p', 'none', 'This note is not in your vault any more.')); return; } view.replaceChildren(h('p', 'none', 'Opening…')); let t; try { t = await text(p); } catch (e) { if (me === turn) view.replaceChildren(h('p', 'none', e.message + ' This note was not opened on this phone before.')); return; } if (me !== turn) return;
    const image = picOf(p);
    const o = { link: find, image }, whole = (n) => { const d = h('div', 'nn'), q = find(n); if (q) text(q).then((x) => d.append(...md(x, o).slice(0, BLOCKS))).catch(() => d.append(h('p', 'none', nice(q) + ' did not open.'))); return d; };
    const L = md(t, { ...o, note: whole }), box = h('article', 'nn'), title = nice(p); if (L[0] && /^H[12]$/.test(L[0].tagName)) { ui.title && ui.title(L[0].textContent); L.shift(); } else ui.title && ui.title(title);
    let n = 0; const b = h('button', 'btn', 'Show more'); b.type = 'button'; const go = () => { b.remove(); box.append(...L.slice(n, n + BLOCKS)); n += BLOCKS; if (n < L.length) box.append(b); }; b.onclick = go; go(); if (!L.length) box.append(h('p', 'none', 'This note is empty.'));
    const src = /^---\n[\s\S]*?^(?:link|source):\s*["']?(https:\/\/[^\s"']+)[\s\S]*?\n---/m.exec(t); const at = DAY.exec(p.split('/').pop()) || /^(?:date|added|published):\s*"?(\d{4}-\d\d-\d\d)/m.exec(t.slice(0, 1500)), when = at && (at[1] || at[0]), k = h('p', 'where', [p.includes('/') ? p.slice(0, p.lastIndexOf('/')).replace(/\//g, ', ') : '', when ? new Date(when + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', month: 'long', day: 'numeric', year: 'numeric' }) : ''].filter(Boolean).join(' · ')), see = h('a', 'btn go', 'See it in the brain'); see.href = '../second-brain.html#s=' + encodeURIComponent(p);
    const acts = h('div', 'acts'); if (src) { const a = out(src[1], /youtu/.test(src[1]) ? 'Watch the video' : 'Open where this is from'); a.className = 'btn go'; acts.append(a); } acts.append(see); view.replaceChildren(k, acts, box);
  }
  async function show() {
    const me = ++turn, m = /^#([nf])=(.*)$/.exec(location.hash); let p = ''; try { p = m ? decodeURIComponent(m[2]) : ''; } catch (e) { /* the start */ } if (was != null) spots.set(was, scrollY); const back = spots.get(location.hash) || 0; was = location.hash; ui.reading && ui.reading(!!p);
    if (p && m[1] === 'n') await note(p, me); else if (p) { ui.title && ui.title(p.split('/').pop()); view.replaceChildren(dir(p)); } else { ui.title && ui.title(''); start(); } if (me !== turn) return; scrollTo(0, back); if (back) setTimeout(() => { if (me === turn && Math.abs(scrollY - back) < 400) scrollTo(0, back); }, 350);          // a picture or a note inside it came later
  }
  view.append(h('p', 'none', 'Reading your notes…')); let late; try { late = await load(); } catch (e) { const b = h('button', 'btn', 'Try again'); b.type = 'button'; b.onclick = () => mount(host, ui); view.replaceChildren(h('p', 'none', e.message), b); return; }
  addEventListener('hashchange', () => { if (host.isConnected) show(); }); await show(); if (late) late.later.then((news) => { if (news && host.isConnected && !location.hash && !words) start(); });
}
