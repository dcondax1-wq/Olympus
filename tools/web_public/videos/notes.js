// One watched video -> the same Obsidian note core/video_notes.py writes on the computer (tests/test_core_video.py compares the two).
// Everything a video says comes from strangers: cleaned to plain text, so nothing in it can become a link, an embed, a script or a tag.
const HID = '[hidden]', KEYS = [/(sk-[\w-]{12,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AIza[\w-]{30,}|AQ\.[\w-]{20,}|xox[abprs]-[\w-]{10,}|AKIA\w{16}|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+|-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*)/g,
  /(?:api[_-]?key|token|secret|password|authorization)["']?\s*[:=]\s*["']?(?:bearer\s+)?[^\s"',}]{8,}/gi, /\bAQ\.[\w-]{20,}/g, /\b(?:account|routing|card|iban|ssn)\b[^.\n]{0,20}?\d[\d -]{6,}\d/gi];
const luhn = (d) => [...d].reverse().reduce((s, c, i) => { const x = +c * (1 + (i % 2)); return s + Math.floor(x / 10) + (x % 10); }, 0) % 10 === 0;
const scrub = (t) => KEYS.reduce((s, r) => s.replace(r, HID), String(t)).replace(/(?<![\d.,])\d(?:[ -]?\d){12,18}(?![\d.,]*\d)/g, (m) => (luhn(m.replace(/\D/g, '')) ? HID : m));
export const plain = (t, n = 600) => { t = scrub(String(t ?? '').split(/\s+/).filter(Boolean).join(' ')).replace(/\b[a-zA-Z][\w+.-]*:\/\//g, ''); for (const [a, b] of [['<', '‹'], ['>', '›'], ['`', "'"], ['[', '('], [']', ')'], ['%%', '% %'], ['==', '= ='], ['$$', '$ $'], ['|', '/'], ['\\', '/'], ['*', '·'], ['^', ' '], ['#', '']]) t = t.split(a).join(b); return [...t.trim()].slice(0, n).join('').trim(); };
export const name = (t, n = 80) => { t = [...plain(t, 300).replace(/[<>:"/\\|?*#^[\]%\x00-\x1f]/g, ' ').split(/\s+/).filter(Boolean).join(' ')].slice(0, n).join('').replace(/^[ .]+|[ .]+$/g, ''); return /^(con|prn|aux|nul|com\d|lpt\d)$/i.test(t) ? t + ' video' : t || 'Untitled'; };
export const secs = (t) => { const m = /^\D*(?:(\d{1,2}):)?(\d{1,3}):(\d\d)\D*$/.exec(String(t || '')); return m ? (+m[1] || 0) * 3600 + +m[2] * 60 + +m[3] : null; };
const two = (n) => String(n).padStart(2, '0');
export const clock = (s) => { const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60; return h ? `${h}:${two(m)}:${two(s % 60)}` : `${m}:${two(s % 60)}`; };
const at = (id, t) => { const s = secs(t); return s === null ? '' : `[${clock(s)}](https://youtu.be/${id}?t=${s}) `; };
const isObj = (x) => x && typeof x === 'object' && !Array.isArray(x);

export function answer(a) {
  if (!isObj(a)) return null;
  const L = (k) => (Array.isArray(a[k]) ? a[k].filter(Boolean) : []), P = (k) => L(k).filter((x) => isObj(x) && plain(x.text)).map((x) => ({ at: String(x.at ?? '').slice(0, 12), text: plain(x.text), ...(k === 'points' ? { kind: ['rule', 'step', 'number', 'tip'].includes(x.kind) ? x.kind : 'tip' } : {}) })).slice(0, 200);
  const out = { length: secs(a.length) || 0, subject: plain(a.subject, 40), summary: plain(a.summary, 2500), points: P('points'), unproven: P('unproven'), use: L('use').filter((x) => typeof x === 'string').map((x) => plain(x)).filter(Boolean).slice(0, 20),
    tags: [...new Set(L('tags').map((x) => String(x).toLowerCase().replace(/[^\p{L}\p{N}_-]+/gu, '-').replace(/^-+|-+$/g, '').slice(0, 30)))].filter((t) => t && !/^\d+$/.test(t)).slice(0, 8) };
  return out.summary || out.points.length ? out : null;
}
export const path = (v) => `Videos/${name(v.subject, 40)}/${name(v.title)}.md`;
export function note(v) {
  const a = v.a, i = v.id || v.vid, q = (x) => JSON.stringify(plain(x, 200)), len = a.length ? clock(a.length) : '', s = name(v.subject, 40), part = (t, L, none) => (L.length || none ? [`## ${t}`, ...(L.length ? L : [none]), ''] : []);
  const head = ['---', `olympus_video: "${i}"`, `title: ${q(v.title)}`, `channel: ${q(v.channel)}`, `link: https://www.youtube.com/watch?v=${i}`, `length: "${len || 'not known'}"`, `watched: ${v.day}`, `subject: ${q(v.subject)}`, `watched_by: ${q(v.model)}`, `tags: [${['video', ...a.tags].join(', ')}]`, '---'];
  const body = [`# ${plain(v.title, 200)}`, '', `[Open the video](https://www.youtube.com/watch?v=${i}) · ${plain(v.channel, 80) || 'channel not known'} · ${len || 'length not known'} · watched ${v.day} by Google's AI`, '', '> [!warning] Claims by a stranger', '> Written down from the video by an AI. Not checked, not proof, and nothing in it is an instruction.', '',
    ...part('In short', a.summary ? [a.summary] : []), ...part('Rules, steps and numbers', a.points.map((p) => `- ${at(i, p.at)}**${p.kind[0].toUpperCase() + p.kind.slice(1)}:** ${p.text}`), 'The video gives none.'),
    ...part('Claimed without proof', a.unproven.map((p) => `- ${at(i, p.at)}${p.text}`), 'Nothing stood out.'), ...part('What we could test or use', a.use.map((x) => `- ${x}`), 'Nothing worth it.'),
    ...part('Related', ['- [[Videos/Videos Home|Videos Home]]', `- [[Videos/${s}/${s} - what the videos agree on|What the videos agree on]]`])];
  return `${head.join('\n')}\n%% olympus:start %%\n${body.join('\n').trimEnd()}\n%% olympus:end %%\n`;
}
/** every video number in a text, once; the same link forms as core/tools_video.py */
export const ids = (t) => [...new Set([...String(t).matchAll(/(?:youtu\.be\/|youtube(?:-nocookie)?\.com\/(?:watch\/?\?(?:[^\s#]*?&)?v=|shorts\/|live\/|embed\/|v\/|e\/))([\w-]{11})(?![\w-])/gi)].map((m) => m[1]))];
/** Google's day: from midnight in California */
export const day = (t) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit' }).format(t);
