// DASH v5 preview (dash-frame 2026-12-03): the journal lane's chart posts, loaded only after the Journal tab mounted (lead's wiring note):
// ctx.feed = { lite, bars, candles }: bars = the newest chart post + every post's closed rows (like replaytrades joinPosts), candles = mergeBars
// of the unpacked posts. GET only (the site's status_feed.json + the PC's ntfy topic), text only, no storage. The lab's own pattern (lab-journal.html).
import * as B from './nqbars.js?v=b3';
import * as C from './replaycore.js?v=1';

async function chartPosts() {
  try {
    const feed = await (await fetch(new URL('../status_feed.json', location.href).href, { cache: 'no-cache' })).json(), posts = [];
    for (const u of B.feedUrls(feed)) {
      const r = await fetch(u, { cache: 'no-cache' }).catch(() => null); if (!r || !r.ok) continue;
      for (const line of (await r.text()).split('\n')) {
        if (!line.trim()) continue;
        try { const q = await B.parseVerified(line, feed, Date.now() / 1000); if (q && !posts.some((x) => x.rt === q.rt && x.t0 === q.t0)) posts.push(q); } catch (e) { /* next */ }
      }
    }
    if (!posts.length) return null;
    posts.sort((a, b) => (+a.rt || +a.t || 0) - (+b.rt || +b.t || 0));
    const closed = []; for (const q of posts) for (const x of q.closed || []) if (x && !closed.some((y) => y.k === x.k && y.t === x.t)) closed.push(x);
    return { bars: { ...posts[posts.length - 1], closed }, candles: C.mergeBars(...posts.map((q) => B.unpack(q))) };
  } catch (e) { return null; }
}

async function run() {
  const J = window.NQX && window.NQX.journal, F = window.NQ_FEED;
  if (!J || !J.last || typeof J.last.update !== 'function') return;
  let lite = null;
  try { lite = F && F.latest ? await Promise.race([F.latest(), new Promise((r) => setTimeout(() => r(null), 9000))]) : null; } catch (e) { lite = null; }
  if (!lite && window.PC_FEED && window.PC_FEED.fetchLatest) {
    lite = await Promise.race([window.PC_FEED.fetchLatest({ feedUrl: new URL('../status_feed.json', location.href).href }).catch(() => null), new Promise((r) => setTimeout(() => r(null), 9000))]);
  }
  if (!(lite && (lite.at || lite.board))) return;
  const cp = await chartPosts();
  J.last.update({ lite, ...(cp || {}) });
}
run();
