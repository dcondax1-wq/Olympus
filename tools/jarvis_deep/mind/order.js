/* JARVIS in the Claude app: "add a feature to ..." (2027-01-01). His sentence becomes one clear order for his builder (Claude Code): what, why, where, and how he will see
 * that it is done. He reads it, may change it, and only HIS yes sends it: one fixed task is started with the text (the page knows no other door). Unclear = not sent twice. */
const arr = (x) => (Array.isArray(x) ? x : []), cut = (s, n) => { s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };
export const SERVER = 'Claude Code Remote';
const WHY = {
  needs_reauth: 'Claude Code needs a new sign-in: claude.ai, Settings, Connectors, Claude Code Remote.', server_not_connected: 'The Claude Code connector is not on: claude.ai, Settings, Connectors.', selection_required: 'Claude asks which Claude Code connector to use: choose one, then say "send it".',
  not_in_manifest: 'The Claude Code connector is switched off for this page.', approval_required: 'Claude wants your OK for the connector first: allow it, then say "send it".', blocked_by_policy: 'This page is not allowed to start the builder here.', none: 'There is no door to your builder in this view.',
};
export const ASK = (q, ctx) => `You turn one sentence of a man who cannot code into an order that a strong engineer can build from without asking back. The system is Olympus: his private site of dashboards (phone first), JARVIS, a trading bot that is switched off, a small web agency.
${ctx}
HIS WORDS: "${q}"

Reply with only JSON:
{"title":"under 9 words, starts with a verb","where":"the page or part it belongs to, by its real name from the list","why":"what it gives him, one sentence","want":["2 to 6 lines: what he will see or be able to do, concrete: what it shows, where it stands, what a tap does, phone and computer"],"done":["2 to 5 checks HE can do himself on his phone, each: do this, see that"],"leave":["0 to 3 things that must stay as they are"],"size":"small|medium|big","ask":"ONE question, only if the order would be wrong without the answer, else empty"}
Keep every wish he named, in his own words where they are clear; choose the sensible thing where he left it open and write it down. Nothing that trades, arms, sizes, pays or sends by itself.`;
/** the order as he reads it, and as it is sent */
export function orderText(j, q) {
  const l = (L) => arr(L).map((x) => '- ' + cut(x, 260)).join('\n');
  return [`${cut(j.title, 90)}`, `Where: ${cut(j.where, 120) || 'you choose the best place'}`, j.why ? `Why: ${cut(j.why, 240)}` : '', `What I want:\n${l(j.want)}`, `It is done when:\n${l(j.done)}`, arr(j.leave).length ? `Leave as it is:\n${l(j.leave)}` : '', `My words: "${cut(q, 600)}"`].filter(Boolean).join('\n\n');
}
const good = (j) => j && typeof j.title === 'string' && j.title.trim().length > 3 && arr(j.want).length > 0 && arr(j.done).length > 0;

/** o: { json(prompt, opt), context(q), mcp(), cfg, confirm(x), keep: {list(), add(x), drop(id)}, when() } */
export function createOrders(o) {
  let refused = '';
  async function send(text) {
    const mcp = await o.mcp(), id = o.cfg && o.cfg.trigger; if (!mcp || !id || refused) return { ok: false, why: WHY[refused] || WHY.none };
    const body = `ORDER FROM THE OWNER (from JARVIS in the Claude app, ${o.when()}; he read this text and said yes to sending it):\n\n${text.slice(0, 20000)}\n\nRules that stay: trading stays off; live money, sizes, arming and strategy need his own yes in chat. Build it, check it on a phone screen, publish it, and tell him in two lines what he can now do.`;
    try { await mcp.callTool(SERVER, 'fire_trigger', { trigger_id: id, text: body }, { cache: false }); return { ok: true }; } catch (e) {
      const c = e && e.code; if (c === 'blocked_by_policy' || c === 'not_in_manifest') refused = c;
      return ['server_unavailable', 'upstream_error', 'cancelled', 'response_too_large'].includes(c) ? { ok: false, unsure: true } : { ok: false, why: WHY[c] || 'The builder did not take it this time.' };
    }
  }
  /** show -> his yes -> send. Gives back the words for him */
  async function offer(x) {
    const yes = await o.confirm({ title: 'Send this to your builder?', text: x.text, yes: 'Send it', no: 'Not now', edit: true });
    if (yes === false) { await o.keep.add(x); return { text: `Not sent. "${x.title}" waits under Awaiting approval; say "send it" when you want it built.`, sent: false }; }
    const r = await send(typeof yes === 'string' && yes.trim().length > 20 ? yes : x.text);
    if (r.ok) { await o.keep.drop(x.id); return { text: `It is with your builder now: **${x.title}**. He answers in your Claude Code chat; a ${x.size === 'big' ? 'big one like this takes hours' : x.size === 'medium' ? 'job this size takes an hour or so' : 'small one like this is usually quick'}.`, sent: true }; }
    await o.keep.add(x); return { text: r.unsure ? `I cannot tell whether it arrived: the line went quiet. Look in your Claude Code chat before you send it again. The order waits under Awaiting approval.` : `It is written but not sent. ${r.why} The order waits under Awaiting approval.`, sent: false };
  }
  /** a finished page for the builder ("put it online"): x = { title, brief, html, page (the page in a small form, see make/online.mjs), blanks }. He sees what goes, only his yes sends it, and it is sent once.
   * One message of the connector holds 64 KiB, counted in bytes: what is bigger is not cut, it is said */
  async function page(x) {
    const body = `ORDER FROM THE OWNER (from JARVIS in the Claude app, ${o.when()}; he saw this page on his screen and said yes to sending it):\n\n${x.brief}\n\nRules that stay: trading stays off; live money, sizes, arming and strategy need his own yes in chat.\n\n${x.page}`, size = new TextEncoder().encode(body).length, left = arr(x.blanks).slice(0, 5).map((b) => b.label).join(', ');
    if (size > 64000) return { text: `"${cut(x.title, 60)}" is too big for one message to your builder. Save it as a file and give that file to Claude Code.`, sent: false };
    const yes = await o.confirm({ title: 'Put this online?', text: `"${cut(x.title, 80)}" goes to your builder (Claude Code), the whole page as you see it here.\n\nHe puts it up as a private page and gives you the link in your Claude Code chat. Only after you say so there can others open it.${left ? `\n\nStill blank in it: ${left}.` : ''}`, yes: 'Send it', no: 'Not now' });
    if (yes === false) return { text: 'Not sent. It stays on your shelf.', sent: false }; const mcp = await o.mcp(), id = o.cfg && o.cfg.trigger; if (!mcp || !id || refused) return { text: `Nothing was sent. ${WHY[refused] || WHY.none} Or save it as a file and give it to Claude Code.`, sent: false };
    try { await mcp.callTool(SERVER, 'fire_trigger', { trigger_id: id, text: body }, { cache: false }); return { text: `It is with your builder now: **${cut(x.title, 80)}**. The link comes in your Claude Code chat.`, sent: true }; } catch (e) { const c = e && e.code; if (c === 'blocked_by_policy' || c === 'not_in_manifest') refused = c; return { text: ['server_unavailable', 'upstream_error', 'cancelled', 'response_too_large'].includes(c) ? 'I cannot tell whether it arrived: the line went quiet. Look in your Claude Code chat before you send it again.' : `Nothing was sent. ${WHY[c] || 'The builder did not take it this time.'} Or save it as a file and give it to Claude Code.`, sent: false }; }
  }
  async function make(q, opt) {
    const j = await o.json(ASK(q, await o.context(q)), opt); if (!good(j)) throw { code: 'invalid_json', message: 'no order' };
    const x = { id: 'o' + Math.abs([...(j.title + q)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) | 0, 7)).toString(36), title: cut(j.title, 90), size: ['small', 'medium', 'big'].includes(j.size) ? j.size : 'small', text: orderText(j, q), q };
    if (typeof j.ask === 'string' && j.ask.trim().length > 6) return { question: cut(j.ask, 220), x }; return { x };
  }
  return { make, offer, page, send, list: () => o.keep.list(), drop: (id) => o.keep.drop(id) };
}
