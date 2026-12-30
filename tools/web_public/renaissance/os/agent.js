// The FRIDAY and EDITH rooms: say it, see it run, and the agent's own screen below.
import { button, line, missionRow, wait } from './parts.js?v=1';
const $ = (id) => document.getElementById(id), el = window.OS?.el || (() => document.createElement('i')), W = {
  friday: { name: 'FRIDAY', cls: 'f', hint: 'Ask about trading, accounts or money', theme: { c: '#4BAFF1', c2: '#1D6FA8', c3: '#8FD6FF', tint: '#E4F5FF' }, tab: 'Trading', group: 'Markets and money', quick: [['Check trading', 'check trading'], ['What is wrong?', 'show open incidents'], ['Morning report', 'morning report']] },
  edith: { name: 'EDITH', cls: 'e', hint: 'Ask about leads, clients, emails or sites', theme: { c: '#AEB6C4', c2: '#5A6272', c3: '#DDE3EE', tint: '#FFFFFF' }, tab: 'Agency', group: 'Agency', quick: [['Today', 'what is on today'], ['Find leads', 'find leads'], ['Drafts to read', 'show drafts']] } };
const OS = window.OS, id = OS?.agent in W ? OS.agent : 'friday', A = W[id]; document.body.classList.add(A.cls); document.title = `${A.name} · Olympus`; $('name').textContent = A.name; $('t').placeholder = A.hint;
let core = null; import('../../jarvis/core-visual.js?v=2').then((m) => { core = m.mountCore($('core'), { theme: A.theme, design: 'reactor', effects: 'high' }); }).catch(() => {});
if (!OS) { $('now').textContent = `${A.name} works on your computer. Open Olympus there.`; $('ask').hidden = true; } else {
  const key = 'os.draft.' + id; $('t').value = sessionStorage.getItem(key) || ''; $('t').oninput = () => sessionStorage.setItem(key, $('t').value);   // a half-written sentence stays
  const show = (q, r) => { const a = $('answer'); a.replaceChildren(r.say || 'Done.', el('small', '', q)); if (r.approval) { const b = el('div', 'acts'), yes = (y) => async () => { show(q, await OS.post('approve', { id: r.approval, yes: y })); }; b.append(button('Yes, do it', yes(true), 'main'), button('No', yes(false))); a.append(b); } (r.sources || []).slice(0, 5).forEach((s) => { const u = String(s.url || s); if (/^https:\/\//.test(u)) { const l = el('a', '', s.title || u); l.href = u; l.target = '_blank'; l.rel = 'noopener'; l.style.cssText = 'display:block;color:inherit;font-size:15px'; a.append(l); } }); side(); parent.DESK?.refresh(); };
  const send = async (q) => { if (!q.trim()) return; $('answer').replaceChildren('Working on it.'); core?.setState('thinking'); const r = await OS.say(q); core?.setState('idle'); show(q, r); };
  window.OSAGENT = { show, send }; $('ask').onsubmit = (e) => { e.preventDefault(); const q = $('t').value; $('t').value = ''; sessionStorage.removeItem(key); send(q); };
  for (const [t, q] of A.quick) $('quick').append(button(t, () => send(q)));
  async function side() {
    const [s, m, c] = await Promise.all([OS.get('status'), OS.get('missions'), OS.get('chat?agent=' + id)]); if (s.off) { $('now').textContent = s.say; return; }
    const mine = m.items.filter((x) => x.agent === id), w = s.waiting.filter((x) => x.agent === id), run = s.agents[id].open, box = document.createDocumentFragment();
    $('now').textContent = s.stopped ? 'Everything is stopped.' : (w.length ? `${w.length} thing${w.length > 1 ? 's need' : ' needs'} your yes. ` : '') + (run ? `${run} mission${run > 1 ? 's' : ''} running.` : w.length ? '' : s.agents[id].last || 'Ready.');
    const part = (t, rows, none) => { box.append(el('h2', '', t)); rows.length ? box.append(...rows) : none && box.append(el('p', 'none', none)); };
    if (w.length) part('Needs you', w.map((x) => wait(x, side))); part('Missions', mine.slice(0, 6).map((x) => missionRow(x, side)), 'None yet.'); part('You asked', c.items.slice(-6).reverse().map((x) => line(x.text, x.say)), 'Nothing yet.'); $('side').replaceChildren(box);
  }
  const tab = (t) => { for (const b of $('tabs').children) b.setAttribute('aria-selected', b.textContent === t); $('desk').hidden = t !== A.tab; $('tools').hidden = t === A.tab; if (t !== A.tab) tools(); };
  for (const t of [A.tab, 'Tools']) { const b = el('button', '', t); b.type = 'button'; b.setAttribute('role', 'tab'); b.onclick = () => tab(t); $('tabs').append(b); }
  const find = el('input'); find.placeholder = 'Search the tools'; find.setAttribute('aria-label', 'Search the tools'); find.oninput = () => tools(); const list = el('div'); $('tools').append(find, list);
  async function tools() { const r = await OS.get('tools?q=' + encodeURIComponent(find.value)); const mine = (x) => (x.group === A.group ? 0 : 1); list.replaceChildren(...r.items.sort((a, b) => mine(a) - mine(b)).map((x) => { const l = line(x.say, `${x.group}${x.why ? '. ' + x.why : x.level === 'ask' ? '. Asks you first' : ''}`, ...(x.state === 'ready' && !x.need.length ? [button('Run', async () => show(x.say, await OS.run(x.name)))] : [])), d = el('i', 'dot' + (x.state === 'ready' ? '' : ' off')); d.title = x.state; l.firstChild.prepend(d); return l; })); }
  tab(A.tab); side(); setInterval(() => document.hidden || side(), 5000);
  import(`./${id}.js?v=1`).then((m) => m.mount($('desk'), OS)).catch(() => { $('desk').replaceChildren(el('p', 'none', 'This screen is not on this computer yet.')); });
}
