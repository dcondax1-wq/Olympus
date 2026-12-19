/* PERSONAL > GOOGLE (day-1219-google): live Gmail + Google Calendar on the Personal page, with the owner's OWN Google sign-in.
 *   import('./personal_google.js?v=1').then((m) => m.mount(document.getElementById('pGoogle'), { onCounts }))
 * Data flows from Google straight to this browser and nowhere else (the site is PUBLIC): the only hosts this file talks to are
 * accounts.google.com (sign-in redirect), gmail.googleapis.com and www.googleapis.com. No Google script is loaded.
 * Sign-in = OAuth 2.0 implicit flow for client-side web apps (response_type=token): redirect out, come back with #access_token.
 *   - the token lives in sessionStorage only (1 h); never localStorage, never a cookie, never sent anywhere but Google
 *   - the Client ID (not a secret, but kept out of the repo) is pasted once: localStorage 'ren.personal.google.client'
 *   - email: counts may be cached ('ren.personal.google.counts'); sender / subject / snippets are kept in memory only
 *   - calendar: titles + times only (no description, attendees, links) cached 1 h in 'ren.personal.google.events';
 *     renaissance/plancal.js reads the same cache and shows it in the Planner as a read-only 'Google' calendar
 * Everything from Google goes into the page as text (textContent), never markup.
 * api.onCounts({ unread, nextEvent: { title, start, allDay, when } | null }) feeds the Personal Today strip. */

const AUTH = 'https://accounts.google.com/o/oauth2/v2/auth';
const GMAIL = 'https://gmail.googleapis.com/gmail/v1/users/me';
const CAL = 'https://www.googleapis.com/calendar/v3';
const SCOPES = 'https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/calendar.readonly';
export const K = { client: 'ren.personal.google.client', events: 'ren.personal.google.events', counts: 'ren.personal.google.counts',
  token: 'ren.personal.google.token', state: 'ren.personal.google.state', mode: 'ren.personal.google.mode' };
const CACHE_MS = 3600 * 1000, DAYS = 8;

const ls = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* blocked */ } }, del(k) { try { localStorage.removeItem(k); } catch (e) { /* */ } } };
const ss = { get(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { sessionStorage.setItem(k, v); return true; } catch (e) { return false; } }, del(k) { try { sessionStorage.removeItem(k); } catch (e) { /* */ } } };
const json = (s) => { try { return JSON.parse(s); } catch (e) { return null; } };

/* ---------------------------------------------------------------- small helpers */
function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat()) if (c != null && c !== false) e.append(c.nodeType ? c : document.createTextNode(String(c)));
  return e;
}
const pad = (n) => String(n).padStart(2, '0');
const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const addDays = (d, n) => { const x = new Date(d.getFullYear(), d.getMonth(), d.getDate() + n); return x; };
const fmtTime = (d) => d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
const dayOf = (s) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s); return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null; };
const clip = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n);
const isIOS = () => /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const standalone = () => { try { return navigator.standalone === true || matchMedia('(display-mode: standalone)').matches; } catch (e) { return false; } };

/* ---------------------------------------------------------------- the events cache (titles + times only) */
/** [{ id, t: title, s: 'YYYY-MM-DD' | ISO date-time, e: same (all day: exclusive end date), ad: bool, c: calendar name }] */
export function readCache() {
  const j = json(ls.get(K.events));
  if (!j || !Array.isArray(j.events) || typeof j.at !== 'number') return null;
  if (Date.now() - j.at > CACHE_MS || j.at > Date.now() + 60000) return null;
  return j;
}
function writeCache(events) {
  const slim = events.map((e) => ({ id: clip(e.id, 80), t: clip(e.t, 120), s: e.s, e: e.e, ad: !!e.ad, c: clip(e.c, 40) }));
  ls.set(K.events, JSON.stringify({ at: Date.now(), events: slim }));
}
function evStart(e) { return e.ad ? dayOf(e.s) : new Date(e.s); }
function evEnd(e) { return e.ad ? dayOf(e.e) : new Date(e.e); }
/** the next event: one that is on now or starts soonest; all-day events only count for today when nothing timed is left */
export function nextEvent(events, now) {
  const t = now || new Date(); let best = null, allDay = null;
  for (const e of events || []) {
    const s = evStart(e), en = evEnd(e); if (!s || !en || isNaN(s) || isNaN(en)) continue;
    if (e.ad) { if (!allDay && s <= t && en > t) allDay = e; continue; }
    if (en > t && (!best || s < evStart(best))) best = e;
  }
  const e = best || allDay; if (!e) return null;
  const s = evStart(e), when = e.ad ? 'all day' : (ymd(s) === ymd(t) ? '' : s.toLocaleDateString([], { weekday: 'short' }) + ' ') + fmtTime(s);
  return { title: e.t, start: e.ad ? e.s : s.toISOString(), allDay: !!e.ad, when };
}

/* ---------------------------------------------------------------- sign-in (implicit flow) */
const redirectUri = () => location.origin + location.pathname;
const clientId = () => (ls.get(K.client) || '').trim();
const clientOk = (v) => /^[A-Za-z0-9._-]{8,200}\.apps\.googleusercontent\.com$/.test(v);
const rand = () => { const a = new Uint8Array(16); try { crypto.getRandomValues(a); } catch (e) { for (let i = 0; i < 16; i++) a[i] = Math.floor(Math.random() * 256); } return Array.from(a, (x) => pad(x.toString(16))).join(''); };
function token() { const j = json(ss.get(K.token)); return j && j.t && j.exp > Date.now() ? j : null; }

export function authUrl(silent) {
  const state = rand(); ss.set(K.state, state); ss.set(K.mode, silent ? 'refresh' : 'connect');
  const q = new URLSearchParams({ client_id: clientId(), redirect_uri: redirectUri(), response_type: 'token', scope: SCOPES, include_granted_scopes: 'true', state });
  if (silent) q.set('prompt', 'none');
  return AUTH + '?' + q.toString();
}
/** Reads #access_token / #error on the way back, checks state, clears the fragment. Returns { ok, error } or null when there is nothing to read. */
export function handleReturn() {
  const raw = location.hash.replace(/^#/, ''); if (!/(^|&)(access_token|error)=/.test(raw)) return null;
  const q = new URLSearchParams(raw), want = ss.get(K.state), mode = ss.get(K.mode);
  try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { location.hash = ''; }
  ss.del(K.state); ss.del(K.mode);
  if (!want || q.get('state') !== want) return { ok: false, error: standalone() ? 'The sign-in came back to a different window than it started in. Open this page once in Safari, connect there, then reopen the app.' : 'The sign-in answer did not match this page, so I ignored it. Tap Connect and try again.' };
  if (q.get('error')) return { ok: false, silent: mode === 'refresh', error: q.get('error') === 'access_denied' ? 'Google did not give access. Tap Connect and press Allow.' : mode === 'refresh' ? 'Google wants you to sign in again.' : 'Google said: ' + clip(q.get('error'), 60) };
  const t = q.get('access_token'); if (!t) return { ok: false, error: 'Google sent no key. Tap Connect and try again.' };
  const ttl = Math.min(3600, Math.max(60, Number(q.get('expires_in')) || 3600));
  if (!ss.set(K.token, JSON.stringify({ t, exp: Date.now() + (ttl - 30) * 1000 }))) return { ok: false, error: 'This browser blocks storage, so the sign-in cannot be kept.' };
  return { ok: true };
}

/* ---------------------------------------------------------------- Google calls */
class AuthError extends Error {}
async function gget(url) {
  const tk = token(); if (!tk) throw new AuthError('expired');
  const r = await fetch(url, { headers: { Authorization: 'Bearer ' + tk.t }, cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer' });
  if (r.status === 401) { ss.del(K.token); throw new AuthError('expired'); }
  if (!r.ok) { let m = ''; try { m = ((await r.json()).error || {}).message || ''; } catch (e) { /* */ } const err = new Error(`Google answered ${r.status}${m ? ': ' + clip(m, 120) : ''}`); err.status = r.status; throw err; }
  return r.json();
}
export async function loadMail() {
  const lab = await gget(`${GMAIL}/labels/INBOX`);
  const unread = Number(lab.messagesUnread) || 0;
  const list = await gget(`${GMAIL}/messages?q=${encodeURIComponent('is:unread in:inbox')}&maxResults=5`);
  const ids = (list.messages || []).slice(0, 5).map((m) => m.id);
  const msgs = await Promise.all(ids.map((id) => gget(`${GMAIL}/messages/${encodeURIComponent(id)}?format=metadata&metadataHeaders=From&metadataHeaders=Subject&fields=id,threadId,internalDate,payload/headers`).catch(() => null)));
  const rows = msgs.filter(Boolean).map((m) => {
    const hd = (n) => ((m.payload && m.payload.headers) || []).find((x) => x.name && x.name.toLowerCase() === n);
    const from = hd('from') ? hd('from').value : '', nm = /^\s*"?([^"<]*?)"?\s*<([^>]+)>/.exec(from);
    return { id: m.threadId || m.id, who: clip(nm ? (nm[1] || nm[2]) : from, 60) || 'Unknown sender', subject: clip(hd('subject') ? hd('subject').value : '', 140) || '(no subject)', at: Number(m.internalDate) || 0 };
  });
  return { unread, rows };
}
export async function loadCalendar() {
  const t0 = new Date(), start = new Date(t0.getFullYear(), t0.getMonth(), t0.getDate()), end = addDays(start, DAYS);
  const cl = await gget(`${CAL}/users/me/calendarList?minAccessRole=reader&fields=items(id,summary,selected)`);
  const cals = (cl.items || []).filter((c) => c.selected !== false).slice(0, 12);
  const out = []; let failed = 0;
  await Promise.all(cals.map(async (c) => {
    try {
      const q = new URLSearchParams({ timeMin: start.toISOString(), timeMax: end.toISOString(), singleEvents: 'true', orderBy: 'startTime', maxResults: '60', fields: 'items(id,summary,start,end,status)' });
      const ev = await gget(`${CAL}/calendars/${encodeURIComponent(c.id)}/events?${q}`);
      for (const e of ev.items || []) {
        if (!e.start || e.status === 'cancelled') continue;
        const ad = !e.start.dateTime && !!e.start.date;
        out.push({ id: `${c.id}|${e.id}`, t: clip(e.summary, 120) || '(no title)', s: ad ? e.start.date : e.start.dateTime, e: ad ? ((e.end && e.end.date) || e.start.date) : ((e.end && e.end.dateTime) || e.start.dateTime), ad, c: clip(c.summary, 40) });
      }
    } catch (err) { if (err instanceof AuthError) throw err; failed++; }
  }));
  out.sort((a, b) => (evStart(a) - evStart(b)) || a.t.localeCompare(b.t));
  return { events: out, failed };
}

/* ---------------------------------------------------------------- styles (own tokens, light + dark; neon purple only as lines / glow) */
const CSS = `
.pg{--pg-bg:#0D0816;--pg-bg2:#000;--pg-tx:#F7F2FF;--pg-mu:#B1A9C4;--pg-ln:rgba(199,205,214,.18);--pg-neon:#B26BFF;--pg-glow:0 0 14px rgba(178,107,255,.28);--pg-btn:#F7F2FF;--pg-btn-tx:#0B0D10;--pg-bad:#F0968F;--pg-ok:#8CD9AE;
  color:var(--pg-tx);font:16px/1.4 -apple-system,BlinkMacSystemFont,"Inter","Segoe UI",system-ui,sans-serif;display:grid;gap:12px}
:root[data-theme="light"] .pg{--pg-bg:#F4F4F7;--pg-bg2:#fff;--pg-tx:#15111C;--pg-mu:#4F4863;--pg-ln:rgba(28,22,40,.16);--pg-neon:#7A2FD0;--pg-glow:0 0 10px rgba(122,47,208,.18);--pg-btn:#15111C;--pg-btn-tx:#fff;--pg-bad:#B42318;--pg-ok:#15803D}
.pg *{box-sizing:border-box}
.pg-card{background:linear-gradient(180deg,var(--pg-bg),var(--pg-bg2));border:1px solid var(--pg-ln);border-radius:20px;padding:16px;display:grid;gap:10px}
.pg-card.on{border-color:var(--pg-neon);box-shadow:var(--pg-glow)}
.pg-h{display:flex;align-items:center;justify-content:space-between;gap:10px}
.pg-h h2{margin:0;font-size:17px;font-weight:600}
.pg-mu{color:var(--pg-mu);font-size:14px;margin:0}
.pg-note{margin:0;font-size:14px;color:var(--pg-mu)} .pg-err{color:var(--pg-bad)} .pg-ok{color:var(--pg-ok)}
.pg-btn{min-height:44px;min-width:44px;padding:0 16px;border-radius:14px;border:1px solid var(--pg-ln);background:transparent;color:var(--pg-tx);font-weight:600;font-size:15px;font-family:inherit;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;text-decoration:none}
.pg-btn.pri{background:var(--pg-btn);color:var(--pg-btn-tx);border-color:var(--pg-neon);box-shadow:var(--pg-glow)}
.pg-row{display:flex;flex-wrap:wrap;gap:8px}
.pg-big{font-size:40px;font-weight:650;letter-spacing:-.02em;line-height:1}
.pg-list{list-style:none;margin:0;padding:0;display:grid}
.pg-list li{border-top:1px solid var(--pg-ln)}
.pg-list li:first-child{border-top:0}
.pg-it{display:grid;grid-template-columns:1fr auto;gap:2px 10px;padding:10px 0;min-height:48px;color:inherit;text-decoration:none;align-content:center}
.pg-it b{font-weight:600;overflow-wrap:anywhere} .pg-it span{color:var(--pg-mu);font-size:14px;overflow-wrap:anywhere}
.pg-it time{grid-row:1;grid-column:2;color:var(--pg-mu);font-size:13px;white-space:nowrap}
.pg-day{margin:6px 0 0;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--pg-mu);font-weight:600}
.pg input{width:100%;min-height:44px;padding:0 12px;border-radius:12px;border:1px solid var(--pg-ln);background:transparent;color:var(--pg-tx);font-size:16px;font-family:inherit}
.pg a:focus-visible,.pg button:focus-visible,.pg input:focus-visible{outline:2px solid var(--pg-neon);outline-offset:2px}
.pg-next{border-left:2px solid var(--pg-neon);padding-left:10px}
`;
let styled = false;
function style() { if (styled || document.getElementById('pgCss')) { styled = true; return; } styled = true; const s = document.createElement('style'); s.id = 'pgCss'; s.textContent = CSS; document.head.appendChild(s); }

/* ---------------------------------------------------------------- the panel */
export function mount(el, api) {
  style();
  const A = api || {}; let busy = false, mail = null, cal = null, msg = null, showSet = false, ret = handleReturn();
  if (ret && !ret.ok) msg = { err: true, text: ret.error };
  const feed = (unread, events) => { try { if (A.onCounts) A.onCounts({ unread: unread == null ? null : unread, nextEvent: events ? nextEvent(events) : null }); } catch (e) { /* the page's own handler */ } };
  const cached = readCache(), cc = json(ls.get(K.counts));
  if (cached) cal = { events: cached.events, failed: 0, fromCache: true };
  if (cc && typeof cc.unread === 'number' && Date.now() - cc.at < CACHE_MS) mail = { unread: cc.unread, rows: [], fromCache: true };
  feed(mail ? mail.unread : null, cal ? cal.events : null);

  const tokenOk = () => !!token();
  async function refreshData() {
    if (busy) return; busy = true; msg = null; paint();
    try {
      const [m, c] = await Promise.allSettled([loadMail(), loadCalendar()]);
      for (const r of [m, c]) if (r.status === 'rejected' && r.reason instanceof AuthError) { msg = { err: true, text: 'Your Google key ran out (they last one hour). Tap Refresh.' }; }
      if (m.status === 'fulfilled') { mail = m.value; ls.set(K.counts, JSON.stringify({ unread: m.value.unread, at: Date.now() })); }
      else if (!msg) msg = { err: true, text: 'Gmail: ' + (m.reason && m.reason.message ? m.reason.message : 'could not load') + (m.reason && m.reason.status === 403 ? '. Is the Gmail API enabled? See the setup guide.' : '') };
      if (c.status === 'fulfilled') { cal = c.value; writeCache(c.value.events); }
      else if (!msg) msg = { err: true, text: 'Calendar: ' + (c.reason && c.reason.message ? c.reason.message : 'could not load') + (c.reason && c.reason.status === 403 ? '. Is the Google Calendar API enabled? See the setup guide.' : '') };
      feed(mail ? mail.unread : null, cal ? cal.events : null);
    } finally { busy = false; paint(); }
  }
  const go = (silent) => { if (!clientOk(clientId())) { showSet = true; msg = { err: true, text: 'Paste your Google Client ID first.' }; paint(); return; } location.assign(authUrl(silent)); };
  const disconnect = () => { ss.del(K.token); ss.del(K.state); ls.del(K.events); ls.del(K.counts); mail = null; cal = null; msg = { text: 'Disconnected. Nothing from Google is kept on this phone. To remove the app\'s access too: Google Account > Security > Third-party access.' }; feed(null, null); paint(); };

  function settings() {
    const inp = h('input', { type: 'text', id: 'pgClient', placeholder: '1234567890-abc…apps.googleusercontent.com', value: clientId(), autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', 'aria-label': 'Google Client ID' });
    return h('div', { class: 'pg-card', id: 'pgSet' }, h('div', { class: 'pg-h' }, h('h2', { text: 'Google settings' })),
      h('p', { class: 'pg-mu', text: 'Paste the Client ID you made in the setup guide. It is not a password. It stays on this phone only.' }), inp,
      h('div', { class: 'pg-row' },
        h('button', { type: 'button', class: 'pg-btn pri', id: 'pgSave', onclick: () => { const v = inp.value.trim(); if (!clientOk(v)) { msg = { err: true, text: 'That does not look like a Client ID. It ends in .apps.googleusercontent.com' }; paint(); return; } ls.set(K.client, v); showSet = false; msg = { ok: true, text: 'Saved. Tap Connect Google.' }; paint(); } }, 'Save'),
        h('button', { type: 'button', class: 'pg-btn', onclick: () => { showSet = false; paint(); } }, 'Close'),
        clientId() ? h('button', { type: 'button', class: 'pg-btn', id: 'pgForget', onclick: () => { ls.del(K.client); inp.value = ''; msg = { text: 'Client ID removed.' }; paint(); } }, 'Remove ID') : null),
      h('a', { class: 'pg-btn', href: 'google-setup.html' }, 'Setup guide'));
  }
  function mailCard() {
    const rows = mail && mail.rows || [];
    return h('section', { class: 'pg-card', id: 'pgMail', 'aria-label': 'Gmail' }, h('div', { class: 'pg-h' }, h('h2', { text: 'Inbox' }), h('span', { class: 'pg-mu', text: mail && mail.fromCache && !tokenOk() ? 'saved count' : '' })),
      mail ? h('div', {}, h('div', { class: 'pg-big', id: 'pgUnread', text: String(mail.unread) }), h('p', { class: 'pg-mu', text: mail.unread === 1 ? 'unread email' : 'unread emails' })) : h('p', { class: 'pg-mu', text: tokenOk() ? 'Loading…' : 'Connect to see your unread count.' }),
      rows.length ? h('ul', { class: 'pg-list', id: 'pgMsgs' }, rows.map((r) => {
        const web = 'https://mail.google.com/mail/u/0/#inbox/' + encodeURIComponent(r.id);
        const a = h('a', { class: 'pg-it', href: web, target: '_blank', rel: 'noopener noreferrer', 'aria-label': `${r.who}: ${r.subject}` }, h('b', { text: r.who }), h('time', { text: r.at ? relTime(r.at) : '' }), h('span', { text: r.subject }));
        if (isIOS()) a.addEventListener('click', (ev) => { ev.preventDefault(); const t = Date.now(); location.href = 'googlegmail://'; setTimeout(() => { if (!document.hidden && Date.now() - t < 2500) window.open(web, '_blank', 'noopener'); }, 900); });
        return h('li', {}, a);
      })) : (mail && !mail.fromCache && mail.unread === 0 ? h('p', { class: 'pg-mu', text: 'Inbox zero.' }) : null));
  }
  function calCard() {
    const ev = cal ? cal.events : null, t0 = new Date(), today = ymd(t0), nx = ev ? nextEvent(ev, t0) : null;
    const days = []; for (let i = 0; i < DAYS; i++) days.push(addDays(t0, i));
    const body = [];
    if (ev) {
      for (const d of days) {
        const key = ymd(d), items = ev.filter((e) => { const s = evStart(e), en = evEnd(e); if (!s || !en) return false; const ds = new Date(d.getFullYear(), d.getMonth(), d.getDate()), de = addDays(ds, 1); return e.ad ? s < de && en > ds : s < de && (en > ds || +s === +en && s >= ds); });
        if (!items.length && key !== today) continue;
        body.push(h('p', { class: 'pg-day', text: key === today ? 'Today' : key === ymd(addDays(t0, 1)) ? 'Tomorrow' : d.toLocaleDateString([], { weekday: 'long', month: 'short', day: 'numeric' }) }));
        body.push(items.length ? h('ul', { class: 'pg-list' }, items.map((e) => h('li', {}, h('div', { class: 'pg-it', 'data-ev': e.id }, h('b', { text: e.t }), h('time', { text: e.ad ? 'all day' : fmtTime(evStart(e)) }), h('span', { text: e.c || '' }))))) : h('p', { class: 'pg-mu', text: 'Nothing today.' }));
      }
    }
    return h('section', { class: 'pg-card', id: 'pgCal', 'aria-label': 'Google Calendar' }, h('div', { class: 'pg-h' }, h('h2', { text: 'Calendar' }), h('span', { class: 'pg-mu', text: cal && cal.fromCache && !tokenOk() ? 'saved, under 1 h old' : '' })),
      nx ? h('div', { class: 'pg-next', id: 'pgNext' }, h('p', { class: 'pg-mu', text: 'Next' }), h('b', { text: nx.title }), h('p', { class: 'pg-mu', text: nx.when })) : (ev ? h('p', { class: 'pg-mu', text: 'No more events today.' }) : h('p', { class: 'pg-mu', text: tokenOk() ? 'Loading…' : 'Connect to see today and the next 7 days.' })),
      body, cal && cal.failed ? h('p', { class: 'pg-note pg-err', text: `${cal.failed} calendar${cal.failed === 1 ? '' : 's'} could not load.` }) : null,
      ev ? h('p', { class: 'pg-note', text: 'Also in the Planner as a read-only "Google" calendar.' }) : null);
  }
  function relTime(ms) { const m = Math.max(0, Math.round((Date.now() - ms) / 60000)); if (m < 1) return 'now'; if (m < 60) return m + ' min'; const hrs = Math.round(m / 60); if (hrs < 24) return hrs + ' h'; return Math.round(hrs / 24) + ' d'; }

  function paint() {
    const live = tokenOk(), ok = clientOk(clientId());
    const top = h('section', { class: 'pg-card' + (live ? ' on' : ''), id: 'pgTop' },
      h('div', { class: 'pg-h' }, h('h2', { text: 'Google' }), h('span', { class: 'pg-mu', id: 'pgState', text: live ? 'Connected' : ok ? 'Not connected' : 'Not set up' })),
      msg ? h('p', { class: 'pg-note ' + (msg.err ? 'pg-err' : msg.ok ? 'pg-ok' : ''), id: 'pgMsg', role: 'status', text: msg.text }) : null,
      !live && !ok ? h('p', { class: 'pg-mu', text: 'Live Gmail and Calendar, signed in with your own Google account. Free. Takes about 10 minutes once.' }) : null,
      !live && standalone() ? h('p', { class: 'pg-note', id: 'pgStandalone', text: 'If Connect does not come back to this app, open this page once in Safari, connect there, then reopen the app.' }) : null,
      h('div', { class: 'pg-row' },
        live ? h('button', { type: 'button', class: 'pg-btn pri', id: 'pgReload', disabled: busy || null, onclick: refreshData }, busy ? 'Loading…' : 'Reload') : null,
        !live && ok ? h('button', { type: 'button', class: 'pg-btn pri', id: 'pgConnect', onclick: () => go(false) }, 'Connect Google') : null,
        !live && ok && (cal || mail || (ret && ret.silent) || ss.get('ren.personal.google.was')) ? h('button', { type: 'button', class: 'pg-btn', id: 'pgRefresh', onclick: () => go(true) }, 'Refresh sign-in') : null,
        !ok ? h('a', { class: 'pg-btn pri', href: 'google-setup.html', id: 'pgGuide' }, 'Setup guide') : null,
        h('button', { type: 'button', class: 'pg-btn', id: 'pgSettings', onclick: () => { showSet = !showSet; paint(); } }, ok ? 'Settings' : 'Paste Client ID'),
        live || cal || mail ? h('button', { type: 'button', class: 'pg-btn', id: 'pgOut', onclick: disconnect }, 'Disconnect') : null));
    el.replaceChildren(h('div', { class: 'pg' }, top, showSet ? settings() : null, live || mail ? mailCard() : null, live || cal ? calCard() : null));
  }
  paint();
  if (ret && ret.ok) { ss.set('ren.personal.google.was', '1'); refreshData(); } else if (tokenOk()) { ss.set('ren.personal.google.was', '1'); refreshData(); }
  return { reload: refreshData, disconnect };
}
