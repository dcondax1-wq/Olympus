// DASH, the eyes (2027-01-01): reads any page of this site the way he would see it, without leaving the JARVIS screen.
// The page itself is opened in a small hidden frame of the same site, with its 3D switched off and its own writing held back (reading leaves no trace),
// and what stands on it is read there: its takeaway, its big numbers with their captions, its parts and how old its data is. So a number here is
// always the number the page shows, for a page built tomorrow too. No outside host is asked here, nothing is sent, nothing is kept.
//   readLive(path, { root, ms, signal }) -> { path, title, kick, lead, lines: [sentence], numbers: [{ label, value, n, unit, kind, size }], heads, at, files, ms, ok }
//   extract(doc) -> the same without the frame (the page he stands on; the builder tools/dash_index.cjs)
// Tests: tests/test_p0101_dash_page.cjs
import { numbers as find, one, tidy } from '../anywhere-numbers.js';
const ms1 = (v) => { if (typeof v === 'number') return v > 1e12 ? v : v > 1e9 ? v * 1000 : null; if (typeof v === 'string' && /^\w{3}, \d\d? \w{3} 20\d\d [\d:]+ GMT$/.test(v)) return Date.parse(v) || null; const m = /^(20\d\d-\d\d-\d\d)(?:[T ](\d\d:\d\d(?::\d\d(?:\.\d+)?)?)\s*(Z|ET|EST|EDT|[+-]\d\d:?\d\d)?)?$/.exec(typeof v === 'string' ? v.trim() : ''); if (!m) return null; if (!m[2]) return Date.parse(m[1] + 'T21:00:00Z'); const mo = +m[1].slice(5, 7), z = !m[3] || /^E/.test(m[3]) ? (m[3] === 'EDT' || m[3] !== 'EST' && mo > 3 && mo < 11 ? '-04:00' : '-05:00') : m[3], t = Date.parse(`${m[1]}T${m[2]}${z}`); return Number.isFinite(t) ? t : null; };
/** when a file's numbers are from, by its own words. The moment the site was published is not that moment: no word in the file = null, and he says so */
export function stamp(j, path) {
  if (!j || typeof j !== 'object') return null;
  if (/(?:^|\/)board\.json$/.test(path || '') && Array.isArray(j.accounts)) { const L = j.accounts.map((a) => ms1(a && a.src_t)).filter(Boolean); if (L.length) return Math.max(...L); }        // his accounts: when the PC last spoke, not when the cloud wrote it down
  for (const k of ['asof', 'asof_et', 'as_of', 'generated', 'generated_at', 'updated', 'updated_at', 'built_t', 'built', 'made', 'fetched', 'checked', 'at', 'ts', 't', 'time', 'date']) { const t = ms1(j[k]); if (t) return t; } return null;
}

const ROOT = new URL('../../', import.meta.url).href;
const SKIP = 'script,style,noscript,template,nav,input,textarea,select,option,button,svg,canvas,[hidden],[aria-hidden=true],[data-private-value],.tabbar,.oc-top,.hub-nav,.hub-back,.hub-where,.hub-rail,.hub-tags,.hub-hint,.hub-fallback,.thm-slot,#jarvis-any,footer';
const HOLLOW = /^(?:loading|one moment|reading|waiting|no signal|n\/a|—|-|…|\.\.\.)[ .…]*$/i;
const BROKEN = /\bWebGL\b|cannot draw the|^(?:reading|loading|fetching|getting|opening|waiting for)\b[^.]{0,60}(?:\.{1,3}|…)?$|· —\.?$|^(?:bars|data) to \w+ \d+, waiting\b|\b(?:did not load|could not load|failed to load|no signal|3D is resting|3D could not|check the signal)\b/i;
/** a caption that says what its number is, on its own. "of 14 = 2 of 14", "NQ up after, days = 5" and "Crowd: cut 1, hold , hike 90 = 9" are pieces of a table or a heading, not facts */
const LOOSE = /(?:^|[\s,:])(?:days?|years?|months?|weeks?|minutes?|hours?|sessions?|times|nights?|after|over|under|past|up|down|by|in|of|to|from|than|until|ago|about|first moved|last|the|a|an|and|or|per)$/i;
export function fair(label, value) {
  const l = String(label || '').replace(/\s+/g, ' ').trim(), v = String(value || '').trim(), t = l.split(': ').pop().trim(), low = t.toLowerCase(), lv = v.toLowerCase();
  if (!l || !v || v === 'undefined' || l.length > 62 || v.length > 26 || /…|\s,|,,|^['’]|['’]$/.test(l) || / · |…/.test(v)) return false;
  if (/^(?:of|in|to|from|after|until|hit|up|under|past|bottom|normal|days?|day|last|bn|dollars|trillion|sessions|touches|minutes?|million|what it means)\b/i.test(t) && t.split(' ').length < 4) return false;
  if (l !== t && /^[$+−]\S* /.test(t) || /^(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|mon|tue|wed|thu|fri|sat|sun|top|mid|big|small)[a-z]*$/i.test(t) && /^\d{1,2}$/.test(v) || /\bby luck$/i.test(t)) return false;
  if (/^hit \d|(?:^|, )(?:spells|luck|any)$|\s-[a-z]$/i.test(t) || /^\d+ of \d+:/.test(l) || /^[a-z]{3}/i.test(v) && lv.split(' ')[0] === low.split(' ')[0] || (t.split(/, |: /).pop().length > 3 && lv.includes(t.split(/, |: /).pop().toLowerCase())) || low.length > 1 && lv.includes(low) || /\b(?:of|usual|these|grew|up|hit)\b/i.test(v) && /[a-z]{2}/i.test(v.replace(/\b(?:of|pts|points|min|from|to)\b/gi, ''))) return false;
  if (LOOSE.test(t) && !/%|\$|[a-z]/i.test(v) && Math.abs(parseFloat(v.replace(/[^\d.]/g, ''))) <= 60) return false;
  if (/, (?:up|down)$/.test(t) || (t.match(/\d+(?:[.,]\d+)?/g) || []).length > 2 || !/[a-z]{3}/i.test(t) && !/^[A-Z]{1,5}\b/.test(t)) return false;
  return true;
}
const bald = (s) => String(s).replace(/[$−+-]?\d[\d,.]*%?/g, ' ').replace(/[^a-zA-Z%]+/g, ' ').trim().toLowerCase();
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));

/** words on the page that are meant to be read as a sentence, in the page's own order */
function blocks(doc) {
  const W = doc.defaultView, out = [], seen = new Set(), main = doc.body; if (!main) return out;
  const w = doc.createTreeWalker(main, 1, { acceptNode: (e) => (e.matches(SKIP) ? 2 : 1) }); let e, i = 0;
  while ((e = w.nextNode()) && i++ < 5000 && out.length < 220) {
    if (!/^(P|LI|H1|H2|H3|H4|FIGCAPTION|BLOCKQUOTE|DD|DT|SPAN|DIV|STRONG|B|TD|A|SUMMARY|EM|SMALL)$/.test(e.tagName)) continue;
    let own = ''; for (const c of e.childNodes) if (c.nodeType === 3) own += c.data;
    if (!/[a-z]{2}/i.test(own)) continue;                                                       // a box of boxes
    if (/^(SPAN|B|STRONG|EM|SMALL|A)$/.test(e.tagName) && e.parentElement && /^(P|LI|H1|H2|H3|H4|FIGCAPTION|DD)$/.test(e.parentElement.tagName) && /[a-z]{2}/i.test([...e.parentElement.childNodes].filter((x) => x.nodeType === 3).map((x) => x.data).join(''))) continue;
    const r = e.getBoundingClientRect(), c = W.getComputedStyle(e); if (r.width < 2 || r.height < 4 || c.visibility === 'hidden' || +c.opacity < 0.1) continue;
    const t = one((e.innerText || e.textContent || '').trim().replace(/([a-z0-9%)’'])\s*\n+\s*(?=[A-Z0-9])/g, '$1. ').replace(/\n+/g, ' ')), k = t.toLowerCase(); if (!t || t.length > 700 || seen.has(k)) continue; seen.add(k);
    out.push({ t, tag: e.tagName, cls: String(e.className && e.className.baseVal == null ? e.className : ''), size: parseFloat(c.fontSize) || 0, y: r.top + (W.scrollY || 0) });
  }
  return out;
}
const sentence = (t) => t.length >= 24 && t.length <= 420 && t.split(' ').length >= 5 && /^[A-Z0-9“"‘'$+−–-]/.test(t) && !/^(?:sources?|bron|data):/i.test(t);
const plain = (t) => t.replace(/^(?:what it means|in short|short answer)[.:]?\s+(?=[A-Z])/i, '').replace(/^For NQ\s+(?=(?:The|No|NQ|A|An|All|It)\b)/, '');
/** the one thing the page says: its takeaway line, else its caption, else the first real sentence near the top */
function leadOf(B) {
  const by = (re) => { const b = B.find((x) => re.test(x.cls) && sentence(x.t) && !BROKEN.test(x.t)); return b && b.t; };
  return by(/\bhub-one\b/) || by(/\bhub-cap\b/) || by(/\b(?:takeaway|verdict|headline|lead|lede|answer|summary)\b/i)
    || (B.filter((x) => sentence(x.t) && !BROKEN.test(x.t) && !/^H\d$/.test(x.tag)).sort((a, b) => (b.size >= 17) - (a.size >= 17) || a.y - b.y)[0] || {}).t || '';
}
export function extract(doc) {
  const k1 = doc.querySelector('.hub-one > b:first-child'), W = doc.defaultView, after = k1 ? one([...k1.parentElement.childNodes].filter((x) => x !== k1).map((x) => x.textContent).join('')) : '';
  if (k1 && /^[A-Z0-9$+−-]/.test(after)) k1.remove();                                                           // "For NQ", "Now": a small word before the takeaway; "Thu Jan 7:" belongs to it
  const h1one = doc.querySelector('.hub-one'), said = h1one && !h1one.hidden ? one(h1one.textContent, 420) : '';      // it fades in: read it before it is bright
  const B = blocks(doc), h1 = doc.querySelector('h1'), title = one((h1 && (h1.innerText || h1.textContent)) || String(doc.title || '').split(/ [·|–-] /)[0], 80);
  const kick = one(((doc.querySelector('.hub-kick') || {}).innerText) || '', 120), lead = sentence(said) && !BROKEN.test(said) ? said : leadOf(B), size = (x) => parseFloat(W.getComputedStyle(x.el).fontSize) || 0, had = new Set();
  const whole = new Map(), all = find(doc, { all: true, max: 420 }).filter((x) => x.full && !x.ord && !/^(date|name)$/.test(x.kind) && /[a-z]{2}/i.test(x.full) && !x.el.closest(SKIP));
  for (const x of all) whole.set(x.node, (whole.get(x.node) || 0) + 1);
  const list = all.filter((x, i) => !(whole.get(x.node) > 1 && !x.prose && all[i - 1] && all[i - 1].node === x.node))                                     // "2 of 14" is one thing, not two
    .map((x, i) => { const t = one(x.node.data, 40), two = whole.get(x.node) > 1 && !x.prose; return { label: one(x.label && x.head && x.prose ? x.label : x.full, 70), value: two && t.length < 36 ? t : one(x.value, 24), n: Number.isFinite(x.n) ? x.n : null, unit: x.unit, kind: x.kind, size: size(x), prose: x.prose, i, line: x.prose ? one(x.line, 220) : '' }; })
    .filter((x) => { const k = x.label.toLowerCase() + '|' + x.value; if (had.has(k) || !fair(x.label, x.value)) return false; had.add(k); return true; })
    .filter((x, i, L) => !L.some((y) => y !== x && y.label !== x.label && y.label.includes(x.value) && bald(y.label) === bald(x.label)));          // "bids per 1 sold = 2.30" also gives "bids per sold = 1"
  const big = list.filter((x) => !x.prose && x.kind !== 'clock').sort((a, b) => b.size - a.size || a.i - b.i), rest = list.filter((x) => x.prose);
  return { title, kick, lead: BROKEN.test(lead) ? '' : plain(lead), lines: B.filter((x) => sentence(x.t) && !BROKEN.test(x.t) && x.t !== lead).map((x) => plain(x.t)).slice(0, 60),
    heads: B.filter((x) => /^H[1-4]$/.test(x.tag)).map((x) => tidy(x.t, 60)).slice(0, 30), numbers: big.slice(0, 40), inline: rest.slice(0, 40),
    broken: B.some((x) => BROKEN.test(x.t) && !/3D/.test(x.t)) };
}

/** personal.html#bills: the words of that part, not of the top of the page. The frame is thrown away after the reading */
export function only(doc, id) { const e = /^[a-z]{2,20}$/i.test(id || '') ? doc.getElementById(id) : null; if (!e || !e.matches('section,article,details') || !(e.innerText || '').trim()) return false; for (const s of doc.querySelectorAll('section,article,details,header,nav')) if (!s.contains(e) && !e.contains(s)) s.style.display = 'none'; return true; }
/* ------------------------------------------------------------------ the hidden frame */
/** in the frame, before the page's own code: no 3D, no sound, its notes to itself stay in the frame, and its data files are written down with their time */
function quiet(w, log) {
  if (w.__dash) return; w.__dash = true;
  try { const g = w.HTMLCanvasElement.prototype.getContext; w.HTMLCanvasElement.prototype.getContext = function (k, ...a) { return /webgl|webgpu/.test(String(k)) ? null : g.call(this, k, ...a); }; } catch (e) { /* stays as it is */ }
  try { w.HTMLMediaElement.prototype.play = () => Promise.resolve(); } catch (e) { /* no sound there */ }
  try { const P = w.Storage.prototype, held = new Map(), get = P.getItem, k = (s, x) => (s === w.sessionStorage ? 's:' : 'l:') + x;
    P.setItem = function (x, v) { held.set(k(this, x), String(v)); }; P.removeItem = function (x) { held.set(k(this, x), null); }; P.clear = function () {};
    P.getItem = function (x) { const h = k(this, x); return held.has(h) ? held.get(h) : get.call(this, x); }; } catch (e) { /* no storage */ }
  try { w.open = () => null; w.alert = () => {}; w.confirm = () => false; w.prompt = () => null; } catch (e) { /* stays */ }
  try { const f = w.fetch.bind(w); w.fetch = (u, o) => {
    const m = String((o && o.method) || (u && u.method) || 'GET').toUpperCase(); if (m !== 'GET' && m !== 'HEAD') return Promise.reject(new TypeError('reading only'));          // a page that is only read sends nothing
    log.busy++; log.last = Date.now(); const done = () => { log.busy--; log.last = Date.now(); }, p = f(u, o);
    p.then((r) => { done(); const url = new URL(String((u && u.url) || u), w.location.href), path = url.href.indexOf(ROOT) ? '' : url.href.slice(ROOT.length).split('?')[0];
      if (path && /\.json$/.test(path) && r.ok) { const e = { path, at: null }; log.files.push(e); r.clone().json().then((j) => { e.at = stamp(j, path); }, () => {}); } }, done);
    return p; }; } catch (e) { /* the files stay unnamed */ }
}
const PC = /^(?:nq\/(?!hubs\/|market|orderflow|terminal)|journal\/|ledger\/|renaissance\/(?:trading|bots|activity|mffu|livechart)\.html)/;          // pages whose numbers come from the PC's report
const HERE = /^renaissance\/(?:planner|personal|more|today|memory)\.html/;          // pages that live on this device: no file says when
/* words or numbers stand there already: on a slow phone the scene can be up before them */
const has = (d, both) => { const x = extract(d); return both ? !!x.lead && x.numbers.length > 0 : !!x.lead || x.numbers.length > 0; };
let line = Promise.resolve();          // one frame at a time: a phone has little memory
export function readLive(path, opt) { const job = line.then(() => frame(path, opt || {})); line = job.catch(() => {}); return job; }
async function frame(path, { ms = 7000, signal, root = ROOT, keep, few } = {}) {
  const D = globalThis.document, t0 = Date.now(), hub = /^renaissance\/hubs\//.test(path), url = new URL(path, root), log = { busy: 0, last: t0, files: [] };
  if (url.href.indexOf(root)) throw new Error('not a page of this site');
  if (hub) { url.searchParams.set('peek', '1'); url.searchParams.set('still', '1'); } url.searchParams.set('oly-tier', 'off');
  const f = D.createElement('iframe'); f.title = ''; f.tabIndex = -1; f.setAttribute('aria-hidden', 'true'); f.setAttribute('inert', ''); f.dataset.dash = '1';
  f.style.cssText = `position:fixed;left:-3000px;top:0;width:${hub ? 1180 : 402}px;height:${hub ? 900 : 874}px;border:0;opacity:.01;pointer-events:none;z-index:-1;contain:strict`;
  f.src = url.href; (D.body || D.documentElement).appendChild(f);
  let moved = t0, watch = null, loaded = false, ready = 0, out = null, done = false; f.addEventListener('load', () => { loaded = true; });
  const win = () => { try { const w = f.contentWindow; return w && w.location && w.location.href !== 'about:blank' && w.document && w.document.documentElement ? w : null; } catch (e) { return null; } };
  try {
    while (Date.now() - t0 < ms) {
      if (signal && signal.aborted) break;
      const w = win();
      if (w) {
        quiet(w, log);
        if (!watch && w.document.body) { watch = new w.MutationObserver(() => { moved = Date.now(); }); watch.observe(w.document.body, { childList: true, characterData: true, subtree: true }); }
        if (hub && w.HUB && (w.HUB.ready || w.HUB.error)) {                                                    // ready = the scene stands; its words may still be on their way on a slow phone
          if (!ready) ready = Date.now(); const o = w.document.querySelector('.hub-one'), said = o ? one(o.textContent) : ''; if (w.HUB.error || Date.now() - ready > 4500 || Date.now() - ready > 2500 && has(w.document) || log.busy <= 0 && Date.now() - Math.max(moved, log.last) > 130 && Date.now() - ready > 50 && (!o || o.hidden || said.length > 20) && has(w.document, !few)) { done = true; break; } await sleep(30); continue;
        }
        const now = Date.now(); if (loaded && log.busy <= 0 && now - log.last > 220 && (now - moved > 260 || now - Math.max(log.last, t0) > 1500) && (now - t0 > 6000 || has(w.document, hub && !few && now - t0 < 3500))) { done = true; break; }
      }
      await sleep(w ? 30 : 4);
    }
    const w = win(); if (w && w.document.body) { only(w.document, url.hash.slice(1)); out = extract(w.document); out.nofile = !!(w.HUB && w.HUB.error); out.late = !done; }
  } catch (e) { out = null; } finally { if (watch) try { watch.disconnect(); } catch (e) { /* gone */ } if (!keep) f.remove(); }
  if (!out) return { path, ok: false, title: '', lead: '', lines: [], numbers: [], inline: [], heads: [], files: [], at: null, ms: Date.now() - t0 };
  const base = (x) => x.path.split('/').pop().replace(/\.json$/, ''), name = path.split('/').pop().replace(/\.html$/, ''), now = Date.now(), F = log.files.filter((x) => Number.isFinite(x.at) && x.at <= now + 864e5), own = F.filter((x) => base(x) === name), pc = PC.test(path) ? F.filter((x) => base(x) === 'board') : [];
  const some = F.filter((x) => !/^(?:board|crawler|index|rooms|strip|status|manifest|news_week|goals|callrules|pc_off|today_grade|scores|brief)$/.test(base(x)));          // the page's own file says how old it is, then the PC's report; a side file (the crawler's line, the calendar) does not
  const times = (own.length ? own : pc.length ? pc : some).map((x) => x.at), ok = !out.nofile && !!(out.lead || out.numbers.length || out.lines.length);
  return { path, ok, ...out, files: log.files, at: times.length && !HERE.test(path) ? Math.min(now, Math.max(...times)) : null, ms: Date.now() - t0 };
}
