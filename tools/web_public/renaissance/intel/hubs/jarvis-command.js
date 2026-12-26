// 09 JARVIS command: his desk. One sentence on what he is doing, then three trays: waiting on you, coming up, done. The trays read this
// phone's own lists; a reminder or to-do can be finished here through JARVIS's own code, so both places always agree.
import { h, hub, ops, phone, T, ago, clock, dDay, pl, src, sec, lead, light, peek, today, dayET, href, more } from './ops-kit.js';
import { links } from './integrations.js';
import { due } from './automation.js';
let A = null; const asst = async () => A || (A = (await import(new URL('../../../jarvis/assistant.js', import.meta.url).href)).createAssistant({}));
const ran = (U) => { const l = U.jobs.filter((j) => j.runs[0] && Date.now() - T(j.runs[0]) < 1296e5 && j.id !== 'publish'); return l.length ? h('details.ox-ev', h('summary', light('ok'), h('span', `${pl(l.length, 'job')} saved their work since yesterday`)), h('div.ox-rows', l.map((j) => h('p.ox-row', h('time', clock(j.runs[0])), h('span', j.name))))) : null; };
const arr = (x) => (Array.isArray(x) ? x : []);
async function desk() {
  const a = await asst().catch(() => null), raw = phone('jarvis.assistant.v1', {}) || {}, L = links(), R = await ops('research'), U = await ops('auto'), J = await ops('jarvis');
  const todos = arr(a ? a.todos() : raw.todos), rem = arr(raw.reminders || raw.rem).filter((x) => x && !x.done && !x.fired), wait = arr(R && R.decide).filter((x) => x.st === 'open'), jobs = U ? U.jobs.filter((j) => j.when.length && j.when[0][0] !== 'land').map((j) => ({ ...j, D: due(j) })).filter((j) => j.D.next).sort((x, y) => x.D.next - y.D.next) : [];
  return { a, todos, rem, L, wait, jobs, U, J, brain: ['groq', 'gemini', 'openrouter', 'anthropic'].filter((k) => L[k]) };
}
export default hub('jarvis-command', 'JARVIS command', 'jarvis', 'desk', async (el, ctx) => {
  const d = await desk(), open = d.todos.filter((x) => !x.done), next = d.jobs[0], soon = d.rem.map((x) => ({ ...x, m: T(x.at) })).sort((a, b) => (a.m || 9e15) - (b.m || 9e15));
  const n = open.length + d.wait.length;
  el.append(lead(n ? `${pl(n, 'thing')} ${n === 1 ? 'is' : 'are'} waiting on you` : 'Nothing is waiting on you', d.brain.length ? `His brain is on: ${d.brain.map((x) => ({ groq: 'Groq', gemini: 'Gemini', openrouter: 'OpenRouter', anthropic: 'Anthropic' }[x])).join(', ')}.` : 'He answers from your own pages. Open questions need a free key, which this phone does not have yet.'));
  el.append(h('div.ox-state', [['Brain', d.brain.length ? 'ok' : 'off', d.brain.length ? 'On' : 'No key'], ['Next job', next ? 'ok' : 'none', next ? clock(next.D.next) : 'None'], ['Reminders', soon.length ? 'ok' : 'off', String(soon.length)], ['To-dos', open.length ? 'ok' : 'off', String(open.length)]].map(([a, s, b]) => h('div', light(s), h('b', b), h('span', a)))));
  const tray = h('div.ox-trays'); el.append(tray);
  const draw = async () => {
    const x = await desk(), o = x.todos.filter((t) => !t.done), done = x.todos.filter((t) => t.done);
    tray.replaceChildren(h('section', h('h3', 'Waiting on you'), x.wait.length || o.length ? h('div.ox-rows', x.wait.map((w) => h('div.ox-lim', h('b', w.q), h('p.ox-p', w.rec ? `The research leans ${w.rec}. ${w.m && !/^no/.test(w.m) ? w.m : 'No dollar figure on file'}.` : ''), h('button.ox-btn', { type: 'button', onclick: () => ctx.ask && ctx.ask('Explain this decision in plain words: ' + w.q) }, 'Ask him about it'))),
      o.map((t) => h('label.ox-check', h('input', { type: 'checkbox', onchange: async () => { x.a && x.a.handle(`${t.text} done`, `${t.text} done`.toLowerCase(), {}); A = null; draw(); } }), h('span', t.text), t.t ? h('small', ago(t.t)) : null))) : h('p.ox-none', 'Clear. Tell JARVIS "add call Sam to my to-do list" and it shows here.')),
      h('section', h('h3', 'Coming up'), h('div.ox-rows', soon.slice(0, 6).map((r) => h('p.ox-row', h('time', r.m ? (dayET(r.m) === today() ? clock(r.m) : dDay(r.m)) : 'no time'), h('span', r.text))), x.jobs.slice(0, 5).map((j) => h('p.ox-row', h('time', clock(j.D.next)), h('span', j.name, h('small', j.what)))))),
      h('section', h('h3', 'Done'), h('div.ox-rows', done.slice(0, 5).map((t) => h('p.ox-row', light('ok'), h('span', t.text))), ran(x.U))));
  };
  await draw(); el.append(src('live', 'this phone\'s JARVIS lists', Date.now()), src('recorded', 'the night jobs and open decisions', d.U.at));
  el.append(sec('What he can do for you', `${d.J.tools.length} skills`, more(d.J.tools, (t) => h('details.ox-ev', h('summary', h('span', (t.n[0].toUpperCase() + t.n.slice(1)).replace(/_/g, ' ').replace(/^Whats/, 'What\u2019s').replace(/\bolympus\b/, 'Olympus'))), h('p.ox-p', t.d)), 6), src('recorded', 'tools/web_public/jarvis', d.J.at)));
}, async (el) => { const d = await desk(), n = d.todos.filter((x) => !x.done).length + d.wait.length; peek(el, 'jarvis', n ? `${n} waiting on you` : 'Nothing waiting', d.jobs[0] ? `Next: ${d.jobs[0].name}, ${clock(d.jobs[0].D.next)}` : 'No job planned'); });
