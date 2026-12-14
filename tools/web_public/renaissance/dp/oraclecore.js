// ORACLE core (dp-oracle, day-dp-d 2026-12-14, docs/DATAPORT.md; owner's brief §7: "an evidence-grounded analyst across the Data Port ...
// search actual records, traverse the graph, explain connections, identify stale sources and contradictory claims, compare experiments,
// summarize new knowledge and prepare approved research assignments. Highlight only genuinely retrieved nodes ... no invented confidence").
// Pure: no DOM, no fetch, no clock unless the caller passes none (node-testable: tests/test_dp_oracle.py). EXTRACTIVE: every line it
// returns is cut from a record of Olympus's own files (dp/data/oracle_index.json, kgraph.json, the other Data Port files) or is a plain
// count of them; nothing is generated, guessed or scored for "confidence". Groups carry the number of supporting records, never a decimal.
//
//   const C = buildCorpus({ index, kgraph, briefing, extras: { genome: doc, ... } })
//   const A = ask(C, 'What has Olympus learned today?', { today: '2026-12-14' })
//     A.groups = { verified, supported, hypotheses, contradictions, insufficient }: [{ text, doc, records, via }]
//     A.nodes = [nid] (the genuinely retrieved vault notes)  A.edges = [[nid, nid]] (real kgraph links between them)
//     A.sources = [{ src, records, newest }]  A.trace = [{ step, detail }]  A.speech = what the voice says
//   assignment({ to, title, question, evidence, created }) -> the bridge file (handoff/inbox/, same format dp-ops documents)
//   nidOf(row, groupKey, given, folder): THE one place a vault note's graph id is made (kgraph.json's "nid" column, else the per-part path slug)

// ---------------------------------------------------------------------------------------------------- node ids
// kgraph_build.GROUPS: group key -> vault folder ("" = the ZEUS hubs at the vault's top)
export const GROUP_FOLDERS = { hub: '', strategy: 'Strategies', account: 'Accounts', lesson: 'Lessons', rule: 'Rules', decide: 'Decide',
  family: 'Families', research: 'Research', news: 'News', month: 'Months', week: 'Weeks', day: 'Days', trade: 'Trades', app: 'Apps' };

// tools/kgraph_build.slug: lower case, every run of other characters one "-", "note" when nothing is left
export function slug(s) {
  return String(s == null ? '' : s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'note';
}

// The graph id of one note. kgraph.json carries it (dp-graph, column "nid" of "cols"; notesFromKgraph passes it in as `given`);
// without it, the same rule kgraph_build uses: the slug of EACH part of the note's vault path, joined with "/"
// ("accounts/account-atlas", "trades/trade-2026-01-02-0200-atlas-short", "zeus-home" for a hub at the vault's top).
export function nidOf(row, groupKey, given, folder) {
  if (given) return String(given);
  if (row && !Array.isArray(row) && row.nid) return String(row.nid);
  const id = String(Array.isArray(row) ? row[0] : (row && (row.name || row.id)));
  const dir = folder != null ? folder : (GROUP_FOLDERS[groupKey] || '');
  return (dir ? `${dir}/${id}` : id).split('/').map(slug).join('/');
}

// kgraph.json's row fields, read BY NAME from kg.cols (dp-graph: name, title, g, deg, x, y, summary, date, nid, c);
// without "cols", the first eight in the original order. A title "" means the same as the name.
const OLD_COLS = ['name', 'title', 'g', 'deg', 'x', 'y', 'summary', 'date'];
export function colsOf(kg) {
  const cols = (kg && Array.isArray(kg.cols) && kg.cols.length) ? kg.cols : OLD_COLS;
  const at = {};
  cols.forEach((c, i) => { if (!(c in at)) at[c] = i; });
  return at;
}

// kgraph.json -> { notes: [{ i, id, nid, title, group, groupLabel, deg, x, y, summary, date }], adj: [[neighbour index]] }
export function notesFromKgraph(kg) {
  const g = (kg && kg.g) || [], rows = (kg && kg.n) || [], gdir = (kg && Array.isArray(kg.gdir)) ? kg.gdir : null;
  const at = colsOf(kg);
  const col = (r, k, d) => { const j = at[k]; const v = j == null ? undefined : r[j]; return v == null ? d : v; };
  const seen = new Map();
  const notes = rows.map((r, i) => {
    const o = Array.isArray(r)
      ? { id: String(col(r, 'name', '')), title: '', gi: col(r, 'g', -1), deg: +col(r, 'deg', 0) || 0, x: +col(r, 'x', 0) || 0, y: +col(r, 'y', 0) || 0,
        summary: col(r, 'summary', '') || '', date: col(r, 'date', '') || '' }
      : { id: String(r.name || r.id), title: '', gi: r.g != null ? r.g : r.gi, deg: r.deg || 0, x: +r.x || 0, y: +r.y || 0, summary: r.summary || '', date: r.date || '' };
    o.title = String((Array.isArray(r) ? col(r, 'title', '') : r.title) || o.id);
    const gr = g[o.gi] || [];
    o.i = i; o.group = gr[0] || ''; o.groupLabel = gr[1] || o.group;
    const given = Array.isArray(r) ? col(r, 'nid', '') : '';
    o.nid = nidOf({ name: o.id }, o.group, given, gdir && gdir[o.gi] != null ? gdir[o.gi] : null);
    if (!given) {                                   // derived ids: a clash gets -2, -3 as in kgraph_build
      const k = seen.get(o.nid) || 0;
      seen.set(o.nid, k + 1);
      if (k) o.nid = `${o.nid}-${k + 1}`;
    }
    return o;
  });
  const adj = notes.map(() => []);
  const e = (kg && kg.e) || [];
  for (let k = 0; k + 1 < e.length; k += 2) {
    const a = e[k], b = e[k + 1];
    if (adj[a] && adj[b] && a !== b) { adj[a].push(b); adj[b].push(a); }
  }
  return { notes, adj };
}

// ---------------------------------------------------------------------------------------------------- words
const STOP = new Set(('a an and are as at be been but by can could did do does for from had has have how i if in into is it its of on or our '
  + 'that the their them then there these they this those to was we were what when where which who why will with would you your me my about '
  + 'any all some more most much many than so not no yes up out over under per via vs versus get got show tell give find list let lets just '
  + 'olympus oracle please every each other others one two new').split(' '));
// words that steer the question (intent / dates), never searched as content (kept raw and stemmed: see steerSet below)
const STEER_WORDS = (('learn learned learning today yesterday week weeks month months year latest recent recently newest summarize summary briefing '
  + 'compare comparison explain relationship relationships related relate connect connected connection connections link linked between '
  + 'contradict contradiction contradictions conflict conflicts conflicting disagree inconsistent stale outdated old fresh freshness date '
  + 'missing gap gaps insufficient unknown information info data repeated repeat duplicate duplicates again twice redo idea ideas '
  + 'prepare assignment task research-assignment hand handoff analyze analyse investigate search record records source sources discovery '
  + 'discoveries knowledge happened going on status since evidence proof proven supported support there have things thing '
  + 'opportunity opportunities business').split(' '));
const SYN = { zlarior: ['lit'], lit: ['zlarior'], payouts: ['payout'], rejection: ['rejected'], orderflow: ['order', 'flow'],
  sl: ['stop'], tp: ['target'], dd: ['drawdown'], pf: ['profit', 'factor'] };

export function stem(w) {
  if (/^\d/.test(w) || w.length < 4) return w;
  if (w.endsWith("'s")) w = w.slice(0, -2);
  if (w.length > 5 && w.endsWith('ies')) return w.slice(0, -3) + 'y';
  if (w.length > 5 && w.endsWith('ing')) return w.slice(0, -3);
  if (w.length > 4 && w.endsWith('ed') && !w.endsWith('eed')) return w.slice(0, -2);
  if (w.length > 4 && /(ches|shes|sses|xes)$/.test(w)) return w.slice(0, -2);
  if (w.length > 3 && w.endsWith('s') && !/(ss|us|is|as|os)$/.test(w)) return w.slice(0, -1);
  return w;
}
const STEER = new Set(STEER_WORDS.flatMap((w) => [w, stem(w)]));
const MONTH_WORD = /^(jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|may|june?|july?|aug(ust)?|sep(t|tember)?|oct(ober)?|nov(ember)?|dec(ember)?)$/;
export function words(text) {
  return String(text || '').toLowerCase().replace(/[’']/g, "'").match(/[a-z0-9][a-z0-9'+]*[a-z0-9+]|[a-z0-9]/g) || [];
}
export function tokenize(text) {
  const out = [];
  for (const w of words(text)) {
    if (STOP.has(w) || (w.length < 2 && !/\d/.test(w))) continue;
    out.push(stem(w.replace(/'s$/, '')));
  }
  return out;
}

// ---------------------------------------------------------------------------------------------------- records
export const KIND_LABEL = { note: 'Vault note', writeup: 'Research write-up', report: 'Research report', rejected: 'Tested and rejected',
  ledger: 'Findings ledger', strategy: 'STRATEGY.md', decision: 'Decide card' };
// Data Port files ORACLE reads when they exist (built by the other workspaces; each may be missing: never a fault)
export const EXTRAS = { genome: 'Research Genome', matrix: 'Intelligence Matrix', market: 'Market Intelligence', evidence: 'Evidence Explorer',
  journal: 'Learning Journal', sources: 'Source health', streams: 'Neural Streams', timeline: 'Memory Timeline', compute: 'Supercomputer',
  bridge: 'Nexus bridge', capital: 'Capital Network', opportunity: 'Opportunity Atlas', decision: 'Decision Network' };
const EXTRA_GROUP = { journal: 'verified', sources: 'verified', streams: 'verified', timeline: 'verified', compute: 'verified', bridge: 'verified',
  capital: 'verified', genome: 'supported', matrix: 'supported', market: 'supported', evidence: 'supported', decision: 'supported', opportunity: 'hypotheses' };
const ISO = /\b(20\d\d-\d\d-\d\d)/;
const firstStr = (o, keys) => { for (const k of keys) { const v = o[k]; if (typeof v === 'string' && v.trim()) return v.trim(); if (typeof v === 'number' && k === 'id') return String(v); } return ''; };
const clipText = (s, n) => { s = String(s || '').replace(/\s+/g, ' ').trim(); if (s.length <= n) return s; const c = s.slice(0, n - 1), sp = c.lastIndexOf(' '); return (sp > n * 0.6 ? c.slice(0, sp) : c).replace(/[ ,;:-]+$/, '') + '…'; };

// one Data Port file (unknown shape) -> records: every list of objects up to 3 levels down, each object one record
export function docsFromDataPort(name, doc, limit = 400) {
  const out = [];
  if (!doc || typeof doc !== 'object') return out;
  const src = Array.isArray(doc.src) ? doc.src.join(', ') : (typeof doc.src === 'string' ? doc.src : `tools/web_public/renaissance/dp/data/${name}.json`);
  const walk = (v, depth, path) => {
    if (out.length >= limit || depth > 3 || !v || typeof v !== 'object') return;
    if (Array.isArray(v)) {
      for (const x of v) {
        if (out.length >= limit) return;
        if (x && typeof x === 'object' && !Array.isArray(x)) {
          const title = firstStr(x, ['title', 'name', 'label', 'claim', 'question', 'hypothesis', 'headline', 'what', 'text', 'id']);
          if (!title) continue;
          const parts = [];
          for (const [k, val] of Object.entries(x)) {
            if (typeof val === 'string' && val.length > 2 && !/^(id|nid|href|url|src|file|icon|color)$/.test(k) && val !== title) parts.push(val);
          }
          const dm = ISO.exec(firstStr(x, ['date', 'asof', 'created', 'updated', 'at', 'day', 'when', 'added', 'tested']) || '');
          const note = firstStr(x, ['note', 'node', 'nid']);
          out.push({ id: `dp:${name}:${out.length}`, kind: `dp:${name}`, env: name, title: clipText(title, 160), text: clipText(parts.join(' · '), 760),
            date: dm ? dm[1] : '', src: firstStr(x, ['src', 'file', 'source', 'path']) || src, note, status: firstStr(x, ['status', 'verdict', 'state', 'result', 'outcome']),
            path });
        } else walk(x, depth + 1, path);
      }
    } else {
      for (const [k, val] of Object.entries(v)) if (val && typeof val === 'object' && !/^(src|g|e|n)$/.test(k)) walk(val, depth + 1, path ? `${path}.${k}` : k);
    }
  };
  walk(doc, 0, '');
  return out;
}

// ---------------------------------------------------------------------------------------------------- the corpus
const K1 = 1.2, B = 0.75;
export function buildCorpus(opts = {}) {
  const { index, kgraph, briefing, extras } = opts;
  const kg = notesFromKgraph(kgraph);
  const docs = [], byId = new Map(), noteById = new Map(), noteByNid = new Map(), noteDocs = new Map();
  for (const n of kg.notes) { noteById.set(n.id, n); noteByNid.set(n.nid, n); }
  const add = (d) => {
    if (!d || !d.id || byId.has(d.id)) return;
    const r = { id: String(d.id), kind: d.kind || 'record', title: String(d.title || ''), text: String(d.text || ''), date: d.date || '', src: d.src || '',
      note: d.note || '', status: String(d.status || ''), refs: d.refs || [], family: d.family || '', group: d.group || '', env: d.env || '' };
    if (r.note && !noteById.has(r.note)) {
      const viaNid = noteByNid.get(r.note);                 // a Data Port file may name the graph id instead of the vault name
      r.note = viaNid ? viaNid.id : '';
    }
    const tt = tokenize(r.title), xt = tokenize(`${r.text} ${r.status} ${r.family} ${r.group}`);
    const tf = new Map();
    for (const t of tt) tf.set(t, (tf.get(t) || 0) + 2);   // a title word counts twice
    for (const t of xt) tf.set(t, (tf.get(t) || 0) + 1);
    r.tf = tf; r.len = tt.length * 2 + xt.length; r.titleSet = new Set(tt);
    docs.push(r); byId.set(r.id, r);
    if (r.note && r.kind !== 'note') { if (!noteDocs.has(r.note)) noteDocs.set(r.note, []); noteDocs.get(r.note).push(r); }
  };
  for (const n of kg.notes) {
    const folder = GROUP_FOLDERS[n.group];
    add({ id: `n:${n.id}`, kind: 'note', title: n.title, text: n.summary, date: n.date, note: n.id, status: n.groupLabel, group: n.group,
      src: `vault/ZEUS Brain/${folder ? folder + '/' : ''}${n.id}.md` });
  }
  for (const d of (index && index.docs) || []) add(d);
  const brief = (briefing && briefing.records) || [];
  for (const d of brief) add(d);                           // before the index arrives: the briefing's own records
  const present = [], missing = [];
  for (const name of Object.keys(EXTRAS)) {
    if (!extras || !(name in extras)) continue;
    const doc = extras[name];
    if (doc && typeof doc === 'object') { const ds = docsFromDataPort(name, doc); ds.forEach(add); present.push({ name, records: ds.length, asof: doc.asof || '' }); }
    else missing.push(name);
  }
  const df = new Map();
  let total = 0;
  for (const d of docs) { total += d.len; for (const t of d.tf.keys()) df.set(t, (df.get(t) || 0) + 1); }
  const N = docs.length;
  const dates = docs.map((d) => d.date).filter(Boolean).sort();
  return {
    docs, byId, notes: kg.notes, adj: kg.adj, noteById, noteByNid, noteDocs, df, N, avgdl: total / Math.max(1, N),
    idf: (t) => { const n = df.get(t) || 0; return Math.log(1 + (N - n + 0.5) / (n + 0.5)); },
    sources: (index && index.sources) || [], kg: { asof: (kgraph && kgraph.asof) || '', notes: kg.notes.length, links: ((kgraph && kgraph.e) || []).length / 2 },
    briefing: briefing || null, briefIds: brief.map((d) => String(d.id)), extras: { present, missing }, asof: dates.length ? dates[dates.length - 1] : '',
    indexAsof: (index && index.asof) || '', full: !!index,
  };
}

// ---------------------------------------------------------------------------------------------------- the question
const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
const pad = (n) => String(n).padStart(2, '0');
const isoOf = (d) => `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
const dayAdd = (iso, n) => { const d = new Date(`${iso}T12:00:00Z`); d.setUTCDate(d.getUTCDate() + n); return isoOf(d); };
export const INTENTS = {
  briefing: 'Today’s learning', search: 'Search', relationships: 'Relationships', research: 'Research results', compare: 'Compared experiments',
  missing: 'Missing information', repeated: 'Repeated research ideas', contradictions: 'Contradictions', stale: 'Outdated sources',
  assignment: 'Research assignment', explain: 'Explanation', opportunity: 'Business opportunities',
};
const RX = {
  assignment: /\b(assignment|prepare (a |an )?(research|study|task)|research task|hand ?off|ask (chatgpt|claude) to)\b/,
  contradictions: /\b(contradict\w*|conflict\w*|disagree\w*|inconsisten\w*|clash\w*)\b/,
  stale: /\b(stale|outdated|out of date|old data|freshness|fresh|up to date|last updated)\b/,
  missing: /\b(missing|gaps?|insufficient|unknown|don'?t know|not enough|lack\w*|still open|open questions?|unanswered)\b/,
  repeated: /\b(repeat\w*|duplicat\w*|tested (more than once|twice|again)|already tested|redo\w*|same idea|again)\b/,
  compare: /\b(compar\w*|versus|vs\.?|difference between|side by side)\b/,
  relationships: /\b(relat\w*|connect\w*|link\w* (between|to)|path (between|from)|depend\w* on)\b/,
  opportunity: /\b(opportunit\w*|business|income|revenue|side hustle|money ideas?|earn more|make more money)\b/,
  briefing: /\b(learn\w*|new discover\w*|what'?s new|summar\w*|briefing|latest|recent\w*|today|happened)\b/,
  explain: /\b(explain\w*|what is|what are|how does|how do|why does|why do|what does)\b/,
  research: /\b(research|results?|experiments?|tested|backtests?|findings?|studies|study)\b/,
};

export function parseDates(lower, today) {
  if (!today) return null;
  const y = +today.slice(0, 4);
  let m;
  if (/\btoday\b/.test(lower)) return { from: today, to: today, label: 'today' };
  if (/\byesterday\b/.test(lower)) { const d = dayAdd(today, -1); return { from: d, to: d, label: 'yesterday' }; }
  if ((m = /\blast (\d{1,3}) days?\b/.exec(lower))) return { from: dayAdd(today, -(+m[1] - 1)), to: today, label: `last ${m[1]} days` };
  if (/\bthis week\b|\bpast week\b/.test(lower)) return { from: dayAdd(today, -6), to: today, label: 'this week' };
  if (/\blast week\b/.test(lower)) return { from: dayAdd(today, -13), to: dayAdd(today, -7), label: 'last week' };
  if (/\bthis month\b/.test(lower)) return { from: `${today.slice(0, 7)}-01`, to: today, label: 'this month' };
  if ((m = /\b(?:since|after|from) (20\d\d-\d\d-\d\d)\b/.exec(lower))) return { from: m[1], to: today, label: `since ${m[1]}` };
  if ((m = /\b(?:on )?(20\d\d-\d\d-\d\d)\b/.exec(lower))) return { from: m[1], to: m[1], label: m[1] };
  if ((m = /\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* (\d{1,2})\b/.exec(lower))) {
    const mo = MONTHS.indexOf(m[1]) + 1, yy = mo > +today.slice(5, 7) ? y - 1 : y, d = `${yy}-${pad(mo)}-${pad(+m[2])}`;
    return { from: d, to: d, label: d };
  }
  if ((m = /\bin (january|february|march|april|may|june|july|august|september|october|november|december)\b/.exec(lower))) {
    const mo = MONTHS.indexOf(m[1].slice(0, 3)) + 1, yy = mo > +today.slice(5, 7) ? y - 1 : y;
    const last = new Date(Date.UTC(yy, mo, 0)).getUTCDate();
    return { from: `${yy}-${pad(mo)}-01`, to: `${yy}-${pad(mo)}-${pad(last)}`, label: m[1] };
  }
  return null;
}

// the vault notes the question names (strategies, accounts, families, hubs, lessons, rules, news, apps; LIT = the Zlarior (LIT) note)
const EVENT_GROUPS = new Set(['trade', 'day', 'week', 'month']);
const ENTITY_GROUPS = new Set(['strategy', 'account', 'family', 'hub', 'lesson', 'rule', 'news', 'app']);
export function entitiesIn(corpus, q) {
  const lower = ` ${String(q).toLowerCase().replace(/[^a-z0-9()+\- ]+/g, ' ')} `, found = [];
  const names = [];
  for (const n of corpus.notes) {
    if (!ENTITY_GROUPS.has(n.group)) continue;
    const forms = new Set([n.id.toLowerCase(), n.title.toLowerCase()]);
    const paren = /\(([^)]+)\)/.exec(n.id);
    if (paren) forms.add(paren[1].toLowerCase());                   // "Zlarior (LIT)" -> "lit"; "ATLAS member MACD (macd_sweep)" -> "macd_sweep"
    if (n.group === 'account' || n.group === 'app') { const bare = n.id.replace(/^(Account|Apps) /, '').toLowerCase(); if (bare.length >= 3) forms.add(bare); }
    for (const f of forms) if (f.length >= 3) names.push([f, n]);
  }
  names.sort((a, b) => b[0].length - a[0].length || b[1].deg - a[1].deg);
  let rest = lower;
  for (const [f, n] of names) {
    const at = rest.indexOf(` ${f} `) >= 0 ? rest.indexOf(` ${f} `) : rest.indexOf(` ${f}'`);
    if (at < 0 || found.includes(n)) continue;
    found.push(n);
    rest = rest.slice(0, at) + ' '.repeat(f.length + 1) + rest.slice(at + f.length + 1);
  }
  return found;
}

export function parseQuery(q, today, corpus) {
  const raw = String(q || '').trim(), lower = raw.toLowerCase();
  const all = tokenize(raw);
  const content = all.filter((t) => (!STEER.has(t) && !MONTH_WORD.test(t)) || /^\d+k$|^(lit|atlas)$/.test(t));
  const terms = [], seen = new Set();
  for (const t of content) if (!seen.has(t)) { seen.add(t); terms.push({ t, w: 1 }); }
  const expanded = [];
  for (const { t } of terms.slice()) for (const s of SYN[t] || []) if (!seen.has(s)) { seen.add(s); terms.push({ t: s, w: 0.5 }); expanded.push(s); }
  let intent = 'search';
  for (const k of ['assignment', 'contradictions', 'stale', 'missing', 'repeated', 'compare', 'relationships', 'opportunity']) if (RX[k].test(lower)) { intent = k; break; }
  if (intent === 'search') {
    if (RX.briefing.test(lower) && !terms.length) intent = 'briefing';
    else if (RX.explain.test(lower)) intent = 'explain';
    else if (RX.research.test(lower)) intent = 'research';
    else if (RX.briefing.test(lower)) intent = 'research';            // "what has Olympus learned about ATLAS" = research results on ATLAS
    else if (!terms.length) intent = 'briefing';
  }
  const dates = parseDates(lower, today);
  return { raw, intent, label: INTENTS[intent], terms, expanded, dates, entities: corpus ? entitiesIn(corpus, raw) : [] };
}

// ---------------------------------------------------------------------------------------------------- retrieval
export function search(corpus, terms, opts = {}) {
  const { from, to, kinds, limit = 30, filter } = opts;
  const out = [];
  if (!terms || !terms.length) return out;
  const idf = terms.map((x) => corpus.idf(x.t));
  for (const d of corpus.docs) {
    if (kinds && !kinds.includes(d.kind)) continue;
    if ((from || to) && !(d.date && (!from || d.date >= from) && (!to || d.date <= to))) continue;
    if (filter && !filter(d)) continue;
    let s = 0, hit = 0;
    for (let i = 0; i < terms.length; i++) {
      const f = d.tf.get(terms[i].t);
      if (!f) continue;
      s += terms[i].w * idf[i] * (f * (K1 + 1)) / (f + K1 * (1 - B + B * d.len / corpus.avgdl));
      if (terms[i].w >= 1) hit++;
    }
    if (!s) continue;
    s *= 1 + 0.35 * Math.max(0, hit - 1);
    out.push({ d, s, hit });
  }
  out.sort((a, b) => b.s - a.s || (b.d.date || '').localeCompare(a.d.date || '') || (a.d.id < b.d.id ? -1 : 1));
  return limit ? out.slice(0, limit) : out;
}

// shortest path between two notes over the real links (breadth first, at most `max` links)
export function pathBetween(corpus, a, b, max = 4, avoid = null) {
  if (a === b) return [a];
  const prev = new Map([[a, -1]]);
  let frontier = [a];
  for (let depth = 0; depth < max && frontier.length; depth++) {
    const next = [];
    for (const u of frontier) {
      const nb = corpus.adj[u].slice().sort((x, y) => corpus.notes[y].deg - corpus.notes[x].deg);
      for (const v of nb) {
        if (prev.has(v) || (avoid && v !== b && avoid(v))) continue;
        prev.set(v, u);
        if (v === b) { const p = [b]; let w = u; while (w !== -1) { p.unshift(w); w = prev.get(w); } return p; }
        next.push(v);
      }
    }
    frontier = next;
  }
  return null;
}

// ---------------------------------------------------------------------------------------------------- the five evidence groups
export const GROUPS = [
  { key: 'verified', title: 'Verified Observations', icon: 'check' },
  { key: 'supported', title: 'Supported Findings', icon: 'layers' },
  { key: 'hypotheses', title: 'Hypotheses', icon: 'flask' },
  { key: 'contradictions', title: 'Contradictions', icon: 'warn' },
  { key: 'insufficient', title: 'Insufficient Evidence', icon: 'dots' },
];
const CONFLICT_RX = /\b(contradict\w*|conflicts?|conflicting|disagree\w*|inconsisten\w*|refuted)\b/i;
const INSUFF_RX = /\b(insufficient( data| evidence)?|not enough (data|days|trades|samples)|too few (days|trades|samples)|cannot be measured|can't be measured)\b/i;
const REPEAT_RX = /\b(already rejected|already tested|tested again|rejected again|not redone|not re-run|overlaps|same as the|= the \d\d-\d\d|duplicate\w*)\b/i;
const SUPERSEDED_RX = /\b(superseded|replaced by|no longer (true|valid|current))\b/i;
const STALE_RX = /\b(stale|out of date|outdated)\b/i;
// a record's words without the clipped last word (the builder cuts long records at a word and adds "…": a cut word says nothing)
const whole = (d) => d.text.replace(/\s*\S*…$/, '');

// which group one record belongs to (from its kind and its own status words; never a score)
export function classify(d, corpus) {
  const st = (d.status || '').toLowerCase();
  const head = `${d.title} ${d.text.slice(0, 500)}`;
  if (/\binsufficient\b/.test(st) || (d.kind !== 'note' && INSUFF_RX.test(head))) return 'insufficient';
  if (/\b(refuted|contradict|conflict)/.test(st) || (d.kind !== 'note' && CONFLICT_RX.test(d.title))) return 'contradictions';
  switch (d.kind) {
    case 'note': {
      if (['trade', 'day', 'week', 'month', 'account', 'news'].includes(d.group)) return 'verified';
      if (d.group === 'decide') return /\bopen\b/i.test(d.text) || /^open\b/i.test(d.text) ? 'hypotheses' : 'supported';
      if (d.group === 'research' && corpus) { const w = (corpus.noteDocs.get(d.note) || [])[0]; if (w) return classify(w, corpus); }
      return 'supported';
    }
    case 'writeup': case 'report':
      if (/^promising|\b(lead|pending|partial|untested|leaning)\b/.test(st)) return 'hypotheses';
      return 'supported';
    case 'rejected': return 'supported';
    case 'ledger':
      if (/\b(watch|card|branch|owner)\b/.test(st)) return 'hypotheses';
      return 'verified';
    case 'strategy': return 'supported';
    case 'decision': return /^(yes|no)\b/.test(st) ? 'supported' : 'hypotheses';
    default: {
      if (/verif|observ|measur|done|ok\b|landed|fixed/.test(st)) return 'verified';
      if (/hypoth|propos|idea|open|pending|untested|planned/.test(st)) return 'hypotheses';
      if (/tested|support|accept|adopt|reject|confirm/.test(st)) return 'supported';
      return EXTRA_GROUP[d.env] || 'supported';
    }
  }
}

// the sentence of a record that best answers the question (its own words), else its title
export function sentences(text) {
  return String(text || '').replace(/([.!?;])\s+(?=[A-Z0-9"(“$-])/g, '$1\u0001').split('\u0001').map((s) => s.trim()).filter(Boolean);
}
export function snippet(d, terms, max = 220) {
  const want = new Set((terms || []).map((x) => x.t));
  if (!want.size) return clipText(d.kind === 'note' && d.text ? `${d.title}: ${d.text}` : d.title || d.text, max);
  let best = null, bs = 0;
  for (const s of sentences(d.text)) {
    const tk = tokenize(s); let sc = 0;
    for (const t of new Set(tk)) if (want.has(t)) sc++;
    if (sc > bs) { bs = sc; best = s; }
  }
  let titleHits = 0;
  for (const t of d.titleSet || []) if (want.has(t)) titleHits++;
  if (!best || titleHits >= bs) return clipText(d.kind === 'note' && d.text ? `${d.title}: ${d.text}` : d.title, max);
  return lineWith(d, best, max);
}
// a long sentence cut so the matching words stay in view ("…" marks the cut)
export function around(s, rx, max = 200) {
  const m = rx.exec(s);
  if (!m || s.length <= max || m.index < max * 0.55) return s;
  let at = Math.max(0, m.index - 70);
  const sp = s.indexOf(' ', at);
  at = sp > 0 && sp < m.index ? sp + 1 : at;
  return `…${s.slice(at)}`;
}
// the record's own sentence, led by its title unless the sentence is where the record starts
export function lineWith(d, sentence, max = 220) {
  const head = d.title.slice(0, 24);
  const self = d.kind !== 'note' && sentence.length >= 30 && (d.text.startsWith(sentence.slice(0, 24)) || sentence.includes(head));
  return clipText(self ? sentence : `${d.title}: ${sentence}`, max);
}

export function hrefOf(d) {
  if (d.note) return `../graph.html?n=${encodeURIComponent(d.note)}`;
  if (d.kind === 'decision') return '../../business/';
  if (d.env && EXTRAS[d.env]) return `${d.env}.html`;
  return '';
}
export function labelOf(d) { return d.kind === 'note' && d.status ? `Vault · ${d.status}` : KIND_LABEL[d.kind] || EXTRAS[d.env] || d.kind; }

// ---------------------------------------------------------------------------------------------------- composing an answer
function itemOf(d, terms, extra) {
  return Object.assign({ text: snippet(d, terms), doc: d, records: [d.id] }, extra || {});
}
const plainItem = (text, extra) => Object.assign({ text, doc: null, records: [] }, extra || {});

const jaccard = (A, B) => { let sh = 0; for (const t of A) if (B.has(t)) sh++; return sh / (A.size + B.size - sh || 1); };
export function foldSimilar(items) {
  const out = [];
  for (const it of items) {
    const d = it.doc;
    const host = d && d.titleSet && d.titleSet.size >= 4
      && out.find((o) => o.doc && o.doc.kind === d.kind && o.doc.src === d.src && o.doc.titleSet && jaccard(o.doc.titleSet, d.titleSet) >= 0.5);
    if (host) { (host.similar || (host.similar = [])).push({ id: d.id, text: it.text, date: d.date || '' }); host.records = host.records.concat(it.records); }
    else out.push(it);
  }
  return out;
}
function emptyGroups() { const g = {}; for (const x of GROUPS) g[x.key] = []; return g; }
const fmtDay = (iso) => { if (!iso) return ''; const d = new Date(`${iso}T12:00:00Z`); return `${d.getUTCDate()} ${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getUTCMonth()]}`; };
export { fmtDay };

// records that a writeup and its own vault note both are: keep one (the record with the most words), the note stays highlighted
function dedupe(list) {
  const seen = new Set(), out = [];
  for (const h of list) {
    const key = h.d.kind === 'note' ? `note:${h.d.note}` : h.d.id;
    if (seen.has(key)) continue;
    if (h.d.kind === 'note' && list.some((o) => o.d.kind !== 'note' && o.d.note === h.d.note)) continue;
    seen.add(key); out.push(h);
  }
  return out;
}

export function ask(corpus, q, opts = {}) {
  const now = typeof opts.clock === 'function' ? opts.clock : () => 0;
  const t0 = now();
  const today = opts.today || corpus.asof;
  const pq = parseQuery(q, today, corpus);
  const terms = pq.terms, trace = [], groups = emptyGroups();
  const used = new Map();                      // doc id -> doc (every record the answer stands on)
  const nodeSet = new Map();                   // note index -> why
  const linkSet = new Set();
  const put = (key, item) => { groups[key].push(item); for (const id of item.records) { const d = corpus.byId.get(id); if (d) used.set(id, d); } };
  const seed = (d, why) => { if (d && d.note && corpus.noteById.has(d.note)) { const n = corpus.noteById.get(d.note); if (!nodeSet.has(n.i)) nodeSet.set(n.i, why); } };
  const dates = pq.dates && pq.intent !== 'briefing' ? pq.dates : null;
  trace.push({ step: 'Question', detail: `read as “${pq.label}”` + (terms.length ? `; searched words: ${terms.filter((x) => x.w >= 1).map((x) => x.t).join(', ')}` : '; no topic words')
    + (pq.expanded.length ? `; also: ${pq.expanded.join(', ')} (same thing in Olympus)` : '') + (dates ? `; dates ${dates.from} to ${dates.to}` : '') });
  const scope = `${corpus.N.toLocaleString('en-US')} records (${corpus.kg.notes.toLocaleString('en-US')} vault notes + ${(corpus.N - corpus.kg.notes).toLocaleString('en-US')} file records${corpus.extras.present.length ? `, incl. ${corpus.extras.present.length} Data Port files` : ''})`;
  let hits = [], lead = '';
  const termWords = terms.filter((x) => x.w >= 1);

  const own = { contradictions: CONFLICT_RX, repeated: REPEAT_RX, missing: INSUFF_RX }[pq.intent];
  const lineOf = (d) => { if (own) { const s = sentences(whole(d)).find((x) => own.test(x)); if (s) return lineWith(d, around(s, own)); } return snippet(d, terms); };
  const groupOf = (d) => (pq.intent === 'contradictions' && d.kind !== 'note' && CONFLICT_RX.test(whole(d)) ? 'contradictions' : classify(d, corpus));
  const addHits = (list, why) => { for (const h of dedupe(list)) { put(groupOf(h.d), itemOf(h.d, terms, { via: why, text: lineOf(h.d) })); seed(h.d, why); } };
  const zeroTerms = () => termWords.filter((x) => !corpus.df.get(x.t));

  if (pq.intent === 'briefing') {
    const ids = corpus.briefIds.length ? corpus.briefIds : [];
    const recs = ids.map((id) => corpus.byId.get(id)).filter(Boolean);
    const todayRecs = recs.filter((d) => d.date === today);
    const ordered = todayRecs.concat(recs.filter((d) => d.date !== today));
    for (const d of ordered) { put(classify(d, corpus), itemOf(d, [], { via: d.date === today ? 'today' : 'newest' })); seed(d, 'newest record'); }
    const span = recs.length ? `${fmtDay(recs[recs.length - 1].date)} – ${fmtDay(recs[0].date)}` : '';
    lead = todayRecs.length ? `${todayRecs.length} record${todayRecs.length > 1 ? 's' : ''} dated today (${fmtDay(today)}); the rest are each source’s newest records (${span}).`
      : recs.length ? `Nothing is dated today (${fmtDay(today)}) yet. The newest records of each source, ${span}:` : 'No dated records found.';
    trace.push({ step: 'Newest records', detail: `${recs.length} records: each source’s newest date and the two days before (briefing.json${corpus.briefing && corpus.briefing.asof ? `, as of ${corpus.briefing.asof}` : ''})` });
    // one hop to each record's context (its family / strategy / account notes): the graph shows where the new learning sits
    let ctx = 0;
    for (const i of Array.from(nodeSet.keys())) {
      const nb = corpus.adj[i].filter((j) => ['family', 'strategy', 'account'].includes(corpus.notes[j].group)).sort((a, b) => corpus.notes[b].deg - corpus.notes[a].deg).slice(0, 2);
      for (const j of nb) { if (!nodeSet.has(j)) { nodeSet.set(j, 'context'); ctx++; } linkSet.add(i < j ? `${i}-${j}` : `${j}-${i}`); }
    }
    trace.push({ step: 'Graph', detail: `${nodeSet.size - ctx} notes of these records + ${ctx} family / strategy / account notes they link to (1 hop)` });
  } else if (pq.intent === 'stale') {
    const rows = (corpus.sources || []).map((s) => ({ ...s })).filter((s) => s.kind);
    const newestOf = (kind) => { let best = null; for (const d of corpus.docs) if (d.kind === kind && d.date && (!best || d.date > best.date)) best = d; return best; };
    for (const s of rows) {
      const nd = s.newest ? newestOf(s.kind) : null;
      const age = s.newest && today ? Math.round((Date.parse(`${today}T12:00:00Z`) - Date.parse(`${s.newest}T12:00:00Z`)) / 864e5) : null;
      const text = s.newest ? `${s.label}: newest record ${s.newest}${age != null ? ` (${age} day${age === 1 ? '' : 's'} before ${fmtDay(today)})` : ''} · ${s.records.toLocaleString('en-US')} records · ${s.where}`
        : `${s.label}: ${s.records.toLocaleString('en-US')} records carry no date, so their freshness cannot be told · ${s.where}`;
      put(s.newest ? 'verified' : 'insufficient', plainItem(text, { stale: age != null && age > 7, source: s.where, records: nd ? [nd.id] : [] }));
      if (nd) seed(nd, 'newest');
    }
    for (const p of corpus.extras.present) put(p.asof ? 'verified' : 'insufficient', plainItem(`${EXTRAS[p.name]} (dp/data/${p.name}.json): ${p.records} records${p.asof ? `, as of ${p.asof}` : ', no as-of date'}`));
    const pick = (rx, n) => {
      const pool = corpus.docs.filter((d) => d.kind !== 'note' && rx.test(whole(d)));
      const ranked = termWords.length ? search(corpus, terms, { filter: (d) => rx.test(whole(d)) && d.kind !== 'note', limit: n })
        : pool.sort((a, b) => (b.date || '').localeCompare(a.date || '') || (a.id < b.id ? -1 : 1)).slice(0, n).map((d) => ({ d, s: 0 }));
      return { pool, ranked };
    };
    const sup = pick(SUPERSEDED_RX, 6), old = pick(STALE_RX, 6);
    for (const h of old.ranked) { const s = sentences(whole(h.d)).find((x) => STALE_RX.test(x)); put('verified', itemOf(h.d, terms, { via: 'reports stale data', text: s ? lineWith(h.d, around(s, STALE_RX)) : snippet(h.d, terms) })); seed(h.d, 'stale'); }
    for (const h of sup.ranked) { const s = sentences(whole(h.d)).find((x) => SUPERSEDED_RX.test(x)); put('contradictions', itemOf(h.d, terms, { via: 'superseded', text: s ? lineWith(h.d, around(s, SUPERSEDED_RX)) : snippet(h.d, terms) })); seed(h.d, 'superseded'); }
    lead = 'How fresh each authorized source is (its newest dated record; older than 7 days is marked stale), records that report stale data, and records that say a newer one replaced them.';
    trace.push({ step: 'Freshness', detail: `${rows.length} sources by newest record date; ${old.pool.length} records report stale or out-of-date data; ${sup.pool.length} say they were superseded` });
  } else {
    // the candidate records of each intent, then BM25 over them
    let filter = null, kinds = null, limit = 14;
    if (pq.intent === 'contradictions') filter = (d) => d.kind !== 'note' && (CONFLICT_RX.test(whole(d)) || CONFLICT_RX.test(d.status));
    if (pq.intent === 'repeated') filter = (d) => d.kind !== 'note' && (REPEAT_RX.test(whole(d)) || REPEAT_RX.test(d.status));
    if (pq.intent === 'missing') filter = (d) => (d.kind === 'decision' && !/^(yes|no)\b/i.test(d.status)) || INSUFF_RX.test(whole(d).slice(0, 600)) || /\binsufficient\b/i.test(d.status) || (d.kind === 'ledger' && /\b(watch|owner|open)\b/i.test(d.status));
    if (pq.intent === 'research' || pq.intent === 'compare') kinds = ['writeup', 'report', 'rejected', 'dp:genome', 'dp:matrix', 'dp:evidence', 'note'];
    if (pq.intent === 'compare') limit = 10;
    if (pq.intent === 'opportunity') {
      for (const s of ['money', 'income', 'revenue', 'business', 'payout', 'offer', 'product']) if (!terms.some((x) => x.t === s)) terms.push({ t: s, w: 0.35 });
      filter = (d) => ['writeup', 'report', 'decision', 'dp:opportunity', 'dp:capital'].includes(d.kind) || (d.kind === 'note' && ['research', 'decide', 'family'].includes(d.group));
    }
    const noTermsList = ['contradictions', 'repeated', 'missing'].includes(pq.intent) && !termWords.length;
    if (noTermsList) {
      hits = corpus.docs.filter((d) => filter(d) && (!dates || (d.date && d.date >= dates.from && d.date <= dates.to)))
        .sort((a, b) => (b.date || '').localeCompare(a.date || '') || (a.id < b.id ? -1 : 1)).slice(0, limit).map((d) => ({ d, s: 0 }));
      trace.push({ step: 'Records', detail: `${corpus.docs.filter(filter).length} records whose own words say so (${pq.intent === 'contradictions' ? 'conflict, contradicts, disagrees, refuted' : pq.intent === 'repeated' ? 'already rejected, tested again, overlaps, not redone' : 'open decisions, insufficient data, watch items'}); newest ${hits.length} shown` });
    } else {
      const all = search(corpus, terms, { from: dates && dates.from, to: dates && dates.to, kinds, filter, limit: 0 });
      // short event notes (one trade, one day) win BM25 on length alone: below the records that explain, unless the question has dates
      const deep = ['explain', 'research', 'compare', 'opportunity', 'assignment'].includes(pq.intent);
      all.forEach((h) => {
        if (h.d.kind === 'note' && EVENT_GROUPS.has(h.d.group) && !dates) h.s *= deep ? 0.2 : 0.5;
        if (pq.intent === 'explain' && (h.d.kind === 'strategy' || ['strategy', 'rule', 'family'].includes(h.d.group))) h.s *= 1.6;
      });
      all.sort((a, b) => b.s - a.s || (b.d.date || '').localeCompare(a.d.date || '') || (a.d.id < b.d.id ? -1 : 1));
      hits = all.slice(0, limit);
      trace.push({ step: 'Search', detail: `BM25 over ${scope}${kinds ? ` (kinds: ${kinds.join(', ')})` : ''}${filter ? ' (only records that say so in their own words)' : ''}: ${all.length} matched, top ${hits.length} kept` });
    }
    addHits(hits, 'search');
    // graph: the notes of the top records, one hop out (two for relationships); a neighbour is kept only when it also answers the question
    const seeds = Array.from(nodeSet.keys());
    if (seeds.length && termWords.length) {
      const deepQ = ['explain', 'research', 'compare', 'opportunity', 'assignment'].includes(pq.intent) && !dates;
      const noteHits = new Map(search(corpus, terms, { kinds: ['note'], limit: 0, filter: (d) => !(deepQ && EVENT_GROUPS.has(d.group)) }).map((h) => [h.d.note, h]));
      let reach = 0; const kept = [];
      for (const i of seeds) for (const j of corpus.adj[i]) {
        reach++;
        const h = noteHits.get(corpus.notes[j].id);
        if (h && !nodeSet.has(j)) kept.push({ i, j, h });
      }
      kept.sort((a, b) => b.h.s - a.h.s);
      const take = [];
      for (const k of kept) { if (take.length >= 8) break; if (!take.some((x) => x.j === k.j)) take.push(k); }
      for (const k of take) {
        nodeSet.set(k.j, 'linked'); linkSet.add(k.i < k.j ? `${k.i}-${k.j}` : `${k.j}-${k.i}`);
        if (!used.has(k.h.d.id)) put(classify(k.h.d, corpus), itemOf(k.h.d, terms, { via: `linked to ${corpus.notes[k.i].title}` }));
      }
      trace.push({ step: 'Graph', detail: `${seeds.length} notes of the top records → ${reach} links followed (1 hop) → ${take.length} linked notes kept (they also match the question)` });
    }
    // relationships: the real path between the named notes
    if (pq.intent === 'relationships' || (pq.intent === 'compare' && pq.entities.length >= 2)) {
      const ents = pq.entities.slice(0, 2);
      if (ents.length === 2) {
        const isHub = (v) => corpus.notes[v].group === 'hub';     // every note links a ZEUS hub: a path through one says little
        const p = pathBetween(corpus, ents[0].i, ents[1].i, 4, isHub) || pathBetween(corpus, ents[0].i, ents[1].i, 4);
        if (p) {
          for (let k = 0; k < p.length; k++) { nodeSet.set(p[k], 'path'); if (k) linkSet.add(p[k - 1] < p[k] ? `${p[k - 1]}-${p[k]}` : `${p[k]}-${p[k - 1]}`); }
          const shared = corpus.adj[ents[0].i].filter((x) => corpus.adj[ents[1].i].includes(x))
            .sort((x, y) => (corpus.notes[x].group === 'hub') - (corpus.notes[y].group === 'hub') || corpus.notes[y].deg - corpus.notes[x].deg);
          put('verified', plainItem(`In the vault, ${ents[0].title} and ${ents[1].title} are ${p.length - 1} link${p.length > 2 ? 's' : ''} apart: ${p.map((i) => corpus.notes[i].title).join(' → ')}.`,
            { records: p.map((i) => `n:${corpus.notes[i].id}`), via: 'graph path' }));
          if (shared.length) put('verified', plainItem(`${shared.length} note${shared.length > 1 ? 's link' : ' links'} to both, e.g. ${shared.slice(0, 4).map((i) => corpus.notes[i].title).join(', ')}.`,
            { records: shared.slice(0, 4).map((i) => `n:${corpus.notes[i].id}`), via: 'shared links' }));
          shared.slice(0, 4).forEach((i) => { nodeSet.set(i, 'shared'); linkSet.add(i < ents[0].i ? `${i}-${ents[0].i}` : `${ents[0].i}-${i}`); linkSet.add(i < ents[1].i ? `${i}-${ents[1].i}` : `${ents[1].i}-${i}`); });
          trace.push({ step: 'Path', detail: `breadth-first over the vault links: ${p.length - 1} links from ${ents[0].title} to ${ents[1].title}; ${shared.length} notes link to both` });
        } else {
          put('insufficient', plainItem(`No path of 4 links or fewer joins ${ents[0].title} and ${ents[1].title} in the vault.`));
        }
      } else if (ents.length === 1) {
        const e0 = ents[0], by = {};
        for (const j of corpus.adj[e0.i]) { const g = corpus.notes[j].groupLabel; by[g] = (by[g] || 0) + 1; }
        const top = corpus.adj[e0.i].slice().sort((a, b) => corpus.notes[b].deg - corpus.notes[a].deg).slice(0, 6);
        nodeSet.set(e0.i, 'named');
        top.forEach((j) => { nodeSet.set(j, 'neighbour'); linkSet.add(j < e0.i ? `${j}-${e0.i}` : `${e0.i}-${j}`); });
        put('verified', plainItem(`${e0.title} links to ${corpus.adj[e0.i].length} notes: ${Object.entries(by).sort((a, b) => b[1] - a[1]).map(([g, n]) => `${n} ${g.toLowerCase()}`).join(', ')}.`,
          { records: [`n:${e0.id}`], via: 'graph links' }));
        trace.push({ step: 'Graph', detail: `${e0.title}: ${corpus.adj[e0.i].length} direct links, the ${top.length} best-linked shown` });
      } else trace.push({ step: 'Graph', detail: 'no vault note named in the question (e.g. ATLAS, LIT, a family or an account): searched by words instead' });
    }
    if (pq.intent === 'repeated') {
      // near-duplicate titles among tested ideas: the same words in two records (a real count, not a score)
      const pool = corpus.docs.filter((d) => ['rejected', 'writeup', 'report'].includes(d.kind) && d.titleSet.size >= 3);
      const byTok = new Map();
      pool.forEach((d, k) => { for (const t of d.titleSet) { if (!byTok.has(t)) byTok.set(t, []); byTok.get(t).push(k); } });
      const pairs = [];
      for (let a = 0; a < pool.length; a++) {
        const cand = new Map();
        for (const t of pool[a].titleSet) for (const b of byTok.get(t)) if (b > a) cand.set(b, (cand.get(b) || 0) + 1);
        for (const [b, sh] of cand) {
          if (sh < 3) continue;
          const A = pool[a].titleSet, Bs = pool[b].titleSet, un = A.size + Bs.size - sh;
          if (sh / un >= 0.6 && (!termWords.length || termWords.some((x) => A.has(x.t) || Bs.has(x.t)))) pairs.push({ a: pool[a], b: pool[b], sh, un });
        }
      }
      pairs.sort((x, y) => y.sh / y.un - x.sh / x.un || y.sh - x.sh);
      for (const p of pairs.slice(0, 6)) {
        put('contradictions', plainItem(`Same idea twice? “${clipText(p.a.title, 70)}” (${p.a.date || 'undated'}) and “${clipText(p.b.title, 70)}” (${p.b.date || 'undated'}) share ${p.sh} of ${p.un} title words.`,
          { records: [p.a.id, p.b.id], via: 'title words' }));
        seed(p.a, 'repeat'); seed(p.b, 'repeat');
      }
      trace.push({ step: 'Duplicates', detail: `${pool.length} tested ideas compared title by title: ${pairs.length} pairs share at least 60% of their title words` });
    }
    if (pq.intent === 'missing' || pq.intent === 'stale') {
      for (const name of corpus.extras.missing) put('insufficient', plainItem(`${EXTRAS[name]} (dp/data/${name}.json) is not on the site yet, so ORACLE cannot search it.`));
    }
    const zero = zeroTerms();
    if (zero.length) put('insufficient', plainItem(`No record mentions “${zero.map((x) => x.t).join('”, “')}”.`, { via: 'no match' }));
    if (!hits.length && !zero.length && pq.intent !== 'relationships') put('insufficient', plainItem(termWords.length ? 'No record matches this question.' : 'Ask about a topic, a strategy, an account or a date.'));
    else if (hits.length && hits.length < 3 && termWords.length) put('insufficient', plainItem(`Only ${hits.length} record${hits.length > 1 ? 's' : ''} match; the answer may be incomplete.`));
    if (pq.intent === 'compare') lead = hits.length ? `${hits.length} experiments side by side, each with its own verdict and date.` : '';
    if (pq.intent === 'assignment') lead = 'The records below are the evidence for the assignment; their notes become its evidence list.';
  }
  // the edges: every real link between two highlighted notes (the traversal's own steps included)
  const idx = Array.from(nodeSet.keys());
  const inSet = new Set(idx);
  for (const i of idx) for (const j of corpus.adj[i]) if (i < j && inSet.has(j)) linkSet.add(`${i}-${j}`);
  const edges = Array.from(linkSet).slice(0, 120).map((k) => k.split('-').map(Number)).filter(([a, b]) => corpus.notes[a] && corpus.notes[b]);
  const nodes = idx.map((i) => corpus.notes[i]);
  const srcMap = new Map();
  for (const d of used.values()) {
    const key = d.kind === 'note' ? 'vault/ZEUS Brain' : d.src;
    const s = srcMap.get(key) || { src: key, label: d.kind === 'note' ? 'ZEUS Brain vault' : labelOf(d), records: 0, newest: '' };
    s.records++; if (d.date && d.date > s.newest) s.newest = d.date;
    srcMap.set(key, s);
  }
  const sources = Array.from(srcMap.values()).sort((a, b) => b.records - a.records || (a.src < b.src ? -1 : 1));
  // near-identical lines of one file (one ledger round per night, say) fold into the first: it shows "+n similar" and keeps their records
  if (pq.intent !== 'compare') for (const g of GROUPS) groups[g.key] = foldSimilar(groups[g.key]);
  const counts = {}; for (const g of GROUPS) counts[g.key] = new Set(groups[g.key].flatMap((x) => x.records)).size;
  trace.push({ step: 'Grouped', detail: GROUPS.map((g) => `${g.title.toLowerCase()} ${groups[g.key].length}`).join(' · ') + ' (by each record’s kind and its own status words)' });
  if (corpus.extras.missing.length) trace.push({ step: 'Not searched', detail: `not on the site yet: ${corpus.extras.missing.map((n) => `${n}.json`).join(', ')}` });
  const ms = now() - t0;
  if (ms) trace.push({ step: 'Time', detail: `${Math.round(ms)} ms on this device` });
  const records = used.size;
  const ans = { q: pq.raw, intent: pq.intent, label: pq.label, terms, dates: pq.dates, entities: pq.entities.map((n) => n.id), today, lead, groups, counts,
    records, sources, nodes: nodes.map((n) => n.nid), noteIds: nodes.map((n) => n.id), edges: edges.map(([a, b]) => [corpus.notes[a].nid, corpus.notes[b].nid]),
    edgeIdx: edges, nodeIdx: idx, trace, ms };
  ans.speech = speechOf(ans);
  return ans;
}

// what the voice says: the question's label, the count, the first line of each group (all cut from the records)
export function speechOf(a) {
  const parts = [`${a.label}. ${a.records} record${a.records === 1 ? '' : 's'}.`];
  if (a.lead) parts.push(a.lead);
  for (const g of GROUPS) {
    const it = a.groups[g.key];
    if (!it || !it.length) continue;
    parts.push(`${g.title}, ${it.length}. ${it[0].text.replace(/…$/, '')}.`);
  }
  let s = parts.join(' ');
  if (s.length > 900) s = clipText(s, 900);
  return s;
}

// the bridge file for a research assignment (dp-ops documents the same format; Claude reads handoff/inbox/ in its next session)
export function assignment({ to, title, question, evidence, created }) {
  const who = to === 'chatgpt' ? 'chatgpt' : 'claude';
  const ok = /^\d{4}-\d\d-\d\d$/.test(String(created || ''));
  return { kind: 'assignment', to: who, title: clipText(String(title || question || 'Research assignment'), 120), question: String(question || '').trim(),
    evidence: Array.from(new Set((evidence || []).map(String))).slice(0, 60), created: ok ? created : '' };
}
export function assignmentName(a) {
  return `assignment-${slug(a.title).slice(0, 48) || 'research'}-${a.created || 'undated'}.json`;
}
