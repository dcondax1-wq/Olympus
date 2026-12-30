/* The clean-up: choose folders, see every move first, say yes to one batch, undo. Nothing here moves a file by itself: each move waits for the owner's yes. */
import { CSS, h } from './today.js';
const mb = (n) => (n >= 1e9 ? `${(n / 1e9).toFixed(1)} GB` : n >= 1e6 ? `${Math.round(n / 1e6)} MB` : `${Math.max(1, Math.round(n / 1e3))} KB`), name = (p) => p.split('/').pop(), dir = (p) => p.split('/').slice(0, -1).join('/');

export function mount(el, api) {
  const say = h('p', { 'aria-live': 'polite' }), folders = h('section'), plan = h('section'), past = h('section');
  const run = async (b, tool, args, then) => { if (b) b.disabled = true; const r = await api.run(tool, args); if (b) b.disabled = false; say.textContent = r.kind === 'waiting' ? `${r.say}. Say yes, then press Refresh.` : r.say; if (r.ok && then) await then(r); return r; };
  const btn = (text, on, label) => h('button', { onclick: (e) => on(e.currentTarget), 'aria-label': label }, text);
  const batch = (p) => (b) => h('details', {}, h('summary', {}, `${b.name}: ${b.count}, ${mb(b.size)}`), h('p', {}, b.why), h('p', {}, `Risk: ${b.risk}`), h('ul', {}, b.items.slice(0, 200).map((i) => h('li', {}, h('div', {}, name(i.from), h('small', {}, `${i.why} · ${mb(i.size)}`), h('small', {}, `From ${dir(i.from)}`), h('small', {}, `To ${i.to}`))))),
    b.count > 200 && h('p', {}, `And ${b.count - 200} more of the same kind.`), h('div', { class: 'row' }, btn(`Move these ${b.count}`, (x) => run(x, 'clean_run', { plan: p.id, batch: b.n, stamp: b.stamp }, draw), `Move these ${b.count}: ${b.name}`)));
  const show = ({ plan: p }) => plan.replaceChildren(h('h2', {}, 'What would move'), h('p', {}, `Extra copies and old installers: ${mb(p.extra)}. They go to the archive; the space is free only if you empty it yourself later.`), h('p', {}, `Only sorted, no space won: ${mb(p.sorted)}.`), ...p.batches.map(batch(p)),
    h('details', {}, h('summary', {}, `Stays where it is (${p.left.length})`), h('ul', {}, p.left.slice(0, 200).map(([f, why]) => h('li', {}, h('div', {}, name(f), h('small', {}, why))))), h('ul', {}, p.folders.flatMap((f) => Object.entries(f.left).map(([why, n]) => h('li', {}, h('div', {}, `${name(f.folder)}: ${n}`, h('small', {}, why))))))), p.unread > 0 && h('p', {}, `${p.unread} big files were not compared, there was no time.`));
  async function draw() {
    const [f, r] = await Promise.all([api.run('clean_folders', {}), api.run('clean_history', {})]); if (!f.ok) { say.textContent = f.say; return; }
    const add = (p) => (x) => run(x, 'clean_folder_add', { path: p }, draw), own = h('input', { name: 'p', 'aria-label': 'Another folder', placeholder: '~/Documents/Work' });
    folders.replaceChildren(h('h2', {}, 'Folders I may look in'), h('ul', {}, f.folders.map((p) => h('li', {}, h('div', {}, p), btn('Remove', (x) => run(x, 'clean_folder_remove', { path: p }, draw), `Remove ${p}`)))), h('div', { class: 'row' }, f.suggest.map((p) => btn(`Add ${name(p)}`, add(p)))),
      h('form', { class: 'row', onsubmit: (e) => { e.preventDefault(); if (own.value.trim()) add(own.value.trim())(e.target.querySelector('button')); } }, own, h('button', {}, 'Add')), h('div', { class: 'row' }, f.folders.length > 0 && btn('Show me what would move', (x) => { say.textContent = 'Looking. This can take a minute.'; return run(x, 'clean_preview', {}, show); }), btn('Refresh', draw)));
    if (r.ok) past.replaceChildren(h('h2', {}, 'Done so far'), r.runs.length ? h('ul', {}, r.runs.map((x) => h('li', {}, h('div', {}, x.name, h('small', {}, [`${x.moved} moved`, x.back && `${x.back} back`, x.todo && `${x.todo} not done`, x.left.length && `${x.left.length} left alone`].filter(Boolean).join(' · ')), ...x.left.slice(0, 20).map(([p, why]) => h('small', {}, `${name(p)}: ${why}`))), x.moved > 0 && btn('Undo', (b) => run(b, 'clean_undo', { run: x.run }, draw), `Undo: ${x.name}`)))) : h('p', {}, 'Nothing yet.'));
  }
  el.replaceChildren(h('div', { class: 'org' }, h('style', {}, CSS), h('p', {}, 'Nothing is deleted. You see every move first, and undo brings it all back.'), say, folders, plan, past)); return draw();
}
