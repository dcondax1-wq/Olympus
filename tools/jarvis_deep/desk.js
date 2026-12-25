/* JARVIS Deep, the desk (2026-12-25): every Olympus dashboard as tools Claude can call. Pure: no DOM, no network of its own, runs in node.
 * The builder (tools/jarvis_deep.py) copies today's published data beside the page: data/index.json (every page of renaissance/rooms.js, the
 * files behind it, their age), data/<file>.json, data/find.json (one search row per record). Nothing here is live and nothing says it is:
 * each result carries as_of + age. A number on a picture or in a comparison is looked up here by its place in a file, never typed by a model. */
const arr = (x) => (Array.isArray(x) ? x : []);
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const low = (s) => String(s == null ? '' : s).toLowerCase();
const flat = (s) => low(s).replace(/[^a-z0-9]+/g, ' ').trim();
const cut = (s, n) => { s = String(s == null ? '' : s); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };

/* ------------------------------------------------------------------ ages */
export function ageWords(sec) {
  if (!Number.isFinite(sec)) return 'age unknown';
  const m = Math.max(0, Math.round(sec / 60));
  if (m < 2) return 'just now'; if (m < 90) return m + ' min old';
  const h = Math.round(m / 60); if (h < 36) return h + ' hours old';
  return Math.round(h / 24) + ' days old';
}
export function etWhen(t) {
  if (!Number.isFinite(t)) return '';
  return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date(t * 1000)) + ' ET';
}

/* ------------------------------------------------------------------ one place in a file: "accounts.atlas.room", "rows[-1][1]", "rows[-20:]" */
export function at(root, part) {
  let v = root; const p = String(part || '').trim();
  if (!p || p === '.') return v;
  const toks = p.match(/\[[^\]]*\]|[^.[\]]+/g) || [];
  for (const tk of toks) {
    if (v == null) return undefined;
    if (tk[0] === '[') {
      const s = tk.slice(1, -1).replace(/['"]/g, '').trim(), sl = /^(-?\d*):(-?\d*)$/.exec(s);
      if (sl) { if (!Array.isArray(v)) return undefined; v = v.slice(sl[1] === '' ? 0 : +sl[1], sl[2] === '' ? undefined : +sl[2]); continue; }
      if (/^-?\d+$/.test(s) && Array.isArray(v)) { v = v[+s < 0 ? v.length + +s : +s]; continue; }
      v = step(v, s); continue;
    }
    v = step(v, tk.trim());
  }
  return v;
}
function step(v, k) {
  if (Array.isArray(v)) {
    if (/^-?\d+$/.test(k)) return v[+k < 0 ? v.length + +k : +k];
    const f = flat(k), by = (t) => v.find((x) => isObj(x) && ['key', 'id', 'name', 'title', 't', 'label', 'code', 'day', 'date'].some((n) => t(flat(x[n]))))
      || v.find((x) => Array.isArray(x) && t(flat(x[0])));
    return by((s) => s === f) || by((s) => !!s && s.includes(f));
  }
  if (!isObj(v)) return undefined;
  if (Object.prototype.hasOwnProperty.call(v, k)) return v[k];
  const hit = Object.keys(v).find((x) => low(x) === low(k)); return hit ? v[hit] : undefined;
}

/* ------------------------------------------------------------------ a big value made small enough to read; says what was left out */
function shrink(v, d, n, s, S) {
  if (typeof v === 'string') { if (v.length > s) S.cut = true; return cut(v, s); }
  if (v == null || typeof v !== 'object') return typeof v === 'number' && !Number.isInteger(v) ? +v.toPrecision(10) : v;
  if (d <= 0) { S.cut = true; return Array.isArray(v) ? `[${v.length} items]` : `{${cut(Object.keys(v).join(', '), 100)}}`; }
  if (Array.isArray(v)) {
    if (v.length <= n) return v.map((x) => shrink(x, d - 1, n, s, S));
    S.cut = true;
    const day = (x) => String(Array.isArray(x) ? x[0] : isObj(x) ? x.date || x.day || x.d || x.t || '' : ''), a = day(v[0]), z = day(v[v.length - 1]);
    if (a && z && a < z) return [`(${v.length} items, oldest first; the newest ${n}:)`, ...v.slice(-n).map((x) => shrink(x, d - 1, n, s, S))];
    return [...v.slice(0, n).map((x) => shrink(x, d - 1, n, s, S)), `(+${v.length - n} more)`];
  }
  const o = {}; for (const k of Object.keys(v)) if (v[k] !== null && v[k] !== '') o[k] = shrink(v[k], d - 1, n, s, S); return o;
}
export function outline(v, budget) {
  let out, S;
  for (const [d, n, s] of [[99, 9999, 9999], [8, 60, 600], [7, 30, 400], [6, 18, 260], [5, 12, 200], [5, 8, 140], [4, 6, 110], [3, 4, 80], [2, 3, 60], [1, 2, 40]]) {
    S = { cut: false }; out = shrink(v, d, n, s, S);
    if ((JSON.stringify(out) || '').length <= budget) return { data: out, cut: S.cut };
  }
  return { data: cut(JSON.stringify(out), budget), cut: true };
}

/* ------------------------------------------------------------------ keyword search (rarer words count more) */
const STOP = new Set('the and for with that this what when where which who how why are was were you your our his her its can could should would will from into about have has had not but all any one get got does did out just than then them they there their more most much many some also only very show tell give'.split(' '));
const words = (s) => [...new Set((low(s).match(/[a-z0-9$%][a-z0-9$.%-]*[a-z0-9%]|[a-z0-9]/g) || []).filter((w) => w.length > 1 && !STOP.has(w)))];
export function rank(query, rows, n) {
  const q = words(query); if (!q.length || !rows.length) return [];
  const L = rows.map((r) => [low(r.d + ' ' + r.h), low(r.x)]), df = {};
  for (const w of q) df[w] = L.reduce((c, l) => c + (l[0].includes(w) || l[1].includes(w) ? 1 : 0), 0);
  return rows.map((r, i) => {
    let sc = 0, hit = 0;
    for (const w of q) { if (!df[w]) continue; const h = L[i][0].includes(w) ? 1 : 0, x = Math.min(5, L[i][1].split(w).length - 1); if (h || x) { hit++; sc += Math.log(1 + rows.length / df[w]) * (h * 2.5 + Math.log(1 + x)); } }
    return { r, sc: sc * (hit / q.length) };
  }).filter((x) => x.sc > 0).sort((a, b) => b.sc - a.sc).slice(0, n).map(({ r }) => {
    const lx = low(r.x); let k = -1; for (const w of q) { const j = lx.indexOf(w); if (j >= 0 && (k < 0 || j < k)) k = j; }
    const from = Math.max(0, k - 120); return { ...r, x: (from ? '…' : '') + cut(String(r.x).slice(from), 420) };
  });
}

/* ------------------------------------------------------------------ arithmetic without eval */
export function calc(expr) {
  const s = String(expr || '').replace(/[$,_\s]/g, '').replace(/×/g, '*').replace(/÷/g, '/').replace(/−/g, '-'), T = s.match(/\d+\.?\d*(?:e[+-]?\d+)?|\.\d+|[a-z]+|\*\*|[-+*/^()%;]/gi) || [];
  if (!s || T.join('') !== s || s.length > 400) throw new Error('Use numbers with + - * / ^ ( ) % and min(a;b) max(a;b) round(x) abs(x) sqrt(x).');
  let i = 0; const lits = [];
  const F = { min: (a) => Math.min(...a), max: (a) => Math.max(...a), round: (a) => Math.round(a[0]), abs: (a) => Math.abs(a[0]), sqrt: (a) => Math.sqrt(a[0]) };
  const need = (t) => { if (T[i++] !== t) throw new Error('A bracket is missing.'); };
  const sum = () => { let v = mul(); while (T[i] === '+' || T[i] === '-') v = T[i++] === '+' ? v + mul() : v - mul(); return v; };
  const mul = () => { let v = neg(); while (T[i] === '*' || T[i] === '/') v = T[i++] === '*' ? v * neg() : v / neg(); return v; };
  const neg = () => (T[i] === '-' ? (i++, -neg()) : T[i] === '+' ? (i++, neg()) : pow());
  const pow = () => { const b = post(); if (T[i] === '^' || T[i] === '**') { i++; return b ** neg(); } return b; };
  const post = () => { let v = one(); while (T[i] === '%') { i++; v /= 100; } return v; };
  const one = () => {
    const t = T[i++]; if (t === '(') { const v = sum(); need(')'); return v; }
    if (t && F[low(t)]) { need('('); const a = [sum()]; while (T[i] === ';') { i++; a.push(sum()); } need(')'); return F[low(t)](a); }
    if (t == null || !/^[\d.]/.test(t)) throw new Error('That is not arithmetic.');
    lits.push(+t); return +t;
  };
  const v = sum(); if (i !== T.length || !Number.isFinite(v)) throw new Error('That does not work out to a number.');
  return { value: +v.toPrecision(12), literals: lits };
}

/* ------------------------------------------------------------------ the desk */
export const KINDS = ['bars', 'compare', 'split', 'line', 'path', 'gauge', 'steps'];
export function createDesk(opts) {
  const o = opts || {}, index = isObj(o.index) ? o.index : {}, pages = arr(index.dashboards), files = isObj(index.files) ? index.files : {};
  const get = o.get || (async () => null), now = o.now || (() => Date.now()), know = o.know || (() => []), find = o.find || (async () => []);
  const url = (d) => (d && d.url && /^https:\/\//.test(d.url) ? d.url : '');
  const fileAge = (f) => { const m = files[f] || {}, t = m.t; return { as_of: t ? etWhen(t) : m.asof || `copied ${etWhen(index.t)} (the file gives no date)`, age: t ? ageWords(now() / 1000 - t) : 'age unknown' }; };
  function page(name) {
    const n = flat(name); if (!n) return null;
    const score = (d) => { const t = flat(d.t), id = flat(d.id); return n === id ? 100 : n === t ? 90 : t.startsWith(n) || n.startsWith(t) ? 60 : t.includes(n) || id.includes(n) || n.includes(t) ? 50
      : words(n).filter((w) => (t + ' ' + id + ' ' + flat(d.d)).includes(w)).length * 8; };
    const best = pages.map((d) => [score(d), d]).sort((a, b) => b[0] - a[0])[0]; return best && best[0] >= 8 ? best[1] : null;
  }
  const must = (name) => { const d = page(name); if (!d) throw new Error(`No dashboard called "${cut(name, 40)}". Use one of: ${pages.map((x) => x.id).join(', ')}`); return d; };
  /* "board/board.json:accounts.atlas" or just "accounts.atlas" (looked for in each of the page's files) */
  async function place(d, part) {
    const p = String(part || '').trim(), m = /^([\w./-]+\.json)(?::|$)(.*)$/.exec(p);
    if (m && !(m[1] in files)) throw new Error(`That page has no file ${m[1]}. It has: ${arr(d.files).join(', ')}`);
    for (const f of m ? [m[1]] : arr(d.files)) { const j = await get(f); if (j == null) continue; const v = at(j, m ? m[2] : p); if (v !== undefined) return { f, v }; }
    return null;
  }
  async function number(ref, known) {
    if (typeof ref === 'number') { if (known && known(ref)) return { v: ref, f: '' }; throw new Error(`${ref} is not in any result: give {dashboard, part} instead of a typed number.`); }
    const d = must(ref && ref.dashboard), r = await place(d, ref.part);
    const v = r && (typeof r.v === 'string' && /^[-+$\d.,% ]+$/.test(r.v) ? parseFloat(r.v.replace(/[$,% ]/g, '')) : r.v);
    if (typeof v !== 'number' || !Number.isFinite(v)) throw new Error(`"${ref.part}" on ${d.t} is not a number. Read the dashboard to find the right place.`);
    return { v, f: r.f, d };
  }
  const list = (room) => pages.filter((d) => !room || low(d.room) === low(room)).map((d) => `${d.id}: ${d.t} (${d.d})${d.note ? ' [' + d.note + ']' : ''}`);

  async function read(i) {
    const d = must(i.dashboard), part = String(i.part || '').trim();
    const out = { page: d.t, shows: d.d, room: d.room, copied: `A copy taken ${etWhen(index.t)}, not live.` };
    if (d.note) out.note = d.note;
    if (part) {
      const r = await place(d, part); if (!r) throw new Error(`Nothing at "${cut(part, 80)}" on ${d.t}. Its files: ${arr(d.files).join(', ')}. Read it without part to see the names.`);
      const s = outline(r.v, 9000); return { ...out, file: r.f, ...fileAge(r.f), part, data: s.data, ...(s.cut ? { more: 'Shortened: ask for a smaller part, e.g. rows[-20:]' } : {}) };
    }
    if (d.live && o.live) { const l = await o.live(); if (l) out.records = cut(l, 3200); }
    const F = arr(d.files); let left = 9000; out.files = {};
    for (let k = 0; k < F.length; k++) {
      const j = await get(F[k]); if (j == null) continue;
      const s = outline(j, Math.max(500, Math.floor(left / Math.min(3, F.length - k)))); left -= JSON.stringify(s.data).length;
      out.files[F[k]] = { ...fileAge(F[k]), data: s.data, ...(s.cut ? { more: `Shortened: read_dashboard with part "${F[k]}:<name>"` } : {}) };
      if (left < 500) { if (k + 1 < F.length) out.also = F.slice(k + 1); break; }
    }
    if (!Object.keys(out.files).length && !out.records) out.data = 'This page keeps no published numbers.' + (d.note ? ' ' + d.note : '');
    return out;
  }
  const src = (d, f) => ({ page: d.t, file: f || arr(d.files)[0] || '', url: url(d), ...(f || arr(d.files)[0] ? fileAge(f || arr(d.files)[0]) : { as_of: etWhen(index.t), age: ageWords(now() / 1000 - index.t) }) });

  /* every tool: run(input, ctx) -> { result, sources?, visual?, step } ; ctx.known(n) = is this number already in a result */
  const REF = { type: 'object', properties: { label: { type: 'string' }, dashboard: { type: 'string' }, part: { type: 'string', description: 'place of ONE number, e.g. "board/board.json:accounts.atlas.room"' } }, required: ['dashboard', 'part'] };
  const defs = {
    list_dashboards: { description: 'Every Olympus dashboard with its id and what it shows. Optional room: trading, data, jarvis, planner, money, agency, personal.',
      schema: { type: 'object', properties: { room: { type: 'string' } } }, async run(i) { return { result: { copied: etWhen(index.t), dashboards: list(i.room) }, step: 'Looked at the list of dashboards' }; } },
    read_dashboard: { description: 'Read one dashboard: its exact numbers with source file and age. Without part: an overview of its files. With part: one place in full, e.g. "board/board.json:accounts.atlas" or "rows[-20:]".',
      schema: { type: 'object', properties: { dashboard: { type: 'string', description: 'id or name' }, part: { type: 'string' } }, required: ['dashboard'] },
      async run(i) { const r = await read(i), d = page(i.dashboard); return { result: r, step: `Read ${d.t}${i.part ? ' (' + cut(i.part, 50) + ')' : ''}`, sources: (r.file ? [r.file] : Object.keys(r.files || {}).slice(0, 3)).map((f) => src(d, f)).concat(!r.file && !Object.keys(r.files || {}).length ? [src(d)] : []) }; } },
    search: { description: 'Search every dashboard AND the Olympus docs (rules, strategy, tested-and-rejected ideas, payouts, plans, the agency). Returns where each hit is; then use read_dashboard or read_doc.',
      schema: { type: 'object', properties: { query: { type: 'string', description: 'keywords, e.g. "first payout 25K"' } }, required: ['query'] },
      async run(i) {
        const F = arr(await find()), A = rank(i.query, F, 6), B = rank(i.query, arr(know()), 5);
        const home = (f) => pages.find((d) => arr(d.files).includes(f));
        return { result: A.length || B.length ? { dashboards: A.map((r) => ({ dashboard: (home(r.d) || {}).id || r.d, part: `${r.d}:${r.h}`, ...fileAge(r.d), text: r.x })), docs: B.map((r) => ({ doc: r.d, heading: r.h, text: r.x })) } : 'Nothing matches. Try other words.', step: `Searched for "${cut(i.query, 60)}"`, soft: true };
      } },
    read_doc: { description: 'Read one Olympus doc section in full (up to 7,000 characters). Pass a doc path from search, and part of a heading if you know it.',
      schema: { type: 'object', properties: { doc: { type: 'string' }, heading: { type: 'string' } }, required: ['doc'] },
      async run(i) {
        const d = low(i.doc), h = low(i.heading), hit = arr(know()).filter((s) => low(s.d).includes(d) && (!h || low(s.h).includes(h)));
        if (!d || !hit.length) throw new Error('No such doc or section. Use search first.');
        let t = ''; for (const s of hit) { t += `## ${s.h}\n${s.x}\n\n`; if (t.length > 7000) break; }
        return { result: { doc: hit[0].d, text: cut(t, 7000) }, step: `Read the doc ${hit[0].d}`, sources: [{ page: hit[0].d.replace(/^docs\//, ''), file: hit[0].d, url: '', as_of: etWhen(index.t), age: '' }] };
      } },
    compare: { description: 'Compare 2 to 6 numbers from any dashboards. Returns each value with its age, and the difference and % between the first two.',
      schema: { type: 'object', properties: { items: { type: 'array', items: REF } }, required: ['items'] },
      async run(i, c) {
        const L = arr(i.items).slice(0, 6); if (L.length < 2) throw new Error('Give at least two items.');
        const V = []; for (const x of L) { const n = await number(x, c.known); V.push({ label: cut(x.label || x.part, 60), value: n.v, page: n.d && n.d.t, ...fileAge(n.f), n }); }
        const d = V[0].value - V[1].value, r = { items: V.map(({ n, ...x }) => x), difference: +d.toPrecision(12), ...(V[1].value ? { percent: +(100 * d / Math.abs(V[1].value)).toFixed(2) } : {}) };
        return { result: r, step: `Compared ${V.map((x) => x.label).join(' and ')}`, sources: V.map((x) => src(x.n.d, x.n.f)) };
      } },
    calc: { description: 'Exact arithmetic. Use it for EVERY sum, difference, % or projection you state. e.g. "(1762-250)/7". Functions: min(a;b) max(a;b) round(x) abs(x) sqrt(x). Use only numbers from results or his question.',
      schema: { type: 'object', properties: { expression: { type: 'string' } }, required: ['expression'] },
      async run(i, c) {
        const r = calc(i.expression), bad = r.literals.filter((n) => n > 100 && !c.known(n));   // a made-up number does not become true by being multiplied
        return { result: bad.length ? { value: r.value, warning: `Not usable as a fact: ${bad.join(', ')} is not in any result or in his question.` } : { value: r.value }, step: `Worked out ${cut(i.expression, 60)}`, soft: true, unfit: bad.length > 0 };
      } },
    show_visual: { description: 'Show one small picture above the answer. Its numbers are looked up in the data. bars / compare / split: items. line: dashboard + part of a list of rows, x and y = the column names or positions. path: start, now, goal, floor. gauge: value, min, max. steps: texts.',
      schema: { type: 'object', properties: { kind: { type: 'string', enum: KINDS }, title: { type: 'string' }, unit: { type: 'string', enum: ['$', '%', ''] }, items: { type: 'array', items: REF }, dashboard: { type: 'string' }, part: { type: 'string' }, x: { type: 'string' }, y: { type: 'string' }, start: REF, now: REF, goal: REF, floor: REF, value: REF, min: REF, max: REF, steps: { type: 'array', items: { type: 'string' } } }, required: ['kind', 'title'] },
      async run(i, c) {
        const kind = KINDS.includes(i.kind) ? i.kind : 'bars', S = [], one = async (r) => { const n = await number(r, c.known); if (n.d) S.push(src(n.d, n.f)); return n.v; };
        let data;
        if (kind === 'steps') data = { items: arr(i.steps).slice(0, 8).map((t) => ({ t: cut(t, 140), done: false })) };
        else if (kind === 'line') {
          const d = must(i.dashboard), r = await place(d, i.part), R = r && Array.isArray(r.v) ? r.v : null; if (!R) throw new Error('part must be a list of rows.');
          const j = await get(r.f), cols = isObj(j) && Array.isArray(j.cols) ? j.cols.map(low) : [], pick = (row, k, dflt) => { if (Array.isArray(row)) { const z = cols.indexOf(low(k)); return row[z >= 0 ? z : /^\d+$/.test(k || '') ? +k : dflt]; } return isObj(row) ? row[k] : row; };
          const P = R.map((row, n) => [String(isObj(row) || Array.isArray(row) ? pick(row, i.x, 0) : n + 1), +pick(row, i.y, 1)]).filter((x) => Number.isFinite(x[1])).slice(-90);
          if (P.length < 2) throw new Error('Those columns hold no numbers.'); data = { points: P }; S.push(src(d, r.f));
        } else if (kind === 'path') data = { start: i.start == null ? 0 : await one(i.start), now: await one(i.now), goal: await one(i.goal), ...(i.floor != null ? { floor: await one(i.floor) } : {}) };
        else if (kind === 'gauge') data = { value: await one(i.value), min: i.min == null ? 0 : await one(i.min), max: await one(i.max) };
        else {
          const V = []; for (const x of arr(i.items).slice(0, 8)) V.push([cut(x.label || x.part, 40), await one(x)]);
          if (V.length < 2) throw new Error('Give at least two items.');
          data = kind === 'split' ? { parts: V } : kind === 'compare' ? { items: V.map(([name, value]) => ({ name, value, max: Math.max(...V.map((z) => Math.abs(z[1]))) })) } : { items: V };
        }
        const from = S[0] ? `${S[0].page}, ${S[0].as_of}` : '';
        return { result: { shown: true, kind, data }, visual: { kind, title: cut(i.title, 90), unit: ['$', '%'].includes(i.unit) ? i.unit : '', data, from }, step: 'Drew a picture of it', sources: S };
      } },
  };
  return { defs, page, list, src, at: place, pages, index };
}
