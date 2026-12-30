// Connections: what is really connected, what works only in part, what only passed with samples, and the sign-ins still to do, the most useful first.
import { button, line } from './parts.js';
const STATE = { verified: 'Works', limited: 'Works in part', authorized: 'Signed in, not proven yet', 'needs sign-in': 'Needs a sign-in', available: 'Not set up', expired: 'The sign-in ended', error: 'Does not answer', disconnected: 'Turned off by you', sample: 'Only tried with samples' };
const GROUPS = [['live', 'Live', 'A real read worked in the last two days.'], ['limited', 'Limited', 'Works, but not fully or not proven lately.'], ['tested', 'Only tested', 'Built and tested with made-up data. Not proven with your account.'], ['off', 'Not connected', '']];
const WHERE = { both: 'Claude and Olympus', Olympus: 'Olympus' }, USE = { personal: 'Personal', business: 'My business', client: 'A client' };
const CSS = `.cn-sum{display:flex;flex-wrap:wrap;gap:8px 26px;margin-bottom:34px;font-size:17px;color:var(--ink2)}.cn-sum b{color:var(--ink);font-weight:600}.cn h2{font-size:20px;font-weight:600;margin:40px 0 2px}.cn h2+small{display:block;font-size:15px;color:var(--ink3);margin-bottom:8px}
.cn details{border-top:1px solid var(--line)}.cn summary{display:grid;grid-template-columns:16px minmax(0,1fr) auto;align-items:center;gap:2px 12px;padding:13px 0;min-height:56px;cursor:pointer;list-style:none;overflow-wrap:anywhere}.cn summary::-webkit-details-marker{display:none}.cn summary b{font-weight:500}.cn summary span{font-size:15px;color:var(--ink2);text-align:right}.cn summary small{grid-column:2/-1;font-size:15px;color:var(--ink3)}
.cn i.s{width:9px;height:9px;border-radius:5px;background:var(--ink3)}.cn i.verified{background:var(--good)}.cn i.limited,.cn i.authorized{background:var(--warn)}.cn i.expired,.cn i.error{background:var(--bad)}.cn .in{padding:2px 0 22px 28px;display:grid;gap:14px}.cn dl{display:grid;grid-template-columns:150px minmax(0,1fr);gap:8px 16px;margin:0;font-size:15px}.cn dt{color:var(--ink3)}.cn dd{margin:0;overflow-wrap:anywhere}
.cn .acts{display:flex;flex-wrap:wrap;gap:8px}.cn .btn{min-height:44px}.cn a{color:var(--ink);min-height:44px;display:inline-flex;align-items:center;font-size:15px}.cn label{display:flex;align-items:center;gap:10px;min-height:44px;font-size:15px}.cn input[type=checkbox]{width:20px;height:20px;accent-color:var(--good)}.cn input[type=text],.cn select{min-height:44px;max-width:100%;padding:0 14px;border-radius:12px;border:1px solid var(--line);background:var(--fill);color:var(--ink);font:inherit}
.cn-say{position:sticky;top:0;z-index:2;margin:0 0 20px;padding:14px 18px;border-radius:12px;background:var(--fill2);font-weight:500}.cn .row .acts{align-items:center}
@media(max-width:600px){.cn dl{grid-template-columns:1fr;gap:2px}.cn dd{margin-bottom:8px}.cn .in{padding-left:0}.cn summary span{grid-column:2/-1;text-align:left}.cn .row{grid-template-columns:1fr}.cn .row .acts{grid-column:1;grid-row:auto;margin-top:8px;flex-wrap:wrap}}`;

export function mount(el, api) {
  const h = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }, when = (t) => (t ? new Date(t * 1000).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : 'never');
  const css = h('style'); css.textContent = CSS; const say = h('p', 'cn-say'), box = h('div'), open = new Set(); say.hidden = true; say.setAttribute('role', 'status'); el.classList.add('cn'); el.replaceChildren(css, say, box);
  const tell = (r) => { say.hidden = !r.say; say.textContent = r.say || ''; }, run = async (tool, args) => { const r = await api.run(tool, args); await draw(); tell(r); return r; };
  const pick = (name, all) => { const s = h('select'); s.setAttribute('aria-label', name); for (const [v, t] of Object.entries(all)) { const o = h('option', '', t); o.value = v; s.append(o); } return s; }, text = (name) => { const i = h('input'); i.type = 'text'; i.placeholder = name; i.setAttribute('aria-label', name); return i; };
  const link = (t, to) => { const a = h('a', '', t); a.href = to; a.target = '_blank'; a.rel = 'noopener'; return a; };
  const act = (id, connect) => (connect ? run('google_open', { who: id.split(':')[1] }) : run('connection_check', { connection: id }));

  function social(r) {                                     // which account Olympus may write for: the draft follows it
    const a = text('Account name'), u = pick('Whose account', USE), c = text('Client name'), d = h('div', 'acts'); c.hidden = true; u.onchange = () => { c.hidden = u.value !== 'client'; };
    d.append(a, u, c, button('Add account', () => run('social_add', { platform: r.id, handle: a.value, use: u.value, client: u.value === 'client' ? c.value : '' }))); return d;
  }
  function one(r) {
    const d = h('details'), s = h('summary'), last = r.last_ok ? `Last real answer ${when(r.last_ok)}` : ''; d.open = open.has(r.id); d.ontoggle = () => open[d.open ? 'add' : 'delete'](r.id); d.dataset.id = r.id;
    s.append(h('i', 's ' + r.state.replace(' ', '-')), h('b', '', r.name), h('span', '', STATE[r.state])); if (r.why || last) s.append(h('small', '', [r.why, last].filter(Boolean).join(' ')));
    const box = h('div', 'in'), dl = h('dl'), acts = h('div', 'acts'), facts = [['What for', r.use], ['What it may do', r.may], ['Works in', WHERE[r.works]], ['Account', r.account], ['Claude', r.claude], ['Kept here', r.kept ? `${r.kept} records` : ''], ['Next read', r.next ? when(r.next) : ''], ['Last tries', r.runs.slice(-3).reverse().map((x) => `${when(x.at)}: ${x.say}`).join(' ')], ['Google sign-in', r.login && r.login.state !== 'ok' ? r.login.say : '']];
    for (const [k, v] of facts) if (v) dl.append(h('dt', '', k), h('dd', '', v)); box.append(dl);
    for (const [id, name] of Object.entries(r.calendars)) { const l = h('label'), i = h('input'); i.type = 'checkbox'; i.checked = !r.skip.includes(id); i.onchange = () => run('calendar_hide', { connection: r.id, calendar: id, hide: !i.checked }); l.append(i, name); box.append(l); }
    if (r.can.social) box.append(social(r));
    if (r.can.off) {
      if (r.can.connect && ['needs sign-in', 'expired', 'sample'].includes(r.state)) acts.append(button('Connect', () => act(r.id, true), 'main'));
      else { if (r.can.check) acts.append(button('Check', () => act(r.id))); if (r.can.sync) acts.append(button('Read now', () => run('connection_sync', { connection: r.id }))); }
      if (r.can.check || r.can.social) acts.append(button('Turn off', () => run('connection_stop', { connection: r.id })));
    } else acts.append(button('Turn on', () => run('connection_resume', { connection: r.id }), 'main'));
    if (r.url) acts.append(link('Access at Google', r.url));
    if (acts.children.length) box.append(acts); d.append(s, box); return d;
  }
  function files() {                                       // the way that works today: a file he exported himself
    const s = h('section'), list = h('div'); s.append(h('h2', '', 'Read a file instead'), h('small', '', 'Works today without a sign-in: export a calendar, mailbox, contact list or bank file to Downloads.'), button('Look in Downloads', async () => {
      const r = await api.run('export_list', {}); if (!r.ok || !r.files.length) { list.replaceChildren(h('p', 'none', r.say)); return; }
      list.replaceChildren(...r.files.map((f) => { const who = pick('Which side', { personal: 'Personal', agency: 'Agency' }), acc = text('Which account, like Checking'), money = f.kind === 'money'; return line(f.name, f.day, money ? acc : who, button('Read', () => run('export_read', money ? { file: f.name, account: acc.value } : { file: f.name, who: who.value }), 'main')); }));
    }), list); return s;
  }
  let extra = null, timer = 0;
  async function draw() {
    const d = await api.run('connection_list', {}); if (!d.ok) { box.replaceChildren(h('p', 'none', d.say)); return; }
    const sum = h('div', 'cn-sum'); for (const [k, t] of GROUPS) { const x = h('span'); x.append(h('b', '', d.count[k]), ' ' + t.toLowerCase()); sum.append(x); } const out = [sum];
    if (d.todo.length) { const s = h('section'); s.append(h('h2', '', 'Sign in next'), h('small', '', 'The first one opens the most.'), ...d.todo.slice(0, 5).map((t) => line(t.title, `${t.do}${t.opens.length > 1 ? ` Opens: ${t.opens.join(', ')}.` : ''}`, ...(t.connect ? [link('Open Google', 'https://console.cloud.google.com/auth/overview/personal')] : []), button(t.connect ? 'Connect' : 'Show', () => { if (t.connect) return act(t.id, true); const x = box.querySelector(`details[data-id="${t.id}"]`); x.open = true; x.scrollIntoView({ block: 'center' }); x.querySelector('summary').focus(); }, t === d.todo[0] ? 'main' : '')))); out.push(s); }
    out.push(extra = extra || files());
    for (const [k, t, about] of GROUPS) { const rows = d.rows.filter((r) => r.live === k); if (!rows.length) continue; const s = h('section'); s.append(h('h2', '', t)); if (about) s.append(h('small', '', about)); s.append(...rows.map(one)); out.push(s); }
    const s = h('section'); s.append(h('h2', '', 'Try it with samples'), h('small', '', 'Runs made-up files through the real import, twice. They stay apart from your data.'), button('Run the samples', () => run('samples_try', {}))); out.push(s);
    const y = scrollY; box.replaceChildren(...out); scrollTo(0, y);
    clearTimeout(timer); if (d.rows.some((r) => r.login && r.login.state === 'waiting')) timer = setTimeout(() => { if (el.isConnected) draw(); }, 2000);          // while Google is open in the browser
  }
  return draw().then(async () => {                         // what needs nobody's permission is checked by itself; the list waits while he types
    await api.run('connection_sync', {}); const again = () => { if (box.contains(document.activeElement)) setTimeout(again, 3000); else if (el.isConnected) return draw(); }; await again(); el.dataset.ready = '1';
  });
}
