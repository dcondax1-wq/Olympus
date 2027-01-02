// CALLS: "call K1 TRX9" and every other way to reach somebody. Rules: ./index.js. The work is in ../calls/ (who, which app, what opens); this file only knows when to load it:
// a sentence that could be about a call, a Discord link, or a question of his that is still open from before the page was closed.
const LOOKS = /\b(?:call|calls|ring|dial|redial|phone|buzz|face ?time|discord|this cord|whats ?app|what'?s app|telegram|signal|insta(?:gram)?|snap(?:chat)?|messenger|zoom|meet|teams|text|message|msg|dm|hit up|hang ?up|un?mute|un?deafen|nickname|number|answer|decline|reject|911|112|999|988|police|ambulance)\b|\bwhen i say\b/i;
export function create(o = {}) {
  let C = null, P = null; const load = () => (P = P || import('../calls/index.js?v=2').then((m) => { C = m.createCalls(o); return C; }).catch(() => { P = null; return null; }));
  try { if (/"wait":\{/.test((o.storage || localStorage).getItem('jarvis.calls') || '')) load(); } catch (e) { /* no storage */ }
  /** what an AI may ask for; hands.js can come before or after us */
  const arm = (n = 0) => { const H = typeof window !== 'undefined' && window.JHANDS; if (H && H.add) { load().then((c) => { if (c) for (const t of c.tools()) try { H.add(t); } catch (e) { /* not taken */ } }); } else if (n < 20 && typeof window !== 'undefined') setTimeout(arm, 1500, n + 1); }; arm();
  const hear = async (text, op = {}) => { if (!C && !P && !LOOKS.test(String(text || ''))) return null; const c = C || (await load()); return c ? c.hear(text, op) : null; };
  return { hear, first: (text, op) => hear(text, { ...(op || {}), first: true }), note(text, r) { if (C) C.note(text, r); } };
}
