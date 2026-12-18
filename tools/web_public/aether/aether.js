/* AETHER (2026-12-14): the intelligence behind Olympus, built to the AETHER reference package (layout locked to its three baselines).
 * Two modes, never mixed:
 *  - ?fixture=speaking|listening|idle|researching (&tab=cortex): the reference prototype's labelled demo states, for the pixel tests.
 *  - live (default): the owner's real Olympus data (renaissance/ren-live.js, the model every Olympus screen uses), real voice in and out.
 * The brain costs nothing: brain.js answers from the data on the phone; anything else goes to Claude on the owner's own Claude plan
 * (inside the Claude app through the artifact runtime's `sample`; on the website by handing the question and the data to claude.ai).
 * Nothing here places trades, changes risk, spends money or contacts anyone. Texts from data are set with textContent only. */
import { drawReticle, drawState, setLevels, node } from './core.js?v=a1';
import { answer, packet, searchKnow, readKnow } from './brain.js?v=a3';

const $ = (id) => document.getElementById(id);
const Q = new URLSearchParams(location.search);
const FIX = (Q.get('fixture') || '').toLowerCase();
const EL = { rings: $('rings'), wave: $('wave'), glowcolor: $('glowcolor') };
const SEG = { IDLE: 'Idle', LISTENING: 'Listening', TRANSCRIBING: 'Listening', SPEAKING: 'Speaking', PROCESSING: 'Researching', RESEARCHING: 'Researching' };
drawReticle($('reticle'));

/* ------------------------------------------------------------------ shared: tabs, motion */
function tab(id) {
  $('corepanel').classList.toggle('hidden', id !== 'corepanel');
  document.querySelectorAll('.aux').forEach((p) => p.classList.toggle('active', p.id === id));
  document.querySelectorAll('[data-tab]').forEach((b) => b.setAttribute('aria-current', b.dataset.tab === id ? 'page' : 'false'));
}
document.querySelectorAll('[data-tab]').forEach((b) => { b.onclick = () => tab(b.dataset.tab); });
$('history').onclick = () => tab('memory');
$('motion').onclick = () => document.body.classList.toggle('motion');
function row(box, name, value, cls) {
  const r = document.createElement('div'); r.className = 'listrow';
  const n = document.createElement('span'); n.textContent = name; r.append(n);
  const s = document.createElement('small'); s.textContent = value; if (cls) s.className = cls; r.append(s);
  box.append(r); return r;
}

/* ------------------------------------------------------------------ the Cortex graph (six departments around AETHER) */
const CLUSTERS = [{ x: 170, y: 45, n: 'Trading', c: '#a48bdf' }, { x: 283, y: 102, n: 'Mercury', c: '#7b9fdb' }, { x: 280, y: 230, n: 'Finance', c: '#78b19e' },
  { x: 170, y: 275, n: 'Planner', c: '#9cb49d' }, { x: 60, y: 230, n: 'Research', c: '#b9a7cc' }, { x: 56, y: 102, n: 'Memory', c: '#acb4c1' }];
/** sats(i) = how many record nodes department i has (the fixture: 7 each); pick(i) = what tapping it does */
function drawGraph(sats, pick) {
  const g = $('graph'); g.replaceChildren();
  CLUSTERS.forEach((p, i) => {
    const k = sats(i);
    node('line', { x1: 170, y1: 157, x2: p.x, y2: p.y, stroke: p.c, 'stroke-opacity': k ? 0.45 : 0.15 }, g);
    for (let j = 0; j < k; j++) {
      const x = p.x + Math.cos(j * 2.1 + i) * 28, y = p.y + Math.sin(j * 2.1 + i) * 23;
      node('line', { x1: p.x, y1: p.y, x2: x, y2: y, stroke: p.c, 'stroke-opacity': 0.3 }, g);
      node('circle', { cx: x, cy: y, r: 2 + (j % 3) * 0.7, fill: p.c, opacity: 0.75 }, g);
    }
    const grp = node('g', { tabindex: 0, role: 'button', 'aria-label': p.n, style: 'cursor:pointer' }, g);
    node('circle', { cx: p.x, cy: p.y, r: 16, fill: p.c, opacity: k ? 0.15 : 0.06 }, grp);
    node('circle', { cx: p.x, cy: p.y, r: 5, fill: p.c, opacity: k ? 1 : 0.35 }, grp);
    node('text', { x: p.x, y: Math.min(p.y + 40, 306), 'text-anchor': 'middle', 'font-size': 11, fill: '#e9edf4' }, grp).textContent = p.n;
    grp.onclick = () => pick(i, p);
    grp.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); grp.onclick(); } };
  });
  node('circle', { cx: 170, cy: 157, r: 39, stroke: '#979da8', 'stroke-opacity': 0.4, fill: 'none' }, g);
  node('circle', { cx: 170, cy: 157, r: 30, stroke: '#b9c2d0', 'stroke-width': 1.2, fill: '#898f9a', 'fill-opacity': 0.08 }, g);
  node('text', { x: 170, y: 161, 'text-anchor': 'middle', 'font-size': 10, 'font-weight': 'bold', fill: '#e9edf4' }, g).textContent = 'AETHER';
}

if (FIX) fixture(); else live();

/* ================================================================== FIXTURE: the reference prototype's demo states, labelled as such */
function fixture() {
  const F = {
    idle: ['Awaiting instruction', 'How can I assist you?', 'IDLE'],
    listening: ['Listening to you', 'Review my businesses and tell me what needs attention.', 'LISTENING'],
    speaking: ['AETHER is speaking', "I've prepared your operational briefing. Your trading systems, agency and upcoming priorities are available for review.", 'SPEAKING'],
    researching: ['Researching your request', 'Retrieving relevant records and comparing available evidence.', 'RESEARCHING'],
  };
  const byMode = { Idle: 'idle', Listening: 'listening', Speaking: 'speaking', Researching: 'researching' };
  let mode = 'speaking';
  const set = (k) => {
    mode = k; const [title, text, st] = F[k];
    $('state').textContent = title; $('transcript').textContent = text; drawState(EL, st);
    document.querySelectorAll('[data-mode]').forEach((b) => b.setAttribute('aria-pressed', byMode[b.dataset.mode] === k));
  };
  document.documentElement.dataset.mode = 'fixture';
  $('sub').textContent = 'Illustrative interaction preview';
  $('note').textContent = 'DESIGN REFERENCE · DEMO ONLY · NO LIVE DATA OR MICROPHONE';
  $('segments').setAttribute('aria-label', 'Demonstration state');
  $('mic').setAttribute('aria-label', 'Toggle listening demo'); $('keyboard').setAttribute('aria-label', 'Text input demo');
  $('cxLabel').textContent = 'Concept only'; $('cxCopy').textContent = 'A connected map of the Olympus knowledge system. These nodes illustrate the prior design, not real stored records.';
  $('graphnote').textContent = 'Select a department to inspect its intended knowledge scope.';
  drawGraph(() => 7, (i, p) => { $('graphnote').textContent = p.n + ' — illustrative department node. Real records and relationships must be supplied by Olympus.'; });
  $('mxLabel').textContent = 'Concept only · no connection'; $('mxCopy').textContent = 'Production services will appear here only when backed by verified telemetry.';
  for (const n of ['ARGUS', 'ATHENA', 'AEGIS', 'MERCURY', 'PROMETHEUS']) row($('machines'), n, 'Not connected');
  $('mmLabel').textContent = 'Concept only · no connection'; $('mmCopy').textContent = 'Search, inspect and manage verified records once the real knowledge store is connected.';
  for (const n of ['Research records', 'Decisions', 'Conversation history']) row($('memrows'), n, 'Not connected');
  document.querySelectorAll('[data-mode]').forEach((b) => { b.onclick = () => set(byMode[b.dataset.mode]); });
  $('mic').onclick = () => set(mode === 'listening' ? 'idle' : 'listening');
  $('keyboard').onclick = () => { set('idle'); $('transcript').textContent = 'Text entry is a design placeholder. Connect the actual assistant in Olympus.'; };
  set(F[FIX] ? FIX : 'speaking');
  if (Q.get('tab')) tab(Q.get('tab'));
}

/* ================================================================== LIVE */
function live() {
  document.documentElement.dataset.mode = 'live';
  const HIST_KEY = 'aether.hist.v1';
  let M = null, busy = false, shown = false, lastQ = '', lastA = '', claude = null, ctl = null;
  const names = () => window.OLYMPUS_NAMES || {};
  const src = document.createElement('p'); src.className = 'src'; src.id = 'src'; src.hidden = true;
  $('transcript').after(src);
  $('note').textContent = 'PREVIEW · READ-ONLY · YOUR LIVE OLYMPUS DATA';

  function setState(st, title, sub) {
    drawState(EL, st);
    $('state').textContent = title;
    if (sub != null) $('sub').textContent = sub;
    document.querySelectorAll('[data-mode]').forEach((b) => b.setAttribute('aria-pressed', SEG[st] === b.dataset.mode));
    document.documentElement.dataset.state = st;
  }
  function say(text, sources, extra) {
    $('transcript').textContent = text;
    src.replaceChildren();
    if (sources && sources.length) { const b = document.createElement('b'); b.textContent = 'Sources: '; src.append(b, sources.join(' · ')); }
    if (extra) { if (src.childNodes.length) src.append(document.createElement('br')); src.append(extra); }
    src.hidden = !src.childNodes.length;
  }
  const hm = (t) => (window.REN && t ? window.REN.et(t).hm + ' ET' : '');
  let fromSnap = false;   // inside the Claude app the page has no network: it shows the snapshot it was built with, and says so
  const asOf = () => (M && M.pc ? `${fromSnap ? 'Snapshot · ' : ''}${M.pc.label} · data ${M.pc.heardT ? window.REN.ago(M.now - M.pc.heardT) : 'not heard yet'}` : 'Loading your Olympus data');

  /* -------- history on this phone (Memory tab can show and forget it) */
  const hist = () => { try { const h = JSON.parse(localStorage.getItem(HIST_KEY) || '[]'); return Array.isArray(h) ? h : []; } catch (e) { return []; } };
  const remember = (q, a, how) => { try { const h = hist(); h.unshift({ t: Math.floor(Date.now() / 1000), q: String(q).slice(0, 300), a: String(a).slice(0, 600), how }); localStorage.setItem(HIST_KEY, JSON.stringify(h.slice(0, 50))); } catch (e) { /* private mode: nothing kept */ } try { views(); } catch (e) { /* views wait for data */ } };

  /* -------- the briefing shown when nothing is asked */
  function idle() {
    if (busy) return;
    setState(M && M.pc && M.pc.state === 'down' ? 'APPROVAL_REQUIRED' : 'IDLE', M && M.pc && M.pc.state === 'down' ? 'Your bot needs you' : 'Awaiting instruction', asOf());
    if (!shown) say(M ? (M.headline || 'Ask me anything about Olympus.') : 'Loading your Olympus data…', M ? ['PC report', 'news calendar'] : []);
  }

  /* -------- voice out: Claude's voice inside the Claude app, else the phone's own voice (no audio analysis there: the wave rests) */
  let tts = null;
  function stopVoice() { try { if (tts) tts.stop(); } catch (e) { /* ignore */ } try { speechSynthesis.cancel(); } catch (e) { /* ignore */ } }
  async function speak(text) {
    if (!text) return;
    stopVoice();
    setState('SPEAKING', 'AETHER is speaking', tts ? 'Claude voice' : 'Phone voice');
    const done = () => { if (document.documentElement.dataset.state === 'SPEAKING') { busy = false; setState('IDLE', 'Awaiting instruction', asOf()); } };
    if (tts) { try { await tts.speak(String(text).slice(0, 2000)); } catch (e) { /* stopped or not allowed */ } done(); return; }
    try {
      const u = new SpeechSynthesisUtterance(String(text));
      const v = speechSynthesis.getVoices().find((x) => /en-GB/i.test(x.lang) && /Daniel|Arthur|Male/i.test(x.name)) || speechSynthesis.getVoices().find((x) => /en-GB/i.test(x.lang));
      if (v) u.voice = v; u.rate = 1.02; u.onend = done; u.onerror = done; speechSynthesis.speak(u);
    } catch (e) { done(); }
  }

  /* -------- voice in: dictation inside the Claude app, else the browser's speech recognition; mic levels drive the wave when granted */
  let rec = null, dict = null, levels = null, dictText = '', dictOn = false;
  async function micLevels() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const ac = new (window.AudioContext || window.webkitAudioContext)(), an = ac.createAnalyser(); an.fftSize = 128;
      ac.createMediaStreamSource(stream).connect(an);
      const buf = new Uint8Array(an.frequencyBinCount); let env = 0;
      const tick = () => {
        if (!levels) { stream.getTracks().forEach((t) => t.stop()); ac.close(); return; }
        an.getByteFrequencyData(buf); const L = [];
        for (let i = 0; i < 37; i++) L.push(buf[2 + Math.floor(i * (buf.length - 4) / 37)] / 255);
        env = env * 0.6 + 0.4 * (L.reduce((a, b) => a + b, 0) / L.length);
        setLevels(EL, L.map((v) => Math.min(1, v * 0.7 + env * 0.6))); requestAnimationFrame(tick);
      };
      levels = true; tick();
    } catch (e) { levels = null; /* no mic access: the wave keeps its resting shape */ }
  }
  function listen() {
    stopVoice(); busy = true; shown = true;
    setState('LISTENING', 'Listening to you', 'Speak now · tap Idle to stop');
    say('…', []);
    if (dict) {
      dictText = ''; dictOn = true;
      dict.start().catch(() => { dictOn = false; busy = false; say('Voice input was not allowed. Tap the keyboard to type instead.', []); idle(); });
      return;
    }
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { busy = false; say('This browser cannot hear you. Tap the keyboard to type, or open AETHER in Safari or the Claude app.', []); setState('IDLE', 'Awaiting instruction', asOf()); return; }
    rec = new SR(); rec.lang = 'en-US'; rec.interimResults = true; rec.continuous = false;
    let finalText = '';
    rec.onresult = (e) => {
      let interim = ''; finalText = '';
      for (const r of e.results) { if (r.isFinal) finalText += r[0].transcript; else interim += r[0].transcript; }
      setState('TRANSCRIBING', 'Listening to you'); say((finalText + ' ' + interim).trim() || '…', []);
    };
    rec.onerror = (e) => { levels = null; busy = false; rec = null; say(e.error === 'not-allowed' ? 'Microphone access is off. Allow it in Settings, or tap the keyboard to type.' : 'I did not catch that. Tap the mic and try again.', []); setState('IDLE', 'Awaiting instruction', asOf()); };
    rec.onend = () => { levels = null; const q = finalText.trim(); rec = null; busy = false; if (q) ask(q, true); else if (document.documentElement.dataset.state !== 'IDLE') idle(); };
    try { rec.start(); if (!/iPhone|iPad/.test(navigator.userAgent)) micLevels(); } catch (e) { busy = false; idle(); }
  }
  function stopAll() {
    levels = null; try { if (rec) rec.abort(); } catch (e) { /* ignore */ } rec = null;
    try { if (dict && dictOn) { dictOn = false; dict.stop(); } } catch (e) { /* ignore */ }
    try { if (ctl) ctl.abort(); } catch (e) { /* ignore */ }
    stopVoice(); busy = false; setState('IDLE', 'Awaiting instruction', asOf());
  }

  /* -------- ask: the data first (free, instant), then Claude on the owner's plan */
  const RULES = 'You are AETHER, the assistant inside Olympus, the owner\'s trading-and-business app. Answer in plain words for a non-coder, short (under 120 words unless asked), dollars not jargon. Use ONLY the Olympus data below for any fact about his accounts, bots, money or calendar, and say how old it is; if the data does not have it, say so. Never invent numbers. You cannot place trades, change risk, spend money or contact anyone: if asked, say the owner does that himself. Sim/eval profit is not real money until paid out. For questions about rules, plans, strategy, payouts, the agency or how Olympus works, search the Olympus docs first (search_olympus_docs, then read_olympus_doc) and name the doc you used. For general questions (markets, ideas, how-to) answer from your own knowledge and say it is general; if it needs today\'s web, say so.';
  const KNOW = Array.isArray(window.AETHER_KNOW) ? window.AETHER_KNOW : null;   // the Olympus docs, embedded in the Claude-app build
  function claudeLink(q, label) {
    const prompt = `${RULES}\n\n${packet(M, window.REN, names()).slice(0, 4500)}\n\nQuestion: ${q}`;
    const a = document.createElement('a'); a.href = 'https://claude.ai/new?q=' + encodeURIComponent(prompt); a.target = '_blank'; a.rel = 'noopener';
    a.textContent = label || 'Ask Claude with your Olympus data attached (free on your Claude plan) ›'; a.style.color = '#b7c9e8';
    return a;
  }
  async function ask(q, voice) {
    q = String(q || '').trim(); if (!q) return;
    stopVoice(); busy = true; shown = true; lastQ = q;
    setState('PROCESSING', 'Checking your records', asOf());
    say('…', []);
    const a = answer(q, M, window.REN, names());
    if (a) {
      busy = false; lastA = a.text; remember(q, a.text, 'records');
      setState('IDLE', 'From your records', asOf()); say(a.text, a.sources);
      if (voice) speak(a.text);
      return;
    }
    if (claude) return think(q, voice);
    busy = false; remember(q, '(sent to Claude)', 'handoff');
    setState('IDLE', 'This one needs Claude', asOf());
    say('Your Olympus data does not answer that directly. Claude can: tap below and it opens with your question and your live data attached.', [], claudeLink(q));
  }
  /* Think: Claude answers (inside the Claude app). Tools let Claude look things up in the live data itself. */
  async function think(q, voice, deep) {
    q = String(q || lastQ || '').trim();
    if (!q) { say('Ask a question first (mic or keyboard), then tap Think to have Claude dig deeper.', []); return; }
    if (!claude) { setState('IDLE', 'This one needs Claude', asOf()); say('Deep thinking runs on your Claude plan inside the Claude app. Tap below to ask Claude with your data attached.', [], claudeLink(q)); return; }
    stopVoice(); busy = true; shown = true; ctl = new AbortController();
    setState('RESEARCHING', 'Researching your request', 'Claude · on your Claude plan');
    say('Thinking…', []);
    const tools = [
      { name: 'olympus_records', description: 'Get the latest Olympus facts (accounts, bots, trades, money, calendar, decisions) with sources and age.', execute: () => packet(M, window.REN, names()) },
      { name: 'records_answer', description: 'Answer a narrow question (bot status, payouts, accounts, money, calendar, decisions, what needs attention) straight from the records.', inputSchema: { type: 'object', properties: { question: { type: 'string' } }, required: ['question'] }, execute: (i) => { const r = answer(String(i.question || ''), M, window.REN, names()); return r ? r.text + ' (sources: ' + r.sources.join('; ') + ')' : 'The records do not answer that directly.'; } },
    ];
    if (KNOW) {
      tools.push({ name: 'search_olympus_docs', description: `Search the owner's Olympus docs (${new Set(KNOW.map((k) => k.d)).size} docs: account and payout rules, live state, strategy and tested-and-rejected ideas, plans, the agency business, how each screen works). Returns the best sections with doc path, heading and a snippet.`, inputSchema: { type: 'object', properties: { query: { type: 'string', description: 'keywords, e.g. "payout 25K minimum"' } }, required: ['query'] }, execute: (i) => { const r = searchKnow(String(i.query || ''), KNOW, 6); return r.length ? r : 'Nothing in the docs matches; try other words.'; } });
      tools.push({ name: 'read_olympus_doc', description: 'Read one doc section in full (up to 6,000 characters). Pass the doc path from search_olympus_docs and optionally part of a heading.', inputSchema: { type: 'object', properties: { doc: { type: 'string' }, heading: { type: 'string' } }, required: ['doc'] }, execute: (i) => readKnow(String(i.doc || ''), String(i.heading || ''), KNOW) });
    }
    try {
      const lim = await claude.limits().catch(() => null);
      const opt = { signal: ctl.signal, cache: false, onText: ({ text }) => say(text, []) };
      if (deep) opt.modelTier = 'complex';
      if (lim && lim.tools) opt.tools = tools;
      const input = `${RULES}\n\n${packet(M, window.REN, names())}\n\nQuestion: ${q}`;
      const { text } = await claude(input, opt);
      busy = false; lastA = text; remember(q, text, 'claude');
      setState('IDLE', 'From Claude', asOf()); say(text, [deep ? 'Claude, deep thinking, from your Olympus data and docs' : 'Claude, from your Olympus data' + (KNOW ? ' and docs' : ''), asOf()], claudeLink(q, 'Need today\'s web? Continue in a Claude chat with Research on ›'));
      if (voice) speak(text);
    } catch (e) {
      busy = false;
      const why = { not_granted: 'You have not allowed AETHER to use Claude. Tap Think again to allow it.', rate_limited: 'Claude is busy or your plan\'s limit is reached. Try again in a minute.', sampling_disabled: 'Claude is not available on this account.', cancelled: 'Stopped.' }[e && e.code] || 'Claude could not answer that one. Try asking it another way.';
      setState('IDLE', 'Awaiting instruction', asOf()); say((e && e.text) || why, []);
    }
  }

  /* -------- controls */
  document.querySelectorAll('[data-mode]').forEach((b) => {
    b.onclick = () => {
      const m = b.dataset.mode;
      if (m === 'Idle') stopAll();
      else if (m === 'Listening') listen();
      else if (m === 'Speaking') speak(lastA || $('transcript').textContent);
      else if (m === 'Researching') think(lastQ, false, true);
    };
  });
  $('mic').onclick = () => (rec || document.documentElement.dataset.state === 'LISTENING' ? stopAll() : listen());
  $('keyboard').onclick = () => {
    stopAll(); shown = true;
    const box = $('transcript'); box.classList.add('asking'); box.replaceChildren();
    const f = document.createElement('form'); f.className = 'ask';
    const i = document.createElement('input'); i.type = 'text'; i.placeholder = 'Ask AETHER anything'; i.setAttribute('enterkeyhint', 'send'); i.setAttribute('aria-label', 'Your question'); i.autocomplete = 'off';
    const go = document.createElement('button'); go.type = 'submit'; go.textContent = 'Ask';
    f.append(i, go); box.append(f); i.focus();
    f.onsubmit = (e) => { e.preventDefault(); const q = i.value.trim(); box.classList.remove('asking'); if (q) ask(q, false); else idle(); };
  };

  /* -------- Cortex / Machine / Memory from real records */
  function views() {
    const R = window.REN, m = M;
    const plan = (() => { try { const t = JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'); return Array.isArray(t) ? t : Array.isArray(t && t.tasks) ? t.tasks : []; } catch (e) { return []; } })();
    const H = hist();
    const recs = [
      (m && m.accounts || []).map((a) => [a.name, R.usd0(a.balance)]).concat((m && m.trades || []).slice(0, 4).map((t) => [`${t.bot === 'lit' ? (names().bot || 'Zlarior') : t.who} ${t.side} ${t.when}`, t.open ? 'open' : R.usd(t.usd, true)])),
      [],
      m && m.money && (m.money.paid != null || m.money.spent != null) ? [['Paid out (real)', R.usd(m.money.paid)], ['Spent (real)', R.usd(m.money.spent)], ['Net (real)', R.usd(m.money.net)], ['Eval / sim profit', R.usd(m.money.sim, true)]] : [],
      plan.slice(0, 7).map((t) => [String(t.t || t.title || t.text || t.name || 'Task'), t.done ? 'done' : (t.due || t.day || 'open')]),
      (m && m.decisions && m.decisions.top || []).map((d) => [d.q, 'decide']).concat((m && m.events || []).slice(0, 4).map((e) => [e.title, `${e.dayWord || ''} ${e.at || ''}`.trim()])),
      H.slice(0, 7).map((h) => [h.q, h.how === 'claude' ? 'Claude' : h.how === 'records' ? 'records' : 'sent']),
    ];
    const SRC = ['PC report', 'not connected yet', 'money ledger', 'Planner on this phone', 'decision cards + news calendar', 'asked on this phone'];
    $('cxLabel').textContent = 'Live records'; $('cxCopy').textContent = 'Each dot is a real record from Olympus. A department with no dots is not connected yet.';
    drawGraph((i) => Math.min(7, recs[i].length), (i, p) => {
      $('graphnote').textContent = `${p.n} · ${recs[i].length} record${recs[i].length === 1 ? '' : 's'} · source: ${SRC[i]}`;
      const box = $('cxRecords'); box.replaceChildren();
      if (!recs[i].length) row(box, p.n, i === 1 ? 'Not connected yet' : 'No records yet', 'st-unknown');
      recs[i].slice(0, 10).forEach(([a, b]) => row(box, String(a), String(b)));
    });
    const mc = $('machines'); mc.replaceChildren();
    const o = (m && m.ops) || {};
    const st = (ok, txt) => [txt, ok == null ? 'st-unknown' : ok ? 'st-ok' : 'st-bad'];
    const rows = [
      ['ARGUS · operations', ...(o.has ? st(o.bot && o.bot.ok, o.bot ? o.bot.text : 'No word') : st(null, 'No PC report yet'))],
      ['ATHENA · market data', ...(o.bars ? st(o.bars.lvl === 'ok' ? true : o.bars.lvl === 'bad' ? false : null, o.bars.text) : st(null, 'Unknown'))],
      ['AEGIS · risk / armed', ...(o.armed ? st(o.armed.n == null ? null : o.armed.n === o.armed.of, o.armed.text) : st(null, 'Unknown'))],
      ['CHRONOS · last report', ...st(m && m.pc && m.pc.heardT ? (m.now - m.pc.heardT < 1200) : null, m && m.pc && m.pc.heardT ? `${R.ago(m.now - m.pc.heardT)} (${hm(m.pc.heardT)})` : 'Not heard')],
      ['MERCURY · agency', ...st(null, 'Not connected')],
      ['PROMETHEUS · research', ...st(null, 'Not connected')],
    ];
    for (const [n, v, c] of rows) row(mc, n, v, c);
    $('mxLabel').textContent = 'Live telemetry · read-only'; $('mxCopy').textContent = 'From the trading PC\'s own report. Unknown stays unknown; nothing here is simulated.';
    const mm = $('memrows'); mm.replaceChildren();
    $('mmLabel').textContent = 'On this phone'; $('mmCopy').textContent = 'What you asked AETHER, kept only on this phone. Decisions and research come from Olympus.';
    row(mm, 'Decisions waiting', m && m.decisions ? `${m.decisions.n}` : 'Unknown');
    row(mm, 'Planner tasks', plan.length ? `${plan.length}` : 'None on this phone');
    row(mm, 'Conversation history', H.length ? `${H.length} on this phone` : 'Empty');
    H.slice(0, 8).forEach((h) => row(mm, h.q, h.how === 'claude' ? 'Claude' : h.how === 'records' ? 'Records' : 'Sent to Claude'));
    if (H.length && !$('forget')) {
      const b = document.createElement('button'); b.id = 'forget'; b.className = 'iconbtn'; b.style.cssText = 'width:auto;padding:0 12px;margin-top:12px;border:1px solid #292d34;border-radius:10px;font-size:12px';
      b.textContent = 'Forget my history'; b.onclick = () => { try { localStorage.removeItem(HIST_KEY); } catch (e) { /* ignore */ } b.remove(); views(); };
      $('memory').append(b);
    }
  }

  /* -------- data in: the live model (website), or the snapshot the Claude app page carries (its network is closed) */
  const SNAP = window.AETHER_SNAPSHOT || null;
  addEventListener('ren:data', (e) => {
    const m = e.detail; if (!m || (!m.has && M && M.has)) return;   // never let an empty reload wipe good data
    M = m; fromSnap = false; views(); idle();
  });
  idle();
  import('../renaissance/ren-live.js?v=d11').then(() => {
    if (SNAP && window.REN && window.REN.model) {
      try { const m = window.REN.model(SNAP.raw, SNAP.t || Date.now() / 1000); m.now = Date.now() / 1000; M = m; fromSnap = true; views(); idle(); } catch (e) { /* the live load may still answer */ }
    }
  }).catch(() => { setState('DISCONNECTED', 'Olympus data unreachable', 'Check your connection'); say('I cannot reach your Olympus data right now.', []); });

  /* -------- inside the Claude app: Claude's brain, voice and dictation on the owner's own plan (absent elsewhere) */
  if (window.claude && typeof window.claude.use === 'function') {
    window.claude.use('sample').then((s) => { if (s) { claude = s; $('note').textContent = 'PREVIEW · READ-ONLY · CLAUDE ON YOUR PLAN'; } }).catch(() => {});
    window.claude.use('tts').then((t) => { if (t) tts = t; }).catch(() => {});
    window.claude.use('dictation').then((d) => {
      if (!d) return; dict = d;
      d.onPartial(({ text }) => { if (dictOn) { setState('TRANSCRIBING', 'Listening to you'); say((dictText + ' ' + text).trim(), []); } });
      d.onFinal(({ text }) => { if (dictOn) { dictText = (dictText + ' ' + text).trim(); say(dictText, []); } });
      d.onState(({ state }) => { if (state === 'idle' && dictOn) { dictOn = false; busy = false; if (dictText) ask(dictText, true); else idle(); } });
    }).catch(() => {});
  }
  window.AETHER = { ask, think, listen, stopAll, get model() { return M; } };
}
