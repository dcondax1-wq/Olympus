// IDEAS AND MONEY ON THE PAGE (owner 2026-12-31: "I feel like I'm just spitting ideas and don't really know what to do."). The thin side of core/tools_ideas.py, tools_bills.py and tools_goals.py:
// the engine judges, counts and remembers; this file asks it first, lets him choose a statement, and says one money move in the morning and one parked idea on Sunday.
//   createIdeas({ OS, doc, storage, now, emit, read }) -> { hear(text) -> Promise<reply | null>, note(text, reply), choose(), take(file), look(), close() }
//     OS     the engine: get, say, run, phone        emit(detail)  a quiet line (window event jarvis:notice)        read(file)  a file -> { text } or { pdf }
//     reply null = not about ideas or money: the usual way answers
// These answers never go to an AI, also with a key on. A statement is read in this page and handed to the engine on the same device; the file is not kept and nothing is sent, paid, opened or canceled.
// Test: node tests/test_jarvis_ideas.mjs
const MINE = /^(?:idea_(?!test|desk)|bills_all$|bill_(?:day|due)$|cut_|statement_|bonus_|pay_(?:note|when|left|plan)$|goal_line$|move_(?:today|mark)$)/;
import { PATH, shape as deal, after } from './extra/paper.js';          // a deal, from the first email to the invoice: the same question to the engine, its own way onto the screen
const KEY = 'jarvis.ideas', MAC_MAX = 180000, MAX = 12e6, CHOOSE = /^\W*(?:please )?choose (?:the|a) (?:file|statement)\W*$/i;
const flat = (s) => String(s == null ? '' : s).replace(/[’‘]/g, "'").replace(/\s+/g, ' ').trim();
const CSS = `.idst { position: fixed; inset: 0; z-index: 2147483000; display: grid; align-items: end; justify-items: center; background: rgba(0, 0, 0, .62); font: 400 17px/1.45 system-ui, -apple-system, sans-serif; }
.idst > div { box-sizing: border-box; width: min(100%, 560px); max-height: 86vh; overflow: auto; -webkit-overflow-scrolling: touch; padding: 22px 20px calc(20px + env(safe-area-inset-bottom, 0px)); border: 1px solid var(--hs-line, rgba(169, 92, 255, .28)); border-bottom: 0; border-radius: 20px 20px 0 0; background: var(--hs-fill, #0A0613); color: var(--hs-ink, #F1EDFB); }
.idst h2 { margin: 0 0 8px; font: 600 22px/1.25 system-ui, -apple-system, sans-serif; color: inherit; } .idst p { margin: 0 0 14px; color: var(--hs-ink2, #C9BFE3); } .idst p.big { color: inherit; font-size: 19px; }
.idst ul { margin: 0 0 16px; padding: 0; list-style: none; } .idst li { padding: 11px 0; border-top: 1px solid var(--hs-line, rgba(169, 92, 255, .2)); }
.idst .go, .idst button { box-sizing: border-box; position: relative; display: flex; align-items: center; justify-content: center; width: 100%; min-height: 52px; margin: 0 0 10px; padding: 12px 16px; border: 1px solid var(--hs-acc, #C58BFF); border-radius: 14px; background: none; color: inherit; font: 600 17px/1.2 system-ui, -apple-system, sans-serif; cursor: pointer; -webkit-tap-highlight-color: transparent; }
.idst .go { background: var(--hs-acc, #C58BFF); color: var(--hs-on-acc, #14041F); } .idst .go input { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; font-size: 17px; cursor: pointer; } .idst :focus-visible, .idst .go:focus-within { outline: 3px solid var(--hs-ink, #F1EDFB); outline-offset: 2px; }
@media (min-width: 700px) { .idst { align-items: center; } .idst > div { border-bottom: 1px solid var(--hs-line, rgba(169, 92, 255, .28)); border-radius: 20px; } }`;

/** a file he chose -> { text } for a CSV or a text, { pdf } (base64) for a PDF */
export async function readFile(file) {
  const b = new Uint8Array(await file.arrayBuffer()), pdf = b[0] === 0x25 && b[1] === 0x50 && b[2] === 0x44 && b[3] === 0x46;
  if (pdf) { let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000)); return { pdf: btoa(s) }; }
  if (b[0] === 0x50 && b[1] === 0x4b) return { bad: 'That is a spreadsheet file. In the bank\'s export choose CSV, and I can read it.' };
  if ((b[0] === 0xff && b[1] === 0xd8) || (b[0] === 0x89 && b[1] === 0x50)) return { bad: 'That is a picture. In the bank\'s export choose CSV or PDF, and I can read it.' };
  const u16 = b[0] === 0xff && b[1] === 0xfe; let text; try { text = new TextDecoder(u16 ? 'utf-16le' : 'utf-8', { fatal: true }).decode(b); } catch (e) { text = new TextDecoder('windows-1252').decode(b); }
  return { text };
}

export function createIdeas(o = {}) {
  const W = globalThis, D = o.OS, doc = o.doc === undefined ? W.document : o.doc, LS = o.storage || W.localStorage, now = o.now || (() => new Date()), read = o.read || readFile;
  const emit = o.emit || ((d) => W.dispatchEvent(new CustomEvent('jarvis:notice', { detail: d })));
  const seen = () => { try { return JSON.parse(LS.getItem(KEY)) || {}; } catch (e) { return {}; } }, mark = (k, d) => { try { LS.setItem(KEY, JSON.stringify({ ...seen(), [k]: d })); } catch (e) { /* no room: said twice at worst */ } };
  const reply = (r) => ({ text: r.detail || r.say, say: r.say, intent: 'core', src: 'core', did: r.did || r.tool || '', from: D && D.phone ? 'This phone' : 'This computer', private: true, links: (r.sources || []).filter((s) => s && /^https:/.test(s.url || '')).map((s) => ({ href: s.url, label: String(s.title || s.url).slice(0, 60) })), follow: r.follow || [] });
  let sheet = null, back = null, by = '';

  let made = null; const sites = () => (o.sites !== undefined ? o.sites : typeof document === 'undefined' ? null : made || (made = import('./site60/index.js?v=2').then((m) => m.createSite60({})).catch(() => null)));          // seven files: with his first sentence or once the page is quiet, never in the way of the start
  if (typeof document !== 'undefined') setTimeout(sites, 6000);

  const line = () => { try { return LS.getItem('jarvis.practice') === '1'; } catch (e) { return false; } }, onLine = (on) => { try { W.dispatchEvent(new CustomEvent('jarvis-practice', { detail: !!on })); } catch (e) { /* no window */ } };          // the practice customer: jarvis/work-block.js keeps who is on the line
  /** what may not be taken by a quick answer of the page: a deal ("they said yes", "I sent it"), and every line while the practice customer is on the phone */
  const first = (text) => hear(text, true);

  async function hear(text, only) {
    const Z = await sites(); let t = flat(text); if (Z && Z.named) t = flat(Z.named(t) || t);          // a shop's page is up: "write the proposal" is for that shop (jarvis/work-block.js does the same)
    if (!t || t.length > 4000 || !D || !D.get) return null;
    if (CHOOSE.test(t) && doc) { choose(); return reply({ say: 'Choose the file. It stays on this device.' }); }
    const c = await D.get('can?q=' + encodeURIComponent(t) + (by === 'page' ? '&last=page' : '')).catch(() => null); const path = c && !c.weak && PATH.test(c.tool || ''), role = c && (c.tool === 'deal_practice' || (only && c.tool === 'work_say' && line() && !/^(?:hey |ok )?jarvis\b/i.test(t))); if (!c || !(path || role || (!only && MINE.test(c.tool || '')))) return null;
    const r = await D.say(t).catch(() => null); if (!r || !r.say) return null; if (role) { onLine(r.scene); return { ...reply(r), intent: 'work' }; } if (path) { after(r, D, doc); return deal(r, D); } if (r.pick === 'statement' && doc) choose(); return reply(r);
  }

  /** what somebody else answered: a bare "why" is about that, not about his idea */
  const note = (text, r) => { by = r && r.src !== 'core' ? 'page' : ''; };

  /* ---- the statement: a sheet with one real button. A tap on it is his own tap, so the phone opens the file list even when he asked by voice */
  const el = (tag, cls, words) => { const e = doc.createElement(tag); if (cls) e.className = cls; if (words) e.textContent = words; return e; };
  function shut() { if (!sheet) return; sheet.remove(); sheet = null; doc.removeEventListener('keydown', keys, true); try { if (back && back.focus) back.focus(); } catch (e) { /* it is gone */ } back = null; }
  function keys(e) {
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); return shut(); } if (e.key !== 'Tab' || !sheet) return;
    const F = [...sheet.querySelectorAll('input, button')], i = F.indexOf(doc.activeElement); if (e.shiftKey && i <= 0) { e.preventDefault(); F[F.length - 1].focus(); } else if (!e.shiftKey && i === F.length - 1) { e.preventDefault(); F[0].focus(); }
  }
  function fill(title, big, L, again) {
    const box = sheet.firstChild; box.textContent = ''; const h = el('h2', '', title); h.id = 'idst-h'; box.append(h); if (big) { const p = el('p', L ? 'big' : '', big); p.setAttribute('role', 'status'); box.append(p); }
    if (L && L.length) { const u = el('ul'); for (const x of L) u.append(el('li', '', x)); box.append(u); }
    if (again) { const l = el('label', 'go', again), i = el('input'); i.type = 'file'; i.accept = '.csv,.txt,.pdf,text/csv,text/plain,application/pdf'; i.setAttribute('aria-label', again); i.addEventListener('change', () => { const f = i.files && i.files[0]; if (f) take(f); }); l.append(i); box.append(l); }
    const b = el('button', '', 'Close'); b.type = 'button'; b.addEventListener('click', shut); box.append(b); (box.querySelector('input') || b).focus({ preventScroll: true });
  }
  function choose() {
    if (!doc || !doc.body) return; if (!doc.getElementById('idst-css')) { const s = el('style'); s.id = 'idst-css'; s.textContent = CSS; doc.head.append(s); }
    if (!sheet) { back = doc.activeElement; sheet = el('div', 'idst'); sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-modal', 'true'); sheet.setAttribute('aria-labelledby', 'idst-h'); sheet.append(el('div')); sheet.addEventListener('click', (e) => { if (e.target === sheet) shut(); }); doc.body.append(sheet); doc.addEventListener('keydown', keys, true); }
    fill('Your statement', 'On your bank\'s own page, export the last three months as a CSV file. Then choose it here. I read it on this device, nothing is sent, and the file is not kept.', null, 'Choose the file');
  }
  /** the file he chose -> the engine's answer, shown on the sheet */
  async function take(file) {
    const say = (r) => { if (sheet) { const L = String(r.detail || '').split('\n').map(flat).filter(Boolean).slice(1); fill(r.ok ? 'What repeats' : 'That did not work', r.say, r.ok ? L : null, r.ok ? '' : 'Choose another file'); } return r; };
    if (sheet) fill('Your statement', 'Reading it on this device.', null, '');
    if (file.size > MAX) return say({ ok: false, say: 'That file is too big. Export three months, not years.' });
    const x = await read(file).catch(() => ({ bad: 'I could not open that file.' })); if (x.bad) return say({ ok: false, say: x.bad });
    if (!D.phone && (x.pdf || x.text || '').length > MAC_MAX) return say({ ok: false, say: x.pdf ? 'That PDF is too long for this computer. Take the CSV export, it is much smaller.' : 'That export is too long for this computer. Export three months at a time.' });
    const r = await D.run('statement_read', { ...x, name: 'statement' }).catch(() => null); return say(r && r.say ? r : { ok: false, say: 'The engine did not answer. Try once more.' });
  }

  /* ---- one quiet line: the money move between 5 and noon, once a day; the best parked idea on Sunday from 9 on, once. Never aloud from here, never twice */
  const dayOf = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; let busy = false, timer = null;
  async function look() {
    if (busy || !D || !D.run || (doc && doc.hidden)) return; busy = true;
    try {
      const n = now(), day = dayOf(n), h = n.getHours(), s = seen();
      if (h >= 5 && h < 12 && s.move !== day) { const r = await D.run('move_today', { morning: true }).catch(() => null); if (r && r.ok) { mark('move', day); if (r.say) emit({ id: 'money-move', key: `money-move|${day}`, kind: 'money', level: 'tip', text: r.say, why: '', do: 'When it is done, say: I did my money move.', ask: "what's my money move", private: true }); } }
      else if (n.getDay() === 0 && h >= 9 && h < 21 && s.sunday !== day) { const r = await D.run('idea_sunday', { asked: false }).catch(() => null); if (r && r.ok) { mark('sunday', day); if (r.say) emit({ id: 'idea-sunday', key: `idea-sunday|${day}`, kind: 'idea', level: 'tip', text: r.say, why: '', do: '', ask: "what's my best idea", private: true }); } }
    } finally { busy = false; }
  }
  const come = () => { if (!doc.hidden) look(); };
  if (o.watch !== false && doc) { setTimeout(look, 9000); timer = setInterval(look, 15 * 6e4); doc.addEventListener('visibilitychange', come); }
  return { hear, first, note, choose, take, look, close: () => { clearInterval(timer); if (doc) doc.removeEventListener('visibilitychange', come); if (doc) shut(); } };
}
