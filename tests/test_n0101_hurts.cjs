// The mistakes that hurt most in the 12-31 talks, and the everyday lines of 01-01: a memory nobody told, a secret that stays after "forget that", a debt denied, a task that does not move.      node tests/test_n0101_hurts.cjs
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), WEB = path.join(__dirname, '..', 'tools', 'web_public');
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css' };
// [what he says, must be in the answer, must not be in it]
const TALKS = [
  [['sam owes me 40', /Sam owes you/], ['she said its too expensive', /too much|spend|price|\$/i, /Sam said/], ['they said yes', /who said yes/i, /Sam said/], ['he wants to pay half', /half/i]],
  [['sam owes me 40', /Sam/], ['who is the president', /./, /chat\)/], ['how old is he', /./, /Sam/], ['how tall is he', /./, /Sam/]],
  [['my gym code is 4471', /4471/], ['forget that', /Forgotten/], ['whats my gym code', /./, /4471/], ['undo', /4471/]],
  [['my gym code is 4471', /4471/], ['whats my gym code', /4471/], ['forget that', /Forgotten/], ['whats my gym code', /./, /4471/]],
  [['i owe mike 30', /Mike/], ['who do i owe', /Mike/, /nobody/i], ['who owes me money', /./, /Mike/]],
  [['add task call the dentist tomorrow at 9', /dentist/i], ['push the dentist to next week', /dentist/i, /starter|\$1,500|is the dentist/i], ['push call the dentist to next week', /./, /starter|\$1,500/i]],
  [['they said yes', /who said yes/i], ['marcus owns a tile shop', /Marcus/, /starter, 3D/i]],
  [['hi jarvis, how was your day', /./], ['what should i focus on tonight', /./, /Rested/]],
  // the everyday lines of 01-01: on means on, a booking can be moved, a town is a town, and the sums are done here
  [['turn on the bedroom lights', /Bedroom Lights On/, /turned off/], ['turn off the lights', /turned off/, /turned on/], ['are you listening', /./, /did not catch|guessing/], ['open spotify', /^Spotify/], ['open my email', /Email: tap/], ['open my bank', /no door to Bank/, /\+ button/]],
  [['do i need a jacket', /city/i], ['flip a coin', /^(?:Heads|Tails)/, /weather/i], ['what should i wear to a wedding', /suit|dress/i, /city|weather/i]],
  [['i need a haircut friday at 3', /Haircut/], ['move the haircut to 4', /4:00 PM/, /no task like/], ['no', /./], ['push my haircut to 5', /5:00 PM/, /no task like/]],
  [['i need to call my mom tomorrow', /call my mom/i], ['cancel everything for tomorrow', /call my mom/i, /already clear/], ['drop the task call my mom', /^Off your list: call my mom/, /Which task/]],
  [['whats 3/4 of 200', /^150/], ['split $86.40 four ways with 20% tip', /\$25\.92 each/], ['whats 2 and a half times 80', /^200/], ['how many hours between 9:15 and 5:45', /^8 hours and 30 minutes/], ['if i make 3 sales a month at 1500 how much is that a year', /\$54,000/], ['how much is left of 200 if i spend 45', /^\$155/], ['what is a drawdown', /highest point/], ['explain the 4% rule', /savings/], ['split 90 four ways', /\$22\.50/]],
  [['add milk, eggs and 2 lbs of flour', /2 lbs of flour/], ['get bread and a dozen eggs', /dozen eggs/], ['when does the market open', /^NQ is/]],
  // loose words that have a tool (jarvis/loose.js)
  [['whats the capital of peru', /^Lima/], ['lima is the capital of what', /^Peru/], ['read it to me', /^Peru/], ['mute', /^Muted/], ['unmute', /^Voice on/]],
  [['i did 30 pushups', /^Kept: 30 push-ups\./], ['did 3 sets of 10 pushups', /60 push-ups/], ['how many pushups today', /^60 push-ups today/], ['i drank 2 glasses of water', /2 glasses/], ['how much water today', /^2 glasses today/]],
  [['i made 60 saturday mowing', /\$60 in, for mowing/], ['i made 40 in tips', /\$40 in, for tips/], ['spent 5 on coffee and remind me to call dad tomorrow', /\$5 for coffee[\s\S]*call dad/i, /Step 2/], ['what did i spend today', /\$5 today/]],
  [['my goal is 3 clients by march', /Your goal/], ['make it 5', /now: 5 clients by march/i], ['what are my goals', /5 clients/], ['drop that goal', /^Let go/]],
  [['set a timer for 10 minutes', /10 minutes, started/], ['pause the timer', /^Paused/], ['resume it', /started\./]],
  [['start a packing list', /packing/i], ['add socks and a charger to packing', /packing list: socks, a charger/], ['whats on my packing list', /socks, a charger/]],
  [["tony's number is 410-555-0142", /0142/], ['call him', /^(?:Tony: 410-555-0142|Call(?:ing)? Tony)/, /who\b/]],
  [['write an email to a roofer about his slow site', /Subject/], ['shorter', /^Shorter\./, /from now on/]],
  [['every morning tell me the weather', /every day/i, /Which city/]],
  // an order is never a fact about somebody; a cup is a cup; a season has a day
  [['build a website for a bakery called Sweet Oak', /Sweet Oak/, /^Noted|is the website/], ['how many ounces in a cup', /8 (?:fluid )?ounces/], ['how many days until summer', /June 21/], ['marcus owns a tile shop called Blue Slate', /Blue Slate/]],
  // a built page is changed by talking, and "her name" is hers
  [['build a website for a bakery called Blue Crumb', /Blue Crumb (?:has a page|is up)/], ['make the button bigger', /buttons? (?:is|are) bigger/], ['change the headline to Fresh bread daily', /Fresh bread daily/], ['add their hours 7 to 3', /7 AM to 3 PM/], ['show me', /Blue Crumb/], ['undo that', /./, /\bI cannot\b/]],
  [['my sister got a new job', /new job/], ['whats her name', /never told me (?:who|the name of) your sister/, /Jarvis/], ['my sister is Dana', /Dana is your sister/], ['whats her name', /Dana/, /Jarvis/], ['whats my sisters name', /Dana/]],
  // the day, and a talk that goes on with its own numbers
  [['happy new year jarvis', /Happy New Year/], ['whats 15 percent of 2500', /375/], ['and if i close 4 of those', /1,500/], ['my truck payment is 412 on the 15th', /412/], ['what bills do i have', /\$412 a month/], ['how much is that a year', /\$4,944 a year/]],
  [['how do i make 500 dollars this week', /website/i], ['which one is fastest', /\$750/], ['ok lets do that one', /find me five/], ['translate good morning to spanish', /buenos d[ií]as/i], ['how do you say thank you', /Gracias/i]],
];
(async () => {
  const s = http.createServer((q, r) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f)); }); await new Promise((k) => s.listen(0, '127.0.0.1', k));
  const b = await chromium.launch({ args: ['--disable-gpu', '--disable-3d-apis'] }); let ok = 0, n = 0; const URL = `http://127.0.0.1:${s.address().port}/renaissance/more.html?nointro=1`;
  const talk = async (L) => { const c = await b.newContext({ viewport: { width: 402, height: 874 }, timezoneId: 'America/New_York', serviceWorkers: 'block' }), p = await c.newPage(); await c.route((u) => u.hostname !== '127.0.0.1', (q) => q.abort());
    await p.goto(URL); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus && window.JKNOWS, null, { timeout: 60000, polling: 200 });
    for (const [q, yes, no] of L) { const a = await p.evaluate(async (x) => { const r = await window.JARVIS_SMART.ask(x); return String((r && r.text) || ''); }, q), good = a && yes.test(a) && !(no && no.test(a)); n++; if (good) ok++; else console.log(`FAIL "${q}" -> ${a.slice(0, 160)}`); } await c.close(); };
  const Q = [...TALKS]; await Promise.all([0, 1].map(async () => { while (Q.length) await talk(Q.shift()); })); await b.close(); s.close(); console.log(`${ok}/${n}`); process.exit(ok === n ? 0 : 1);
})();
