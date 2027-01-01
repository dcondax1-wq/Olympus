/* JARVIS talks and listens. One ES module, no imports, no screen: it only touches the question field it is given.
 *
 * What exists decides what is possible (contract 0.2.114, read 2027-01-01):
 *   speech     the browser's own recogniser, claude.ai in a browser tab only. No claude.use() name; it can restart by itself and hears him while
 *              JARVIS talks, so it is the only real hands-free. In the Claude apps it ends "not-allowed".
 *   dictation  desktop app and Chromium tab. Every start needs his own click, and Claude's voice is silent while it runs: one tap per turn.
 *   keyboard   iPhone app: a page gets no microphone at all. He uses the keyboard's microphone; the words then send themselves.
 *   tts        Claude's voice. Where it is missing the device's own voice speaks, but never after he turned Claude's voice off.
 */

/* "buttery" is the one Claude voice reported as British ("British-accented Buttery"): https://www.macrumors.com/2025/04/16/anthropics-claude-ai-voice-mode-this-month/
 * No source says which voices are male, so he can pick another one in the settings. */
export const DEFAULT_VOICE = 'buttery';
const CLAUDE_VOICES = [['buttery', 'Buttery (British, smooth)'], ['rounded', 'Rounded (balanced)'], ['airy', 'Airy (light)'], ['glassy', 'Glassy (crisp)']];

const CAP = 1300;                     // about 90 seconds of talk
const REST = 'The rest is on your screen.', CODE = 'The code is on your screen.', TABLE = 'The table is on your screen.';
const TURN_MS = 1300, TURN_LONG_MS = 2200, QUIET_MS = 25000, ECHO_MS = 700, SEND_MS = 1800, SEND_SHORT_MS = 2600, LONGEST_MS = 40000;          // no turn is longer than LONGEST: a television that never stops cannot keep it open
const BACKOFF = [150, 500, 1200, 2500, 5000, 8000];

/* ------------------------------------------------------------------ plain words out of an answer */
const EMOJI = /[\p{Extended_Pictographic}\u{1F1E6}-\u{1F1FF}\u{1F3FB}-\u{1F3FF}\u{FE0F}\u{200D}\u{20E3}]/gu;
function clean(line) {
  return line
    .replace(/^\s*(?:>\s?)+/, '').replace(/^\s*#{1,6}\s+/, '')
    .replace(/^\s*(?:[-*•+–]|\d{1,2}[.)])\s+/, '').replace(/^\s*\[[ xX]\]\s+/, '')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/\[([^\]]+)\]\((?:[^()\s]|\([^()\s]*\))*(?:\s+"[^"]*")?\)/g, '$1')
    .replace(/\[\^?\d+(?:\s*[,–-]\s*\d+)*\]/g, '').replace(/【[^】]*】/g, '').replace(/<\/?[a-z][^<>]*>/gi, '')
    .replace(/\b(?:https?:\/\/|www\.)[^\s)]*[^\s).,;:!?]/gi, '')
    .replace(/(\d)\s*\*\s*(?=\d)/g, '$1 times ').replace(/\*|__|~~|`/g, '').replace(/(^|[\s(])_([^_]+)_(?=$|[\s).,;:!?])/g, '$1$2')
    .replace(EMOJI, '')
    .replace(/\s*(?:→|⇒|->|=>)\s*/g, ' to ').replace(/(^|[\s(])~(?=[$\d])/g, '$1about ').replace(/\s*—\s*|\s+–\s+/g, ', ')
    .replace(/\(\s*\)/g, '').replace(/([.!?])(?:\s+[.,;:])+(?=\s|$)/g, '$1').replace(/\s+([.,;:!?])(?!\d)/g, '$1').replace(/\s+/g, ' ').trim();
}

const TITLES = new Set(['mr', 'mrs', 'ms', 'dr', 'prof', 'e.g', 'i.e', 'eg', 'ie', 'vs', 'cf']);
const SOFT = new Set('sr jr st inc ltd co corp dept est fig approx max min avg nos vol ca gen col capt etc'.split(' '));
const BEFORE_NUMBER = new Set('no jan feb mar apr may jun jul aug sep sept oct nov dec mon tue tues wed thu thur thurs fri sat sun'.split(' '));
const STARTER = /^(?:The|It|Its|I|You|We|He|She|They|That|This|These|Those|There|Your|My|Our|If|And|But|So|No|Yes|Then|After|Before|In|On|At|For|As|What|When|Where|How|Why|Sir|Today|Tomorrow|Yesterday|Now|Nothing|All|Here|Both|Each)$/;

/** Complete sentences of one line. `final` = nothing more will come; otherwise the unfinished end waits in `rest`. */
export function splitSentences(s, final = true) {
  const done = []; let from = 0;
  for (let i = 0; i < s.length; i++) {
    if (!'.!?…'.includes(s[i])) continue;
    let j = i; while (j + 1 < s.length && '.!?…'.includes(s[j + 1])) j++;
    const many = j > i, dot = s[i] === '.' && !many;
    while (j + 1 < s.length && '"\')]”’»'.includes(s[j + 1])) j++;
    const end = j + 1; if (end >= s.length) break;
    if (!/\s/.test(s[end])) { i = j; continue; }                          // 3.5, $1,250.50, site.com
    const m = /^\s+(\S*)(\s?)/.exec(s.slice(end)), nw = m ? m[1] : ''; if (!nw) break;
    i = j; if (/^["'(“‘]?[a-z]/.test(nw)) continue;                         // "e.g. the", "Yahoo! is"
    if (dot) {
      const tok = (/([^\s("“'‘[]*)$/.exec(s.slice(from, end - 1).replace(/[."')\]”’»]+$/, '')) || ['', ''])[1], low = tok.toLowerCase(), word = nw.replace(/[^A-Za-z']/g, '');
      const whole = !!m[2] || final;                                        // is the next word complete, so that it can be judged?
      if (TITLES.has(low)) continue;
      if (/^\d{1,2}$/.test(s.slice(from, end - 1).trim())) continue;       // a bare "2." is a list mark
      if (BEFORE_NUMBER.has(low) && /^\d/.test(nw)) continue;
      if (/^(?:[A-Za-z]\.)+[A-Za-z]$/.test(tok) || (/^[A-Za-z]$/.test(tok) && tok !== 'I') || SOFT.has(low)) { if (!whole) break; if (!STARTER.test(word)) continue; }
    }
    done.push(s.slice(from, end).trim()); from = end;
  }
  const rest = s.slice(from).trim();
  if (final && rest) { done.push(rest); return { done, rest: '' }; }
  return { done, rest };
}

/** Long text in pieces that end at a comma or a space. */
export function chunks(text, max) {
  const out = []; let t = String(text).trim();
  while (t.length > max) { const cut = t.slice(0, max); let k = Math.max(cut.lastIndexOf(', '), cut.lastIndexOf('; '), cut.lastIndexOf(': ')); if (k < max * 0.4) k = cut.lastIndexOf(' '); if (k < 1) k = max - 1; out.push(t.slice(0, k + 1).trim()); t = t.slice(k + 1).trim(); }
  if (t) out.push(t); return out;
}

/** What may be said of an answer: whole sentences, no markup. While it streams, the unfinished end is left out. */
export function speakable(text, final = true) {
  const L = String(text == null ? '' : text).replace(/\r/g, '').slice(0, 24000).split('\n'), out = []; let code = false, table = false;
  for (let k = 0; k < L.length; k++) {
    const open = k === L.length - 1 && !final, l = L[k];
    if (/^\s*(?:```|~~~)/.test(l)) { if (open) break; if (!code) out.push(CODE); if (!/^\s*```.*```\s*$/.test(l)) code = !code; table = false; continue; }
    if (code) continue;
    if (open && /^\s*(?:`{1,2}$|\|)/.test(l)) break;                        // may become a code block or a table
    if (/^\s*\|/.test(l) || (l.match(/\|/g) || []).length >= 2 || /^\s*:?-{2,}:?\s*\|/.test(l)) { if (open) break; if (!table) out.push(TABLE); table = true; continue; }
    table = false; if (/^\s*(?:[-*_=]\s*){3,}$/.test(l)) continue;
    let s = clean(l); if (!/[\p{L}\p{N}]/u.test(s)) continue;
    if (!open) { s = s.replace(/[:;,]+$/, '.'); if (!/[.!?…]["')\]”’»]*$/.test(s)) s += '.'; }   // a heading or a bullet is a short sentence of its own
    for (const x of splitSentences(s, !open).done) if (/[\p{L}\p{N}]/u.test(x)) out.push(...chunks(x, 400));
  }
  return out;
}

/* ------------------------------------------------------------------ words heard against words spoken */
const SHORT = { "won't": 'will not', "can't": 'can not', cannot: 'can not', "let's": 'let us', gonna: 'going to', okay: 'ok' };
const NUM = /^(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|(?:twen|thir|for|fif|six|seven|eigh|nine)ty|hundred|thousand|million|billion|point|dollars?|cents?|percent)$/;
/** One written word -> the sounds it is compared by. Every number becomes '#': he may hear "twelve fifty" for $1,250. */
function sounds(word) {
  const w = word.toLowerCase().replace(/[’`]/g, "'").replace(/^[^a-z0-9$]+|[^a-z0-9%]+$/g, ''); if (!w) return [];
  if (/\d/.test(w)) return ['#'];
  const x = SHORT[w] || w.replace(/n't$/, ' not').replace(/'re$/, ' are').replace(/'s$/, ' is').replace(/'ll$/, ' will').replace(/'ve$/, ' have').replace(/'m$/, ' am').replace(/'d$/, ' would');
  return x.replace(/[^a-z ]/g, ' ').split(/\s+/).filter(Boolean).map((y) => (NUM.test(y) ? '#' : y));
}
function tokens(text) {
  const out = []; String(text).split(/\s+/).forEach((w, wi) => { for (const t of sounds(w)) { const p = out[out.length - 1]; if (t === '#' && p && p.t === '#') p.wi = wi; else out.push({ t, wi }); } }); return out;
}
function near(a, b) {
  if (a === b) return true; if (a.length < 4 || b.length < 4 || Math.abs(a.length - b.length) > 2) return false;
  const max = Math.min(a.length, b.length) >= 7 ? 2 : 1; let row = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) { const nx = [i]; for (let j = 1; j <= b.length; j++) nx[j] = Math.min(row[j] + 1, nx[j - 1] + 1, row[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); row = nx; }
  return row[b.length] <= max;
}
/** How much of the start of `heard` is JARVIS himself: { words: how many heard words, all: is it all echo }. In order and close together, so that
 *  small words scattered over a long answer do not count. */
export function echoOf(heard, said) {
  const H = tokens(heard).slice(0, 48), S = tokens(said).slice(-170).map((x) => x.t), n = H.length, none = { words: 0, all: false }; if (!n || !S.length) return none;
  const eq = H.map((h) => S.map((s) => near(h.t, s))), best = new Array(n + 1).fill(0), lim = (k) => k + 1 + Math.floor(k / 6);
  for (let s = 0; s < S.length; s++) {
    if (!eq[0][s] && !(n > 1 && eq[1][s]) && !(n > 2 && eq[2][s])) continue;
    const W = Math.min(S.length - s, lim(n)); let row = new Array(W + 1).fill(0);
    for (let k = 1; k <= n; k++) { const nx = [0]; for (let j = 1; j <= W; j++) nx[j] = eq[k - 1][s + j - 1] ? row[j - 1] + 1 : Math.max(row[j], nx[j - 1]); row = nx; best[k] = Math.max(best[k], row[Math.min(W, lim(k))]); }
  }
  if (n < 3) return best[n] / n >= 0.6 ? { words: 1e9, all: true } : none;
  let K = 0; for (let k = 3; k <= n; k++) if (best[k] / k >= 0.6 && best[k] > best[k - 1]) K = k;
  if (!K) return none; return { words: H[K - 1].wi + 1, all: best[n] / n >= 0.6 };
}

const words = (t) => String(t || '').trim().split(/\s+/).filter(Boolean);
const plain = (t) => String(t || '').toLowerCase().replace(/[’`]/g, "'").replace(/[^a-z0-9' ]+/g, ' ').replace(/\s+/g, ' ').trim();
const CUT = /\b(?:stop|wait|jarvis|no|hold on|quiet|shut up)\b/;
const HUSH_ONLY = /^(?:(?:(?:hey|ok|okay|yo|please|no|now|sir|jarvis|stop|stop it|stop talking|be quiet|quiet|silence|hush|shut up|wait|hold on|enough|that's enough) ?)+)$/;
const WAKE = /^\W*(?:hey|ok|okay|yo)[\s,]+jarvis\b[\s,.!?:]*(.*)$/i;
const WAKE_IN = /\b(?:hey|ok|okay|yo)[\s,]+jarvis\b[\s,.!?:]*(.*)$/i;
/** "stop", "quiet", "jarvis" and the like by themselves are an order to be still, not a question. A bare "no" or "ok" is an answer and is asked. */
export function hushOnly(t) { const p = plain(t); return HUSH_ONLY.test(p) && !/^(?:(?:no|ok|okay|now|please|sir|hey|yo) ?)+$/.test(p); }
/** Is he still in the middle of a thought? */
const unfinished = (t) => /(?:,|\b(?:and|but|so|the|to|because|um|uh|or|a|of|with|if|my))\s*$/i.test(String(t).trim());

/* ------------------------------------------------------------------ the same sentence, said already? */
const key = (t) => plain(t).replace(/\d+/g, '#').replace(/(?:# ?)+/g, '# ').trim();
function alike(a, b) { const x = key(a), y = key(b); if (x === y) return true; const A = x.split(' '), B = y.split(' '), left = B.slice(); let hit = 0; for (const w of A) { const i = left.indexOf(w); if (i >= 0) { hit++; left.splice(i, 1); } } return hit / Math.max(A.length, B.length) >= 0.6; }
/** Where to go on in `list` after `sent` was spoken. The whole text may have been rewritten since: what was spoken stays spoken. */
export function resumeAt(sent, list) {
  let p = 0;
  for (const s of sent) { const j = list.indexOf(s, p); if (j >= 0) p = j + 1; else if (p < list.length && alike(s, list[p])) p++; }
  return p;
}

/* ------------------------------------------------------------------ the device's own voices */
const DEVICE = [/ryan.*natural/i, /daniel.*(?:enhanced|premium)/i, /\barthur\b/i, /\boliver\b/i, /\bjamie\b/i, /google uk english male/i, /\bgeorge\b/i, /\bdaniel\b/i];
const ODD = /\b(?:albert|bad news|bahh|bells|boing|bubbles|cellos|good news|jester|organ|superstar|trinoids|whisper|wobble|zarvox|fred|junior|kathy|ralph|eddy|flo|grandma|grandpa|reed|rocko|sandy|shelley|novelty|espeak)\b/i;
/** Best first: British men by name, any British voice, any English one. */
export function rankVoices(list) {
  const lang = (v) => String(v.lang || '').replace('_', '-'), score = (v) => { if (ODD.test(v.name)) return 900; const gb = /^en-GB/i.test(lang(v)), i = DEVICE.findIndex((r) => r.test(v.name)); if (i >= 0 && (gb || i < 1)) return i; return gb ? 50 : /natural|premium|enhanced|siri|google/i.test(v.name) ? 90 : 100; };
  return [...(list || [])].filter((v) => v && /^en/i.test(lang(v))).map((v, i) => [score(v), i, v]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map((x) => x[2]);
}

/* ------------------------------------------------------------------ syllables of a text: the picture of a voice (the platform gives no sound level) */
function beatsOf(text) {
  const B = []; let t = 0.04; const re = /\S+/g; let m, n = 0;
  while ((m = re.exec(text))) {
    const w = m[0], syl = Math.max(1, Math.min(6, /\d/.test(w) ? w.replace(/\D/g, '').length : (w.toLowerCase().replace(/e\b/, '').match(/[aeiouy]+/g) || ['']).length));
    for (let i = 0; i < syl; i++) { const d = 0.15 + 0.05 * ((n * 7) % 5) / 4; B.push({ t, d, c: m.index, a: (i ? 0.5 : 0.72) + 0.28 * (((n * 13 + i * 5) % 11) / 10) }); t += d + 0.015; n++; }
    t += /[.!?…]["')\]]*$/.test(w) ? 0.32 : /[,;:]$/.test(w) ? 0.2 : 0.03;
  }
  return { B, T: Math.max(0.2, t) };
}
function beatAt(K, x) { let a = 0, b = K.B.length - 1; while (a < b) { const m = (a + b + 1) >> 1; if (K.B[m].t <= x) a = m; else b = m - 1; } const s = K.B[a]; if (!s || x < s.t || x > s.t + s.d) return 0; return s.a * Math.pow(Math.sin(Math.PI * (x - s.t) / s.d), 0.7); }

/* ================================================================== */
export function createVoice(opt = {}) {
  const W = opt.win || globalThis, field = opt.field || null, now = opt.now || (() => Date.now()), ram = {};
  const call = (f, ...a) => { try { if (typeof f === 'function') return f(...a); } catch (e) { try { W.console && W.console.warn && W.console.warn('voice', e && e.message); } catch (x) { /* ignore */ } } return undefined; };
  const store = { get(k) { try { return opt.store ? opt.store.get(k) : ram[k]; } catch (e) { return ram[k]; } }, set(k, v) { ram[k] = v; try { if (opt.store) opt.store.set(k, v); } catch (e) { /* kept for this visit */ } } };
  const quiet = (p) => { try { if (p && p.then) p.then(() => {}, () => {}); } catch (e) { /* ignore */ } };
  const note = (t) => call(opt.onNote, t);
  let dead = false;

  /* every timer goes through here, so that nothing is left after destroy() */
  const live = new Set();
  const after = (ms, f) => { if (dead) return 0; const h = W.setTimeout(() => { live.delete(h); if (!dead) call(f); }, ms); live.add(h); return h; };
  const clear = (h) => { if (h) { live.delete(h); W.clearTimeout(h); } return 0; };
  const offs = [];
  const on = (o, ev, f) => { if (o && o.addEventListener) { o.addEventListener(ev, f); offs.push(() => o.removeEventListener(ev, f)); } };

  /* ---------------------------------------------------------------- what is possible here */
  const nav = W.navigator || {}, UA = String(nav.userAgent || ''), IOS = /iPhone|iPad|iPod/.test(UA) || (/Macintosh/.test(UA) && nav.maxTouchPoints > 1);
  /* in the Claude apps the recogniser exists by name but is always refused: do not spend his first tap on it */
  const inApp = /Electron\/|\bClaude\//.test(UA) || (/iPhone|iPad|iPod/.test(UA) && !/Safari\//.test(UA)) || /; wv\)/.test(UA);
  const Rec = W.SpeechRecognition || W.webkitSpeechRecognition || null;
  let speechDead = !Rec || inApp, autoBad = 0, dict = null;
  let tts, refused = false, ttsLate = false, soundBtn = null, soundOn = null, slot = null;      // tts: undefined = not known yet, null = not here
  /* Safari, Firefox and the phone apps draw their own sound button. Until the platform has answered this is a guess, so that the face offers it a place. */
  const ownButton = () => (soundBtn === null ? !!(tts && tts.soundButton) && (!/Chrome\/|Electron\//.test(UA) || /; wv\)/.test(UA)) : soundBtn);
  const synth = W.speechSynthesis && W.SpeechSynthesisUtterance ? W.speechSynthesis : null;
  const deviceVoices = () => { try { return synth ? rankVoices(synth.getVoices()) : []; } catch (e) { return []; } };
  const pick = () => String(store.get('jdeep.pick') || '');
  const devId = (v) => 'device:' + (v.voiceURI || v.name);
  const pickedDevice = () => (pick().startsWith('device:') ? deviceVoices().find((v) => devId(v) === pick()) : null);
  /** 'claude' | 'device' | null (silent) | undefined (not known yet) */
  function engine() {
    if (refused) return null;                                              // he turned the voice off: no other voice may speak instead
    if (pickedDevice() && tts !== undefined) return 'device';
    if (tts) return 'claude'; if (tts === undefined && !ttsLate) return undefined;
    return deviceVoices().length ? 'device' : null;
  }
  let caps = { talk: null, say: null, handsFree: false, soundButton: false }, told = false;
  function refreshCaps() {
    const talk = !speechDead ? 'speech' : dict ? 'dictation' : field ? 'keyboard' : null;
    const c = { talk, say: engine() || null, handsFree: talk === 'speech' && autoBad < 2, soundButton: ownButton() };
    if (!told || Object.keys(c).some((k) => c[k] !== caps[k])) { told = true; caps = c; call(opt.onCaps, { ...caps }); }
  }
  const voiceOn = () => store.get('jdeep.voice') !== '0';
  const handsOn = () => caps.handsFree && store.get('jdeep.hands') !== '0';
  const wakeOn = () => caps.handsFree && store.get('jdeep.wake') === '1';
  const rate = () => { const r = +store.get('jdeep.rate'); return r >= 0.8 && r <= 1.4 ? r : 1; };
  const claudeVoice = () => { const p = pick().replace(/^claude:/, ''); return CLAUDE_VOICES.some((v) => v[0] === p) ? p : DEFAULT_VOICE; };

  /* ---------------------------------------------------------------- state */
  let state = 'idle', gapUntil = 0;
  const talking = () => out.some((p) => !p.done);
  function sync() {
    if (dead) return; const s = talking() || now() < gapUntil ? 'speaking' : turnOpen || D || kb.live ? 'listening' : 'idle';
    if (s !== state) { state = s; call(opt.onState, s); } if (state !== 'idle') pulse();
  }

  /* ---------------------------------------------------------------- the picture of the voice: about 30 levels a second, only while there is something to show */
  let level = 0, ticking = 0, clk = null, ear = { at: -1e9, dur: 0, n: 0 };
  function pulse() { if (!ticking && !dead) ticking = after(33, tick); }
  function place() { if (!clk) return 0; const run = (now() - clk.at) / 1000 * clk.r; return clk.base + (clk.pos ? Math.min(run, 0.4) : run); }
  function tick() {
    ticking = 0; let goal = 0;
    if (clk && talking()) { const x = place(); goal = x > clk.K.T ? 0 : beatAt(clk.K, x); while (clk.part < clk.p.parts.length - 1 && x > clk.starts[clk.part + 1]) tell(++clk.part); } else if (state === 'listening') {
      const t = (now() - ear.at) / 1000; if (t < ear.dur) goal = (0.45 + 0.4 * (((ear.n * 7) % 5) / 4)) * Math.pow(Math.abs(Math.sin(Math.PI * t * 4.6)), 0.8);
    }
    level += (goal - level) * (goal > level ? 0.55 : 0.28); if (level < 0.012 && !goal) level = 0;
    call(opt.onLevel, Math.min(1, level)); if (state !== 'idle' || level > 0) pulse();
  }
  const kick = (n) => { ear = { at: now(), dur: Math.min(1.4, 0.34 * Math.max(1, n)), n: ear.n + 1 }; };

  /* ---------------------------------------------------------------- speaking: the answer A, its sentences handed over in pieces */
  let A = null, wait = [], out = [], gen = 0, said = '', echoUntil = 0, blockUntil = 0, gather = 0, noted = '', idleWatch = 0, busyTries = 0, utter = null, primed = false;
  const fresh = (meta) => ({ meta, list: [], sent: [], chars: 0, capped: false, muted: !voiceOn(), ended: false, closed: false, held: false, at: now() });
  function tell(k) { const q = clk.p.parts[k]; if (q) call(opt.onSaid, q.i, q.text); }
  function recalc() {
    wait = []; if (!A || A.capped) return; let c = A.chars;
    for (let p = resumeAt(A.sent, A.list); p < A.list.length; p++) { if (c >= CAP) { wait.push(REST); break; } wait.push(A.list[p]); c += A.list[p].length; }
  }
  function take(one) {
    const parts = []; let len = 0;
    while (wait.length && (!parts.length || (!one && len + wait[0].length <= 280))) { const text = wait.shift(); if (text === REST) A.capped = true; parts.push({ i: A.sent.length, text }); A.sent.push(text); A.chars += text.length; len += text.length; }
    const p = { id: 'j' + gen + '-' + parts[0].i, parts, text: parts.map((x) => x.text).join(' '), started: false, done: false }; out.push(p); return p;
  }
  /** What was handed over but not heard goes back into the queue (another voice takes over, or he still has to allow the sound). */
  function rewind() { const back = out.filter((p) => !p.done); if (back.length && A) { const i = back[0].parts[0].i; for (const t of A.sent.splice(i)) A.chars -= t.length; A.capped = false; } out = []; clk = null; recalc(); }
  function started(p) {
    if (p.started || p.done) return; let seen = false; for (const q of out) { if (q === p) seen = true; else if (!seen) q.done = true; }
    p.started = true; const K = beatsOf(p.text), starts = []; let at = 0; for (const q of p.parts) { const b = K.B.find((x) => x.c >= at); starts.push(b ? b.t : 0); at += q.text.length + 1; }
    clk = { p, K, starts, part: 0, base: 0, at: now(), r: rate(), pos: false }; said = (said + ' ' + p.text).split(/\s+/).slice(-110).join(' '); tell(0); sync();
  }
  /** Everything he can hear now or heard just before: the echo is looked for in here. */
  const echoText = () => words(said).slice(-60 - (clk && clk.p ? words(clk.p.text).length : 0)).join(' ') + ' ' + out.filter((p) => !p.started && !p.done).map((p) => p.text).join(' ');

  function flush(now2) {
    if (dead || !A || A.held) return; if (A.muted) { wait = []; settle(); return; }
    if (D || (turnOpen && turnText())) return;                            // he is talking: wait for him
    if (!wait.length) { settle(); return; }
    const e = engine(); if (e === undefined) return;                      // Claude's voice has not answered yet; flush() comes again when it has
    if (e === null) { A.muted = true; wait = []; settle(); return; }
    if (e === 'claude') handClaude(now2); else handDevice();
    if (talking()) { closeTurn(); gapUntil = 0; } sync();
  }
  function handClaude(now2) {
    if (now() < blockUntil) { A.muted = true; wait = []; settle(); return; }
    if (soundBtn && soundOn === false) { hold('Tap the sound button once and I will talk.'); return; }
    const ahead = out.filter((p) => !p.done && !p.started).length, running = talking(); if (running && ahead >= 2) return;
    /* starts are paced: after the quick first sentence, wait a moment for a bigger piece */
    const left = clk ? (clk.K.T - place()) / clk.r : 2; if (running && !now2 && !A.ended && left > 1.2 && wait.reduce((s, x) => s + x.length, 0) < 160) { if (!gather) gather = after(450, () => { gather = 0; flush(true); }); return; }
    const first = !running && !A.sent.length, L = [take(first)]; while (wait.length && ahead + L.length < 2) L.push(take(false));
    const o = { voice: claudeVoice(), rate: rate(), language: 'en-GB' }, g = gen, lines = L.map((p) => ({ text: p.text, id: p.id, ...o })); let job;
    try { job = running || (A.sent.length > L.reduce((s, p) => s + p.parts.length, 0) && tts.add) ? tts.add(lines, o) : tts.speak(lines, o); } catch (err) { job = Promise.reject(err); }
    Promise.resolve(job).then(() => { if (g !== gen || dead) return; for (const p of L) { if (!p.started) started(p); p.done = true; } step(); }, (err) => { if (g === gen && !dead) failed(err || {}, L); });
  }
  function step() { if (!talking()) { out = []; clk = null; } if (wait.length) flush(true); else settle(); }
  function settle() {
    if (talking()) return; if (state === 'speaking' && !gapUntil) { echoUntil = now() + ECHO_MS; if (A && !A.ended && !A.muted) { gapUntil = now() + 900; after(920, () => { gapUntil = 0; sync(); }); } }
    if (A && A.ended && !wait.length) finish(); else sync();
  }
  /** The answer is over, heard or not: with hands-free he can simply go on talking. */
  function finish() { gapUntil = 0; if (A && !A.closed) { A.closed = true; waiting = clear(waiting); if (!talking() && !killed && handsOn() && granted && !gaveUp && !turnOpen) openTurn(); else if (want && !turnOpen && !talking() && mode !== 'wake') { if (wakeOn()) mode = 'wake'; else stopEar(); } } sync(); }
  function hold(text) { rewind(); A.held = true; A.at = now(); gen++; once(text); gapUntil = 0; if (A.ended) finish(); sync(); }
  const release = () => { if (A && A.held) { A.held = false; if (now() - A.at < 60000) { A.closed = false; recalc(); flush(); } else A.muted = true; } };
  const once = (t) => { if (t !== noted) { noted = t; note(t); } };
  function silence(text) { gen++; out = []; clk = null; wait = []; if (A) A.muted = true; if (text) note(text); settle(); }
  function failed(e, L) {
    const c = e.code;
    if (c === 'no_gesture') { hold('Tap me once and I will talk.'); return; }
    if (c === 'stopped') { if (ownButton() && !soundOn) hold('Tap the sound button once and I will talk.'); else silence(''); return; }
    if (c === 'busy') { gen++; rewind(); if (busyTries++ < 2) { const g = gen; after(1200, () => { if (g === gen) flush(); }); sync(); } else { busyTries = 0; silence('The microphone is in use, so the answer is on your screen.'); } return; }
    if (c === 'not_granted') { refused = true; silence('My voice is switched off for this page. The answer is on your screen.'); refreshCaps(); return; }
    if (c === 'rate_limited') { blockUntil = now() + Math.max(5000, Math.min(36e5, +e.retryAfterMs || 20000)); silence('My voice needs a short break. The answer is on your screen.'); return; }
    if (c === 'unavailable') { gen++; rewind(); tts = null; refreshCaps(); if (engine() === 'device') flush(); else silence('I cannot talk here right now. The answer is on your screen.'); return; }
    if (c === 'invalid_argument') { for (const p of L) p.done = true; step(); return; }   // only these words could not be said
    silence('My voice dropped out. The answer is on your screen.');
  }

  /* the device's voice: one short utterance at a time, because Chrome cuts long ones off after about 15 seconds */
  function handDevice() {
    if (talking()) return; const p = take(true), C = chunks(p.text, 180), g = gen, v = pickedDevice() || deviceVoices()[0]; let k = 0, offset = 0;
    const next = () => {
      if (g !== gen || dead) return; if (k >= C.length) { p.done = true; step(); return; }
      const u = new W.SpeechSynthesisUtterance(C[k]); let over = false, dog = 0; utter = u; if (v) u.voice = v; u.lang = (v && v.lang) || 'en-GB'; u.rate = rate();
      const fin = () => { if (over) return; over = true; clear(dog); if (g !== gen || dead) return; offset += C[k].length + 1; k++; next(); };
      u.onstart = () => { if (g === gen && !over) started(p); };
      u.onboundary = (ev) => { if (g !== gen || over || !clk || clk.p !== p) return; const b = clk.K.B.find((x) => x.c >= offset + (ev.charIndex || 0)); if (b) { clk.base = b.t; clk.at = now(); } };
      u.onend = fin;
      u.onerror = (ev) => { if (over || g !== gen || dead) return; const er = ev && ev.error; if (er === 'not-allowed') { over = true; clear(dog); hold('Tap me once and I will talk.'); } else if (er === 'interrupted' || er === 'canceled') { over = true; clear(dog); silence(''); } else fin(); };
      dog = after(C[k].length * 140 / rate() + 5000, () => { if (!over) { try { synth.cancel(); } catch (e) { /* ignore */ } fin(); } });   // some browsers forget to say that they are done
      try { if (synth.paused) synth.resume(); synth.speak(u); } catch (e) { fin(); }
    };
    next();
  }
  function hush() {
    const was = talking(); gen++; gather = clear(gather); out = []; clk = null; wait = []; gapUntil = 0; busyTries = 0; if (A) { A.muted = true; A.held = false; }
    if (was) echoUntil = now() + ECHO_MS;
    if (tts && was) { try { quiet(tts.stop()); } catch (e) { /* ignore */ } }
    if (synth && utter) { utter = null; try { synth.cancel(); } catch (e) { /* ignore */ } }
    if (A && A.ended) finish(); else sync();
  }

  /* ---------------------------------------------------------------- listening with the browser's recogniser */
  let rec = null, want = false, granted = false, gaveUp = false, killed = false, deaf = false, fails = 0, base = 0, marks = [], results = [], carry = '', lastTurn = '';
  let turnOpen = false, mode = '', woke = false, spoke = false, closing = false, turnAt = 0, recAt = 0, heardOnce = false, silent = 0, turnT = 0, quietT = 0, againT = 0, cutT = 0, waiting = 0;      // mode 'wake': only "hey jarvis" counts
  function startRec() {
    againT = clear(againT); if (rec || speechDead || dead) return; let r, got = false, err = ''; const t0 = now();
    try { r = new Rec(); } catch (e) { speechOff(); return; }
    r.continuous = true; r.interimResults = true; r.maxAlternatives = 1; r.lang = 'en-US'; base = 0; marks = []; results = []; deaf = false; rec = r;
    r.onstart = () => { if (rec === r) { granted = true; if (noted === 'Tap to talk again.') noted = ''; } };
    r.onspeechstart = () => { if (rec === r) { spoke = true; silent = 0; } }; recAt = t0;
    r.onresult = (e) => { if (rec !== r || deaf || dead) return; got = true; granted = true; spoke = heardOnce = true; silent = 0; results = e.results || []; hear(); };
    r.onerror = (e) => { if (rec === r) err = (e && e.error) || 'error'; if (rec === r && (err === 'not-allowed' || err === 'service-not-allowed')) { rec = null; denied(); } };
    r.onend = () => {
      if (rec !== r) return; const mine = deaf; if (!deaf) carry = turnText(); rec = null; results = []; base = 0; marks = []; deaf = false; if (!want || dead) return;
      if (err === 'audio-capture') { giveUp('I cannot find a microphone. You can type instead.'); return; }
      const ok = got || mine || err === 'no-speech' || now() - t0 > 4000; fails = ok ? 0 : fails + 1;
      if (fails > 5) { giveUp('I lost the microphone. Tap me to talk again.'); return; }
      againT = after(ok && now() - t0 > 1000 ? 120 : BACKOFF[Math.max(1, fails)], () => { againT = 0; if (want) startRec(); });
    };
    try { r.start(); } catch (e) { rec = null; fails++; if (fails > 5) giveUp('I lost the microphone. Tap me to talk again.'); else if (want) againT = after(BACKOFF[fails], () => { againT = 0; if (want) startRec(); }); }
  }
  function stopEar() { want = false; mode = ''; againT = clear(againT); closeTurn(); const r = rec; rec = null; results = []; base = 0; marks = []; carry = ''; if (r) { try { (r.abort || r.stop).call(r); } catch (e) { /* ignore */ } } }
  /** an iPhone whose recogniser runs but never passes a sound on (WebKit bugs 326069 and 321436: after the first time in one launch). by = he tapped "send" and there is not one word */
  function deafEar(by) { if (!IOS || spoke || !rec || now() - recAt < 2500) return false; silent++; if (!(heardOnce && by) && silent < 2) return false; silent = 0; speechOff(); note('Your iPhone stopped passing me your words: a fault in iOS, not you. Tap the box and use the microphone key of your keyboard, it sends by itself.'); sync(); return true; }
  function giveUp(text) { stopEar(); gaveUp = true; fails = 0; note(text); sync(); }
  function speechOff() { speechDead = true; stopEar(); refreshCaps(); }
  function denied() {
    if (granted) { autoBad++; stopEar(); gaveUp = true; refreshCaps(); once('Tap to talk again.'); sync(); return; }   // it worked before: this browser only wants a tap each time
    const tapped = turnOpen; speechOff(); sync();
    if (tapped) once(caps.talk === 'dictation' ? 'Tap once more to talk.' : IOS ? 'Tap the box and use the microphone key of your keyboard.' : 'I cannot listen here. You can type instead.');
  }
  const echoing = () => talking() || now() < echoUntil;
  /** What HE said in one result: JARVIS's own words at its start are taken away, and single stray words while JARVIS talks do not count. */
  function own(i) {
    const M = marks[i], t = String((results[i] && results[i][0] && results[i][0].transcript) || '').trim(); if (!M.echo) return t;
    if (M.t === t && M.said === said) return M.v; M.t = t; M.said = said; M.v = notEcho(t, M); return M.v;          // asked several times a second: look only when something changed
  }
  function notEcho(t, M) {
    const w = words(t).slice(M.skip), h = w.join(' '), E = echoOf(h, echoText());
    if (!E.words) return w.length > 1 || (CUT.test(plain(h)) && !CUT_SAID(h)) ? h : '';
    const tail = w.slice(E.words); if (!talking()) { /* keep M.skip */ } else if (E.words > 24 && !tail.length) M.skip += E.words - 12;   // a browser that never closes a result: forget its old echo
    const rest = tail.join(' '); return tail.length > 3 || (/\b(?:stop|wait|jarvis|hold on|quiet|shut up)\b/.test(plain(rest)) && !CUT_SAID(rest)) ? rest : '';
  }
  /** "your stop is at 20" is JARVIS, not an order to stop. */
  function CUT_SAID(h) { const near2 = plain(words(said).slice(-30).join(' ')), m = CUT.exec(plain(h)); return !!m && new RegExp('\\b' + m[0] + '\\b').test(near2); }
  function turnText() { const L = carry ? [carry] : []; for (let i = base; i < results.length; i++) { if (!marks[i]) marks[i] = { echo: echoing(), skip: 0 }; const t = own(i), p = L[L.length - 1]; if (t && p && t.toLowerCase().startsWith(p.toLowerCase())) L[L.length - 1] = t; else if (t) L.push(t); }   // some phones repeat the whole phrase in every result
    return L.join(' ').replace(/\s+/g, ' ').trim(); }
  function hear() {
    const e = echoing(); for (let i = base; i < results.length; i++) { if (!marks[i]) marks[i] = { echo: e, skip: 0 }; else if (e) marks[i].echo = true; }
    const t = turnText(); if (!t) { if (turnOpen && lastTurn) { lastTurn = ''; call(opt.onHeard, '', false); } return; }
    if (mode === 'wake') { if (!WAKE_IN.test(t)) { if (isFinal()) { base = results.length; carry = ''; } return; } woke = true; openTurn(); }
    if (talking()) {
      const cmd = CUT.test(plain(t)), n = words(t).length;
      if (!cmd && n < 3 && !isFinal()) { if (!cutT) cutT = after(300, () => { cutT = 0; if (talking() && words(turnText()).length > 1) cutIn(); }); return; }   // two words may still turn out to be an echo
      cutIn(); return;
    }
    if (!turnOpen) { if (words(t).length < 2 && !CUT.test(plain(t))) return; openTurn(); }
    heard(afterWake(t));
  }
  /** Woken by "hey jarvis": what was said in the room before that is not for him. */
  function afterWake(t) { const m = woke && WAKE_IN.exec(t); return m ? m[1].trim() || 'jarvis' : t; }
  const isFinal = () => !!(results.length && results[results.length - 1].isFinal);
  function cutIn() { cutT = clear(cutT); const t = turnText(); turnOpen = true; hush(); heard(t); sync(); }
  function heard(t) {
    if (t === lastTurn) return; const more = words(t).length - words(lastTurn).length; lastTurn = t; kick(more); pulse(); call(opt.onHeard, t, false);
    quietT = clear(quietT); if (closing === 2 && turnT) return; if (closing) closing = 2; if (!turnAt) turnAt = now(); clear(turnT); turnT = after(Math.max(0, Math.min(closing ? 300 : unfinished(t) ? TURN_LONG_MS : TURN_MS, turnAt + LONGEST_MS - now())), endTurn);
  }
  function openTurn() {
    turnOpen = true; spoke = closing = false; waiting = clear(waiting); mode = ''; gaveUp = false; want = true; startRec();
    clear(quietT); quietT = after(QUIET_MS, rest); sync();
  }
  function closeTurn() { turnOpen = false; closing = false; turnAt = 0; lastTurn = ''; turnT = clear(turnT); quietT = clear(quietT); cutT = clear(cutT); }
  /** Nobody speaks: be still. With the wake word switched on, the ear stays open for "hey jarvis" only. */
  function rest() { if (turnOpen && !lastTurn && deafEar(false)) return; const keep = wakeOn() && want; closeTurn(); if (keep) { forget(); mode = 'wake'; if (!rec && !againT) startRec(); } else stopEar(); sync(); }
  /** These words are done. A result the browser has not closed would come back with old words in it, so then the recogniser starts anew. */
  function forget() {
    const openEnd = results.length > base && !isFinal(); base = results.length; carry = ''; lastTurn = ''; turnT = clear(turnT);
    if (openEnd && rec) { const r = rec; deaf = true; try { (r.abort || r.stop).call(r); } catch (e) { /* ignore */ } after(1500, () => { if (rec === r && deaf) { rec = null; deaf = false; if (want) startRec(); } }); }
  }
  function endTurn() {
    turnT = clear(turnT); turnAt = 0; const t = afterWake(turnText()); forget();
    const stop1 = closing && !t; closing = false; if (stop1) { rest(); return; }
    if (!t || hushOnly(t)) { if (t) call(opt.onHeard, t, true); if (A && !A.ended && /\b(?:stop|quiet|silence|hush|shut|enough)\b/.test(plain(t))) A.muted = true; quietT = clear(quietT); if (handsOn() || /jarvis|wait|hold/i.test(t)) quietT = after(QUIET_MS, rest); else rest(); flush(); sync(); return; }
    closeTurn(); if (!handsOn()) { if (wakeOn()) mode = 'wake'; else stopEar(); } else { clear(waiting); waiting = after(180000, rest); }
    send(t);
  }
  function send(t) { const m = WAKE.exec(t) || /^\W*jarvis\b[\s,.!?:]+(.+)$/i.exec(t), q = (m && m[1] ? m[1] : t).trim(); noted = ''; woke = false; sync(); call(opt.onHeard, q, true); call(opt.onAsk, q); }

  /* ---------------------------------------------------------------- listening with Claude's dictation: one tap, one turn */
  let D = null;
  const dText = (d) => (d.text + d.part).replace(/\s+/g, ' ').trim();
  function startDict() {
    const d = { text: '', part: '', last: '', t: 0, ending: false }; let p;
    try { p = dict.start(); } catch (e) { p = Promise.reject(e); }        // first, straight from his tap; everything else after it
    D = d; sync(); Promise.resolve(p).then(() => { if (D === d && !d.t && !d.ending) d.t = after(12000, () => endDict(d)); }, (e) => {
      if (D !== d) return; D = null; clear(d.t); const c = e && e.code;
      if (c === 'not_granted' || c === 'unavailable') { dict = null; refreshCaps(); note(IOS ? 'Tap the box and use the microphone key of your keyboard.' : 'I cannot listen here. You can type instead.'); } else if (c === 'no_gesture') once('Tap once more to talk.'); else if (c === 'rate_limited' || c === 'upstream_error') note('The microphone did not start. Tap me again in a moment.');
      flush(); sync();
    });
  }
  function dictWords() { const d = D; if (!d) return; const t = dText(d); if (t === d.last) return; kick(words(t).length - words(d.last).length); d.last = t; call(opt.onHeard, t, false); if (d.ending) return; clear(d.t); if (t && !d.from) d.from = now(); d.t = after(t ? Math.max(0, Math.min(unfinished(t) ? TURN_LONG_MS : TURN_MS, d.from + LONGEST_MS - now())) : 12000, () => endDict(d)); }
  function endDict(d) {
    if (D !== d || d.ending) return; d.ending = true; clear(d.t); d.t = after(dText(d) ? 1500 : 3000, () => dictDone(d)); let p;
    try { p = dict.stop(); } catch (e) { p = null; } Promise.resolve(p).then(() => dictDone(d), () => dictDone(d));
  }
  function dictDone(d, drop) { if (D !== d || dead) return; D = null; clear(d.t); const t = dText(d); if (t && !drop && !hushOnly(t)) send(t); else { if (t) call(opt.onHeard, t, true); flush(); } sync(); }

  /* ---------------------------------------------------------------- the keyboard's own microphone: words arrive without a key */
  const kb = { live: false, typed: false, seen: false, n: 0, val: '', t: 0, at: 0, keyAt: -1e9 }, NOT_SPOKEN = /^insertFrom|^history|^insertLineBreak|^insertParagraph/;
  const autoSend = () => store.get('jdeep.autosend') !== '0' && (caps.talk === 'keyboard' || IOS);
  function kbStop() { const was = kb.t || kb.live; kb.t = clear(kb.t); kb.live = false; if (was) call(opt.onSending, 0); sync(); }
  const kbReset = () => { kb.typed = false; kb.n = 0; };
  function kbKey(e) { if (e && (e.key === 'Shift' || e.key === 'Meta' || e.key === 'Control' || e.key === 'Alt' || e.key === 'Dictation')) return; kb.keyAt = now(); kb.typed = true; kbStop(); }
  function kbBefore(e) {
    kb.seen = true; kb.val = String(field.value || ''); if (!kb.val && now() - kb.keyAt > 80) kbReset(); const d = e && e.data, ty = (e && e.inputType) || '';
    /* one letter at a time is typing; only "I" or "a" can be a whole spoken word */
    if ((ty === 'insertText' && typeof d === 'string' && d.length === 1 && !(/^[IiaA]$/.test(d) && !/\S$/.test(kb.val))) || NOT_SPOKEN.test(ty)) { kb.typed = true; kbStop(); }
  }
  function kbInput(e) {
    const v = String(field.value || ''), was = kb.val, more = words(v).length - words(was).length; kb.val = v;
    if (!v.trim()) { kbReset(); kbStop(); return; }
    const ty = (e && e.inputType) || ''; if (!kb.seen && !was.trim() && now() - kb.keyAt > 80) kbReset();   // an empty field starts a new text
    kb.seen = false; if (NOT_SPOKEN.test(ty)) kb.typed = true; if (kb.typed) { kbStop(); return; }
    const one = more === 1, pickd = one && (/\s$/.test(v) || ty === 'insertReplacementText');      // the suggestion bar puts one whole word and a space
    if (more > 0 && !pickd) kb.n += more; if (kb.n < 1 || !autoSend()) { kbStop(); return; }
    if (talking()) hush(); kick(Math.max(1, more)); kb.live = true; kb.at = now(); kb.t = clear(kb.t); call(opt.onSending, 0); kb.t = after(60, kbTick); sync();
  }
  function kbTick() {
    kb.t = 0; if (!kb.live) return; if (String(field.value || '') !== kb.val) { kbStop(); return; }   // the page changed the field: not ours any more
    const f = Math.min(1, (now() - kb.at) / (kb.n < 3 ? SEND_SHORT_MS : unfinished(kb.val) ? SEND_MS + 1200 : SEND_MS)); call(opt.onSending, f); if (f >= 1) kbSend(); else kb.t = after(60, kbTick);
  }
  function kbSend() { const t = kb.val.trim(); kbReset(); kb.val = ''; kbStop(); if (t) { noted = ''; if (IOS) { try { field.blur(); } catch (e) { /* ignore */ } } call(opt.onAsk, t); } }          // without the blur the keyboard goes on dictating into the next question
  if (field) { on(field, 'keydown', kbKey); on(field, 'beforeinput', kbBefore); on(field, 'input', kbInput); }

  /* ---------------------------------------------------------------- the platform answers (late, or never) */
  const ask = (n) => { try { return Promise.resolve(opt.use ? opt.use(n) : null).then((x) => x || null, () => null); } catch (e) { return Promise.resolve(null); } };
  const sub = (f, h) => { try { const u = f && f(h); if (typeof u === 'function') offs.push(u); } catch (e) { /* an older platform */ } };
  function wireSound() {
    if (!tts || !tts.soundButton || !slot) return;
    try { Promise.resolve(tts.soundButton(slot)).then((v) => { if (!dead) { soundBtn = !!v; refreshCaps(); } }, () => {}); } catch (e) { /* ignore */ }
  }
  ask('tts').then((t) => {
    if (dead) return; tts = t;
    if (t) {
      sub(t.onLine && ((h) => t.onLine(h)), ({ id }) => { const p = out.find((x) => x.id === id); if (p) { started(p); flush(); } });
      sub(t.onPosition && ((h) => t.onPosition(h)), ({ ms, id }) => { const p = out.find((x) => x.id === id); if (!p || p.done) return; if (!p.started) started(p); if (clk && clk.p === p) { clk.base = ms / 1000 * clk.r; clk.at = now(); clk.pos = true; } });
      sub(t.onState && ((h) => t.onState(h)), ({ state: s, reason }) => {
        idleWatch = clear(idleWatch); if (s !== 'idle') return;
        if (reason === 'not_granted') { if (!refused) failed({ code: 'not_granted' }, []); return; } if (!talking() || engine() !== 'claude') return;
        const g = gen; idleWatch = after(1500, () => { if (g === gen && talking()) { for (const p of out) p.done = true; step(); } });   // silent, and no word from the promise: go on
      });
      sub(t.onSound && ((h) => t.onSound(h)), ({ on: o }) => { soundOn = !!o; if (o) { noted = ''; note(''); release(); } });
      if (t.setRate && rate() !== 1) { try { quiet(t.setRate(rate())); } catch (e) { /* ignore */ } }
      wireSound();
    }
    refreshCaps(); flush();
  });
  after(8000, () => { if (tts === undefined) { ttsLate = true; refreshCaps(); flush(); } });       // no answer for long: the device's voice may speak until then
  ask('dictation').then((d) => {
    if (dead || !d) return; dict = d;
    sub((h) => d.onPartial(h), ({ text }) => { if (D) { D.part = (D.text && text && !/^\s/.test(text) ? ' ' : '') + (text || ''); dictWords(); } });
    sub((h) => d.onFinal(h), ({ text }) => { if (D) { D.text += text || ''; D.part = ''; dictWords(); } });
    sub((h) => d.onState(h), ({ state: s, reason }) => {
      const d2 = D; if (!d2) return; if (s === 'listening' && !d2.t && !d2.ending) d2.t = after(12000, () => endDict(d2));
      if (s === 'idle') after(0, () => { if (reason === 'not_granted' || reason === 'unavailable') { if (D === d2) { D = null; clear(d2.t); dict = null; refreshCaps(); sync(); } } else dictDone(d2, reason === 'hidden' || reason === 'dismissed'); });
    });
    refreshCaps();
  });
  if (!speechDead) ask('permissions').then((p) => { if (dead || !p || !p.state) return; Promise.resolve(p.state('speech')).then((s) => { if (!dead && s === 'unavailable' && !granted) speechOff(); }, () => {}); });
  on(synth, 'voiceschanged', () => { refreshCaps(); flush(); });
  const first = after(0, refreshCaps); void first;
  { const talk = !speechDead ? 'speech' : field ? 'keyboard' : null; caps = { talk, say: null, handsFree: talk === 'speech', soundButton: false }; }

  function primeDevice() { if (primed || !synth || refused || tts || talking()) return; primed = true; try { const u = new W.SpeechSynthesisUtterance(''); u.volume = 0; synth.speak(u); } catch (e) { /* ignore */ } }

  /* ================================================================ what the face uses */
  const voice = {
    get caps() { return { ...caps }; }, get state() { return state; },
    tap() {
      if (dead) return; killed = false; primeDevice(); fails = 0;
      if (A && A.held && !talking() && now() - A.at < 60000) { release(); if (talking()) return; }   // this tap is the one the voice was waiting for
      if (kb.live) { kbSend(); return; }
      if (D) { if (dText(D) || D.t) endDict(D); else { const d = D; d.ending = true; try { quiet(dict.stop()); } catch (e) { /* ignore */ } dictDone(d, true); } return; }
      if (turnOpen && !talking()) { 
        /* his last words may still be on their way: give them a moment, but a second tap ends it at once */
        const t = turnText(), late = t ? now() - ear.at < 350 : spoke; if (closing || !late) { if (t) endTurn(); else if (!deafEar(true)) rest(); } else { closing = true; clear(turnT); turnT = after(t ? 350 : 900, endTurn); } return;
      }
      if (caps.talk === 'speech') { if (mode === 'wake' && rec) forget(); turnOpen = true; openTurn(); hush(); } else if (caps.talk === 'dictation') { startDict(); hush(); } else if (caps.talk === 'keyboard') { hush(); try { field.focus(); } catch (e) { /* ignore */ } }
    },
    handsFree(v) { if (v !== undefined) { store.set('jdeep.hands', v ? '1' : '0'); if (v) gaveUp = false; else if (!turnOpen && !wakeOn()) stopEar(); sync(); } return handsOn(); },
    begin(meta) { if (dead) return; if (talking() || wait.length) { hush(); } gen++; A = fresh(meta); wait = []; out = []; busyTries = 0; if (!killed && turnOpen && !turnText()) { closeTurn(); } waiting = clear(waiting); if (want) waiting = after(180000, rest); sync(); },
    words(whole) { if (dead) return; const N = speakable(whole, false); if (A && A.ended && (A.list.length ? N.every((x) => A.list.includes(x)) : A.dead)) return;   // a late echo of an answer that is over
      if (!A || A.ended) voice.begin(); if (A.muted) return; A.list = N; recalc(); if (wait.length) flush(); },
    end(reply) {
      if (dead) return; if (!A) A = fresh(); const r = typeof reply === 'string' ? { text: reply } : reply || {}, er = r.error; 
      if (er && er.code === 'cancelled') { if (!A.list.length && !A.ended) { finish(); A.closed = false; return; } A.ended = A.dead = true; A.list = []; hush(); return; }   // with nothing said yet it may belong to the answer before this one
     
      A.ended = true; A.list = speakable(!A.sent.length && r.say ? r.say : r.text || (er && er.text) || '', true); gather = clear(gather); recalc(); flush(true);
    },
    say(text) { if (dead) return; voice.begin(); voice.end({ text }); },
    hush() { if (dead) return; hush(); if (want && !turnOpen && mode !== 'wake' && handsOn() && !killed) openTurn(); },     // the ear is still open: say so
    stop() { if (dead) return; killed = true; const d = D; D = null; if (d) { clear(d.t); try { quiet(dict.stop()); } catch (e) { /* ignore */ } } waiting = clear(waiting); stopEar(); kbStop(); hush(); level = 0; call(opt.onLevel, 0); sync(); },
    on(v) { if (v !== undefined) { store.set('jdeep.voice', v ? '1' : '0'); if (!v) hush(); } return voiceOn(); },
    autoSend(v) { if (v !== undefined) { store.set('jdeep.autosend', v ? '1' : '0'); if (!v) kbStop(); } return store.get('jdeep.autosend') !== '0'; },
    wake(v) { if (v !== undefined) { store.set('jdeep.wake', v ? '1' : '0'); if (!v && mode === 'wake') stopEar(); sync(); } return store.get('jdeep.wake') === '1'; },
    choices() { if (refused) return []; return [...(tts ? CLAUDE_VOICES.map(([id, name]) => ({ id: 'claude:' + id, name, kind: 'claude' })) : []), ...deviceVoices().filter((v) => !ODD.test(v.name)).slice(0, 6).map((v) => ({ id: devId(v), name: v.name, kind: 'device' }))]; },
    choose(id) { store.set('jdeep.pick', String(id || '')); refreshCaps(); return voice.chosen; },
    get chosen() { const e = engine(); if (e === 'device') { const v = pickedDevice() || deviceVoices()[0]; return v ? devId(v) : null; } return e === null ? null : 'claude:' + claudeVoice(); },
    rate(r) { if (r !== undefined && Number.isFinite(+r)) { const x = Math.round(Math.max(0.8, Math.min(1.4, +r)) * 100) / 100; store.set('jdeep.rate', String(x)); if (clk) { clk.base = place(); clk.at = now(); clk.r = x; } if (tts && tts.setRate) { try { quiet(tts.setRate(x)); } catch (e) { /* ignore */ } } } return rate(); },
    prime() { if (dead) return; primeDevice(); release(); },
    attach(el) { slot = el || null; if (!dead) wireSound(); },
    destroy() {
      if (dead) return; gen++; const d = D; D = null; dead = true; for (const h of live) W.clearTimeout(h); live.clear();
      const r = rec; rec = null; want = false; if (r) { try { (r.abort || r.stop).call(r); } catch (e) { /* ignore */ } }
      if (d && dict) { try { quiet(dict.stop()); } catch (e) { /* ignore */ } }
      if (tts && talking()) { try { quiet(tts.stop()); } catch (e) { /* ignore */ } } if (tts && slot && tts.soundButton) { try { quiet(tts.soundButton(null)); } catch (e) { /* ignore */ } }
      if (synth && utter) { try { synth.cancel(); } catch (e) { /* ignore */ } } for (const f of offs) call(f); offs.length = 0; out = []; wait = []; state = 'idle';
    },
  };
  return voice;
}
