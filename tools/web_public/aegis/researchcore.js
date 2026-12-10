// AEGIS research core (ES module, no DOM, no network): turns one lane file (the Site JSON contract of the night brief) into a safe, bounded shape.
// Any lane file renders through it: unknown or missing parts are dropped, text is cut, nothing is ever treated as markup.
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const str = (v, n) => (typeof v === 'string' ? v : typeof v === 'number' && Number.isFinite(v) ? String(v) : typeof v === 'boolean' ? (v ? 'yes' : 'no') : '').replace(/\s+/g, ' ').trim().slice(0, n || 400);
export const LEVELS = ['ok', 'warn', 'bad', 'info'];
export const KINDS = ['evidence', 'math', 'hypothesis', 'unverified'];
export const STATUSES = ['done', 'partial', 'insufficient_data'];
export const KIND_WORDS = { evidence: 'Evidence', math: 'Math fact', hypothesis: 'Hypothesis', unverified: 'Unverified' };
export const STATUS_WORDS = { done: 'Done', partial: 'Partial', insufficient_data: 'Not enough data' };
export const LANES = [
  { id: 'summary', name: 'Night summary' },
  { id: 'autopsy', name: 'Dec 9 autopsy' }, { id: 'litbase', name: 'LIT baseline' }, { id: 'regime', name: 'LIT regime' },
  { id: 'fleet', name: 'Fleet exposure' }, { id: 'health', name: 'Strategy health' },
  { id: 'livegap', name: 'Live vs backtest' }, { id: 'brainacc', name: 'Brain accuracy' },
];
export const dataUrl = (lane, fixture) => `./data/${lane}${fixture ? '.fixture' : ''}.json`;
export const laneOk = (id) => /^[a-z_]{2,24}$/.test(String(id || ''));

// verdict word -> a chip colour (words only: the file decides the text, this only picks how loud it looks)
export function verdictLevel(v) {
  const s = String(v || '').toUpperCase();
  if (!s) return 'info';
  if (/REJECT|INVALID|ERROR|FAIL|BAD/.test(s) && !/NO ERROR/.test(s)) return 'bad';
  if (/VALID STRATEGY LOSS|ADOPT|PASS|HEALTHY|OK\b/.test(s)) return /\?/.test(s) ? 'warn' : 'ok';
  if (/UNVALIDATED|INSUFFICIENT|UNVERIFIED|PARTIAL|PROMISING|WARN|\?/.test(s)) return 'warn';
  return 'info';
}

// -> null when the file is not a lane envelope at all (the page then shows its calm "not run yet" card)
export function normalize(raw, lane) {
  if (!isObj(raw) || raw.v !== 1) return null;
  const list = (x, n) => (Array.isArray(x) ? x.slice(0, n) : []);
  const cards = list(raw.cards, 24).filter(isObj).map((c) => ({ label: str(c.label, 60), value: str(c.value, 60), note: str(c.note, 220), level: LEVELS.includes(c.level) ? c.level : 'info' })).filter((c) => c.label || c.value);
  const tables = list(raw.tables, 12).filter(isObj).map((t) => {
    const columns = list(t.columns, 16).map((c) => str(c, 40));
    const rows = list(t.rows, 300).filter(Array.isArray).map((r) => r.slice(0, columns.length || 16).map((c) => str(c, 160)));
    return { title: str(t.title, 100), columns, rows };
  }).filter((t) => t.columns.length || t.rows.length);
  const findings = list(raw.findings, 60).filter(isObj).map((f) => ({ text: str(f.text, 500), kind: KINDS.includes(f.kind) ? f.kind : 'unverified' })).filter((f) => f.text);
  const next = list(raw.next, 20).map((x) => str(x, 300)).filter(Boolean);
  const files = list(raw.files, 20).map((x) => str(x, 200)).filter((x) => x && !/^[a-z]+:\/\//i.test(x) && !x.includes('..'));
  const gen = str(raw.generated, 40), ms = Date.parse(gen);
  return {
    lane: str(raw.lane || lane, 24), title: str(raw.title, 120) || str(lane, 24), generated: Number.isFinite(ms) ? gen : '', generatedMs: Number.isFinite(ms) ? ms : null,
    status: STATUSES.includes(raw.status) ? raw.status : 'partial', headline: str(raw.headline, 400), verdict: str(raw.verdict, 120), cards, tables, findings, next, files,
  };
}

export function ageText(ms, nowMs) {
  if (ms == null || !Number.isFinite(ms)) return 'time unknown';
  const s = Math.max(0, Math.round(((nowMs == null ? Date.now() : nowMs) - ms) / 1000));
  if (s < 90) return 'just now';
  if (s < 5400) return Math.round(s / 60) + ' min ago';
  if (s < 172800) return Math.round(s / 3600) + ' h ago';
  return Math.round(s / 86400) + ' days ago';
}
// "stale" = a lane file older than 3 days (a research file is a snapshot, not a feed)
export const isOld = (ms, nowMs) => ms != null && (nowMs == null ? Date.now() : nowMs) - ms > 3 * 86400000;
// a finding count by kind, for the lane's summary line
export function kindCounts(findings) { const o = {}; for (const k of KINDS) o[k] = 0; for (const f of findings || []) o[f.kind] = (o[f.kind] || 0) + 1; return o; }
