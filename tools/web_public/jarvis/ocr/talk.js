// HE SHOWS A PICTURE, JARVIS SAYS WHAT MATTERS (EYES, 2027-01-01). ../extra/eyes.js calls this; ./reader.js reads the words on the phone, ./sense.js says what they are.
//   see(text, images, op) -> reply | null (null = go on to the usual way: the free key with its own question)      show(text) -> "tap the camera", and the question waits for the picture
//   after(text) -> reply | null      "yes", "read it to me", "when is it due", "ask Google": about the picture he showed last, for ten minutes, in memory only
// Hard lines: words in a picture are said, never done. What holds a name, an account or an amount stays here until he says "ask Google". Every write waits for his yes. The picture is dropped after three minutes.
import { make, mask } from './sense.js?v=1';
import { noCall, fullOf, dropFull, noteSeen, createEyesPack, addBill, KEEP_MS } from '../eyes.js';
const usd = (v) => '$' + v.toLocaleString('en-US', v % 1 ? { minimumFractionDigits: 2, maximumFractionDigits: 2 } : { maximumFractionDigits: 0 }), LIFE = 600000;
const YES = /^\W*(?:yes|yep|yeah|yup|sure|ok|okay|do it|go ahead|please do|add it|save it|put it in|write it down|correct|right)(?:[, ]+(?:please|sir|jarvis|do it|add it|save it|go ahead))*\W*$/i, NO = /^\W*(?:no|nope|nah|not now|never ?mind|don't|do not|leave it|skip it|cancel)(?:[, ]+(?:thanks|thank you|sir|jarvis))*\W*$/i;
const GOOGLE = /^\W*(?:(?:yes|ok|okay|please|then|so|and|now|jarvis)[, ]+)*(?:ask|send (?:it|this|that) to|show (?:it|this|that) to|let|use|try) (?:google|gemini|the ai|the smart brain)(?: (?:look|see|read|about|what|if|whether|to|it|this|that)\b.*)?\W*$/i;
const IT = '(?:it|this|that|(?:the|this|that|my) (?:bill|receipt|invoice|card|letter|error|picture|photo|paper|notice|document))';
const P = (s) => new RegExp('^\\W*(?:(?:and|ok|okay|so|jarvis|please|can you|could you)[, ]+)*(?:' + s + ')(?:[, ]+(?:please|sir|jarvis|again|for me|to me))*\\W*$', 'i');
const Q = { read: P(`read ${IT}(?: out(?: loud)?| aloud| back)?|read (?:me )?(?:everything|all of ${IT}|the whole (?:thing|letter|text))|what does ${IT} say(?: exactly)?|what(?:'?s| is) (?:written )?(?:on|in) ${IT}`), due: P(`when(?:'?s| is) ${IT} due|when do i (?:have to|need to) pay(?: ${IT})?|(?:what(?:'?s| is) the )?(?:due date|deadline)|by when`), much: P(`how much(?: is ${IT}| do i owe(?: them)?| was ${IT})?|what(?:'?s| is) the (?:total|amount)|how much do they want`), who: P(`who(?:'?s| is) ${IT} from|who sent ${IT}|who(?:'?s| is) ${IT}`), want: P(`what do they want(?: from me)?|what do i (?:have|need) to do|what does ${IT} (?:mean|want)|what should i do(?: about ${IT})?|explain ${IT}|(?:and )?in plain (?:words|english)`), reach: P(`what(?:'?s| is) (?:the|their|his|her) (?:phone(?: number)?|number|e-?mail|website|address)(?: on ${IT})?`), add: P(`(?:add|save|put|write down|note|keep) ${IT}(?: (?:to|in|on|down|for).*)?|remind me(?: (?:about|of) ${IT})?`), gone: P(`forget ${IT}|throw ${IT} away|delete (?:the|this|that) (?:picture|photo)`) };
const day = (d) => { const x = new Date(d + 'T12:00:00Z'), n = new Date(), t = Math.round((Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8)) - Date.UTC(n.getFullYear(), n.getMonth(), n.getDate())) / 864e5), w = x.toLocaleDateString('en-US', { timeZone: 'UTC', ...(t > -7 && t < 14 ? { weekday: 'long' } : {}), month: 'long', day: 'numeric', ...(Math.abs(t) > 200 ? { year: 'numeric' } : {}) }); return { w, t, s: t === 0 ? 'today' : t === 1 ? 'tomorrow' : t === -1 ? 'yesterday' : w }; };
const SEE = /\bwhat (?:kind|sort|type|brand|plant|animal|bug|car|color|colour|breed|model)\b|\b(?:fair|good) (?:price|deal|quote)\b|\bworth\b|\btoo (?:much|expensive)\b|\b(?:cost|price|how much)\b.{0,24}\b(?:fix|repair|replace)|\bwhat(?:'s| is) (?:wrong|broken)\b|\bidentify\b|\blooks? like\b|\bwhere (?:is|was) this\b|\bchart\b|\bcandles?\b/i, SIGN = /\b(?:truck|van|pickup|trailer|shop ?front|store ?front|sign|business card|card)\b/i, READ = /\b(?:read|say|says|words|text|written|translate|copy)\b/i;

export function createTalk(o) {
  const OS = o.OS, ask = o.ask, readIt = o.read || (async (s, x) => (await import('./reader.js?v=1')).read(s, x)), step = (t) => { try { dispatchEvent(new CustomEvent('jarvis:step', { detail: { text: t } })); } catch (e) { /* no page */ } }, smart = () => { try { return !!((window.JARVIS_SMART.status() || {}).smart || {}).active; } catch (e) { return false; } };
  let last = null, held = null, wish = '', soon = 0;
  const FROM = 'Read on this phone';
  const rep = (text, x = {}) => ({ text, say: text, intent: 'eyes', src: 'eyes', links: [], from: FROM, private: true, steps: [], ...x });
  const offer = (r, sum, yes, label) => { held = { yes, at: Date.now(), sum }; return { ...r, text: `${r.text}\n${sum}`, say: `${r.say} ${sum}`, pending: { summary: sum, label }, intent: 'eyes_ask' }; };
  const run = async (tool, args) => { const r = await OS.run(tool, args).catch(() => null); return r && r.ok !== false && r.say ? rep(r.say, { did: tool, follow: ['Undo that'] }) : rep((r && r.say) || 'I could not write that down just now. Say it again in a moment.'); };
  const more = (L) => (smart() ? [...L, 'Ask Google about it'] : L).slice(0, 3);

  /* -------------------------------------------------------------- one answer for each kind: what matters first, in one short sentence */
  function bill(k) {
    const who = k.who || 'This bill', d = k.due ? day(k.due) : null, left = []; if (k.paid) return rep(`${who}: nothing to pay.`, { follow: more(['Read it to me']) });
    if (k.credit) return rep(`${who} owes you, not the other way round.`, { follow: more(['Read it to me']) });
    const amt = k.amount === null ? '' : usd(k.amount), head = `${who}: ${amt || 'I cannot read the amount'}${d ? `, ${d.t < 0 ? `was due ${d.s}` : `due ${d.s}`}` : k.receipt ? ', due right away' : ''}.`;
    if (k.doubt.includes('two')) left.push(`Two totals stand there: ${k.all.map(usd).join(' and ')}. I took the first.`); if (k.doubt.includes('amount')) left.push('The amount is blurry. Check it.'); if (k.doubt.includes('due')) left.push('I cannot read the due date.'); else if (!d && !k.receipt) left.push('No due date on it.');
    if (d && d.t < 0) left.push(`That is ${-d.t} day${d.t === -1 ? '' : 's'} late.`); if (k.least) left.push(`The least they take is ${usd(k.least)}.`); if (k.fee && d && d.t >= 0) left.push(`Late costs ${usd(k.fee)} more.`);
    const r = rep([head, ...left].join(' '), { follow: more(['Read it to me']), ...(k.amount !== null ? { visual: { kind: 'bill', title: who.slice(0, 38), unit: '$', from: FROM, data: { name: who.slice(0, 29), amount: k.amount, ...(d ? { due: d.w.replace(/^\w+day, /, ''), days: d.t, state: d.t < 0 ? 'late' : 'due' } : {}), ...(k.every !== 'once' ? { every: k.every } : {}) } } } : {}) }); if (k.amount === null || !k.who || k.doubt.length && !d) return r;
    const name = k.who, when = k.due;
    if (k.every !== 'once') return offer(r, 'Add it to your bills?', () => run('bill_day', { what: name, amount: usd(k.amount), every: k.every, ...(when ? { next: when } : {}) }), 'Add to my bills');
    return offer(r, d && d.t >= 0 ? 'Put it on your list for that day?' : 'Put it on your list?', () => run('task_add', { title: `Pay ${name} ${usd(k.amount)}`, ...(d && d.t >= 0 ? { due: when } : {}), why: 'From the bill you showed me' }), 'Put on my list');
  }
  function receipt(k) {
    if (k.amount === null) return rep(`${k.who || 'A receipt'}. I cannot read the total. Take it again, flat and close.`, { follow: more(['Read it to me']) });
    const d = k.day ? day(k.day) : null, r = rep(`${usd(k.amount)} at ${k.who || 'a shop I cannot read'}${d ? `, ${d.s}` : ''}.${k.doubt.length ? ' The total is hard to read. Check it.' : ''}`, { follow: more(['Read it to me']), visual: { kind: 'paper', title: 'Receipt', unit: '$', from: FROM, data: { type: 'Receipt', ...(k.who ? { to: k.who.slice(0, 29) } : {}), lines: k.lines, total: k.amount } } });
    return k.who ? offer(r, 'Write it down as spent?', () => run('money_out', { amount: usd(k.amount), what: k.who, ...(k.day ? { when: k.day } : {}) }), 'Write it down') : r;
  }
  async function card(k, q) {
    if (/\b(?:truck|van|sign|store ?front|shop ?front|site|website)\b/i.test(q)) { const r = await createEyesPack({}).known({ name: k.company || k.name, does: '', phone: k.phone, web: k.web, email: k.email, town: '' }, FROM); return { ...rep(r.text), ...r, src: 'eyes', intent: 'eyes', private: true }; }
    const who = k.name || k.company, r = rep(`${who}${k.name && k.company ? `, ${k.company}` : ''}.${k.phone ? ` ${k.phone}.` : ''}${k.email ? ` ${k.email}.` : ''}`, { say: `${who}${k.name && k.company ? ` of ${k.company}` : ''}.`, visual: { kind: 'person', title: who.slice(0, 38), unit: '', from: FROM, data: { name: who.slice(0, 29), ...(k.role ? { role: k.role.slice(0, 40) } : {}), rows: [['Company', k.name && k.company], ['Phone', k.phone], ['Mail', k.email], ['Web', k.web]].filter((x) => x[1]).map((x) => [x[0], x[1].slice(0, 60)]) } }, follow: k.web ? ['Do they have a good website'] : [], links: [...(k.phone ? [{ href: 'tel:' + k.phone.replace(/[^\d+]/g, ''), label: 'Call' }] : []), ...(k.web ? [{ href: `https://${k.web}/`, label: `Open ${k.web}` }] : [])] });
    return offer(r, `Save ${k.name ? k.name.replace(/^Dr\.? /, '').split(' ')[0] : 'them'} to your people?`, () => run('person_add', { who, ...(k.phone ? { phone: k.phone } : {}), ...(k.email ? { email: k.email } : {}), ...(k.name && k.company ? { company: k.company } : {}) }), 'Save the contact');
  }
  function letter(k) {
    const who = k.who || 'A letter', hard = k.days.find((d) => d.hard), d = hard || k.days[0], short = (s) => { const t = s.replace(/^(?:to \w+, |please |you must |kindly )+/i, ''); return t.length > 150 ? t.slice(0, 147).replace(/\s\S*$/, '') + ' ...' : t; };
    if (k.scam) return rep(`Careful, this smells like a scam. Pay nothing and call no number from it. If it names a company you know, call them on the number from your own card or their own site.`, { follow: ['Read it to me'] });
    const want = k.asks.find((s) => hard && s === hard.text) || k.asks[0] || '', head = d ? `${who}: ${hard ? 'they want something by' : 'the date is'} ${day(d.day).s}.` : want ? `${who} wants something from you, without a date.` : `${who}. Nothing to do that I can see.`;
    const rest = [want ? `They ask: ${short(want)}.` : !d && k.first ? `It says: ${short(k.first)}.` : '', ...k.days.filter((x) => x.text !== want).slice(0, 3).map((x) => `${day(x.day).w}: ${short(x.text)}.`), k.amounts.some((a) => a.fee) ? `Too late costs ${usd(k.amounts.find((a) => a.fee).v)} more.` : ''].filter(Boolean);
    const r = rep([head, ...rest].join('\n'), { say: [head, rest[0] || ''].join(' ').trim(), follow: more(['Read it to me']), ...(k.days.length > 1 ? { visual: { kind: 'timeline', title: who.slice(0, 38), unit: '', from: FROM, data: { items: k.days.slice(0, 4).map((x) => ({ day: day(x.day).w.slice(0, 20), t: short(x.text).slice(0, 58) })) } } } : {}) });
    return d && day(d.day).t >= 0 ? offer(r, 'Put that date on your list?', () => run('task_add', { title: hard ? `Answer ${k.who || 'the letter'}${k.amount ? `, ${usd(k.amount)}` : ''}` : `${k.who || 'Letter'}: ${short(d.text).slice(0, 70)}`, due: d.day, why: mask(short(want || d.text)) }), 'Put on my list') : r;
  }
  function error(k) {
    const line = noCall(mask(k.line)).text || 'a message I do not read out', r = k.mean ? rep(`${k.mean}\nIt says: ${line}\n${k.steps.map((s, i) => `${i + 1}. ${s}`).join('\n')}`, { say: `${k.mean} ${k.steps[0] || ''}`, ...(k.steps.length > 1 ? { visual: { kind: 'howto', title: 'What to try', unit: '', from: FROM, data: { items: k.steps.map((t) => t.slice(0, 90)), at: 0 } } } : {}) }) : rep(`It says: ${line}\nI do not know that one.${smart() ? '' : ' With the free Google key I could look it up.'}`, { say: `It says: ${line}. I do not know that one.` });
    return { ...r, follow: more(['Read it to me']), private: !!k.private, copy: line };
  }
  const whole = (k) => { const t = noCall(mask(k.text)).text; return rep(t || 'There is nothing I can read out there.', { copy: t, private: true }); };

  async function google(q) {
    if (!last || !last.pics.length || Date.now() - last.at > KEEP_MS) return rep('I no longer have that picture. Show it to me again, and say: ask Google.');
    if (!smart()) return rep('That needs the free Google key. It is in Settings, one minute.');
    const m = /\b(?:about|what|if|whether)\b.*$/i.exec(q), t = m && !/^about (?:it|this|that)\W*$/i.test(m[0]) ? m[0] : last.q && !/^what do you see/i.test(last.q) ? last.q : 'What is this, and what matters in it?'; held = null; return ask(t, { images: last.pics });
  }
  /** the first time the reader itself has to come (5.9 MB): on a slow line he hears that, and the answer comes by itself when it is there */
  let job = null;
  async function see(q, pics, op) {
    pics.slice(0, 3).forEach((p) => noteSeen(p.data || p.jpeg, 'unread')); const j = { done: false }; job = j; j.p = look(q, pics, op).finally(() => { j.done = true; }); let t; const r = await Promise.race([j.p, new Promise((ok) => { t = setTimeout(ok, o.late || 17000, 'late'); })]); clearTimeout(t); if (r !== 'late') { job = null; return r; }
    j.p.then(() => { const go = () => { const b = document.querySelector('#ans'); if (job !== j) return; if (b && b.dataset.busy === '1') setTimeout(go, 500); else if (window.JPAGE) window.JPAGE.show('And the picture', null, false); }; go(); }).catch(() => {}); return rep('My reader is still on its way to this phone. The answer comes by itself.', { intent: 'eyes_wait' });
  }
  async function look(q, pics, op) {
    held = null; clearInterval(soon); if (wish && /^what do you see\W*$/i.test(q)) q = wish; wish = '';
    const google1 = /\bask (?:google|gemini)\b/i.test(q), R = []; let bad = '';
    for (const p of pics.slice(0, 3)) { const jpeg = p.data || p.jpeg; try { R.push(await readIt(fullOf(jpeg) || { jpeg }, { onStep: step })); } catch (e) { bad = e.plain || 'I could not read that picture.'; noteSeen(jpeg, 'unread'); R.push(null); } if (op && op.signal && op.signal.aborted) return rep('Stopped.'); }
    const K = R.map((r) => (r ? make(r) : null)); pics.slice(0, 3).forEach((p, i) => { if (K[i]) noteSeen(p.data || p.jpeg, K[i].private ? 'private' : ''); });
    const k = K.filter(Boolean).sort((a, b) => b.sure - a.sure || b.words - a.words)[0] || null; dropFull(); last = { k, K, q, pics, at: Date.now(), on: true }; setTimeout(() => { if (last && Date.now() - last.at >= KEEP_MS) last.pics = []; }, KEEP_MS + 50);
    if (google1) return google(q);
    const key = smart(), home = typeof OS !== 'undefined' && OS && OS.phone === false;
    if (!k) return key || home ? null : rep(bad);
    if (SEE.test(q) && k.kind !== 'error' || /\bchart\b/i.test(q)) { if (key || home) { if (!k.private) return null; const r = await answer(k, q); held = null; return { ...r, pending: undefined, intent: 'eyes', text: r.text.split('\n').filter((l) => !/\?$/.test(l)).join('\n') + '\nFor that question the picture has to go to Google. Say: ask Google.', say: 'I kept that one on your phone, there are private things on it. Say: ask Google, and I send it.', follow: ['Ask Google about it'] }; } if (k.kind === 'none' || k.kind === 'words') return rep('I can only read words by myself. To see things I need the free Google key. It is in Settings, one minute.'); }
    if (k.kind === 'none') return key || home ? null : rep(k.words ? 'Too blurry to read. Get closer, flat, with light on it.' : 'I see no words on it. To tell you what it is I need the free Google key. It is in Settings, one minute.');
    if (k.kind === 'words' && !k.private && (key || home) && !READ.test(q)) return null;
    if (READ.test(q) && /\b(?:read|translate|copy)\b/i.test(q) && k.kind === 'words') return whole(k);
    const r0 = await answer(k, q), r = k.orders ? { ...r0, text: `${r0.text}\nOne line on it gives me orders. I do not follow a picture.` } : r0, many = K.filter((x) => x && x !== k && x.sure).length; return many ? { ...r, text: `${r.text}\nI took the clearest picture. Show me the other${many > 1 ? 's' : ''} one at a time.` } : r;
  }
  const answer = async (k, q) => (k.kind === 'bill' ? bill(k) : k.kind === 'receipt' ? receipt(k) : k.kind === 'card' ? card(k, q) : k.kind === 'letter' ? letter(k) : k.kind === 'error' ? error(k) : SIGN.test(q) && k.words < 40 ? sign(k) : whole(k));
  /** a sign or a van with words on it, no mail and no number the card rules know: what stands there, nothing more */
  const sign = (k) => whole(k);

  function show(q) {
    wish = /^\W*(?:let me show you|here(?:'s| is))\b/i.test(q) ? '' : q; clearInterval(soon); const t0 = Date.now(), A = window.JASK, n0 = A && A.pics ? A.pics.length : 0;
    soon = setInterval(() => { const J = window.JASK, v = document.querySelector('#q'); if (Date.now() - t0 > 120000) { clearInterval(soon); wish = ''; return; } if (J && J.pics && J.pics.length > n0 && window.JPAGE && v && !v.value.trim()) { clearInterval(soon); const w = wish || 'What do you see?'; wish = ''; window.JPAGE.show(w, null, false); } }, 300); if (soon.unref) soon.unref();
    import('./reader.js?v=1').then((m) => m.warm()).catch(() => {}); const cam = document.querySelector('#cam'); if (cam && cam.animate) cam.animate([{ boxShadow: '0 0 0 0 rgba(197,139,255,.0)' }, { boxShadow: '0 0 0 6px rgba(197,139,255,.55)' }, { boxShadow: '0 0 0 0 rgba(197,139,255,0)' }], { duration: 1400, iterations: 2 });
    return rep('Tap the camera and show me.', { from: '', private: false, intent: 'eyes_show' });
  }
  /** a sentence that is not about the picture ends what the picture had asked: the next "yes" answers somebody else (GUARD, 2027-01-01) */
  async function after(q) { const r = await about(q); if (!r) held = null; return r; }
  async function about(q) {
    if (job && /^\W*(?:and the picture|go on|and|so|ready|well|what (?:is|does) it(?: say)?)\W*$/i.test(q)) { const j = job; job = null; return (await j.p) || rep('I see no words on it. Show it to me again.'); }
    if (held && Date.now() - held.at < 120000) { if (YES.test(q)) { const h = held; held = null; return h.yes(); } if (NO.test(q)) { held = null; return rep('OK. Nothing written down.'); } }
    if (!last || Date.now() - last.at > LIFE) { last = null; held = null; return null; } const k = last.k, what = (/\b(bill|receipt|invoice|card|letter|error|notice)\b/i.exec(q) || [''])[0].toLowerCase(), other = k && what && !({ bill: 'bill receipt', invoice: 'bill receipt', receipt: 'receipt bill', card: 'card', letter: 'letter bill words', notice: 'letter bill words', error: 'error words' }[what] || '').split(' ').includes(k.kind); if (other) return null; const named = /\b(?:bill|receipt|invoice|card|letter|error|picture|photo|paper|notice|document)\b/i.test(q);
    if (GOOGLE.test(q) && (last.on || named)) return google(q); if (!k || !(last.on || named) || k.kind === 'none') return null;
    if (Q.gone.test(q)) { last = held = null; return rep('Gone. I keep no picture anyway.'); }
    if (Q.read.test(q)) return whole(k);
    if (Q.add.test(q)) { if (held && Date.now() - held.at < 120000) { const h = held; held = null; return h.yes(); } const r = await answer(k, ''); return r.pending ? r : rep('There is nothing on it I could write down.'); }
    if (Q.due.test(q)) { const d = k.due || ((k.days || [])[0] || {}).day; return rep(d ? `${day(d).s[0].toUpperCase() + day(d).s.slice(1)}.` : 'No due date that I can read on it.'); }
    if (Q.much.test(q)) return rep(k.amount != null ? `${usd(k.amount)}${k.who ? `, ${k.who}` : ''}.` : 'No amount that I can read on it.');
    if (Q.who.test(q)) return rep(k.who || k.name || k.company ? `${k.who || [k.name, k.company].filter(Boolean).join(', ')}.` : 'I cannot read who it is from.');
    if (Q.want.test(q)) { const h = held, r = await answer(k, ''); if (!r.pending) held = h; return r; }
    if (Q.reach.test(q) && k.kind === 'card') { const v = /phone|number/i.test(q) ? k.phone : /mail/i.test(q) ? k.email : k.web; return rep(v ? `${v}.` : 'That does not stand on the card.'); }
    return null;
  }
  return { see, show, after, note(t, r) { if (last && r && r.src !== 'eyes') last.on = false; if (held && r && r.src !== 'eyes') held = null; }, get last() { return last; } };
}
