/* AETHER brain, part 1: answers worked out from the owner's own Olympus data (the same live model every Olympus screen uses,
 * renaissance/ren-live.js). Free, instant, no AI service. Pure functions (tests run them in node).
 * Rules (AETHER spec section 4): numbers come from the records, never invented; each answer names its sources and how old they are;
 * sim/eval profit is never called money; anything the data cannot answer returns null and goes to Claude (part 2, in aether.js),
 * on the owner's own Claude plan, with this same data attached. */

const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const arr = (x) => (Array.isArray(x) ? x : []);
const cut = (s, n) => { s = String(s || ''); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };
const clean = (t) => String(t || '').replace(/\s*\(.*\)$/, '');

/** which kind of question this is (null = not one the data answers directly) */
export function route(q) {
  const x = String(q || '').toLowerCase();
  if (!x.trim()) return null;
  /* advice, reasons and anything open-ended go to Claude (with the data attached): the records state facts, they do not judge */
  if (/^(should|would|could|why|explain|what if|is it|compare|help me|can you|teach|write|plan|which|tell me about|give me (ideas|a plan))\b/.test(x.trim())) return null;
  if (/(needs?|need) (my |me|attention)|attention|what should i do|priorit|to.?do|what.*today\b.*(do|need)/.test(x)) return 'attention';
  if (/brief|briefing|summary|catch me up|how are (we|things)|status report|overview|what.?s (up|new|happening)/.test(x)) return 'brief';
  if (/payout|withdraw|cash out|first pay/.test(x) || /atlas.*(close|far|away|left)/.test(x)) return 'payout';
  if (/calendar|news|fed\b|fomc|cpi|nfp|jobs report|event|this week|economic/.test(x)) return 'week';
  if (/machine|health|server|ninja|feed|bars|armed|connected|telemetry|uptime/.test(x)) return 'machine';
  if (/decision|decide|approve|waiting on me|card/.test(x)) return 'decisions';
  if (/account|balance|pass(ing)?\b|eval|drawdown|room\b/.test(x)) return 'accounts';
  if (/money|spent|paid|expense|\bnet\b|earn|income|cash|cost/.test(x)) return 'money';
  if (/\bbot\b|bots|running|\bdown\b|\bpc\b|restart|online|offline|\bon\b\??$/.test(x)) return 'bot';
  if (/trade|position|p&l|pnl|profit today|today/.test(x)) return 'trades';
  return null;
}

/** where an answer's facts came from, with their age */
function src(m, R, which) {
  const at = (t) => (t ? `${R.et(t).hm} ET` : 'time unknown');
  const S = {
    pc: `PC report · ${m.pc && m.pc.heardT ? at(m.pc.heardT) + ` (${R.ago(m.now - m.pc.heardT)})` : 'not heard yet'}`,
    money: 'Money ledger (money/truth.json)',
    dec: 'Decision cards (business/decisions.json)',
    news: "The bot's news calendar (nq/news_week.json)",
    bars: m.nq && m.nq.live ? `NQ bars from the PC · last ${at(m.nq.lastT)}` : 'NQ price from the PC report',
  };
  return which.map((k) => S[k]).filter(Boolean);
}

/** the answer for one question: { text, kind, sources } or null when the data cannot answer it */
export function answer(q, m, R, names) {
  const kind = route(q);
  if (!kind) return null;
  if (!m || !m.pc) return { kind, text: 'Your Olympus data is still loading. Ask again in a few seconds.', sources: [] };
  const bot = (names && names.bot) || 'Zlarior';
  const down = m.pc.state === 'down' && !m.pc.planned;   // 12-18: a planned PC-off day (pc_off.json) is no 'Heads up' alarm and no restart advice
  const pcLine = down ? ` Heads up: ${m.pc.label}. At the PC, double-click BOTS_BACK.bat.` : '';
  const out = (text, which) => ({ kind, text, sources: src(m, R, which) });
  if (kind === 'attention') {
    const P = arr(R.priorities(m));
    if (!P.length) return out('Nothing needs you right now. ' + (m.headline || ''), ['pc', 'dec', 'news']);
    return out(P.map((p, i) => `${i + 1}. ${p.text} (${p.due})`).join(' '), ['pc', 'money', 'dec']);
  }
  if (kind === 'brief') {
    const B = arr(R.brief(m)).map((b) => b.t);
    return out([m.headline, ...B].filter(Boolean).join(' '), ['pc', 'news', 'bars']);
  }
  if (kind === 'trades') {
    const T = arr(m.trades), open = T.filter((x) => x.open), t = T[0];
    const who = (x) => (x.bot === 'lit' ? bot : x.who);
    return out((open.length ? `${open.length} trade${open.length === 1 ? ' is' : 's are'} open right now.` : `No open trade. Today across your accounts: ${m.today ? m.today.text : '-'}.`)
      + (t ? ` The last one was ${who(t)} ${t.side} on ${t.when}, ${t.open ? 'still open' : R.usd(t.usd, true)}.` : ' No trades in the PC report yet.') + pcLine, ['pc']);
  }
  if (kind === 'payout') {
    const a = m.atlas;
    if (!a || a.balance == null) return out('No ATLAS numbers in the PC report yet.', ['pc']);
    return out(a.toGo > 0
      ? `ATLAS shows ${R.usd0(a.balance)} (MFFU counts a sim-funded account from $0). The first payout ($250) unlocks at $1,350, so it is ${R.usd0(a.toGo)} away. After that, the most a 25K can ask is $1,000 at $2,100.`
      : `ATLAS is at ${R.usd0(a.balance)}: you can ask MFFU for the first payout ($250) now.`, ['pc']);
  }
  if (kind === 'week') {
    const E = arr(m.events);
    return out(E.length ? E.slice(0, 5).map((e) => `${clean(e.title)} ${e.dayLc || e.dayWord || ''} ${e.at || ''}`.replace(/\s+/g, ' ').trim()).join('. ') + '. The bots stand aside around high-impact news.'
      : 'Nothing high-impact on the calendar this week.', ['news']);
  }
  if (kind === 'accounts') {
    const A = arr(m.accounts);
    if (!A.length) return out('Accounts appear when the PC reports.', ['pc']);
    return out(A.map((a) => `${a.bot === 'lit' ? String(a.name).replace(/^Zlarior/, bot) : a.name} ${R.usd0(a.balance)}${a.toGo != null ? ', ' + R.usd0(a.toGo) + ' ' + a.goalWord : ''}`).join('. ') + '.', ['pc']);
  }
  if (kind === 'money') {
    const M = m.money || {};
    if (M.paid == null && M.spent == null) return out('The money ledger has not loaded yet.', ['money']);
    return out(`Real money so far: paid ${R.usd(M.paid)}, spent ${R.usd(M.spent)}, net ${R.usd(M.net)}. Eval and sim profit (${R.usd(M.sim, true)}) is not money until MFFU pays it out.`
      + (M.drafts && M.drafts.n ? ` ${M.drafts.n} draft expense${M.drafts.n === 1 ? '' : 's'} (${R.usd(M.drafts.total)}) wait for your OK.` : ''), ['money']);
  }
  if (kind === 'bot') {
    return out(`${bot}: ${m.pc.label}. ` + (m.pc.planned && m.pc.state === 'down' ? 'Off today on purpose: the bots are not trading, no alarm.' : down ? 'At the PC, double-click BOTS_BACK.bat (Telegram /restart only reaches a running server). Then type your live phrase for the eval yourself.' : (m.pc.modelState || m.pc.sub || '')), ['pc']);
  }
  if (kind === 'machine') {
    const o = m.ops || {};
    return out(o.has ? `${o.text}.` : 'No PC report yet, so the machine state is unknown.', ['pc']);
  }
  if (kind === 'decisions') {
    const D = m.decisions || { n: 0, top: [] };
    return out(D.n ? `${D.n} decision${D.n === 1 ? '' : 's'} wait for you. ` + arr(D.top).slice(0, 3).map((d, i) => `${i + 1}. ${cut(d.q, 110)}`).join(' ') : 'No decisions are waiting for you.', ['dec']);
  }
  return null;
}

/** everything AETHER knows right now, as plain facts with sources, for Claude to answer open questions from (no ids, no secrets) */
export function packet(m, R, names) {
  if (!m || !m.pc) return 'Olympus data: not loaded yet.';
  const bot = (names && names.bot) || 'Zlarior';
  const L = [];
  const at = (t) => (t ? `${R.et(t).md} ${R.et(t).hm} ET` : 'unknown');
  L.push(`Olympus live data as of ${at(m.now)} (sources: the trading PC's report heard ${m.pc.heardT ? R.ago(m.now - m.pc.heardT) : 'never'}, money/truth.json, business/decisions.json, nq/news_week.json).`);
  L.push(`Bot status: ${m.pc.label}. ${m.pc.sub || ''} Machine: ${(m.ops && m.ops.text) || 'unknown'}.`);
  if (m.nq && m.nq.price != null) L.push(`NQ futures price: ${m.nq.price}.`);
  for (const a of arr(m.accounts)) L.push(`Account ${a.bot === 'lit' ? String(a.name).replace(/^Zlarior/, bot) : a.name} (${a.kind}): balance ${R.usd0(a.balance)}, profit ${R.usd0(a.profit, true)}${a.toGo != null ? ', ' + R.usd0(a.toGo) + ' ' + a.goalWord : ''}${a.room != null ? ', drawdown room ' + R.usd0(a.room) : ''}${a.today != null ? ', today ' + R.usd(a.today, true) : ''}.`);
  for (const t of arr(m.trades).slice(0, 6)) L.push(`Trade: ${t.bot === 'lit' ? bot : t.who} ${t.side}${t.qty ? ' ' + t.qty : ''} ${t.when}, ${t.open ? 'open' : R.usd(t.usd, true)} (${t.how}).`);
  const M = m.money || {};
  L.push(`Real money: paid out ${R.usd(M.paid)}, spent ${R.usd(M.spent)}, net ${R.usd(M.net)}; eval/sim profit ${R.usd(M.sim, true)} (not real money until paid out).`);
  for (const e of arr(m.events).slice(0, 8)) L.push(`Event: ${e.title} ${e.dayWord || ''} ${e.at || ''}.`);
  const D = m.decisions || { n: 0, top: [] };
  L.push(`Open decisions: ${D.n}.` + arr(D.top).map((d) => ` "${cut(d.q, 160)}"`).join(''));
  L.push('Account rules: MFFU sim-funded accounts start at $0; ATLAS (25K funded) first payout $250 at $1,350, then up to $1,000 at $2,100, at most 5 sim payouts. The bot trades on paper/eval accounts the owner arms himself; AETHER never places trades.');
  return L.join('\n');
}

/* -------- the Olympus docs (rules, plans, strategy, agency, how things work), embedded in the Claude-app build of AETHER.
   know = [{d: doc path, h: heading, x: text}]. Plain keyword search with rarer words weighted higher; no network, no guessing. */
const STOP = new Set('the and for with that this what when where which who how why are was were you your our his her its can could should would will from into about have has had not but all any one get got does did out just than then them they there their more most much many some also only very'.split(' '));
const words = (s) => (String(s || '').toLowerCase().match(/[a-z0-9$][a-z0-9$.%-]*[a-z0-9%]|[a-z0-9]/g) || []).filter((w) => w.length > 2 && !STOP.has(w));
export function searchKnow(query, know, n = 6) {
  const q = [...new Set(words(query))]; know = arr(know);
  if (!q.length || !know.length) return [];
  const df = {}; const low = know.map((s) => ({ h: String(s.h || '').toLowerCase(), x: String(s.x || '').toLowerCase() }));
  for (const w of q) df[w] = low.reduce((c, s) => c + (s.h.includes(w) || s.x.includes(w) ? 1 : 0), 0);
  const scored = know.map((s, i) => {
    let score = 0, hits = 0;
    for (const w of q) {
      if (!df[w]) continue;
      const idf = Math.log(1 + know.length / df[w]);
      const inH = low[i].h.includes(w) ? 1 : 0, inX = Math.min(5, low[i].x.split(w).length - 1);
      if (inH || inX) hits++;
      score += idf * (inH * 3 + Math.log(1 + inX));
    }
    return { i, score: score * (hits / q.length) };
  }).filter((r) => r.score > 0).sort((a, b) => b.score - a.score).slice(0, n);
  return scored.map(({ i }) => {
    const s = know[i], x = String(s.x || ''), lx = low[i].x;
    let at = -1; for (const w of q) { const k = lx.indexOf(w); if (k >= 0 && (at < 0 || k < at)) at = k; }
    const from = Math.max(0, at - 160);
    return { doc: s.d, heading: s.h, snippet: (from ? '…' : '') + cut(x.slice(from), 700) };
  });
}
export function readKnow(doc, heading, know, max = 6000) {
  const d = String(doc || '').toLowerCase(), h = String(heading || '').toLowerCase();
  const hit = arr(know).filter((s) => String(s.d).toLowerCase().includes(d) && (!h || String(s.h).toLowerCase().includes(h)));
  if (!hit.length) return 'No such doc or section. Use search_olympus_docs first; it lists the doc paths and headings.';
  let out = ''; for (const s of hit) { const part = `## ${s.h} (${s.d})\n${s.x}\n\n`; if (out.length + part.length > max) { out += part.slice(0, Math.max(0, max - out.length)); break; } out += part; }
  return out.trim();
}
