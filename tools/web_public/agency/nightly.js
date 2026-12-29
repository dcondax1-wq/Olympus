/* "5 new websites ready" (agency/nightly/run.py writes nightly/data.json every night). Self-contained: it brings its own style.
 * Place it with   <section id="nightly" data-nightly></section> <script type="module" src="nightly.js?v=1"></script>
 * (from another folder: data-nightly="../agency/"). Reads one file, sends nothing. Keep / Skip stay on this phone (localStorage
 * agency.nightly.v1) until he pastes the copied line to Claude. No file or nothing new: the block stays hidden. */
const KEY = 'agency.nightly.v1';
const CSS = `
[data-nightly][hidden]{display:none!important}
[data-nightly]{--nb:#fff;--ni:#131722;--nq:#586074;--nl:#d9deea;--ns:#f1f4fa;--na:#1b5fd0;--nd:#fff;color:var(--ni);display:block;margin:0;grid-column:1/-1;font-size:16px;line-height:1.45;min-width:0}
[data-scheme=dark]:not([data-oc-base=light]) [data-nightly],[data-scheme=dark][data-oc-native] [data-nightly]{/* a page chrome.css turns into its negative keeps the light set */--nb:#11151d;--ni:#eef2fa;--nq:#a5afc4;--nl:#2b3342;--ns:#1a202c;--na:#8fc2ff;--nd:#08111f}
.nw{background:var(--nb);border:1px solid var(--nl);border-radius:22px;padding:18px 0 16px;overflow:hidden}.nw *{box-sizing:border-box}.nw p,.nw h2,.nw h3{margin:0}
.nw-h{padding:0 18px;display:grid;gap:4px}.nw h2{font-size:clamp(25px,6vw,34px);line-height:1.1;font-weight:750;letter-spacing:-.02em;color:var(--ni)}.nw-q{color:var(--nq);font-size:15px}
.nw .nw-r{display:flex;gap:14px;overflow-x:auto;scroll-snap-type:x mandatory;padding:16px 18px 6px;scrollbar-width:none;list-style:none;margin:0;overscroll-behavior-x:contain}.nw-r::-webkit-scrollbar{display:none}
.nw-c{flex:0 0 min(300px,86%);scroll-snap-align:center;display:grid;grid-template-rows:auto 1fr auto;gap:12px;min-width:0}
.nw-p{display:block;position:relative;border-radius:16px;overflow:hidden;background:var(--ns);aspect-ratio:390/600;border:1px solid var(--nl)}.nw-p img{width:100%;height:100%;object-fit:cover;object-position:top;display:block}
.nw-t{display:grid;gap:6px;align-content:start}.nw h3{font-size:19px;line-height:1.2;font-weight:700;color:var(--ni);overflow-wrap:anywhere}.nw-y{font-size:15px;color:var(--ni)}
.nw-b{display:grid;grid-template-columns:1fr 1fr;gap:8px}.nw button,.nw a.nw-o{font:600 16px/1.1 inherit;font-family:inherit;min-height:46px;border-radius:12px;border:1px solid var(--nl);background:var(--ns);color:var(--ni);display:flex;align-items:center;justify-content:center;text-decoration:none;cursor:pointer;padding:0 12px}
.nw a.nw-o,.nw .nw-go{grid-column:1/-1;background:var(--na);border-color:var(--na);color:var(--nd)}.nw button[aria-pressed=true]{border-color:var(--na);box-shadow:inset 0 0 0 1px var(--na);color:var(--na)}.nw :focus-visible{outline:3px solid var(--na);outline-offset:2px}
.nw details{border-top:1px solid var(--nl)}.nw summary{cursor:pointer;min-height:46px;display:flex;align-items:center;font-weight:600;font-size:15px;list-style:none;color:var(--ni)}.nw summary::-webkit-details-marker{display:none}.nw summary::after{content:"+";margin-left:auto;font-size:22px;font-weight:400}.nw details[open]>summary::after{content:"\\2212"}
.nw-s{display:grid;gap:8px;padding:0 0 12px;font-size:16px}.nw-f{padding:10px 18px 0;display:grid;gap:10px}.nw-c.off .nw-p img{opacity:.35}.nw .nw-l{list-style:none;margin:0;padding:0 0 6px;display:grid}.nw-l a{display:flex;justify-content:space-between;gap:12px;min-height:44px;align-items:center;color:var(--ni);text-decoration:none;border-top:1px solid var(--nl);font-size:15px}.nw-l span{color:var(--nq);text-align:right}
@media(min-width:900px){.nw{padding:26px 0 22px}.nw-h,.nw-f{padding-inline:26px}.nw .nw-r{padding:20px 26px 8px;gap:18px}.nw-c{flex-basis:calc((100% - 72px)/5);min-width:236px}.nw-p{aspect-ratio:390/560}}
`;
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const read = () => { try { const d = JSON.parse(localStorage.getItem(KEY) || '{}'); return d && typeof d === 'object' ? d : {}; } catch (_) { return {}; } };
const write = (d) => { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (_) { /* private mode: the taps last until he leaves */ } };
const money = (n) => '$' + Number(n).toLocaleString('en-US');
const okCode = (c) => /^[a-z2-9]{8}$/.test(String(c));

/** what the block shows: tonight's drafts, the older undecided ones of the last week, the ones he kept (pure, tested) */
export function model(doc, picks = {}, now = Date.now()) {
  if (!doc || doc.kind !== 'agency-nightly' || !Array.isArray(doc.items)) return null;
  const items = doc.items.filter((i) => i && okCode(i.code) && i.name), age = (i) => Math.floor((now - Date.parse(i.day + 'T12:00:00Z')) / 864e5), ch = (i) => i.choice || picks[i.code] || '';
  const fresh = items.filter((i) => i.day === doc.day && i.choice !== 'skip' && i.choice !== 'keep' && !i.rested), old = items.filter((i) => i.day !== doc.day && !i.rested && !ch(i) && age(i) <= 7), kept = items.filter((i) => ch(i) === 'keep' && !fresh.includes(i));
  const line = ['keep', 'skip'].map((k) => { const c = items.filter((i) => !i.choice && picks[i.code] === k).map((i) => i.code); return c.length ? k + ' ' + c.join(' ') : ''; }).filter(Boolean).join(' ');
  const n = fresh.length, late = n ? age(fresh[0]) : 0;
  return { n, fresh, old, kept, line: line && 'Agency websites: ' + line, head: n ? n + (n === 1 ? ' new website ready' : ' new websites ready') : 'No new websites tonight',
    when: late > 1 ? 'Made ' + late + ' days ago' : 'Made last night', show: n + old.length + kept.length > 0 };
}

function card(i, base, picks, redraw) {
  const li = el('li', 'nw-c'), a = el('a', 'nw-p'), im = el('img'), url = base + 'f/' + i.code + '/', pick = i.choice || picks[i.code];
  if (pick === 'skip') li.classList.add('off');
  a.href = url; a.setAttribute('aria-label', 'Open the draft for ' + i.name); im.src = base + 'nightly/' + i.code + '-p.webp'; im.alt = ''; im.width = 390; im.height = 844; im.loading = 'lazy'; im.decoding = 'async'; a.append(im);
  const t = el('div', 'nw-t'); t.append(el('h3', '', i.name), el('p', 'nw-q', i.trade + ' in ' + i.town), el('p', 'nw-y', (i.why || [])[0] || ''));
  const d = el('details'), s = el('div', 'nw-s'); d.append(el('summary', '', 'What to say')); (i.say || []).forEach((x) => s.append(el('p', '', x)));
  (i.why || []).slice(1).forEach((x) => s.append(el('p', 'nw-q', x)));
  if (i.setup) s.append(el('p', 'nw-q', 'Your price: ' + money(i.setup) + ' to build, ' + money(i.monthly) + ' a month.')); s.append(el('p', 'nw-q', 'Their number is on the call button of the draft.')); d.append(s); t.append(d);
  const b = el('div', 'nw-b'), o = el('a', 'nw-o', 'Open the website'); o.href = url; b.append(o);
  for (const [k, x] of [['keep', 'Keep'], ['skip', 'Skip']]) { const q = el('button', '', x); q.type = 'button'; q.dataset.k = i.code + k; q.setAttribute('aria-pressed', String(pick === k)); q.setAttribute('aria-label', x + ' ' + i.name);
    q.onclick = () => { const p = read(); if (p[i.code] === k) delete p[i.code]; else p[i.code] = k; write(p); redraw(i.code + k); }; b.append(q); }
  li.append(a, t, b); return li;
}

function fold(title, items, base) {
  const d = el('details'), ul = el('ul', 'nw-l'); d.append(el('summary', '', title));
  for (const i of items) { const li = el('li'), a = el('a', '', i.name); a.href = base + 'f/' + i.code + '/'; a.append(el('span', '', i.trade + ', ' + i.town)); li.append(a); ul.append(li); }
  d.append(ul); return d;
}

export async function mount(box) {
  const base = box.dataset.nightly || './'; let doc = null;
  try { const r = await fetch(base + 'nightly/data.json?t=' + Math.floor(Date.now() / 6e5), { cache: 'no-cache' }); if (r.ok) doc = await r.json(); } catch (_) { /* offline: stay hidden */ }
  if (!document.getElementById('nw-css')) { const s = el('style'); s.id = 'nw-css'; s.textContent = CSS; document.head.append(s); }
  const draw = (focus) => {
    const m = model(doc, read()), at = box.querySelector('.nw-r'), x = at ? at.scrollLeft : 0; if (!m || !m.show) { box.hidden = true; return; } box.hidden = false;
    const w = el('div', 'nw'), h = el('div', 'nw-h'), h2 = el('h2', '', m.head); h2.id = 'nw-h'; box.setAttribute('aria-labelledby', 'nw-h');
    h.append(h2, el('p', 'nw-q', (m.n ? m.when + ' for real shops near you. ' : '') + 'Nothing was sent. You decide.')); w.append(h);
    const ul = el('ul', 'nw-r'); m.fresh.forEach((i) => ul.append(card(i, base, read(), draw))); if (m.n) w.append(ul);
    const f = el('div', 'nw-f');
    if (m.line) { const g = el('button', 'nw-go', 'Copy my choices for Claude'); g.type = 'button'; g.onclick = async () => { try { await navigator.clipboard.writeText(m.line); g.textContent = 'Copied. Paste it to Claude.'; } catch (_) { const p = el('p', 'nw-q', m.line); g.replaceWith(p); } }; f.append(g); }
    if (m.old.length) f.append(fold('Still open from this week: ' + m.old.length, m.old, base)); if (m.kept.length) f.append(fold('You kept: ' + m.kept.length, m.kept, base));
    if (f.childNodes.length) w.append(f); box.replaceChildren(w); if (at) ul.scrollLeft = x; if (focus) { const q = box.querySelector('[data-k="' + focus + '"]'); if (q) q.focus({ preventScroll: true }); }
  };
  draw();
}
if (typeof document !== 'undefined') document.querySelectorAll('[data-nightly]').forEach(mount);
