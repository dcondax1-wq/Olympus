// COUNTRIES AND THE ECONOMY out of the World Bank's yearly figures (2027-01-01). Leaves the phone: the code of a country and of a figure, nothing else.
// Terms https://www.worldbank.org/ext/en/legal/terms-conditions/datasets : CC BY 4.0, APIs may be used by other software, name "The World Bank" as the source; no key, no stated limit.
import { land, landOf, land3, list, cap, money, pct, ear, n0, MON } from './kit.js';
const B = 'https://api.worldbank.org/v2/country/';
const one = (v) => String(Math.round(v * 10) / 10), two2 = (v) => String(Math.round(v * 100) / 100);
// key: [the words, indicator, a value in words, its name after the owner ("Japan's ..."), the unit that is dropped the second time]
const ab = (v) => `about ${money(v)}`, per = (w) => (v) => `${one(v)} ${w}`;
const M = {
  pcap: ['(?:gdp|gross domestic product|economic output|output|wealth|income) (?:per|a|for each) (?:person|capita|head)|per capita (?:gdp|income)|per person gdp', 'NY.GDP.PCAP.CD', ab, 'GDP per person'],
  growth: ['(?:gdp|economic|economy) growth(?: rate)?|growth (?:rate )?of (?:the )?(?:gdp|economy)', 'NY.GDP.MKTP.KD.ZG', pct, 'economic growth'],
  gdp: ['(?:total |nominal )?(?:gdp|gross domestic product)|economy|economic output', 'NY.GDP.MKTP.CD', ab, 'GDP'],
  infl: ['(?:annual |yearly )?inflation(?: rate)?|rate of inflation', 'FP.CPI.TOTL.ZG', pct, 'average inflation'],
  unemp: ['unemployment(?: rate)?|jobless rate|rate of unemployment', 'SL.UEM.TOTL.ZS', pct, 'unemployment rate'],
  life: ['(?:average )?life expectancy(?: at birth)?|average life ?span', 'SP.DYN.LE00.IN', per('years'), 'life expectancy'],
  popgrow: ['population growth(?: rate)?|growth rate of the population', 'SP.POP.GROW', (v) => `${v < 0 ? 'minus ' : ''}${two2(Math.abs(v))} percent`, 'population growth'],
  pov: ['(?:extreme )?poverty(?: rate)?|rate of poverty', 'SI.POV.DDAY', pct, 'extreme poverty rate'],
  co2pc: ['(?:co2|co 2|carbon|carbon dioxide)(?: emissions?)? (?:per|a) (?:person|capita|head)|per capita (?:co2|carbon)(?: emissions?)?|carbon footprint(?: per person)?', 'EN.GHG.CO2.PC.CE.AR5', (v) => `${one(v * 1.10231)} tons`, 'CO2 output per person'],
  co2: ['(?:co2|co 2|carbon|carbon dioxide)(?: emissions?)?(?: output)?', 'EN.GHG.CO2.MT.CE.AR5', (v) => (v * 1.10231 >= 1000 ? `${(v * 1.10231 / 1000).toFixed(1).replace(/\.0$/, '')} billion tons` : `${n0(v * 1.10231)} million tons`), 'CO2 output'],
  net: ['internet (?:users|use|access|penetration)', 'IT.NET.USER.ZS', pct, 'share of people online'],
  fert: ['fertility(?: rate)?|(?:number of )?(?:children|babies|kids) per woman', 'SP.DYN.TFRT.IN', (v) => `${two2(v)} children per woman`, 'fertility rate'],
  birth: ['birth ?rate', 'SP.DYN.CBRT.IN', per('births per 1,000 people'), 'birth rate'],
  death: ['(?:death|mortality) rate', 'SP.DYN.CDRT.IN', per('deaths per 1,000 people'), 'death rate'],
  infant: ['infant mortality(?: rate)?', 'SP.DYN.IMRT.IN', per('deaths per 1,000 births'), 'infant mortality rate'],
  lit: ['literacy(?: rate)?', 'SE.ADT.LITR.ZS', pct, 'adult literacy rate'],
  mil: ['(?:military|defen[sc]e) (?:spending|budget|expenditure)', 'MS.MIL.XPND.CD', ab, 'military spending'],
  kill: ['(?:murder|homicide) rate', 'VC.IHR.PSRC.P5', per('killings per 100,000 people'), 'murder rate'],
  pop: ['population', 'SP.POP.TOTL', (v) => (v >= 1e9 ? `${(v / 1e9).toFixed(2)} billion` : v >= 1e6 ? `${one(v / 1e6)} million` : n0(v)), 'population'],
};
const unitless = (t) => t.replace(/ (?:births|deaths|killings|children|years) ?(?:per .+)?$/, ''), own = (c) => (c.a3 === 'WLD' ? "the world's" : c.name + (/s$/.test(c.name) ? "'" : "'s"));
// islands and lands that belong to a country are no answer to "which country"
const NOT = new Set('ABW ASM BMU CHI CUW CYM FRO GIB GRL GUM HKG IMN MAC MAF MNP NCL PRI PYF SXM TCA VGB VIR'.split(' '));
const ALL = Object.values(M).map((m) => m[0]).join('|'), ORDER = ['pcap', 'growth', 'popgrow', 'co2pc', 'infant', 'fert', 'birth', 'kill', 'death', 'infl', 'unemp', 'life', 'pov', 'co2', 'net', 'lit', 'mil', 'gdp', 'pop'];
const kind = (s) => ORDER.find((k) => new RegExp(`^(?:the )?(?:${M[k][0]})$`).test(s.trim()));
const ASK = '(?:(?:what is|what was|what are|what were|tell me|give me|show me|how high is|how high was|how low is|how big is|how large is|how much is) )?(?:the )?(?:current |latest |average |total )?';
const YEAR = '(?: (?:in|for|of|back in) ((?:19[6-9]|20[0-4])\\d))?', NOW = '(?: (?:right now|now|today|these days|currently|this year|at the moment))?';
const RX_OF = new RegExp(`^${ASK}(${ALL}) (?:of|in|for) (?:the )?([a-z ]+?)${YEAR}${NOW}$`), RX_ITS = new RegExp(`^${ASK}([a-z ]+?) (${ALL})${YEAR}${NOW}$`), RX_BARE = new RegExp(`^(?:what is|what was|how high is|how high was) (?:the )?(?:current |latest )?(inflation rate|unemployment rate|rate of inflation|jobless rate|poverty rate|birth rate|inflation|unemployment)${YEAR}${NOW}$`);
const MORE = '(highest|biggest|largest|greatest|most|best|longest|fastest|lowest|smallest|least|worst|shortest|slowest|fewest)', WHO = '(?:(?:what|which) (?:country|nation)(?: in the world)? (?:has|have|had) |(?:what is |what are |tell me |name |who has )?)(?:the )?(?:country (?:with|that has) the )?';
const RX_TOP = new RegExp(`^${WHO}${MORE} (?:amount of |number of |level of |rate of )?(${ALL}|people)(?: (?:in the world|of any country|on earth|worldwide|by country))?${NOW}$`);
const WORLD = /^(?:the )?(?:whole |entire )?(?:world|globe|planet|earth)(?: economy)?$|^global$/;
const where = (s) => { const t = (s || '').trim(); return WORLD.test(t) || /^(?:worlds|the worlds|global)$/.test(t) ? { a3: 'WLD', name: 'the world' } : landOf(t.replace(/^the /, '')); };
const rows = (d) => ((Array.isArray(d) && d[1]) || []).filter((r) => r && r.value != null && r.countryiso3code);
const stamp = (d) => { const m = /^(\d{4})-(\d\d)/.exec((d && d[0] && d[0].lastupdated) || ''); return m ? `, updated ${MON[+m[2] - 1]} ${m[1]}` : ''; };

export function createEconomy({ net }) {
  const link = (ind, c) => ({ href: `https://data.worldbank.org/indicator/${ind}${c && c.a2 ? '?locations=' + c.a2 : ''}`, label: 'World Bank data' });
  const out = (text, d, y, links) => ({ text: cap(text), say: ear(cap(text)), from: `World Bank, ${y ? `figure for ${y}` : 'yearly figures'}${stamp(d)}`, links });
  async function single(k, c, year) {
    const ind = M[k][1], d = await net.json(`${B}${c.a3}/indicator/${ind}?format=json&${year ? `date=${year}` : 'mrnev=2'}`), R = rows(d).sort((a, b) => b.date - a.date), r = R[0]; if (!r) return null; const v = r.value, p = c.name, F = M[k][2], y = r.date;
    const o = R[1] && +y - +R[1].date === 1 ? R[1].value : null, same = o != null && F(v) === F(o), then = o == null ? '' : same ? ', the same as the year before' : `, ${v > o ? 'up' : 'down'} from ${unitless(F(o)).replace(/^about /, '')} in ${R[1].date}`;
    const after = o == null ? '' : `, after ${o < 0 ? 'shrinking ' : ''}${k === 'growth' ? pct(Math.abs(o)) : two2(Math.abs(o)) + ' percent'} the year before`;
    const t = k === 'growth' ? `${own(c)} economy ${v < 0 ? 'shrank' : 'grew'} ${pct(Math.abs(v))} in ${y}${after}.` : k === 'popgrow' ? `${own(c)} population ${v < 0 ? 'shrank' : 'grew'} ${two2(Math.abs(v))} percent in ${y}${after}.` : k === 'infl' ? (v < 0 ? `Prices in ${p} fell ${pct(Math.abs(v))} on average in ${y}.` : `Inflation in ${p} averaged ${pct(v)} in ${y}${o != null && o < 0 ? '' : then}.`)
      : k === 'net' ? `${pct(v)} of people in ${p} used the internet in ${y}${then}.` : k === 'pov' ? `${pct(v)} of people in ${p} lived on less than $3 a day in ${y}, which is the World Bank's line for extreme poverty.` : k === 'lit' ? `${pct(v)} of adults in ${p} could read and write in ${y}${then}.` : `${own(c)} ${M[k][3]} was ${F(v)} in ${y}${then}.`;
    return out(t, d, y, [link(ind, c)]);
  }
  /** the whole list of one figure, real countries only, none older than three years behind the newest */
  async function table(k) { const d = await net.json(`${B}all/indicator/${M[k][1]}?format=json&mrnev=1&per_page=400`), R = rows(d).map((r) => ({ c: land3(r.countryiso3code), v: r.value, y: +r.date })).filter((r) => r.c && !NOT.has(r.c.a3)), top = Math.max(...R.map((r) => r.y)); return { d, R: R.filter((r) => r.y >= top - 3) }; }
  async function rank(k, low, n, nth) {
    const { d, R } = await table(k); if (R.length < 20) return null; R.sort((a, b) => (low ? a.v - b.v : b.v - a.v)); if (nth) R.splice(0, nth - 1); const [a, b, c] = R, ind = M[k][1], F = M[k][2];
    if (n > 1) { const L = R.slice(0, Math.min(n, 10)); return { ...out(`${list(L.map((r) => r.c.name))}.`, d, L[0].y, [link(ind)]), text: L.map((r, i) => `${i + 1}. ${cap(r.c.name)}, ${F(r.v)} (${r.y})`).join('\n'), say: cap(`${list(L.slice(0, 5).map((r) => r.c.name))}, in that order.`) }; }
    const was = k === 'net' ? `${pct(a.v)} of its people online` : k === 'pov' ? `${pct(a.v)} of its people on less than $3 a day` : k === 'infl' && a.v < 0 ? `prices falling ${pct(Math.abs(a.v))}` : k === 'infl' ? `prices up ${pct(a.v)}` : k === 'pcap' ? `a GDP of ${F(a.v)} a person` : k === 'gdp' ? `a GDP of ${F(a.v)}` : k === 'pop' ? `${F(a.v)} people` : F(a.v); if (low && /^(?:co2|co2pc|kill|pov|net)$/.test(k) && a.v === 0) return null;
    return out(`${a.c.name}, with ${was} in ${a.y}. ${cap(b.c.name)} and ${c.c.name} come next.`, d, a.y, [link(ind, a.c)]);
  }
  async function versus(k, A, B2, low, yes) {
    const d = await net.json(`${B}${A.a3};${B2.a3}/indicator/${M[k][1]}?format=json&mrnev=1`), R = rows(d), a = R.find((r) => r.countryiso3code === A.a3), b = R.find((r) => r.countryiso3code === B2.a3); if (!a || !b || Math.abs(a.date - b.date) > 2) return null;
    const F = M[k][2], hi = a.value >= b.value ? [A, a] : [B2, b], lo = hi[0] === A ? [B2, b] : [A, a], pick = low ? lo : hi, other = low ? hi : lo, x = lo[1].value > 0 ? hi[1].value / lo[1].value : 0, same = a.date === b.date;
    const lead = yes ? `${(yes === 'more') === (a.value >= b.value) ? 'Yes' : 'No'}. ` : '', tail = x >= 1.95 && /^(?:gdp|pcap|co2|co2pc|mil|pop)$/.test(k) ? ` That is about ${x >= 10 ? Math.round(x) : one(x)} times as much.` : '';
    return out(`${lead}${cap(own(pick[0]))} ${M[k][3]} was ${F(pick[1].value)} in ${pick[1].date}, against ${unitless(F(other[1].value)).replace(/^about /, '')} in ${other[0].name}${same ? '' : ` in ${other[1].date}`}.${low ? '' : tail}`, d, hi[1].date, [link(M[k][1], A)]);
  }
  const go = (k, subject, run) => ({ id: 'economy', subject, run });
  const two = (s) => { const m = /^(.+?) (?:and|vs|versus|or|to|with|than|against) (.+)$/.exec(s.replace(/^between /, '')); if (!m) return null; const a = landOf(m[1].replace(/^the /, '')), b = landOf(m[2].replace(/^the /, '').replace(/^(.+?)s?$/, '$1')); return a && b && a !== b ? [a, b] : null; };
  function match(q0) {
    const q = q0.replace(/ please$/, ''); let m, k, c;
    // richest, poorest, the biggest economies
    if ((m = /^(?:(?:what|which) (?:country|nation) is |what is |what are |who is |name |tell me |list )?(?:the )?(?:top )?(?:(\d+|three|five|ten) )?(richest|wealthiest|poorest) (?:country|countries|nations?)(?: (?:in the world|on earth|in the world by gdp))?(?: (?:right now|now|today|per person|per capita))*$/.exec(q)) || (m = /^(?:what|which) (?:country|nation) is ()(?:the )?(richest|wealthiest|poorest)(?: in the world| per person)?$/.exec(q))) { const n = { three: 3, five: 5, ten: 10 }[m[1]] || +m[1] || (/countries|nations/.test(q) ? 5 : 1), low = m[2] === 'poorest'; return go('pcap', `${m[2]} country`, () => rank('pcap', low, n)); }
    if ((m = /^(?:(?:what|which) (?:country|nation) (?:is|has) |what is |what are |name |tell me |list )?(?:the )?(?:top )?(?:(\d+|three|five|ten) )?(?:(biggest|largest|strongest|smallest) )?econom(?:y|ies)(?: (?:in the world|on earth|worldwide))?(?: by gdp)?$/.exec(q)) && (m[1] || m[2])) { const n = { three: 3, five: 5, ten: 10 }[m[1]] || +m[1] || (/economies/.test(q) ? 5 : 1); return go('gdp', `${m[2] || 'biggest'} economy`, () => rank('gdp', m[2] === 'smallest', n)); }
    if ((m = /^(?:what is |what country (?:is|has) |which country (?:is|has) )?(?:the )?(second|third|fourth|fifth) (richest country|biggest economy|largest economy|most populated country|most populous country|largest population|biggest population)(?: in the world)?$/.exec(q))) { const nth = { second: 2, third: 3, fourth: 4, fifth: 5 }[m[1]]; k = /rich/.test(m[2]) ? 'pcap' : /econ/.test(m[2]) ? 'gdp' : 'pop'; return go(k, `${m[1]} ${m[2]}`, () => rank(k, false, 1, nth)); }
    if ((m = /^(?:what|which) (?:country|nation) (emits|produces|pollutes|releases|spends) (?:the )?(most|least)(?: (?:co2|carbon|carbon dioxide|money))?(?: on (?:its |the )?(?:military|defen[sc]e|army))?(?: in the world)?$/.exec(q)) && (m[1] === 'spends') === /military|defen|army/.test(q) && (m[1] === 'spends' || m[1] === 'pollutes' || /co2|carbon/.test(q))) { k = m[1] === 'spends' ? 'mil' : 'co2'; const low = m[2] === 'least'; return go(k, `${m[2]} ${M[k][3]}`, () => rank(k, low, 1)); }
    if ((m = RX_TOP.exec(q))) { k = m[2] === 'people' ? 'pop' : kind(m[2]); if (!k || (m[2] === 'people' && !/country|nation/.test(q)) || (k === 'net' && /users/.test(q))) return null; const low = /^(?:lowest|smallest|least|shortest|slowest|fewest)$/.test(m[1]) || (m[1] === 'worst' && /^(?:gdp|pcap|life|growth|lit|net)$/.test(k)) || (m[1] === 'best' && !/^(?:gdp|pcap|life|growth|lit|net)$/.test(k)); return /country|nation|world|worldwide|on earth|who has/.test(q) ? go(k, `${low ? 'lowest' : 'highest'} ${M[k][3]}`, () => rank(k, low, 1)) : null; }
    if ((m = /^(?:where|in (?:what|which) country) do people live (?:the )?(longest|shortest)(?: lives)?$/.exec(q))) return go('life', 'life expectancy', () => rank('life', m[1] === 'shortest', 1));
    // two countries
    if ((m = new RegExp(`^(?:compare|what is the difference between|difference between) (?:the )?(${ALL}) (?:of|in|for|between) (.+)$`).exec(q) || new RegExp(`^(?:what is |compare )?(?:the )?(${ALL}) (?:of|in|for) (.+ (?:vs|versus|compared to|against) .+)$`).exec(q))) { k = kind(m[1]); c = two(m[2].replace('compared to', 'vs')); return k && c ? go(k, `${M[k][3]} of ${c[0].name} and ${c[1].name}`, () => versus(k, c[0], c[1])) : null; }
    if ((m = new RegExp(`^(?:compare )?(?:the )?(.+? (?:vs|versus|and|with|to) .+?)(?:s)? (${ALL})$`).exec(q)) && (c = two(m[1])) && /^compare| (?:vs|versus) /.test(q)) { k = kind(m[2]); return k ? go(k, `${M[k][3]} of ${c[0].name} and ${c[1].name}`, () => versus(k, c[0], c[1])) : null; }
    if ((m = /^(?:is|are) (.+?) (richer|wealthier|poorer) than (.+)$/.exec(q))) { const a = landOf(m[1].replace(/^the /, '')), b = land(m[3]); return a && b && a !== b ? go('pcap', `${a.name} and ${b.name}`, () => versus('pcap', a, b, m[2] === 'poorer', m[2] === 'poorer' ? 'less' : 'more')) : null; }
    if ((m = /^(?:which|what|who)(?: country)? is (richer|wealthier|poorer) (.+)$/.exec(q))) { c = two(m[2]); return c ? go('pcap', `${c[0].name} and ${c[1].name}`, () => versus('pcap', c[0], c[1], m[1] === 'poorer')) : null; }
    if ((m = new RegExp(`^does (.+?) have (?:a |an )?(higher|bigger|larger|lower|smaller|more|less|better|worse) (${ALL}) than (.+)$`).exec(q))) { k = kind(m[3]); const a = landOf(m[1]), b = land(m[4]), low = /^(?:lower|smaller|less)$/.test(m[2]); return k && a && b && a !== b && !/better|worse/.test(m[2]) ? go(k, `${M[k][3]} of ${a.name} and ${b.name}`, () => versus(k, a, b, low, low ? 'less' : 'more')) : null; }
    if ((m = new RegExp(`^(?:which|what|who)(?: country)? has (?:a |an |the )?(higher|bigger|larger|lower|smaller|more|less) (${ALL}) (.+)$`).exec(q))) { k = kind(m[2]); c = two(m[3]); return k && c ? go(k, `${M[k][3]} of ${c[0].name} and ${c[1].name}`, () => versus(k, c[0], c[1], /^(?:lower|smaller|less)$/.test(m[1]))) : null; }
    // one country, other words
    if ((m = new RegExp(`^how rich is (.+?)${NOW}$`).exec(q))) { c = land(m[1]); return c ? go('pcap', c.name, () => single('pcap', c)) : null; }
    if ((m = new RegExp(`^how long do people (?:live|usually live|normally live) in (?:the )?(.+?)${NOW}$`).exec(q))) { c = where(m[1]); return c ? go('life', c.name, () => single('life', c)) : null; }
    if ((m = new RegExp(`^how (?:fast|much) (?:is|did) (?:the )?(?:(economy|population) of (.+?)|(.+?) (economy|population)) (?:growing|grow|grown)${YEAR}${NOW}$`).exec(q))) { c = where(m[2] || m[3]); k = (m[1] || m[4]) === 'population' ? 'popgrow' : 'growth'; return c ? go(k, c.name, () => single(k, c, m[5])) : null; }
    if ((m = new RegExp(`^(?:how many|what (?:percent|percentage|share) of) (?:the )?people (?:in (?:the )?(.+?) )?(?:use|have|are on|have access to) (?:the )?internet(?: in (?:the )?(.+?))?${NOW}$`).exec(q))) { c = m[1] || m[2] ? where(m[1] || m[2]) : where('world'); return c ? go('net', c.name, () => single('net', c)) : null; }
    if ((m = new RegExp(`^(?:how many|what (?:percent|percentage|share) of) (?:the )?people (?:in (?:the )?(.+?) )?(?:live|are|living) in (?:extreme )?poverty(?: in (?:the )?(.+?))?${NOW}$`).exec(q))) { c = m[1] || m[2] ? where(m[1] || m[2]) : where('world'); return c ? go('pov', c.name, () => single('pov', c)) : null; }
    if ((m = new RegExp(`^how much (?:co2|carbon|carbon dioxide) (?:does|do) (?:the )?(.+?) (?:emit|produce|put out|release)(?: (?:a|per|each|every) year)?$`).exec(q))) { c = where(m[1]); return c ? go('co2', c.name, () => single('co2', c)) : null; }
    if ((m = new RegExp(`^how much (?:does|do) (?:the )?(.+?) spend on (?:the |its )?(?:military|defen[sc]e|army)(?: (?:a|per|each|every) year)?$`).exec(q))) { c = where(m[1]); return c ? go('mil', c.name, () => single('mil', c)) : null; }
    if ((m = new RegExp(`^how is (?:the )?(?:(.+?) )?economy(?: of (.+?))?(?: doing| going| growing)?${NOW}$`).exec(q))) { c = m[1] || m[2] ? where(m[1] || m[2]) : land('the us'); return c ? go('growth', `the economy of ${c.name}`, () => single('growth', c)) : null; }
    if ((m = new RegExp(`^how long do (?:the )?(.+?) live(?: on average)?$`).exec(q)) && !/people/.test(m[1])) { c = landOf(m[1]); return c ? go('life', c.name, () => single('life', c)) : null; }
    if ((m = new RegExp(`^(?:how many|what (?:percent|percentage|share) of) people are (?:unemployed|out of work|jobless) in (?:the )?(.+?)${NOW}$`).exec(q))) { c = where(m[1]); return c ? go('unemp', c.name, () => single('unemp', c)) : null; }
    if (/^what (?:percent|percentage|share) of the world(?:s population)? (?:lives|is|live|are) (?:living )?in (?:extreme )?poverty$/.test(q)) return go('pov', 'the world', () => single('pov', where('world')));
    if ((m = /^how many (?:babies|children|kids) (?:are born per woman|does (?:a|the average) woman have|do women have) in (?:the )?(.+)$/.exec(q))) { c = where(m[1]); return c ? go('fert', c.name, () => single('fert', c)) : null; }
    if ((m = RX_OF.exec(q.replace(/ (of|for) an? (?=[a-z]+$)/, ' $1 ')))) { k = kind(m[1]); c = where(m[2]); if (k === 'pop' && !m[3]) return null; if (k && c) return go(k, `${M[k][3]} of ${c.name}`, () => single(k, c, m[3])); }
    if ((m = RX_ITS.exec(q))) { c = where(m[1]); k = kind(m[2]); if (k === 'pop' && !m[3]) return null; if (k && c) return go(k, `${M[k][3]} of ${c.name}`, () => single(k, c, m[3])); }
    if ((m = RX_BARE.exec(q)) && !/^what is (?:inflation|unemployment)$/.test(q)) { k = kind(m[1]); c = land('the united states'); return go(k, `${M[k][3]} of ${c.name}`, () => single(k, c, m[2])); }
    return null;
  }
  return { match };
}
