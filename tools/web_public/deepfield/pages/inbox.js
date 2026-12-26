/* Research Inbox: outside papers and ideas, read like mail. What he keeps, skips or marks stays on this phone. Links open the source; nothing is run. */
import { h, fill, page, load, arr, pick, words, human, cap, num, seg, search, empty, src, day, status, kind, stamp } from './_kit.js';
const KEY = 'deepfield.inbox.v1', mem = {};
const marks = () => { try { return JSON.parse(localStorage.getItem(KEY)) || mem; } catch (e) { return mem; } }, save = m => { Object.assign(mem, m); try { localStorage.setItem(KEY, JSON.stringify(m)); } catch (e) { /* private mode */ } };
export const safe = u => { try { const x = new URL(u); return /^https?:$/.test(x.protocol) ? x.href : null; } catch (e) { return null; } };
export function papers(J) { return arr(J && (J.items || J.papers || J)).map((x, i) => ({ x, id: String(pick(x, 'id', 'url', 'link') || i), title: words(pick(x, 'title', 'name')), who: words(pick(x, 'authors', 'author', 'by')).replace(/ · /g, ', '), at: String(pick(x, 'published', 'date', 'at', 'found') || '').slice(0, 10), from: words(pick(x, 'source', 'from', 'site')), url: safe(pick(x, 'url', 'link', 'href')), sum: words(pick(x, 'summary', 'abstract', 'text')), idea: words(pick(x, 'hypothesis', 'idea', 'test', 'testable')), why: words(pick(x, 'relevance', 'why', 'nq')), cred: words(pick(x, 'credibility', 'cred', 'trust')), needs: words(pick(x, 'needs', 'data', 'required')), st: words(pick(x, 'status', 'state', 'replication')) })).filter(x => x.title).sort((a, b) => b.at.localeCompare(a.at)); }
let dead = false;
export default {
  id: 'inbox', title: 'Research Inbox',
  async mount(el, ctx) {
    dead = false; const root = page('inbox', 'Research Inbox', 'Ideas from outside. Each stays an unproven claim until it is tested here on NQ.'); el.append(root);
    const J = await load('inbox', ctx); if (dead) return; const P = papers(J); if (!P.length) { root.append(empty('No papers collected yet', 'The reader fills data/inbox.json from arXiv and other open sources, with links to each original.')); return; }
    const st = { v: 'new', q: '', id: null }, list = h('div.in-list', { role: 'list' }), read = h('article.in-read'), M = () => marks(), of = p => M()[p.id] || 'new', bar = h('div.ap-bar'), wrap = h('div.in-two', list, read);
    const cnt = v => P.filter(p => v === 'all' || of(p) === v).length, tabs = () => fill(bar, seg([['new', 'New', cnt('new')], ['keep', 'Worth testing', cnt('keep')], ['skip', 'Skipped', cnt('skip')], ['all', 'All', P.length]], st.v, v => { st.v = v; st.id = null; draw(); }, 'Folder'), find); const find = search('Search papers', v => { st.q = v; draw(); });
    root.append(bar, wrap, src(kind('recorded'), ` ${num(P.length)} items with their sources. Summaries are of the papers' own claims; none is a result on NQ. Your marks stay on this phone.`, J.at ? ' Collected ' + stamp(J.at) + '.' : '')); tabs();
    const mark = (p, v) => { const m = { ...M() }; const was = m[p.id]; if (was === v) delete m[p.id]; else m[p.id] = v; save(m); const V = shown(), i = V.indexOf(p); tabs(); if (st.v !== 'all' && i < 0) { const n = P.slice(P.indexOf(p) + 1).find(x => shown().includes(x)) || shown()[0]; st.id = innerWidth >= 900 && n ? n.id : null; } draw(); };
    const shown = () => P.filter(p => (st.v === 'all' || of(p) === st.v) && (!st.q || (p.title + p.who + p.sum + p.from).toLowerCase().includes(st.q)));
    function draw() {
      const V = shown(), cur = P.find(p => p.id === st.id) || (innerWidth >= 900 ? V[0] : null); wrap.toggleAttribute('data-open', !!st.id);
      fill(list, ...(V.length ? V.map(p => h('button.in-row', { type: 'button', role: 'listitem', 'aria-current': cur === p ? 'true' : null, 'data-m': of(p), onclick: () => { st.id = p.id; draw(); if (innerWidth < 900) wrap.scrollIntoView({ block: 'start' }); } }, h('small', h('span', p.from || 'source not named'), h('time', p.at ? day(p.at) : '')), h('b', p.title), h('span', p.idea || p.sum))) : [h('p.ap-none', st.q ? 'Nothing matches that.' : st.v === 'new' ? 'All read. New papers arrive with the next run.' : 'Nothing in this folder.')]));
      if (!cur) { fill(read); return; } const row = (t, v) => v && h('section', h('h3', t), h('p', v)), b = (v, t) => h('button.ap-btn', { type: 'button', 'aria-pressed': String(of(cur) === v), onclick: () => mark(cur, v) }, t);
      fill(read, h('button.ap-btn.in-back', { type: 'button', onclick: () => { st.id = null; draw(); } }, '‹ All papers'), h('p.in-meta', [cur.from, cur.at && day(cur.at), cur.st && status(cur.st)].filter(Boolean).map(x => h('span', x))), h('h2', cur.title), cur.who && h('p.dim', cur.who.length > 160 ? cur.who.slice(0, 158) + '…' : cur.who), h('div.ap-bar', b('keep', 'Worth testing'), b('skip', 'Skip'), cur.url && h('a.ap-btn', { href: cur.url, target: '_blank', rel: 'noopener noreferrer' }, 'Open the original ↗')),
        cur.idea && h('blockquote', h('small', 'What we could test on NQ'), cur.idea), row('What it claims', cur.sum), row('Why it may matter for NQ', cur.why), row('How far to trust it', cur.cred), row('Data it needs', cur.needs), cur.idea && h('button.ap-btn.go', { type: 'button', onclick: () => ctx.ask(cur.idea) }, 'Ask the analyst to test it'));
    }
    draw();
  },
  unmount() { dead = true; }
};
