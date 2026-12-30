/* BOT LIGHT (night-botlight 2026-12-13): one pill under the header of every Olympus page (a <div data-botlight> placeholder + this
 * script, its CSS inside): green ON / amber late or a warn / red OFF or not heard, from the PC's ntfy status posts. Notes: docs/BOTLIGHT.md.
 * Text only (textContent), storage in try / catch. window.BOTLIGHT = { model, detail, ... }; node tests: module.exports (no DOM). */
(function (root) {
  'use strict';
  const GRACE_S = 300, SILENT_S = 40 * 60, NX_DEF = 900, POLL_MS = 60000, WATCH_MS = 100000, KEY = 'ren.botlight.v1', SKEW_S = 600;
  const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
  const obj = (x) => (isObj(x) ? x : {});
  const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
  const NAMES = { lit: '%B 50K', b25k_2: '%B 25K #2', atlas: 'ATLAS 25K', rapid: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2', rapid3: 'Rapid EOD 25K #3' };
  const ORDER = ['lit', 'b25k_2', 'atlas', 'rapid', 'rapid2', 'rapid3'];
  const NT_ID = { lit: ['mffu50k_eval', 'lit'] };   // "ar" key -> NinjaTrader row id
  const PW = { s: 'went to sleep', w: 'woke up', x: 'restarted without a clean shutdown', u: 'was restarted', d: 'was shut down', b: 'started up', a0: 'was unplugged (on battery)', a1: 'was plugged back in' };
  const botName = () => { try { return (root.OLYMPUS_NAMES && root.OLYMPUS_NAMES.bot) || 'Zlarior'; } catch (e) { return 'Zlarior'; } };
  const nameOf = (id) => String(NAMES[id] || id).replace('%B', botName());

  function ago(s) {
    if (num(s) == null) return 'unknown';
    if (s < 90) return 'just now';
    if (s < 3600) return `${Math.round(s / 60)} min ago`;
    if (s < 86400) return `${Math.round(s / 3600)} h ago`;
    return `${Math.round(s / 86400)} d ago`;
  }
  const mins = (s) => (s < 3600 ? `${Math.max(1, Math.round(s / 60))} min` : `${Math.round(s / 360) / 10} h`);
  function clock(t) {
    try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: 'numeric', minute: '2-digit' }).format(new Date(t * 1000)) + ' ET'; }
    catch (e) { return new Date(t * 1000).toISOString().slice(11, 16) + ' UTC'; }
  }

  /** accounts from "ar" ({id: [on, armed]}): a hidden bot (window.OLY_HIDDEN; nothing said = the hidden paper bot) never counts */
  const hidden = (k) => { try { if (root.OLY_HIDDEN && typeof root.OLY_HIDDEN.has === 'function') return root.OLY_HIDDEN.has(k); } catch (e) { /* the default */ } return /blitz/i.test(k); };
  function accounts(core) {
    const ar = obj(obj(core).ar);
    const ids = Object.keys(ar).filter((k) => Array.isArray(ar[k]) && !hidden(k));
    ids.sort((a, b) => (ORDER.indexOf(a) < 0 ? 99 : ORDER.indexOf(a)) - (ORDER.indexOf(b) < 0 ? 99 : ORDER.indexOf(b)));
    return ids.map((k) => ({ id: k, name: nameOf(k), on: !!ar[k][0], armed: !!ar[k][0] && !!ar[k][1] }));
  }

  // day-1222-f-truth (owner 12-22: no trades until Tue Jan 5, the 7-day keep-alive stays): the PC's remote entry pause. The post's "ep"
  // ({until | u, label | l, keepalive | ka}) when present, else its GUARD event "new entries paused by you until Tue 05 Jan 00:00 ET"
  // (ext ab.h / brd.ev, kept in ext.ep by fold). While it runs the light says paused, never "armed" / "ATLAS trading".
  const MON = { jan: 0, feb: 1, mar: 2, apr: 3, may: 4, jun: 5, jul: 6, aug: 7, sep: 8, oct: 9, nov: 10, dec: 11 };
  const MNAME = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function pauseText(text, refS) {
    let m = /paused by you until (?:([A-Za-z]{3}) )?(\d{1,2}) ([A-Za-z]{3})(?: (\d{1,2}):(\d{2}))?/.exec(String(text || ''));
    if (!m) { const k = /^Paused until (?:([A-Za-z]{3}) )?([A-Za-z]{3}) (\d{1,2})(?: (\d{1,2}):(\d{2}))?/.exec(String(text || '')); if (k) m = [k[0], k[1], k[3], k[2], k[4], k[5]]; }
    if (!m || MON[m[3].toLowerCase()] == null) return null;
    const mo = MON[m[3].toLowerCase()], d = +m[2], off = mo >= 3 && mo <= 9 ? 4 : 5;     // ET -> UTC (summer 4, winter 5; Mar / Nov edges 1 h out)
    for (const y of [new Date(refS * 1000).getUTCFullYear(), new Date(refS * 1000).getUTCFullYear() + 1]) {
      const u = Date.UTC(y, mo, d, (m[4] != null ? +m[4] : 0) + off, m[5] != null ? +m[5] : 0) / 1000;
      if (u > refS - 86400 && u - refS < 40 * 86400) return { until: u, label: `${m[1] ? m[1] + ' ' : ''}${MNAME[mo]} ${d}` };
    }
    return null;
  }
  /** the running pause {until, label, ka} or null: core.ep (the PC's own field, or the one pc_feed read) first, then the ext's GUARD event */
  function pauseOf(core, ext, nowS) {
    const c = obj(core), e = obj(c.ep), x = obj(ext);
    let p = null;
    if (isObj(c.ep)) {
      // f-bot 12-22: {"until": "2027-01-05", "ka": true, "hm"?: "HH:MM"} (00:00 ET that day, or hm ET); an epoch still works
      const v = e.until != null ? e.until : e.u, ds = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(v)), hm = /^(\d{1,2}):(\d{2})$/.exec(String(e.hm || ''));
      const u = ds ? pauseText(`paused by you until ${+ds[3]} ${MNAME[+ds[2] - 1]}${hm ? ` ${hm[1]}:${hm[2]}` : ''}`, Date.UTC(+ds[1], +ds[2] - 1, +ds[3]) / 1000 - 3600) : null;
      if (u) u.label = `${new Date(Date.UTC(+ds[1], +ds[2] - 1, +ds[3], 12)).toUTCString().slice(0, 3)} ${u.label}${hm ? ` ${e.hm} ET` : ''}`;
      const ut = u ? u.until : num(+v);
      if (ut) p = { until: ut, label: (u && u.label) || String(e.label || e.l || '') || clock(ut), ka: e.keepalive != null ? e.keepalive === true : e.ka != null ? !!e.ka : null };
    } else if (c.ep !== null && c.ep !== false && isObj(x.ep)) p = { ...x.ep };
    const now = num(nowS) || Date.now() / 1000;
    // two pauses can run at once: the PC's own and the one he decided (trading_state.json, laid in as core.stand). Nothing trades before the later one
    const w = obj(c.stand), sd = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(w.until || '')), st = sd && p && etDay(now) >= String(w.from || '') ? pauseText(`paused by you until ${+sd[3]} ${MNAME[+sd[2] - 1]}`, Date.UTC(+sd[1], +sd[2] - 1, +sd[3]) / 1000 - 3600) : null;
    if (st && num(p.until) && now < p.until && st.until > p.until) p = { ...p, until: st.until, label: `${new Date(Date.UTC(+sd[1], +sd[2] - 1, +sd[3], 12)).toUTCString().slice(0, 3)} ${st.label}` };
    return p && num(p.until) && now < p.until ? p : null;
  }

  /** 'YYYY-MM-DD' in New York for epoch seconds ('' when Intl fails) */
  function etDay(t) { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(t * 1000)); } catch (e) { return ''; } }
  /** the light from the newest core post. heardT = when ntfy got it (the PC's post time); nowS = now; offDays = pc_off.json's days (the
   *  owner switched the PC off on purpose: a silent PC on such a day is grey 'PC off (your choice)', never red). Pure. */
  function model(core, heardT, nowS, offDays) {
    const now = num(nowS) || Date.now() / 1000;
    if (!isObj(core) || !num(heardT)) {
      // a planned PC-off day, nothing heard here (ntfy keeps 12 h): grey 'PC off today', not 'Checking' forever
      if (Array.isArray(offDays) && offDays.map(String).includes(etDay(now))) return { lvl: 'idle', word: 'PC off', text: 'PC off today (your choice)', planned: true,
        aria: 'The PC is off today on purpose (your choice). Tap for details.', why: ['planned off'], has: false };
      return { lvl: 'wait', word: 'Checking', text: 'Checking the bot…', aria: 'Checking whether the bot is on.', why: [], has: false };
    }
    const rp = obj(core.reporter), pc = obj(core.pc), probs = (Array.isArray(rp.problems) ? rp.problems : []).map(String);
    const age = Math.max(0, now - heardT), nx = num(core.nx) && core.nx > 0 ? Math.min(core.nx, 3600) : NX_DEF;
    const acc = accounts(core), on = acc.filter((a) => a.on), armed = on.filter((a) => a.armed);
    const arm = acc.length ? `${armed.length}/${on.length} armed` : '';
    // 12-19: an armed account NinjaTrader does not list (its "nt" rows) cannot get a trade (docs/BOTLIGHT.md); no rows = no word
    const nti = Array.isArray(core.nti) && core.nti.length ? core.nti.map(String) : null;
    const lost = nti ? armed.filter((a) => !(NT_ID[a.id] || [a.id]).some((i) => nti.includes(i))) : [];
    const stopped = Array.isArray(core.stop) && num(core.stop[0]);
    const off = [];
    if (stopped) off.push('stopped');                                    // the PC's own words are in the sheet
    else if (pc.running === false || probs.includes('bot_stopped')) off.push('bot stopped');
    if (rp.server === false || probs.includes('bot_down')) off.push('bot server down');
    if (rp.nt === false || probs.includes('nt_down')) off.push('NinjaTrader closed');
    else if (rp.nc === 0) off.push('NinjaTrader disconnected');
    if (acc.length && !on.length) off.push('no account on');
    else if (on.length && !armed.length) off.push(`${arm}`);
    const late = age > nx + GRACE_S, silent = age >= SILENT_S;
    const stale = rp.market_open === true && (probs.includes('feed_stale') || String(obj(core.pc_verdict).code) === 'FEED');
    const due = heardT + nx, base = { has: true, age, nx, due, over: Math.max(0, now - due), acc, arm, stale, late, silent, stopped: !!stopped, off, lost: lost.map((a) => a.id) };
    if (silent && Array.isArray(offDays) && offDays.map(String).includes(etDay(now))) {
      return { ...base, lvl: 'idle', word: 'PC off', text: `PC off today (your choice) · last heard ${ago(age)}`, why: ['planned off'], planned: true,
        aria: `The PC is off today on purpose (your choice). Last heard from it ${ago(age)}. Tap for details.` };
    }
    // 12-19: a planned PC-off day, PC on, market shut cannot cost a trade: grey 'Bot off today (your choice)' (owner 12-18: no alarms
    // on his off days). Market open or any other day: the red light.
    if (off.length && rp.market_open === false && Array.isArray(offDays) && offDays.map(String).includes(etDay(now))) {
      return { ...base, lvl: 'idle', word: 'Bot off', text: `Bot off today (your choice) · ${off[0]}`, why: ['planned off', ...off], planned: true, pcOn: true,
        aria: `The bot is off today on purpose (your choice) and the market is closed: ${off.join(', ')}. Last heard from the PC ${ago(age)}. Tap for details.` };
    }
    if (off.length) {
      const tail = late ? ` · ${ago(age)}` : '';
      return { ...base, lvl: 'bad', word: 'Bot OFF', text: `Bot OFF · ${off[0]}${tail}`, why: off,
        aria: `Bot OFF: ${off.join(', ')}. Last heard from the PC ${ago(age)}. Tap for details.` };
    }
    if (silent) return { ...base, lvl: 'bad', word: 'Not heard', text: `Not heard for ${mins(age)}`, why: ['not heard'],
      aria: `Not heard from the PC for ${mins(age)}: the bot may be off. Tap for details.` };
    if (late) return { ...base, lvl: 'late', word: 'Late', text: `Late · last heard ${ago(age)}`, why: ['late'],
      aria: `Late: the PC's check-in is overdue. Last heard ${ago(age)}. Tap for details.` };
    const warn = [];
    if (on.length && armed.length < on.length) warn.push(arm);
    if (lost.length) warn.push(`${lost.length} not in NinjaTrader`);
    if (stale) warn.push('bars stale');
    const heard = `heard ${ago(age)}`;
    // owner 12-21: LIT paused on purpose (engine/lit_pause; model_state starts 'LIT PAUSED'): a state, never a fault
    const ms = String(core.model_state || obj(core.pc).model_state || '');
    const ep = pauseOf(core, { ep: core.epx }, now);
    if (ep) {                                                            // every strategy paused: no 'armed', no 'ATLAS trading'
      const w2 = warn.filter((x) => x !== arm), ka = ep.ka === true ? 'keep-alive on' : ep.ka === false ? 'keep-alive OFF' : '';
      return { ...base, lvl: w2.length ? 'warn' : 'ok', word: 'Bot ON', paused: ep, why: w2,
        text: ['Bot ON', `paused until ${ep.label}`, ...(ka ? [ka] : []), ...w2, heard].join(' · '),
        aria: `Bot ON, no new trades until ${ep.label} (your call)${ka ? `, ${ka}` : ''}${lost.length ? `, but NinjaTrader does not list ${lost.map((a) => a.name).join(' and ')}` : ''}${stale ? ', but the price bars are stale' : ''}. Heard from the PC ${ago(age)}. Tap for details.` };
    }
    const lp = ms.startsWith('LIT PAUSED') || ms.includes(' | LIT PAUSED') ? ['LIT paused (owner 12-21)'] : [];
    const text = ['Bot ON', ...(warn.length ? warn : arm ? [arm] : []), ...lp, heard].join(' · ');
    return { ...base, lvl: warn.length ? 'warn' : 'ok', word: 'Bot ON', text, why: warn,
      aria: `Bot ON${arm ? `, ${armed.length} of ${on.length} accounts armed` : ''}${lost.length ? `, but NinjaTrader does not list ${lost.map((a) => a.name).join(' and ')}: no trade can reach ${lost.length > 1 ? 'them' : 'it'}` : ''}${stale ? ', but the price bars are stale' : ''}. Heard from the PC ${ago(age)}. Tap for details.` };
  }

  const usd = (v) => (num(v) == null ? '' : (v < 0 ? '−' : '+') + '$' + Math.abs(Math.round(v)).toLocaleString('en-US'));
  const px = (v) => (num(v) == null ? '' : v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));

  /** the detail sheet's rows [{k, v, lvl}] from the stored state {core, heardT, ext, mode}. Pure. */
  function detail(st, nowS) {
    const now = num(nowS) || Date.now() / 1000, s = obj(st), core = obj(s.core), rp = obj(core.reporter), x = obj(s.ext);
    const m = model(isObj(s.core) ? { ...s.core, epx: x.ep, stand: s.stand } : s.core, s.heardT, now, s.off), rows = [];
    if (!m.has) return { m, rows: [m.planned ? { k: 'Today', v: 'PC off on purpose (your choice): no alarm', lvl: '' } : { k: 'PC report', v: 'Nothing heard from the PC yet on this phone.', lvl: 'wait' }] };
    if (m.planned) rows.push({ k: 'Today', v: m.pcOn ? 'Bot off on purpose (your choice), market closed: no alarm' : 'PC off on purpose (your choice): no alarm', lvl: '' });
    rows.push({ k: 'Last heard', v: `${ago(m.age)} (${clock(s.heardT)})`, lvl: m.planned ? '' : m.silent ? 'bad' : m.late ? 'late' : 'ok' });
    rows.push({ k: 'Next check-in', v: m.over > 0 ? `overdue by ${mins(m.over)} (was due ${clock(m.due)})` : `by ${clock(m.due)} (in ${mins(m.due - now)})`, lvl: m.over > GRACE_S ? 'late' : '' });
    if (m.paused) rows.push({ k: 'Trading', v: `paused until ${m.paused.label} (your call): no new trades${m.paused.ka === true ? ' · the 7-day keep-alive (1 MNQ) stays on' : ''}`, lvl: '' });
    if (m.stopped) rows.push({ k: 'Stopped', v: `${String(core.stop[1] || 'stopped')} · ${clock(core.stop[0])}`, lvl: 'bad' });
    rows.push({ k: 'Bot', v: obj(core.pc).running === false ? 'stopped' : obj(core.pc).running === true ? 'running' : 'no word', lvl: obj(core.pc).running === false ? 'bad' : obj(core.pc).running ? 'ok' : '' });
    rows.push({ k: 'Bot server', v: rp.server === false ? 'not answering' : rp.server ? 'answering' : 'no word', lvl: rp.server === false ? 'bad' : rp.server ? 'ok' : '' });
    const ck = Array.isArray(x.ckn) ? x.ckn : [];
    const nc = rp.nc === 0 || rp.nc === 1 ? rp.nc : ck[1] === 0 || ck[1] === 1 ? ck[1] : null;
    const ntV = rp.nt === false ? 'closed' : rp.nt === true ? `open · ${nc === 1 ? 'connected' : nc === 0 ? 'NOT connected' : 'connection: no word'}` : 'no word';
    rows.push({ k: 'NinjaTrader', v: ntV, lvl: rp.nt === false || nc === 0 ? 'bad' : rp.nt && nc === 1 ? 'ok' : '' });
    const halted = m.stopped || obj(core.pc).running === false || rp.server === false;   // the bot is not running: no account trades
    const lostIds = Array.isArray(m.lost) ? m.lost : [];
    for (const a of m.acc) {
      const gone = !halted && a.armed && lostIds.includes(a.id);
      rows.push({ k: a.name, v: !a.on ? 'off' : halted ? (a.armed ? 'armed, but the bot is stopped' : 'NOT armed') : gone ? 'armed · NOT in NinjaTrader: check its connection' : m.paused ? (a.armed ? 'running · paused (keep-alive only)' : 'running · NOT armed') : a.armed ? 'running · armed' : 'running · NOT armed',
        lvl: !a.on ? '' : halted ? 'late' : gone ? 'late' : a.armed ? 'ok' : 'late' });
    }
    if (!m.acc.length) rows.push({ k: 'Accounts', v: 'no word in this post', lvl: '' });
    if (num(core.price)) {
      const pa = num(core.t) ? now - core.t : null;
      rows.push({ k: 'Price', v: `${px(core.price)}${core.psym ? ` (${String(core.psym).slice(0, 24)})` : ''}${pa != null ? ` · ${ago(pa)}` : ''}${m.stale ? ' · bars stale' : ''}`,
        lvl: m.stale ? 'late' : '' });
    }
    if (rp.market_open === false) rows.push({ k: 'Market', v: 'closed', lvl: '' });
    const ms = String(core.model_state || obj(core.pc).model_state || '').trim();
    if (ms && !m.paused) rows.push({ k: 'Doing', v: ms.slice(0, 160), lvl: '' });
    const tr = obj(x.tr);
    if (num(tr.entry_t) || num(tr.exit_t)) {
      const open = tr.open || !num(tr.exit_t);
      rows.push({ k: 'Last trade', v: `${nameOf(String(tr.acct || tr.member || 'lit'))} ${String(tr.side || '').toUpperCase()} ${open ? 'open' : `closed ${usd(tr.usd)}`} · ${clock(open ? tr.entry_t : tr.exit_t)}`.replace(/\s+/g, ' '), lvl: '' });
    } else rows.push({ k: 'Last trade', v: 'not in the last report', lvl: '' });
    const ev = Array.isArray(x.ev) ? x.ev : [];
    if (ev.length) rows.push({ k: 'Last restart', v: `${String(ev[0][2] || ev[0][1] || '').slice(0, 80)} · ${clock(ev[0][0])}`, lvl: '' });
    const pb = Array.isArray(core.pb) ? core.pb : null;
    if (pb) rows.push({ k: 'PC power', v: `${pb[0] === 1 ? 'charger in' : pb[0] === 0 ? 'ON BATTERY: plug the charger in' : 'charger: no word'}${num(pb[1]) != null ? ` · battery ${pb[1]}%` : ''}`, lvl: pb[0] === 0 ? 'late' : '' });
    const pw = (Array.isArray(core.pw) ? core.pw : []).filter((r) => Array.isArray(r) && num(r[0]) && typeof r[1] === 'string');
    const why = pw.find((r) => r[1] === 'a0' || 'xus'.includes(r[1][0])) || pw[0];
    if (why) rows.push({ k: 'Last sleep / restart', v: `the PC ${PW[why[1]] || PW[why[1][0]] || why[1]} · ${clock(why[0])}`, lvl: 'xs'.includes(why[1][0]) || why[1] === 'a0' ? 'late' : '' });
    rows.push({ k: 'This phone', v: s.mode === 'live' ? 'listening live' : s.mode === 'poll' ? 'stream down: checking every 60 s' : 'connecting…', lvl: s.mode === 'live' ? 'ok' : '' });
    return { m, rows };
  }
  const NOTE = 'The PC posts every 15 min (every 10 min 9:25 AM-4:10 PM ET on weekdays) and instantly when the bot stops or starts, an account is armed or disarmed, or NinjaTrader drops. This light listens live, so it is only as fresh as the PC\'s last post: if the PC loses power or internet, it goes Late after the missed check-in and red after 40 min.';

  /* ---- the ntfy messages -> state (pure, also in node) ---- */
  const SLIM = ['t', 'nx', 'stop', 'price', 'psym', 'model_state', 'ar', 'pb', 'pw', 'pulse', 'ep'];
  function slim(j) {
    const o = {};
    for (const k of SLIM) if (j[k] != null) o[k] = j[k];
    const pc = obj(j.pc), rp = obj(j.reporter);
    o.pc = { running: pc.running, model_state: pc.model_state };
    o.reporter = { t: rp.t, server: rp.server, nt: rp.nt, nc: rp.nc, market_open: rp.market_open, problems: Array.isArray(rp.problems) ? rp.problems.slice(0, 8) : [] };
    o.pc_verdict = { code: obj(j.pc_verdict).code };
    const nta = Array.isArray(obj(j.nt).a) ? obj(j.nt).a.filter((r) => Array.isArray(r) && r.length > 1) : null;
    if (nta && nta.length) o.nti = nta.map((r) => (r[1] == null ? '' : String(r[1]).slice(0, 24))).slice(0, 8);
    return o;
  }
  /** day-1222-f-truth: the GUARD pause event (ab.h in the core post, brd.ev in an ext), newest first, into ext.ep; sticky until its
   *  date (the post keeps only its last few events) or a newer resume event. k7 rows say whether the keep-alive is on. */
  function pauseFold(e, xx) {
    const evs = [...(typeof xx.model_state === 'string' && num(xx.t) ? [[xx.t, xx.model_state]] : []), ...(Array.isArray(obj(xx.ab).h) ? obj(xx.ab).h.map((r) => Array.isArray(r) && [r[0], r[2]]) : []),
      ...(Array.isArray(obj(xx.brd).ev) ? obj(xx.brd).ev.map((r) => Array.isArray(r) && [r[0], r[3]]) : [])].filter((r) => r && num(r[0])).sort((a, b) => b[0] - a[0]);
    let p = null, lifted = false;
    for (const r of evs) { if (/entries resumed|pause lifted|resume_entries (?:done|sent|ok)/i.test(String(r[1]))) { lifted = true; break; } p = pauseText(r[1], r[0]); if (p) break; }
    if (lifted) delete e.ep;
    if (p) e.ep = { ...p, ka: isObj(e.ep) && e.ep.ka != null ? e.ep.ka : null };
    const k7 = Array.isArray(obj(xx.k7).a) ? obj(xx.k7).a : [];
    if (isObj(e.ep) && k7.length) e.ep.ka = k7.some((r) => isObj(r) && r.on === true);
  }
  /** fold one ntfy message ({id, time, event, message}) into st; true = the light may have changed */
  function fold(st, m, j, nowS) {
    const now = num(nowS) || Date.now() / 1000, t = num(+m.time);
    if (!isObj(j) || !t || t > now + SKEW_S || (num(j.t) && j.t > now + SKEW_S)) return false;
    if (j.kind === 'le-live') {
      if (t < (st.heardT || 0)) return false;
      st.core = slim(j); st.heardT = t; st.id = String(m.id || '');
      pauseFold(st.ext = obj(st.ext), j);
      return true;
    }
    if (j.kind === 'le-live-ext' && t >= ((st.ext && st.ext.t) || 0)) {
      const xx = obj(j.x), e = st.ext = obj(st.ext);
      const brd = obj(xx.brd);
      pauseFold(e, xx);
      if (Array.isArray(brd.ev)) {
        const ev = brd.ev.filter((r) => Array.isArray(r) && num(r[0]) && /bot_started|self_heal|restart|bot_stopped/.test(String(r[1])));
        if (ev.length || !e.ev) e.ev = ev.slice(0, 3).map((r) => [r[0], String(r[1]).slice(0, 24), String(r[3] || r[1]).slice(0, 80)]);
      }
      const bt = Array.isArray(xx.board_trades) ? xx.board_trades.filter(isObj) : null;
      if (bt && bt.length) {
        const tr = bt.slice().sort((a, b) => (num(b.exit_t) || num(b.entry_t) || 0) - (num(a.exit_t) || num(a.entry_t) || 0))[0];
        e.tr = { acct: tr.acct, member: tr.member, side: tr.side, entry_t: tr.entry_t, exit_t: tr.exit_t, usd: tr.usd, open: tr.open };
      }
      if (Array.isArray(obj(xx.ck).nt)) e.ckn = obj(xx.ck).nt.slice(0, 3);
      e.t = Math.max(e.t || 0, t);
      return true;
    }
    return false;
  }

  /* ---- signatures (the pc_feed.js rule: le-status-v1 + the text before ,"sg":"...") ---- */
  const SIG_FIELD = ',"sg":"', SIG_RX = /^[A-Za-z0-9_-]{86}$/, VK_RX = /^[A-Za-z0-9_-]{87}$/;
  const unb64u = (s) => { const b = atob(String(s).replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((String(s).length + 3) % 4)); const u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; };
  const KEYS = new Map();
  const subtle = () => (typeof crypto !== 'undefined' && crypto.subtle) || null;
  const keyOf = (vk) => { if (!KEYS.has(vk)) KEYS.set(vk, subtle().importKey('raw', unb64u(vk), { name: 'ECDSA', namedCurve: 'P-256' }, false, ['verify'])); return KEYS.get(vk); };
  async function verify(text, vk) {
    try {
      const t = String(text || '');
      if (!t.endsWith('"}') || !VK_RX.test(String(vk || '')) || !subtle()) return false;
      const i = t.lastIndexOf(SIG_FIELD); if (i <= 0) return false;
      const sig = t.slice(i + SIG_FIELD.length, -2); if (!SIG_RX.test(sig)) return false;
      return await subtle().verify({ name: 'ECDSA', hash: 'SHA-256' }, await keyOf(vk), unb64u(sig), new TextEncoder().encode('le-status-v1\n' + t.slice(0, i) + '}'));
    } catch (e) { return false; }
  }

  const API = { model, detail, fold, slim, accounts, verify, ago, hidden, NOTE, GRACE_S, SILENT_S, NX_DEF };
  if (typeof module !== 'undefined' && module.exports) { module.exports = API; return; }
  root.BOTLIGHT = API;
  if (typeof document === 'undefined') return;

  /* the page */
  const CSS = `
[data-botlight]{display:flex;align-items:center;min-height:44px;max-width:100%;position:relative;z-index:2}
.h8-hero>[data-botlight]{position:absolute;left:0;right:0;top:calc(env(safe-area-inset-top,0px) + 54px)}
.bl-pill{--bl-bg:#121518;--bl-ink:#edf0f3;--bl-sub:#b0b3b6;--bl-line:#3b3e41;--bl-on:#77db89;--bl-late:#f59541;--bl-bad:#ff6b78;--bl-wait:#929598;
  display:inline-flex;align-items:center;gap:8px;min-height:44px;max-width:100%;padding:0 14px 0 12px;border-radius:999px;border:1px solid var(--bl-line);
  background:var(--bl-bg);color:var(--bl-ink);font:600 13px/1.2 Inter,system-ui,-apple-system,sans-serif;letter-spacing:.01em;cursor:pointer;
  box-shadow:0 0 0 1px rgba(122,125,128,.10),0 4px 18px rgba(122,125,128,.18);-webkit-tap-highlight-color:transparent;text-align:left;box-sizing:border-box}
.bl-pill:focus-visible{outline:2px solid #7a7d80;outline-offset:2px}
.bl-pill .bl-t{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
.bl-pill .bl-w{font-weight:800}
.bl-dot{flex:0 0 auto;width:10px;height:10px;border-radius:50%;background:var(--bl-wait);position:relative}
.bl-pill[data-lvl=ok] .bl-dot{background:var(--bl-on);box-shadow:0 0 10px var(--bl-on)}
.bl-pill[data-lvl=ok] .bl-w{color:var(--bl-on)}
.bl-pill[data-lvl=warn] .bl-dot,.bl-pill[data-lvl=late] .bl-dot{background:var(--bl-late);box-shadow:0 0 10px var(--bl-late)}
.bl-pill[data-lvl=warn] .bl-w,.bl-pill[data-lvl=late] .bl-w{color:var(--bl-late)}
.bl-pill[data-lvl=bad]{border-color:var(--bl-bad)}
.bl-pill[data-lvl=bad] .bl-dot{background:var(--bl-bad);box-shadow:0 0 10px var(--bl-bad)}
.bl-pill[data-lvl=bad] .bl-w{color:var(--bl-bad)}
.bl-pill[data-live="1"][data-lvl=ok] .bl-dot::after{content:"";position:absolute;inset:-4px;border-radius:50%;border:2px solid var(--bl-on);opacity:0;animation:blPing 2.4s ease-out infinite}
@keyframes blPing{0%{transform:scale(.6);opacity:.7}100%{transform:scale(1.6);opacity:0}}
@media (prefers-reduced-motion:reduce){.bl-pill .bl-dot::after{animation:none!important;display:none}}
[data-theme=light] .bl-pill,.bl-onlight .bl-pill,[data-theme=light] .bl-sheet,.bl-onlight .bl-sheet{--bl-bg:#fff;--bl-ink:#16191c;--bl-sub:#54575a;--bl-line:#c0c3c6;--bl-on:#1d7a3a;--bl-late:#8a4000;--bl-bad:#b3261e;--bl-wait:#65686b}
[data-theme=dark] .bl-pill,[data-theme=dark] .bl-sheet{--bl-bg:#121518;--bl-ink:#edf0f3;--bl-sub:#b0b3b6;--bl-line:#3b3e41;--bl-on:#77db89;--bl-late:#f59541;--bl-bad:#ff6b78;--bl-wait:#929598}
.bl-veil{position:fixed;inset:0;z-index:2147483000;background:rgba(0,0,0,.62);display:flex;align-items:flex-end;justify-content:center}
.bl-veil[hidden]{display:none}
.bl-sheet{--bl-bg:#121518;--bl-ink:#edf0f3;--bl-sub:#b0b3b6;--bl-line:#3b3e41;--bl-on:#77db89;--bl-late:#f59541;--bl-bad:#ff6b78;--bl-wait:#929598;
  width:100%;max-width:560px;max-height:86vh;overflow-y:auto;overscroll-behavior:contain;box-sizing:border-box;padding:18px 16px calc(18px + env(safe-area-inset-bottom,0px));
  background:var(--bl-bg);color:var(--bl-ink);border:1px solid var(--bl-line);border-bottom:0;border-radius:22px 22px 0 0;box-shadow:0 -10px 40px rgba(122,125,128,.25);
  font:400 14px/1.4 Inter,system-ui,-apple-system,sans-serif}
.bl-hd{display:flex;align-items:center;gap:10px;margin-bottom:4px}
.bl-hd h2{margin:0;font-size:22px;font-weight:800;flex:1;min-width:0}
.bl-sheet[data-lvl=ok] h2{color:var(--bl-on)}.bl-sheet[data-lvl=late] h2,.bl-sheet[data-lvl=warn] h2{color:var(--bl-late)}.bl-sheet[data-lvl=bad] h2{color:var(--bl-bad)}
.bl-sheet[data-lvl=ok] .bl-dot{background:var(--bl-on)}.bl-sheet[data-lvl=late] .bl-dot,.bl-sheet[data-lvl=warn] .bl-dot{background:var(--bl-late)}.bl-sheet[data-lvl=bad] .bl-dot{background:var(--bl-bad)}
.bl-x{min-width:44px;min-height:44px;border-radius:50%;border:1px solid var(--bl-line);background:transparent;color:var(--bl-ink);font:600 20px/1 system-ui;cursor:pointer}
.bl-sub{color:var(--bl-sub);margin:0 0 12px;overflow-wrap:anywhere}
.bl-rows{list-style:none;margin:0;padding:0;border:1px solid var(--bl-line);border-radius:16px;overflow:hidden}
.bl-rows li{display:flex;justify-content:space-between;gap:12px;padding:10px 12px;border-top:1px solid rgba(122,125,128,.18)}
.bl-rows li:first-child{border-top:0}
.bl-rows .k{color:var(--bl-sub);flex:0 0 38%;min-width:0;overflow-wrap:anywhere}
.bl-rows .v{text-align:right;flex:1;min-width:0;overflow-wrap:anywhere;font-weight:600}
.bl-rows li[data-lvl=ok] .v{color:var(--bl-on)}.bl-rows li[data-lvl=late] .v{color:var(--bl-late)}.bl-rows li[data-lvl=bad] .v{color:var(--bl-bad)}
.bl-note{color:var(--bl-sub);font-size:12.5px;margin:12px 2px}
.bl-ops{display:flex;align-items:center;justify-content:center;min-height:44px;border-radius:14px;border:1px solid var(--bl-line);color:var(--bl-ink);text-decoration:none;font-weight:700}
.bl-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}`;

  const S = { core: null, heardT: 0, id: '', ext: {}, mode: 'idle', keys: [], feed: null, ac: null, poll: 0, retry: 0, tick: 0, watch: 0, last: 0, seen: new Set(), q: Promise.resolve(), lvl: '', back: 30000, off: null };
  const nowS = () => Date.now() / 1000;
  const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  function load() {
    try { const j = JSON.parse(localStorage.getItem(KEY) || 'null'); if (isObj(j) && isObj(j.core) && num(j.heardT)) { S.core = j.core; S.heardT = j.heardT; S.id = String(j.id || ''); S.ext = obj(j.ext); }
      if (isObj(j) && Array.isArray(j.keys)) S.handed = j.keys.filter((k) => VK_RX.test(String(k))).slice(0, 4); } catch (e) { /* none */ }
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify({ core: S.core, heardT: S.heardT, id: S.id, ext: S.ext, keys: S.handed || [] })); } catch (e) { /* private mode */ } }

  let pills = [], veil = null, sheet = null, live = null, opener = null;
  function mount() {
    if (!document.getElementById('bl-css')) { const st = el('style'); st.id = 'bl-css'; st.textContent = CSS; document.head.appendChild(st); }
    pills = [];
    document.querySelectorAll('[data-botlight]').forEach((slot) => {
      if (slot.querySelector('.bl-pill')) { pills.push(slot.querySelector('.bl-pill')); return; }
      const b = el('button', 'bl-pill'); b.type = 'button'; b.setAttribute('aria-haspopup', 'dialog'); b.dataset.lvl = 'wait';
      b.appendChild(el('span', 'bl-dot')).setAttribute('aria-hidden', 'true');
      const t = b.appendChild(el('span', 'bl-t')); t.setAttribute('aria-hidden', 'true'); t.appendChild(el('span', 'bl-w')); t.appendChild(el('span', 'bl-r'));
      b.addEventListener('click', () => openSheet(b));
      slot.appendChild(b); pills.push(b);
    });
    if (!live) { live = el('span', 'bl-sr'); live.setAttribute('role', 'status'); live.setAttribute('aria-live', 'polite'); document.body.appendChild(live); }
    shade();
  }
  function shade() {   // a light page (agency, the planner's light theme) gets the light pill; [data-theme] wins in CSS
    try {
      const c = getComputedStyle(document.body).backgroundColor, m = /rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/.exec(c || '');
      const lum = m && (m[4] == null || +m[4] > 0.5) ? (0.2126 * m[1] + 0.7152 * m[2] + 0.0722 * m[3]) / 255 : 0;
      document.documentElement.classList.toggle('bl-onlight', lum > 0.6);
    } catch (e) { /* keep */ }
  }
  function render() {
    const m = model(isObj(S.core) ? { ...S.core, epx: obj(S.ext).ep, stand: S.stand } : S.core, S.heardT, nowS(), S.off);
    for (const b of pills) {
      b.dataset.lvl = m.lvl; b.dataset.live = S.mode === 'live' ? '1' : '0';
      const parts = m.text.split(' · '), w = b.querySelector('.bl-w'), r = b.querySelector('.bl-r');
      w.textContent = parts[0]; r.textContent = parts.length > 1 ? ' · ' + parts.slice(1).join(' · ') : '';
      b.setAttribute('aria-label', m.aria);
    }
    if (live && S.lvl && S.lvl !== m.lvl) live.textContent = m.aria.replace(' Tap for details.', '');
    S.lvl = m.lvl;
    if (veil && !veil.hidden) fillSheet();
  }
  function fillSheet() {
    const d = detail({ core: S.core, heardT: S.heardT, ext: S.ext, mode: S.mode, off: S.off, stand: S.stand }, nowS());
    sheet.dataset.lvl = d.m.lvl;
    sheet.querySelector('h2').textContent = d.m.word === 'Checking' ? 'Checking the bot' : d.m.word;
    sheet.querySelector('.bl-sub').textContent = d.m.has ? d.m.aria.replace(' Tap for details.', '') : 'Waiting for the PC\'s first post on this phone.';
    const ul = sheet.querySelector('.bl-rows'); ul.textContent = '';
    for (const r of d.rows) { const li = el('li'); if (r.lvl) li.dataset.lvl = r.lvl; li.appendChild(el('span', 'k', r.k)); li.appendChild(el('span', 'v', r.v)); ul.appendChild(li); }
  }
  function openSheet(from) {
    opener = from;
    if (!veil) {
      veil = el('div', 'bl-veil'); veil.hidden = true;
      sheet = veil.appendChild(el('div', 'bl-sheet')); sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-modal', 'true'); sheet.setAttribute('aria-labelledby', 'blH');
      const hd = sheet.appendChild(el('div', 'bl-hd'));
      hd.appendChild(el('span', 'bl-dot')).setAttribute('aria-hidden', 'true');
      hd.appendChild(el('h2')).id = 'blH';
      const x = hd.appendChild(el('button', 'bl-x', '×')); x.type = 'button'; x.setAttribute('aria-label', 'Close the bot details');
      x.addEventListener('click', closeSheet);
      sheet.appendChild(el('p', 'bl-sub'));
      sheet.appendChild(el('ul', 'bl-rows'));
      sheet.appendChild(el('p', 'bl-note', NOTE));
      const a = sheet.appendChild(el('a', 'bl-ops', 'Open Bots HQ')); a.href = new URL('bots.html', ME).href;   // 12-18: a current page, never the retired Ops page (aegis/)
      veil.addEventListener('click', (e) => { if (e.target === veil) closeSheet(); });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && veil && !veil.hidden) closeSheet(); });
      document.body.appendChild(veil);
    }
    fillSheet();
    veil.hidden = false;
    document.documentElement.style.overflow = 'hidden';
    sheet.querySelector('.bl-x').focus();
  }
  function closeSheet() {
    if (!veil) return;
    veil.hidden = true; document.documentElement.style.overflow = '';
    if (opener) try { opener.focus(); } catch (e) { /* gone */ }
  }

  /* ---- the stream ---- */
  const ME = (document.currentScript && document.currentScript.src) || document.baseURI;
  const base = () => `${String(S.feed.ntfy || 'https://ntfy.sh').replace(/\/+$/, '')}/${encodeURIComponent(S.feed.topic)}`;
  // after this phone's last post (its id; ntfy keeps 12 h), else the last 70 min (the core + ext posts, ~40 KB)
  const since = () => (S.id && /^[A-Za-z0-9]{6,20}$/.test(S.id) && nowS() - S.heardT < 4200 ? S.id : '70m');
  function take(m) {   // one ntfy message object, in arrival order (verification is async: a queue keeps the order)
    if (!isObj(m) || (m.event && m.event !== 'message') || typeof m.message !== 'string' || (m.id && S.seen.has(m.id))) return;
    if (m.id) S.seen.add(m.id);
    S.q = S.q.then(async () => {
      let j; try { j = JSON.parse(m.message); } catch (e) { return; }
      if (S.keys.length && S.canSign) {
        let ok = false;
        for (const k of S.keys) if (await verify(m.message, k)) { ok = true; break; }
        if (!ok) return;
        if (isObj(j) && j.kind === 'le-key-rotate' && VK_RX.test(String(j.new || '')) && !S.keys.includes(j.new)) { S.keys.push(j.new); S.handed = [...(S.handed || []), j.new].slice(-4); save(); return; }
      }
      if (fold(S, m, j, nowS())) { save(); render(); }
    }).catch(() => {});
  }
  function stopStream() { if (S.ac) { const ac = S.ac; S.ac = null; try { ac.abort(); } catch (e) { /* done */ } } clearTimeout(S.watch); }
  function stopAll() { stopStream(); clearInterval(S.poll); S.poll = 0; clearTimeout(S.retry); clearInterval(S.tick); S.tick = 0; }
  function arm(ac) { clearTimeout(S.watch); S.watch = setTimeout(() => { if (S.ac === ac) { stopStream(); fallback(); } }, WATCH_MS); }   // ntfy's keepalive is every 45 s
  /* ntfy's JSON stream (GET <topic>/json, a message a line, kept open; a whole answer = a stream that ended): the cached posts since
     this phone's last one, then each new post the moment the PC sends it */
  async function stream() {
    if (!S.feed || document.hidden) return;
    stopStream();
    const ac = typeof AbortController !== 'undefined' ? new AbortController() : null;
    S.ac = ac || {};
    const mine = S.ac, alive = () => { if (S.ac !== mine) return; arm(mine); if (S.mode !== 'live') { S.mode = 'live'; S.back = 30000; clearInterval(S.poll); S.poll = 0; render(); } };
    setTimeout(() => { if (S.ac === mine && (!S.core || nowS() - S.heardT > 4200)) pollOnce('3h'); }, 6000);   // a PC quiet 70+ min: its last post
    try {
      const r = await fetch(`${base()}/json?since=${since()}`, { cache: 'no-store', signal: ac ? ac.signal : undefined });
      if (!r.ok || !r.body || !r.body.getReader) throw new Error('no stream');
      alive();
      const rd = r.body.getReader(), dec = new TextDecoder();
      let buf = '';
      for (;;) {
        const { value, done } = await rd.read();
        if (done || S.ac !== mine) break;
        buf += dec.decode(value, { stream: true });
        for (let i = buf.indexOf('\n'); i >= 0; i = buf.indexOf('\n')) {
          const line = buf.slice(0, i); buf = buf.slice(i + 1);
          if (!line.trim()) continue;
          alive();
          try { take(JSON.parse(line)); } catch (e) { /* not JSON */ }
        }
      }
      if (buf.trim() && S.ac === mine) try { take(JSON.parse(buf)); } catch (e) { /* cut */ }
    } catch (e) { /* aborted, offline or no stream */ }
    if (S.ac === mine) { S.ac = null; clearTimeout(S.watch); fallback(); }
  }
  async function pollOnce(win) {
    if (!S.feed || document.hidden) return;
    try {
      const r = await fetch(`${base()}/json?poll=1&since=${win || since()}`, { cache: 'no-store' });
      if (!r.ok) return;
      for (const line of (await r.text()).split('\n')) { if (!line.trim()) continue; try { take(JSON.parse(line)); } catch (e) { /* skip */ } }
      await S.q;
      if (win === '3h' && (!S.core || nowS() - S.heardT > 3 * 3600)) pollOnce('12h');
    } catch (e) { /* offline: the cache stays, the light ages */ }
  }
  function fallback() {
    if (document.hidden) return;
    if (S.mode !== 'poll') { S.mode = 'poll'; render(); }
    if (!S.poll) { pollOnce(); S.poll = setInterval(pollOnce, POLL_MS); }
    clearTimeout(S.retry);
    S.retry = setTimeout(stream, S.back);                // try the live stream again: 30 s, 60 s ... at most 5 min
    S.back = Math.min(S.back * 2, 300000);
  }
  function resume() {
    if (document.hidden || !S.feed) return;
    render();
    if (!S.tick) S.tick = setInterval(render, 20000);   // the ages move without a post ("heard 3 min ago", Late, Not heard)
    S.mode = 'idle'; S.back = 30000;
    stream();
  }
  async function start() {
    load(); mount(); render();
    // the planned PC-off days (?t= = network only in the worker, never a stale copy); offline = none, the normal light
    fetch(new URL('../pc_off.json?t=' + Math.floor(Date.now() / 60000), ME).href, { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null)).then((o) => {
      if (isObj(o) && Array.isArray(o.days)) { S.off = o.days.map(String).filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d)).slice(0, 400); render(); }
    }).catch(() => { /* offline: no planned days */ });
    fetch(new URL('trading_state.json', ME).href, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((o) => { if (isObj(o) && isObj(o.pause)) { S.stand = o.pause; render(); } }).catch(() => { /* offline: the PC's own date */ });
    try {
      const r = await fetch(new URL('../status_feed.json', ME).href, { cache: 'no-cache' });
      const f = r.ok ? await r.json() : null;
      if (isObj(f) && /^[A-Za-z0-9_-]{1,64}$/.test(String(f.topic || '')) && /^https:\/\//.test(String(f.ntfy || 'https://ntfy.sh'))) S.feed = f;
    } catch (e) { /* offline */ }
    if (!S.feed) return;
    let mine = []; try { mine = JSON.parse(localStorage.getItem('olympus.pc_vks') || '[]'); } catch (e) { /* none */ }
    S.keys = [...new Set([S.feed.vk, ...(S.feed.vks || []), ...(S.feed.vk && Array.isArray(mine) ? mine : []), ...(S.feed.vk ? S.handed || [] : [])].filter((k) => VK_RX.test(String(k || ''))))];
    try { S.canSign = !!(S.keys.length && subtle() && await keyOf(S.keys[0])); } catch (e) { S.canSign = false; KEYS.clear(); }
    document.addEventListener('visibilitychange', () => { if (document.hidden) { stopAll(); S.mode = 'idle'; } else resume(); });
    window.addEventListener('pagehide', stopAll);
    window.addEventListener('pageshow', (e) => { if (e.persisted) resume(); });
    new MutationObserver(shade).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'class'] });
    resume();
  }
  root.BOTLIGHT.state = () => ({ core: S.core, heardT: S.heardT, ext: S.ext, mode: S.mode, keys: S.keys.length });
  root.BOTLIGHT.open = () => pills[0] && openSheet(pills[0]);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})(typeof window !== 'undefined' ? window : globalThis);
