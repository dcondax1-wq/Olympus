/* Calling and writing to people from his own computer (APPHANDS). The people book, every sentence and every rule (who is meant, when nobody is rung) are CALLS': jarvis/calls/index.js.
 * Here is only what that page cannot do by itself: this Mac or PC as its helper. Discord through CALLS' own fixed script, his Contacts, and the door he asked for opened at once
 * (the phone line, FaceTime, a written message): the last press stays his. */
import { Say, one, fold, phone, mail } from './guard.js';
const KEYS = ["ctrl+'", "cmd+'", 'ctrl+['], JOBS = ['call', 'video', 'open', 'hangup', 'answer', 'decline', 'mute', 'deafen'];
const ASIDE = { answer: 'Answered.', decline: 'Declined.', mute: 'Done. Discord shows whether your mic is on.', deafen: 'Done. Discord shows whether you hear them.' };
const LATE = 'Discord did not answer in time, so I cannot tell whether it rang. Look there before you say it again.';
const DOOR = /^(?:tel:\+?\d{3,15}$|sms:\+?\d{3,15}(?:&body=[^\s<>"]*)?$|facetime(?:-audio)?:[\w.+@-]{5,120}$|discord:\/\/-\/channels\/@me(?:\/\d{15,22})?$|https:\/\/(?:wa\.me|t\.me|signal\.(?:me|link)|ig\.me|www\.instagram\.com|www\.snapchat\.com|web\.snapchat\.com|m\.me|zoom\.new|meet\.google\.com|teams\.(?:microsoft|live)\.com|facetime\.apple\.com|call\.whatsapp\.com|discord\.com|(?:[\w-]+\.)?zoom\.us)(?:[/?#][^\s<>"]*)?$)/;
/** a sentence that is an order to reach somebody: the computer may be asked for before the book looks him up in Contacts */
export const ORDER = /^(?:\W*(?:hey|hi|ok|okay|yo|please|jarvis|can you|could you|will you|just|go ahead and)\b[ ,]*)*(?:(?:video |voice )?call|ring|dial|face ?time|video|discord|text|message|imessage|dm|whats ?app|hang up)\b(?! (?:me|it|you|a|an)\b)/i;

export function createLine({ mod, steps, machine, kind, ready, allowed, storage, now, tell }) {
  const says = steps.says || {}, D = steps.discord; let trouble = '', two = [];
  const fill = (k, o) => String(says[k] || says.failed || 'Discord did not do that. Nobody was rung.').replace('{name}', () => o.name || o.title || 'them').replace(/\{title\}/g, () => o.title || '');
  const does = {
    /** one person out of the Mac's Contacts; two with that name are named, never picked */
    async person({ who }) {
      const t = one(who, 60); if (!t || !await allowed()) return { ok: false }; await ready();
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
      if (!DOOR.test(href)) throw new Say('I do not open that kind of link.'); await ready(); if (r.copy) await machine().copy(r.copy);
      if (kind === 'win' && /^(?:sms|facetime)/.test(href)) return { ...r, ok: false, apps: [], text: `${/^sms/.test(href) ? 'Messages' : 'FaceTime'} lives on your Mac and your iPhone, not on this PC.${r.copy ? ' Your words are on the clipboard.' : ''}`, say: '' };
      await machine().link(href); const t = r.text.replace(/ ?Tap to open it, then (\S)/, (x, c) => ' ' + c.toUpperCase()); return { ...r, apps: [], copy: '', text: t, say: '' };
    } catch (e) { return { ...r, text: `${r.text}${e instanceof Say ? ' ' + e.say : ''}` }; }
  }
  /** CALLS' reply in the shape of the hands. Its yes-or-no question becomes two buttons; typed or spoken "yes" works as well */
  async function shape(r) {
    if (!r) return null; r = await carry(r); let text = r.text, follow = r.follow;
    if (/^I do not (?:know how to reach|have .{1,60} yet\b)/.test(text) && two.length > 1) { text = `Which one: ${two.join(' or ')}?`; follow = two.map((n) => 'Call ' + n); } else if (trouble && !text.includes(trouble)) text += ' ' + trouble; two = []; trouble = '';
    const out = { ok: r.ok !== false, text, say: text === r.text && r.say ? r.say : text, private: true, links: (r.apps || []).map((a) => ({ href: a.href, label: a.label })), ...(follow ? { follow } : {}) };
    if (r.pending) out.pending = { text, commit: () => hear('yes'), cancel: () => hear('no') }; return out;
  }
  async function hear(text) { trouble = ''; two = []; let t = text; const L = C.book.last(); if (L && L.way === 'discord' && now() - L.at < 14400000 && /^\W*(?:un)?mute (?:me|myself|my mic(?:rophone)?)\W*$/i.test(t)) t = 'mute me on discord'; return shape(await C.hear(t, {})); }
  const will = { call_person: (a) => `${/^(?:yes|true|1)$/i.test(a.video || '') ? 'Video call' : 'Call'} ${a.who}${a.app ? ' on ' + a.app : ''}`, message_person: (a) => `Open a chat with ${a.who}${a.app ? ' on ' + a.app : ''}${a.text ? `, with the words "${a.text}"` : ''}. You press send` };
  /** what a model may ask for. It waits for his yes every time (CALLS: ask 'first') */
  const maybe = (d) => (/^optional\b/i.test(d) ? d : 'optional: ' + d), tools = C.tools().map((t) => ({ ...t, args: Object.fromEntries(Object.entries(t.args || {}).map(([k, d]) => [k, k === 'who' ? d : maybe(String(d))])), team: 'apphands', ms: 120000, step: t.name === 'people_list' ? 'Looking' : 'Calling', ...(will[t.name] ? { will: will[t.name] } : { reads: true }), hear: { call_person: /\b(?:call|ring|dial|face ?time|phone)\b/i, message_person: /\b(?:text|message|imessage|dm|write to)\b/i, people_list: /\b(?:who can (?:i|you) call|call(?:ing)? list|people book)\b/i }[t.name], run: async (a) => { trouble = ''; two = []; return shape(await t.run(a)); } }));
  return { hear, tools, book: C.book, waits: () => C.waits(), write: (a) => tools.find((t) => t.name === 'message_person').run(a) };
}
