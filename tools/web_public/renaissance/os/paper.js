// A paper JARVIS wrote (invoice, agreement, quote, receipt: core/tools_deal.py), as a clean white sheet under the answer: Save or share the PDF, Copy, Print. Nothing is sent from here.
const D = document, el = (t, c, x) => { const n = D.createElement(t); if (c) n.className = c; if (x !== undefined) n.textContent = x; return n; };
const CSS = `.jpap{margin:14px 0 4px}.jpap .sheet{background:#fff;color:#111;border-radius:4px;padding:22px 18px;font:400 16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;text-align:left;text-shadow:none;letter-spacing:0;max-height:min(62vh,620px);overflow:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch}
.jpap h3{margin:0 0 12px;font-size:26px;font-weight:700;line-height:1.2;font-family:inherit;color:#111;letter-spacing:-.01em;text-transform:none}.jpap h4{margin:16px 0 4px;font-size:16px;font-weight:700;line-height:1.35;font-family:inherit;color:#111;text-transform:none;letter-spacing:0}.jpap p,.jpap li{margin:0 0 4px;color:#111;font-size:16px;overflow-wrap:anywhere}.jpap ul{margin:0;padding:0 0 0 18px}
.jpap dl{display:grid;grid-template-columns:auto 1fr;gap:2px 14px;margin:0 0 12px}.jpap dt{color:#444}.jpap dd{margin:0;text-align:right;font-variant-numeric:tabular-nums}.jpap .two{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:12px 0}.jpap .two b{display:block;font-weight:700}
.jpap table{width:100%;border-collapse:collapse;margin:10px 0 14px}.jpap th,.jpap td{padding:9px 0;text-align:left;vertical-align:top;border-bottom:1px solid #ccc;color:#111;font-size:16px;font-weight:400}.jpap th{font-weight:700;border-color:#111}.jpap th:last-child,.jpap td:last-child{text-align:right;white-space:nowrap;padding-left:12px;font-variant-numeric:tabular-nums}.jpap tr.sum td{font-weight:700;font-size:19px;border:0}
.jpap mark{background:#e9e9e9;color:#111;outline:1px dashed #555;outline-offset:1px;padding:0 3px}.jpap .row{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0}.jpap .row button{min-height:44px;padding:8px 16px;font-size:16px}.jpap .state{margin:8px 0 0;font-size:16px;min-height:1.4em;color:inherit}@media(max-width:360px){.jpap .two{grid-template-columns:1fr}}`;
const put = (n, t) => { String(t).split(/(\[[A-Z][A-Z ]+\])/).forEach((x) => { if (x) n.append(/^\[[A-Z ]+\]$/.test(x) ? el('mark', '', x.slice(1, -1).toLowerCase()) : x); }); return n; };          // a blank he has not filled yet, clearly marked

export function sheet(p) {
  const s = el('article', 'sheet'); s.tabIndex = 0; s.setAttribute('aria-label', `${p.title}, the paper`); s.append(el('h3', '', p.title)); if (p.top) s.append(el('p', '', p.top));
  const dl = el('dl'); p.facts.forEach(([a, b]) => dl.append(el('dt', '', a), put(el('dd'), b))); s.append(dl);
  const two = el('div', 'two'); [['From', p.from], ['To', p.to]].forEach(([h, L]) => { const d = el('div'); d.append(el('b', '', h)); L.forEach((x) => d.append(put(el('p'), x))); two.append(d); }); s.append(two);
  if (p.rows.length) { const t = el('table'); p.rows.forEach((r, i) => { const tr = el('tr'); r.forEach((x) => tr.append(put(el(i ? 'td' : 'th'), x))); t.append(tr); }); const sum = el('tr', 'sum'); sum.append(el('td', '', 'Total'), el('td', '', p.total)); t.append(sum); s.append(t); }
  p.parts.forEach(([h, L]) => { const u = el('ul'); L.forEach((x) => u.append(put(el('li'), x))); s.append(el('h4', '', h), u); }); p.notes.forEach((x) => s.append(put(el('p'), x))); return s;
}
const bytes = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));

/** p = the answer's "paper"; before = the row of buttons under the answer; ask = says a sentence as if he had typed it */
export function show(p, before, OS, ask) {
  D.querySelectorAll('.jpap').forEach((n) => n.remove()); if (!D.getElementById('jpapcss')) { const c = el('style', '', CSS); c.id = 'jpapcss'; D.head.append(c); }
  const box = el('section', 'jpap'), row = el('div', 'row'), state = el('p', 'state'); state.setAttribute('role', 'status'); let file = null, url = '';
  const touch = matchMedia('(pointer: coarse)').matches, btn = (t, fn) => { const b = el('button', '', t); b.type = 'button'; b.addEventListener('click', fn); row.append(b); return b; }, note = (t) => { state.textContent = t; };
  const got = Promise.resolve(OS.run('paper_file', { id: p.id })).then((r) => { if (!r || !r.ok) throw new Error((r && r.say) || 'no file'); file = new File([bytes(r.b64)], r.name, { type: 'application/pdf' }); url = URL.createObjectURL(file); }).catch(() => { note('The PDF could not be made here. Copy still works.'); });          // made ahead: a phone only shares in the moment of the tap
  let told = false; const out = async (say) => { const r = await OS.run('paper_out', { id: p.id }).catch(() => null); note(say + (p.kind === 'invoice' && !told ? ' When it is on its way, tap I sent it.' : '')); if (p.kind === 'invoice' && !told && r && r.ok) { told = true; btn('I sent it', () => ask(`I sent invoice ${(p.facts[0] || [])[1]}`)); } };
  const load = () => { const a = el('a'); a.href = url; a.download = file.name; D.body.append(a); a.click(); a.remove(); return out('Saved.'); };
  btn(touch && navigator.canShare ? 'Save or share' : 'Save PDF', async () => {
    if (!file) { note('One moment, the PDF is being made.'); await got; if (!file) return; }
    if (touch && navigator.canShare && navigator.canShare({ files: [file] })) { try { await navigator.share({ files: [file], title: file.name.replace(/\.pdf$/, '') }); return out('Shared by you.'); } catch (e) { if (e && e.name === 'AbortError') return note('Nothing was shared.'); } }
    return load();
  });
  btn('Copy', async () => { try { await navigator.clipboard.writeText(p.text); out('Copied.'); } catch (e) { note('This browser did not let me copy. Save the PDF instead.'); } });
  btn('Print', async () => { if (!file) { await got; if (!file) return; } const w = window.open(url, '_blank'); if (w) out('Open to print.'); else load(); });
  const gap = { name: 'My business name is ', address: 'My business address is ', pay: 'Clients pay me by ' }[p.blanks[0]], i = D.querySelector('#ask input, #ask textarea');
  if (gap && i) btn('Fill the blanks', () => { i.value = gap; i.focus(); i.setSelectionRange(gap.length, gap.length); note('Finish the sentence and send it. Then say: show the ' + p.kind + '.'); });
  box.append(sheet(p), row, state); before.before(box); return box;
}
/** the next answer is about something else: the sheet goes */
export const hide = () => D.querySelectorAll('.jpap').forEach((n) => n.remove());
