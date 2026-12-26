/* REVIEWS · reply drafts without any AI: reads what the review is about, writes three drafts, and checks the words. Drafts only: he reads, changes and posts.
 * Never argues, never offers money for a change, never confirms a visit for health and law offices, never opens twice the same way. */
const PRIVATE = new Set(['dentist', 'chiropractor', 'medspa', 'law']);
/* topic: [words, what went well (after "glad"), what went wrong (after "sorry about"), Spanish well, Spanish wrong] */
const TOPICS = {
  damage: [/\b(damag\w*|broke|broken|scratch\w*|flood\w*|ruined|cracked)\b/i, null, 'the damage', null, 'los daños'],
  bill: [/\b(overcharg\w*|refund|charged (me )?(twice|extra)|hidden fee|bill(ed|ing)?|invoice|cobraron)\b/i, null, 'the bill', null, 'la cuenta'],
  callback: [/\b(call(ed)? back|return(ed)? my call|never (heard|called|answered)|no answer|voicemail|ghosted|respond\w*)\b/i, 'you could reach us when you needed us', 'not getting back to you', 'pudiera contactarnos', 'no haberle contestado'],
  time: [/\b(on time|late|wait(ed|ing)?|hours?|no[- ]show|delay\w*|punctual\w*|showed up|same day|quick\w*|fast|prompt\w*|a tiempo|tarde|r[aá]pid\w*|puntual\w*|esper\w+)\b/i, 'we were there when you needed us', 'the wait', 'llegáramos a tiempo', 'la espera'],
  price: [/\b(price\w*|pric(e)?y|cost|expensive|overpriced|cheap|afford\w*|reasonabl\w*|quote\w*|estimate|precios?|car[oa]|econ[oó]mic\w*)\b/i, 'the price felt fair', 'the price', 'el precio le pareciera justo', 'el precio'],
  staff: [/\b(friendly|rude|polite|kind|nice|staff|team|attitude|welcom\w*|professional\w*|unprofessional|respectful|courteous|disrespect\w*|amable\w*|groser\w*|atenci[oó]n|personal)\b/i, 'the team treated you well', 'how you were treated', 'el equipo le atendiera bien', 'el trato que recibió'],
  explain: [/\b(explain\w*|honest\w*|clear\w*|answered (all )?my questions|confus\w*|communicat\w*|explic\w*|honest[oa]s?)\b/i, 'everything was explained clearly', 'how we kept you informed', 'le explicáramos todo con claridad', 'la falta de información'],
  tidy: [/\b(clean\w*|tidy|spotless|mess\w*|dirty|filthy|limpi\w*|suci\w*)\b/i, 'the place was left clean', 'the mess', 'todo quedara limpio', 'la falta de limpieza'],
  food: [/\b(food|coffee|bread|cake\w*|pastr\w*|meal|dish\w*|delicious|tast\w*|cold|stale|comida|caf[eé]|pan|delicios\w*|ric[oa])\b/i, 'you enjoyed the food', 'the meal', 'le gustara la comida', 'la comida'],
  work: [/\b(work\w*|job|repair\w*|fix\w*|install\w*|result\w*|quality|haircut|cut|fade|groom\w*|leak\w*|trabajo|arregl\w*|calidad|corte|repar\w*)\b/i, 'the work came out right', 'how the work turned out', 'el trabajo quedara bien', 'el resultado del trabajo'] };
const NEG = /\b(not|never|no|n't|won'?t|didn'?t|don'?t|wasn'?t|isn'?t|worst|bad|terrible|horrible|awful|poor\w*|rude|late|slow|dirty|mess\w*|overpriced|expensive|overcharg\w*|broke\w*|damag\w*|disappoint\w*|unprofessional|wait(ed|ing|s)?|cold|stale|confus\w*|leak(s|ed|ing) again|still|refund|ghosted|ignored|mal[oa]?|peor|tarde|groser\w*|suci\w*|car[oa]|nunca|esper\w+)\b/i;
const POS = /\b(great|good|excellent|amazing|awesome|best|love\w*|perfect\w*|friendly|kind|nice|fair|reasonabl\w*|clean|quick\w*|fast|prompt\w*|on time|honest\w*|recommend\w*|professional|wonderful|fantastic|happy|thank\w*|delicious|excelente|buen[oa]?|mejor|amable\w*|recomiend\w*|gracias|perfect[oa]|r[aá]pid\w*|delicios\w*)\b/i;
/* these hold a "no" and mean praise */
const IDIOM = /\bno (long )?(wait\w*|mess|complaints?|problems?|issues?|surprises|hidden fees)\b|\b(not|never) (a|one|had a|had one|had any|an?y)? ?(single )?(complaint|problem|issue|disappoint\w*)\b|\b(can'?t|cannot) (recommend|thank|say enough)\w*( \w+){0,3} enough\b|\b(didn'?t|never|not) (have|had) to wait\b|\bcouldn'?t (be|have been) (happier|better|nicer)\b/gi;
export const isSpanish = t => (String(t).toLowerCase().match(/\b(el|la|los|las|muy|gracias|servicio|excelente|buen[oa]?|trabajo|que|para|con|recomiendo|una?|nos|me|es|todo|llegaron|tarde|amables?)\b/g) || []).length >= 3;
export function read(review, trade = 'other') {
  const text = String(review.text || ''), clauses = text.replace(IDIOM, ' good ').replace(/\b(but|however|although|except|though|pero|aunque)\b/gi, '. $1 ').split(/[.!?;\n]+/).filter(s => s.trim()), good = [], bad = [];
  for (const cl of clauses) {
    const neg = NEG.test(cl), pos = POS.test(cl), isBad = neg && pos ? /\b(not|never|n't|no)\b/i.test(cl) && review.stars < 5 : neg ? review.stars < 5 || /\b(late|rude|damag|overcharg|mess|dirty)/i.test(cl) : pos ? false : review.stars <= 3;
    for (const [id, [re, w]] of Object.entries(TOPICS)) if (re.test(cl)) { const to = isBad ? bad : good; if ((isBad || w) && !to.includes(id)) to.push(id); }
  }
  const risk = [];
  const R = (re, id, title, why) => { if (re.test(text)) risk.push({ id, title, why }); };
  R(/\b(lawyer|attorney|lawsuit|sue|suing|small claims|court|BBB|abogad\w*|demandar)\b/i, 'legal', 'They mention a lawyer or a claim', 'The owner calls first. Post only the short neutral reply.');
  R(/\b(injur\w*|hurt|hospital|burn(ed|t)|bleed\w*|allerg\w*|sick|food poisoning|unsafe|gas leak|fire|herid\w*|enferm\w*)\b/i, 'harm', 'Someone may have been hurt', 'The owner calls today, before any reply goes up.');
  R(/\b(racis\w*|discriminat\w*|sexist|harass\w*|homophob\w*)\b/i, 'hate', 'A complaint about how a person was treated', 'The owner handles this one himself, today.');
  R(/\b(fake|scam\w*|fraud\w*|stole|stolen|thief|thieves|rob(bed|bery)|estafa\w*|ladron\w*)\b/i, 'claim', 'They call it a scam or a theft', 'Stay calm and short. Do not argue in public.');
  R(/\b(\d{3}[-. )]+\d{3}[-. ]+\d{4})\b|\b\d{1,5} \w+ (street|st|ave|avenue|road|rd|lane|ln|drive|dr|court|ct)\b/i, 'private', 'It shows an address or a phone number', 'Never repeat it in the reply.');
  return { good, bad, risk, mood: review.stars >= 4 ? (bad.length ? 'mixed' : 'happy') : review.stars === 3 ? 'mixed' : 'upset', es: isSpanish(text), priv: PRIVATE.has(trade) };
}
const first = n => { const w = String(n || '').trim().split(/\s+/)[0] || ''; return /^[\p{L}][\p{L}'-]{1,18}$/u.test(w) && !/^(a|the|google|user|anonymous|local|customer|mr|mrs|ms|dr)$/i.test(w) ? w[0].toUpperCase() + w.slice(1) : ''; };
const and = (a, w = 'and') => a.length < 2 ? a[0] || '' : a.slice(0, -1).join(', ') + ' ' + w + ' ' + a[a.length - 1];
const cap = s => s && s[0].toUpperCase() + s.slice(1);
/* the first opening this client has not used yet */
const fresh = (list, used, k) => { const u = (used || []).map(t => String(t).toLowerCase()); const free = list.filter(o => !u.some(t => t.startsWith(o.toLowerCase().slice(0, 14)))); return (free.length ? free : list)[k % (free.length || list.length)]; };

export function drafts(review, client = {}, opt = {}) {
  const r = read(review, client.trade), n = first(review.name), c = n ? ', ' + n : '', me = client.owner || '', sign = me ? '\n' + me + (client.name ? ', ' + client.name : '') : client.name ? '\n' + client.name : '', used = opt.used || [], k = opt.turn || 0, empty = !String(review.text || '').trim();
  const reach = client.phone ? `Please call me at ${client.phone}` : me ? `Please call us and ask for ${me}` : 'Please call us and ask for the owner';
  const out = (style, t) => ({ style, text: t.replace(/ +/g, ' ').trim() + sign });
  const T = (list, i, l = 0) => list.slice(0, i).map(id => TOPICS[id][l]).filter(Boolean);
  if (r.priv) {   // health and law: not one word that says this person was ever a client
    if (r.mood === 'happy') return [out('Short', fresh(['Thank you for the kind words.', 'Thank you for taking the time to write this.', 'We appreciate you sharing this.'], used, k)), out('Warm', fresh(['What a kind note to read.', 'We are so glad you wrote this.', 'Words like these mean a lot here.'], used, k) + ' Thank you for taking the time to write it.'), out('Longer', fresh(['Thank you for sharing this.', 'We are grateful for reviews like this one.'], used, k) + ' Our team works hard to make everyone feel looked after, and it helps other people in ' + (client.town || 'town') + ' to read it.')];
    const p = 'We keep everyone\'s privacy, so we cannot talk about any visit here.';
    return [out('Short', `Thank you for telling us. ${p} ${reach}.`), out('Warm', `${fresh(['We take this seriously.', 'We hear you, and we want to do better.'], used, k)} ${p} ${reach}, so we can listen properly.`), out('Longer', `${fresh(['Thank you for being open with us.', 'It matters that you said this.'], used, k)} ${p} We would like to understand what happened and put right what we can. ${reach}.`)];
  }
  if (r.risk.some(x => x.id !== 'private')) { const a = `I want to look into this myself today. ${reach}.`; return [out('Neutral', `${n ? n + ', t' : 'T'}hank you for telling us. ${a}`), out('Short', `This matters to us${c}. ${reach} so I can hear it from you directly.`)]; }
  if (opt.unknown) { const a = 'but I cannot find a job that matches this'; return [out('Not found', `Hi${c}. I take every review seriously, ${a}. ${reach} with the date, and I will look into it.`), out('Short', `Hi${c}. I looked through our jobs, ${a}. ${reach} so we can sort it out.`)]; }
  if (r.es) {
    const g = T(r.good, 2, 3), b = T(r.bad, 2, 4), tel = client.phone ? `Por favor llámeme al ${client.phone}` : 'Por favor llámenos y pregunte por el dueño';
    if (r.mood === 'happy') return [out('Corta', `¡Gracias${c}! ${g.length ? 'Nos alegra que ' + and(g, 'y que') + '.' : 'Nos alegra mucho leer esto.'}`), out('Cálida', `${n ? n + ', m' : 'M'}uchas gracias por tomarse el tiempo de escribir. ${g.length ? 'Qué bueno que ' + and(g, 'y que') + '. ' : ''}Aquí estamos cuando nos necesite.`)];
    return [out('Corta', `Lamento ${b.length ? and(b, 'y') : 'que no quedara contento'}${c}. ${tel} y lo resolvemos.`), out('Cálida', `Gracias por decirnos la verdad${c}. ${g.length ? 'Me alegra que ' + and(g, 'y que') + ', pero ' : ''}${g.length ? 'lamento ' : 'Lamento '}${b.length ? and(b, 'y') : 'que no saliera como esperaba'}. ${tel}. Quiero arreglarlo.`)];
  }
  const g = T(r.good, 2, 1), b = T(r.bad, 2, 2);
  if (r.mood === 'happy') {
    if (empty) return [out('Short', fresh([`Thank you${c}.`, `Thanks for the stars${c}.`, `Much appreciated${c}.`], used, k) + ' Hope to see you again.'), out('Warm', fresh([`That is kind of you${c}.`, `Thank you for the rating${c}.`], used, k) + ' If there is ever something we can do better, tell us.')];
    return [
      out('Short', `${fresh([`Thanks${c}.`, `Thank you${c}.`, `Much appreciated${c}.`, `You made our day${c}.`], used, k)} ${g.length ? 'Glad ' + and(g) + '.' : 'Glad it went well.'}`),
      out('Warm', `${fresh([`That means a lot${c}.`, `What a nice thing to read${c}.`, `Reviews like this keep us going${c}.`, `This one goes to the whole team${c}.`], used, k)} ${g.length ? 'We are happy ' + and(g) + ', because that is what we aim for every time.' : 'Thank you for taking the time to write it.'} We are here when you need us again.`),
      out('Longer', `${fresh([`Thank you for writing this${c}.`, `We appreciate you taking the time${c}.`, `Thanks for telling people about us${c}.`], used, k)} ${g.length ? cap(and(g)) + ': that is exactly how it should go.' : 'It is good to know it went the way it should.'} If anything comes up later, call us. It also helps your neighbors${client.town ? ' in ' + client.town.split(',')[0] : ''} to read this.`)];
  }
  const sorry = b.length ? 'I am sorry about ' + and(b) : r.mood === 'mixed' ? 'I am sorry it was not all the way there' : 'I am sorry we let you down';
  if (r.mood === 'mixed') return [
    out('Short', `Thank you for the honest review${c}. ${g.length ? 'I am glad ' + g[0] + '. ' : ''}${sorry}, and I want to fix it. ${reach}.`),
    out('Warm', `${fresh(b.length ? [`Fair point${c}.`, `You are right to tell us${c}.`, `This helps us${c}.`] : [`This helps us${c}.`, `We would like to do better${c}.`], used, k)} ${sorry}. ${g.length ? 'It is good to hear ' + and(g) + ', but the rest should match. ' : ''}${reach} and we will make it right.`),
    out('Longer', `${fresh(b.length && g.length ? [`Thanks for telling us both sides${c}.`, `We take this to heart${c}.`] : [`We take this to heart${c}.`, `Thank you for being open with us${c}.`], used, k)} ${g.length ? 'I am glad ' + and(g) + '. ' : ''}${sorry}. I will go through it with the team so the next customer does not have the same story. ${reach}. I would like to put it right.`)];
  return [
    out('Short', `${sorry}${c}. That is not how we work. ${reach} so I can fix it.`),
    out('Warm', `${fresh([`Thank you for telling me${c}.`, `I am the one responsible here${c}.`, `You deserved better${c}.`], used, k)} ${sorry}. ${reach}. I will listen first, then we will find a way to put it right.`),
    out('Longer', `${fresh([`I read this closely${c}.`, `This is hard to read, and I am glad you said it${c}.`], used, k)} ${sorry}. I will go over what happened with the team. ${reach} at a time that suits you, and I will tell you what I found and what we will do about it.`)];
}
/* the last look before posting */
export function check(text, review = {}, client = {}, used = []) {
  const t = String(text || ''), out = [], bad = (title, why) => out.push({ ok: false, title, why }), good = title => out.push({ ok: true, title });
  if (!t.trim()) return [{ ok: false, title: 'Nothing written yet', why: '' }];
  if (/\b(refund|discount|free|credit|gift)\b[^.]*\b(remove|change|update|delete|edit)|\b(remove|change|update|delete|edit|take down)\b[^.]*\b(review|rating)\b/i.test(t)) bad('Asks them to change the review', 'Fix the problem and let them decide. Trading something for a change is against Google\'s rules.');
  if (/\b(liar|lying|lie|false|ridiculous|stupid|crazy|wrong about|your fault|not true)\b/i.test(t)) bad('Sounds like a fight', 'Other customers read this. Move it to a phone call.');
  if (/\b(sue|lawyer|legal action|defamation)\b/i.test(t)) bad('Threatens', 'A public threat can break the FTC reviews rule. Take it out.');
  if (PRIVATE.has(client.trade) && /\b(your (visit|appointment|treatment|case|results?|tooth|teeth|injury|procedure)|treating you|as (a|our) (patient|client)|when you (came|visited)|seeing you)\b/i.test(t)) bad('Says this person was a client', 'Health and law offices may not confirm that in public.');
  if (/\d{1,5} \w+ (street|st|ave|avenue|road|rd|lane|ln|drive|dr)\b/i.test(t)) bad('Shows an address', 'Take the address out.');
  if (/\[[^\]]*\]/.test(t)) bad('A blank is not filled in', 'Fill in or remove the words in brackets.');
  if (t.length > 700) bad('Long', 'Most people read two or three sentences.');
  const w = s => new Set(String(s).toLowerCase().match(/[\p{L}']{4,}/gu) || []), mine = w(t), same = used.some(u => { const o = w(u); if (o.size < 6) return false; let k = 0; mine.forEach(x => { if (o.has(x)) k++; }); return k / Math.max(1, Math.min(mine.size, o.size)) > .85; });
  if (same) bad('Nearly the same as an earlier reply', 'Change a sentence. A row of copies looks like a robot.');
  const n = first(review.name), rd = read(review, client.trade);
  if (n && t.toLowerCase().includes(n.toLowerCase())) good('Uses their name');
  if (!rd.priv && [...rd.good, ...rd.bad].some(id => { const f = TOPICS[id]; return f[0].test(t) || [1, 2, 3, 4].some(i => f[i] && t.includes(f[i])); })) good('Answers what they wrote about');
  if (review.stars <= 3 && (client.phone && t.includes(client.phone) || /\b(call|llam)/i.test(t))) good('Moves it to a phone call');
  if (!out.some(x => !x.ok)) good('Safe to post');
  return out;
}
