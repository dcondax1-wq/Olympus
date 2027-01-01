// THE MEMORY AS TOOLS FOR HIS BRAINS (MEMORY, 2027-01-01): an AI that answers him can keep, look up, correct and forget with them. registered in the one list, window.JHANDS (../hands.js), by ../extra/memory.js.
//   memoryTools(K) -> [tool]        K = createKnows() of ../knows.js, the one door to everything he told
// Two lines hold here, whoever calls. 1. Only HIS words are kept: what a model writes is kept only when those words stand in his own sentence (env.said); else his sentence itself is read, and when that
// tells nothing, nothing is kept. 2. What is found is shown to him and marked private: no outside AI gets it back (what one may read for a question comes from ./about.js and his own setting).
const clean = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f<>`]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 300), bare = (s) => clean(s, 600).toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/[^a-z0-9\u00c0-\u024f' ]+/g, ' ').replace(/\s+/g, ' ').trim();
/** do these words stand in what he said */
export const his = (words, said) => { const w = bare(words), s = bare(said); return w.length > 2 && (` ${s} `).includes(` ${w} `); };
/** a look-up is a question and nothing else: "use my people too", "forget Nora" or "that is wrong, ..." in a model's question would else be heard as HIS order, with no yes (GUARD, 2027-01-01) */
const ASKS = /^(?:what|whats|what's|who|whos|who's|whose|when|when's|where|where's|which|why|how|did|does|is|are|was|were|has|have|do (?:i|you (?:know|remember)|we|they))\b(?!.*\b(?:use|send|forget|delete|erase|remember that|keep what|wrong)\b)/i;
export function memoryTools(K) {
  const out = (r, none) => (r && r.text ? { ok: true, text: r.text, say: r.say || r.text, links: r.links || [], private: true } : { ok: false, text: none, say: none, private: true });
  return [
    { name: 'memory_keep', does: 'Keeps something he just told about himself, a person, a plan, a like or a dislike, so it is known in every later talk. Use it when he says remember, or tells a lasting fact.', args: { what: 'the fact, in his own words, copied from his sentence' },
      hear: /\b(?:remember|keep in mind|note that|don'?t forget|for future reference|from now on)\b/i, check: ['what'], ask: 'never', private: true, step: 'Remembering', will: (a) => `Remember: ${clean(a.what, 160)}`,
      run: async (a, env) => { const said = clean(env && env.said, 400), what = clean(a && a.what, 300); let r = null; if (what && his(what, said)) r = await K.keepLine(what, said); else if (said) r = await K.hear(said); return out(r && /^k_(?:kept|known|ask|secret|full|off)/.test(r.intent || '') ? r : null, 'I keep only what you say yourself. Say it in one sentence: remember that, and the thing.'); } },
    { name: 'memory_find', does: 'Looks up what he told earlier: a person, a promise, a decision, a date, what he likes, what was said before. Use it when he asks about his own life.', args: { question: 'what he wants to know, as he asked it' },
      hear: /\b(?:what (?:did|do) (?:i|you) (?:say|tell|know|remember)|do you (?:know|remember)|who is my|when is my|did i (?:tell|say|promise))\b/i, check: [], ask: 'never', reads: true, private: true, step: 'Looking',
      run: async (a) => { const q0 = clean(a && a.question, 200).split(/[.!?;,\n]/)[0].trim(), q = !q0 || ASKS.test(q0) ? q0 : `what do you know about ${q0}`; let r = q ? await K.hear(q + '?') : null; if (!r && q && q.split(' ').length < 5) r = await K.hear(`what do you know about ${q}?`); return out(r, 'You have not told me that yet.'); } },
    { name: 'memory_correct', does: 'Puts right something he told earlier that is wrong or has changed. The older line stays visible as "before".', args: { right: 'the right fact, in his own words, copied from his sentence' },
      hear: /\b(?:wrong|not right|incorrect|correct(?:ion)?|actually|no longer|not anymore|changed)\b/i, check: ['right'], ask: 'never', private: true, step: 'Correcting', will: (a) => `Change it to: ${clean(a.right, 160)}`,
      run: async (a, env) => { const said = clean(env && env.said, 400), right = clean(a && a.right, 300); let r = said ? await K.hear(said) : null; if (!(r && /^k_(?:kept|which)/.test(r.intent || '')) && right && his(right, said)) r = await K.hear(right); return out(r && /^k_(?:kept|ask|which)/.test(r.intent || '') ? r : null, 'Say the right one in full and I change it.'); } },
    { name: 'memory_forget', does: 'Forgets what he told about one person or one thing. He sees what goes, and undo brings it back.', args: { about: 'the person or the thing, as he said it' },
      hear: /\b(?:forget|delete|erase|remove)\b.{0,40}\b(?:about|memory|remember|know|told|said)\b/i, check: ['about'], ask: 'first', private: true, step: 'Forgetting', will: (a) => `Forget everything about ${clean(a.about, 80)}`,
      run: async (a) => { const w = clean(a && a.about, 80); return out(w ? await K.hear(`forget everything about ${w}`) : null, `I have nothing about ${w || 'that'}.`); } },
  ];
}
export default memoryTools;
