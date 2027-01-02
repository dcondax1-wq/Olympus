// SAGE: what he knows and thinks without any AI key (KNOW, 2027-01-02). One ear in front of ./sums.js, ./weigh.js and ../world/{argue,advice,easy}.js, and the thread between two sentences.
//   sage.hear(text, { smart }) -> reply | null     at once, no network. smart = an AI answers: then only exact sums are taken here
//   sage.note(text, reply)      every finished answer, whoever gave it ("simpler" works on that one too)      sage.last() -> { kind: 'sum'|'weigh'|'topic'|'argue'|'advice', topic, options, value, at } | null      sage.fresh() forgets
// The same as window.JSAGE. Strict: an order (open, play, call, remind), his desk, what the gate refuses and what he only tells are not for these ears. Tests: tests/night0102/know_*.mjs
import { createSums } from './sums.js'; import { createWeigh, facts } from './weigh.js';
import * as EASY from '../world/easy.js'; import * as ARGUE from '../world/argue.js'; import * as ADVICE from '../world/advice.js'; import * as SIZE from '../world/compare.js';

const LIVES = 10 * 60000, W = typeof window === 'undefined' ? null : window, bare = ADVICE.clean;
const ORDER = /^(?:(?:hey|ok|okay|jarvis|please|can you|could you) )*(?:open|play|call|text|message|email|remind|set (?:a|an|the|my)|start (?:the|my|a) (?:timer|music)|stop|pause|cancel|add|note|write|draft|send|schedule|order|log|delete|remove|show me my|go to|turn (?:on|off|up|down)|translate|remember|search|google|look up|design|build|create|make (?:me|a|an|it))\b/;
const DESK = /\b(?:nq|mnq|es1|futures|contracts?|ticks?|trad(?:e|es|ed|ing|er)|payouts?|evals?|mffu|drawdown|stop loss|atlas|zlarior|kalshi|bots?|leverage|options?|vix|prop firm|crypto|gambl\w*|casino|lottery|sports bet\w*)\b/;
const SIMPLER = /^(?:(?:no|ok|okay|hm+|sorry|wait|so|and|but|jarvis|please|can you|could you|now) )*(?:(?:explain|say|put|make|break|give|tell)(?: me)?(?: (?:it|that|this))?(?: to me| down| again| for me)* )?(?:(?:a (?:bit|little)|even|much|way|more) )?(?:simpler|easier|simple|more simply|in (?:simple|plain|easy|normal) (?:words|terms|english)|in english|like (?:im|i am|to) (?:a )?(?:\d+|five|ten|kid|child|dummy|stupid|baby)(?: years? old)?|dumb (?:it|that) down|eli5)(?: please| for me| to me)*$|^(?:(?:sorry|wait|hm+|but|ok) )*(?:i (?:still )?(?:dont|didnt|do not) (?:get|understand)(?: (?:it|that|any of (?:it|that)|a word))?|what does (?:that|it) (?:even )?mean|huh|(?:you )?lost me|im lost|im confused|too complicated)$/;
const EXAMPLE = /^(?:(?:ok|so|and|please|can you|could you) )*(?:(?:give|show|tell)(?: me)? )?(?:an? |another |some |with |for |use )*(?:real |simple |concrete )?(?:examples?|for instance|for example|numbers)(?: please| of (?:that|it))?$/, MORE = /^(?:(?:ok|so|and|please|can you) )*(?:tell me more|more|go on|go deeper|more (?:details?|about (?:it|that))|what else(?: should i know)?|keep going|anything else)$/, CARE = /^(?:(?:ok|so|and) )*(?:(?:but )?why (?:should i|do i|does (?:it|that)) (?:care|matter)|so what|what does (?:it|that) mean for me|why is (?:that|it) important|who cares)$/;
const ELSE = /^(?:(?:ok|no|nah|hm+|well|but|and|sorry|honestly|nope) )*(?:(?:give|tell|show) me (?:something|anything|another|one) ?(?:else|idea|way|option|more)?|something else|anything else|another (?:one|idea|way|option)|what else(?: can i do| could i do)?|other (?:ideas|options|ways)|(?:i )?(?:really )?(?:dont|do not) (?:feel like|want to|like)(?: (?:doing )?(?:that|it|this|any of (?:that|those|it)))?|(?:i )?cant do (?:that|it)|not (?:that|my thing|for me)|thats not (?:for me|my thing|going to work)|(?:is there|got) (?:another|any other) (?:way|idea|option)s?|too hard|boring|next idea)$/;
const other = (t) => ELSE.test(t) || /\b(?:something|anything|another) ?(?:else|idea|way|one)?\b/.test(t) && /\b(?:dont|do not|cant|not) (?:\w+ )?(?:feel like|want to|like|do)\b/.test(t) && t.split(' ').length < 16;
const WHY = /^(?:(?:ok|but|and|so|hm+) )*(?:why(?: (?:that|so|is that|that one|though))?|how come|whats the (?:reason|logic)|says who|are you sure)$/, FIRST = /^(?:(?:ok|and|so|now|alright|cool|great|good|then) )*(?:where do i (?:start|begin)|(?:(?:so )?what(?:s| is) )?(?:the )?(?:first|next)(?: step| thing| one)?|what (?:do i do|should i do|now)(?: (?:first|next|now|then))?|and (?:then|now)|then what|next(?: step)?|now what|how do i start|(?:i )?(?:did|done)(?: (?:that|it))?(?: (?:whats next|what now|next|now what))?|give me (?:the )?steps|walk me through (?:it|that)|how(?: do i do (?:that|it))?)$/;
const STEP = /\bstep (\d|one|two|three|four|five)\b|\bthe (first|second|third|fourth|fifth|last) (?:one|step|point)\b/, ORD = { one: 1, two: 2, three: 3, four: 4, five: 5, first: 1, second: 2, third: 3, fourth: 4, fifth: 5, last: 99 };
const DIFFER = /^(?:(?:no|nah|hm+|well|honestly|but|sorry) )*(?:i (?:really )?(?:disagree|dont agree|dont think so|see it differently)|youre wrong|thats (?:wrong|not true)|i(?:d| would)? (?:still )?(?:think|say|believe|prefer|rather))\b/, THEIRS = /\b(?:i (?:still |really )?(?:think|say|believe|feel)|id say|id rather|i would rather|i prefer|because)\s+(?:that )?(.{3,80})$/;
const POINT = /^(?:(?:ok|and|so|give|tell|me|whats|what is|now|one|another|an|a|the|your|any|got|best|strongest|better|other|more|next|second|please) )*(?:arguments?|points?|proofs?|evidence|comebacks?|one)$|^(?:anything|something) (?:else|better|stronger)$|^another(?: one)?$/;
const TODAY = ['Set ten minutes on the clock and do only that.', 'Do it before you read another message.', 'Small is fine, today is what counts.'];

export function createSage(o = {}) {
  const now = o.now || (() => Date.now()), S = createSums({ now }), G = createWeigh({ now, about: o.about });
  let L = null, heard = null, said = [];          // L = the open matter of these ears; heard = the last answer, whoever gave it
  const on = () => (L && now() - L.at < LIVES ? L : null), set = (kind, x) => { L = { kind, at: now(), ...x }; };
  const give = (text, intent, x) => ({ text, say: text, links: [], src: 'sage', from: 'This phone', private: false, ...(x || {}), intent });
  const cap = (s) => s && s[0].toUpperCase() + s.slice(1);

  function topic(row, how) { const t = EASY.answer(row, how); if (!t) return null; const said = (L && L.kind === 'topic' && L.row === row ? L.said : []).concat(how); set('topic', { row, topic: row[0], said }); return give(t, 'topic_' + how, { follow: ['Simpler', 'Give me an example', 'Tell me more'].filter((x) => !(x === 'Simpler' ? said.includes('easy') : x[0] === 'G' ? said.includes('example') : said.includes('more'))) }); }
  function steps(a, n) { const k = Math.min(n, a.steps.length) - 1; set('advice', { ...L, kind: 'advice', row: a, topic: a.id, step: k }); return give(`${a.steps[k]}${k === a.steps.length - 1 ? ' That is the last one.' : ''}`, 'advice_step', { private: PRIV.test(a.id), follow: k < a.steps.length - 1 ? ['Next step'] : [] }); }
  const PRIV = /^(?:fired|credit|wallet|burnout|crash|weight|first1000|argue|dating)$/;

  function followTopic(t) {
    const r = L.row, had = L.said;
    if (SIMPLER.test(t)) return had.includes('easy') ? (had.includes('tiny') ? give('That was the smallest I have. Tell me which word is in the way, and I take that one apart.', 'topic_end') : EASY.answer(r, 'tiny') === EASY.answer(r, 'easy') ? topic(r, 'example') : topic(r, 'tiny')) : topic(r, 'easy');
    if (EXAMPLE.test(t)) return had.includes('example') ? topic(r, 'easy') : topic(r, 'example'); if (CARE.test(t)) return topic(r, 'care');
    if (MORE.test(t) || WHY.test(t)) { const n = ['more', 'example', 'care'].find((x) => !had.includes(x)); return n ? topic(r, n) : give(`That is what I hold on ${r[0]}. Ask me one thing about it and I look it up.`, 'topic_end'); }
    const q = /^(?:(?:but|and|so|ok) )*(?:why|how|whats?|is|are|do|does|can|should|which|when|where)\b/.test(t) && EASY.next(r, t); if (q) { L.at = now(); return give(q, 'topic_next', { follow: ['Simpler'] }); }
    return null;
  }
  function followArgue(t, text) {
    const r = L.row, next = () => { const i = L.n + 1; if (i >= r[3].length) return give('Those were my best ones. If none of them lands, ask: "What would you have to see to change your mind?" If the answer is nothing, talk about something else.', 'argue_end'); set('argue', { ...L, n: i }); return give(r[3][i], 'argue_next'); };
    const other = ARGUE.argue(text); if ((other && other !== r) || (ARGUE.claims(text) && !other)) return null; if (ARGUE.saysNext(text)) { const a = ARGUE.hears(r, text); if (a) { L.at = now(); return give(a, 'argue_back'); } if (/\b(?:still|wont|doesnt) (?:believe|agree|listen|buy|get)|\bdoesnt care\b/.test(t)) return give('Then let it go for today. Nobody changes his mind in front of other people, they do it three days later, alone. Stay friendly, that is what makes it possible.', 'argue_end'); if (/\b(?:says?|said|thinks?|claims?)\b/.test(t)) { const n = next(); return n.intent === 'argue_end' ? n : give('Do not follow every new point, that is how these talks never end. Stay with one: ' + n.text, 'argue_next'); } }
    if (/\b(?:strongest|best|number one)\b/.test(t) && /\b(?:arguments?|points?|proofs?|one)\b/.test(t)) return give(`This one: ${r[3][0]}`, 'argue_best');
    if (POINT.test(t) || ELSE.test(t) || MORE.test(t) || /^(?:what|and what) (?:else )?(?:do|should|can) i (?:say|tell him|tell her|tell them)/.test(t)) return next();
    const a = /^(?:but|and|what about|so)\b/.test(t) && ARGUE.hears(r, text); return a ? give(a, 'argue_back') : null;
  }
  function followAdvice(t) {
    const a = L.row, m = STEP.exec(t), p = { private: PRIV.test(a.id) };
    if (m && t.split(' ').length < 12) { const n = ORD[m[1] || m[2]] || +m[1]; if (!n) return null; if (n !== 99 && n > a.steps.length) return give(`There are ${a.steps.length} steps. The last one: ${a.steps[a.steps.length - 1]}`, 'advice_step', p); const s = a.steps[Math.min(n, a.steps.length) - 1]; if (/\b(?:simpler|easier|explain|how|what|mean|smaller)\b/.test(t)) { set('advice', { ...L, step: n - 1 }); return give(small(s), 'advice_small', p); } return steps(a, n); }
    if (SIMPLER.test(t)) return L.step != null && L.step >= 0 ? give(small(a.steps[L.step]), 'advice_small', p) : give(`In one line: ${a.steps[0]}`, 'advice_small', p);
    if (other(t)) { const i = L.alt == null ? 0 : L.alt + 1, x = a.else[i]; if (!x) { set('advice', { ...L, alt: i }); return give(a.else.length ? `Those are the ways I believe in. Tell me what is in the way, time, money or nerve, and I cut the first one down to fit.` : `For this one I know no better way. Start here: ${a.steps[0]}`, 'advice_end', p); } set('advice', { ...L, alt: i }); return give(x, 'advice_else', { ...p, follow: a.else[i + 1] ? ['Something else'] : [] }); }
    if (WHY.test(t)) return give(a.why, 'advice_why', p); if (FIRST.test(t)) return L.step >= a.steps.length - 1 ? give('That was all of it. Now it only needs a day, pick one and I will remind you.', 'advice_end', p) : steps(a, (L.step == null ? -1 : L.step) + 2); if (MORE.test(t)) return give(a.steps.map((x, i) => `${i + 1}. ${x}`).join('\n'), 'advice_steps', { ...p, say: a.steps.slice(0, 2).join(' ') });
    if (/\b(?:dont|do not|no|have no|zero|without) (?:have )?(?:any |the |much |enough )?(?:time|money|cash|car|tools?|experience|nerve|friends|confidence)\b/.test(t) && t.split(' ').length < 12) return give(/\btime\b/.test(t) ? `Then thirty minutes, twice a week, and only the first step: ${a.steps[0]}` : /\bmoney|cash|tools?\b/.test(t) ? /^(?:money_month|start_with|first1000|rich)$/.test(a.id) ? 'Then the first money comes from what you already own. Sell three things this evening, and use that for the one tool the job needs. Or take a job where their gear is enough: mowing, cleaning, moving help.' : `Then take the version that costs nothing: borrow or rent what it needs, get paid first, buy later. First step: ${a.steps[0]}` : /\bcar\b/.test(t) ? `Stay within walking distance, or split it with somebody who drives. First step: ${a.steps[0]}` : `Nobody starts with that, it comes from the third time. First step: ${a.steps[0]}`, 'advice_fit', p);
    return null;
  }
  const small = (s) => { const x = (/"([^"]+)"/.exec(s) || [])[1], one = s.split(/(?:\. |: |, and |; )/)[0].replace(/[.]$/, ''); return `${one}. ${x ? `You can say it just like this: "${x}"` : TODAY[s.length % TODAY.length]}`; };
  /** the other one in the story is a he, a she, or nobody knows */
  const who = (raw) => (/\b(?:she|her|mom|mother|aunt|sister|girlfriend|wife|grandma|girl)\b/i.test(raw) ? 'she' : /\b(?:he|him|his|dad|father|uncle|brother|boyfriend|husband|grandpa|guy)\b/i.test(raw) ? 'he' : ''), THEY = { he: 'they', him: 'them', his: 'their', himself: 'themselves' }, SHE = { he: 'she', him: 'her', his: 'her', himself: 'herself' };
  const named = (s, w) => (w === 'he' ? s : (w ? s : s.replace(/\b([Hh])e (is|carries|sleeps|has|says)\b/g, (m, h, v) => `${h === 'H' ? 'T' : 't'}hey ${{ is: 'are', carries: 'carry', sleeps: 'sleep', has: 'have', says: 'say' }[v]}`)).replace(/\b(he|him|his|himself)\b/gi, (m) => { const x = (w ? SHE : THEY)[m.toLowerCase()]; return m[0] === m[0].toUpperCase() ? cap(x) : x; }));
  /** he sees it another way: take his side seriously, say what would prove it */
  function differ(t) {
    const m = THEIRS.exec(t), his = m && m[1].replace(/\s+(?:is|are|would be|sounds?|seems?) (?:(?:much|way|a lot|far) )?(?:better|best|smarter|easier|the best|good|the way to go)\b.*$/, '').replace(/^(?:that|the|a|an) (?=\w+ing\b)/, '').trim(), k = L && L.kind;
    if (k === 'advice' && his && his.split(' ').length < 9) return /^(?:money_month|start_with|customers|rich|nowork)$/.test(L.row.id) ? give(`Then ${his} it is. The idea you like beats the idea I like, because you will still do it in week three. One test before you spend money: three people who pay for it by Sunday. ${/\bcars?\b|detail/.test(his) ? 'For cars: $40 for a wash, $120 for inside and out, and ask for the next booking while the car still shines.' : 'If nobody does, change the offer, not the price.'}`, 'differ') : give(`Fair, you know yourself better than I do. Do it your way for two weeks and look at the result. If it works you were right, and if it does not, we try mine.`, 'differ');
    if (k === 'weigh') return give(`Good, then you already have your answer, and that counts for more than my sum. ${his && his.split(' ').length < 9 ? `If it is ${his}, ` : ''}${his ? 'write' : 'Write'} down the one thing that would make you regret it, and check that one before you sign or pay.`, 'differ', { private: true });
    if (k === 'argue' || k === 'topic') return give('Tell me what you saw that says otherwise, one thing, and I answer that one. If I am wrong I would rather know.', 'differ');
    return null;
  }

  const PASS = /^(?:(?:ok|okay|cool|nice|great|good|wow|haha|lol|alright|got it|yes|yeah|no) ?)*(?:thanks?(?: you)?(?: \w+){0,3}|got it|makes sense|i see|good point)?$/;
  /** a whole new sentence that is not for these ears closes the open matter, so a later "simpler" means the later answer */
  function hear(text, op = {}) { const r = read(text, op || {}); said = [{ q: String(text || '').slice(0, 300), at: now() }, ...said].slice(0, 4); if (!r) { const t = bare(text); if (t.split(' ').length > 2 && !PASS.test(t)) { L = null; G.drop(); heard = { q: String(text), text: '', private: false, at: now() }; } } return r; }
  function read(text, op) {
    const raw = String(text == null ? '' : text).trim(); if (!raw || raw.length > 400 || /\n/.test(raw) || (op.images && op.images.length) || op.exact) return null;
    try { const J = W && W.JARVIS_SMART; if (J && J.refuses && J.refuses(raw)) return null; } catch (_) { return null; }
    const t = bare(raw); if (!t) return null;
    const s = S.hear(raw); if (s) { S.note(raw, s); set('sum', { topic: 'sum', value: s.value }); return give(s.text, s.intent, { ...s, src: 'rules', from: 'Worked out here', links: [] }); }
    if (op.smart || ORDER.test(t) || DESK.test(t)) return null;
    const k = on() && L.kind;
    if (k === 'weigh') { if (other(t) && !/^(?:(?:so|ok|and|no) )*(?:what else|anything else)$/.test(t)) { const r = G.follow('what about the other side'); if (r) return give(`Fine, then the other road. ${r.text}`, r.intent, { private: r.private }); const n = G.follow('what now'); return give(`Then do not force it. ${n ? `Try it at a size that costs nothing: ${n.text[0].toLowerCase() + n.text.slice(1)}` : 'Pick the smaller version of it, one you can undo by Sunday.'} If that bores you too, you have your answer.`, 'weigh_else', { private: !!(n && n.private) }); } const r = G.follow(raw); if (r) { L.at = now(); return give(r.text, r.intent, r); }
      if (L.q && !/\?/.test(raw) && Object.keys(facts(raw)).length) { G.tell(raw); const q = L.q, w = G.hear(q); if (w) { set('weigh', { topic: w.intent, q }); return give(w.text, w.intent, w); } } }          // the figures he gives afterwards: the same question again, with them
    if (k === 'topic') { const r = followTopic(t); if (r) return r; } if (k === 'argue') { const w = who(raw); if (w) L.who = w; const r = followArgue(t, raw); if (r) { const x = named(r.text, L && L.who); return { ...r, text: x, say: x }; } } if (k === 'advice') { const r = followAdvice(t); if (r) return r; }
    if (k && DIFFER.test(t)) { const r = differ(t); if (r) return r; }
    if (!k && heard && now() - heard.at < LIVES && (SIMPLER.test(t) || EXAMPLE.test(t) || CARE.test(t))) {          // the last answer came from somebody else: a page of mine about the same thing, or the same answer in plainer words
      const r = EASY.topic(heard.q, true); if (r) return topic(r, SIMPLER.test(t) ? 'easy' : EXAMPLE.test(t) ? 'example' : 'care'); const p = SIMPLER.test(t) && EASY.plainer(heard.text); if (p) { heard = { ...heard, text: p }; return give(p, 'plainer', { private: heard.private }); }
    }
    const z = SIZE.sizes(raw, k === 'size' ? L.z : null) || (k === 'size' ? SIZE.about(raw, L.z) : null); if (z) { set('size', { topic: z.a.name, z }); return give(z.text, 'size', z.visual ? { visual: z.visual } : {}); }
    const a = ARGUE.argue(raw); if (a) { set('argue', { row: a, topic: a[0], n: 0, who: who(raw) }); return ARGUE.friend(raw) ? give(named(`${a[2]} ${a[3][0]}`, L.who), 'argue', { follow: ['Another argument'] }) : give(`${ARGUE.verdict(a)} ${a[3][0]}`, 'argue', { follow: ['Another argument'] }); }
    const tr = ADVICE.trouble(raw, said.filter((x) => now() - x.at < LIVES).map((x) => x.q)); if (tr) { set('advice', { row: tr, topic: tr.id }); return give(tr.text, 'advice', { private: true, follow: ['What is the first step', 'Something else'] }); }
    const w = G.hear(raw); if (w) { set('weigh', { topic: w.intent, q: raw }); return give(w.text, w.intent, w); }
    const d = ADVICE.advise(raw); if (d) { set('advice', { row: d, topic: d.id }); return give(d.text, 'advice', { private: PRIV.test(d.id), follow: ['What is the first step', 'Something else'] }); }
    if (EASY.plainly(raw)) { const e = EASY.topic(raw); if (e) { L = null; return topic(e, /\b(?:like im|like i am|simple|simply|kid|dumm)/.test(t) ? 'easy' : /\b(?:3|three|some) things\b/.test(t) ? 'more' : /\bexample\b/.test(t) ? 'example' : 'short'); } }
    if (ARGUE.claims(raw)) return give('I hold no proof on that one, so I will not make one up. Ask two questions instead: "How do you know?" and "What would you have to see to change your mind?" The first shows whether there is anything behind it, the second whether it is worth your evening.', 'argue_open');
    return null;
  }
  function note(text, reply) {
    if (!reply || !reply.text || reply.src === 'sage' || /^sum_/.test(reply.intent || '')) return; try { S.note(text, reply); } catch (_) { /* nothing to build on */ } try { G.tell(text); } catch (_) { /* nothing told */ }
    const t = bare(text); if (L && t.split(' ').length > 2) { L = null; G.drop && G.drop(); } heard = { q: String(text || ''), text: String(reply.text).slice(0, 1500), private: !!reply.private, at: now() };
  }
  const last = () => { const x = on(); if (!x) return null; if (x.kind === 'weigh') { const w = G.last(); return { kind: 'weigh', topic: (w && w.id) || x.topic, options: (w && w.options) || [], pick: (w && w.pick) || '', at: x.at }; } return { kind: x.kind, topic: x.topic || '', options: x.z && x.z.b ? [x.z.a.name, x.z.b.name] : [], value: x.value, at: x.at }; };
  return { hear, note, last, fresh() { L = null; heard = null; said = []; S.fresh(); G.fresh(); } };
}
const told = () => { try { const M = W && W.JKNOWS, a = M && M.about && M.about(); return Array.isArray(a) ? a : []; } catch (_) { return []; } };
export const sage = createSage({ about: told });
if (W) W.JSAGE = sage;
