/* Calling and writing to people from his own computer (APPHANDS). The people book, every sentence and every rule (who is meant, when nobody is rung) are CALLS': jarvis/calls/index.js.
 * Here is only what that page cannot do by itself: this Mac or PC as its helper. Discord through CALLS' own fixed script, his Contacts, and the door he asked for opened at once
 * (the phone line, FaceTime, a written message): the last press stays his. */
import { Say, one, fold, phone, mail, costly } from './guard.js';
const KEYS = ["ctrl+'", "cmd+'", 'ctrl+['], JOBS = ['call', 'video', 'open', 'hangup', 'answer', 'decline', 'mute', 'deafen'];
const ASIDE = { answer: 'Answered.', decline: 'Declined.', mute: 'Done. Discord shows whether your mic is on.', deafen: 'Done. Discord shows whether you hear them.' };
const LATE = 'Discord did not answer in time, so I cannot tell whether it rang. Look there before you say it again.';
const DOOR = /^(?:tel:\+?\d{3,15}$|sms:\+?\d{3,15}(?:&body=[^\s<>"]*)?$|facetime(?:-audio)?:[\w.+@-]{5,120}$|discord:\/\/-\/channels\/@me(?:\/\d{15,22})?$|https:\/\/(?:wa\.me|t\.me|signal\.(?:me|link)|ig\.me|www\.instagram\.com|www\.snapchat\.com|web\.snapchat\.com|m\.me|zoom\.new|meet\.google\.com|teams\.(?:microsoft|live)\.com|facetime\.apple\.com|call\.whatsapp\.com|discord\.com|(?:[\w-]+\.)?zoom\.us)(?:[/?#][^\s<>"]*)?$)/;
/** the address on this list, without a way up and out of it, no line that costs money by the minute, and in Teams one person, not two */
function fine(href) {
  if (!DOOR.test(href) || /\.\.|%2e|%2f|%5c|\\/i.test(href.split(/[?#]|&body=/)[0]) || costly(/^(?:tel|sms|facetime(?:-audio)?):([^&]*)/.exec(href)?.[1])) return false;
  try { return !/[?&]users=/.test(href) || new URL(href).searchParams.getAll('users').every((x, i) => !i && !!mail(x)); } catch (e) { return false; }
}
export function createLine({ mod, steps, machine, kind, ready, allowed, storage, now, tell }) {
  const says = steps.says || {}, D = steps.discord; let trouble = '', two = [], wanted = false;
  const fill = (k, o) => String(says[k] || says.failed || 'Discord did not do that. Nobody was rung.').replace('{name}', () => o.name || o.title || 'them').replace(/\{title\}/g, () => o.title || '');
  const does = {
    /** one person out of the Mac's Contacts; two with that name are named, never picked */
    async person({ who }) {
      const t = one(who, 60); if (!t) return { ok: false }; if (!await allowed()) { wanted = true; return { ok: false }; } await ready();
      const L = (await machine().contacts(t)).map((p) => ({ name: one(p.name, 60), phone: (p.phones || []).map(phone).find(Boolean) || '', email: (p.mails || []).map(mail).find(Boolean) || '' })).filter((p) => p.name && p.phone), same = L.filter((p) => fold(p.name) === fold(t)), c = same.length === 1 ? same[0] : L.length === 1 ? L[0] : null;
      if (!c) { two = [...new Set(L.map((p) => p.name))].slice(0, 2); return { ok: false }; } return { ok: true, contact: c };
    },
    async discord_hands(a) {
      const job = String(a.job), chat = /^(?:call|video|open)$/.test(job), link = String(a.url || ''), find = String(a.find || ''), name = one(a.name, 60);
      if (!JOBS.includes(job) || (link && !/^discord:\/\/-\/channels\/@me\/\d{15,22}$/.test(link)) || (find && !/^[\w.# -]{2,40}$/.test(find)) || (chat && !(link || find))) return { ok: false, why: 'address', say: fill('address', { name }) };
      await ready(); const r = await machine().discord(D, { job, url: link, find, expect: (a.expect || []).map((x) => one(x, 80)).filter(Boolean).slice(0, 4), anyway: !!(a.anyway && link), ...(KEYS.includes(a.key) ? { keys: { ...(D[kind].keys || {}), call: a.key } } : {}) });
      const title = one(r.title, 80).replace(/[<>]/g, ''), k = r.ok ? r.state : r.why || 'failed'; return { ok: !!r.ok, state: r.ok ? k : '', why: r.ok ? '' : k, title, say: r.ok && ASIDE[job] ? ASIDE[job] : fill(k === 'who' && !title ? 'who_blank' : k, { name, title }) };
    },
  };
  const OS = { phone: false, async run(name, a) {
    if (!Object.hasOwn(does, name)) return { ok: false, why: 'failed', say: '' };
    try { return await does[name](a || {}); } catch (e) { const t = !(e instanceof Say) ? fill('failed', {}) : e.late ? LATE : e.need === 'accessibility' ? fill('permission', {}) : e.say; if (name === 'person') trouble = t; return { ok: false, why: e.need === 'accessibility' ? 'permission' : 'failed', say: t }; }
  } };
  const C = mod.createCalls({ OS, storage, now, device: kind, remote: async () => { throw new Error('this is the computer'); }, open() {}, tell });
  /** CALLS answers with a door to tap. On his computer his sentence was the tap, so it opens; what rings or sends is still pressed by him */
  async function carry(r) {
    const d = (r.apps || [])[0]; if (!d || !/^call_(?:call|video|text|open)$/.test(r.intent || '')) return r; const href = String(d.href);
    try {
      if (!fine(href)) throw new Say('I do not open that kind of link.'); await ready(); if (r.copy) await machine().copy(r.copy);
      await machine().link(href); return { ...r, apps: [], copy: '' };
    } catch (e) { return { ...r, text: `${r.text}${e instanceof Say ? ' ' + e.say : ''}` }; }
  }
  /** CALLS' reply in the shape of the hands. Its yes-or-no question becomes two buttons; typed or spoken "yes" works as well */
  async function shape(r) {
    if (!r) return null; r = await carry(r); let text = r.text, follow = r.follow;
    if (r.intent === 'call_ask' && !r.pending && two.length > 1) { text = `Which one: ${two.join(' or ')}?`; follow = two.map((n) => 'Call ' + n); } else if (trouble && !text.includes(trouble)) text += ' ' + trouble; two = []; trouble = '';
    const out = { ok: r.ok !== false, text, say: text === r.text && r.say ? r.say : text, private: true, links: (r.apps || []).map((a) => ({ href: a.href, label: a.label })), ...(follow ? { follow } : {}) };
    if (r.pending) { const p = r.pending, own = typeof p.commit === 'function'; out.pending = { text, commit: own ? async () => shape(await p.commit()) : () => hear('yes'), cancel: own && p.cancel ? async () => shape(await p.cancel()) : () => hear('no') }; } return out;
  }
  /** somebody he may have in Contacts, and the computer was never asked for: ask now (it may take him a while), then look once more */
  async function look(f) { trouble = ''; two = []; wanted = false; const r = await f(); if (!wanted || !r || r.intent !== 'call_ask') return shape(r); wanted = false; try { await ready(); } catch (e) { return shape(r); } return shape(await f()); }
  async function hear(text) { let t = text; const L = C.book.last(); if (L && L.way === 'discord' && now() - L.at < 14400000 && /^\W*(?:un)?mute (?:me|myself|my mic(?:rophone)?)\W*$/i.test(t)) t = 'mute me on discord'; return look(() => C.hear(t, {})); }
  /** what a model may ask for. It waits for his yes every time (CALLS: ask 'first') */
  const tools = C.tools().map((t) => ({ ...t, team: 'apphands', ms: 120000, run: (a) => look(() => t.run(a)) }));
  return { hear, tools, book: C.book, waits: () => C.waits(),
    /** "text Alex I'm late" for somebody who is not in the book: a name, a family word or a contact. "text analysis in python" is a question, not a message */
    async write(a) { const who = one(a.who, 60); if (!a.app && !/^(?:mom|mum|mama|dad|papa|grandma|grandpa|bro|sis)$|^[A-Z0-9]/.test(who) && !(await allowed() && (await does.person({ who }).catch(() => ({}))).ok)) return null; return tools.find((t) => t.name === 'message_person').run(a); } };
}
