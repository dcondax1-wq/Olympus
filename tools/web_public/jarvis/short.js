// FEW WORDS (owner 12-31: "to much words on screen for it"): the one line of an answer that stands on the screen. He says the rest; a tap on it shows everything.
// Pure text in, one line out. It never makes a line that means something else than the answer: a line that is cut says so with "…", and a sentence
// with a condition in it ("but", "unless", "only if", "not") is never cut: then all of it stands there.      Test: tests/test_short.mjs
const CLOSE = 'a.m|p.m|e.g|i.e|vs|mr|mrs|dr|st|no|inc|u.s'.split('|');
const TURN = /\b(?:but|unless|except|only|not|if|until|without|though|although|however|nor|never|so long as|as long as|provided|instead)\b/i, STILL = /^(?:but|unless|except|only|however|though|never|do not|don't)\b/i;
export const LINE = 64, FULL = 120, MOST = 220;
/** the first whole sentence; "$240.50", "9:30 a.m." and "J.A.R.V.I.S." do not end one */
export function firstSentence(text) {
  const t = String(text || '').trim(), rx = /[.!?]["')\]]*(?=\s+["'(]?[A-Z0-9$+])/g; let m;
  while ((m = rx.exec(t))) { if (/^\d+$/.test(t.slice(0, m.index))) continue; const w = (t.slice(0, m.index).match(/[A-Za-z.]+$/) || [''])[0].toLowerCase(); if (t[m.index] === '.' && (CLOSE.includes(w) || /^(?:[a-z]\.)*[a-z]$/.test(w) && w !== 'i')) continue; return t.slice(0, m.index + m[0].length); }
  return t;
}
/** a first sentence that says nothing yet ("Simple version.", "Tomorrow, Sat Jan 2."): the next one stands with it, or the big line is empty words (01-01: "sometimes it answers with very dull") */
const LEAD = /^(?:simple version|short (?:plan|version|answer)\b[^.]*|three things\b[^.]*|here(?: is|'s|s)\b[^.]{0,50}|if you only do this\b[^.]*|i would play it like this|more than i let on|(?:quite )?a lot|plenty|good question|let me see|(?:today|tomorrow|tonight|yesterday|this week|next week|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?:, (?:mon|tue|wed|thu|fri|sat|sun)[a-z]*,? [a-z]{3,9} \d{1,2})?)[.!:]$/i;
/** -> { line, more }: what stands big, and whether there is anything behind it */
export function shortOf(text) {
  const all = String(text || '').replace(/[ \t]+/g, ' ').trim(); if (!all) return { line: '', more: false };
  const row = all.split('\n').map((x) => x.trim()).find(Boolean) || ''; let s = firstSentence(row);
  if (LEAD.test(s)) { const rest = all.slice(all.indexOf(s) + s.length).trim(); if (rest) { const r = shortOf(rest.replace(/^(?:\d+[.)]|[-*•])\s+/, '')); return { line: `${s.replace(/:$/, '.')} ${r.line}`, more: r.more }; } }
  if (s.length < 12 && row.length > s.length) { const two = firstSentence(row.slice(s.length)); if (s.length + two.length < LINE) s = `${s} ${two.trim()}`; }          // "Yes." takes the next one with it when both are short
  const next = row.slice(s.length).trim(); if (STILL.test(next)) s = `${s} ${firstSentence(next)}`;                                    // "You can. But only if ...": the condition stands with it
  if (/^(?:say|try|ask me) "/i.test(s) && s.length <= MOST) return { line: s, more: all.length > s.length + 1 };          // words to say back are never cut in the middle
  if (s.length > LINE) {
    if (TURN.test(s)) return s.length <= MOST ? { line: s, more: all.length > s.length + 1 } : { line: `${s.slice(0, MOST).replace(/\s+\S*$/, '')}…`, more: true };
    let at = -1; for (const m of s.matchAll(/[:;,](?=\s)|\s(?=(?:and|because|which|while)\s)/g)) { if (m.index < 14) continue; if (m.index > LINE) break; at = m.index; if (m[0] === ':' || m[0] === ';') break; }
    if (at > 0) return { line: `${s.slice(0, at).replace(/[\s,;:]+$/, '')}…`, more: true };
    if (s.length > FULL) { const cut = s.slice(0, FULL).replace(/\s+\S*$/, ''); return { line: `${cut}…`, more: true }; }
  }
  return { line: s.replace(/:$/, ''), more: all.length > s.length + 1 };
}
