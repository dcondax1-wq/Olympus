// WEB SOURCES (2027-01-01): questions one free public service answers better than an encyclopedia. Each file holds one source, its terms in its first lines.
//   createSources({ net, now }) -> { match(q) -> { id, subject, run() -> reply | null } | null, hosts }      reply = { text, say, from, links }      null = not sure, somebody else may try
//   net.json(url) is world/net.js: JSON, null on 404, throws Error('offline' | 'slow' | 'busy' | 'refused' | 'broken'). Nothing is asked before run(), and only the thing asked about leaves the phone.
import { createSpace } from './space.js';
import { createQuakes } from './quakes.js';
import { createEconomy } from './economy.js';
import { createHolidays } from './holidays.js';
import { createHN } from './hn.js';
import { createBooks } from './books.js';
import { createCode } from './code.js';
import { createWords } from './words.js';
export const HOSTS = ['https://api.stackexchange.com', 'https://api.worldbank.org', 'https://openlibrary.org', 'https://ll.thespacedevs.com', 'https://api.wheretheiss.at', 'https://earthquake.usgs.gov', 'https://nagerholidays.com', 'https://en.wiktionary.org', 'https://hn.algolia.com'];
// his own things are never looked up outside: whatever is "my", his bots, accounts, tasks, clients, bills
const HIS = /\b(?:my|mine|our|ours|myself|zlarior|atlas|blitz|mffu|jarvis|olympus|kalshi|zenith|obsidian|prop firm|mnq|nq|payouts?|evals?|keep ?alive|bots?)\b/, WORK = /\b(?:futures|trades?|accounts?|clients?|invoices?|bills?|tasks?|to ?dos?|reminders?|appointments?|goals?|journal|planner)\b/;
const FREE = /\b(?:books?|novels?) (?:about|on)\b|\bhacker ?news\b|\bmean in\b/;
export const plain = (q) => String(q || '').toLowerCase().replace(/[\u2018\u2019']/g, '').replace(/[?!,;:"]|\.(?=\s|$)/g, ' ').replace(/\b(what|who|where|when|how|that|it)s (?=(?:the|a|an|new|in|on|up|next|today|there|going|happening|trending|big|hot|your)\b)/g, '$1 is ').replace(/\s+/g, ' ').trim().replace(/^(?:hey |ok |okay |please |so |and |um |uh )+/, '').replace(/ please$/, '');
export function createSources({ net, now = () => new Date() }) {
  const o = { net, now }, ALL = [createSpace(o), createQuakes(o), createEconomy(o), createHolidays(o), createHN(o), createBooks(o), createCode(o), createWords(o)];
  function match(q0) { const q = plain(q0); if (q.length < 4 || q.length > 160 || HIS.test(q) || (WORK.test(q) && !FREE.test(q))) return null; for (const s of ALL) { const h = s.match(q); if (h) return h; } return null; }
  return { match, hosts: HOSTS.slice() };
}
