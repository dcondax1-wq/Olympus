/* JARVIS in the Claude app: his own list by his own words (2027-01-02). Free: no model. He says add, tick off, take off, show, undo; nothing else ever changes a line of it,
 * and a line that is not found for certain is not touched. `it` = the plan of his week or the points of the last answer.
 * createTodo({ items() -> [...], add(text, {due, time}) -> t, save(), site() -> [{ what, due }], last(), week(), now(), tz }) -> { do(x) -> { text, say?, follow? }, undo() }
 * Test: tests/test_night0102_appmind_jobs.mjs */
import { nice, h12, local } from './when.js';
const arr = (x) => (Array.isArray(x) ? x : []), SMALL = new Set('the a an of to in on my and for with it that this from off one thing task item'.split(' ')), bag = (s) => (String(s).toLowerCase().match(/[a-z0-9]+/g) || []).filter((w) => !SMALL.has(w));
/** the points of an answer: its numbered or dashed lines, without marks */
export const points = (text) => String(text || '').replace(/```[\s\S]*?(?:```|$)/g, '').split('\n').map((l) => /^\s*(?:[-*•]|\d{1,2}[.)])\s+(.+)$/.exec(l)).filter(Boolean).map((m) => m[1].replace(/\*\*|__|`/g, '').replace(/\s*\[\d+\]/g, '').trim()).map((s) => (s.length > 120 ? (/^(.{12,110}?)[.:;]\s/.exec(s) || [0, s.slice(0, 117).replace(/\s+\S*$/, '') + '…'])[1] : s.replace(/[.;]$/, ''))).filter((s) => s.length > 2).slice(0, 12);

export function createTodo(o) {
  let back = null; const when = (t) => (t.due ? ` (${nice(t.due)}${t.time ? ', ' + h12(t.time) : ''})` : t.time ? ` (${h12(t.time)})` : ''), open = () => o.items().filter((t) => !t.done);
  const match = (L, words, get) => { const W = bag(words); if (!W.length) return []; const S = L.map((t) => { const B = bag(get(t)); return { t, n: W.filter((w) => B.includes(w) || (w.length > 3 && B.some((b) => b.startsWith(w) || w.startsWith(b) && b.length > 3))).length / W.length, all: B.length === W.length }; }).filter((x) => x.n >= 0.99 || (W.length > 2 && x.n > 0.74)); const exact = S.filter((x) => x.n >= 0.99 && x.all); return (exact.length ? exact : S).map((x) => x.t); };
  function run(x) {
    if (x.do === 'show') {
      const today = local(o.now(), o.tz).date, L = open().slice().sort((a, b) => ((a.due || '9') + (a.time || '') < (b.due || '9') + (b.time || '') ? -1 : 1)), S = arr(o.site()).filter((t) => t && t.what);
      if (!L.length && !S.length) return { text: 'Your list is empty. Say "add call the printer to my list" and it stands there.' };
      const line = (t) => `- ${t.text}${t.due && t.due < today ? ` (was due ${nice(t.due)})` : when(t)}`; return { text: [L.length ? `${L.length === 1 ? 'One thing' : L.length + ' things'} on your list:\n${L.slice(0, 40).map(line).join('\n')}` : 'Your list here is empty.', S.length ? `From your Olympus site:\n${S.slice(0, 8).map((t) => `- ${String(t.what).slice(0, 120)}${t.due ? ` (${nice(t.due)})` : ''}`).join('\n')}` : ''].filter(Boolean).join('\n\n'), say: L.length ? `${L.length === 1 ? 'One thing' : L.length + ' things'}: ${L.slice(0, 5).map((t) => t.text).join(', ')}${L.length > 5 ? ', and more on the screen' : ''}.` : 'Your list is empty.', follow: L.length ? ['plan my week'] : [] };
    }
    if (x.do === 'add' && x.it) {
      const w = o.week(), last = o.last(), P = w ? w.map((b) => ({ text: b.text, due: b.date, time: b.time })) : points(last && last.a).map((t) => ({ text: t, due: x.date, time: x.time })); if (!P.length && last && last.a) { const s = String(last.a).replace(/\*\*|#+ /g, '').split(/(?<=[.!?])\s|\n/)[0].trim(); if (s) P.push({ text: s.length > 140 ? s.slice(0, 137).replace(/\s+\S*$/, '') + '…' : s, due: x.date, time: x.time }); }
      const have = new Set(open().map((t) => t.text.toLowerCase() + '|' + (t.due || ''))), N = P.filter((p) => !have.has(p.text.toLowerCase() + '|' + (p.due || ''))); if (!P.length) return { text: 'There is nothing in front of us to put on it. Tell me the words: "add call the printer to my list".' }; if (!N.length) return { text: 'That is on your list already.' };
      const T = N.map((p) => o.add(p.text, p)); back = { do: 'add', T }; return { text: `On your list, ${T.length === 1 ? 'one line' : T.length + ' lines'}:\n${T.map((t) => `- ${t.text}${when(t)}`).join('\n')}`, say: T.length === 1 ? `On your list: ${T[0].text}.` : `${T.length} lines are on your list.`, follow: ['undo that'] };
    }
    if (x.do === 'add') {
      if (!x.text) return { text: 'What shall I put on it?' }; const lq = o.last(); if (lq && lq.q && !/\(/.test(x.text) && x.text.length < 40 && /\b(?:it|that|this|them|him|her)\b$|^(?:do|finish|check|cancel|send) (?:it|that|this|them)\b/i.test(x.text)) x = { ...x, text: `${x.text} (${String(lq.q).replace(/[?.!]+$/, '').slice(0, 70)})` };      // "cancel it" means nothing tomorrow
      const same = open().find((t) => t.text.toLowerCase() === x.text.toLowerCase() && (t.due || '') === (x.date || '')); if (same) return { text: `That is on your list already: ${same.text}${when(same)}.` };
      const t = o.add(x.text, { due: x.date, time: x.time }); back = { do: 'add', T: [t] }; const s = `On your list: ${t.text}${when(t)}.`; return { text: x.remind ? `${s} This page cannot ring you${x.time ? ' at that hour' : ''}: for a sound, tell Siri or your phone's reminders the same sentence.` : s, say: x.remind ? `${s} I cannot ring you from here.` : s, follow: [] };
    }
    if (x.do === 'done' || x.do === 'drop') {
      if (/^(?:everything|all|all of (?:it|them)|it all)$/i.test(x.text)) return { text: 'I do that one by one, so that nothing goes by mistake. Name the line.' };
      const last = back && back.do === 'add' && /^(?:it|that|this)$/i.test(x.text) ? back.T.filter((t) => o.items().includes(t)) : null, M = last && last.length ? last : match(open(), x.text, (t) => t.text); if (M.length > 1 && !last) return { text: `Which one?\n${M.slice(0, 6).map((t) => '- ' + t.text).join('\n')}` };
      if (!M.length) { const S = match(arr(o.site()).filter((t) => t && t.what), x.text, (t) => t.what); return { text: S.length ? `"${String(S[0].what).slice(0, 90)}" lives on your Olympus site: tick it there. I only see a copy of it.` : `Nothing like that is on your list.${open().length ? ` On it: ${open().slice(0, 8).map((t) => t.text).join('; ')}.` : ''}` }; }
      back = { do: x.do, T: M, at: M.map((t) => o.items().indexOf(t)) }; for (const t of M) { if (x.do === 'done') { t.done = true; t.at = o.now(); } else o.items().splice(o.items().indexOf(t), 1); } o.save(); const n = open().length; return { text: x.do === 'done' ? `Done: ${M.map((t) => t.text).join(', ')}. ${n ? `${n} to go.` : 'That was the last one.'}` : `Off the list: ${M.map((t) => t.text).join(', ')}.`, follow: ['undo that'] };
    }
    return null;
  }
  return { do: run, get can() { return !!back; },
    undo() { if (!back) return null; const b = back; back = null; if (b.do === 'add') for (const t of b.T) { const i = o.items().indexOf(t); if (i >= 0) o.items().splice(i, 1); } else if (b.do === 'done') for (const t of b.T) t.done = false; else b.T.forEach((t, i) => o.items().splice(Math.max(0, b.at[i]), 0, t)); o.save(); const names = b.T.map((t) => t.text).slice(0, 4).join(', ') + (b.T.length > 4 ? ', …' : ''); return { text: b.do === 'add' ? `Taken back: ${names}.` : `Back on your list: ${names}.` }; } };
}
