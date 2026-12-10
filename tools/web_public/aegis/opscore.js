// AEGIS ops core (ES module, no DOM, no network): the PC's live state as SEPARATE signals, never one green light.
// Input = the newest lite live post (kind "le-live", read by ../pc_feed.js from the public status topic) or null. A signal the post does not carry says
// so ("not in the post") and is never guessed. Optional blocks of a newer PC: lite.argus { state, incidents[] }, lite.ver / reporter.commit (deployed version).
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const str = (v, n) => (typeof v === 'string' ? v : typeof v === 'number' && Number.isFinite(v) ? String(v) : '').replace(/\s+/g, ' ').trim().slice(0, n || 160);
export const WATCHDOG = ['HEALTHY', 'DEGRADED', 'DATA_STALE', 'ORDER_CONNECTION_LOST', 'RECOVERY_PENDING', 'RECOVERING', 'RECONCILING', 'TRADING_BLOCKED', 'HUMAN_ACTION_REQUIRED'];
const BOT_NAMES = { lit: 'LIT (Zlarior)', atlas: 'ATLAS', of: 'Order flow' };
// hidden bots never get a row (engine/hidden_bots.py ids; the site is public)
const HIDDEN_AR = new Set(['blitz', 'acct_c', 'account_c', 'scalp']);

export function span(s) {
  const v = num(s); if (v == null) return 'unknown';
  const a = Math.max(0, Math.round(v));
  if (a < 90) return a + ' s'; if (a < 5400) return Math.round(a / 60) + ' min'; if (a < 172800) return Math.round(a / 3600) + ' h'; return Math.round(a / 86400) + ' days';
}
const sig = (id, label, value, level, note) => ({ id, label, value, level, note: note || '' });

// -> { rows: [signal], arm: [signal], argus: { state, level, incidents: [{t, text}] } | null, age: seconds | null }
export function argusSignals(lite, nowS) {
  const now = num(nowS) != null ? nowS : Date.now() / 1000;
  if (!isObj(lite)) return { rows: [], arm: [], argus: null, age: null, none: true };
  const pc = isObj(lite.pc) ? lite.pc : {}, rp = isObj(lite.reporter) ? lite.reporter : {}, vd = isObj(lite.pc_verdict) ? lite.pc_verdict : {};
  const probs = Array.isArray(rp.problems) ? rp.problems.map((x) => String(x)) : [];
  const rows = [];
  const rt = num(rp.t) || num(lite.rt), age = rt ? now - rt : null;
  rows.push(sig('reporter', 'PC reporter (last look)', age == null ? 'unknown' : span(age) + ' ago', age == null ? 'warn' : age <= 20 * 60 ? 'ok' : age <= 3600 ? 'warn' : 'bad', 'The small program that posts the PC status every ~15 minutes. Old = the PC is off, asleep or offline.'));
  const hbT = num(lite.t) || num(pc.t), hbAge = hbT ? now - hbT : null;
  const run = pc.running === true ? 'running' : pc.running === false ? 'stopped' : 'not in the post';
  rows.push(sig('bot', 'Bot (strategy process)', run, pc.running === true ? 'ok' : pc.running === false ? (rp.market_open === false ? 'info' : 'bad') : 'warn', 'The bot\'s own word.' + (rp.server === false ? ' Its server did not answer the reporter.' : '')));
  rows.push(sig('server', 'Bot server answers', rp.server === true ? 'yes' : rp.server === false ? 'no' : 'not in the post', rp.server === true ? 'ok' : rp.server === false ? 'bad' : 'warn', 'The reporter asked the bot server directly.'));
  rows.push(sig('beat', 'Bot heartbeat', hbAge == null ? 'unknown' : span(hbAge) + ' ago', hbAge == null ? 'warn' : hbAge <= 15 * 60 ? 'ok' : 'bad', 'The bot beats every 5 minutes; older than 15 min = it is not reporting.'));
  const barAge = num(pc.bar_age_s) != null ? num(pc.bar_age_s) : num(rp.bar_age_s);
  const stale = probs.includes('feed_stale') || vd.code === 'FEED';
  rows.push(sig('bars', 'Bars fresh', stale ? 'FEED STALE' : barAge != null ? span(barAge) + ' old' : rp.market_open === false ? 'market closed' : 'not in the post', stale ? 'bad' : barAge != null ? (barAge <= 300 ? 'ok' : 'bad') : rp.market_open === false ? 'info' : 'warn',
    stale ? str(vd.reason, 140) || 'No fresh NinjaTrader bars: no new entries.' : barAge != null ? 'Age of the last 1-minute bar (limit 5 min while the market is open).' : 'The post carries no bar age; only the stale flag is checked.'));
  rows.push(sig('nt', 'NinjaTrader running', rp.nt === true ? 'yes' : rp.nt === false ? 'no' : 'not in the post', rp.nt === true ? 'ok' : rp.nt === false ? (rp.market_open === false ? 'warn' : 'bad') : 'warn', 'A process check on the PC. It does not prove the data or order connection is up.'));
  rows.push(sig('market', 'Market open', rp.market_open === true ? 'yes' : rp.market_open === false ? 'no (closed or break)' : 'not in the post', 'info', 'The reporter\'s own session clock.'));
  const pos = pc.position;
  rows.push(sig('position', 'Open position', pos == null ? 'not in the post' : typeof pos === 'object' ? (Object.keys(pos).length ? str(JSON.stringify(pos), 120) : 'flat') : (str(pos, 80) || 'flat'), pos == null ? 'warn' : 'info', 'What the bot says it holds. NinjaTrader\'s own word is on the Trading pages.'));
  const ver = str(rp.commit || lite.ver || lite.commit || (isObj(lite.deploy) ? lite.deploy.commit : '') || pc.version, 40);
  rows.push(sig('version', 'Deployed version', ver || 'not in the post', ver ? 'info' : 'warn', ver ? 'The code the PC runs.' : 'The cloud cannot see the PC\'s running commit yet (a version field in the post is the fix).'));
  if (rp.why) rows.push(sig('why', 'Why it is down', str(rp.why, 200), 'bad', 'The PC\'s own reason (last log error, exit codes, dead-man).'));
  if (probs.length) rows.push(sig('problems', 'Problems the PC sees', probs.join(', '), 'bad', 'Codes from the reporter.'));
  // armed per account: lite.ar = { bot id: [on, armed] }
  const arm = [];
  if (isObj(lite.ar)) for (const k of Object.keys(lite.ar).slice(0, 12)) {
    const v = lite.ar[k]; if (!Array.isArray(v) || HIDDEN_AR.has(String(k).toLowerCase())) continue;
    const on = !!+v[0], armed = !!+v[1];
    arm.push(sig('ar_' + k, BOT_NAMES[k] || str(k, 20), armed ? 'armed' : on ? 'on, not armed' : 'off', armed ? 'ok' : on ? 'warn' : 'info', 'on = the bot runs; armed = it may place orders on its account.'));
  }
  // ARGUS (the watchdog of a newer PC), only when the post carries it
  let argus = null;
  if (isObj(lite.argus)) {
    const st = String(lite.argus.state || '').toUpperCase(), ok = WATCHDOG.includes(st);
    const lvl = st === 'HEALTHY' ? 'ok' : st === 'DEGRADED' || st === 'RECOVERING' || st === 'RECONCILING' || st === 'RECOVERY_PENDING' ? 'warn' : ok ? 'bad' : 'warn';
    const inc = (Array.isArray(lite.argus.incidents) ? lite.argus.incidents : []).slice(0, 12).filter(isObj).map((x) => ({ t: num(x.t), text: str(x.text || x.what || x.kind, 200), cls: str(x.class || x.cls, 30) })).filter((x) => x.text);
    argus = { state: ok ? st : str(st, 30) || 'UNKNOWN', known: ok, level: lvl, incidents: inc };
  }
  return { rows, arm, argus, age, none: false };
}
