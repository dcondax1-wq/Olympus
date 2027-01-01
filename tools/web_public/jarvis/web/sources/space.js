// SPACE NOW (2027-01-01): the next launches and who is up there (Launch Library 2), where the space station is (Where the ISS at). Leaves the phone: nothing, or the rocket he named.
// Terms https://thespacedevs.com/llapi : "open to everyone, for free", 15 requests an hour without a key; so one list of 20 launches answers all, kept half an hour. https://wheretheiss.at/w/developer : no key, about 1 request a second.
import { at, clock, dayFrom, sameDay, list, tidy, cap, n0, MON, orders } from './kit.js';
const LL = 'https://ll.thespacedevs.com/2.3.0/', ISS = 'https://api.wheretheiss.at/v1/', HALF = 30 * 60e3;
const US = { FL: 'Florida', CA: 'California', VA: 'Virginia', TX: 'Texas', AK: 'Alaska' };
/** the water under a point, only when it is plain which one; else '' */
export function sea(la, lo) {
  if (la < -60) return 'the Southern Ocean'; if (la > 50 && (lo > 165 || lo < -165)) return 'the Bering Sea'; if (la > 30 && la < 46 && lo > -5 && lo < 36) return 'the Mediterranean'; if (la > 18 && la < 31 && lo > -98 && lo < -82) return 'the Gulf of Mexico'; if (la > 9 && la < 21 && lo > -84 && lo < -61) return 'the Caribbean';
  if (lo > 20 && lo < (la < -10 ? 115 : la < 5 ? 98 : 80) && la < 25) return 'the Indian Ocean'; if (lo > -60 && lo < 8 && la > 4) return 'the Atlantic Ocean'; if (lo > -34 && lo < 9 && la <= 4) return 'the Atlantic Ocean'; if (lo > -65 && lo <= 18 && la < -22) return 'the Atlantic Ocean'; if (lo > -79 && lo <= -60 && la > 22 && la < 45) return 'the Atlantic Ocean';
  if (lo < (la > 20 ? -115 : la > 8 ? -98 : -82) || lo > (la > 30 ? 143 : la > 0 ? 130 : 155)) return 'the Pacific Ocean'; return '';
}
export function createSpace({ net, now = () => new Date() }) {
  let kept = null, crew = null;
  const launches = async () => { const t = at(now).getTime(); if (kept && t - kept.t < HALF) return kept.L; const d = await net.json(`${LL}launches/upcoming/?limit=20&mode=normal`), L = (d && d.results) || []; if (L.length) kept = { t, L }; return L; };
  const ahead = (L) => { const t = at(now); return L.filter((x) => x && x.net && new Date(x.net) > t && !/^(?:Success|Failure|Partial Failure|In Flight)$/.test((x.status || {}).abbrev || '')).sort((a, b) => new Date(a.net) - new Date(b.net)); };
  const text = (x) => [x.name, (x.launch_service_provider || {}).name, (x.mission || {}).name, ...((x.mission || {}).agencies || []).map((a) => `${a.name} ${a.abbrev || ''}`), ...(x.program || []).map((p) => p.name)].join(' ');
  const site = (x) => { const n = ((x.pad || {}).location || {}).name || ''; return n.replace(/ SFS\b| SFB\b/, '').replace(/, ([A-Z]{2}), USA$/, (m, s) => ', ' + (US[s] || s)).replace(/, USA$/, '').replace(/People's Republic of China/, 'China').replace(/^Rocket Lab Launch Complex \d+, /, ''); };
  function tell(x, lead) {
    const t = at(now), d = new Date(x.net), [rocket, load] = String(x.name).split(' | '), p = (x.net_precision || {}).name || '', who = (x.launch_service_provider || {}).name || '', R = tidy(rocket.replace(/ Block \d+/, ''), 60), P = tidy((load || '').replace(/\?$/, ''), 80).replace(/\.$/, ''); if (!R) return null;
    const exact = /^(?:Minute|Second)$/.test(p), when = exact ? `${dayFrom(t, d)} at ${clock(d)}` : p === 'Hour' ? `${dayFrom(t, d)} around ${clock(d)}` : p === 'Day' ? `around ${dayFrom(t, new Date(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), 12))}` : p === 'Month' ? `sometime in ${MON[d.getUTCMonth()]}` : `in ${d.getUTCFullYear()}, no date yet`;
    const go = (x.status || {}).abbrev === 'Go' && exact, s = `${lead} is ${who && !R.toLowerCase().includes(who.toLowerCase()) && who.length < 24 ? `${who}${/s$/.test(who) ? "'" : "'s"} ` : ''}${R}${P ? ` with ${P}` : ''}, ${when}${site(x) ? `, from ${site(x)}` : ''}.`, l = x.last_updated ? new Date(x.last_updated) : null;
    return { text: `${s} ${go ? 'The time is confirmed, though launches often slip.' : 'The time is not confirmed yet.'}`, say: s, from: `The Space Devs, Launch Library${l ? `, updated ${MON[l.getMonth()]} ${l.getDate()}` : ''}`, links: [{ href: 'https://thespacedevs.com/llapi', label: 'Launch Library 2' }] };
  }
  async function next(rx, label, find) {
    let L = ahead(await launches()), H = rx ? L.filter((x) => rx.test(text(x))) : L; if (!H.length && find) { const d = await net.json(`${LL}launches/upcoming/?search=${encodeURIComponent(find)}&limit=5&mode=normal`); H = ahead((d && d.results) || []).filter((x) => rx.test(text(x))); }
    return H.length ? tell(H[0], `The next ${label}launch`) : null;
  }
  async function today(tom) {
    const L = ahead(await launches()), t = at(now), day = new Date(t.getFullYear(), t.getMonth(), t.getDate() + (tom ? 1 : 0), 12), H = L.filter((x) => /^(?:Minute|Second|Hour)$/.test((x.net_precision || {}).name) && sameDay(new Date(x.net), day)), w = tom ? 'tomorrow' : 'today'; if (H.length) return tell(H[0], H.length > 1 ? `Yes, ${H.length} ${w}: the first` : 'Yes: it'); if (!L.length) return null;
    const r = tell(L[0], 'The next one'); return r && { ...r, text: `No launch is planned for the rest of ${w === 'today' ? 'today' : 'tomorrow'}. ${r.say}`, say: `None ${w}. ${r.say}` };
  }
  async function people(names) {
    const t = at(now).getTime(); let D = crew && t - crew.t < HALF ? crew.D : null; if (!D) { D = await net.json(`${LL}astronauts/?in_space=true&limit=40&mode=list`); if (D && D.results) crew = { t, D }; }
    const R = ((D && D.results) || []).filter((a) => a.in_space && (a.type || {}).name !== 'Non-Human' && (a.status || {}).name !== 'Deceased' && !orders(a.name)); if (!R.length || D.count > D.results.length) return null;
    const C = {}; for (const a of R) { const n = ((a.nationality || [])[0] || {}).nationality_name || 'other'; C[n] = (C[n] || 0) + 1; } const W = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'], w = (n) => W[n] || String(n), all = list(R.map((a) => tidy(a.name, 50).replace(/\.$/, ''))), by = list(Object.entries(C).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${w(n)} ${k}`));
    return { text: names ? `${all}.` : `${cap(w(R.length))} people are in space right now: ${by}.\n${all}.`, say: names ? `${cap(w(R.length))} people: ${all}.` : `${cap(w(R.length))} people are in space right now: ${by}.`, from: 'The Space Devs, Launch Library, today', links: [{ href: 'https://thespacedevs.com/llapi', label: 'Launch Library 2' }] };
  }
  async function station(what) {
    const d = await net.json(`${ISS}satellites/25544?units=miles`); if (!d || typeof d.latitude !== 'number' || d.units !== 'miles') return null; const la = d.latitude, lo = d.longitude, h = n0(d.altitude), v = n0(Math.round(d.velocity / 10) * 10); let over = '';
    try { const c = await net.json(`${ISS}coordinates/${la.toFixed(4)},${lo.toFixed(4)}`), a = c && c.country_code; if (a && /^[A-Z]{2}$/.test(a) && a !== '??') over = new Intl.DisplayNames(['en'], { type: 'region' }).of(a).replace(/^(?=United|Philippines|Netherlands|Democratic|Dominican|Central African|Maldives|Solomon|Bahamas)/, 'the '); } catch (e) { /* the numbers still stand */ }
    if (!over) over = sea(la, lo); const spot = `${Math.abs(la).toFixed(0)} degrees ${la < 0 ? 'south' : 'north'}, ${Math.abs(lo).toFixed(0)} degrees ${lo < 0 ? 'west' : 'east'}`, s = what === 'fast' ? `About ${v} miles an hour. The space station is ${over ? `over ${over}` : `at ${spot}`} right now, ${h} miles up.` : what === 'high' ? `${h} miles up right now. The space station is ${over ? `over ${over}` : `at ${spot}`}, moving about ${v} miles an hour.` : `${over ? `Over ${over}` : `At ${spot}`} right now, ${h} miles up. The space station moves about ${v} miles an hour, so it circles the Earth every hour and a half.`;
    return { text: s, say: s, from: `Where the ISS at, ${clock(at(now))} today`, links: [{ href: `https://www.google.com/maps?q=${la.toFixed(2)},${lo.toFixed(2)}&z=3`, label: 'The spot on a map' }] };
  }
  const go = (subject, run) => ({ id: 'space', subject, run }), SHIP = { spacex: [/spacex/i, 'SpaceX '], 'space x': [/spacex/i, 'SpaceX '], nasa: [/\bNASA\b|National Aeronautics/i, 'NASA '], starship: [/starship/i, 'Starship ', 'starship'], 'falcon heavy': [/falcon heavy/i, 'Falcon Heavy ', 'falcon heavy'], 'falcon 9': [/falcon 9/i, 'Falcon 9 '], falcon: [/falcon/i, 'Falcon '], artemis: [/artemis/i, 'Artemis ', 'artemis'], starlink: [/starlink/i, 'Starlink ', 'starlink'], 'blue origin': [/blue origin/i, 'Blue Origin ', 'blue origin'], 'new glenn': [/new glenn/i, 'New Glenn ', 'new glenn'], 'rocket lab': [/rocket lab/i, 'Rocket Lab ', 'rocket lab'], ula: [/united launch alliance/i, 'ULA '], starliner: [/starliner/i, 'Starliner ', 'starliner'] };
  const K = Object.keys(SHIP).join('|'), RX = new RegExp(`^(?:when is|when are|what is|what time is|tell me|show me)? ?(?:the )?(?:next|upcoming) (?:(${K}|rocket|space|space rocket|spaceship) )(?:rocket )?(?:launch|launches|flight|mission|liftoff)(?: (?:from|at) (?:cape canaveral|florida|the cape))?$|^when (?:does|will|is) (?:the )?(?:next )?(${K})(?: going to)? (?:launch|launching|fly|lift off)(?: (?:next|again))?$`);
  function match(q) {
    let m; if (/\b(?:my|our|business|product|website|client)\b/.test(q)) return null;
    if ((m = RX.exec(q))) { const k = m[1] || m[2], s = SHIP[k]; return s ? go(`next ${s[1].trim()} launch`, () => next(s[0], s[1], s[2])) : go('next rocket launch', () => next(null, 'rocket ')); }
    if ((m = /^(?:is there|are there|is|any) (?:a |any |the )?(?:rocket|space ?x|spacex|nasa|space)(?: rocket)? (?:launch|launches|launching)(?: (?:planned|scheduled|happening))?(?: (?:for|on))? ?(today|tonight|tomorrow)?$|^(?:is )?(?:spacex|nasa) launching (?:anything |a rocket )?(today|tonight|tomorrow)$/.exec(q))) { const w = m[1] || m[2] || 'today'; return /spacex|space x/.test(q) ? go('next SpaceX launch', () => next(SHIP.spacex[0], 'SpaceX ')) : /nasa/.test(q) ? go('next NASA launch', () => next(SHIP.nasa[0], 'NASA ')) : go(`rocket launch ${w}`, () => today(w === 'tomorrow')); }
    if (/^(?:where is|where|locate|find|track) (?:the )?(?:international )?(?:space station|iss)(?: (?:at|located|over|flying))?(?: (?:right now|now|at the moment|currently))?$|^(?:what|which|where)(?: country| ocean)? is (?:the )?(?:international )?(?:space station|iss) (?:flying )?over(?: (?:right now|now))?$/.test(q)) return go('space station', () => station('where'));
    if ((m = /^how (high|high up|far up|fast) is (?:the )?(?:international )?(?:space station|iss)(?: (?:going|moving|flying|traveling))?(?: (?:right now|now))?$|^how fast does (?:the )?(?:international )?(?:space station|iss) (?:go|move|fly|travel)$/.exec(q))) return go('space station', () => station(/^how fast/.test(q) ? 'fast' : 'high'));
    if (/^how many (?:people|astronauts|humans) (?:are )?(?:there )?(?:currently |right now )?(?:are )?(?:in space|in orbit|on the (?:international )?space station and elsewhere)(?: (?:right now|now|at the moment|today|currently))?$/.test(q)) return go('people in space', () => people(false));
    if (/^(?:who is|who are|which astronauts are|what astronauts are|who are the (?:people|astronauts))(?: currently| right now)? (?:in space|in orbit)(?: (?:right now|now|at the moment|today|currently))?$/.test(q)) return go('people in space', () => people(true));
    return null;
  }
  return { match };
}
