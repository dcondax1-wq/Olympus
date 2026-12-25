// JARVIS, the short words (owner 2026-12-25 "make it as smart as possible"): a follow-up is read with the question before it, and the small sums
// need no AI. Pure: no DOM, no network, no storage. chain.js uses it before its own order; null = not for this file.
//   followOn(text, last) -> the whole question, or null     "odds on atlas" then "what about the 50k" -> "odds on the 50k"
//   sums(text, today) -> { text, intent } | null            "3 mnq 40 points", "how many days til jan 5"
// tests/test_jarvis_follow.mjs. Plain ES2020, no regex lookbehind.
const clean = (t) => String(t || '').toLowerCase().replace(/[’‘`]/g, "'").replace(/[?!.]+\s*$/, '').replace(/\s+/g, ' ').trim();
// one of his accounts or bots, as he types it; the longest first
const WHO = "(?:the |my )?(?:other 25k|second 25k|builder (?:50k|25k)(?: ?#?2)?|rapid(?:s| eod)?(?: 25k)?(?: ?#? ?(?:1|2|one|two))?|zlarior(?: (?:50k|25k))?|25k ?#? ?2|50k|25k|atlas|lit|kalshi(?: bot)?)";
const WHO_RX = new RegExp('\\b' + WHO + '(?![\\w#])'), ONLY = new RegExp('^' + WHO + '$');
// the subject words a "that" or "it" can stand for, when the question before was about one of them
const TOPIC = [[/\b(cpi|ppi|fomc|nfp|jobs report|gdp|retail sales|fed)\b/, (m) => m[1]], [/\border flow\b/, () => 'order flow'], [/\bgamma\b/, () => 'gamma'], [/\b(rates|yields?)\b/, () => 'rates'], [/\bpayouts?\b/, (m, q) => (/atlas/.test(q) ? 'the atlas payout' : 'my payout')],
  [WHO_RX, (m) => m[0]]];
const OWN = /\b(accounts?|bots?|payouts?|odds|cpi|ppi|fomc|nfp|gdp|fed|order flow|gamma|rates?|yields?|earnings|agency|clients?|leads?|planner|tasks?|bills?|weather|news|market|money|kalshi|atlas|lit|rapids?|zlarior|50k|25k|nq|pc|january|personal|shift|room)\b/;

export function followOn(text, last) {
  const t = clean(text), p = clean(last); if (!t || !p || t === p || t.length > 90) return null;
  // "and the other 25k?", "what about the 50k", "how about rapid 2": the same question about someone else
  const a = /^(?:(?:ok|and|so|but) )*(?:what about|how about|what of|and|same (?:for|with))\s+(.+)$/.exec(t), who = a ? a[1].replace(/^for /, '') : ONLY.test(t) ? t : '';
  if (who && ONLY.test(who)) return WHO_RX.test(p) ? p.replace(WHO_RX, who) : null;
  if (/^(?:and |so )?(?:til|till|until) when$/.test(t) || /^(?:and )?(?:what time|when|where|how long|how much)$/.test(t)) return `${p} ${t.replace(/^(and|so) /, '')}`;
  const x = t.replace(/^(?:(?:ok|and|so|but) )+/, '');
  if (/^(why|why not|how come)$/.test(x)) return /^why\b/.test(p) ? null : `why ${p}`;
  // "how much does it move us": the "it" is what the last question was about, unless this one names its own subject
  const it = /\b(it|that|this|those|them|they)\b/.exec(x); if (!it || OWN.test(x.replace(/\b(today|tomorrow)\b/g, ''))) return null;
  if (/^(please |can you |could you |yes|no|ok)?\s*(do|stop|cancel|undo|save|send|add|delete|remove|remember|repeat|say|read|yes|no|write|move|call|email|text)\b/.test(x)) return null;      // his own orders: act.js and the page hear those
  for (const [rx, name] of TOPIC) { const m = rx.exec(p); if (m) return x.replace(it[0], name(m, p)); }
  return null;
}

const MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], FULL = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const WEEK = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], KNOWN = { christmas: [11, 25], 'new years': [0, 1], "new year's": [0, 1], 'new year': [0, 1], 'tax day': [3, 15], halloween: [9, 31], "valentine's day": [1, 14], 'valentines day': [1, 14] };
const usd = (n) => '$' + n.toLocaleString('en-US', { minimumFractionDigits: Number.isInteger(n) ? 0 : 2, maximumFractionDigits: 2 });
const POINT = { mnq: 2, nq: 20, mes: 5, es: 50 };                          // dollars a point, one contract (CME)
export function sums(text, today) {
  const t = clean(text); let m;
  // "3 mnq 40 points", "40 points on 3 mnq", "what is 25 points on nq"
  const a = /\b(\d{1,3}) ?(?:x )?(mnq|nq|mes|es)s?\b(?: contracts?)?.{0,14}?\b(\d{1,4}(?:\.\d{1,2})?) ?(points?|pts?|ticks?)\b/.exec(t), b = a ? null : /\b(\d{1,4}(?:\.\d{1,2})?) ?(points?|pts?|ticks?)\b.{0,14}?\b(?:(\d{1,3}) ?(?:x )?)?(mnq|nq|mes|es)s?\b/.exec(t);
  if ((a || b) && !/\b(stop|avg|average|slippage|move[sd]?|range|yesterday|today)\b/.test(t)) {
    const n = +(a ? a[1] : b[3] || 1), s = a ? a[2] : b[4], raw = +(a ? a[3] : b[1]), tick = /^t/.test(a ? a[4] : b[2]), pts = tick ? raw / 4 : raw, v = n * pts * POINT[s];
    if (n > 0 && v > 0) return { text: `${usd(v)}.\n${n} ${s.toUpperCase()} x ${raw} ${tick ? (raw === 1 ? 'tick' : 'ticks') : raw === 1 ? 'point' : 'points'} at $${POINT[s]} a point, before costs.`, intent: 'sum' };
  }
  // "how many days til jan 5"
  if ((m = /\bhow (many days|long) (?:is it )?(?:til|till|until|to|before)\s+(.+)$/.exec(t))) {
    const w = m[2].replace(/\b(the|of)\b/g, ' ').replace(/\s+/g, ' ').trim(), d0 = today instanceof Date ? today : new Date(), at = new Date(d0.getFullYear(), d0.getMonth(), d0.getDate(), 12); let mo = -1, day = 0, wd = WEEK.findIndex((x) => x.toLowerCase() === w);
    const k = KNOWN[w], p = /^([a-z]{3,9})\.? (\d{1,2})(?:st|nd|rd|th)?$/.exec(w), q = /^(\d{1,2})\/(\d{1,2})$/.exec(w);
    if (k) [mo, day] = k; else if (p) { mo = MON.indexOf(p[1].slice(0, 3)); if (mo >= 0 && !FULL[mo].toLowerCase().startsWith(p[1]) && p[1] !== 'sept') mo = -1; day = +p[2]; } else if (q) { mo = +q[1] - 1; day = +q[2]; }
    let to = null; if (wd >= 0) { to = new Date(at); to.setDate(at.getDate() + ((wd - at.getDay() + 7) % 7 || 7)); } else if (mo >= 0 && mo < 12 && day >= 1 && day <= 31) { to = new Date(at.getFullYear(), mo, day, 12); if (to.getMonth() !== mo) return null; if (to < at) to = new Date(at.getFullYear() + 1, mo, day, 12); }
    if (to) { const n = Math.round((to - at) / 864e5), name = `${WEEK[to.getDay()]}, ${FULL[to.getMonth()]} ${to.getDate()}`; return { text: n === 0 ? `That is today, ${name}.` : `${n} ${n === 1 ? 'day' : 'days'}, to ${name}.`, intent: 'sum' }; }
  }
  return null;
}
