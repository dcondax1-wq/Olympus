// Source health, pure (day-dp-a 2026-12-14, docs/DATAPORT.md): no DOM, node-testable (tests/test_dp_home.py). Used by the Data Port
// home (../data.js) and the Source Health page (sources.js). Input: dp/data/sources.json (dp-ingest's pipeline, when published) or
// renaissance/databrain.json (tools/data_brain_build.py). Output: one row per source with its state at a given time:
//   fault        the source itself reports a problem (its own status, e.g. red data checks)
//   stale        older than the site's own freshness limit for it (tools/freshness.py: max hours, weekday hours or calendar hours)
//   current      within that limit
//   unscheduled  no fixed schedule: it changes when the work changes (its last change is shown, never called stale)
//   undated      the file states no time at all
// Nothing is guessed: a time the file does not state stays empty and the page says "not recorded".

const DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
const ET_OFF = 5 * 3600e3;               // New York standard time; within an hour of the truth in summer (enough for a 36 h limit)

// 'YYYY-MM-DD' = the end of that day in New York (never later than it says), ISO with a zone = that moment, unix s / ms = that moment
export function parseTime(v) {
  if (v == null || v === '' || typeof v === 'boolean') return null;
  if (typeof v === 'number') return Number.isFinite(v) && v > 0 ? (v < 1e12 ? v * 1000 : v) : null;
  const s = String(v).trim();
  const d = DAY.exec(s);
  if (d) return Date.UTC(+d[1], +d[2] - 1, +d[3], 23, 59) + ET_OFF;
  const m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?\s*(Z|UTC|ET|EST|EDT|[+-]\d{2}:?\d{2})?$/.exec(s);
  if (!m) return null;
  let t = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0));
  const z = m[7] || 'Z';
  if (z === 'ET' || z === 'EST') t += ET_OFF;
  else if (z === 'EDT') t += 4 * 3600e3;
  else if (/^[+-]/.test(z)) { const sg = z[0] === '+' ? 1 : -1, hh = +z.slice(1, 3), mm = +z.slice(-2); t -= sg * (hh * 60 + mm) * 60e3; }
  return Number.isFinite(t) ? t : null;
}

// hours from a to b; weekday = only Monday-Friday hours count (New York days), as tools/cronos/fresh.business_hours does
export function ageHours(a, b, weekday) {
  if (a == null || b == null) return null;
  if (b <= a) return 0;
  if (!weekday) return (b - a) / 3600e3;
  if (b - a > 400 * 864e5) return (b - a) / 3600e3 * 5 / 7;
  let t = a, total = 0;
  while (t < b) {
    const local = t - ET_OFF, dayStart = Math.floor(local / 864e5) * 864e5, next = dayStart + 864e5 + ET_OFF;
    const end = Math.min(next, b), dow = new Date(dayStart).getUTCDay();
    if (dow >= 1 && dow <= 5) total += (end - t) / 3600e3;
    t = end;
  }
  return total;
}

const pick = (o, ...ks) => { for (const k of ks) if (o && o[k] != null && o[k] !== '') return o[k]; return null; };

// one row per source, from either file. href is relative to renaissance/ (the databrain convention); base = '' on the home,
// '../' on dp/ pages, so links open the source's own page from either place.
export function rows(doc, base = '') {
  if (!doc || typeof doc !== 'object') return [];
  const list = Array.isArray(doc.sources) ? doc.sources : Array.isArray(doc.cards) ? doc.cards : Array.isArray(doc.items) ? doc.items : [];
  return list.filter((c) => c && typeof c === 'object').map((c, i) => {
    const big = Array.isArray(c.big) ? c.big : [pick(c, 'count', 'n', 'records'), pick(c, 'unit') || ''];
    const href = pick(c, 'href', 'page', 'link') || '';
    const fix = !href || /^(https?:|\/|#)/.test(href) ? href : base + href;
    const st = String(pick(c, 'state', 'status') || '').toLowerCase();
    return {
      id: String(pick(c, 'id') || `s${i}`),
      title: String(pick(c, 'title', 'name', 'label') || 'Source'),
      what: String(pick(c, 'what', 'note', 'desc') || ''),
      icon: pick(c, 'icon') || '',
      n: typeof big[0] === 'number' ? big[0] : null,
      unit: String(big[1] || ''),
      stats: Array.isArray(c.stats) ? c.stats.filter((s) => Array.isArray(s) && s[1] != null && s[1] !== '') : [],
      line: String(pick(c, 'line') || ''),
      href: fix,
      src: Array.isArray(c.src) ? c.src : (c.src ? [c.src] : (c.file ? [c.file] : [])),
      observed: pick(c, 'observed', 'observed_at', 'data_to') || '',
      processed: pick(c, 'processed', 'processed_at', 'built') || '',
      synced: pick(c, 'synced', 'synced_at') || '',
      asof: pick(c, 'asof') || '',
      asofKind: pick(c, 'asof_kind') || '',
      maxH: typeof c.max_h === 'number' && c.max_h > 0 ? c.max_h : null,
      weekday: !!c.weekday,
      sched: String(pick(c, 'sched', 'schedule') || ''),
      fault: st === 'bad' || st === 'fault' || st === 'red' || st === 'error',
      rawState: st,
    };
  });
}

// the state of one row at time now (ms)
export function judge(r, now) {
  const when = parseTime(r.processed) ?? parseTime(r.asof) ?? parseTime(r.observed);
  const age = when == null ? null : ageHours(when, now, r.weekday);
  let state;
  if (r.fault) state = 'fault';
  else if (when == null) state = 'undated';
  else if (r.maxH == null) state = 'unscheduled';
  else state = age > r.maxH ? 'stale' : 'current';
  return { ...r, when, age, state };
}

export function summary(list) {
  const s = { n: list.length, current: 0, stale: 0, fault: 0, unscheduled: 0, undated: 0 };
  for (const r of list) s[r.state] = (s[r.state] || 0) + 1;
  return s;
}

// the Source Health card's one line: "11 sources · 2 stale · 1 fault" (zeros left out); never "live" for a file that is not a feed
export function healthLine(s) {
  if (!s || !s.n) return 'No source list published';
  const bits = [`${s.n} source${s.n === 1 ? '' : 's'}`];
  if (s.stale) bits.push(`${s.stale} stale`);
  if (s.fault) bits.push(`${s.fault} fault${s.fault === 1 ? '' : 's'}`);
  if (!s.stale && !s.fault) bits.push('none overdue');
  return bits.join(' · ');
}

export const STATE_WORD = { fault: 'Fault', stale: 'Stale', current: 'Current', unscheduled: 'On change', undated: 'No date' };

// plain-words age: 14 h, 3 d, 5 w
export function ageWords(h) {
  if (h == null) return '';
  if (h < 1) return 'under 1 h';
  if (h < 48) return `${Math.round(h)} h`;
  if (h < 24 * 21) return `${Math.round(h / 24)} d`;
  return `${Math.round(h / 168)} w`;
}

// the newest real date across a list of rows (for "newest data")
export function newest(list) {
  let best = null, s = '';
  for (const r of list) for (const v of [r.processed, r.asof, r.observed]) { const t = parseTime(v); if (t != null && (best == null || t > best)) { best = t; s = String(v).slice(0, 10); } }
  return s;
}

// the Learning Journal's report (dp/data/journal.json, dp-ingest) in one line + up to n newest items; null when there is none.
// Tolerant of the shape: {line|headline|summary} and/or a list (entries | items | records | journal) of {date, kind|type, title|text}.
export function journalDigest(j, n = 4) {
  if (!j || typeof j !== 'object') return null;
  const list = [j.entries, j.items, j.records, j.journal, j.reports].find(Array.isArray) || [];
  const items = list.filter((e) => e && typeof e === 'object').map((e) => ({
    date: String(pick(e, 'date', 'at', 't', 'when') || ''),
    kind: String(pick(e, 'kind', 'type', 'what') || ''),
    title: String(pick(e, 'title', 'text', 'summary', 'line') || ''),
    href: String(pick(e, 'href', 'link') || ''),
  })).filter((e) => e.title);
  items.sort((a, b) => (parseTime(b.date) || 0) - (parseTime(a.date) || 0));
  let line = pick(j, 'line', 'headline');
  if (!line && typeof j.summary === 'string') line = j.summary;
  const counts = j.counts && typeof j.counts === 'object' ? j.counts : (j.summary && typeof j.summary === 'object' ? j.summary : null);
  if (!line && counts) {
    line = Object.entries(counts).filter(([, v]) => typeof v === 'number').slice(0, 3).map(([k, v]) => `${v.toLocaleString('en-US')} ${k.replace(/_/g, ' ')}`).join(' · ');
  }
  if (!line && items.length) {
    const top = items[0].date.slice(0, 10), same = items.filter((e) => e.date.slice(0, 10) === top);
    const kinds = {};
    for (const e of same) kinds[e.kind || 'item'] = (kinds[e.kind || 'item'] || 0) + 1;
    line = Object.entries(kinds).map(([k, v]) => `${v} ${k}`).join(' · ') + (top ? ` on ${top}` : '');
  }
  if (!line && !items.length) return null;
  return { line: String(line || ''), asof: String(pick(j, 'asof') || (items[0] && items[0].date) || ''), items: items.slice(0, n) };
}
