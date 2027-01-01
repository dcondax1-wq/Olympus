// EYES: what he sees. Rules: ./index.js. This file only hears whether it is about a picture; the reader and the answers are in ../ocr/ (loaded the first time he shows one).
// A picture is read on the phone first (words only). Bill, receipt, card, letter, error: answered from here. Anything else goes on to the usual way (the free key, with its own question first).
const SHOW = /^\W*(?:(?:hey |ok |okay )?jarvis[, ]+|please |can you |could you |i want you to |let me show you |here(?:'s| is) )*(?:(?:read|scan|check|look at|explain|see|take a look at)(?: to me| for me)? (?:this|the|my|that|a|an)|what does (?:this|the|that)|what(?:'?s| is) (?:on|in) (?:this|the|that)|how much is (?:this|that)|when is (?:this)|save this|add this) (?:\w+ ){0,2}?(?:bill|receipt|invoice|business card|card|letter|error|screen ?shot|picture|photo|paper|form|sign|label|menu|document|mail|notice)(?: (?:say|says|mean|means|for me|to me|due|here|please|now))*\W*$/i;
const NOT = /\b(?:my (?:screen|monitor|display|mail|e-?mail|inbox)|credit card|flash ?card|report card|last|latest|new|unread|yesterday|from \w+)\b|:\s*\S/i;
export function create(o) {
  let T = null, at = 0; const talk = () => T || (T = import('../ocr/talk.js?v=1').then((m) => m.createTalk(o)).catch((e) => { T = null; throw e; }));
  /** before anybody else: the picture itself, and short words about the one he just showed ("when is it due", "add it", "ask Google"). null = not about a picture */
  async function first(text, op) {
    const t = String(text || ''), pics = (op && op.images) || []; if (pics.length) { at = Date.now(); return (await talk()).see(t, pics, op); }
    if (T && t.length >= 120) (await talk()).note(t, {}); return T && Date.now() - at < 600000 && t.length < 120 ? (await talk()).after(t, op) : null;
  }
  return {
    first,
    async hear(text, op) { const r = await first(text, op); if (r || (op && op.images && op.images.length)) return r; const t = String(text || ''); return SHOW.test(t) && !NOT.test(t) ? (await talk()).show(t) : null; },
    note(text, reply) { if (T && at) T.then((x) => x.note(text, reply)).catch(() => {}); },
  };
}
