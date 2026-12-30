// FRIDAY's trading screen: the whole operation -> a bot -> an account -> one trade, step by step. It only asks the core's read tools; there is no button here that trades.
const CSS = `
.fr { --k: var(--ink, #eef0f3); --k2: var(--ink2, #b2b9c6); --l: var(--line, #2a2d31); --blue: var(--a, #4baff1); --g: var(--good, #77db89); --r: var(--bad, #ff7070); --w: var(--warn, #ffb15c); --f: var(--fill, #15171d); color: var(--k); font-size: 16px; line-height: 1.5; font-variant-numeric: tabular-nums; }
.fr h2 { font-size: clamp(24px, 2.4vw, 32px); line-height: 1.15; letter-spacing: -.02em; font-weight: 600; margin: 0 0 8px; color: var(--k); text-wrap: balance; } .fr h3 { font-size: 15px; font-weight: 600; color: var(--k2); margin: 32px 0 4px; } .fr p { margin: 0 0 8px; max-width: 68ch; text-wrap: pretty; } .fr small { font-size: 15px; color: var(--k2); display: block; }
.fr button, .fr select, .fr input { font: inherit; color: inherit; } .fr .b { min-height: 44px; padding: 0 18px; border: 1px solid var(--l); border-radius: 22px; background: none; font-weight: 600; font-size: 15px; cursor: pointer; } .fr .b:hover { border-color: var(--blue); } .fr .b[disabled] { opacity: .5; } .fr :focus-visible { outline: 2px solid var(--blue); outline-offset: 2px; }
.fr .bar1 { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 14px 0 0; } .fr .back { padding: 0; border: 0; background: none; min-height: 44px; font-weight: 600; color: var(--blue); cursor: pointer; }
.fr .r { display: grid; grid-template-columns: 14px minmax(0, 1fr) auto; gap: 2px 12px; width: 100%; text-align: left; background: none; border: 0; border-top: 1px solid var(--l); padding: 14px 0; min-height: 44px; overflow-wrap: anywhere; } .fr button.r { cursor: pointer; } .fr button.r:hover b { color: var(--blue); } .fr .r b { font-weight: 600; } .fr .r > * { grid-column: 2; } .fr .r > i { grid-column: 1; grid-row: 1; width: 10px; height: 10px; border-radius: 5px; margin-top: 7px; background: var(--k2); } .fr .r > em { grid-column: 3; grid-row: 1; font-style: normal; color: var(--k2); font-size: 15px; white-space: nowrap; }
.fr i.bad { background: var(--r) !important; } .fr i.warn { background: var(--w) !important; } .fr i.ok { background: var(--g) !important; } .fr i.unknown { background: none !important; border: 2px solid var(--k2); box-sizing: border-box; }
.fr .next { border-left: 3px solid var(--blue); padding: 2px 0 2px 18px; margin-top: 26px; } .fr .next h3 { margin-top: 0; } .fr .next b { font-size: 19px; }
.fr .r.n { grid-template-columns: 0 minmax(0, 1fr) auto; column-gap: 0; } .fr .r.n > em { padding-left: 12px; } .fr .r.n > i { display: none; }
.fr summary { min-height: 44px; display: flex; align-items: center; cursor: pointer; font-weight: 600; color: var(--blue); } .fr details { margin-top: 20px; }
.fr dl { margin: 18px 0 0; } .fr dt { font-size: 15px; font-weight: 600; color: var(--k2); margin-top: 16px; } .fr dd { margin: 2px 0 0; max-width: 68ch; }
.fr table { border-collapse: collapse; width: 100%; } .fr th, .fr td { text-align: right; padding: 10px 0 10px 14px; border-top: 1px solid var(--l); font-weight: 400; } .fr th { color: var(--k2); font-size: 15px; border: 0; } .fr th:first-child, .fr td:first-child { text-align: left; padding-left: 0; } .fr .no { color: var(--r); } .fr .yes { color: var(--g); }
.fr select, .fr input { height: 44px; border-radius: 22px; border: 1px solid var(--l); background: var(--f); padding: 0 16px; max-width: 100%; } .fr select option { color: #111; background: #fff; } .fr label { display: block; } .fr label small { margin-bottom: 4px; }
html[data-scheme="light"] .fr input, html[data-theme="light"] .fr input { color-scheme: light; } html[data-scheme="dark"] .fr input, html[data-theme="dark"] .fr input { color-scheme: dark; }
@media (max-width: 480px) { .fr .r.n > em { padding-left: 0; } .fr .r { grid-template-columns: 14px minmax(0, 1fr); } .fr .r > em { grid-column: 2; grid-row: auto; } .fr th, .fr td { padding-left: 8px; } }`;
const LV = { bad: 'wrong', warn: 'look at this', unknown: 'not clear', ok: 'fine' };
const el = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids.filter((k) => k != null && k !== '')); return e; };
const up = (s) => s ? s[0].toUpperCase() + s.slice(1) : '', many = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`, day = (s) => new Date(s + 'T12:00').toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' });
const usd = (x, sign = true) => (x == null ? '' : (x < 0 ? '-$' : sign ? '+$' : '$') + Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
const ago = (t) => { const s = Date.now() / 1000 - t; return s < 90 ? 'just now' : s < 5400 ? `${Math.round(s / 60)} minutes ago` : s < 172800 ? `${Math.round(s / 3600)} hours ago` : `${Math.round(s / 86400)} days ago`; };

export function mount(root, api) {
  if (!document.getElementById('fr-css')) { const s = el('style'); s.id = 'fr-css'; s.textContent = CSS; document.head.append(s); }
  const box = el('div', 'fr'); root.replaceChildren(box); let H = null, turn = 0; const trail = [];
  const row = (level, title, small, right, go) => { const r = el(go ? 'button' : 'div', level ? 'r' : 'r n', el('i', level), el('b', '', title), small && el('small', '', small), right && el('em', '', right)); if (go) { r.type = 'button'; r.onclick = go; } r.firstChild.title = LV[level] || ''; return r; };
  const btn = (t, go) => { const b = el('button', 'b', t); b.type = 'button'; b.onclick = async () => { b.disabled = true; try { await go(); } finally { b.disabled = false; } }; return b; };
  const list = (t, rows, none) => [el('h3', '', t), ...(rows.length ? rows : [el('p', '', el('small', '', none))])];
  const fold = (t, rows) => el('details', '', el('summary', '', t), ...rows);
  const facts = (d) => el('dl', '', ...d.filter(([, v]) => v && v.length).flatMap(([k, v]) => [el('dt', '', k), ...[].concat(v).map((x) => el('dd', '', x))]));
  const run = async (tool, args) => { const r = await api.run(tool, args || {}); if (!r || r.ok === false) throw Error((r && r.say) || 'No answer from this computer.'); return r; };
  // one page at a time; a slow answer for a page he already left is dropped
  async function open(page, ...args) { trail.push([page, args]); await draw(); box.querySelector('.back')?.focus({ preventScroll: true }); }
  async function draw() {
    const [page, args] = trail[trail.length - 1] || [home, []], me = ++turn; let kids;
    try { kids = await page(...args); } catch (e) { kids = [el('p', '', e.message), btn('Check trading', check)]; }
    if (me !== turn) return;
    if (trail.length) { const b = el('button', 'back', '← Back'); b.type = 'button'; b.onclick = () => { trail.pop(); draw(); }; kids.unshift(b); }
    box.replaceChildren(...kids);
  }
  async function check() { try { H = await run('friday_check'); } catch (e) { H = null; box.replaceChildren(el('p', '', e.message), btn('Try again', check)); return; } trail.length = 0; await draw(); }

  async function home() {
    H = await run('friday_health').catch(() => run('friday_check')); if (H.old) H = await run('friday_check');
    const n = H.open.length, X = (await run('friday_experiments')).items, fix = H.open.filter((r) => r.status === 'repair ready');
    return [el('h2', '', H.level === 'ok' ? 'No fault on record.' : `${H.bots.filter((b) => b.level === 'bad').length} bots have something wrong.`),
      el('p', '', `${n} open incident${n === 1 ? '' : 's'}, ${fix.length} with a repair ready. ${H.off ? `Trading is off until ${day(H.off.until)}${H.off.keepalive ? ', keep-alive only' : ''}.` : ''}`), el('small', '', `Records read ${ago(H.read.at)}. The newest one is ${ago(H.read.last)}.`), el('div', 'bar1', btn('Check again', check)),
      ...(H.next ? [el('div', 'next', el('h3', '', 'Look at this first'), el('b', '', H.next.title), el('p', '', H.next.next || H.next.say), btn('Open it', () => open(incident, H.next.id)))] : []),
      ...list('Bots', H.bots.map((b) => row(b.level, b.name, up(b.state), b.health, () => open(bot, b.name)))),
      ...list('Open incidents', H.open.map((r) => row(r.level, r.title, [up(r.layer), r.accts.join(', ')].filter(Boolean).join(' · '), r.status === 'repair ready' ? 'Repair ready' : r.usd ? `up to ${usd(r.usd, false)}` : '', () => open(incident, r.id))), 'Nothing is open.'),
      ...list('Did the repair help?', X.map((x) => row({ accepted: 'ok', rejected: 'bad' }[x.verdict] || 'unknown', up(x.title), up(x.why), up(x.verdict), () => open(experiment, x.id))), 'No experiment yet.'),
      ...list('Try it in simulation', [replay()])];
  }
  async function bot(name) {
    const b = H.bots.find((x) => x.name === name), mine = H.open.filter((r) => b.incidents.includes(r.id));
    return [el('h2', '', b.name), el('p', '', b.what), facts([['Now', up(b.state)], ['Money', up(b.money)], ['Runs on', b.runs_on], ['Where its numbers come from', b.record], ['Where it can go wrong', b.breaks]]),
      ...list('Accounts', b.accts.map((a) => row('', a.name, '', 'Trades', () => open(account, a.key))), 'No account with records here.'), ...list('Open incidents', mine.map((r) => row(r.level, r.title, r.layer, '', () => open(incident, r.id))), 'None.')];
  }
  async function account(key) {
    const a = await run('friday_account', { acct: key }), off = (r) => r.own != null && r.booked != null && Math.abs(r.own - r.booked) > 5;
    return [el('h2', '', a.name), el('p', '', `${a.trades} trades on record, booked ${usd(a.booked)}.${a.balance != null ? ` The broker's balance was ${usd(a.balance, false)} on ${a.balance_when}.` : ''}`), el('small', '', 'A trade that is not in the record is not in this list. Red: the bot booked more than $5 away from the account’s own numbers.'),
      ...list('By strategy', Object.entries(a.by_strategy).map(([s, v]) => row('', s, many(v.trades, 'trade'), usd(v.booked)))),
      ...list('Trades', a.rows.map((r) => row(!r.traded ? 'unknown' : off(r) ? 'bad' : r.own == null ? 'unknown' : 'ok', `${r.strategy} ${r.side || ''}`, `${r.when}${r.traded ? r.basis === 'bracket' ? `. Own numbers ${usd(r.own)}, exit fill not on record` : r.own != null ? `. Own fills ${usd(r.own)}` : `. ${up(r.why)}` : `. Not traded: ${r.why}`}`, r.booked != null ? usd(r.booked) : '', () => open(trace, key, r.decision))), 'None.')];
  }
  async function trace(acct, decision) {
    const t = await run('friday_trace', { acct, decision });
    return [el('h2', '', t.wrong ? `It went wrong at ${t.wrong.layer}.` : 'Every step on record fits.'), el('p', '', t.acct), ...t.steps.map((s) => row(s.ok === false ? 'bad' : s.ok ? 'ok' : 'unknown', s.layer[0].toUpperCase() + s.layer.slice(1), s.say, s === t.steps.find((x) => x.ok === false) ? 'First wrong step' : s.ok == null ? 'Open' : ''))];
  }
  async function incident(id) {
    const d = await run('friday_incident', { id }), r = d.incident;
    return [el('h2', '', r.title), el('p', '', r.say), el('small', '', [up(r.status), r.layer, r.accts.join(', '), r.times > 1 ? `${r.times} findings` : ''].filter(Boolean).join(' · ')),
      facts([['Where it first went wrong', r.first_wrong], ['Proof', r.proof], ['What it does', r.impact], ['Part of the system', r.component], ['Repair', r.repair], ['Repair file and its test', r.patch && [r.patch, r.test]], ['Still open', r.unresolved], ['Next', r.next], ['Why it was closed', r.closed_why]]),
      ...(r.findings && r.findings.length > 1 ? [fold(`All ${r.findings.length} findings`, r.findings.map((f) => row(f.level, f.say, f.fix, '')))] : []),
      ...(d.experiments.length ? list('Did the repair help?', d.experiments.map((x) => row({ accepted: 'ok', rejected: 'bad' }[x.verdict] || 'unknown', up(x.title), up(x.why), up(x.verdict), () => open(experiment, x.id)))) : []),
      ...list('Earlier cases like it', d.alike.map((x) => row('', x.title, x.repair || x.say, x.day || x.status, () => open(incident, x.id))), 'None on file.'),
      ...(d.evidence.length ? [fold(`Evidence, ${many(d.evidence.length, 'record')}`, d.evidence.map((e) => row('', up(`${e.type}${e.acct ? ', ' + e.acct : ''}`), `${e.when}. ${Object.entries(e.data).filter(([, v]) => v != null && typeof v !== 'object' && v !== '').map(([k, v]) => `${k.replaceAll('_', ' ')} ${v}`).join(', ')}. From ${e.source}`)))] : [el('p', '', el('small', '', 'This case comes from the old incident list, without records.'))])];
  }
  async function experiment(id) {
    const x = (await run('friday_experiments')).items.find((e) => e.id === id), T = (t, o) => [el('h3', '', t), el('table', '', el('tr', '', el('th', '', ''), el('th', '', 'Cases'), el('th', '', 'Before'), el('th', '', 'After')), ...Object.entries(o || {}).map(([k, v]) => el('tr', '', el('td', '', k), el('td', '', v.cases), el('td', '', usd(v.old, false)), el('td', v.new > v.old + 0.01 ? 'no' : v.new < v.old - 0.01 ? 'yes' : '', usd(v.new, false)))))];
    return [el('h2', '', `${up(x.title)}: ${x.verdict}`), el('p', '', up(x.why)), facts([['Idea', x.hypothesis], ['Compared with', x.baseline], ['Measured by', x.metric], ['It fails if', x.fails_if], ['Live', x.live]]), ...(x.cases ? [...T('By market, dollars off', x.by_market), ...T('By account', x.by_account), ...T('By strategy', x.by_strategy)] : [])];
  }
  function replay() {
    const date = el('input'), sel = el('select'), out = el('div'); date.type = 'date'; date.max = H.read.bars || ''; date.value = '2026-12-22' < date.max ? '2026-12-22' : date.max;
    for (const [v, t] of [['none', 'Nothing goes wrong'], ['feed', 'The price feed drops'], ['link', 'One account loses the broker'], ['restart', 'The bot restarts'], ['twice', 'A fill comes in twice'], ['part', 'An entry fills in two parts'], ['slip', 'One account fills worse']]) { const o = el('option', '', t); o.value = v; sel.append(o); } sel.value = 'slip';
    const go = async () => { out.replaceChildren(el('p', '', 'Running.')); try { const r = await run('friday_replay', { day: date.value, fault: sel.value, booking: 'as today' });
      out.replaceChildren(el('p', '', r.say.split('\n')[0]), ...r.accounts.map((a) => row('', a.acct, `Fees ${usd(a.fees, false)}, still held ${a.held}`, usd(a.usd))), ...r.findings.map((f) => row(f.level, f.say, `Affects ${f.bots.join(', ') || 'nobody'}`)), ...r.blocked.map((b) => row('ok', `Entry held back on ${b.acct}`, b.why))); } catch (e) { out.replaceChildren(el('p', '', e.message)); } };
    return el('div', '', el('p', '', el('small', '', 'Two simulated accounts, our own price bars, the real rules of LIT and ATLAS and one sample strategy. No order can leave from here.')), el('div', 'bar1', el('label', '', el('small', '', 'Day'), date), el('label', '', el('small', '', 'What goes wrong'), sel), btn('Replay', go)), out);
  }
  box.append(el('p', '', 'Reading the records.'));
  return draw();
}
