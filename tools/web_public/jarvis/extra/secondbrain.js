// SECOND BRAIN: "open my brain as a galaxy", "show landing pages in my brain", "show trading in my brain", "what did I write this week". Rules: ./index.js. The words and addresses: ../../renaissance/brain/door.js
import { door, tool } from '../../renaissance/brain/door.js';
const base = () => new URL('../../renaissance/', import.meta.url).href;
// his own notes of the last days: only when it is plainly about writing (a trade, a mail or a message he wrote is somebody else's question)
const WROTE = /^(?:(?:hey|ok|okay|please|jarvis)[ ,]+)*(?:what (?:did|have) i (?:write|written|note|noted|jot|jotted|put in my notes|add to my notes)(?: down)?(?: in (?:my )?(?:notes|obsidian|vault))?|(?:show|tell) me what i wrote|what(?:'s| is) new in (?:my )?(?:notes|obsidian|vault|brain))(?: (?:today|this week|lately|recently|the last (?:few|7|seven) days))?[.?! ]*$/i;
const clean = (t) => String(t || '').replace(/[\u2018\u2019]/g, "'").trim();
export function create() {
  try { const H = globalThis.JHANDS; if (H && H.add) H.add(tool(base())); } catch (e) { /* his own words still work */ }
  async function wrote(t) {
    const J = globalThis.JARVIS_SMART, V = J && J.vault; if (!V || !V.answer) return null; const today = /\btoday\b/i.test(t), r = await V.answer(today ? 'what did I write today' : 'what did I write this week').catch(() => null); return r && r.text ? { private: true, from: 'Your notes', ...r } : null;
  }
  return { sure: (t) => WROTE.test(clean(t)) || !!door(t), hear: async (t) => { if (WROTE.test(clean(t))) return wrote(t); const d = door(t); if (!d) return null; const l = { href: new URL(d.href, base()).href, label: d.label }; return { text: d.say, say: d.say, links: [l], openRequest: l, intent: 'open', from: 'Your notes', private: true }; } };
}
