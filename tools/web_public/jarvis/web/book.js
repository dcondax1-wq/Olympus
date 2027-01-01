// THE WORLD BOOK: fact questions answered from four small tables on the phone.
// No key, no network but its own json files, no DOM. Right or null: a wrong answer is far worse than none.
//
//   const book = createBook({ load, now });
//   await book.ask('how tall is the eiffel tower')  -> { text, say, from, links, kind: 'book', x, subject } or null
//   await book.find('paris', ['city'])              -> entries, best known first
//
// The tables are written by tools/world_book.py from Wikidata (CC0).

const FILES = {
  people: ['person'],
  places: ['country', 'state', 'city', 'continent', 'mountain', 'river', 'lake', 'island', 'desert', 'sea', 'waterfall', 'building'],
  works: ['film', 'series', 'book', 'song', 'album', 'painting', 'game'],
  things: ['element', 'planet', 'invention', 'company', 'event', 'university', 'team', 'animal'],
};
const HOME = {};
for (const f of Object.keys(FILES)) for (const k of FILES[f]) HOME[k] = f;
const ALL = Object.keys(HOME);
const WORKS = FILES.works;
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

// ------------------------------------------------------------------ words

const ROMAN = { ii: '2', iii: '3', iv: '4', vi: '6', vii: '7', viii: '8', ix: '9', xi: '11', xii: '12', xiii: '13', xiv: '14', xv: '15', xvi: '16' };
const COUNT = { one: '1', two: '2', three: '3', four: '4', five: '5', six: '6', seven: '7', eight: '8', nine: '9', ten: '10', eleven: '11', twelve: '12', thirteen: '13' };
const NTH = { first: 1, second: 2, third: 3, fourth: 4, fifth: 5, sixth: 6, seventh: 7, eighth: 8, ninth: 9, tenth: 10, eleventh: 11, twelfth: 12, thirteenth: 13, fourteenth: 14, fifteenth: 15, sixteenth: 16, seventeenth: 17, eighteenth: 18, nineteenth: 19, twentieth: 20, thirtieth: 30, fortieth: 40, fiftieth: 50 };
const TENS = { twenty: 20, thirty: 30, forty: 40, fifty: 50 };
const SPELL = { theatre: 'theater', centre: 'center', harbour: 'harbor', colour: 'color', grey: 'gray', vs: 'versus' };

export function plain(s) {
  return String(s == null ? '' : s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
    .replace(/ß/g, 'ss').replace(/ø/g, 'o').replace(/æ/g, 'ae').replace(/œ/g, 'oe').replace(/ł/g, 'l').replace(/đ/g, 'd').replace(/ı/g, 'i').replace(/ð/g, 'd').replace(/þ/g, 'th')
    .replace(/&/g, ' and ').replace(/['’‘`ʻ.]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
}

// One spelling for a name, however it was said or written.
function canon(s) {
  const w = plain(s).split(' ').filter(Boolean), out = [];
  for (let i = 0; i < w.length; i++) {
    let t = w[i];
    if (t === 'the' && i > 0 && NTH[w[i + 1]]) continue;                         // elizabeth the second
    if (i > 1 && NTH[t] < 21 && w[i - 1] === 'the') t = String(NTH[t]);
    else if (i > 0 && ROMAN[t]) t = ROMAN[t];
    else if (i > 0 && t === 'i' && i === w.length - 1) t = '1';
    else if (COUNT[t] && w.length > 1) t = COUNT[t];
    else if (t === 'st' && i < w.length - 1) t = 'saint';
    else if (t === 'mt' && i < w.length - 1) t = 'mount';
    else if (t === 'dr' && i === 0) t = 'doctor';
    else if (SPELL[t]) t = SPELL[t];
    out.push(t);
  }
  const join = [];                                                              // j k rowling = jk rowling
  for (let i = 0; i < out.length; i++) {
    let run = out[i];
    if (/^[b-z]$/.test(run)) while (out[i + 1] && /^[a-z]$/.test(out[i + 1])) run += out[++i];
    join.push(run);
  }
  return join.join(' ').replace(/^(the|a|an) (?=.)/, '');
}

const cap = (s) => s ? s[0].toUpperCase() + s.slice(1) : s;
const list = (a) => a.length < 2 ? (a[0] || '') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1];
const arr = (v) => v === undefined || v === null ? [] : Array.isArray(v) ? v : [v];
const comma = (n) => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
const aAn = (s) => (/^(honor|hour|heir|[aeiou])/i.test(s) && !/^(uni|use|eu|one|ukr|ur[aou])/i.test(s) ? 'an ' : 'a ') + s;
const nth = (i) => ['', 'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth'][i] || i + (i % 100 > 10 && i % 100 < 14 ? 'th' : ['th', 'st', 'nd', 'rd'][i % 10] || 'th');

function round(n, sig = 3) {
  if (!n) return 0;
  const p = Math.pow(10, Math.max(0, Math.floor(Math.log10(Math.abs(n))) - sig + 1));
  return Math.round(n / p) * p;
}
function big(n) {                       // 1.45 billion, 68.4 million, 456,000
  const f = (v, u) => (v >= 100 ? Math.round(v) : v >= 10 ? Math.round(v * 10) / 10 : Math.round(v * 100) / 100) + ' ' + u;
  if (n >= 999.5e9) return f(n / 1e12, 'trillion');
  if (n >= 999.5e6) return f(n / 1e9, 'billion');
  if (n >= 999500) return f(n / 1e6, 'million');
  return comma(round(n, 3));
}
const feet = (m) => comma(m * 3.28084);
const miles = (km) => km * 0.621371 < 20 ? String(Math.round(km * 6.21371) / 10) : comma(km * 0.621371);
const mi2 = (k) => k * 0.386102 < 10 ? String(Math.round(k * 38.6102) / 100) : big(k * 0.386102);
const km2 = (k) => k < 26 ? String(Math.round(k * 100) / 100) : big(k);
const fahr = (c) => c * 9 / 5 + 32;
const minus = (s) => String(s).replace(/^-/, 'minus ');
function tall(cm) {
  const inch = Math.round(cm / 2.54), f = Math.floor(inch / 12), i = inch % 12;
  return `${f} feet${i ? ` ${i} inch${i > 1 ? 'es' : ''}` : ''}`;
}
const usd = (n) => '$' + big(n);
const ratio = (r) => r < 1.15 ? 'about the same' : r < 10 ? `${Math.round(r * 10) / 10} times` : `${comma(r)} times`;

// ------------------------------------------------------------------ days

function day(v) {                       // 19560709, 195607, 1956, -44, '-44-3-15' -> [y, m, d]
  if (v === undefined || v === null || v === '') return null;
  if (typeof v === 'string') {
    const m = /^(-?\d+)-(\d+)(?:-(\d+))?$/.exec(v);
    return m ? [Number(m[1]), Number(m[2]), Number(m[3] || 0)] : [Number(v), 0, 0];
  }
  if (Math.abs(v) < 10000) return [v, 0, 0];
  if (v < 1000000) return [Math.floor(v / 100), v % 100, 0];
  return [Math.floor(v / 10000), Math.floor(v / 100) % 100, v % 100];
}
const yr = (y) => y < 0 ? `${comma(-y).replace(/^(\d),(\d{3})$/, '$1$2')} BC` : y < 200 ? `AD ${y}` : String(y);
function spoken(v) {
  const d = day(v);
  if (!d) return '';
  if (d[1] && d[2]) return `${MONTHS[d[1] - 1]} ${d[2]}, ${yr(d[0])}`;
  return d[1] ? `${MONTHS[d[1] - 1]} ${yr(d[0])}` : yr(d[0]);
}
const onDay = (v) => { const d = day(v); return (d && d[2] ? 'on ' : 'in ') + spoken(v); };
const year = (v) => { const d = day(v); return d ? yr(d[0]) : ''; };
const ynum = (v) => { const d = day(v); return d ? d[0] : null; };
function between(a, b) {                // full years from a to b; sure = false when only the years are known
  const p = day(a), q = day(b);
  if (!p || !q) return null;
  let n = q[0] - p[0] - (p[0] < 0 && q[0] > 0 ? 1 : 0);
  if (p[1] && q[1] && (p[1] !== q[1] || (p[2] && q[2]))) {
    if (q[1] < p[1] || (q[1] === p[1] && q[2] < p[2])) n--;
    return { n, sure: true };
  }
  return { n, sure: false };
}
const order = (v) => { const d = day(v); return d[0] * 10000 + d[1] * 100 + d[2]; };

function ordinal(t) {
  const w = plain(t).split(' '), d = /^(\d+)(st|nd|rd|th)$/.exec(w.join(''));
  if (d) return Number(d[1]);
  if (w.length === 1) return NTH[w[0]] || 0;
  return w.length === 2 && TENS[w[0]] && NTH[w[1]] < 10 ? TENS[w[0]] + NTH[w[1]] : 0;
}

// ------------------------------------------------------------------ names

// What people say beside a name to say what it is.
const HINTS = [
  [/^(?:movie|film|motion picture)s? (.+)$/, ['film']], [/^(.+) (?:movie|film)$/, ['film']],
  [/^(?:tv show|tv series|show|series|sitcom|television show|television series) (.+)$/, ['series']], [/^(.+) (?:tv show|tv series|show|series|sitcom)$/, ['series']],
  [/^(?:book|novel|play|poem) (.+)$/, ['book']], [/^(.+) (?:book|novel|books|novels)$/, ['book']],
  [/^(?:song|single|track) (.+)$/, ['song']], [/^(.+) song$/, ['song']], [/^(?:album|record) (.+)$/, ['album']], [/^(.+) album$/, ['album']],
  [/^(?:painting|sculpture|statue|picture) (.+)$/, ['painting', 'building']], [/^(.+) painting$/, ['painting']],
  [/^(?:video game|game|board game) (.+)$/, ['game']], [/^(.+) (?:video game|game)$/, ['game']],
  [/^(?:country|nation) (?:of )?(.+)$/, ['country']], [/^state of (.+)$/, ['state', 'country']], [/^(?:us )?state (.+)$/, ['state']], [/^(.+) state$/, ['state']],
  [/^(?:city|town) (?:of )?(.+)$/, ['city']], [/^(.+) city$/, ['city']],
  [/^river (.+)$/, ['river']], [/^(.+) river$/, ['river']], [/^lake (.+)$/, ['lake']], [/^(.+) lake$/, ['lake']],
  [/^(?:mount|mountain) (.+)$/, ['mountain']], [/^(.+) (?:mountain|volcano)$/, ['mountain']],
  [/^island (?:of )?(.+)$/, ['island', 'country']], [/^(.+) island$/, ['island']], [/^(.+) desert$/, ['desert']], [/^(.+) (?:ocean|sea)$/, ['sea']],
  [/^(?:planet|moon|dwarf planet) (.+)$/, ['planet']], [/^(?:element|metal|chemical element|gas) (.+)$/, ['element']], [/^(.+) element$/, ['element']],
  [/^(?:company|brand) (.+)$/, ['company']], [/^(.+) (?:company|inc|corporation)$/, ['company']], [/^(.+) (?:university|college)$/, ['university']],
  [/^(?:actor|actress|singer|rapper|president|general|king|queen|pope|emperor|basketball player|football player|soccer player|player|boxer|painter|artist|author|writer|scientist|director|comedian|musician|philosopher|poet|composer|saint|sir|pharaoh) (.+)$/, ['person']],
  [/^(.+) the (?:actor|actress|singer|rapper|president|basketball player|football player|soccer player|player|boxer|painter|artist|author|writer|scientist|director|comedian|musician)$/, ['person']],
];

// A first name alone is someone he knows, not someone in the book.
const GIVEN = new Set(('aaron abby abigail adam adrian alan albert alex alexa alexander alexandra alexis alice alicia allison alyssa amanda amber amy andrea andrew andy angel angela angie ann anna anne annie anthony antonio april ari ariana arthur ashley audrey austin ava barbara ben benjamin beth betty bill billy bob bobby brad bradley brandon brenda brian brianna brittany brooke bruce bryan caleb cameron carl carla carlos carol caroline carolyn carrie catherine cathy chad charles charlie charlotte chelsea cheryl chloe chris christian christina christine christopher cindy claire claudia cody cole colin connor courtney craig crystal cynthia daisy dale dan dana daniel danielle danny dave david dawn dean debbie deborah debra denise dennis derek diana diane diego dominic don donald donna doug douglas drew dustin dylan earl ed eddie edward elaine eleanor elena eli elijah elizabeth ella ellen emily emma eric erica erik erin ethan eva evan evelyn faith felix fiona frances francis frank fred gabriel gabriella gary gavin george gina gloria grace grant greg gregory hailey hannah harold harry heather heidi helen henry holly hunter ian isaac isabel isabella ivan jack jackie jackson jacob jade jake james jamie jan jane janet janice jared jasmine jason jay jean jeff jeffrey jen jenna jennifer jenny jeremy jerry jesse jessica jill jim jimmy jo joan joanna jodi joe joel joey john johnny jon jonathan jordan jose joseph josh joshua joy joyce juan judith judy julia julian julie justin kaitlyn karen karl kate katherine kathleen kathryn kathy katie kayla keith kelly ken kenneth kenny kevin kim kimberly kyle laura lauren laurie leah lee leo leon leslie liam lily linda lisa logan lori louis louise lucas lucy luis luke lynn madison maggie marc marcus margaret maria marie marilyn mario mark martha martin marvin mary mason matt matthew max megan melanie melissa mia michael michele michelle miguel mike mila miles molly monica morgan nancy naomi natalie nate nathan nicholas nick nicole nina noah nora norma oliver olivia oscar owen pam pamela pat patricia patrick paul paula pedro peggy penny peter phil philip phillip phyllis rachel ralph ray raymond rebecca renee rhonda ricardo richard rick ricky rita rob robert roberta robin rodney roger ron ronald rosa rose roy ruben ruby russell ruth ryan sabrina sally sam samantha samuel sandra sara sarah scott sean sebastian seth shane shannon sharon shaun shawn sheila shelby sherry shirley sierra simon sofia sonia sophia sophie spencer stacy stan stella stephanie stephen steve steven stuart sue susan suzanne sydney sylvia tammy tanya tara taylor ted teresa terry theo theresa thomas tiffany tim timothy tina todd tom tommy toni tony tracy travis trevor troy tyler valerie vanessa veronica vic vicki victor victoria vincent virginia walter wanda warren wayne wendy wesley whitney will william willie xavier yvonne zach zachary zoe').split(' '));

// Words that are somebody's own, or no name at all, when they stand alone.
const NOT_MEANT = /^(?:atlas|lit|jarvis|olympus|claude|greatest|goat|best|boss|champ|legend|king|queen|one|two|three|man|woman|guy|girl|boy|kid|baby|house|home|dog house|market|stock|plan|game|show|movie|song|book|news|weather)$/;

// An office is no surname: "the pope" is never Alexander Pope.
const OFFICE = /^(?:(?:us|current|first|last|former|new|next|vice|deputy) )*(?:pope|president|vice president|king|queen|mayor|governor|speaker|prime minister|chancellor|emperor|empress|prince|princess|monarch|pharaoh|first lady|senator|secretary|general|judge|chief|boss|ceo|coach|captain|sultan|emir|bishop|leader|minister|director|chairman)s?(?: of .+| in .+)?$/;

// Countries and others that carry "the".
const THE = /^(kingdom of |university of |massachusetts institute|california institute|covid-19 pandemic|american airlines center|united (states|kingdom|arab)|netherlands|philippines|bahamas|gambia|maldives|czech republic|dominican republic|democratic republic|republic of|central african|solomon islands|marshall islands|seychelles|comoros|great (wall|pyramid|barrier|sphinx)|soviet|white house|pentagon$|colosseum|louvre|acropolis|parthenon|alamo|kremlin|shard|space needle|taj mahal|alhambra|alps|himalaya|andes)/i;
const THE_END = /\b(tower|bridge|building|museum|monument|memorial|pyramid|pyramids|canal|dam|arch|wall|desert|sea|ocean|gate|war|wars|revolution|islands|center|library|gallery|accords|plague|pandemic|disaster|crisis|massacre)$/i;
const NO_THE = /^(tower bridge|london|saint |st\.? |westminster|buckingham|notre|big ben|trump|wembley|madison|rockefeller|one world|lincoln center|world war|old trafford|camp nou|burj|niagara|victoria falls|angel falls|taipei|d-day|operation|hurricane|apollo|watergate|brexit|covid|stonehenge|machu|hagia|willis|jeddah|cologne|lotte|canary|windsor)/i;
const ROLES = '(president|prime minister|king|queen|monarch|emperor|chancellor|leader|head of state|head of government|ruler|premier|governor|mayor|pm)';
const SAME = { president: /president/i, 'prime minister': /prime minister|premier|taoiseach|minister.president/i, pm: /prime minister|taoiseach/i, premier: /premier|prime minister/i, king: /king|monarch/i, queen: /queen|monarch/i, monarch: /king|queen|monarch|emperor|emir|sultan|grand duke|prince/i, emperor: /emperor/i, chancellor: /chancellor/i };
const NOUN = { film: 'film', series: 'series', book: 'book', song: 'song', album: 'album', painting: 'painting', game: 'game' };
const SIDE = { left: 1, right: 2 };

const LEAD = /^(?:(?:hey|hi|ok|okay|yo|hello|so|um|uh|well|and|but|now|please|jarvis|alright|right|quick question|just|actually)\s+|(?:can|could|would|will) you (?:please )?(?:tell me|look up|check|find out|explain)\s+(?:about\s+)?|(?:please )?(?:tell me|let me know|look up|find out)\s+(?:about\s+)?|do you (?:happen to )?know\s+|(?:i )?(?:wonder|was wondering|want to know|need to know|would like to know|d like to know|wanna know|forgot|forget)\s+|(?:any idea|you know|guess)\s+|(?:im )?curious\s+)+/;
const TAIL = /\s+(?:please|jarvis|again|exactly|anyway|by the way|btw|thanks|thank you|do you know|off the top of your head|you know|roughly|approximately|actually|or so|though|would you say)$/;
// Words of his own life: the book keeps out.
const OWN = /\b(?:my|our|ours|your|yours|you|i|im|ive|we|me|mine|myself|remind|reminder|this|that|these|those|it|its|todays?|tonight|tomorrow|yesterday|nq|trade|trades|trading|account|accounts|balance|eval|payout)\b/;

export function createBook({ load, now } = {}) {
  const today = () => { const d = now ? now() : new Date(); return d instanceof Date ? d : new Date(d); };
  const get = load || (async (name) => {
    const r = await fetch(new URL(`./book/${name}.json`, import.meta.url));
    if (!r.ok) throw new Error(`book ${name}: ${r.status}`);
    return r.json();
  });
  const open = {};                      // file -> promise of the opened file
  const shelf = {};                     // file -> { data, index, tails, firsts, kinds }

  function file(name) {
    if (!open[name]) {
      open[name] = Promise.resolve(get(name)).then((data) => (shelf[name] = shelve(data)));
      open[name].catch(() => { delete open[name]; });
    }
    return open[name];
  }
  async function opened(kinds) { for (const f of new Set(kinds.map((k) => HOME[k]))) await file(f); }

  function shelve(data) {
    const index = new Map(), tails = new Map(), firsts = new Map(), kinds = {};
    const put = (map, key, item) => { if (!key) return; const l = map.get(key); if (l) l.push(item); else map.set(key, [item]); };
    for (const kind of Object.keys(data.kinds)) {
      const t = data.kinds[kind], at = {};
      t.f.forEach((f, i) => { at[f.replace('@', '')] = i; });
      kinds[kind] = t.r.map((r) => ({ kind, r, t, e: null, s: r[at.s] || 1 }));
      for (const row of kinds[kind]) {
        const label = canon(row.r[at.n]);
        put(index, label, [row, 1]);
        for (const k of row.r[at.al] || []) { const c = canon(k); if (c !== label) put(index, c, [row, 0.8]); }
        if (kind !== 'person') continue;
        const w = label.split(' ');
        if (w.length < 2) continue;
        put(firsts, w[0], row);
        for (let i = 1; i < w.length && i < 4; i++) { const tail = w.slice(-i).join(' '); if (!/^(\d+|jr|sr)$/.test(tail) && w[w.length - i - 1] !== 'of') put(tails, tail, [row, 0.6]); }
      }
    }
    return { data, index, tails, firsts, kinds };
  }

  function entry(row) {
    if (row.e) return row.e;
    const e = { kind: row.kind }, pool = shelf[HOME[row.kind]].data.pool || [];
    row.t.f.forEach((f, i) => {
      let v = row.r[i];
      if (v === undefined || v === 0 || v === '') return;
      if (f.endsWith('@')) v = Array.isArray(v) ? v.map((x) => pool[x]) : pool[v];
      e[f.replace('@', '')] = v;
    });
    row.e = e;
    return e;
  }
  const rowsOf = (kind) => ((shelf[HOME[kind]] || { kinds: {} }).kinds[kind] || []).map(entry);
  const whole = (kind) => rowsOf(kind).filter((r) => !r.part);        // England is not ranked beside the United Kingdom
  const lists = (f) => shelf[f].data.lists || {};
  function asOf(f) { const d = shelf[f].data.read.split('-').map(Number); return `${MONTHS[d[1] - 1]} ${d[2]}, ${d[0]}`; }

  function hits(text, kinds, tails) {
    const got = new Map();
    for (const f of new Set(kinds.map((k) => HOME[k]))) {
      if (!shelf[f]) continue;
      for (const [row, w] of (tails ? shelf[f].tails : shelf[f].index).get(text) || []) {
        if (kinds.indexOf(row.kind) < 0) continue;
        if (!(got.get(row) >= row.s * w)) got.set(row, row.s * w);
      }
    }
    return [...got].map(([row, score]) => ({ row, score })).sort((p, q) => q.score - p.score || (q.row.kind === 'country') - (p.row.kind === 'country'));
  }

  // The one thing a name means among these kinds; unsure when two are about equally well known; null when there is none.
  async function pick(raw, kinds, { pair = false, min = 0, margin = 1.35 } = {}) {
    await opened(kinds);
    const text = canon(raw);
    if (!text) return null;
    if (NOT_MEANT.test(text)) return null;
    const office = text === 'prince' && plain(raw) === 'prince' ? false : OFFICE.test(text);
    if (kinds.indexOf('person') >= 0 && office) { const o = await officer(text); if (o) return { e: o, x: 0.9 }; }
    const tries = [[text, kinds]];
    for (const [re, ks] of HINTS) {
      const m = re.exec(text);
      if (m) { const k = ks.filter((x) => kinds.indexOf(x) >= 0); if (k.length) tries.push([canon(m[1]), k, true]); }
    }
    if (/[a-z]s$/.test(text) && text.length > 3) {
      tries.push([text.slice(0, -1), kinds]);
      if (/es$/.test(text)) tries.push([text.slice(0, -2), kinds]);
      if (/ies$/.test(text)) tries.push([text.slice(0, -3) + 'y', kinds]);
      if (/wolves$/.test(text)) tries.push([text.slice(0, -3) + 'f', kinds]);
    }
    for (let [t, ks, hinted] of tries) {
      if (!pair && !hinted && GIVEN.has(t)) ks = ks.filter((x) => x !== 'person');
      if (office || (t !== text && OFFICE.test(t))) ks = ks.filter((x) => x !== 'person');
      let h = hits(t, ks), tail = false;
      if (!h.length && ks.indexOf('person') >= 0 && !/^the /.test(plain(raw))) {
        h = hits(t, ['person'], true);
        tail = true;
        const first = shelf.people.firsts.get(t) || [];
        if (h.length && !pair && !hinted && (first.length > 2 || h[0].row.s < 70 || t.length < 3)) return null;      // "jordan" may be a friend
      }
      if (!h.length) continue;
      const top = h[0], next = h.find((z, i) => i && !(z.row.r[0] && z.row.t.f[0] === 'q' && top.row.t.f[0] === 'q' && z.row.r[0] === top.row.r[0]));   // Japan the country and Japan the islands are one
      if (top.score < min) return null;
      const e = entry(top.row), other = next ? entry(next.row) : null;
      if (next && top.score < next.score * (tail ? 1.5 : margin)) return { e, other, unsure: true };
      const twin = !!(other && next.score * 3.5 > top.score);
      return { e, other: twin ? other : null, twin, x: tail ? 0.8 : twin ? 0.85 : 0.95, article: /^the /.test(plain(raw)) };
    }
    return null;
  }
  // "the president of france", "the pope": the person who holds the office in the table of countries
  async function officer(text) {
    const m = /^(?:current )?(president|prime minister|king|queen|chancellor|emperor|monarch|pope)(?: (?:of|in) (.+))?$/.exec(text);
    if (!m) return null;
    const land = m[2] || { president: 'united states', pope: 'vatican city' }[m[1]];
    const c = land && await sure(land, ['country']);
    if (!c) return null;
    const hit = [[c.e.hor, c.e.ho], [c.e.hgr, c.e.hg]].find((x) => x[0] && x[1] && (SAME[m[1]] || /pope/i).test(x[0]));
    const row = hit && hits(canon(hit[1]), ['person'])[0], e = row && entry(row.row);
    return e && !e.e && !(m[1] === 'queen' && e.x !== 1) && !(m[1] === 'king' && e.x !== 2) ? e : null;
  }
  const sure = async (raw, kinds, opt) => { const p = await pick(raw, kinds, opt); return p && !p.unsure ? p : null; };

  // ---------------------------------------------------------------- saying a name

  const the1 = (c) => THE.test(c || '') ? 'the ' + c : c;
  function nm(p) {
    const e = p.e || p, n = e.n;
    if (e.kind === 'person' || NOUN[e.kind]) return n;
    if (e.kind === 'team' && e.sp === 'soccer') return n.replace(/ (?:FC|CF)$/, '');
    if (/^the /i.test(n)) return 'the ' + n.slice(4);
    if (e.kind === 'animal' || (e.kind === 'lake' && / sea$/i.test(n)) || (e.kind === 'event' && /(attacks|landings|trials|games)$/i.test(n)) || n === 'Wright brothers') return 'the ' + n;
    if (['river', 'desert', 'sea', 'team'].indexOf(e.kind) >= 0 || THE.test(n)) return 'the ' + n;
    if (['building', 'event', 'invention'].indexOf(e.kind) >= 0 && !NO_THE.test(n) && (p.article || THE_END.test(n))) return 'the ' + n;
    if (e.kind === 'planet' && /^(moon|sun)$/i.test(n)) return 'the ' + n;
    return n;
  }
  const Nm = (p) => cap(nm(p));
  const PRON = (e) => e.x === 1 ? 'she' : e.x === 2 ? 'he' : 'they';
  const he = (e, verb) => { const p = PRON(e), many = p === 'they'; return `${cap(p)} ${verb === 'is' ? (many ? 'are' : 'is') : verb === 'was' ? (many ? 'were' : 'was') : verb}`; };
  const clean = (d) => String(d || '').replace(/\s*\([^)]*\)/g, '').replace(/;.*$/, '').trim();
  function descr(e) {
    const d = clean(e.d);
    if (!d || /^(the|an|a) /i.test(d)) return d;
    return /^(\d+(st|nd|rd|th)\b|first |king of|queen of|pope |emperor of|founder of|president of|prime minister of|capital|largest|current|longest|highest|tallest)/i.test(d) ? 'the ' + d : aAn(d);
  }
  // when two share the name, say which one is meant
  function which(p) {
    const e = p.e;
    if (!p.twin) return Nm(p);
    if (e.kind === 'person' && e.d) return `${Nm(p)}, the ${clean(e.d).replace(/^(the|an|a) /i, '')},`;
    if (e.kind === 'state') return `${Nm(p)}, the state,`;
    if (e.kind === 'country') return `${Nm(p)}, the country,`;
    if (e.kind === 'city') return `${Nm(p)}, the city in ${whereLine(e)},`;
    return Nm(p);
  }
  const mid = (p) => which(p).replace(/^The /, 'the ').replace(/,$/, '');
  const workMid = (p) => { const e = p.e || p, y = e.kind === 'series' ? e.b : e.y; return `the ${y ? year(y) + ' ' : ''}${NOUN[e.kind]} ${e.n}`; };
  const work = (p) => { const e = p.e || p; return `${e.n}${e.y ? `, the ${year(e.y)} ${NOUN[e.kind]},` : ''}`; };

  // ---------------------------------------------------------------- replies and pieces of detail

  function reply(p, text, more) {
    const ps = Array.isArray(p) ? p : [p], first = ps[0].e || ps[0];
    const full = [text, more].filter(Boolean).map((t) => cap(t.trim())).join(' ').replace(/\s+/g, ' ').replace(/\.\./g, '.').replace(/,\./g, '.').replace(/!/g, '').replace(/ \u2013 /g, ', ').replace(/\u2013/g, '-');
    return {
      text: full, say: full, from: ps.some((q) => (q.e || q).k || q.k) ? 'General knowledge, not looked up' : `World book on this phone, mostly Wikidata, ${asOf(HOME[first.kind])}`,
      links: ps.filter((q) => (q.e || q).q).slice(0, 2).map((q) => ({ href: `https://www.wikidata.org/wiki/Q${(q.e || q).q}`, label: (q.e || q).n })),
      kind: 'book', x: Math.min(...ps.map((q) => q.x || 0.9)), subject: first.n,
    };
  }
  const nowDay = () => { const d = today(); return d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate(); };
  const living = (e) => !e.e && e.b !== undefined && today().getFullYear() - ynum(e.b) < 112;
  const bornLine = (e) => e.b ? `${he(e, 'was')} born ${onDay(e.b)}${e.bp ? `, in ${e.bp}` : ''}.` : '';
  function age(e) {
    if (e.b === undefined) return null;
    if (e.e !== undefined) { const a = between(e.b, e.e); return a && a.n > 0 && a.n < 123 ? { t: (a.sure ? '' : 'about ') + a.n, dead: true } : null; }
    if (!living(e)) return null;
    const a = between(e.b, nowDay());
    return a && a.n >= 0 ? { t: (a.sure ? '' : 'about ') + a.n } : null;
  }
  const popLine = (e) => e.pop ? `About ${big(e.pop)} people live there${e.popy ? ` (${e.popy})` : ''}.` : '';
  function whereLine(e) {
    if (e.n === 'Greenland') return 'the Kingdom of Denmark, in North America';
    const c = arr(e.c).map(the1), st = arr(e.st);
    if (e.kind === 'city') return st[0] ? `${st[0]}` : c[0] || '';
    if (e.city && e.city !== e.n) return `${e.city}${st[0] && st[0] !== e.city ? `, ${st[0]}` : c[0] && e.city !== 'Washington, D.C.' && arr(e.c)[0] !== e.city ? `, ${c[0]}` : ''}`;
    if (st.length && c.length === 1) return list(st);
    return c.length > 4 ? `${c.length} countries, among them ${list(c.slice(0, 3))}` : list(c);
  }
  const mouthOf = (e) => (/sea|ocean|gulf|bay|river|estuary|nile|amazon|channel|danube|mississippi|rhine/i.test(e.mouth) && !/^(hudson|lake)/i.test(e.mouth) ? 'the ' : '') + e.mouth;
  function riverMore(e) {
    return e.c ? `It runs through ${whereLine(e)}${e.mouth ? ` and ends in ${mouthOf(e)}` : ''}.` : e.mouth ? `It ends in ${mouthOf(e)}.` : '';
  }
  function buildingMore(e) {
    const w = whereLine(e), y = e.y !== undefined ? year(e.y) : '';
    return w && y ? `It stands in ${w} and dates from ${y}.` : w ? `It stands in ${w}.` : y ? `It dates from ${y}.` : '';
  }
  function mountainMore(e) { const w = whereLine(e); return e.n === 'Mount Everest' ? `It is the highest mountain in the world${w ? `, in ${w}` : ''}.` : w ? `It is in ${w}.` : ''; }
  const cityOf = (e, name) => rowsOf('city').find((r) => r.n === name && (e.kind === 'state' ? arr(r.st)[0] === e.n : r.c === e.n));
  const atMuseum = (a) => (/^(louvre|national museum|uffizi|hermitage|prado|rijks|museum of|metropolitan|national gallery|art institute|british|vatican|van gogh museum|galleria|gallerie|mauritshuis|smithsonian|kunsthist|orsay|mus[eé]e)/i.test(a) && !/^national gallery of (victoria)/i.test(a) ? 'the ' : '') + a;

  // ---------------------------------------------------------------- the rules: what can be asked

  const R = [];
  const rule = (name, re, run, soft) => { R.push({ name, re, run, soft }); };
  // One named thing: sentences with an X in them. fn gets the thing and gives a reply, or nothing when the fact is missing.
  function one(name, kinds, phrases, fn, opt = {}) {
    for (const ph of phrases) {
      rule(name, new RegExp('^(?:' + ph.replace(/\bX\b/g, '(.+?)') + ')$'), async (m) => {
        const p = await pick(m.slice(1).find((x) => x !== undefined), kinds, opt);
        if (!p) return undefined;
        if (p.unsure && !opt.both) return null;
        return fn(p, m) || null;
      }, opt.soft);
    }
  }
  const IS = '(?:is|are|was|were)', THEA = '(?:a |an |the )?', soft = { soft: true };

  // ------------------------------------------------ people

  one('height', ['person', 'building', 'mountain', 'waterfall', 'city'], [`how (?:tall|high) ${IS} X`, 'what (?:is|was) the height of X', 'what (?:is|was) X height', 'what height is X', 'how (?:tall|high) is X in feet', 'how (?:tall|high) does X stand', 'X height', 'how many feet tall is X'], (p) => {
    const e = p.e;
    if (e.kind === 'city') return elevation(p);
    if (e.kind === 'mountain') return e.el && reply(p, `${Nm(p)} is ${feet(e.el)} feet high (${comma(e.el)} meters).`, mountainMore(e));
    if (!e.h) return null;
    if (e.kind === 'person') return reply(p, `${which(p)} ${e.e ? 'was' : 'is'} ${tall(e.h)} tall (${Math.round(e.h)} cm).`, e.d && !p.twin ? `${he(e, e.e ? 'was' : 'is')} ${descr(e)}.` : '');
    return reply(p, `${Nm(p)} is ${feet(e.h)} feet ${e.kind === 'waterfall' ? 'high' : 'tall'} (${comma(e.h)} meters).`, e.kind === 'waterfall' ? (e.c ? `It is in ${whereLine(e)}.` : '') : buildingMore(e));
  }, soft);
  const elevation = (p) => p.e.el && reply(p, `${Nm(p)} is about ${feet(p.e.el)} feet above sea level (${comma(p.e.el)} meters).`, p.e.kind === 'mountain' ? mountainMore(p.e) : popLine(p.e));
  one('elevation', ['city', 'mountain'], ['what is the (?:elevation|altitude) (?:of|in) X', 'how (?:high|far) above sea level is X', 'how (?:high|far) is X above sea level', 'what is X (?:elevation|altitude)', 'what elevation is X'], elevation);

  const WASIF = 'when (?:he|she|they) (?:died|was killed|passed away|passed|was assassinated|got killed|were killed)';
  one('deathage', ['person'], [`how old was X ${WASIF}`, 'how old was X at (?:his|her|their|the time of his|the time of her) death', `(?:at )?what age (?:did X die|was X ${WASIF})`, 'how old was X when X died'], (p) => {
    const e = p.e, a = age(e);
    if (!e.e) return living(e) && a ? reply(p, `${which(p)} is still alive, as of ${asOf('people')}, at ${a.t}.`, bornLine(e)) : null;
    return a && reply(p, `${which(p)} was ${a.t}. ${he(e, 'died')} ${onDay(e.e)}.`, bornLine(e));
  });
  one('age', ['person', 'building', 'company', 'university', 'team'], [`how old ${IS} X`, 'what is X age', 'what age is X', 'what is the age of X', 'how old is X (?:now|today|right now)', 'how many years old is X', 'how old would X be(?: today| now)?'], (p, m) => {
    const e = p.e;
    if (e.kind !== 'person') {
      const y = ynum(e.y), n = y === null ? 0 : today().getFullYear() - y - (y < 0 ? 1 : 0);
      return n > 0 && reply(p, `${Nm(p)} ${e.kind === 'team' ? 'are' : 'is'} about ${comma(n)} years old${e.kind === 'building' ? '' : `, founded in ${year(e.y)}`}.`, e.kind === 'building' ? buildingMore(e) : e.f ? `${list(e.f.slice(0, 4))} founded it.` : '');
    }
    const a = age(e);
    if (!a) return null;
    if (/would/.test(m[0]) && a.dead) { const t = between(e.b, nowDay()); return t.n < 200 && reply(p, `${which(p)} would be ${t.sure ? '' : 'about '}${t.n} today.`, `${he(e, 'died')} ${onDay(e.e)}, at ${a.t}.`); }
    return a.dead ? reply(p, `${which(p)} died ${onDay(e.e)}, at ${a.t}.`, bornLine(e)) : reply(p, `${which(p)} is ${a.t}.`, bornLine(e));
  });
  one('born', ['person'], ['when was X born', '(?:in )?what year was X born(?: in)?', 'when is X birthday', 'when is the birthday of X', 'what is X birthday', 'what (?:day|date) was X born(?: on)?', 'what is the birthday of X', 'what is X (?:date of birth|birth ?date)', 'what day is X birthday', 'X birthday'], (p) => {
    const e = p.e, a = age(e);
    return e.b !== undefined && reply(p, `${which(p)} was born ${onDay(e.b)}${e.bp ? `, in ${e.bp}` : ''}.`, a && !a.dead ? `${he(e, 'is')} ${a.t}.` : e.e ? `${he(e, 'died')} ${onDay(e.e)}.` : '');
  });
  one('bornwhere', ['person'], ['where was X born', '(?:in )?what (?:city|country|town|state) was X born(?: in)?', 'what is X birthplace', 'where is X birthplace', '(?:where|what (?:country|city|state)) (?:is|was) X (?:originally )?from', 'where (?:does|did) X come from', 'what country does X come from', 'what nationality (?:is|was) X', 'what (?:is|was) X nationality'], (p, m) => {
    const e = p.e;
    if (/nationality/.test(m[0])) return e.c && reply(p, `${which(p)} ${e.e ? 'was' : 'is'} a citizen of ${the1(e.c)}.`, bornLine(e));
    return e.bp && reply(p, `${which(p)} was born in ${e.bp}${e.b !== undefined ? `, ${onDay(e.b)}` : ''}.`, !e.c || e.bp.indexOf(e.c) >= 0 ? '' : `${he(e, e.e ? 'was' : 'is')} a citizen of ${the1(e.c)}.`);
  }, soft);
  one('died', ['person'], ['(?:when|what day|what date) did X (?:die|pass away|pass|get killed)', '(?:in )?what year did X (?:die|pass away)(?: in)?', 'when was X (?:killed|assassinated|murdered|death)', 'what year was X (?:killed|assassinated|murdered)'], (p) => {
    const e = p.e, a = age(e);
    if (!e.e) return living(e) && a ? reply(p, `${which(p)} is still alive, as of ${asOf('people')}, at ${a.t}.`, bornLine(e)) : null;
    return reply(p, `${which(p)} died ${onDay(e.e)}${a ? `, at ${a.t}` : ''}.`, bornLine(e));
  });
  one('alive', ['person'], ['is X (?:still )?(?:alive|living|around)(?: today| anymore)?', 'is X (?:dead|deceased)(?: yet| now)?', '(?:did|has) X (?:die|died|pass away|passed away)(?: yet)?', 'is X (?:dead or alive|alive or dead)'], (p, m) => {
    const e = p.e, a = age(e), dead = /\b(dead|deceased|die|died|pass|passed)\b/.test(m[0]) && !/alive/.test(m[0]);
    if (e.e) return reply(p, `${dead ? 'Yes' : 'No'}, ${which(p)} died ${onDay(e.e)}${a ? `, at ${a.t}` : ''}.`, '');
    return living(e) && a ? reply(p, `${dead ? 'No' : 'Yes'}, ${which(p)} is alive as of ${asOf('people')}, at ${a.t}.`, bornLine(e)) : null;
  });

  const spouses = (e) => (e.sp || []).map(([n, b, z]) => ({ n, b: b || undefined, z: z || undefined }));
  rule('weddedto', /^(?:is|was) (.+) married to (.+)$/, async (m) => {
    const A = await sure(m[1], ['person'], { pair: true }), B = A && await sure(m[2], ['person'], { pair: true });
    if (!A || !B) return undefined;
    const s = spouses(A.e).find((x) => canon(x.n) === canon(B.e.n)) || spouses(B.e).find((x) => canon(x.n) === canon(A.e.n));
    if (!s) return null;
    if (s.z || A.e.e || B.e.e) return reply([A, B], `${/^was/.test(m[0]) ? 'Yes' : 'Not now'}: ${A.e.n} and ${B.e.n} were married${s.b ? ` from ${year(s.b)}` : ''}${s.z ? ` until ${year(s.z)}` : ''}.`, '');
    return reply([A, B], `Yes, ${A.e.n} and ${B.e.n} are married${s.b ? `, since ${year(s.b)}` : ''}.`, `That is as of ${asOf('people')}.`);
  });
  one('spouse', ['person'], [`who ${IS} X (?:married to|(?:current )?(?:wife|husband|spouse|wives|husbands|spouses)(?: name)?)`, 'who is married to X', 'who did X marry', '(?:what is|who is) the (?:name of the )?(?:wife|husband|spouse) of X', 'what is X (?:wife|husband|spouse)s? name', '(?:is|was) X (?:still )?married', 'does X have a (?:wife|husband)', 'did X have a (?:wife|husband)', 'who has X been married to'], (p, m) => {
    const e = p.e, all = spouses(e), cur = all.filter((s) => !s.z || (e.e && Math.abs(ynum(s.z) - ynum(e.e)) < 1));
    if (!all.length) return null;
    const yes = /^(is|does|was|did)/.test(m[0]) ? 'Yes, ' : '', were = `${which(p)} was married to ${list([...new Set(all.map((s) => s.n))])}.`;
    if (cur.length !== 1) {
      if (/wives|husbands|been|^who was|^who did/.test(m[0]) || (e.e && /^(was|did)/.test(m[0]))) return reply(p, yes + were, '');
      const last = all[all.length - 1];
      return !cur.length && !e.e && last.z ? reply(p, `${which(p)} was last married to ${last.n}, until ${year(last.z)}.`, `That is as of ${asOf('people')}.`) : null;
    }
    const s = cur[0], old = [...new Set(all.filter((o) => o.n !== s.n).map((o) => o.n))];
    return reply(p, `${yes}${which(p)} ${e.e ? 'was' : 'is'} married to ${s.n}${s.b ? `, ${e.e ? 'from' : 'since'} ${year(s.b)}` : ''}.`, old.length ? `${e.e ? 'Other marriages' : 'Before that'}: ${list(old)}.` : e.e ? '' : `That is as of ${asOf('people')}.`);
  });
  one('wedwhen', ['person'], ['when did X (?:get married|marry)', 'what year did X (?:get married|marry)'], (p) => {
    const all = spouses(p.e);
    return all.length === 1 && all[0].b && reply(p, `${which(p)} married ${all[0].n} ${onDay(all[0].b)}.`, '');
  });
  one('children', ['person'], ['how many (?:kids|children) (?:does|did) X have', 'how many (?:kids|children) has X got', '(?:does|did) X have (?:any )?(?:kids|children)'], (p, m) => {
    const e = p.e;
    return e.ch && reply(p, `${/^(does|did)/.test(m[0]) ? 'Yes, ' : ''}${which(p)} ${e.e ? 'had' : 'has'} ${e.ch === 1 ? 'one child' : `${e.ch} children`}.`, e.e ? '' : `That is as of ${asOf('people')}.`);
  });
  one('realname', ['person'], ['what (?:is|was) X (?:real|birth|full|actual|given) name', 'what (?:is|was) the (?:real|birth|full) name of X'], (p) => p.e.rn && reply(p, `${which(p)} was born ${p.e.rn}.`, bornLine(p.e)));
  one('job', ['person'], ['what (?:does|did) X do(?: for a living| for work)?', 'what (?:is|was) X (?:job|occupation|profession)'], (p) => {
    const e = p.e;
    return (e.d || e.occ) && reply(p, `${which(p)} ${e.e ? 'was' : 'is'} ${e.d ? descr(e) : aAn(list(e.occ.slice(0, 3)))}.`, e.w ? `Known for ${list(e.w.slice(0, 3))}.` : bornLine(e));
  }, soft);
  one('known', ['person'], [`what ${IS} X (?:best |most )?(?:known|famous|renowned) for`, `why ${IS} X (?:so )?(?:famous|known|important)`, 'what did X become famous for', 'what made X famous'], (p) => {
    const e = p.e;
    if (e.w) return reply(p, `${Nm(p)} is known for ${list(e.w.slice(0, 3))}.`, e.d ? `${he(e, e.e ? 'was' : 'is')} ${descr(e)}.` : '');
    return e.d && reply(p, `${Nm(p)} is known as ${descr(e)}.`, bornLine(e));
  });

  // ------------------------------------------------ who leads what

  function lead(p, role) {
    const e = p.e, on = asOf('places');
    if (e.kind === 'state') return /governor|leader/.test(role) && e.gov && reply(p, `${e.gov} is the governor of ${nm(p)}, as of ${on}.`, `The state capital is ${e.cap}.`);
    if (e.kind === 'city') return /mayor|leader/.test(role) && e.may && reply(p, `${e.may} is the mayor of ${nm(p)}, as of ${on}.`, popLine(e));
    const h = [[e.hor, e.ho], [e.hgr, e.hg]].filter((x) => x[1]);
    if (!h.length || /governor|mayor/.test(role)) return null;
    const short = (r) => String(r || '').replace(/ (of|and) .*$/i, '').replace(/^(Federal|State) /, '').toLowerCase();
    const title = (x) => x[0] ? `${x[1]} is the ${short(x[0])}.` : '';
    if (/leader|ruler/.test(role)) {
      if (h.length === 1 || h[0][1] === h[1][1]) return reply(p, `${h[0][1]} leads ${nm(p)}${h[0][0] ? ` as ${short(h[0][0])}` : ''}, as of ${on}.`, '');
      return reply(p, `${h[1][1]} leads the government of ${nm(p)}${h[1][0] ? ` as ${short(h[1][0])}` : ''}, as of ${on}.`, title(h[0]) || `The head of state is ${h[0][1]}.`);
    }
    if (role === 'head of state') return e.ho && reply(p, `${e.ho} is the head of state of ${nm(p)}, as of ${on}.`, '');
    if (role === 'head of government') return e.hg && reply(p, `${e.hg} is the head of government of ${nm(p)}, as of ${on}.`, '');
    const hit = h.find((x) => x[0] && SAME[role].test(x[0]) && !/vice|lord president|queens? consort/i.test(x[0]));
    if (!hit) return null;
    if (role === 'king' || role === 'queen') {
      // a monarch is a king or a queen: only when the name itself tells
      const person = shelf.people && rowsOf('person').find((r) => r.n === hit[1]);
      if (/monarch/i.test(hit[0]) && !(person && person.x === (role === 'queen' ? 1 : 2))) return null;
    }
    const other = h.find((x) => x[1] !== hit[1]);
    return reply(p, `${hit[1].replace(/ of [A-Z][a-z]+$/, '')} is the ${/monarch/i.test(hit[0]) ? role : short(hit[0])} of ${nm(p)}, as of ${on}.`, other ? title(other) : '');
  }
  for (const re of [new RegExp(`^(?:who is|what is the name of) (?:the )?(?:current )?${ROLES} (?:of|in) (.+?)(?: now| right now| today| currently)?$`), new RegExp(`^who is ()(.+) (?:current )?${ROLES}(?: now| right now| today)?$`)]) {
    rule('leader', re, async (m) => {
      const role = m[1] || m[3], kinds = role === 'mayor' ? ['city'] : role === 'governor' ? ['state'] : ['country'];
      const p = await pick(m[2], kinds);
      if (!p) return undefined;
      if (/king|queen/.test(role)) await file('people');
      return p.unsure ? null : lead(p, role) || null;
    });
  }
  one('leader', ['country'], ['who (?:runs|rules|leads|governs) X', 'who is in charge of X'], (p) => lead(p, 'leader'), soft);
  rule('thepresident', /^who is (?:the )?(?:current )?(?:us |american )?president(?: (?:right )?now| today| currently)?$/, async () => {
    const p = await sure('united states', ['country']);
    return p && p.e.ho ? reply(p, `${p.e.ho} is the president of the United States, as of ${asOf('places')}.`, '') : null;
  });
  rule('pope', /^who is (?:the )?(?:current )?pope(?: (?:right )?now| today| currently)?$/, async () => {
    const p = await sure('vatican city', ['country']);
    return p && p.e.ho && /pope/i.test(p.e.hor || '') ? reply(p, `${/^pope /i.test(p.e.ho) ? p.e.ho : `Pope ${p.e.ho}`} is the pope, as of ${asOf('places')}.`, '') : null;
  });
  const presidents = () => lists('people').presidents || [];
  function president(row, text, more) {
    const [n, name, b, z] = row, e = rowsOf('person').find((r) => r.n === name) || { n: name, kind: 'person' }, again = presidents().find((r) => r[1] === name && r[0] !== n);
    const time = (r) => r[3] ? `from ${year(r[2])} to ${year(r[3])}` : `since ${spoken(r[2])}`;
    return reply({ e, x: 0.97 }, text || `${name} ${z ? 'was' : 'is'} the ${nth(n)} president of the United States, ${time(row)}.`, more !== undefined ? more : again ? `${he(e, 'was')} also the ${nth(again[0])}, ${time(again)}.` : text ? `${he(e, 'was')} the ${nth(n)} president, ${time(row)}.` : bornLine(e));
  }
  rule('nthpresident', /^who (?:was|is) (?:the )?(.+) president(?: of the (?:united states|us|usa|states|united states of america)| of america)?$/, async (m) => {
    await opened(['person']);
    const n = ordinal(m[1].replace(/^(?:us|american) /, ''));
    return n && presidents()[n - 1] ? president(presidents()[n - 1]) : undefined;
  });
  rule('presidentin', /^who was (?:the )?(?:us |american )?president(?: of the (?:united states|us|usa))? (?:in|during) (\d{4})$/, async (m) => {
    await opened(['person']);
    const y = Number(m[1]), P = presidents().filter((r) => ynum(r[2]) <= y && (!r[3] || ynum(r[3]) >= y));
    if (!P.length || P.length > 2) return null;
    if (P.length === 1) return president(P[0], `${P[0][1]} was president in ${y}.`);
    return president(P[0], `${P[0][1]} was president in ${y} until ${spoken(P[1][2])}, then ${P[1][1]}.`, '');
  });
  one('waspresident', ['person'], ['when was X president', 'what (?:number )?president (?:was|is) X', 'what years was X president', 'when did X become president', 'how long was X president', 'when was X in office'], (p) => { const r = presidents().find((x) => x[1] === p.e.n); return r && president(r); });
  rule('presnext', /^who (?:was|became|is) (?:the )?(?:us )?president (before|after) (.+)$/, async (m) => {
    const p = await sure(m[2], ['person'], { pair: true });
    if (!p) return undefined;
    const P = presidents(), rows = P.filter((r) => r[1] === p.e.n), r = rows.length === 1 && P[rows[0][0] - 1 + (m[1] === 'after' ? 1 : -1)];
    return r ? president(r, `${r[1]} was president ${m[1]} ${p.e.n}.`) : null;
  });

  // ------------------------------------------------ places

  const LANDS = ['country', 'state'];
  one('capital', LANDS, ['(?:what is |name |what was )?(?:the )?(?:state )?capital (?:city )?(?:of|in) X', '(?:what|which) city is the capital of X', '(?:what is )?X capital(?: city)?', 'where is the capital of X'], (p) => {
    const e = p.e;
    if (!e.cap) return null;
    const name = p.twin ? `${nm(p)}, the ${e.kind}` : nm(p);
    if (Array.isArray(e.cap)) return reply(p, `${list(e.cap)} are the capitals of ${name}.`, popLine(e).replace('there', `in ${nm(p)}`));
    const c = cityOf(e, e.cap), b = e.big && e.big !== e.cap && cityOf(e, e.big), bits = [];
    if (c && c.pop) bits.push(`about ${big(c.pop)} people live there${c.popy ? ` (${c.popy})` : ''}`);
    if (e.big && e.big !== e.cap) bits.push(`${e.big}, the biggest city, has ${b && b.pop ? big(b.pop) + (b.popy && !(c && c.popy === b.popy) ? ` (${b.popy})` : '') : 'more'}`);
    return reply(p, `${e.cap} is the capital of ${name}.`, bits.length ? cap(bits.join('; ')) + '.' : '');
  });
  rule('iscapital', /^is (.+?) (?:the )?capital (?:city )?of (.+)$/, async (m) => {
    const p = await sure(m[2], LANDS);
    if (!p) return undefined;
    const caps = arr(p.e.cap), c = await pick(m[1], ['city']), want = canon(m[1]);
    if (!caps.length || (!c && !caps.some((x) => canon(x) === want))) return null;
    const hit = caps.find((x) => canon(x) === want || (c && x === c.e.n));
    if (hit) return reply(p, `Yes, ${hit} is ${caps.length > 1 ? 'one of the capitals' : 'the capital'} of ${nm(p)}.`, '');
    return reply(p, `No, the capital of ${nm(p)} is ${list(caps)}.`, c && p.e.big === c.e.n ? `${c.e.n} is the biggest city.` : '');
  });
  one('capitalof', ['city'], ['(?:what|which) (?:country|state) is X the capital of', 'what is X (?:the )?capital of', 'X is the capital of what(?: country| state)?'], (p) => {
    for (const k of ['country', 'state']) {
      const c = rowsOf(k).find((r) => arr(r.cap).indexOf(p.e.n) >= 0 && (k === 'state' ? arr(p.e.st)[0] === r.n : p.e.c === r.n));
      if (c) return reply([p, { e: c }], `${p.e.n} is the capital of ${nm(c)}.`, popLine(p.e));
    }
    return null;
  });
  one('population', ['country', 'state', 'city', 'island', 'continent'], ['(?:what is )?(?:the )?population (?:of|in) X', 'how many (?:people|inhabitants|residents) (?:live|are|are there|there are|living) (?:in|on) X', 'how many (?:people|inhabitants|residents) does X have', '(?:what is )?X population', 'how (?:big|large) is the population of X', 'how big is X population', 'how populated is X', 'how many people in X', 'how many people live X'], (p) => {
    const e = p.e;
    if (!e.pop) return null;
    let more = '';
    if (e.kind === 'country' || e.kind === 'state') {
      const all = whole(e.kind).filter((r) => r.pop).sort((a, b) => b.pop - a.pop), i = all.indexOf(e) + 1;
      more = i && i === 1 ? `That makes it the most populated ${e.kind === 'state' ? 'US state' : 'country in the world'}.` : i && (e.kind === 'state' || i <= 60) ? `That is number ${i} among the ${e.kind === 'state' ? '50 states' : 'countries of the world'}.` : e.cap ? `The capital is ${list(arr(e.cap))}.` : '';
    } else if (e.kind === 'city' && e.c) more = `It is in ${whereLine(e)}.`;
    return reply(e.kp ? { ...p, k: 1 } : p, `About ${big(e.pop)} people live in ${mid(p)}${e.popy ? `${p.twin ? ',' : ''} (${e.popy})`.replace(/^, /, ', ') : ''}.`, more);
  });
  one('area', ['country', 'state', 'city', 'island', 'lake', 'desert', 'sea', 'continent', 'planet'], [`how (?:big|large|wide) ${IS} X`, 'what is the (?:area|size|land area|total area|diameter|surface area) of X', 'how many square miles (?:is|are in|does) X(?: have| cover)?', 'what is X (?:area|size|diameter)', 'how big in size is X'], (p) => {
    const e = p.e;
    if (e.kind === 'planet') return planetSize(p);
    if (e.kind === 'city') return e.pop && reply(p, `${which(p)} has about ${big(e.pop)} people${e.popy ? ` (${e.popy})` : ''}.`, `It is in ${whereLine(e)}.`);
    if (!e.area) return null;
    let more = e.c ? `It is in ${whereLine(e)}.` : '';
    if (e.kind === 'country' || e.kind === 'state') {
      const all = whole(e.kind).filter((r) => r.area).sort((a, b) => b.area - a.area), i = all.indexOf(e) + 1, tx = rowsOf('state').find((r) => r.n === 'Texas');
      more = i && i <= 10 ? `That makes it the ${i === 1 ? '' : nth(i) + ' '}biggest ${e.kind === 'state' ? 'US state' : 'country in the world'}.` : e.kind === 'country' && tx && tx.area ? (e.area > tx.area * 1.15 ? `That is about ${ratio(e.area / tx.area)} the size of Texas.` : e.area > tx.area / 1.15 ? 'That is about the size of Texas.' : `Texas is about ${ratio(tx.area / e.area)} as big.`) : popLine(e);
    }
    return reply(p, `${which(p)} covers about ${mi2(e.area)} square miles (${km2(e.area)} square kilometers).`, more);
  }, soft);
  const CASH = '(?:currency|money|kind of money|type of money|kind of currency)';
  one('currency', ['country'], ['(?:what is )?(?:the )?(?:official )?currency (?:of|in) X', `what ${CASH} (?:is used in|do they use in|do people use in|do you use in|does|do|did) X(?: use| have)?`, '(?:what is )?X currency'], (p) => p.e.cur && reply(p, `The ${list(arr(p.e.cur))} is the currency of ${nm(p)}.`.replace(/^(The .+ and .+) is the currency/, '$1 are the currencies'), p.e.cap ? `The capital is ${list(arr(p.e.cap))}.` : ''));
  one('language', ['country'], ['what languages? (?:do they|do people|do you|does everyone) speak in X', 'what languages? (?:is|are) (?:spoken|used) in X', 'what (?:is|are) the (?:official |main |national )?languages? (?:of|in|spoken in) X', 'what do (?:they|people) speak in X', 'what languages? (?:does|do) X speak', 'what (?:is|are) X (?:official |main )?languages?'], (p) => {
    const l = arr(p.e.lang);
    if (!l.length) return null;
    return reply(p, l.length === 1 ? `${l[0]} is the official language of ${nm(p)}.` : l.length > 5 ? `${Nm(p)} has ${l.length} official languages, among them ${list(l.slice(0, 4))}.` : `${list(l)} are the official languages of ${nm(p)}.`, popLine(p.e).replace('there', `in ${nm(p)}`));
  });
  function continents(e) {
    if (e.cont) return arr(e.cont);
    const out = new Set();
    for (const c of arr(e.c)) { const r = rowsOf('country').find((x) => x.n === c), k = r ? arr(r.cont) : []; if (k.length !== 1) return []; out.add(k[0]); }
    return [...out];
  }
  const ONLAND = ['country', 'city', 'mountain', 'river', 'desert', 'lake'];
  one('continent', ONLAND, ['(?:in |on )?(?:what|which) continent is X(?: in| on| part of| located in| located on)?', 'what continent does X belong to'], (p) => {
    const c = continents(p.e);
    return c.length && reply(p, `${Nm(p)} is in ${list(c)}.`, p.e.kind === 'country' ? (p.e.cap ? `The capital is ${list(arr(p.e.cap))}.` : '') : p.e.c ? `More exactly, in ${whereLine(p.e)}.` : '');
  });
  rule('incontinent', /^is (.+) (?:in|on|part of) (?:the continent of )?(europe|asia|africa|north america|south america|oceania|antarctica)$/, async (m) => {
    const p = await sure(m[1], ONLAND), c = p && continents(p.e);
    if (!p) return undefined;
    return c.length ? reply(p, `${c.some((x) => canon(x) === m[2]) ? 'Yes' : 'No'}, ${nm(p)} is in ${list(c)}.`, '') : null;
  });
  rule('incountry', /^is (.+) in (?:the )?(.+)$/, async (m) => {
    const B = await sure(m[2], LANDS), A = B && await sure(m[1], ['city', 'mountain', 'building', 'university', 'state']);
    if (!A || !B || A.twin) return undefined;
    const held = B.e.kind === 'state' ? arr(A.e.st) : arr(A.e.c);
    if (!held.length) return null;
    return reply([A, B], `${held.indexOf(B.e.n) >= 0 ? 'Yes' : 'No'}, ${nm(A)} is in ${held.indexOf(B.e.n) >= 0 && B.e.kind === 'country' && held.length > 1 ? list(held.map(the1)) : whereLine(A.e)}.`, '');
  }, true);
  one('lifeexp', ['country'], ['what is the (?:average )?life expectancy (?:in|of|for) X', 'how long do people (?:live in X|in X live)', 'what is X life expectancy'], (p) => p.e.life && reply(p, `Life expectancy in ${nm(p)} is about ${Math.round(p.e.life)} years${p.e.lifey ? ` (${p.e.lifey})` : ''}.`, popLine(p.e)));
  one('calling', ['country'], ['what is the (?:country|calling|dialing|phone|telephone|international) code (?:for|of|in) X', 'what is X (?:country|calling|dialing) code', 'how do (?:i|you) (?:call|dial) X'], (p) => p.e.call && reply(p, `${p.e.call.replace(/^\+?/, '+')} is the country code for ${nm(p)}.`, 'From a US phone dial 011 first, or just the plus sign on a cell phone.'));
  one('gdp', ['country'], ['what is (?:the )?gdp of X', 'what is X gdp', 'how big is the economy of X', 'how big is X economy'], (p) => p.e.gdp && reply(p.e.kg ? { ...p, k: 1 } : p, `The GDP of ${nm(p)} is about ${usd(p.e.gdp * 1e9)}${p.e.gdpy ? ` (${p.e.gdpy})` : ''}.`, popLine(p.e)));
  one('drive', ['country'], ['(?:what|which) side (?:of the (?:road|street) )?(?:do they|do people|do you) drive (?:on )?in X', 'do they drive on the (?:left|right) (?:side )?in X', '(?:what|which) side of the road does X drive on'], (p, m) => {
    const q = /on the (left|right) (?:side )?in/.exec(m[0]), side = p.e.dr === SIDE.left ? 'left' : 'right';
    return p.e.dr && reply(p, `${q ? (q[1] === side ? 'Yes, they' : 'No, they') : 'They'} drive on the ${side} in ${nm(p)}.`, '');
  });
  one('highest', LANDS, ['what is the highest (?:point|mountain|peak|elevation) (?:in|of|on) X', 'what is the (?:tallest|biggest) (?:mountain|peak) (?:in|of) X', 'what is X (?:highest|tallest) (?:mountain|point|peak)', '(?:tallest|highest) (?:mountain|peak|point) in X', 'what mountain is the (?:highest|tallest) in X'], (p) => {
    const e = p.e, mt = e.hp && rowsOf('mountain').find((r) => r.n === e.hp && r.el && arr(r.c).indexOf(e.kind === 'state' ? 'United States' : e.n) >= 0);
    return e.hp && reply(mt ? [{ e: mt }, p] : p, `${e.hp} is the highest point in ${nm(p)}${mt ? `, at ${feet(mt.el)} feet (${comma(mt.el)} meters)` : ''}.`, '');
  }, soft);
  one('neighbors', LANDS, ['(?:what|which|how many) (?:countries|country|states|nations) (?:border|borders|touch|surround|are next to|share a border with|are around) X', '(?:what|which|how many) (?:countries|states) (?:does|do) X (?:border|touch)', 'what are X neighbors', 'what (?:countries|states) are the neighbors of X', 'who (?:borders|are the neighbors of) X', 'what does X border', 'what (?:countries|states) is X next to'], (p) => {
    const e = p.e, nb = e.nb;
    if (!nb) return e.kind === 'country' && !e.part && e.n !== 'Cyprus' ? reply(p, `No country shares a land border with ${nm(p)}.`, arr(e.cont)[0] ? `It is in ${arr(e.cont)[0]}, with sea all around.` : '') : null;
    return reply(p, nb.length === 1 ? `${the1(nb[0])} is the only ${e.kind} that borders ${nm(p)}.` : `${list(nb.map(the1))} border ${nm(p)}.`, nb.length > 1 ? `That makes ${nb.length} neighbors.` : '');
  });
  rule('borders', /^(?:does|do|is) (.+) (?:border|touch|share a border with|next to) (.+)$/, async (m) => {
    for (const ks of [['country'], ['state']]) {
      const A = await sure(m[1], ks), B = A && await sure(m[2], ks);
      if (!A || !B || !A.e.nb || !B.e.nb) continue;
      if ([A, B].some((z) => z.e.n === 'France') && [A, B].some((z) => /^(?:Brazil|Suriname|Netherlands)$/.test(z.e.n))) return null;   // only far overseas
      const yes = A.e.nb.indexOf(B.e.n) >= 0 || B.e.nb.indexOf(A.e.n) >= 0;
      return reply([A, B], yes ? `Yes, ${nm(A)} and ${nm(B)} share a border.` : `No, ${nm(A)} and ${nm(B)} do not share a land border.`, '');
    }
    return undefined;
  });
  one('biggestcity', LANDS, ['what is the (?:biggest|largest|most populated|most populous) (?:city|town) (?:in|of) X', 'what is X (?:biggest|largest) city', 'what city in X has the most people', '(?:biggest|largest) city in X'], (p) => bigCity(p), soft);
  function bigCity(p) {
    const e = p.e, c = e.big && cityOf(e, e.big), caps = arr(e.cap);
    return e.big && reply(c ? [{ e: c }, p] : p, `${e.big} is the biggest city in ${mid(p)}${c && c.pop ? `, with about ${big(c.pop)} people` : ''}.`, caps.length ? (caps.indexOf(e.big) >= 0 ? 'It is also the capital.' : `The capital is ${list(caps)}.`) : '');
  }
  one('statejoined', ['state'], ['(?:when|what year) did X (?:become a state|get statehood|join the (?:union|united states|us|usa))', 'what number state is X', 'when was X admitted to the union'], (p) => p.e.ord && reply({ ...p, k: 1 }, `${Nm(p)} became a state ${onDay(p.e.join)}, the ${nth(p.e.ord)} to join.`, `The capital is ${p.e.cap}.`));
  one('nickname', ['state'], ['what is X (?:state )?nickname', 'what is the (?:state )?nickname (?:of|for) X', 'what is X known as', 'what do they call X'], (p) => p.e.nick && reply({ ...p, k: 1 }, `${Nm(p)} is called the ${p.e.nick}.`, `It joined the United States in ${year(p.e.join)}.`), soft);
  rule('whosnickname', /^what state is (?:called |known as |nicknamed )?(?:the )?(.+ state)$/, async (m) => {
    await opened(['state']);
    const s = rowsOf('state').find((r) => r.nick && canon(r.nick) === canon(m[1]));
    return s ? reply({ e: s, k: 1 }, `${s.n} is the ${s.nick}.`, `The capital is ${s.cap}.`) : null;
  });
  rule('stateno', /^what (?:was|is) the (.+) (?:us )?state(?: to join(?: the (?:union|united states|us))?)?$/, async (m) => {
    const n = m[1] === 'last' ? 50 : ordinal(m[1]);
    if (!n || n > 50) return undefined;
    await opened(['state']);
    const s = rowsOf('state').find((r) => r.ord === n);
    return s ? reply({ e: s, k: 1 }, `${s.n} was the ${nth(n)} state, ${onDay(s.join)}.`, `The capital is ${s.cap}.`) : null;
  });
  one('instate', ['city', 'university', 'building', 'mountain'], ['(?:in )?what state is X(?: in| located in)?'], (p) => p.e.st && reply(p, `${Nm(p)} is in ${list(arr(p.e.st))}.`, p.e.kind === 'city' ? popLine(p.e) : ''));
  one('flows', ['river'], ['what countries (?:does|do) X (?:flow|run|go|pass) through', 'where does X (?:flow|run|go|end|empty|start)(?: into)?', 'what does X (?:flow|empty|run) into'], (p, m) => {
    const e = p.e;
    if (/start$/.test(m[0])) return null;
    if (/into$|end$|empty$/.test(m[0])) return e.mouth && reply(p, `${Nm(p)} flows into ${mouthOf(e)}.`, e.len ? `It is about ${miles(round(e.len))} miles long.` : '');
    return e.c && reply(p, `${Nm(p)} runs through ${whereLine(e)}.`, e.len ? `It is about ${miles(round(e.len))} miles long.` : '');
  });
  const SPOTS = ['country', 'state', 'city', 'mountain', 'river', 'lake', 'island', 'desert', 'waterfall', 'building', 'university', 'painting', 'company', 'event'];
  one('where', SPOTS, [`where (?:in the world )?${IS} X(?: located| kept| at)?`, `(?:in )?what (?:country|city) ${IS} X(?: in| located in| based in)?`, 'where can (?:i|you) (?:find|see) X', 'where do you find X', 'what museum is X in', 'where did X (?:happen|take place)', 'what country does X belong to', 'what part of the world is X in'], (p, m) => {
    const e = p.e, city = /what city/.test(m[0]);
    if (p.twin && p.other.kind === e.kind && e.kind === 'city') p.twin = false;
    if (e.kind === 'painting') return e.at && reply(p, `${e.n} is in ${atMuseum(e.at)}.`, e.by ? `${list(e.by)} made it${e.y !== undefined ? ` in ${year(e.y)}` : ''}.` : '');
    if (e.kind === 'company') return hq(p);
    if (e.kind === 'event') return (e.at || e.c) && reply(p, `${Nm(p)} took place in ${list(arr(e.at || e.c).slice(0, 3).map(the1))}.`, e.b !== undefined ? `It was ${span(e)}.` : '');
    if (city && !e.city) return null;
    if (e.kind === 'state') return reply(p, `${Nm(p)} is one of the 50 US states.`, e.nb ? `It borders ${list(e.nb)}.` : '');
    if (e.kind === 'country') return e.cont && reply(p, `${Nm(p)} is in ${list(arr(e.cont))}.`, e.nb ? `It borders ${list(e.nb.slice(0, 6).map(the1))}${e.nb.length > 6 ? ' and others'.replace(' and', ', and') : ''}.` : '');
    const w = whereLine(e), land = /country/.test(m[0]) && e.c ? list(arr(e.c).map(the1)) : '';
    if (!w) return null;
    const more = e.kind === 'city' ? popLine(e) : e.kind === 'mountain' && e.el ? `It is ${feet(e.el)} feet high.` : e.kind === 'river' && e.len ? `It is about ${miles(round(e.len))} miles long.` : e.y !== undefined ? `It dates from ${year(e.y)}.` : e.area ? `It covers about ${mi2(e.area)} square miles.` : '';
    return reply(p, `${Nm(p)} is in ${land || (e.kind === 'city' && arr(e.st)[0] && e.c ? `${w}, in ${the1(e.c)}` : w)}.`, more);
  }, soft);
  one('deep', ['lake', 'sea'], [`how deep ${IS} X`, 'what is the depth of X', 'how deep does X go', 'what is the deepest (?:point|part) (?:of|in) X'], (p) => p.e.dep && reply(p, `${Nm(p)} is ${feet(p.e.dep)} feet deep at its deepest (${comma(p.e.dep)} meters).`, p.e.area ? `It covers about ${mi2(p.e.area)} square miles.` : ''), soft);
  one('length', ['river', 'building', 'film', 'event'], [`how long ${IS} X`, 'what is the (?:length|runtime|running time) of X', 'what is X length', 'how many miles long is X', 'how long (?:does|did) X (?:last|go on)'], (p, m) => {
    const e = p.e;
    if (e.kind === 'river') return e.len && reply(p, `${Nm(p)} is about ${miles(round(e.len))} miles long (${comma(round(e.len))} kilometers).`, riverMore(e));
    if (e.kind === 'building') return e.len && reply(p, `${Nm(p)} is ${e.len > 2000 ? miles(e.len / 1000) + ' miles' : feet(e.len) + ' feet'} long (${e.len > 20000 ? comma(round(e.len / 1000)) + ' kilometers' : comma(e.len) + ' meters'}).`, buildingMore(e));
    if (e.kind === 'film') { if (/^how long (?:is|was) the (?!(?:movie|film)\b)/.test(m[0]) && !/^the /i.test(e.n)) return null;
      const h = Math.floor((e.min || 0) / 60), mn = (e.min || 0) % 60;
      return e.min && reply(p, `${work(p)} runs ${[h ? `${h} hour${h > 1 ? 's' : ''}` : '', mn ? `${mn} minute${mn > 1 ? 's' : ''}` : ''].filter(Boolean).join(' and ')}.`, e.dir ? `${list(e.dir)} directed it.` : '');
    }
    const a = day(e.b), b = day(e.e);
    if (!a || !b) return null;
    let t = '';
    if (a[2] && b[2]) {
      const days = Math.round((Date.UTC(b[0], b[1] - 1, b[2]) - Date.UTC(a[0], a[1] - 1, a[2])) / 864e5) + 1;
      t = days < 2 ? 'one day' : days < 60 ? `${days} days` : days < 700 ? `about ${Math.round(days / 30.44)} months` : `about ${Math.round(days / 365.25)} years`;
    } else if (b[0] - a[0] > 1) t = `about ${b[0] - a[0] - (a[0] < 0 && b[0] > 0 ? 1 : 0)} years`;
    return t && reply(p, `${Nm(p)} lasted ${t}, from ${spoken(e.b)} to ${spoken(e.e)}.`, '');
  }, soft);
  const BUILT = '(?:built|finished|opened|completed|constructed|erected|made|created)';
  one('built', ['building'], [`when ${IS} X ${BUILT}`, `(?:in )?what year ${IS} X ${BUILT}(?: in)?`, '(?:when|what year) did X open', 'when did they build X'], (p) => p.e.y !== undefined && reply(p, `${Nm(p)} dates from ${year(p.e.y)}.`, p.e.arch ? `${list(p.e.arch.slice(0, 2))} designed it${whereLine(p.e) ? `; it stands in ${whereLine(p.e)}` : ''}.` : whereLine(p.e) ? `It stands in ${whereLine(p.e)}.` : ''), soft);
  one('architect', ['building'], ['who (?:designed|built|was the architect of|is the architect of|sculpted|made|created|constructed) X', 'who was X (?:designed|built|made) by'], (p) => p.e.arch && reply(p, `${list(p.e.arch.slice(0, 3))} designed ${nm(p)}.`, buildingMore(p.e)), soft);
  one('floors', ['building'], ['how many (?:floors|stories|storeys) (?:does|is|are in|are there in|in) X(?: have)?'], (p) => p.e.fl && reply(p, `${Nm(p)} has ${p.e.fl} floors.`, p.e.h ? `It is ${feet(p.e.h)} feet tall.` : ''));
  one('seats', ['building'], ['how many (?:people|fans|seats) (?:does|can|fit in) X(?: hold| seat| fit| have)?', 'what is the (?:seating )?capacity of X', 'what is X capacity'], (p) => p.e.seats && reply(p, `${Nm(p)} holds about ${comma(p.e.seats)} people.`, buildingMore(p.e)), soft);

  // ------------------------------------------------ works

  // two works of one name: give the better known first and name the other
  const both = { both: true, soft: true };
  function twins(p, line) {
    const a = line(p.e), b = p.other && p.other.kind === p.e.kind && canon(p.other.n) === canon(p.e.n) ? line(p.other) : '';
    if (!a || (p.unsure && !b)) return null;
    return [a + '.', b && b !== a ? b + '.' : ''];
  }
  one('director', ['film'], ['who (?:directed|was the director of|is the director of) X', 'who is X director', 'who (?:was|is) X directed by', 'who (?:was|is) the director (?:of|for) X'], (p) => {
    const t = twins(p, (e) => e.dir ? `${list(e.dir)} directed ${workMid(e)}` : '');
    return t && reply(p, t[0], t[1] || (p.e.cast ? `The cast includes ${list(p.e.cast.slice(0, 3))}.` : ''));
  }, both);
  rule('role', /^who (?:played|plays|was|portrayed|acted as) (.+) in (.+)$/, async (m) => {
    const B = await pick(m[2], ['film']);
    if (!B || B.unsure) return undefined;
    const want = canon(m[1]), hit = (B.e.role || []).filter(([r]) => { const c = canon(r); return c === want || c.split(' ').indexOf(want) >= 0; });
    return hit.length === 1 ? reply(B, `${hit[0][1]} played ${hit[0][0]} in ${workMid(B)}.`, B.e.dir ? `${list(B.e.dir)} directed it.` : '') : null;
  }, true);
  one('cast', ['film', 'series'], ['who (?:is|was|are|were) in X', 'who (?:is |are |was )?(?:stars|starred|acts|acted|plays|played|starring|appears|star) in X', '(?:who is in |who are |what is )?(?:the )?cast of X', 'who (?:are|were) the (?:actors|stars) (?:in|of) X', 'what actors (?:are|were) in X'], (p) => {
    const t = twins(p, (e) => e.cast && e.cast.length > 1 ? `${list(e.cast.slice(0, 4))} are in ${workMid(e)}` : '');
    return t && reply(p, t[0], t[1] || (p.e.dir ? `${list(p.e.dir)} directed it.` : p.e.by ? `${list(p.e.by)} created it.` : ''));
  }, both);
  rule('incast', /^(?:is|was|did|does) (.+?) (?:in|star in|play in|act in|appear in) (.+)$/, async (m) => {
    const A = await sure(m[1], ['person']), B = A && await sure(m[2], ['film', 'series']);
    if (!A || !B || !B.e.cast) return undefined;
    return B.e.cast.indexOf(A.e.n) >= 0 ? reply([B, A], `Yes, ${A.e.n} is in ${workMid(B)}.`, B.e.dir ? `${list(B.e.dir)} directed it.` : '') : null;
  }, true);
  const OUT = '(?:come out|first come out|release|released|premiere|air|first air|drop|start airing)', MADEIN = '(?:released|published|written|painted|made|recorded|filmed|created|composed|from)';
  one('came', WORKS, [`(?:when|what year) (?:did|does) X ${OUT}`, `(?:when|(?:in )?what year) ${IS} X ${MADEIN}`, 'how old is the (?:movie|film|song|book|painting|album|show) X'], (p, m) => {
    const t = twins(p, (e) => {
      const v = e.kind === 'series' ? e.b : e.y, by = e.kind === 'film' ? e.dir : e.kind === 'series' || e.kind === 'game' ? null : e.by;
      if (v === undefined) return '';
      if (e.kind === 'painting') return `${e.n} dates from ${year(v)}`;
      return `${e.n}, the ${NOUN[e.kind]}${by ? ` by ${list(by.slice(0, 3))}` : ''}, ${e.kind === 'series' ? 'first aired' : e.kind === 'book' ? 'dates from' : 'came out in'} ${e.kind === 'series' ? 'in ' : ''}${year(v)}`;
    });
    return t && reply(p, t[0], t[1] || (p.e.kind === 'painting' && p.e.by ? `${list(p.e.by)} made it.` : p.e.cast ? `The cast includes ${list(p.e.cast.slice(0, 3))}.` : ''));
  }, both);
  one('author', ['book', 'song'], ['who (?:wrote|is the author of|was the author of|authored|is the writer of|penned|composed) X', 'who (?:is|was) X (?:written|composed) by', 'who is X author'], (p) => {
    const e = p.e, who = e.kind === 'song' ? e.wr : e.by;
    return who && reply(p, `${list(who.slice(0, 4))} wrote ${e.n}.`, e.kind === 'song' ? (e.by ? `It is known from ${list(e.by.slice(0, 2))}${e.y ? `, in ${year(e.y)}` : ''}.` : '') : e.y !== undefined ? `It dates from ${year(e.y)}.` : '');
  }, soft);
  one('singer', ['song', 'album'], ['who (?:sang|sings|sung|performed|performs|recorded|is the singer of|made|did|released) X', 'who (?:is|was|sings) X by', 'whose song is X', 'what band (?:sang|sings|did|made|plays|played|wrote) X', 'who is the artist of X'], (p) => {
    const t = p.e.by && p.other && p.other.kind === p.e.kind && p.other.by && list(p.other.by) !== list(p.e.by) ? `There is another ${p.e.n}, by ${list(p.other.by.slice(0, 2))}.` : '';
    if (p.e.fam) return reply({ ...p, k: 1 }, `${p.e.fam} made ${p.e.n} famous.`, p.e.by && p.e.by.length === 1 && p.e.by[0] !== p.e.fam ? `The first recording is by ${p.e.by[0]}${p.e.y ? `, in ${year(p.e.y)}` : ''}.` : '');
    return p.e.by && reply(p, `${list(p.e.by.slice(0, 3))} recorded ${p.e.n}${p.e.y ? `, in ${year(p.e.y)}` : ''}.`, t || (p.e.wr && list(p.e.wr) !== list(p.e.by) ? `It was written by ${list(p.e.wr.slice(0, 3))}.` : ''));
  }, soft);
  one('painter', ['painting'], ['who (?:painted|made|created|sculpted|drew|did|carved) X', 'who (?:is|was) the (?:painter|artist|sculptor) of X', 'who (?:was|is) X (?:painted |made |sculpted )?by', 'what artist painted X'], (p, m) => p.e.by && reply(p, `${list(p.e.by)} ${/paint/.test(m[0]) && !/sculpt|statue/i.test(p.e.d || '') ? 'painted' : 'made'} ${p.e.n}${p.e.y !== undefined ? `, ${/^-|\d{4}/.test(String(p.e.y)) ? `dated ${year(p.e.y)}` : ''}` : ''}.`, p.e.at ? `It is in ${atMuseum(p.e.at)}.` : ''), soft);
  one('creator', ['series', 'game', 'invention', 'company'], ['who (?:created|made|makes|developed|came up with|is the creator of|publishes|designed|is the maker of) X', 'who is X made by', 'what company (?:made|makes|developed|created) X'], (p) => {
    const e = p.e;
    if (e.kind === 'invention') return inventor(p);
    if (e.kind === 'company') return founder(p);
    if (e.kind === 'series') return e.by && reply(p, `${list(e.by.slice(0, 4))} created ${e.n}.`, e.b ? `It first aired in ${year(e.b)}${e.net ? ` on ${arr(e.net)[0]}` : ''}.` : '');
    return (e.dev || e.pub) && reply(p, `${list(arr(e.dev || e.pub).slice(0, 2))} made ${e.n}.`, e.y ? `It came out in ${year(e.y)}.` : '');
  }, soft);
  one('began', ['series'], ['(?:when|what year) did X (?:start|begin|first start|first air|debut)'], (p) => p.e.b && reply(p, `${p.e.n} started in ${year(p.e.b)}${p.e.net ? ` on ${arr(p.e.net)[0]}` : ''}.`, p.e.by ? `${list(p.e.by.slice(0, 4))} created it.` : ''));
  rule('made', /^who made (?:the )?(.+)$/, async (m) => { const p = await pick(m[1], ['film']); return p && !p.unsure && p.e.dir ? reply(p, `${list(p.e.dir)} directed ${workMid(p)}.`, '') : undefined; }, true);
  one('boxoffice', ['film'], ['how much (?:money )?did X (?:make|gross|earn)(?: worldwide| at the box office| in total)?', 'what did X (?:gross|make at the box office)', 'what was the box office (?:of|for) X'], (p) => p.e.box && reply(p, `${work(p)} made about ${usd(p.e.box * 1e6)} at the box office.`, p.e.dir ? `${list(p.e.dir)} directed it.` : ''));
  one('seasons', ['series'], ['how many (?:seasons|episodes) (?:does|did|has|of|are there of|are in|are there in|were there of|is|was) X(?: have| run| had)?', 'how many (?:seasons|episodes) of X (?:are|were) there'], (p, m) => {
    const e = p.e, ep = /episodes/.test(m[0]), on = e.z ? 'had' : 'has', at = e.z ? '' : `, as of ${asOf('works')}`, sea = e.sea ? `${e.sea} season${e.sea > 1 ? 's' : ''}` : '';
    if (ep ? !e.ep : !e.sea) return null;
    return reply(p, ep ? `${e.n} ${on} ${comma(e.ep)} episodes${sea ? ` over ${sea}` : ''}${at}.` : `${e.n} ${on} ${sea}${e.ep ? ` and ${comma(e.ep)} episodes` : ''}${at}.`, e.b ? `It ${e.z ? `ran from ${year(e.b)} to ${year(e.z)}` : `started in ${year(e.b)}`}.` : '');
  });
  one('network', ['series'], ['what (?:network|channel) (?:is|was) X on', 'what channel does X come on'], (p) => p.e.net && reply(p, `${p.e.n} ${p.e.z ? 'was' : 'is'} on ${list(arr(p.e.net).slice(0, 2))}.`, p.e.b ? `It started in ${year(p.e.b)}.` : ''));
  one('ended', ['series', 'event'], ['(?:when|what year) did X (?:end|finish|stop|go off the air|stop airing)', 'when was X (?:over|canceled|cancelled)', 'when was the (?:last episode|end) of X'], (p) => { const z = p.e.kind === 'event' ? p.e.e : p.e.z; return z !== undefined && reply(p, `${Nm(p)} ended ${onDay(z)}.`, p.e.b !== undefined ? `It began ${onDay(p.e.b)}.` : ''); });
  rule('bestpicture', /^(?:what|who|which) (?:movie|film )?\s*won (?:the )?(?:oscar for best picture|best picture|best picture oscar|academy award for best picture) (?:in|for) (\d{4})$/, async (m) => {
    await opened(['film']);
    const y = Number(m[1]), rows = (lists('works').bestpicture || []).filter((r) => r[0] === y);
    if (rows.length !== 1) return null;
    const k = 1, e = rowsOf('film').find((r) => r.n === rows[0][1]) || { n: rows[0][1], kind: 'film' };
    return reply({ e, k }, `${rows[0][1]} won best picture at the ${y} ceremony.`, e.dir ? `${list(e.dir)} directed it.` : '');
  });
  // the Nobel prizes: by year and prize, or whether someone has one
  const PRIZE = '(peace|literature|physics|chemistry|medicine|economics)';
  const prizeName = (c) => c === 'economics' ? 'the Nobel prize in economics' : c === 'peace' ? 'the Nobel Peace Prize' : `the Nobel prize in ${c}`;
  rule('nobel', new RegExp(`^who (?:won|got|received) (?:the )?(?:(\\d{4}) )?(?:nobel ${PRIZE} prize|nobel prize (?:in|for) ${PRIZE}|nobel ${PRIZE}|${PRIZE} nobel prize)(?: (?:in|of|for) (\\d{4}))?$`), async (m) => {
    await opened(['film', 'person']);
    const y = m[1] || m[6], c = m[2] || m[3] || m[4] || m[5], who = y && ((lists('works').nobel || {})[c] || {})[y];
    if (!who || (m[1] && m[6])) return null;
    const row = hits(canon(who[0]), ['person'])[0], e = row ? entry(row.row) : { n: who[0], kind: 'film' };
    return reply({ e }, `${list(who)} won ${prizeName(c)} in ${y}.`, who.length === 1 && e.kind === 'person' && e.d ? `${he(e, e.e ? 'was' : 'is')} ${descr(e)}.` : '');
  });
  rule('nobelof', new RegExp(`^(?:did|has|when did|what year did|why did) (.+?) (?:ever )?(?:win|won|get|receive|have) (?:a|the|his|her) nobel(?: (?:peace )?prize)?(?: (?:in|for) ${PRIZE})?$`), async (m) => {
    const p = await sure(m[1], ['person']);
    if (!p) return undefined;
    await opened(['film']);
    const all = lists('works').nobel || {}, got = [];
    for (const c of Object.keys(all)) for (const y of Object.keys(all[c])) if (all[c][y].indexOf(p.e.n) >= 0) got.push([c, y]);
    if (!got.length || (m[2] && !got.some((g) => g[0] === m[2])) || /^why/.test(m[0]) || p.twin) return null;
    got.sort((a, b) => a[1] - b[1]);
    return reply(p, `${/^(did|has)/.test(m[0]) ? 'Yes, ' : ''}${p.e.n} won ${list(got.map((g) => `${prizeName(g[0])} in ${g[1]}`))}.`, bornLine(p.e));
  });
  rule('filmsof', /^what (?:movies|films) (?:has|did|is|was|have) (.+?) (?:been in|directed|direct|made|make|in|star in|starred in|act in|acted in|done|do|play in)$/, async (m) => {
    const p = await sure(m[1], ['person']);
    if (!p) return undefined;
    await opened(['film']);
    const dir = /direct/.test(m[0]), f = rowsOf('film').filter((r) => arr(dir ? r.dir : r.cast).indexOf(p.e.n) >= 0).slice(0, 5);
    return f.length > 1 ? reply(p, `${list(f.map((r) => r.n))} are films ${dir ? 'directed by' : 'with'} ${p.e.n}.`, 'There are more; these are the best known I have.') : null;
  });
  rule('booksof', /^what (?:books|novels|plays) did (.+) write$/, async (m) => {
    const p = await sure(m[1], ['person']);
    if (!p) return undefined;
    await opened(['book']);
    const f = rowsOf('book').filter((r) => arr(r.by).indexOf(p.e.n) >= 0).slice(0, 5);
    return f.length > 1 ? reply(p, `${list(f.map((r) => r.n))} are by ${p.e.n}.`, '') : null;
  });
  rule('madeby', /^what did (.+) (invent|discover|paint)$/, async (m) => {
    const p = await sure(m[1], ['person']), paint = m[2] === 'paint';
    if (!p) return undefined;
    await opened(paint ? ['painting'] : ['invention']);
    const f = (paint ? rowsOf('painting').filter((r) => arr(r.by).indexOf(p.e.n) >= 0) : rowsOf('invention').concat(rowsOf('element')).filter((r) => arr(r.who).indexOf(p.e.n) >= 0)).slice(0, 4);
    return f.length ? reply(p, `${p.e.n} ${paint ? 'painted' : 'is credited with'} ${list(f.map((r) => nm(r)))}.`, '') : null;
  });

  // ------------------------------------------------ things

  function inventor(p) {
    const e = p.e, el = e.kind === 'element', who = e.who;
    if (!who) return null;
    const found = el || e.found;
    return reply(p, `${list(who.slice(0, 4)).replace(/^Wright b/, 'The Wright b')} ${found ? 'discovered' : who.length > 1 || /brothers$/.test(who[0]) ? 'are credited with' : 'is credited with'} ${nm(p)}${e.y !== undefined ? `, in ${year(e.y)}` : ''}.`, el ? `Its symbol is ${e.sym}.` : e.d ? `${cap(clean(e.d))}.` : '');
  }
  one('invented', ['invention', 'element'], ['who (?:invented|discovered|came up with|found|was the inventor of|is the inventor of|first discovered|created|made) X', 'who was X (?:invented|discovered) by', 'who is credited with (?:inventing|discovering) X'], inventor, soft);
  one('inventedwhen', ['invention', 'element'], [`(?:when|what year) ${IS} X (?:invented|discovered|created|made|first made|introduced)`, 'when did they (?:invent|discover) X'], (p) => p.e.y !== undefined && reply(p, `${Nm(p)} dates from ${year(p.e.y)}.`, p.e.who ? `${list(p.e.who.slice(0, 3)).replace(/^Wright b/, 'The Wright b')} ${p.e.who.length > 1 || /brothers$/.test(p.e.who[0]) ? 'are' : 'is'} credited with it.` : ''), soft);
  one('symbol', ['element'], ['(?:what is )?(?:the )?(?:chemical |atomic |element |periodic |periodic table )?symbol (?:for|of) X', 'what is X (?:chemical |atomic )?symbol', 'what symbol is X'], (p) => reply(p, `${p.e.sym} is the symbol for ${p.e.n}.`, `It is element number ${p.e.num}.`), soft);
  one('atomicnumber', ['element'], ['what is the atomic number (?:of|for) X', 'what is X atomic number', 'how many protons (?:does|are in|is in|in) X(?: have)?', 'what number is X on the periodic table', 'what number element is X'], (p) => reply(p, `${p.e.num} is the atomic number of ${p.e.n}.`, `Its symbol is ${p.e.sym}${p.e.mass ? `, its atomic mass about ${p.e.mass}` : ''}.`));
  one('atomicmass', ['element'], ['what is the atomic (?:mass|weight) (?:of|for) X', 'what is X atomic (?:mass|weight)'], (p) => p.e.mass && reply(p, `${p.e.mass} is the atomic mass of ${p.e.n}.`, `It is element number ${p.e.num}.`));
  one('melts', ['element'], ['what is the (?:melting|boiling) (?:point|temperature) of X', 'what is X (?:melting|boiling) point', '(?:at what temperature|when|at what temp) does X (?:melt|boil)', 'what temperature does X (?:melt|boil)(?: at)?'], (p, m) => {
    const boil = /boil/.test(m[0]), c = boil ? p.e.bo : p.e.me;
    return c !== undefined && reply(p, `${cap(p.e.n)} ${boil ? 'boils' : 'melts'} at about ${minus(comma(fahr(c)))} degrees Fahrenheit (${minus(comma(c))} Celsius).`, `Its symbol is ${p.e.sym}.`);
  });
  rule('whichelement', /^what element (?:is|has)(?: the)? (?:atomic number |number |symbol |the symbol |chemical symbol )?([a-z0-9]{1,3})(?: on the periodic table)?$/, async (m) => {
    await opened(['element']);
    const n = Number(m[1]) || Number(COUNT[m[1]]) || 0, e = rowsOf('element').find((r) => n ? r.num === n : r.sym.toLowerCase() === m[1]);
    return e ? reply({ e }, `${cap(e.n)} is ${n ? `element number ${n}` : `the element with the symbol ${e.sym}`}.`, n ? `Its symbol is ${e.sym}.` : `It is element number ${e.num}.`) : null;
  });
  rule('howmanyelements', /^how many elements are (?:there|(?:there )?(?:on|in) the periodic table)$/, async () => {
    await opened(['element']);
    const e = rowsOf('element').find((r) => r.num === 118);
    return e ? reply({ e }, 'There are 118 known elements.', `The last one is ${e.n}, ${e.sym}.`) : null;
  });

  const planetSize = (p) => p.e.dia && reply(p, `${Nm(p)} is about ${miles(p.e.dia)} miles across (${comma(p.e.dia)} kilometers).`, p.e.n === 'Earth' ? '' : p.e.dia > 12742 ? `That is about ${Math.round(p.e.dia / 1274.2) / 10} times as wide as Earth.` : `That is about ${Math.round(p.e.dia / 127.42)} percent of the width of Earth.`);
  const fromSun = (e) => `${big(e.sun * 621371)} miles from the sun`;
  const earthTime = (d) => d >= 700 ? `${Math.round(d / 36.525) / 10} Earth years` : `${comma(d)} Earth days`;
  one('planetfar', ['planet'], ['how far (?:away )?is X(?: from (?:the )?(?:sun|earth|us|here)| away)?', 'what is the distance (?:from the sun )?to X', 'how far is it to X', 'how far (?:is )?X from (?:the )?(?:sun|earth)'].concat(['how far is X from (?:the )?(?:sun|earth|us|here)', 'how far away is X from (?:the )?(?:sun|earth|us)']).reverse(), (p, m) => {
    const e = p.e, sun = /from the sun/.test(m[0]);
    if (e.n === 'Moon') return sun ? null : reply(p, 'The Moon is about 238,900 miles away (384,400 kilometers).', 'Light takes about 1.3 seconds for the trip.');
    if (e.n === 'Sun') return reply(p, 'The Sun is about 93 million miles away (150 million kilometers).', 'Its light takes about 8 minutes to get here.');
    if (!sun && e.near) return reply(p, `${Nm(p)} is about ${big(e.near * 621371)} miles away at its closest (${big(e.near * 1e6)} kilometers).`, `It is about ${fromSun(e)}.`);
    return e.sun && reply(p, `${Nm(p)} is about ${fromSun(e)} (${big(e.sun * 1e6)} kilometers).`, e.yd ? `One trip around the sun takes ${earthTime(e.yd)}.` : '');
  }, soft);
  one('planetday', ['planet'], ['how long is (?:a|the|one) (?:day|year) on X', 'how long does it take X to (?:orbit|go around|circle) the sun', 'how long is X (?:day|year)'], (p, m) => {
    const e = p.e;
    if (/\bday\b/.test(m[0])) return e.dh && reply(p, `A day on ${nm(p)}, from sunrise to sunrise, lasts about ${e.dh < 48 ? `${Math.round(e.dh * 10) / 10} hours` : `${Math.round(e.dh / 24)} Earth days`}.`, e.yd ? `A year there takes ${earthTime(e.yd)}.` : '');
    return e.yd && reply(p, `A year on ${nm(p)} takes ${earthTime(e.yd)}.`, `It is about ${fromSun(e)}.`);
  });
  one('moons', ['planet'], ['how many moons does X have', 'how many moons (?:are there )?around X', 'does X have (?:any )?(?:moons|a moon)'], (p) => p.e.mo !== undefined && reply(p, p.e.mo === 'none' ? `${Nm(p)} has no moons.` : p.e.mo === 1 ? `${Nm(p)} has one moon.` : `${Nm(p)} has ${p.e.mo}${p.e.mo > 20 ? ' or more' : ''} known moons.`, p.e.mo > 20 ? 'New small ones are still being found.' : ''));
  one('gravity', ['planet'], ['what is (?:the )?gravity (?:like )?(?:on|of) X', 'how strong is (?:the )?gravity on X', 'how much gravity does X have'], (p) => p.e.g && reply(p, `Gravity on ${nm(p)} is about ${p.e.g} times that of Earth.`, `A 180 pound person would weigh about ${Math.round(180 * p.e.g)} pounds there.`));
  one('hotplanet', ['planet'], ['how (?:hot|cold) is X', 'what is the (?:average )?temperature (?:on|of) X', 'how (?:hot|cold) is it on X'], (p) => p.e.tc !== undefined && reply(p, `${Nm(p)} is about ${minus(comma(fahr(p.e.tc)))} degrees Fahrenheit ${p.e.n === 'Sun' ? 'at its surface' : 'on average'} (${minus(comma(p.e.tc))} Celsius).`, ''));
  rule('howmanyplanets', /^how many planets are (?:there|(?:there )?in (?:the|our) solar system)$/, async () => { const p = await sure('earth', ['planet']); return p && reply(p, 'There are eight planets in the solar system: Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus and Neptune.', 'Pluto has counted as a dwarf planet since 2006.'); });

  const founder = (p) => p.e.f && reply(p, `${list(p.e.f.slice(0, 5))} founded ${nm(p)}${p.e.y !== undefined ? `, in ${year(p.e.y)}` : ''}.`, p.e.hq ? `Its headquarters are in ${p.e.hq}.` : '');
  const hq = (p) => p.e.hq && reply(p, `${Nm(p)} has its headquarters in ${p.e.hq}.`, p.e.y !== undefined ? `It was founded in ${year(p.e.y)}${p.e.f ? ` by ${list(p.e.f.slice(0, 3))}` : ''}.` : '');
  const FOUND = '(?:founded|started|created|established|formed|incorporated)';
  one('founder', ['company'], [`who (?:${FOUND}|is the founder of|was the founder of|are the founders of|were the founders of|cofounded|co founded) X`, 'who (?:is|are) X founders?', `who was X ${FOUND} by`], founder, soft);
  one('foundedwhen', ['company', 'university', 'team'], [`(?:when|what year) ${IS} X ${FOUND}`, '(?:when|what year) did X (?:start|begin)'], (p) => { const e = p.e; return e.y !== undefined && reply(p, `${Nm(p)} ${e.kind === 'team' ? 'were' : 'was'} founded in ${year(e.y)}${e.f ? ` by ${list(e.f.slice(0, 3))}` : ''}.`, e.hq ? `Its headquarters are in ${e.hq}.` : e.ven ? `They play at ${e.ven}.` : whereLine(e) ? `It is in ${whereLine(e)}.` : ''); }, soft);
  one('hq', ['company'], ['where (?:is|are) (?:the )?headquarters (?:of|for) X', 'where (?:is|are) X (?:headquarters|headquartered|based)', 'what city is X (?:based|headquartered) in', 'where does X have its headquarters'], hq);
  one('owner', ['company'], ['who owns X', 'who is the owner of X', 'what company owns X', 'who is X owned by', 'who does X belong to', 'who is X (?:owner|parent company)', 'what is (?:X parent company|the parent company of X)'], (p) => p.e.own && reply(p, `${list(arr(p.e.own).slice(0, 2))} ${arr(p.e.own).length > 1 ? 'own' : 'owns'} ${nm(p)}, as of ${asOf('things')}.`, p.e.y !== undefined ? `It was founded in ${year(p.e.y)}.` : ''));
  const CEO = '(?:ceo|chief executive|chief executive officer|head|boss)';
  one('ceo', ['company'], [`who is (?:the )?(?:current )?${CEO} (?:of|at) X`, `who is X (?:current )?${CEO}`, 'who (?:runs|heads|leads) X', 'who is in charge of X'], (p) => p.e.ceo && reply(p, `${list(arr(p.e.ceo))} ${arr(p.e.ceo).length > 1 ? 'are the chief executives' : 'is the chief executive'} of ${nm(p)}, as of ${asOf('things')}.`, p.e.hq ? `Its headquarters are in ${p.e.hq}.` : ''));
  one('staff', ['company'], ['how many (?:employees|people|workers) (?:does|do) X (?:have|employ)', 'how many people work (?:at|for) X', 'how many employees (?:are at|at|work at|work for) X'], (p) => p.e.emp && reply(p, `${Nm(p)} has about ${big(p.e.emp)} employees${p.e.empy ? ` (${p.e.empy})` : ''}.`, ''));
  one('ticker', ['company'], ['what is the (?:stock )?(?:ticker|symbol|ticker symbol) (?:for|of) X(?: stock)?', 'what is X (?:stock )?(?:ticker|symbol|ticker symbol)'], (p) => p.e.tk && reply(p, `${p.e.tk} is the ticker for ${nm(p)}.`, p.e.hq ? `Its headquarters are in ${p.e.hq}.` : ''));
  one('industry', ['company'], ['what does X (?:do|make|sell)', 'what kind of company is X', 'what (?:industry|business) is X in'], (p) => p.e.d && reply(p, `${Nm(p)} is ${descr(p.e)}.`, p.e.y !== undefined ? `It was founded in ${year(p.e.y)}${p.e.hq ? ` and has its headquarters in ${p.e.hq}` : ''}.` : ''));

  const span = (e) => e.e === undefined || e.b === e.e ? onDay(e.b) : `from ${spoken(e.b)} to ${spoken(e.e)}`;
  // single facts everyone asks for
  const FACTS = [
    [/^(?:when|what year|what day) (?:was|did) (?:the )?(?:first )?(?:moon landing|(?:man|we|they|humans|people|apollo 11|neil armstrong|america|the us) (?:first )?(?:land|walk|step) on (?:the )?moon)(?: happen)?$/, 'Apollo 11', 'Neil Armstrong and Buzz Aldrin landed on the Moon on July 20, 1969.', 'Michael Collins stayed in orbit in the command module.'],
    [/^who (?:was|is) the first (?:man|person|human|one) (?:on|to walk on|to land on|to step on|to set foot on) the moon$/, 'Neil Armstrong', 'Neil Armstrong was the first person on the Moon, on July 20, 1969.', 'Buzz Aldrin followed about 19 minutes later.'],
    [/^(?:when|what year) (?:did the berlin wall (?:fall|come down)|was the fall of the berlin wall)$/, 'Berlin Wall', 'The Berlin Wall fell on November 9, 1989.', 'It had stood since August 1961.'],
    [/^(?:when|what year) was the declaration of independence (?:signed|written|adopted)$/, 'Declaration of Independence', 'The Declaration of Independence was adopted on July 4, 1776.', 'Most of the signers put their names to it on August 2, 1776.'],
    [/^(?:when|what year) did (?:the )?(?:western )?(?:roman empire|rome) (?:fall|end|collapse)$/, 'Roman Empire', 'The Western Roman Empire fell in AD 476.', 'The eastern half, with Constantinople as its capital, lasted until 1453.'],
    [/^(?:when|what year) did hurricane sandy (?:hit|strike|happen)(?: new jersey| new york)?$/, 'Hurricane Sandy', 'Hurricane Sandy hit New Jersey and New York on October 29, 2012.', ''],
    [/^(?:when|what year) did hurricane katrina (?:hit|strike|happen)(?: new orleans| louisiana)?$/, 'Hurricane Katrina', 'Hurricane Katrina hit Louisiana on August 29, 2005.', ''],
    [/^who discovered (?:the )?(?:america|americas|the new world)$/, 'Christopher Columbus', 'Christopher Columbus reached the Americas on October 12, 1492.', 'People had lived there for thousands of years, and Norse sailors came around the year 1000.'],
    [/^(?:what|which) (?:is the )?planet (?:is )?(?:the )?closest to the sun$|^what is the closest planet to the sun$/, 'Mercury', 'Mercury is the closest planet to the sun, about 36 million miles away.', 'Venus comes next.'],
    [/^(?:what|which) (?:is the )?planet (?:is )?(?:the )?(?:farthest|furthest) from the sun$|^what is the (?:farthest|furthest) planet from the sun$/, 'Neptune', 'Neptune is the farthest planet from the sun, about 2.8 billion miles away.', 'Pluto is usually farther out, but it counts as a dwarf planet.'],
    [/^(?:is pluto (?:still )?(?:a )?planet|is pluto considered a planet)$/, 'Pluto', 'No, Pluto has counted as a dwarf planet since 2006.', 'The eight planets end with Neptune.'],
    [/^who (?:was|is) the first (?:man|person|human) in space$/, 'Yuri Gagarin', 'Yuri Gagarin was the first person in space, on April 12, 1961.', 'He circled Earth once, in 108 minutes.'],
  ];
  for (const [re, n, text, more] of FACTS) rule('fact', re, () => reply({ e: { n, kind: 'event' }, k: 1, x: 0.97 }, text, more));
  rule('titanic', /^(?:when|what year|what day|what date) did the titanic (?:sink|go down|hit the iceberg)$|^(?:when|what year) was the sinking of the titanic$/, async () => { await file('things'); const e = rowsOf('event').find((r) => /titanic/i.test(r.n)) || { n: 'Titanic', kind: 'event' }; return reply({ e, x: 0.99, k: 1 }, 'The Titanic sank on April 15, 1912.', 'It hit an iceberg in the North Atlantic late on April 14; about 1,500 people died.'); });
  one('whenevent', ['event'], [`(?:when|what years?|what (?:date|day)) ${IS} X(?: fought| signed)?`, '(?:when|what year|what day) did X (?:happen|start|begin|take place|occur|break out)', 'when was the start of X', 'what year did X take place in'], (p, m) => {
    const e = p.e;
    if (e.b === undefined) return null;
    if (/start|begin|break out/.test(m[0])) return reply(p, `${Nm(p)} began ${onDay(e.b)}${e.e !== undefined && e.e !== e.b ? ` and ended ${onDay(e.e)}` : ''}.`, '');
    return reply(p, `${Nm(p)} ${/(attacks|landings|trials|games|wars)$/i.test(e.n) ? 'were' : 'was'} ${span(e)}.`, e.at ? `It took place in ${list(arr(e.at).slice(0, 3).map(the1))}.`.replace(/^It/, /(attacks|landings|trials|games|wars)$/i.test(e.n) ? 'They' : 'It') : '');
  }, soft);
  one('deaths', ['event'], ['how many people (?:died|were killed|got killed) (?:in|during|on|at) X', 'how many (?:deaths|casualties) (?:were there |were )?in X', 'how many (?:people )?(?:did X kill|died in X)', 'what was the death toll of X'], (p) => p.e.dead && reply(p, `${p.e.dead < 10000 && p.e.dead % 10 ? `About ${comma(p.e.dead)}` : `About ${big(p.e.dead)}`} people died in ${nm(p)}.`, p.e.b !== undefined ? `It was ${span(p.e)}.` : ''));
  const league = (l) => (/^(Major League|La Liga|Serie |Bundesliga|Ligue |Liga |Eredivisie|Super League|Euro)/.test(l) ? '' : 'the ') + l;
  one('teamhome', ['team'], ['where (?:do|does) X play(?: their home games)?', 'what (?:stadium|arena|ballpark) (?:do|does) X play (?:in|at)', 'what is (?:the name of )?X (?:home )?(?:stadium|arena|ballpark)'], (p) => p.e.ven && reply(p, `${Nm(p)} play at ${p.e.ven}.`, p.e.lg ? `Their league is ${league(p.e.lg)}.` : ''));
  one('teamsport', ['team'], ['what (?:sport|league) (?:do|does|is|are) X(?: play)?(?: in)?', 'what kind of team (?:is|are) X'], (p) => (p.e.lg || p.e.sp) && reply(p, `${Nm(p)} play ${p.e.sp || ''}${p.e.lg ? ` in ${league(p.e.lg)}` : ''}.`, p.e.ven ? `Their home is ${p.e.ven}.` : ''));
  one('teamcoach', ['team'], ['who (?:coaches|manages) X', 'who is (?:the )?(?:head )?(?:coach|manager) (?:of|for) X', 'who is X (?:head )?(?:coach|manager)'], (p) => p.e.co && reply(p, `${p.e.co} coaches ${nm(p)}, as of ${asOf('things')}.`, ''));

  const beast = (e) => e.n.toLowerCase().replace(/\b(african|asian|american|european|eurasian|north|south|australian|indian|arctic|antarctic|atlantic|pacific|greenland|nile|komodo|tasmanian|galapagos|siberian|bengal|sumatran|iberian|arabian|canada|cuban|chinese|japanese|malayan|javan|philippine|andean|amazon|himalayan|burmese|mediterranean|egyptian|persian|california|californian)\b/g, (w) => cap(w));
  const years2 = (l) => `${l[0]}${l[1] && l[1] !== l[0] ? ` to ${l[1]}` : ''} years`;
  function lbs(l) {
    const u = (x) => x >= 4000 ? 2000 : x < 1 ? 1 / 16 : 1, name = (x) => x >= 4000 ? 'tons' : x < 1 ? 'ounces' : x === 1 ? 'pound' : 'pounds';
    const f = (x) => { const v = x / u(x); return v < 10 && u(x) !== 1 ? String(Math.round(v * 10) / 10) : v < 10 ? String(Math.round(v * 10) / 10) : comma(v); };
    const [a, b] = l;
    return !b || a === b ? `${f(a)} ${name(a)}` : name(a) === name(b) ? `${f(a)} to ${f(b)} ${name(b)}` : `${f(a)} ${name(a)} to ${f(b)} ${name(b)}`;
  }
  const kilos = (x) => { const k = x * 0.453592; return k < 1 ? `${round(k * 1000, 2)} grams` : `${comma(round(k, 2))} kilos`; };
  const topW = (e) => e.lb && (e.lb[1] || e.lb[0]);
  const weighs = (e) => `It weighs about ${lbs(e.lb)}.`;
  one('lifespan', ['animal'], [`how long (?:does|do|can|will) ${THEA}X live(?: for)?`, `what is the (?:average )?(?:lifespan|life span|life expectancy) of ${THEA}X`, `how old (?:do|does|can) ${THEA}X (?:get|live|live to be|become)`, `what is ${THEA}X lifespan`, `how many years (?:do|does|can) ${THEA}X live`], (p) => p.e.li && reply(p, `${cap(aAn(beast(p.e)))} usually lives about ${years2(p.e.li)}.`, p.e.lb ? weighs(p.e) : ''));
  one('weight', ['animal'], [`how much (?:does|do|can) ${THEA}X weigh`, `how (?:heavy|big|large) (?:is|are|do|does|can) ${THEA}X(?: get)?`, `what (?:does|do) ${THEA}X weigh`, `what is the weight of ${THEA}X`], (p) => p.e.lb && reply(p, `${cap(aAn(beast(p.e)))} weighs about ${lbs(p.e.lb)} (up to ${kilos(topW(p.e))}).`, p.e.li ? `It usually lives about ${years2(p.e.li)}.` : ''), soft);
  one('speed', ['animal'], [`how fast (?:can|does|do) ${THEA}X (?:run|go|swim|fly|move|get)`, `how fast (?:is|are) ${THEA}X`, `what is the top speed of ${THEA}X`, `what is ${THEA}X top speed`], (p) => p.e.sp && reply(p, `${cap(aAn(beast(p.e)))} can reach about ${p.e.sp} miles an hour (${Math.round(p.e.sp * 1.609)} km/h).`, p.e.lb ? weighs(p.e) : ''));
  one('endangered', ['animal'], [`(?:is|are) ${THEA}X (?:an )?(?:endangered|extinct|endangered species|going extinct|threatened)`, `what is the conservation status of ${THEA}X`], (p, m) => {
    const s = (p.e.st || '').toLowerCase().replace(/ (status|species)$/, '');
    if (!s) return null;
    const yes = /\bextinct$/.test(m[0]) && !/going/.test(m[0]) ? /^extinct$/.test(s) : /endangered|extinct|vulnerable/.test(s);
    return reply(p, `${/^what/.test(m[0]) ? 'The' : yes ? 'Yes, the' : 'No, the'} ${beast(p.e)} is listed as ${s}.`, 'That is the rating of the IUCN Red List.');
  });
  one('latin', ['animal'], [`what is the (?:scientific|latin) name (?:of|for) ${THEA}X`, `what is ${THEA}X (?:scientific|latin) name`], (p) => p.e.sci && reply(p, `${p.e.sci} is the scientific name of the ${beast(p.e)}.`, ''));

  // ------------------------------------------------ comparing two

  const num = (v) => v === undefined ? undefined : -order(v);
  const CMP = {
    big: { groups: [['state'], ['country'], ['city'], ['country', 'state', 'continent'], ['planet'], ['island'], ['country', 'state', 'island', 'continent'], ['lake'], ['sea'], ['desert'], ['animal']], val: (e) => e.kind === 'city' ? e.pop : e.kind === 'planet' ? e.dia : e.kind === 'animal' ? topW(e) : e.area, say: (e) => e.kind === 'city' ? `${big(e.pop)} people` : e.kind === 'planet' ? `${miles(e.dia)} miles across` : e.kind === 'animal' ? lbs(e.lb) : `${mi2(e.area)} square miles`, hi: 'bigger', lo: 'smaller', gap: (e) => e.kind === 'animal' ? 0 : 0 },
    tall: { groups: [['person'], ['mountain'], ['building'], ['building', 'mountain', 'waterfall']], val: (e) => e.kind === 'mountain' ? e.el : e.h, say: (e) => e.kind === 'person' ? tall(e.h) : `${feet(e.kind === 'mountain' ? e.el : e.h)} feet`, hi: 'taller', lo: 'shorter', gap: (e) => e.kind === 'person' ? 1.3 : 0.5 },
    old: { groups: [['person'], ['company'], ['university'], ['building'], ['team'], ['building', 'university', 'company']], val: (e) => e.kind === 'person' ? num(e.b) : e.y !== undefined ? num(ynum(e.y)) : undefined, say: (e) => e.kind === 'person' ? `born ${onDay(e.b)}` : `from ${year(e.y)}`, hi: 'older', lo: 'younger' },
    long: { groups: [['river'], ['film'], ['building']], val: (e) => e.kind === 'film' ? e.min : e.len, say: (e) => e.kind === 'film' ? `${e.min} minutes` : e.kind === 'river' ? `about ${miles(round(e.len))} miles` : `${feet(e.len)} feet`, hi: 'longer', lo: 'shorter', gap: (e) => e.kind === 'river' ? e.len * 0.03 : 0 },
    deep: { groups: [['lake'], ['sea'], ['lake', 'sea']], val: (e) => e.dep, say: (e) => `${feet(e.dep)} feet`, hi: 'deeper', lo: 'shallower' },
    heavy: { groups: [['animal'], ['element']], val: (e) => e.kind === 'animal' ? topW(e) : e.mass, say: (e) => e.kind === 'animal' ? lbs(e.lb) : `atomic mass ${e.mass}`, hi: 'heavier', lo: 'lighter' },
    fast: { groups: [['animal']], val: (e) => e.sp, say: (e) => `${e.sp} miles an hour`, hi: 'faster', lo: 'slower' },
    people: { groups: [['country'], ['state'], ['city'], ['country', 'state', 'city', 'continent']], val: (e) => e.pop, say: (e) => `about ${big(e.pop)} people`, hi: 'more populated', lo: 'less populated' },
    north: { groups: [['city'], ['country', 'state', 'city']], val: (e) => e.la, say: () => '', hi: 'farther north', lo: 'farther south', gap: (e) => e.kind === 'city' ? 0.15 : 2 },
    west: { groups: [['city'], ['country', 'state', 'city']], val: (e) => e.lo === undefined ? undefined : -e.lo, say: () => '', hi: 'farther west', lo: 'farther east', gap: (e) => e.kind === 'city' ? 0.15 : 2 },
    sun: { groups: [['planet']], val: (e) => e.sun ? -e.sun : undefined, say: (e) => `${big(e.sun * 621371)} miles`, hi: 'closer to the sun', lo: 'farther from the sun' },
    life: { groups: [['animal']], val: (e) => e.li && (e.li[1] || e.li[0]), say: (e) => years2(e.li), hi: 'longer lived', lo: 'shorter lived' },
  };
  const ADJ = [
    [/^(?:bigger|larger|smaller) (?:by population|in population|population wise)$/, 'people'], [/^(?:bigger|larger|greater|smaller)/, 'big'], [/^(?:taller|higher|shorter)$/, 'tall'], [/^(?:older|younger)$/, 'old'],
    [/^longer$/, 'long'], [/^deeper$/, 'deep'], [/^(?:heavier|lighter)$/, 'heavy'], [/^(?:faster|slower)$/, 'fast'], [/popul/, 'people'], [/(?:north|south)$/, 'north'], [/(?:west|east)$/, 'west'], [/sun$/, 'sun'],
  ];
  const DOWN = /^(?:smaller|shorter|younger|lighter|slower|less )|(?:south|east)$|^(?:farther|further) from/;
  const ADJW = '((?:bigger|larger|greater|smaller)(?: in size| by area| in area| by population| in population| population wise)?|taller|higher|older|younger|longer|shorter|deeper|heavier|lighter|faster|slower|(?:more|less) popul(?:ated|ous)|(?:farther|further|more) (?:north|south|east|west)|closer to the sun|(?:farther|further) from the sun)';
  const adj = (w) => { const a = ADJ.find(([re]) => re.test(w)); return a && { key: a[1], dir: DOWN.test(w) ? -1 : 1 }; };
  async function pair(a, b, key) {
    const c = CMP[key];
    for (const g of c.groups) {
      const A = await pick(a, g, { pair: true }), B = A && await pick(b, g, { pair: true });
      if (!A || !B || A.unsure || B.unsure || A.e === B.e) continue;
      const va = c.val(A.e), vb = c.val(B.e);
      if (va === undefined || vb === undefined) return null;
      return { A, B, va, vb, c, tie: Math.abs(va - vb) <= (c.gap ? c.gap(A.e) : 0) || !!(c.say(A.e) && c.say(A.e) === c.say(B.e)) };
    }
    return undefined;
  }
  async function pair2(a, b, w) {
    const d = adj(w);
    let r = d && await pair(a, b, d.key);
    if (!r && (w === 'shorter' || w === 'longer')) r = await pair(a, b, w === 'shorter' ? 'long' : 'tall');
    return r ? { ...r, dir: d.dir } : r || undefined;
  }
  const level = (r) => r.c.say(r.A.e) ? reply([r.A, r.B], `${Nm(r.A)} and ${nm(r.B)} are about the same: ${r.c.say(r.A.e)} and ${r.c.say(r.B.e)}.`, '') : reply([r.A, r.B], `${Nm(r.A)} and ${nm(r.B)} are about level.`, '');
  function against(r, x, y, word, head) {
    const c = r.c, a = c.say(x.e), b = c.say(y.e), be = x.e.kind === 'person' && x.e.e ? 'was' : 'is';
    return reply([x, y], `${head || ''}${head ? nm(x) : Nm(x)} ${be} ${word}${a ? `: ${a}, against ${b.replace(/^about |^born (?:on |in )?/, '')} for ${nm(y)}` : ` than ${nm(y)}`}.`, '');
  }
  const verdict = (r, dir) => { if (r.tie) return level(r); const win = (r.va > r.vb) === (dir > 0) ? r.A : r.B; return against(r, win, win === r.A ? r.B : r.A, dir > 0 ? r.c.hi : r.c.lo); };
  const SORT = '(?: one| country| state| city| planet| river| lake| mountain| building| island| ocean| animal| company| person)?';
  rule('compare', new RegExp(`^(?:which|who|what)${SORT} is (?:the )?${ADJW} (.+) or (.+)$`), async (m) => { const r = await pair2(m[2], m[3], m[1]); return r ? verdict(r, r.dir) : r; }, true);
  rule('compare', new RegExp(`^(?:is|was) (.+) or (.+) ${ADJW}$`), async (m) => { const r = await pair2(m[1], m[2], m[3]); return r ? verdict(r, r.dir) : r; }, true);
  rule('than', new RegExp(`^(?:is|was|are) (.+) ${ADJW} than (.+)$`), async (m) => {
    const r = await pair2(m[1], m[3], m[2]);
    if (!r) return r;
    if (r.tie) return level(r);
    const yes = (r.va > r.vb) === (r.dir > 0), up = r.va > r.vb;
    return against(r, r.A, r.B, up ? r.c.hi : r.c.lo, yes ? 'Yes, ' : 'No, ');
  });
  rule('morepeople', new RegExp(`^(?:which|who|what)${SORT} has (more people|(?:a |the )?(?:bigger|larger|higher) population|more inhabitants|fewer people|less people) (.+) or (.+)$`), async (m) => { const r = await pair(m[2], m[3], 'people'); return r ? verdict(r, /fewer|less/.test(m[1]) ? -1 : 1) : r; });
  rule('morepeoplethan', /^does (.+) have (?:more people|a bigger population|a larger population) than (.+)$/, async (m) => {
    const r = await pair(m[1], m[2], 'people');
    return r ? reply([r.A, r.B], `${r.va > r.vb ? 'Yes' : 'No'}, ${nm(r.A)} has about ${big(r.va)} people and ${nm(r.B)} ${big(r.vb)}.`, '') : r;
  });
  rule('bornfirst', /^who was born (?:first|earlier) (.+) or (.+)$/, async (m) => { const r = await pair(m[1], m[2], 'old'); return r ? verdict(r, 1) : r; });
  rule('liveslonger', /^(?:what|which)(?: animal)? lives longer (.+) or (.+)$/, async (m) => { const r = await pair(m[1], m[2], 'life'); return r ? verdict(r, 1) : r; });
  rule('howmuch', /^how (?:much|many (?:years|inches|feet|times)) (taller|older|younger|shorter|higher|bigger|larger) (?:is|was) (.+) than (.+)$/, async (m) => {
    const r = await pair2(m[2], m[3], m[1]);
    if (!r) return r;
    const yes = (r.va > r.vb) === (r.dir > 0), k = adj(m[1]).key, d = Math.abs(r.va - r.vb);
    if (!yes || r.tie) return verdict(r, r.dir);
    if (k === 'old' && r.A.e.kind === 'person') {
      const [o, y] = r.va > r.vb ? [r.A, r.B] : [r.B, r.A], g = between(o.e.b, y.e.b);
      return reply([r.A, r.B], `${Nm(r.A)} is ${g.n ? `${g.sure ? '' : 'about '}${g.n} year${g.n > 1 ? 's' : ''}` : 'less than a year'} ${m[1]} than ${nm(r.B)}.`, `${o.e.n} was born ${onDay(o.e.b)}, ${y.e.n} ${onDay(y.e.b)}.`);
    }
    if (k === 'tall') return reply([r.A, r.B], `${Nm(r.A)} is ${r.A.e.kind === 'person' ? `about ${Math.round(d / 2.54)} inch${Math.round(d / 2.54) === 1 ? '' : 'es'}` : `${feet(d)} feet`} ${m[1]} than ${nm(r.B)}.`, `It is ${r.c.say(r.A.e)} against ${r.c.say(r.B.e)}.`);
    if (k === 'big' && r.va / r.vb >= 1.15) return reply([r.A, r.B], `${Nm(r.A)} is about ${ratio(r.va / r.vb)} the size of ${nm(r.B)}.`, `It is ${r.c.say(r.A.e)} against ${r.c.say(r.B.e)}.`);
    return verdict(r, r.dir);
  });
  for (const re of [/^how far (?:away )?is (?:it )?(?:from )?(.+) (?:from|to) (.+)$/, /^(?:what is )?(?:the )?distance (?:between|from) (.+) (?:and|to) (.+)$/, /^how (?:far|many miles)(?: is it| are there| is)? (?:between|from) (.+) (?:and|to) (.+)$/]) {
    rule('distance', re, async (m) => {
      const A = await sure(m[1], ['city']), B = A && await sure(m[2], ['city']);
      if (!A || !B || A.e === B.e || A.e.la === undefined || B.e.la === undefined) return undefined;
      const k = Math.PI / 180, s = Math.sin((B.e.la - A.e.la) * k / 2) ** 2 + Math.cos(A.e.la * k) * Math.cos(B.e.la * k) * Math.sin((B.e.lo - A.e.lo) * k / 2) ** 2;
      const km = 12742 * Math.asin(Math.sqrt(s));
      return km > 15 ? reply([A, B], `${A.e.n} is about ${comma(round(km * 0.621371, 2))} miles from ${B.e.n} in a straight line (${comma(round(km, 2))} kilometers).`, arr(A.e.c)[0] === arr(B.e.c)[0] && A.e.c ? 'By road it is farther.' : '') : null;
    }, true);
  }

  // ------------------------------------------------ the most of a table

  const THINGS = { country: 'country', countries: 'country', nation: 'country', state: 'state', states: 'state', 'us state': 'state', 'american state': 'state', city: 'city', cities: 'city', mountain: 'mountain', mountains: 'mountain', peak: 'mountain', volcano: 'volcano', river: 'river', rivers: 'river', lake: 'lake', lakes: 'lake', island: 'island', islands: 'island', desert: 'desert', ocean: 'ocean', oceans: 'ocean', sea: 'sea', building: 'building', buildings: 'building', skyscraper: 'building', tower: 'building', structure: 'building', waterfall: 'waterfall', planet: 'planet', planets: 'planet', continent: 'continent', animal: 'animal', mammal: 'animal', 'land animal': 'land animal', bird: 'bird', fish: 'fish', bridge: 'bridge', moon: 'moon', dinosaur: 'dinosaur', 'big cat': 'cat', cat: 'cat', snake: 'snake', shark: 'shark', movie: 'film', film: 'film', university: 'university', bear: 'bear', president: 'president', stadium: 'stadium', wall: 'wall' };
  const DEGREE = { biggest: 'big', largest: 'big', greatest: 'big', smallest: 'small', tiniest: 'small', tallest: 'tall', highest: 'tall', longest: 'long', shortest: 'short', deepest: 'deep', oldest: 'old', youngest: 'young', fastest: 'fast', slowest: 'slow', heaviest: 'big', hottest: 'hot', coldest: 'cold', 'most populated': 'people', 'most populous': 'people', 'least populated': 'few', 'least populous': 'few', 'highest grossing': 'gross' };
  const keys = (o) => Object.keys(o).sort((a, b) => b.length - a.length).join('|');
  const GLOBE = /^(?:the )?(?:world|earth|planet|whole world|entire world|globe|all time|history|the world)(?: today| right now| now)?$/;
  async function most(nthWord, degree, thing, placed, all0) {
    const n = nthWord ? ordinal(nthWord.trim()) : 1, noun = THINGS[thing];
    let deg = DEGREE[degree];
    if (/ by population/.test(all0) || / (?:people|population)(?: in|$)/.test(all0)) deg = deg === 'small' || deg === 'few' ? 'few' : 'people';
    await file('places');
    let zone = null;
    if (placed && !GLOBE.test(placed) && !/^(?:the |our )?solar system$/.test(placed)) {
      zone = await sure(placed, ['continent', 'country', 'state', 'city']);
      if (!zone) return undefined;
    }
    if (noun === 'country' || noun === 'state' || noun === 'planet' || noun === 'continent') return full(n, deg, noun, zone);
    if (noun === 'city' && n === 1 && (deg === 'big' || deg === 'people') && zone && zone.e.kind !== 'continent') return (zone.e.kind !== 'city' && bigCity(zone)) || null;
    // the rest: only what the list of firsts holds for sure
    const tops = lists('places').tops || {}, z = zone ? zone.e.n : 'world';
    const t = tops[`${deg} ${noun}|${z}`] || (deg === 'big' && tops[`${{ mountain: 'tall', river: 'long', building: 'tall' }[noun]} ${noun}|${z}`]);
    if (!t || !t[n - 1]) return null;
    const [line, name, q, kind] = t[n - 1];
    return { ...reply({ e: { n: name, kind, q }, k: 1 }, line, t[n] ? `Next comes ${nm({ n: t[n][1], kind: t[n][3] })}.` : ''), x: 0.95 };
  }
  async function full(n, deg, noun, zone) {            // every country, every state, every planet is in the table
    const key = { country: { big: 'area', small: 'area', people: 'pop', few: 'pop' }, state: { big: 'area', small: 'area', people: 'pop', few: 'pop' }, continent: { big: 'area', small: 'area', people: 'pop' }, planet: { big: 'dia', small: 'dia' } }[noun][deg];
    if (noun === 'planet') await file('things');
    if (noun === 'planet' && n === 1 && (deg === 'hot' || deg === 'cold')) {
      const e = rowsOf('planet').find((r) => r.n === (deg === 'hot' ? 'Venus' : 'Uranus'));
      return e ? reply({ e }, deg === 'hot' ? 'Venus is the hottest planet, at about 867 degrees Fahrenheit (464 Celsius).' : 'Uranus holds the cold record among the planets, about minus 371 degrees Fahrenheit (minus 224 Celsius).', deg === 'hot' ? 'Its thick air holds the heat, so it is hotter than Mercury.' : 'On average Neptune is about as cold.') : null;
    }
    if (noun === 'state' && (deg === 'old' || deg === 'young') && n === 1) return null;
    if (!key) return null;
    let all = whole(noun).filter((r) => r[key] && (noun !== 'planet' || r.pl));
    if (zone && noun === 'state') { if (zone.e.n !== 'United States') return null; }
    else if (zone) { if (noun !== 'country' || zone.e.kind !== 'continent') return null; all = all.filter((r) => arr(r.cont).indexOf(zone.e.n) >= 0); }
    const down = deg === 'small' || deg === 'few';
    all.sort((a, b) => down ? a[key] - b[key] : b[key] - a[key]);
    const e = all[n - 1];
    if (!e) return null;
    const where = noun === 'state' ? 'US state' : noun === 'planet' ? 'planet in the solar system' : noun === 'continent' ? 'continent' : zone ? `country in ${nm(zone)}` : 'country in the world';
    const fact = key === 'area' ? `with about ${mi2(e.area)} square miles` : key === 'pop' ? `with about ${big(e.pop)} people` : `about ${miles(e.dia)} miles across`;
    return reply({ e }, `${Nm(e)} is the ${n > 1 ? nth(n) + ' ' : ''}${{ big: 'biggest', small: 'smallest', people: 'most populated', few: 'least populated' }[deg]} ${where}, ${fact}.`, zone && arr(e.cont).length > 1 ? 'It lies on two continents.' : all[n] ? `Next comes ${nm(all[n])}.` : '');
  }
  const RANK = '(second |third |fourth |fifth |sixth |seventh |eighth |ninth |tenth |2nd |3rd |4th |5th )?';
  rule('most', new RegExp(`^(?:(?:what|which|who|name) (?:is |are |was )?)?(?:the )?(?:worlds )?${RANK}(${keys(DEGREE)}) (?:us )?(${keys(THINGS)})(?: by (?:area|size|population|land area|land))?(?: (?:of all time|ever|ever made))?(?: (?:in|on|of) (.+))?$`), (m) => most(m[1], m[2], m[3], m[4], m[0]), true);
  rule('most', new RegExp(`^(?:what|which) (${keys(THINGS)}) is the ${RANK}(${keys(DEGREE)})(?: (?:in|on|of) (.+))?$`), (m) => most(m[2], m[3], m[1], m[4], m[0]), true);
  rule('most', /^(?:what|which) (country|state|city|continent) has the (most|biggest|largest|highest|least|smallest|fewest) (?:people|population)(?: (?:in|on) (.+))?$/, (m) => most('', /least|small|few/.test(m[2]) ? 'least populated' : 'most populated', m[1], m[3], m[0]), true);
  rule('howmanycountries', /^how many countries are (?:there )?(?:in )?(.+)$/, async (m) => {
    await file('places');
    const z = canon(m[1]).replace(/^(there|earth|there in world)$/, 'world'), n = (lists('places').countries || {})[z];
    return n ? { ...reply({ e: { n: z, kind: 'continent' } }, n[0], n[1]), subject: cap(z) } : undefined;
  });
  rule('howmanystates', /^how many states (?:are there|(?:are )?(?:there )?in (?:the )?(?:us|usa|united states|states|united states of america|america)|does (?:the )?(?:us|usa|united states|america) have|are there in (?:the )?(?:us|usa|united states|america))$/, async () => { const p = await sure('united states', ['country']); return p && reply(p, 'There are 50 states in the United States.', 'Hawaii was the last to join, in 1959. Washington, D.C. is not a state.'); });
  rule('howmanycontinents', /^how many continents are there(?: in the world| on earth)?$/, async () => { await file('places'); return reply(rowsOf('continent').find((r) => r.n === 'Asia') || { n: 'Asia', kind: 'continent' }, 'There are seven continents: Asia, Africa, North America, South America, Antarctica, Europe and Australia.', 'Asia is the biggest.'); });
  rule('howmanyoceans', /^how many oceans are there(?: in the world| on earth)?$/, async () => { await file('places'); return reply(rowsOf('sea').find((r) => r.n === 'Pacific Ocean') || { n: 'Pacific Ocean', kind: 'sea' }, 'There are five oceans: the Pacific, the Atlantic, the Indian, the Southern and the Arctic.', 'The Pacific is the biggest.'); });

  // ------------------------------------------------ one thing, in general: last

  one('whois', ['person'], ['who (?:is|was) X', 'who exactly (?:is|was) X'], (p) => {
    const e = p.e, a = age(e);
    if (!e.d) return null;
    return reply(p, `${Nm(p)} ${e.e || !living(e) ? 'was' : 'is'} ${descr(e)}.`, a && !a.dead ? `${bornLine(e).replace(/\.$/, '')}, and ${he(e, 'is').toLowerCase()} ${a.t}.` : a ? `${he(e, 'lived')} from ${year(e.b)} to ${year(e.e)}${e.w ? ` and is known for ${list(e.w.slice(0, 2))}`.replace('is known', PRON(e) === 'they' ? 'are known' : 'is known') : ''}.` : bornLine(e));
  }, { min: 30, soft: true });
  const GENERAL = ['country', 'state', 'city', 'mountain', 'river', 'lake', 'island', 'desert', 'sea', 'waterfall', 'building', 'element', 'planet', 'invention', 'company', 'event', 'university', 'team', 'animal'];
  one('whatis', GENERAL, [`what (?:exactly )?${IS} X`, 'what happened (?:at|in|during) X', 'who (?:are|were) X'], (p, m) => {
    const e = p.e, w = whereLine(e);
    if ((/^what happened/.test(m[0]) && e.kind !== 'event') || (/^who/.test(m[0]) && e.kind !== 'team')) return null;
    if (e.kind === 'element') return reply(p, `${cap(e.n)} is element number ${e.num}, with the symbol ${e.sym}.`, e.mass ? `Its atomic mass is about ${e.mass}.` : '');
    if (e.kind === 'country') return reply(p, `${Nm(p)} is a country in ${list(arr(e.cont || 'the world'))}${e.cap ? `, with ${list(arr(e.cap))} as its capital` : ''}.`, popLine(e));
    if (e.kind === 'state') return reply(p, `${Nm(p)} is a US state, with ${e.cap} as its capital.`, popLine(e));
    if (e.kind === 'city' && w) return reply(p, `${Nm(p)} is a city in ${w}.`, popLine(e));
    if (e.kind === 'mountain' && e.el) return reply(p, `${Nm(p)} is a mountain${w ? ` in ${w}` : ''}, ${feet(e.el)} feet high (${comma(e.el)} meters).`, '');
    if (e.kind === 'river' && e.len) return reply(p, `${Nm(p)} is a river, about ${miles(round(e.len))} miles long.`, riverMore(e));
    if (e.kind === 'planet') return planetSize(p);
    return e.d && reply(p, `${Nm(p)} ${e.kind === 'event' ? 'was' : e.kind === 'team' ? 'are' : 'is'} ${descr(e)}.`, e.kind === 'event' && e.b !== undefined ? `It was ${span(e)}.` : e.y !== undefined ? `It dates from ${year(e.y)}.` : '');
  }, { min: 45, soft: true });

  // ---------------------------------------------------------------- the question

  function tidy(q) {
    let s = plain(q);
    for (let i = 0; i < 4; i++) { const t = s.replace(LEAD, '').replace(TAIL, ''); if (t === s) break; s = t; }
    s = s.replace(/^(what|who|how|where|when)s\b/, '$1 is').replace(/^(what|who|how|where|when) s\b/, '$1 is').replace(/^(?:which|wat) (?=(?:is|are|was|were|country|countries|state|states|city|year|element|continent|team|actors?|movies?|films?|animal|planet|river|mountain|ocean|lake)\b)/, 'what ')
      .replace(/^(what|who) re\b/, '$1 are').replace(/^(what|who|where|when|how (?:tall|old|big|long|far|deep|high|fast|heavy)) (?!is |was |are |were |did |does |do |can )(.+) (is|was|are)$/, '$1 $3 $2')
      .replace(/\b(?:the )?u s(?: a)?\b/g, 'the us').replace(/\b(?:at|for) the (?:moment|time being)$/, '');
    s = s.replace(/^((?:how old|what age|who is the (?:president|pope|king|queen|prime minister|governor|mayor|chancellor)).*) (?:today|these days)$/, '$1');
    return s.replace(/\s+/g, ' ').trim();
  }
  const TITLED = ['singer', 'author', 'director', 'cast', 'came', 'painter', 'boxoffice', 'seasons'];
  // "who sang i will always love you": the small words belong to a title; "how far is it from", "how do i call": to the question
  function allowed(r, m, s) {
    if (!OWN.test(s.replace(/world trade center/g, ''))) return true;
    const slots = m.slice(1).filter((x) => x !== undefined);
    if (TITLED.indexOf(r.name) >= 0) return slots.length === 1 && slots[0].split(' ').length > 1 && !OWN.test(s.replace(slots[0], ''));
    return ['distance', 'calling', 'where', 'planetday', 'planetfar', 'hotplanet', 'howmanyplanets'].indexOf(r.name) >= 0 && slots.every((x) => !OWN.test(x)) && !/\b(my|me)\b/.test(s);
  }
  async function ask(question) {
    const s = tidy(question);
    if (!s || s.length > 140) return null;
    for (const r of R) {
      const m = r.re.exec(s);
      if (!m || !allowed(r, m, s)) continue;
      const a = await r.run(m);
      if (a) return a;
      if (a === null && !r.soft) return null;
    }
    return null;
  }

  async function find(name, kinds) {
    const ks = kinds && kinds.length ? kinds.filter((k) => HOME[k]) : ALL;
    await opened(ks);
    const t = canon(name);
    let h = hits(t, ks);
    if (!h.length && ks.indexOf('person') >= 0) h = hits(t, ['person'], true);
    return h.slice(0, 8).map((x) => ({ ...entry(x.row) }));
  }

  return { ask, find };
}

export default createBook;
