// Home Screen app service worker: works offline with the last data it saw.
// Page + data.json + home.json: network-first (fresh when online, cached copy offline). Versioned files (?v=...): cache-first, and a
// new version of a file (fx.js?v=<hash> after a rebuild, runs/<id>.json?v=<hash> and writeups/<slug>.md?v=<hash> after a
// new backtest or write-up) drops the old one from the cache, so a run or write-up opened once stays readable offline.
// Everything else: cached copy at once, refreshed in the background.
// Phone notifications (Web Push from the cloud monitor and the PC bot, engine/push.py): every push shows a notification and
// counts on the app badge; a tap opens the app at the notice (#/activity/<key>). A kind muted in Settings (more.js, stored at
// ./__notify-prefs in the badge cache) is still shown (a phone must show every push) but silently and without the badge.
// A data.json / home.json served from the cache because the network failed carries "x-le-cache: 1" (the app's offline banner).
// v15 (2026-10-21): live.js + the PC's live.json (network-only, see the fetch handler).
// v16 (2026-10-21): intel.js (Trades > Trade intel) + intel.json (versioned by the build time, like runs/<id>.json).
// v18 (2026-10-21): brain.js (Today > Bot Brain + the Home tile), live.pc.brain from live.json.
// v19 (2026-10-21): alerts.js; a push with "silent" (level silent, engine/alerts_plus.py) rings no sound; a critical push
// with "ack" gets a "Got it" action (where the phone shows actions) that posts the ack to the relay; a tap opens #/ack/<id>.
// v20 (2026-10-21): perfcore.js + perf.js (Money > Performance).
// v21 (2026-10-21): Bot Brain is its own bottom tab (brain.js v2).
// v22 (2026-10-22): secondcore.js + second.js (System > Second strategies, PAPER), alerts.js v2 (kind "second").
// v24 (2026-10-22): secondcore.js v3 (Account B card: its own account + eval tracker).
// v25 (2026-10-22): secondcore.js v4 (go / no-go scorecard: paper result vs the expected range, engine/second_scorecard.py).
// v26 (2026-10-22): scalecore.js + scale.js (Money > Scaling plan, engine/scale_plan.py).
// v27 (2026-10-22): ATLAS (strategy 2, the 25K) is its own bottom tab (second.js v3, secondcore.js v5 SecondUI.atlas), the
// Home two-strategy cards (LIT · 50K / ATLAS · 25K), Strategy folds into More, brain.js v4 / alerts.js v3 (ATLAS names), hub.js v5.
// v28 (2026-10-23): secondcore.js v6 (ATLAS page: candidate members (paper), the stop hunts sh_asia / sh_trend with brain + go / no-go).
// v29 (2026-10-23): tradepics.js (trade pictures: engine/trade_chart.py PNGs in charts/, data.json "charts"), secondcore.js v7
// (each ATLAS / candidate brain card shows its latest trade picture, the ATLAS page a "Trade pictures" strip), brain.js v5 and
// second.js v4 (LIT pictures on the Bot Brain and Trades pages). charts/<key>/<id>.png?v=<hash>: cache-first like other ?v= files.
// v30 (2026-10-25): goals.js (Home > Goals card + Today's plan card, #/goals, data.json "goals" from engine/goals.py) and
// features.js (the new More hub, #/features "What's new / All features", week calendar, last 10, health lights, eval
// timeline, ATLAS setup stats, offline badge, haptics, scroll-to-top). New cache name so every iPhone refreshes.
// v33 (2026-10-25): K3 icon (v32) + clean.js (the calm layout: five tabs Home · Trades · ATLAS · Money · More, a short Home, one grouped More
// list with Advanced collapsed, 3D off by default), hub.js v6, more.js v3. New cache name so every iPhone refreshes.
// v34 (2026-10-25 PM): the LIT bot is named "Zlarior" (display name only): tabs Home · Zlarior · ATLAS · Money · More, each bot tab
// holds all of that bot (sections: Zlarior Today · Brain · Trades · Plan · Results · Strategy; ATLAS Today · Brain · Trades · Setups ·
// Results), clean.js v2 and the renamed labels. New cache name so every iPhone refreshes.
// v35 (2026-10-25 PM): hub.js v8: Money > "Funded & payouts" card (data.json "funded_life", engine/funded_life.py: buffer bar,
// cycle profit, 50% consistency gauge, payout-ready date, payouts n/5). New cache name so every iPhone refreshes.
// v35 (2026-10-25 PM): learning.js + learncore.js (Zlarior > Results > Learning, ATLAS > Results > Learning: live vs backtest,
// real-fill costs, weekly reviews, "The bot suggests"; data.json "learning_live", engine/live_learning.py), clean.js v3.
// v36 (2026-10-25 PM): funded & payouts card (v35 funded) + Learning pages (v35 learning) merged.
// v37 (2026-10-26): board.js + boardcore.js (Home "Right now" cut and #/board, the live board: right now per account, today's
// map, bot health strip, week and eval odds, trade log with pictures + CSV; data.json / live.json "board", engine/live_board.py).
// v38 (2026-10-26 PM): ATLAS's funded account on the ATLAS page / Home card (secondcore.js) and the live board
// (boardcore.js): the MFFU payout tracker (engine/account_b.py stage "funded"). New cache name so every iPhone refreshes.
// v39 (2026-10-26 PM): moneycore.js + goals.js v3 (Road to $10K / Stingray 3LT: "My goals" at the bottom of the Home Goals
// card and #/goals, the 9-account stack and the next action; data.json goals.money / live.json money, engine/money_goal.py).
// v40 (2026-10-28): realcore.js + real.js (Home "Today · real accounts" cards + Safety, Money > Real results #/real; data.json /
// live.json board.real, engine/live_board.py), boardcore.js v2 and tradepics.js v2 (PAPER figures carry their REAL twin), clean.js (Home link + Money strip; ?v=3 kept, the new cache name refreshes it).
// v41 (2026-10-28 PM): realcore.js v2 + real.js v2: the 3D / glass look on the Home "Today · real accounts" cards, Safety
// and #/real (neon per account, glowing gauges and health ring, count-ups, the equity curve over a perspective floor).
// v42 (2026-10-28): liveview.js + liveviewchart.js + liveview.css (Live View, #/liveview: the PC's liveview.json from the live
// branch, cross-origin = never cached here), live.js v2, clean.js (Live View in More > Today; ?v=3 kept, the new cache name refreshes it). New cache name so every iPhone refreshes.
// v43 (2026-10-29): deep space (space.css: the static CSS sky + glass; fx.js space.js: Earth, the eclipse, the Sun, stars, the
// bots' satellites, shooting stars on closed trades; 3D on by default), Mission Control (missioncore.js + mission.js +
// mission.css, #/mission and the Home strip), liveviewchart.js / liveview.css (the market-structure layer), clean.js (Mission Control in More > Today; ?v=3 kept, the new cache name refreshes it).
// v44 (2026-10-29): the Holodeck (holo.js + holocore.js + holo.css, #/holo: the day in 3D, every fill at its exact second and
// price, the trades as glass volumes, each setup step by step, what every bot is thinking, replay; holo.json / holo_hist.json
// from the live branch, cross-origin = never cached here; fx.js holo.js: the 3D scene). New cache name so every iPhone refreshes.
// v45 (2026-10-29 night): the BLITZ bottom tab (six tabs: Home · Zlarior · ATLAS · BLITZ · Money · More; blitz.js + blitzcore.js,
// #/blitz/<part>: Today · Brain · Trades · Results · Rules · Go live), the Mind (mindcore.js, #/mind + cards on each bot's Brain and
// Home), Trader's deck (deckcore.js, #/deck: risk meter, next 24 h, eval odds from today's balance, real P&L calendar, trade journal,
// notification center, since you last looked, Holodeck replays), holo.js (#/holo/<day> opens that day), clean.js (the sixth tab;
// ?v=3 kept, the new cache name refreshes it). New cache name so every iPhone refreshes.
// v46 (2026-10-30 night 3, "organized, clean ... shock me"): statuscore.js + polish.js + polish.css (one status bar, the three
// account cards with eval rings + sparklines, what matters now, the Sunday open card, quick tiles, everything else folded;
// one section order on every bot tab: Today · Brain · Trades · Results · Rules; Money = real money only; the search palette;
// the motion system and the once-a-day intro). New cache name so every iPhone refreshes (clean.js?v=5 kept).
// v49 (2026-10-31, Jarvis would not open): this worker covers the whole site, so it stays out of the other apps' folders
// (jarvis/, planner/: each has its own worker and saved copy) and only ever deletes its own old caches (le-public-*);
// before, it erased Jarvis's and the Planner's saved copies and stored their pages as Zenith's.
// v50 (2026-11-01, Zenith mode in Jarvis): embed.js (the settings code, Zenith inside Jarvis: jarvis/zenith-mode.js) and
// index.html's head (inside a Jarvis frame: the safe areas Jarvis gives, no intro). A notification tapped while Jarvis runs
// (Zenith shown in its frame) moves that frame to the notice and asks Jarvis for Zenith mode; Zenith's own window as before.
// v50 (2026-11-01, the white-screen class, found by the QA phone test): the page, data.json and home.json never wait on a
// slow site for more than NAV_WAIT_MS when a saved copy exists (the late answer still refreshes the copy), a site that
// answers 404 / 5xx (GitHub's "Site not found") gets the saved copy too (data flagged x-le-cache like offline), a versioned
// file the site does not give falls back to the version saved before, and with no copy and no site the page is a small
// dark Retry page, never white. Only the app's own page is a "page": a picture or a write-up opened in a tab is cached
// under its own address (it used to be saved as index.html). A page answered from the saved copy gets its data.json /
// home.json from the copy at once too (for 30 s, per page: its client id), refreshed in the background.
// v51 (2026-11-03, night quest "the best trading dashboard there is"): procore.js + pro.js (the Scorecard, #/pro/<part>: Zenith
// score, expectancy in $, eval pace, underwater vs the MFFU floor, playbook, what-if sizing, $ by tag; Zlarior > Results
// first chip, More > Insight, a Home card), hub.js v9 (journal tags), clean.js (?v=3 kept, the new cache name refreshes it).
// OTHER_APPS: + the OLYMPUS app folders (datacity/ ... tyche/) and their shared olympus/ kit, never handled
// or cached here. live.json stays network-only. New cache name so every iPhone refreshes.
// v52 (2026-11-03 day, "way higher quality, 3D UI effects ... organized, like a maid swept"): zenithcore.js + zenith.js +
// zenith.css (the breadcrumb on every page, one card system / spacing scale / empty state, glass cards with an edge light and
// a small 3D tilt, numbers that count to their new value, Home's money line + the 3D equity energy ribbon, View Transitions
// between pages, the shared 3D quality key jfx, Olympus themes through one token function). OTHER_APPS unchanged.
// v54 (2026-11-03 night, owner: "room to floor should be directly what the drawdown is"): every eval card shows "Drawdown left
// $X of $max loss" (the real MFFU account first, not the cloud paper ledger) and no "session X of 10" bars (boardcore, realcore,
// missioncore, goals, hub, more, extras, litkit, second, statuscore, procore, blitzcore, fleet, launch, hermes/cards).
// v107 (2026-11-17, owner: "each tab way better in words"): plainer $-first words in moneycore, moneynowcore, secondcore,
// second, liveview, live_panel, main.js subtitles. OTHER_APPS unchanged.
// v270 (2026-12-08, Project Omega): + 'omega/' + 'research/' (hub.json, now published) in OTHER_APPS (the new Immersive screens: Titan, Capital, Prometheus, ...;
// network first through the app cache like world/ and brain/).
const CACHE = 'le-public-v493';
const NAV_WAIT_MS = 3500;
const APP_WAIT_MS = 2500;   // an app folder's page or file: 2.5 s, then the saved copy (12-26)
const SOFT_WAIT_MS = 1200;  // a data or code file without a ?v=: the site gets 1.2 s, then the saved copy (12-26)
const PAGE_WAIT_MS = 2000;   // any other page a person opens: the site gets 2 s, then the saved copy (12-18, below)
let SLOW_UNTIL = 0;       // the site was just slow (the page waited NAV_WAIT_MS): data.json / home.json then wait 0.4 s, not 3.5 s
const COPY_CLIENTS = new Map();   // a page (client id) answered from the saved copy -> until when its data.json / home.json are too
const BADGE = 'le-badge', BADGE_URL = './__badge';
const OTHER_APPS = ['gate/', 'hub/', 'jarvis/', 'planner/', 'kalshi/', 'datacity/', 'mind/', 'tree/', 'oracle/', 'odeon/', 'fates/', 'hermes/', 'prometheus/', 'tyche/', 'pantheon/', 'olympus/', 'arena/', 'bridge/', 'ares/', 'plutus/', 'athena/', 'forum/', 'labyrinth/', 'argus/', 'nemesis/', 'chronos/', 'hephaestus/', 'cities/', 'kalshicity/', 'settings/', 'inbox/', 'ledger/', 'journal/', 'observatory/', 'atlascity/', 'delphi/', 'pnyx/', 'pc/', 'atlas/', 'hestia/', 'demeter/', 'apollo/', 'hera/', 'dionysus/', 'clio/', 'mint/', 'mintcity/', 'mercury/', 'chrysos/', 'sibyl/', 'oikos/', 'arbiter/', 'stoa/', 'aegis/', 'lyceum/', 'nike/', 'kronos/', 'moirai/', 'epilogue/', 'argo/', 'kratos/', 'pythia/', 'gallery/', 'kairos/', 'compass/', 'pheme/', 'harmonia/', 'helios/', 'ergasterion/', 'archive/', 'pinakes/', 'colosseum/', 'nq/', 'pillars/', 'symposium/', 'herald/', 'polis/', 'agency/', 'business/', 'trading/', 'assets/', 'board/', 'why/', 'widget/', 'warroom/', 'brain/', 'world/', 'omega/', 'research/', 'aether/', 'deepfield/', 'kalshilab/', 'memelab/']; // own folders (own workers or none): never handled or cached here
const OWN_WORKER = ['jarvis/', 'kalshi/', 'hub/manual'];   // these folders have their own service worker (a worker a folder registers itself takes over its own scope anyway)
const APP_CACHE = 'le-apps-v1', APP_MAX = 400;                          // not 'le-public-*': a cache-name bump keeps the apps' last copies
let APP_TRIM_AT = 0;                                                     // trim the app cache at most every 10 s (not per request)
const appKey = (req) => { const u = new URL(req.url); u.searchParams.delete('t'); return u.href; };   // a ?t= cache-buster = one copy per file
const appCopy = (req) => caches.open(APP_CACHE).then((c) => c.match(appKey(req)).then((hit) => hit || c.match(req, { ignoreSearch: true })));
const appNet = (req) => fetch(req).then((r) => {
  if (r && r.ok && r.type === 'basic') { const c = r.clone(); caches.open(APP_CACHE).then((x) => x.put(appKey(req), c).then(() => {
    if (Date.now() < APP_TRIM_AT) return null;
    APP_TRIM_AT = Date.now() + 10e3;
    return x.keys().then((ks) => (ks.length > APP_MAX ? Promise.all(ks.slice(0, ks.length - APP_MAX).map((k) => x.delete(k))) : null));
  })).catch(() => null); }
  return r;
});
// 12-26 (q-links): on a weak signal an app page waited for the site without a limit though its copy was on the phone (white screen). With a copy
// the site now gets APP_WAIT_MS, like every other page; the late answer still refreshes the copy.
const appNetFirst = async (req) => {
  const net = appNet(req), late = new Promise((ok) => setTimeout(() => ok('slow'), APP_WAIT_MS));
  try {
    const r = await Promise.race([net, late]);
    if (r !== 'slow') {
      // a page of an app folder the site answers with 404 (GitHub's white page, mostly while it updates): the last good copy, if there is one
      if (r && r.status === 404 && req.mode === 'navigate') { const old = await caches.open(APP_CACHE).then((c) => c.match(appKey(req))).catch(() => null); if (old) return flagged(old); /* app404 */ }
      return r;
    }
    const hit = await appCopy(req).catch(() => null);
    return hit ? flagged(hit) : await net;
  } catch (_) {
    const hit = await appCopy(req).catch(() => null);
    return hit ? flagged(hit) : req.mode === 'navigate' ? offlinePage() : Response.error();
  }
};
const SHELL = ['./', './index.html', './manifest.webmanifest', './icons/icon-192.png?v=p111030', './icons/apple-touch-icon.png?v=p111030', './icons/icon-512.png?v=p111030', './zenith-icon.webp?v=1'];
self.addEventListener('install', (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).catch(() => null)); self.skipWaiting(); });
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => (k.startsWith('le-public-') && k !== CACHE) || (k.startsWith('le-pocket-') && k !== ENGINE)).map((k) => caches.delete(k)))));
  self.clients.claim();
});
const prune = (u) => caches.open(CACHE).then((c) => c.keys().then((ks) => ks.forEach((k) => {
  const ku = new URL(k.url); if (ku.pathname === u.pathname && ku.search !== u.search) c.delete(k);
}))).catch(() => null);
const OFFLINE = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
  + '<meta name="theme-color" content="#07080c"><meta name="color-scheme" content="dark"><title>Zenith</title><style>html,body{height:100%;margin:0;background:#07080c;'
  + 'color:#eef1f8;font:16px/1.45 -apple-system,system-ui,sans-serif}main{min-height:100%;display:grid;place-items:center;text-align:center;padding:24px}'
  + 'p{color:#a9b1c3;margin:8px 0 18px}button{height:44px;padding:0 22px;border-radius:13px;border:0;background:#6d7cff;color:#fff;font:inherit;font-weight:650}'
  + '</style></head><body><main><div><b>Zenith can’t load right now</b><p>The site is not answering. Check your connection, then try again.</p>'
  + '<button onclick="location.reload()">Retry</button></div></main></body></html>';
const offlinePage = () => new Response(OFFLINE, { status: 200, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' } });
const flagged = (hit) => hit.blob().then((b) => { const h = new Headers(hit.headers); h.set('x-le-cache', '1'); return new Response(b, { status: 200, headers: h }); });
const older = (req) => caches.open(CACHE).then((c) => c.match(req, { ignoreSearch: true })).catch(() => undefined);
// THE OPENING FILM (owner 12-17), the one-film intro (12-18) and its song: renaissance/assets/olympus-cascade*.mp4 / .webp, olympus-intro*.mp4, olympus-song*.m4a are left to the browser (never answered or stored
// here): Home keeps its own saved copy (Cache API 'le-film-v1', read as a blob: URL, so no byte-range answer is ever built here; an
// iPhone is picky about those). 'le-film-v1' is not 'le-public-*', so a version bump never deletes it.
const isFilm = (url) => /^\/(?:[\w.-]+\/)*renaissance\/assets\/olympus-(?:cascade|reel|intro|song)[\w.-]*\.(?:mp4|webp|m4a)$/.test(url.pathname);
// JARVIS's engine inside the phone (jarvis/pocket/py/: Python itself, about 6 MB on the way, the same bytes until its version changes): fetched once, then
// always from the phone, in its own cache that an update of the site never empties. The same lines in both workers (sw.js and jarvis/sw.js).
const ENGINE = 'le-pocket-314.0.8', isEngine = (u) => u.pathname.includes('/jarvis/pocket/py/');
const engine = async (req) => { const c = await caches.open(ENGINE), hit = await c.match(req, { ignoreSearch: true }); if (hit) return hit; const r = await fetch(req); if (r.ok) c.put(req, r.clone()).catch(() => null); return r; };
self.addEventListener('fetch', (e) => {
  const req = e.request, url = new URL(req.url);
  // live.json (live.js: the PC's minute-by-minute file on api.github.com / raw.githubusercontent.com) is network-only:
  // never cached, never answered from a cache (an old copy would look live). Cross-origin requests are not touched anyway.
  if (req.method !== 'GET' || url.origin !== location.origin || url.pathname.endsWith('live.json') || url.pathname.endsWith('status_feed.json')) return;
  const home = new URL(self.registration.scope).pathname, rel = url.pathname.slice(home.length);
  if (!url.pathname.startsWith(home)) return;                       // outside the site (the PC's /api/...): never handled here
  if (isEngine(url)) { e.respondWith(engine(req)); return; }
  if (isFilm(url)) return;                                          // the opening film: the browser's own path (Home keeps its copy)
  if (OTHER_APPS.some((d) => rel === d.slice(0, -1) || rel.startsWith(d))) {
    // perf/offline 2026-11-20: an app folder = network FIRST (online: exactly as before, always fresh), its last good copy when the
    // network fails (offline after one visit). The apps with their own worker (OWN_WORKER) are never touched.
    // 12-25: JARVIS lives on renaissance/more.html (this worker's page) but thinks with jarvis/*.js, which jarvis/sw.js never sees from there:
    // his files are kept here too (network first, the last good copy without signal), so he still answers offline. Pages of jarvis/ stay its own.
    const brain = rel.startsWith('jarvis/') && req.mode !== 'navigate' && /\.(?:js|css|json|webp|zip|py)$/.test(rel);
    if ((!brain && OWN_WORKER.some((d) => rel === d.slice(0, -1) || rel.startsWith(d))) || req.headers.has('range')) return;   // range = audio/video: the browser's own path
    // 12-30: his own code with a version tag (tools/bump_versions.py): the copy with that very tag answers at once, and is fetched again behind it (a copy caught in the middle of an update heals by the next open)
    if (brain && url.searchParams.has('v') && /\.js$/.test(rel)) { e.respondWith(caches.open(APP_CACHE).then((c) => c.match(appKey(req))).catch(() => null).then((hit) => { if (!hit) return appNetFirst(req); try { e.waitUntil(appNet(req).catch(() => null)); } catch (_) { /* next time */ } return hit; })); return; }
    e.respondWith(appNetFirst(req));
    return;
  }
  if (url.searchParams.has('t') && !url.pathname.endsWith('data.json') && !url.pathname.endsWith('home.json')) return;   // a ?t= poll: network only, never stored
  const put = (key, res) => { if (res && res.ok) { const c = res.clone(); caches.open(CACHE).then((x) => x.put(key, c)).catch(() => null); } return res; };
  const isData = url.pathname.endsWith('data.json') || url.pathname.endsWith('home.json'), isPage = rel === '' || rel === 'index.html';
  if (isData || isPage) {
    const key = isData ? (url.pathname.endsWith('home.json') ? './home.json' : './data.json') : './index.html';
    e.respondWith((async () => {
      const net = fetch(req).then((r) => put(key, r));
      e.waitUntil(net.then(() => null, () => null));                // a late answer still refreshes the saved copy
      const copy = (await caches.match(key)) || (isPage ? await caches.match('./') : undefined);
      const saved = () => {
        if (isPage && e.resultingClientId) {                          // that page's data then comes from the copy at once
          const now = Date.now();
          for (const [k, t] of COPY_CLIENTS) if (t < now) COPY_CLIENTS.delete(k);
          COPY_CLIENTS.set(e.resultingClientId, now + 30e3);
        }
        return isData ? flagged(copy) : copy;
      };
      if (isData && copy && e.clientId && (COPY_CLIENTS.get(e.clientId) || 0) > Date.now()) return saved();   // the late answer refreshes it
      try {
        // network first; with a saved copy it gets NAV_WAIT_MS to answer (an iPhone app is white while it waits)
        const wait = isData && Date.now() < SLOW_UNTIL ? 400 : NAV_WAIT_MS;
        const r = await (copy ? Promise.race([net, new Promise((ok) => setTimeout(() => ok('slow'), wait))]) : net);
        if (r === 'slow') SLOW_UNTIL = Date.now() + 60e3;
        if (r !== 'slow' && r && r.ok) { SLOW_UNTIL = 0; return r; }
        if (copy) return saved();                                    // slow, or the site answers 404 / 5xx
        return isPage ? offlinePage() : r;                           // no copy yet and no proper answer
      } catch (_) {
        return copy ? saved() : isPage ? offlinePage() : Response.error();
      }
    })().catch(() => (isPage ? offlinePage() : Response.error())));
    return;
  }
  // 12-18 (the owner's phone opened Home as the copy saved before an update: the old page asked for deck.css, deleted that night, and
  // drew unstyled): every page a person opens (a navigation) is network FIRST, like the start page above. The site gets PAGE_WAIT_MS,
  // then the saved copy (slow / offline / 404 / 5xx); a late answer still refreshes the copy. So a page is never one update behind,
  // and a newer page never meets an older one's files. Files (?v=) and the rest below stay cache first: tab switches stay instant.
  if (req.mode === 'navigate') {
    e.respondWith((async () => {
      const net = fetch(req).then((r) => put(req, r));
      e.waitUntil(net.then(() => null, () => null));
      const copy = await caches.match(req);
      try {
        const r = await (copy ? Promise.race([net, new Promise((ok) => setTimeout(() => ok('slow'), PAGE_WAIT_MS))]) : net);
        if (r !== 'slow' && r && (r.ok || r.type === 'opaqueredirect' || !copy)) return r;
        return copy;
      } catch (_) {
        return copy || offlinePage();
      }
    })().catch(() => offlinePage()));
    return;
  }
  if (url.search.includes('v=')) {
    e.respondWith(caches.match(req).then((hit) => hit || fetch(req).then((r) => {
      if (r.ok) { prune(url); return put(req, r); }
      return older(req).then((o) => o || r);                         // the site does not give it: the version saved before
    }, () => older(req).then((o) => o || Response.error()))));
    return;
  }
  // 12-26 (q-links): data and code WITHOUT a ?v= (trading_state.json, pc_off.json, edge.json, base.css, ren-live.js ...) were answered from the saved
  // copy and refreshed behind: every number was one open old, and after an update the new page ran the old code. Now the site gets SOFT_WAIT_MS
  // (its files sit in the browser's own 10-minute cache, so tab switches stay instant), then the saved copy; a ?m= cache-buster = one copy per file.
  if (/\.(?:json|m?js|css)$/i.test(url.pathname)) {
    const one = new URL(url.href); one.searchParams.delete('m');
    e.respondWith((async () => {
      const net = fetch(req).then((r) => put(one.href, r));
      e.waitUntil(net.then(() => null, () => null));
      const hit = await caches.match(one.href);
      try {
        const r = await (hit ? Promise.race([net, new Promise((ok) => setTimeout(() => ok(null), SOFT_WAIT_MS))]) : net);
        return r && (r.ok || !hit) ? r : hit;
      } catch (_) { return hit || Response.error(); }
    })());
    return;
  }
  e.respondWith(caches.match(req).then((hit) => {
    const net = fetch(req).then((r) => (r.ok || !hit ? put(req, r) : hit), () => hit || Response.error());
    return hit || net;
  }));
});

// ---- notifications
const badgeGet = () => caches.open(BADGE).then((c) => c.match(BADGE_URL)).then((r) => (r ? r.text() : '0')).then((t) => +t || 0).catch(() => 0);
const badgeSet = (n) => caches.open(BADGE).then((c) => c.put(BADGE_URL, new Response(String(n)))).catch(() => null);
const PREFS_URL = './__notify-prefs';
const prefsGet = () => caches.open(BADGE).then((c) => c.match(PREFS_URL)).then((r) => (r ? r.json() : null)).catch(() => null);
const safeHash = (u) => (typeof u === 'string' && /^#\/[\w\-/:.%]*$/.test(u) ? u : '#/activity');
self.addEventListener('push', (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (_) { d = { body: e.data ? e.data.text() : '' }; }
  const title = String(d.title || 'Zenith').slice(0, 120);
  const opts = { body: String(d.body || '').slice(0, 600), icon: 'icons/icon-192.png?v=p111030', badge: 'icons/icon-192.png?v=p111030',
    data: { url: safeHash(d.url), key: d.key || null, t: d.t || null }, timestamp: d.t ? d.t * 1000 : Date.now() };
  if (d.tag) { opts.tag = String(d.tag); opts.renotify = true; }
  if (d.require) { opts.requireInteraction = true; opts.vibrate = [400, 150, 400, 150, 400]; }   // the Surface-offline alert stays until tapped
  if (typeof d.ack === 'string' && d.ack.length < 90) { opts.data.ack = d.ack; opts.actions = [{ action: 'ack', title: 'Got it' }]; }
  if (d.silent) { opts.silent = true; opts.renotify = false; delete opts.vibrate; }
  // recap card / brief image (tools/recap.py): only a PNG on this app's own site; phones without notification images ignore it
  if (typeof d.image === 'string' && d.image.length < 300) { try { const iu = new URL(d.image); if (iu.origin === location.origin && /\.png$/.test(iu.pathname)) opts.image = iu.href; } catch (_) {} }
  e.waitUntil(prefsGet().then((p) => {
    const muted = p && d.kind && p[d.kind] === false && !d.require;
    if (muted) { opts.silent = true; opts.renotify = false; }
    return Promise.all([
    self.registration.showNotification(title, opts),
    muted ? null : badgeGet().then((n) => badgeSet(n + 1).then(() => (self.navigator && self.navigator.setAppBadge ? self.navigator.setAppBadge(n + 1) : null))).catch(() => null),
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((cs) => cs.forEach((c) => c.postMessage({ type: 'push', d }))).catch(() => null),
    ]);
  }));
});
const ackPost = (id) => fetch('./push_relay.json', { cache: 'no-store' }).then((r) => r.json()).then((r) => fetch(
  `${String(r.ntfy || 'https://ntfy.sh').replace(/\/$/, '')}/${encodeURIComponent(r.topic)}`,
  { method: 'POST', body: JSON.stringify({ le: 'ack', id, t: Math.round(Date.now() / 1000) }) })).catch(() => null);
self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  // a planner reminder opens the planner (p-remind 12-26): only a page of the planner, never another address
  const pg = e.notification.data && e.notification.data.page;
  if (typeof pg === 'string' && /^renaissance\/planner\.html(\?stay=1)?(#[\w\-/]*)?$/.test(pg)) {
    const to = new URL('./' + pg, self.registration.scope).href, room = new URL('./renaissance/', self.registration.scope).href;
    e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((cs) => {
      const c = cs.find((x) => x.url.startsWith(room));
      return c ? c.focus().then((w) => (w || c).navigate(to)).catch(() => self.clients.openWindow(to)) : self.clients.openWindow(to);
    }));
    return;
  }
  const ackId = e.notification.data && e.notification.data.ack;
  if (e.action === 'ack' && ackId) { e.waitUntil(ackPost(ackId)); return; }     // "Got it" on the notification itself
  const hash = safeHash(e.notification.data && e.notification.data.url);
  const url = new URL('./' + hash, self.registration.scope).href;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((cs) => {
    const sc = self.registration.scope, rel = (x) => (x.url.startsWith(sc) ? x.url.slice(sc.length) : null);
    const mine = (x) => { const r = rel(x); return r != null && !OTHER_APPS.some((d) => r === d.slice(0, -1) || r.startsWith(d)); };
    const own = cs.find((x) => mine(x) && x.frameType === 'top-level'), hub = cs.find((x) => /^jarvis(\/|$|\?|#)/.test(rel(x) || ''));
    if (own) { own.postMessage({ type: 'open', hash }); return own.focus ? own.focus() : null; }
    if (hub) {                                       // Zenith inside Jarvis (jarvis/zenith-mode.js): its frame + Zenith mode
      cs.filter(mine).forEach((x) => x.postMessage({ type: 'open', hash }));
      hub.postMessage({ type: 'open', app: 'zenith', hash });
      return hub.focus ? hub.focus() : null;
    }
    const c = cs.find(mine);
    if (c) { c.postMessage({ type: 'open', hash }); return c.focus ? c.focus() : null; }
    return self.clients.openWindow(url);
  }));
});
// the push service replaced this phone's subscription: subscribe again with the same key (the app then shows the new code)
self.addEventListener('pushsubscriptionchange', (e) => {
  const key = e.oldSubscription && e.oldSubscription.options && e.oldSubscription.options.applicationServerKey;
  if (!key) return;
  e.waitUntil(self.registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key }).catch(() => null));
});
