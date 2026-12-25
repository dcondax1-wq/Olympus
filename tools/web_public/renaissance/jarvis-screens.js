/* WHAT IS ON EACH MONITOR of the command room. ES module. STUB: names and order; the real drawings with his real numbers follow with the same shape.
 *   import { screens } from './jarvis-screens.js';  const list = await screens();  room.screens(list)
 *   each: { id, name, href, draw(ctx, w, h, t, data), data, say }   say = one plain sentence with the exact numbers; href = the page behind "Open" */
const P = [['trading', 'Trading', 'trading.html'], ['accounts', 'Accounts', '../accounts/'], ['payout', 'Payout', 'mffu.html'], ['planner', 'Planner', 'planner.html'], ['data', 'Data', 'data.html'], ['agency', 'Agency', 'agency.html'], ['bots', 'The bots', 'bots.html'], ['news', 'News and events', 'today.html'], ['personal', 'Personal', 'personal.html']];
export async function screens() { return P.map(([id, name, href]) => ({ id, name, href, data: null, say: '', draw() {} })); }
export default screens;
