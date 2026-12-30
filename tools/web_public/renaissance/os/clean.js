/* The clean-up: choose folders, see every move first, say yes to one batch, undo. mount(el, OS). Each move waits for the owner's yes, shown right under its list. */
import { button, line } from './parts.js?v=1';
import { box, field, p } from './today.js?v=2';
const mb = (n) => (n >= 1e9 ? `${(n / 1e9).toFixed(1)} GB` : n >= 1e6 ? `${Math.round(n / 1e6)} MB` : `${Math.max(1, Math.round(n / 1e3))} KB`), name = (f) => f.split('/').pop(), dir = (f) => f.split('/').slice(0, -1).join('/'), short = (f) => f.replace(/^\/(Users|home)\/[^/]+/, '~');

export function mount(el, OS) {
  const say = p('Nothing is deleted. You see every move first, and undo brings it all back.'), ask = box('section'), folders = box('section'), plan = box('section'), past = box('section'); say.setAttribute('aria-live', 'polite');
  const run = async (tool, args, then, where = ask) => {
    const r = await OS.run(tool, args); say.textContent = r.say; if (r.ok) return then(r); if (!r.approval) return;
    const yes = (y) => async () => { const o = await OS.post('approve', { id: r.approval, yes: y }); where.querySelector('[data-ask]')?.remove(); say.textContent = o.say; if (o.ok && y) await then(o); };
    const row = line(r.say.replace(/^Waiting for your OK: /, '') + '?', args.path || (args.run ? 'Every file goes back to its old place.' : 'Exactly the list above. Files that changed since then stay.'), button('Yes', yes(true), 'main'), button('No', yes(false))); row.dataset.ask = 1; where.querySelector('[data-ask]')?.remove(); where.append(row); row.querySelector('button').focus();
  };
  const batch = (id) => (b) => { const d = box('details', `${b.name}: ${b.count}, ${mb(b.size)}`, p(`${b.why} Risk: ${b.risk}`), b.items.slice(0, 200).map((i) => line(name(i.from), `${i.why} · ${mb(i.size)} · from ${short(dir(i.from))} · to ${short(i.to)}`)), b.count > 200 && p(`And ${b.count - 200} more of the same kind.`)); d.append(button(`Move these ${b.count}`, () => run('clean_run', { plan: id, batch: b.n, stamp: b.stamp }, async () => { d.remove(); await draw(); }, d), 'main')); return d; };
  const show = ({ plan: x }) => plan.replaceChildren(box('section', 'What would move', p(`Extra copies and old installers: ${mb(x.extra)}. They go to the archive; the space is free only when you empty it yourself. Only sorted, no space won: ${mb(x.sorted)}.`), x.batches.map(batch(x.id)),
    box('details', `Stays where it is (${x.left.length})`, x.left.slice(0, 200).map(([f, why]) => line(name(f), why)), x.folders.flatMap((f) => Object.entries(f.left).map(([why, n]) => line(`${name(f.folder)}: ${n}`, why)))), x.unread > 0 && p(`${x.unread} big files were not compared, there was no time.`)));
  async function draw() {
    const [f, r] = await Promise.all([OS.run('clean_folders'), OS.run('clean_history')]); if (!f.ok) { say.textContent = f.say; return; }
    folders.replaceChildren(box('section', 'Folders I may look in', f.folders.map((x) => line(short(x), '', button('Remove', () => run('clean_folder_remove', { path: x }, draw)))), f.suggest.map((x) => line(name(x), 'Not looked in yet', button('Add', () => run('clean_folder_add', { path: x }, draw)))), field('Another folder', '~/Documents/Work', 'Add', (x) => run('clean_folder_add', { path: x }, draw))),
      ...(f.folders.length ? [button('Show me what would move', async () => { say.textContent = 'Looking. This can take a minute.'; await run('clean_preview', {}, show); }, 'main')] : []));
    if (r.ok) past.replaceChildren(box('section', 'Done so far', r.runs.length ? r.runs.map((x) => line(x.name, [`${x.moved} moved`, x.back && `${x.back} back`, x.todo && `${x.todo} not done`, ...x.left.slice(0, 20).map(([q, why]) => `${name(q)}: ${why}`)].filter(Boolean).join(' · '), ...(x.moved ? [button('Undo', () => run('clean_undo', { run: x.run }, draw))] : []))) : p('Nothing yet.')));
  }
  for (const s of [ask, folders, plan, past]) { s.className = 'col'; s.style.marginBottom = '34px'; }
  el.replaceChildren(say, ask, folders, plan, past); return draw();
}
