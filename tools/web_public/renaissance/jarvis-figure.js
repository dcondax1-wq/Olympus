/* WHAT AN ANSWER LOOKS LIKE (owner 2026-12-25, hearts 11 + 12: "Watch JARVIS think", "Answers that take shape"). Pure text in, a plan out:
 *   sourcesOf(from)  the files an answer was read from, as labels: [{ n: name, a: age }] (at most 3), out of the answer's own "From:" line
 *   figureOf(text)   the one thing the answer is about: { kind: 'text' | 'ring' | 'bars', ... } or null (then JARVIS draws nothing: it never
 *                    makes a number up, every character shown is copied out of the answer)
 * jarvis-mind.js draws them. Test: tests/test_jarvis_figure.mjs. */
const num = (s) => +String(s).replace(/[^\d.]/g, '');
const DAY = '(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*', DATE = DAY + ' [A-Z][a-z]{2} \\d{1,2}';
const tidy = (s) => s.replace(/[,.]+(?=$| )/, '');                   // "28,075," -> "28,075"
const cut = (s, n) => (s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s), cap1 = (s) => s.charAt(0).toUpperCase() + s.slice(1);

export function sourcesOf(from) {
  const t = String(from || '').trim(); if (!t) return [];
  let i = t.indexOf(' · '), name = t, age = '';
  if (i > 0) { name = t.slice(0, i); age = t.slice(i + 3); }
  else { const m = new RegExp(',\\s+(' + DAY + '\\b.*)$').exec(t); if (m) { name = t.slice(0, m.index); age = m[1]; } }
  name = name.replace(/\s*\([^)]*\)/g, '').trim(); age = age.replace(/\s*\([^)]*\)/g, '').trim();
  const L = name.split(/\s+(?:and|\+)\s+|,\s+/).map((x) => x.trim()).filter((x) => x.length > 2);
  return (L.length ? L : [name]).slice(0, 3).map((n, k) => ({ n: cut(cap1(n), 26), a: k ? '' : cut(age, 28) }));
}

const NONE = /\b(could not|couldn't|can't|cannot|no answer|still loading|did not load|not in the|no NQ price|check the signal|unclear)\b/i;
/** "Zlarior 25K #2" -> "25K #2", "Rapid EOD 25K" -> "Rapid", "ATLAS funded" -> "ATLAS" */
const short = (n) => n.replace(/^Rapid(?: EOD)?(?: 25K)?/, 'Rapid').replace(/^ATLAS.*$/, 'ATLAS').replace(/^\S+ (?=\d+K)/, '').trim();

export function figureOf(text) {
  const all = String(text || '').trim(); if (!all) return null;
  const L = all.split('\n').map((x) => x.trim()).filter(Boolean), lead = L[0]; if (NONE.test(lead)) return null; let m, n;
  /* the accounts, each with its room: bars */
  const rows = L.slice(1).map((x) => /^([A-Z][^:]{2,28}):.*?(\$[\d,]+(?:\.\d+)?) room\b/.exec(x)).filter(Boolean);
  if (rows.length > 2) return { kind: 'bars', cap: 'Room left', rows: rows.slice(0, 6).map((r) => ({ n: short(r[1]), t: r[2], v: num(r[2]) })) };
  /* a part of a whole: a ring filled that far */
  m = /(\$[\d,]+(?:\.\d+)?) of (?:its |the |your )?(\$[\d,]+(?:\.\d+)?)/.exec(lead);
  if (m && num(m[2]) > 0 && num(m[1]) <= num(m[2])) { const f = num(m[1]) / num(m[2]); return { kind: 'ring', lines: [tidy(m[1])], cap: 'of ' + tidy(m[2]), f, low: /room/.test(lead) && f < .35 }; }
  m = /(\$[\d,]+) from (?:its|the|your)\b/.exec(lead); n = /\bat (\$[\d,]+)/.exec(all);
  if (m && n && num(n[1]) > num(m[1])) return { kind: 'ring', lines: [tidy(m[1])], cap: 'to go', f: 1 - num(m[1]) / num(n[1]) };
  /* chances: the good market and the bad one, both shown */
  const P = [...lead.matchAll(/(\d+(?:\.\d+)?) in 100/g)].map((x) => +x[1]);
  if (P.length) { const a = Math.min(...P.slice(0, 2)), b = Math.max(...P.slice(0, 2)); return { kind: 'ring', lines: [P.length > 1 && a !== b ? `${a}–${b}%` : `${b}%`], cap: 'chance', f: b / 100, g: P.length > 1 && a !== b ? a / 100 : null }; }
  /* a deadline or an opening: the day, then the time */
  const cnt = /^(\d+) ([a-z]+)\b/.exec(lead);
  m = new RegExp('\\bby (' + DATE + ')').exec(lead); if (m) return { kind: 'text', lines: cnt ? [m[1], cnt[0]] : [m[1]] };
  /* else the first number the answer gives */
  const C = [], add = (x, lines, neg) => { if (x) C.push({ i: x.index, lines: lines.map(tidy), neg: !!neg }); };
  m = /[-+−]?\$\d[\d,]*(?:\.\d+)?(?:[kKmMbB]\b)?/.exec(lead); if (m) add(m, [m[0]], /^[-−]/.test(m[0]));
  m = /[-+−]?\d[\d,]*(?:\.\d+)?%/.exec(lead); if (m) add(m, [m[0]], /^[-−]/.test(m[0]));
  m = new RegExp('\\b(' + DATE + '|' + DAY + ')(?: at)? (\\d{1,2}:\\d{2}) ?([AP]M)').exec(lead); if (m) add(m, [m[2] + ' ' + m[3], m[1]]);
  const rx = /(^|[\s:(])([-+−]?\d[\d,]*(?:\.\d+)?)( (?:bn|points|pts))?(?=[\s,.;)]|$)/g;
  while ((m = rx.exec(lead))) { const v = m[2], bare = v.replace(/[-+−]/, ''); if (/[A-Z][a-z]{2} $/.test(lead.slice(0, m.index + m[1].length)) || /^20[2-3]\d$/.test(bare) || (!/[.,]/.test(bare) && !/^[-+−]/.test(v) && bare.length < 3)) continue; add({ index: m.index }, [v + (m[3] === ' bn' ? ' bn' : '')], /^[-−]/.test(v)); break; }
  if (C.length) { C.sort((a, b) => a.i - b.i); return { kind: 'text', lines: C[0].lines, low: C[0].neg }; }
  if (cnt) return { kind: 'text', lines: [cnt[0]] };
  m = /^(Yes|Nothing|None)\b|^(No)[.,]/.exec(lead); return m ? { kind: 'text', lines: [m[1] || m[2]] } : null;
}
