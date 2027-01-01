// LEADS: "find me five roofers with a bad website in Portland" (jarvis/leads/index.js). Rules: ./index.js. Nothing of it is loaded until he hunts for shops or has a list from the last hour.
const MAYBE = /\b(?:web ?-?s[it]{1,3}e?s?|sites?|web ?pages?|home ?pages?|webistes?|websties?|pages?|leads?|prospects?|clients?|customers?|pitch|cold ?call|roof|plumb|electric|hvac|heating|landscap|lawn|clean|contractor|remodel|handym|paint|mechanic|garage|detail)/i, HUNT = /\b(?:find|get|look|search|show|give|list|bring|hunt|scout|need|want|who|which|any|dig|round|check)/i;
export function create({ OS, ask }) {
  let L = null, open = 0; const load = () => L || (L = import('../leads/index.js?v=1').then((m) => m.createLeads({ OS, ask })).catch((e) => { L = null; throw e; }));
  const fresh = () => { if (Date.now() - open < 36e5) return true; try { return Date.now() - ((JSON.parse(localStorage.getItem('jarvis.leads')) || {}).at || 0) < 36e5; } catch (e) { return false; } };
  return { hear: async (text) => { const t = String(text || ''); if (!fresh() && !(HUNT.test(t) && MAYBE.test(t))) return null; const r = await (await load()).hear(t); if (r && r.intent === 'leads') open = Date.now(); return r; } };
}
