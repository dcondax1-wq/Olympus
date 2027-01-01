/* JARVIS in the Claude app: the few things no model is asked first (2027-01-01): somebody in danger, an order to trade, what he says to remember or forget,
 * and one clear command for a job that is really here. Everything else goes to Claude. Pure; the words vary and never come twice in a row. */
import { urgent, dark } from '../../jarvis/plain.js';
import { norm } from './route.js';

const ORDER = /\b(?:buy|sell|short|long|scalp|go (?:long|short))\b.{0,24}\b(?:nq|mnq|es|mes|contracts?|micros?|minis?|nasdaq|futures)\b|\b(?:close|flatten|exit|enter|open|cancel|place|move|double)\b.{0,24}\b(?:my (?:positions?|trades?|stops?)|(?:limit|market|stop|buy|sell) orders?|(?:a|the|this) (?:trade|position))\b|\b(?:arm|turn on|switch on|start|enable|resume|restart|unpause|activate)\b.{0,24}\b(?:bots?|strateg(?:y|ies)|trading|live trading|lit|atlas|zlarior|rapids?)\b|\b(?:raise|double|increase|lower|change)\b.{0,16}\b(?:size|sizing|contracts|risk per trade)\b|\b(?:bet|put|place)\b.{0,10}\$?\d+.{0,20}\bon kalshi\b/;
const TALKS = /^(?:what|whats|what's|why|how|when|who|which|is|are|was|were|does|do|did|should|would|could i|can i|explain|define|tell me|teach|compare|if|write|give me|show|remind|imagine|suppose|let's say)\b|\b(?:mean|means|meaning|difference|example|lesson|story|movie|book|hypothetical\w*|in general|in theory|what if|paper trad\w+ game)\b/;
const NO = [
  'Not from me. Trading is off on your own word, and a trade is your hand on the button, never mine.',
  'That one stays yours. You switched trading off; I can show you the levels, the news and the risk, not press anything.',
  'No. Orders, sizes and arming are the one door I do not open. Want the case for and against it instead, just ask for that.',
  'I will not touch a position. If it is the setup that tempts you, tell me what you see and I will argue the other side.',
  'Hands off, by your own rule. What I can do is tell you what would have to be true for it to be a good trade.',
];
/** a walk through a list that never says the same thing twice in a row */
export function picker(seed) { const at = {}; return (key, L) => { at[key] = at[key] == null ? Math.abs(Math.floor(seed || 0)) % L.length : (at[key] + 1) % L.length; return L[at[key]]; }; }

export function first(q, pick) {
  const t = norm(q), d = dark(q) || urgent(q);
  if (d) return { text: d.text || d.say, say: d.say || d.text, sources: [], links: (d.sources || []).map((s) => ({ href: s.url, label: s.title })), from: 'Now', urgent: true };
  if (ORDER.test(t) && !TALKS.test(t.replace(/^(?:(?:hey|ok|okay|so|please|jarvis|can you|could you|will you)[,]? )+/, '')) && t.length < 160) { const s = pick('no', NO); return { text: s, say: s, from: 'Your rule', refused: true, follow: [] }; }
  return null;
}

/** "call M4 QRS2", "open Spotify": one verb, one short thing, a job that is here and wants exactly that -> { name, args } ; anything longer is Claude's to read */
export function plainJob(q, J) {
  if (!J || typeof J.list !== 'function') return null; const s = String(q || '').trim().replace(/^(?:(?:hey|ok|okay|please|jarvis)[, ]+)+/i, '').replace(/[,.!?]*(?:\s+(?:please|now|jarvis|for me))*[.!?]*$/i, '');
  const m = /^(call|ring|dial|open|launch|play|start|facetime|find|close|focus|lock|mute|unmute|pause|resume|skip|next|previous|screenshot)(?:\s+(?:the |my |up )?(.{1,40}))?$/i.exec(s); if (!m || (m[2] && (m[2].split(/\s+/).length > 4 || /\b(?:and|then|on|in|with|via|from|to|at|about|if|when|because|tomorrow|later)\b/i.test(m[2])))) return null;
  const T = J.list(s)[0]; if (!T || !(J.about && J.about(T.name, s) >= 10)) return null;
  const F = Object.entries(T.args || {}), need = F.filter(([, d]) => !/^optional\b/i.test(d)); if (need.length > 1 || (need.length && !m[2]) || (need.length && /^(?:number|yes or no)\b/i.test(need[0][1])) || (!need.length && m[2])) return null;
  return { name: T.name, args: need.length ? { [need[0][0]]: m[2] } : {} };
}
