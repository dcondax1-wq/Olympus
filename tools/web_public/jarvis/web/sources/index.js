// WEB SOURCES (2027-01-01): questions one free public service answers better than an encyclopedia. Each file holds one source, its terms in its first lines.
//   createSources({ net, now }) -> { match(q) -> { id, subject, run() -> reply | null } | null, hosts }      reply = { text, say, from, links }      null = not sure, somebody else may try
//   net.json(url) is world/net.js: JSON, null on 404, throws Error('offline' | 'slow' | 'busy' | 'refused' | 'broken'). Nothing is asked before run(), and only the thing asked about leaves the phone.
import { bots } from '../../safety1.js';
import { createSpace } from './space.js';
import { createQuakes } from './quakes.js';
import { createEconomy } from './economy.js';
import { createHolidays } from './holidays.js';
import { createHN } from './hn.js';
import { createBooks } from './books.js';
import { createCode } from './code.js';
import { createWords } from './words.js';
import { createSky } from './sky.js';
import { createTides } from './tides.js';
import { createAlerts } from './alerts.js';
import { createRecalls } from './recalls.js';
import { createDebt } from './debt.js';
import { createNobel } from './nobel.js';
export const HOSTS = ['https://api.stackexchange.com', 'https://api.worldbank.org', 'https://openlibrary.org', 'https://ll.thespacedevs.com', 'https://api.wheretheiss.at', 'https://earthquake.usgs.gov', 'https://nagerholidays.com', 'https://en.wiktionary.org', 'https://hn.algolia.com',
  'https://geocoding-api.open-meteo.com', 'https://air-quality-api.open-meteo.com', 'https://api.open-meteo.com', 'https://api.tidesandcurrents.noaa.gov', 'https://api.weather.gov', 'https://api.fda.gov', 'https://api.fiscaldata.treasury.gov', 'https://api.nobelprize.org'];
// his own things are never looked up outside: whatever is "my", his bots, accounts, tasks, clients, bills
const HIS = bots(/\b(?:my|mine|our|ours|myself|(?!lit\b)(?:HISBOTS)|mffu|jarvis|olympus|kalshi|zenith|obsidian|prop firm|mnq|nq|payouts?|evals?|keep ?alive|bots?)\b/), WORK = /\b(?:futures|trades?|accounts?|clients?|invoices?|bills?|tasks?|to ?dos?|reminders?|appointments?|goals?|journal|planner)\b/;
const FREE = /\b(?:books?|novels?) (?:about|on)\b|\bhacker ?news\b|\bmean in\b/;
export const plain = (q) => String(q || '').toLowerCase().replace(/[\u2018\u2019']/g, '').replace(/[?!,;:"]|\.(?=\s|$)/g, ' ').replace(/\b(what|who|where|when|how)s\b/g, '$1 is').replace(/\s+/g, ' ').trim().replace(/^(?:hey |ok |okay |please |so |and |um |uh )+/, '').replace(/ please$/, '');
export function createSources({ net, now = () => new Date() }) {
  const o = { net, now }, ALL = [createSpace(o), createQuakes(o), createTides(o), createAlerts(o), createSky(o), createRecalls(o), createDebt(o), createNobel(o), createEconomy(o), createHolidays(o), createHN(o), createBooks(o), createCode(o), createWords(o)];
  function match(q0) { const q = plain(q0); if (q.length < 4 || q.length > 160 || HIS.test(q) || (WORK.test(q) && !FREE.test(q))) return null; for (const s of ALL) { const h = s.match(q); if (h) return h; } return null; }
  return { match, hosts: HOSTS.slice() };
}
