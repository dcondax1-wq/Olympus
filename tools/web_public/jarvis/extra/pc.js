// PC: his Windows PC. Rules: ./index.js. What a sentence means and every job is decided by the engine (core/tools_win.py); this file brings the sentence there, from the page on the PC
// itself or from the phone paired with it (renaissance/os/remote.js), keeps the one open question, and goes on from the last answer ("open the second one", "read it to me").
const YES = /^(?:yes|yeah|yep|yup|sure|ok(?:ay)?|do it|go(?: ahead| for it)?|move (?:them|it)|please do|fine)(?:[, ]+(?:please|do it|go ahead|jarvis|move them|thanks))*$/i, NO = /^(?:no|nope|nah|don'?t|do not|never ?mind|leave (?:it|them)|cancel|not now|stop)(?:[, ]+(?:thanks|thank you|jarvis|do that))*$/i;
const THAT = "(?:it|that|this|(?:that|this|the) (?:file|one|document|doc|picture|photo|pdf|folder)|the (?:first|second|third|fourth|fifth|last|newest|latest)(?: one| file| result)?|number \\d)";
const ON = new RegExp(`^(?:(?:(?:can|could) you|please|ok|and|now|actually|wait|no|nah)\\b[ ,]*)*(?:(?:open|read|zip|pack|unzip|turn|convert|rename|move|put|show)(?: up| me)? ${THAT}\\b.*|(?:put|bring|move) (?:it|that|them|everything|my files)(?: all)? back|undo(?: (?:that|it))?)$`, 'i');
const SAVE = /^(?:(?:can|could) you |please )*(?:save|put|keep|write) (?:that|this|it|your answer|the answer)(?: down)? (?:on|to|onto|in) (?:my|the) (?:windows )?pc(?: as (?:an? )?(word|pdf|text)(?: doc(?:ument)?| file)?)?(?: (?:called|named) (.{1,80}))?$/i;
const NAMES = /\b(?:my|the|this) (?:windows )?pc\b|\bwindows (?:pc|computer)\b/i, KEEP = 10 * 60e3, ASKED = 2 * 60e3;
export function create({ OS, remote, now = () => Date.now() } = {}) {
  let open = null, mine = 0, last = '';
  const far = remote || (() => import('../../renaissance/os/remote.js?v=2')), bare = (t) => String(t || '').trim().replace(/[\s.!?]+$/, '');
  const out = (r) => { const say = String(r.say || 'Done.').trim(); return { text: r.detail ? `${say}\n${r.detail}` : say, say, intent: `pc_${String(r.did || 'job').replace(/^pc_/, '')}`, src: 'core', from: r.from || 'Your PC', links: [], private: true, did: r.did || '', ...see(r) }; };
  /** the picture in light: the files it found or made, or how full the memory is (docs/os/brief/night-0101/SHAPES.md) */
  const see = (r) => { const f = (r.items || []).filter((i) => i && i.path).slice(0, 8).map((i) => ({ name: String(i.title || i.name || '').slice(0, 30), type: (/\.(\w{1,5})$/.exec(i.title || i.name || '') || [])[1], where: i.folder || '' })).filter((i) => i.name), m = r.facts && r.facts.used;
    return f.length ? { visual: { kind: 'file', id: 'pc', title: 'On your PC', unit: '', from: 'Your PC', data: f.length > 1 ? { items: f } : f[0] } } : m >= 0 ? { visual: { kind: 'gauge', id: 'pc', title: 'PC memory in use', unit: '%', from: 'Your PC', data: { value: m, min: 0, max: 100 } } } : {}; };
  const line = (say, intent = 'pc_off') => ({ text: say, say, intent, src: 'core', from: 'This device', links: [], private: true });
  /** the engine's answer; one that waits for his yes keeps the question here */
  function told(r) { open = r.approval ? { id: r.approval, at: now() } : null; mine = now(); const p = out(r); if (open) { if (!/\?/.test(p.say)) p.text = p.say = `${p.say} OK?`; p.pending = { summary: p.say }; } return p; }
  async function run(tool, args) {
    if (OS.phone) {          // a phone: only when it is paired, and only with the PC itself
      const R = await far().catch(() => null), s = R && R.state ? R.state() : {};
      if (!s.paired) return line('Your PC does that. Pair this phone once: on the PC open Olympus and say, pair my phone.');
    }
    const r = await OS.run(tool, args).catch(() => null);
    if (!r || r.off) return line('Your PC is not answering. Is it on, with Olympus open?');
    if (r.ok === false && r.kind === 'not_ready' && /Your Windows PC does that/.test(r.say || '')) return line(OS.phone ? (r.far ? 'This phone is paired with your Mac, not with the PC. Say it at the PC.' : 'Your PC is not answering. Is it on, with Olympus open?') : 'That is a job for the Windows PC. Say it there.');
    if (r.ok === false && /There is no tool called pc_/.test(r.say || '')) return line('The Olympus on your PC is older than this page. Paste its one line there again, then I can.');
    return told(r);
  }
  async function hear(text) {
    const t = bare(text); if (!OS || !t || t.length > 2000) return null; const fresh = mine && now() - mine < KEEP;
    if (open && now() - open.at < ASKED) {
      const o = open;
      if (YES.test(t)) { open = null; const r = await OS.post('approve', { id: o.id, yes: true }).catch(() => null); return r && !r.off ? told({ ...r, say: String(r.say || '').replace(/^(\d+) of \1 done\. .*$/s, 'Changed: the file has its new place or name. Say: undo that, and it goes back.') }) : line('Your PC did not answer. Look there before you say it again.'); }
      if (NO.test(t)) { open = null; await OS.post('approve', { id: o.id, yes: false }).catch(() => null); return line('OK, nothing moves.', 'pc_no'); }
    }
    const s = SAVE.exec(t); if (s) { const words = last; if (!words) return line('There is no answer of mine to save yet.'); return run('pc_make', { kind: s[1] ? s[1].toLowerCase() : 'word', name: bare(s[2] || words.split('\n')[0].split(/\s+/).slice(0, 6).join(' ').replace(/[^\w &'-]+/g, ' ')) || 'JARVIS note', text: words.slice(0, 190000) }); }
    if (fresh && ON.test(t)) return run('pc_say', { text: t });
    if (OS.phone && !NAMES.test(t)) return null;          // on a phone he has to name the PC
    const c = await OS.get('can?q=' + encodeURIComponent(t)).catch(() => null);
    if (!c || c.ask || !/^pc_(?!wake$|save$)/.test(c.tool || '')) return null;
    if (c.tool === 'pc_no') { const r = await OS.say(t).catch(() => null); return r && r.ok ? told(r) : null; }          // what he never does needs no PC: every engine knows it
    return run('pc_say', { text: t });
  }
  return { hear, note(text, reply) { const i = String((reply && reply.intent) || ''); if (reply && reply.text && !SAVE.test(bare(text)) && !/^pc_(?:off|no)$/.test(i)) last = String(reply.text); if (!/^pc_/.test(i) && reply && reply.text) { mine = 0; open = null; } } };          // another subject ends the thread, and a yes to it is never a yes to mine
}
