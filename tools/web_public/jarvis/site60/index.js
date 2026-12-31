// THE 60-SECOND WEBSITE, the ear and the memory (owner 2026-12-31, lane CLOSER). "build a site for Mike's Barber Shop" -> a whole page with that name, made on this device from page.js, shown by stage.js. No key, no net after the first time.
//   createSite60({ storage, now, open, files }) -> { hear(text) -> reply | null, list(), current(), html(draft), forget() }
// It gets NO public address and nothing is sent: the only ways out are his own screen and a file he shares himself. Test: node tests/test_jarvis_site60.mjs
import { LOOKS } from './looks.js?v=1';
import { page, lookOf } from './page.js?v=1';

const KEY = 'jarvis.site60', ON = 45 * 60e3, flat = (s) => String(s == null ? '' : s).replace(/[’‘]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, ' ').trim();
const LEAD = /^(?:(?:ok(?:ay)?|so|hey|jarvis|please|now|and|alright|yo|quick(?:ly)?|can you|could you|would you|will you|i want you to|i need you to|i want|i need|let'?s|go ahead and|just|um+|uh+)[, ]+)*/i;
const SITE = "(?:web ?sites?|web ?pages?|home ?page|landing page|one[- ]pager|demo(?: site| page)?|mock ?up|sample(?: site| page)?|site|page)", ADJ = '(?:(?:a|an|the|another|one|new|quick|nice|beautiful|good|little|simple|60[- ]second|sixty[- ]second|draft|sample|demo|real|full|free|good[- ]looking) )*', DO = '(?:build|make|create|design|draft|do|whip up|put together|knock up|mock up|generate|start|throw together|spin up|show me)';
const FOR = new RegExp(`^(?:${DO} )?(?:me |us )?${ADJ}${SITE} (?:for|called|named) (.+)$`, 'i'), HIM = new RegExp(`^${DO} (?!me\\b|us\\b)(.+?) ${ADJ.replace(')*', ')+')}${SITE}(?: (.*))?$`, 'i'), BARE = new RegExp(`^${DO} (?:me |us )?${ADJ}${SITE}$`, 'i');
const NOTHIM = /^(?:me|us|my ?self|him|her|them|it|this|that|free|sale|now|my|our|the agency|agency|a client|clients|a customer|someone|somebody|any(?:one|body)|jarvis|trading|kalshi|(?:the )?(?:planner|bot|dashboard|hub|budget|money|settings|mail|calendar)|next|tomorrow|today|tonight|\$?\d+)\b/i;
const TRADE_ONLY = /^(?:(?:a|an|some|any) )?(?:local |small |new |nearby )*([a-z][a-z &/-]+?)(?: (?:shop|store|business|company|owner|guy|place|office|practice))?$/i;
const KIND = /^(?:it(?:'s| is)|they(?:'re| are)|make it|that(?:'s| is)|this is|he(?:'s| is)|she(?:'s| is)|no,? (?:it(?:'s| is)|they(?:'re| are)))(?: actually| really)? (?:a |an |for a |like a )?(.+)$/i;
const small = /^(?:and|of|the|in|on|at|for|by|to|n|&|de|la)$/i, title = (s) => (/[A-Z]/.test(s) ? s : s.split(' ').map((w, i) => (i && small.test(w) ? w : w.replace(/(^|[-&/.])([a-z])/g, (_, a, b) => a + b.toUpperCase()))).join(' '));
const PHONE = /(\+?1?[-. (]*\d{3}[-. )]*\d{3}[-. ]*\d{4}|\b\d{3}[-. ]\d{4}\b)/, id = () => Math.random().toString(36).slice(2, 9);
export const tradeOf = (t) => LOOKS.find((l) => l.id !== 'shop' && l.re.test(t)) || null;

/** "mike's barber shop in rivertown, phone 555-0142, they do fades and shaves" -> { name, trade, facts, svc } */
export function read(rest) {
  let t = flat(rest).replace(/[.!?]+$/, '').replace(/,? (?:please|for me|right now|now|real quick|quickly|asap|thanks|thank you|jarvis|sir)$/i, ''); const facts = {}; let svc = null, trade = null, m;
  if ((m = /[,;. ]+(?:they|he|she|and they|who|which) (?:do|does|offer|offers|sell|sells|fix|fixes)\s+(.+)$/i.exec(t))) { svc = things(m[1]); t = t.slice(0, m.index); }
  if ((m = PHONE.exec(t))) { facts.phone = m[1].trim(); t = (t.slice(0, m.index).replace(/[, ]*(?:and |with )?(?:their |the |his |her )?(?:phone|number|tel|call)?(?: number)?(?: is)?[: ]*$/i, '') + t.slice(m.index + m[0].length)).trim(); }
  if ((m = /[,;]+\s*(?:it(?:'s| is)|that(?:'s| is)|they(?:'re| are)|he(?:'s| is)|she(?:'s| is))?\s*(?:a |an )([a-z][a-z &-]+?)(?= in |$)/i.exec(t)) && tradeOf(m[1])) { trade = tradeOf(m[1]).id; t = t.slice(0, m.index) + t.slice(m.index + m[0].length); }
  if ((m = /[, ]+(?:in|over in|from|out of) (?:the )?((?:[A-Za-z][\w'.-]*)(?:[ ,]+[A-Za-z][\w'.-]*){0,3})$/.exec(t)) && m.index > 1 && !/\b(?:town|here|the area|business|a hurry)$/i.test(m[1])) { facts.town = title(m[1].trim()); t = t.slice(0, m.index); }
  if ((m = /^(?:a |an |the )(.+?)(?:,)? (?:called|named)\s+(.+)$/i.exec(t))) { const k = tradeOf(m[1]); if (k) trade = k.id; t = m[2]; }
  const only = /^(?:a|an|some|any)\s/i.test(t) || (TRADE_ONLY.test(t) && /^(?:local |small |new )*(?:barber|salon|baker[ys]?|caf[eé]|coffee|restaurant|pizzeria|florist|plumber|electrician|roofer|landscaper|cleaner|contractor|mechanic|gym|dentist|groomer|lawyer|photographer)s?(?: (?:shop|store|company|business|place))?$/i.test(t));
  const k = trade ? lookOf(trade) : tradeOf(t); return { name: only ? '' : title(t.replace(/^["']+|["',]+$/g, '').trim()).slice(0, 60), trade: k ? k.id : 'shop', facts, svc };
}
const things = (s) => flat(s).replace(/[.!]+$/, '').split(/\s*,\s*(?:and )?|\s+and\s+/i).map((x) => x.replace(/^(?:also |some |a |an |the )/i, '').trim()).filter((x) => x && x.length < 42).map((x) => x[0].toUpperCase() + x.slice(1)).slice(0, 10);

export function createSite60(o = {}) {
  const LS = o.storage || globalThis.localStorage, now = o.now || Date.now; let ask = null, gone = null;
  const load = () => { try { return JSON.parse(LS.getItem(KEY)) || { list: [] }; } catch (e) { return { list: [] }; } }, save = (s) => { try { LS.setItem(KEY, JSON.stringify({ ...s, list: s.list.slice(0, 40) })); return true; } catch (e) { return false; } };
  const cur = () => { const s = load(); return s.list.find((d) => d.id === s.cur && now() - (s.at || 0) < ON) || null; };
  const keep = (d) => { const s = load(); return save({ cur: d.id, at: now(), list: [d, ...s.list.filter((x) => x.id !== d.id)] }); };
  const set = (sid, facts) => { const s = load(), d = s.list.find((x) => x.id === sid); if (!d) return null; d.facts = { ...d.facts, ...facts }; for (const k of Object.keys(d.facts)) if (!d.facts[k]) delete d.facts[k]; save({ ...s, at: now() }); return d; };
  const out = (text, follow = [], x = {}) => ({ text, say: text, intent: 'site60', src: 'core', from: 'Made on this device', private: true, links: [], apps: [], follow: follow.slice(0, 3), ...x });
  /* ---- the pictures and the letters: once from the site, then from this device */
  const HERE = new URL('./', import.meta.url).href, mem = new Map();
  async function bytes(u) { if (mem.has(u)) return mem.get(u); const C = globalThis.caches ? await caches.open('site60-1').catch(() => null) : null; let r = C && (await C.match(u).catch(() => null)); if (!r) { r = await fetch(u); if (!r.ok) throw new Error('missing'); if (C) C.put(u, r.clone()).catch(() => {}); } const b = await r.blob(), d = await new Promise((ok, no) => { const f = new FileReader(); f.onload = () => ok(f.result); f.onerror = no; f.readAsDataURL(b); }); mem.set(u, d); return d; }
  async function files(L) { const F = { img: {}, fonts: {}, missing: 0 }, all = [...Object.entries(L.img || {}).map(([k, v]) => ['img', k, `img/${v}.webp`]), ...Object.values(L.fonts).map((f) => ['fonts', f, `f/${f}.woff2`])]; await Promise.all(all.map(async ([a, k, u]) => { try { F[a][k] = await (o.files || bytes)(HERE + u); } catch (e) { F.missing++; } })); return F; }
  /** the other looks, fetched quietly after the first site, so a shop without signal is no problem */
  let warmed = false; function warm() { if (warmed || !globalThis.caches || (navigator.connection || {}).saveData) return; warmed = true; const u = [...new Set(LOOKS.flatMap((L) => [...Object.values(L.img || {}).map((v) => `img/${v}.webp`), ...Object.values(L.fonts).map((f) => `f/${f}.woff2`)]))]; setTimeout(async () => { const C = await caches.open('site60-1').catch(() => null); if (C) for (const x of u) if (!(await C.match(HERE + x))) await C.add(HERE + x).catch(() => {}); }, 6000); }
  async function html(d) { const F = await files(lookOf(d.trade)); return { html: page(d, F), missing: F.missing }; }
  const open = o.open || (async (d, opt) => { const m = await import('./stage.js?v=1'); warm(); return m.show(d, { html: () => html(d), set, tone: () => { d.tone = ((d.tone || 0) + 1) % (lookOf(d.trade).tones || [0]).length; keep(d); return d; }, ...opt }); });

  async function build(r) {
    const d = { id: id(), at: now(), tone: 0, ...r }; if (!d.svc) delete d.svc; const kept = keep(d); ask = null; await open(d, { fresh: true }); const L = lookOf(d.trade), miss = ['phone', 'address', 'hours', 'town'].filter((k) => !d.facts[k]).map((k) => ({ phone: 'the phone number', address: 'the address', hours: 'the hours', town: 'the town' }[k]));
    return out(`${d.name} has a page. ${L.id === 'shop' ? 'I do not know the trade, so say "it is a bakery" and I dress it for that. ' : ''}${miss.length ? `Blank until you or they fill it in: ${miss.length > 1 ? miss.slice(0, -1).join(', ') + ' and ' : ''}${miss[miss.length - 1]}. ` : ''}It is a draft on this device, it says so, and nobody else can open it.${kept ? '' : ' This device is out of room, so I could not keep it.'}`, ['Show it full screen', 'Another color', 'Their phone is ...'].slice(0, 2));
  }
  const edited = async (d, say) => { keep(d); await open(d, { again: true }); return out(say, ['Show it full screen', 'Another color']); };

  async function hear(text) {
    const raw = flat(text), t = raw.replace(LEAD, '').replace(/[.!?]+$/, ''); if (!t || t.length > 400) return null; let m;
    if (/^(?:how|should|why|what does|what would|who|when)\b/i.test(t) || /\bhow (?:do|would|can|much)\b/i.test(t)) { ask = null; return null; }
    if (gone && now() - gone.at < 12e4) { const g = gone; gone = null; if (/^(?:yes|yep|yeah|sure|do it|delete it|ok(?:ay)?)\b/i.test(t)) { const s = load(); save({ ...s, cur: '', list: s.list.filter((x) => x.id !== g.id) }); return out(`The page for ${g.name} is gone from this device.`); } if (/^(?:no|nope|keep it|cancel|stop)\b/i.test(t)) return out('Kept.'); }
    if (ask && now() - ask.at < 18e4) { const a = ask; ask = null; if (/^(?:never ?mind|stop|cancel|forget it|no)\b/i.test(t)) return out('Left it.'); if (!/\?$/.test(raw) && t.split(' ').length <= 9 && !FOR.test(t) && !/^(?:remind|add|what|open|show|play|set|call|text)\b/i.test(t)) { const r = read(t.replace(/^(?:it(?:'s| is) (?:called|named)|the name is|call(?:ed)?|named|for)\s+/i, '')); if (r.name) return build({ ...r, trade: a.trade !== 'shop' && r.trade === 'shop' ? a.trade : r.trade, facts: { ...a.facts, ...r.facts } }); } }
    const rest = (m = FOR.exec(t)) ? m[1] : (m = HIM.exec(t)) ? m[1] + (m[2] ? ` ${m[2]}` : '') : '';
    if (rest && !NOTHIM.test(rest)) { const r = read(rest); if (!r.name) { ask = { at: now(), trade: r.trade, facts: r.facts }; return out(`What is the ${lookOf(r.trade).say} called?`); } return build(r); }
    if (BARE.test(t) && /^(?:build|make|create|design|draft|whip|put|knock|mock|generate|throw|spin)/i.test(t) && /site|page/i.test(t)) { ask = { at: now(), trade: 'shop', facts: {} }; return out('For which shop? Say the name, and what they do.'); }
    const s = load(); if (!s.list.length) return null;
    if (/^(?:show|list|which|what)\b.*\b(?:sites|websites|pages|drafts)\b.*\b(?:i|we|you)(?:'ve| have)? (?:built|made|have|did)\b|^(?:show |list )?(?:me )?my (?:draft )?(?:sites|websites|site drafts)$/i.test(t)) return out(`${s.list.length === 1 ? 'One page' : `${s.list.length} pages`} on this device: ${s.list.slice(0, 8).map((d) => d.name).join(', ')}. Say "show me the site for ${s.list[0].name}".`, [`Show me the site for ${s.list[0].name}`]);
    const named = (x) => { const q = x.toLowerCase().replace(/[^a-z0-9 ]/g, ''); return s.list.find((d) => { const n = d.name.toLowerCase().replace(/[^a-z0-9 ]/g, ''); return n === q || n.includes(q) || q.includes(n); }); };
    if ((m = /^(?:show|open|bring up|pull up)(?: me)? (?:the |that )?(?:draft |web)?(?:site|page) (?:for|of) (.+)$/i.exec(t)) || (m = /^(?:show|open|bring up|pull up)(?: me)? (.+?)(?:'s)? (?:web)?(?:site|page)(?: again)?$/i.exec(t))) { const d = named(m[1]); if (d) { keep(d); await open(d, {}); return out(`Here is ${d.name}.`, ['Show it full screen', 'Another color']); } }
    if ((m = /^(?:delete|remove|throw away) (?:the )?(?:draft |web)?(?:site|page) (?:for|of) (.+)$/i.exec(t))) { const d = named(m[1]); if (d) { gone = { ...d, at: now() }; return out(`Delete the page for ${d.name} from this device?`, ['Yes', 'No']); } }
    const d = cur(); if (!d) return null; const L = lookOf(d.trade), F = (k, v, w) => { d.facts[k] = v; return edited(d, `${w}: ${v}.`); };
    if (/^(?:show|open|put|see|make)?(?: me| it)?(?: (?:the|that|this) (?:site|page|website))?(?: (?:on|in|go))?(?: the)? ?(?:full ?screen|big|bigger)(?: please)?$/i.test(t) && t) { await open(d, { full: true }); return out(`${d.name}, full screen. Hand it over. The small cross brings you back.`); }
    if (/^(?:show|open|bring back)(?: me)? (?:it|the site|the page|that site|the website|the draft)(?: again| back)?$/i.test(t)) { await open(d, {}); return out(`Here is ${d.name}.`, ['Show it full screen', 'Another color']); }
    if (/\b(?:another|different|other|new|change (?:the|its)|next) (?:colou?rs?|look|style|version)\b/i.test(t) && t.split(' ').length < 9) { const n = (L.tones || [0]).length; d.tone = ((d.tone || 0) + 1) % n; return edited(d, d.tone ? `Another color. There are ${n} for a ${L.say}.` : 'Back to the first color.'); }
    if (/\b(?:publish|put it (?:up|online|live)|make it (?:live|public)|go live|host it|give it (?:a|an) (?:link|address|domain))\b/i.test(t)) return out(`Not from here. ${d.name} gets no public address until they said yes to you, and you say yes for that shop. Until then show it on your screen, or share it as a file.`, ['Show it full screen']);
    if ((m = PHONE.exec(t)) && /\b(?:phone|number|call|tel)\b/i.test(t) && t.split(' ').length < 12) return F('phone', m[1].trim(), 'On the page');
    if ((m = /^(?:their |the |his |her |its )?address is (.+)$/i.exec(t)) || (m = /^(?:they(?:'re| are)|it(?:'s| is)|the shop is) (?:at|on) (\d+ .+)$/i.exec(t))) return F('address', title(m[1]), 'On the page');
    if ((m = /^(?:they(?:'re| are)|it(?:'s| is)|the shop is) open (.+)$/i.exec(t)) || (m = /^(?:their |the |its )?(?:opening )?hours are (.+)$/i.exec(t))) return F('hours', m[1][0].toUpperCase() + m[1].slice(1), 'Open');
    if ((m = /^(?:they(?:'re| are)|it(?:'s| is)|the shop is|he(?:'s| is)|she(?:'s| is)) (?:located |based )?in ([a-z][\w' .-]{2,30})$/i.exec(t)) || (m = /^the town is (.+)$/i.exec(t))) return F('town', title(m[1]), 'Town');
    if ((m = /^(?:the name is|(?:it(?:'s| is)|they(?:'re| are)) (?:called|named)|call it|name it|change the name to|rename it(?: to)?) (.+)$/i.exec(t))) { d.name = title(m[1]).slice(0, 60); return edited(d, `The page says ${d.name} now.`); }
    if ((m = /^(?:they|he|she) (?:also |only |just )?(?:do|does|offer|offers|sell|sells)(?: also)? (.+)$/i.exec(t)) || (m = /^add (.+?) to (?:the|their) (?:site|page|services|list on the (?:site|page)|menu)$/i.exec(t))) { const add = things(m[1]), only = /\b(?:only|just) (?:do|offer|sell)/i.test(t), have = d.svc || (L.svc || []).map((x) => x[0]), list = only ? add : [...have, ...add.filter((x) => !have.some((y) => y.toLowerCase() === x.toLowerCase()))].slice(0, 12); if (add.length) { d.svc = list; if (only) for (const k of Object.keys(d.facts)) if (/^[pstd]\d+$/.test(k)) delete d.facts[k]; return edited(d, `On the page: ${add.join(', ').toLowerCase()}.`); } }
    if ((m = /^(?:take (?:out|off|away)|remove|drop) (?:the )?(.+?)(?: (?:from|off) (?:the|their) (?:site|page|list|menu))?$/i.exec(t)) || (m = /^they (?:don'?t|do not) (?:do|offer|sell) (.+)$/i.exec(t))) { const have = d.svc || (L.svc || []).map((x) => x[0]), i = have.findIndex((x) => x.toLowerCase().includes(m[1].toLowerCase())); if (i >= 0) { d.svc = have.filter((_, j) => j !== i); const f = {}; for (const [k, v] of Object.entries(d.facts)) { const q = /^([pstd])(\d+)$/.exec(k); if (!q) f[k] = v; else if (+q[2] !== i) f[q[1] + (+q[2] > i ? +q[2] - 1 : q[2])] = v; } d.facts = f; return edited(d, `${have[i]} is off the page.`); } }
    if ((m = KIND.exec(t)) && tradeOf(m[1]) && m[1].split(' ').length < 6) { const k = tradeOf(m[1]); if (k.id !== d.trade) { d.trade = k.id; d.tone = 0; delete d.svc; for (const x of Object.keys(d.facts)) if (/^[pstd]\d+$/.test(x)) delete d.facts[x]; return edited(d, `Dressed as a ${k.say}.`); } }
    return null;
  }
  return { hear, list: () => load().list, current: cur, html, forget: () => { ask = null; gone = null; const s = load(); save({ ...s, at: 0 }); } };
}
