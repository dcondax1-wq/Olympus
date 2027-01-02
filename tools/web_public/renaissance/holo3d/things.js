import { model, INK } from './model.js?v=1';
import { box, rod, ball, at } from './geo.js?v=1';
export async function make() { return model({ parts: [{ n: 'Box', say: 'a box', geo: box(.4, .4, .4, .03), col: INK.vio, out: [-.3, 0, 0], edge: true }, { n: 'Ball', say: 'a ball', geo: at(ball(.14, 24), .1, .34, 0), col: INK.ice, out: [.3, .1, 0] }, { n: 'Rod', geo: at(rod(.05, .5), -.3, .1, .2), col: INK.rose, out: [0, .2, 0] }, { n: 'Glass', geo: rod(.44, .9, 48), glass: true, rim: INK.vio, mute: true }] }); }
