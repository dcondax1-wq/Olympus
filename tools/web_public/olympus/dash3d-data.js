// OLYMPUS DASH 3D, the data side (tools/web_public/olympus/dash3d-data.js, night-dash3dB 2026-12-07). ES module, NO three.js, no DOM writes:
// the 3D scenes (dash3d-scenes.js) and their 2D pictures (dash3d-flat.js) read the SAME rows from here, so the flat picture never shows a
// number the 3D one does not (and neither invents one: a missing file = a plain "no data" row, never a made-up value).
//
//   feeds(base, opts)     Data City: one row per live app's status card (<app>/jarvis.json: name, status, kpis, t = when it was written,
//                         stale_after); district = its arena (olympus/gate-catalog.js), freshness from t (now - t vs stale_after)
//   pipe(spec, doc)       Websites: the HQ pipeline counts the page already drew (#hqPLeads ... read back from the page, never recomputed)
//   apps(arena, base)     the arena page / A to Z: the live apps of one arena (gate-catalog arenaLayout) or every live app ('az')
//   card(url, app, base)  the header emblem: the app's identity (olympus/apps-list.js) + its own status card (status + kpis)
//   tiles(doc)            the Jarvis home tiles (#hfirst): label, tone, the app each one opens
// Pure helpers (fresh, height, level, ageWords) are exported for tests/test_dash3d.py (node).

export const COLORS = { violet: '#9d59ee', gold: '#f1c14b', mint: '#77db89', red: '#ff6b5e', grey: '#6d6580', ink: '#ebe9f1' };
const LEVEL = { ok: 'mint', good: 'mint', warn: 'gold', bad: 'red', stale: 'grey', off: 'grey' };
export const level = (lv) => LEVEL[String(lv || '').toLowerCase()] || 'grey';
export const levelColor = (lv) => COLORS[level(lv)];

const num = (v) => (typeof v === 'number' && isFinite(v) ? v : null);
const DAY = 86400, WEEK = 7 * DAY;

/** seconds -> "just now" / "12 min ago" / "5 h ago" / "3 d ago" */
export function ageWords(s) {
  if (typeof s !== 'number' || !(s >= 0)) return 'no date';
  return s < 90 ? 'just now' : s < 3600 ? Math.round(s / 60) + ' min ago' : s < DAY ? Math.round(s / 3600) + ' h ago' : Math.round(s / DAY) + ' d ago';
}
/** freshness 0..1 (1 = written now, 0 = 90 days old or more) on a log scale, so a city of mostly old cards still has a skyline; null = no date */
export function fresh(t, now) {
  const tt = num(t); if (tt === null || tt <= 0) return null;
  const ageH = Math.max(0, (now - tt) / 3600);
  return Math.max(0, Math.min(1, 1 - Math.log(1 + ageH) / Math.log(1 + 24 * 90)));
}
/** a building's height in scene units from its freshness: taller = fresher, a stub when the card has no date */
export const height = (f) => (f === null ? 0.18 : 0.35 + 3.3 * f);
/** inside its own stale window (stale_after, default 7 days) */
export const inWindow = (t, stale, now) => num(t) !== null && now - t <= (num(stale) || WEEK);

function getJSON(url) {
  return fetch(url, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
}
/** a classic script (apps-list.js / gate-catalog.js) once, when the page did not load it itself */
const scripts = {};
export function need(globalName, src) {
  if (window[globalName]) return Promise.resolve(window[globalName]);
  if (!scripts[src]) {
    scripts[src] = new Promise((res) => {
      const s = document.createElement('script'); s.src = src; s.async = true;
      s.onload = () => res(window[globalName] || null); s.onerror = () => res(null);
      document.head.appendChild(s);
    });
  }
  return scripts[src];
}
const href = (base, path) => base + (path === '' ? 'index.html' : path);

/** every live app's status card -> [{ id, label, name, glyph, colour, district, t, age, fresh, h, level, status, kpis, href }] */
export async function feeds(base, opts) {
  opts = opts || {};
  const now = opts.now || Date.now() / 1000;
  const L = await need('OLYMPUS_APPS_LIST', base + 'olympus/apps-list.js');
  const C = await need('OLYMPUS_GATE', base + 'olympus/gate-catalog.js');
  if (!L) return { rows: [], districts: [], err: 'The list of apps did not load.' };
  const rows = L.filter((a) => a.live && a.path && !(C && C.hidden && C.hidden(a.id)));
  const get = opts.get || getJSON;
  const out = new Array(rows.length);
  let i = 0;
  const worker = async () => {
    while (i < rows.length) {
      const k = i++, a = rows[k], j = await get(base + a.path + 'jarvis.json');
      const ok = j && typeof j === 'object';
      const t = ok ? num(j.t) : null, f = fresh(t, now);
      const x = C && C.arenaOf ? C.arenaOf(a.id) : null, b = C && C.byId ? C.byId(a.id) : null;
      out[k] = { id: a.id, name: a.name, label: (b && b.label) || a.name, glyph: a.glyph, colour: a.colour,
        district: x ? x.name : a.groupName || 'Other', t, age: t === null ? null : Math.max(0, now - t), fresh: f, h: height(f),
        live: !!(ok && inWindow(t, j.stale_after, now)), level: ok && j.status ? String(j.status.level || '') : 'off',
        status: ok && j.status ? String(j.status.label || '') : 'No status card', kpis: ok && Array.isArray(j.kpis) ? j.kpis.slice(0, 3) : [],
        href: href(base, a.path) };
    }
  };
  await Promise.all([1, 2, 3, 4, 5, 6].map(worker));
  const list = out.filter(Boolean);
  const order = [];
  list.forEach((r) => { if (order.indexOf(r.district) < 0) order.push(r.district); });
  return { rows: list, districts: order, now, fresh: list.filter((r) => r.live).length };
}

/** "Leads=#hqPLeads|Called=#hqPCalled" -> [{ label, n, sel }]; n = the number the page shows (null when it shows none) */
export function pipe(spec, doc) {
  return String(spec || '').split('|').map((p) => {
    const m = /^([^=]+)=(.+)$/.exec(p.trim()); if (!m) return null;
    const el = doc.querySelector(m[2].trim());
    const v = el ? parseInt(String(el.textContent || '').replace(/[^0-9-]/g, ''), 10) : NaN;
    return { label: m[1].trim(), sel: m[2].trim(), n: isFinite(v) ? v : null };
  }).filter(Boolean);
}
/** the funnel: each stage's share of the first (0..1); 0 when the first stage is empty */
export function shares(stages) {
  const top = stages.length && stages[0].n > 0 ? stages[0].n : 0;
  return stages.map((s) => (top && s.n > 0 ? Math.min(1, s.n / top) : 0));
}

/** the apps of one arena (or every live app, 'az') -> { name, line, rows: [{ id, label, name, line, section, glyph, colour, href }] } */
export async function apps(arena, base) {
  const C = await need('OLYMPUS_GATE', base + 'olympus/gate-catalog.js');
  const L = await need('OLYMPUS_APPS_LIST', base + 'olympus/apps-list.js');
  if (!C) return { name: '', rows: [], err: 'The list of apps did not load.' };
  const look = {}; (L || []).forEach((a) => { look[a.id] = a; });
  const row = (a, section) => ({ id: a.id, label: a.label, name: a.name, line: a.line, section, glyph: (look[a.id] || {}).glyph || '◆',
    colour: (look[a.id] || {}).colour || COLORS.violet, href: href(base, a.path || '') + (a.stay ? '?stay=1' : '') });
  if (arena === 'az') {
    const rows = C.apps.filter((a) => !C.hidden(a.id)).map((a) => row(a, (a.label || a.name || '?').charAt(0).toUpperCase()))
      .sort((p, q) => String(p.label).localeCompare(String(q.label)));
    return { name: 'Every app, A to Z', rows };
  }
  const A = C.arena(arena); if (!A) return { name: '', rows: [] };
  const rows = [];
  C.arenaLayout(A.id).forEach((s) => s.apps.forEach((a) => rows.push(row(a, s.name))));
  if (A.front && C.byId(A.front)) {             // the front page (the Home tile's app) first, opened where the tile opens it
    const at = rows.findIndex((r) => r.id === A.front), F = at >= 0 ? rows.splice(at, 1)[0] : row(C.byId(A.front), 'Front page');
    if (A.frontPath) F.href = base + A.frontPath; rows.unshift(F);
  }
  return { name: A.name, line: A.line, rows };
}

/** the header emblem's data: identity + the app's own status card (url relative to the page; '' = none) */
export async function card(url, appId, base, over) {
  over = over || {};
  const L = await need('OLYMPUS_APPS_LIST', base + 'olympus/apps-list.js');
  const a = (L || []).find((x) => x.id === appId) || null;
  const O = window.OLYMPUS && window.OLYMPUS.app === appId ? window.OLYMPUS : null;
  const j = url ? await getJSON(url) : null;
  const ok = j && typeof j === 'object';
  return { id: appId, name: over.name || (a && a.name) || (O && O.name) || appId, glyph: over.glyph || (a && a.glyph) || (O && O.glyph) || '◆',
    colour: (a && a.colour) || (O && O.color) || COLORS.violet, level: ok && j.status ? String(j.status.level || '') : '',
    status: ok && j.status ? String(j.status.label || '') : '', t: ok ? num(j.t) : null,
    kpis: ok && Array.isArray(j.kpis) ? j.kpis.filter((k) => k && k.label).slice(0, 5).map((k) => ({ label: String(k.label), value: String(k.value == null ? '' : k.value) })) : [] };
}

/** the Jarvis home tiles as drawn: [{ el, label, tone }] (tone from the tile's class: ok / warn / bad, '' = calm) */
export function tiles(doc) {
  return Array.prototype.slice.call(doc.querySelectorAll('#hfirst .tile:not(.sk)')).map((el) => {
    const k = el.querySelector('.t-k'), c = ' ' + el.className + ' ';
    return { el, label: k ? k.textContent.trim() : '', tone: / bad /.test(c) ? 'bad' : / warn /.test(c) ? 'warn' : / ok /.test(c) ? 'ok' : '' };
  });
}
