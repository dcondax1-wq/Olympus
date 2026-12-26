/* One locked file (wave 12-26, p-remind): the host's own backup object, encrypted on this device with his passphrase. AES-256-GCM, the key from
 * PBKDF2-SHA-256 with 600,000 rounds, a fresh random salt and iv for each file. The passphrase is never stored, logged or sent, and nobody can
 * open the file without it. A wrong passphrase or one changed letter in the file = it does not open, and nothing on the device changes. */
export const KIND = 'olympus-planner-locked', ROUNDS = 600000, MIN = 10;
const te = new TextEncoder(), td = new TextDecoder();
const b64 = (u) => { let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); };
const un64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
export const can = () => !!(globalThis.crypto && crypto.subtle && crypto.getRandomValues);
/* the same words typed on a phone and on a keyboard: spaces, dashes and capitals never decide */
export const clean = (p) => String(p || '').normalize('NFKC').toLowerCase().replace(/[\s\-_]+/g, ' ').trim();
const head = (f) => te.encode([f.kind, f.v, f.rounds, f.salt, f.iv, f.saved].join('|'));   // signed with the data: nobody can change it unseen
async function keyOf(pass, salt, rounds) {
  const k = await crypto.subtle.importKey('raw', te.encode(clean(pass)), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: rounds }, k, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
/** an object -> the text of the locked file */
export async function lock(obj, pass, nowMs) {
  if (clean(pass).length < MIN) throw new Error('short');
  const salt = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12));
  const f = { kind: KIND, v: 1, note: 'Olympus planner, locked. Open it on Planner, Reminders, Move to another device.', saved: nowMs || 0, rounds: ROUNDS, salt: b64(salt), iv: b64(iv) };
  const key = await keyOf(pass, salt, ROUNDS), data = await crypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: head(f) }, key, te.encode(JSON.stringify(obj)));
  return JSON.stringify({ ...f, data: b64(new Uint8Array(data)) });
}
/** a file's text -> { ok, locked, x } | { ok: false, why }. A plain planner backup is told apart: { ok: true, locked: false, x } */
export function look(text) {
  let x; if (typeof text !== 'string' || text.length > 12e6) return { ok: false, why: 'That file is too big to be a planner file.' };
  try { x = JSON.parse(text); } catch (e) { return { ok: false, why: 'That is not a planner file (it could not be read).' }; }
  if (!x || typeof x !== 'object' || Array.isArray(x)) return { ok: false, why: 'That is not a planner file.' };
  if (x.kind !== KIND) return typeof x.kind === 'string' && /^olympus-planner/.test(x.kind) ? { ok: true, locked: false, x } : { ok: false, why: 'That is not a planner file.' };
  const good = x.v === 1 && Number.isInteger(x.rounds) && x.rounds >= 100000 && x.rounds <= 5000000 && ['salt', 'iv', 'data'].every((k) => typeof x[k] === 'string' && /^[A-Za-z0-9+/]+=*$/.test(x[k]));
  return good ? { ok: true, locked: true, x } : { ok: false, why: x.v > 1 ? 'This file was made by a newer planner. Open Olympus once with signal, then try again.' : 'This file is damaged.' };
}
/** the locked object -> { ok, obj } | { ok: false, why } */
export async function open(x, pass) {
  try { const salt = un64(x.salt), iv = un64(x.iv), key = await keyOf(pass, salt, x.rounds); return { ok: true, obj: JSON.parse(td.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv, additionalData: head(x) }, key, un64(x.data)))) }; }
  catch (e) { return { ok: false, why: 'That passphrase does not open this file, or the file is damaged. Nothing was changed.' }; }
}
/* 256 short everyday words, 8 bits each: six of them are 48 bits on top of the 600,000 rounds */
export const WORDS = ('acid acorn actor agent alarm album alley amber angle ankle apple april apron arena arrow aspen atlas attic audio badge bagel baker bamboo banjo barrel basil basket beach beard berry '
  + 'bishop blanket blaze block board boat bonus boots border bottle bowl branch brass bread brick bridge broom brush bucket buffalo bunny butter button cabin cable cactus camel camera canal candle canoe '
  + 'canvas carbon carpet carrot castle cedar cello chalk cherry chess circle clock cloud clover coach cobra cocoa coffee comet copper coral cotton cousin cradle crane crayon cricket crown cube curtain '
  + 'daisy dance denim desert diamond dinner dolphin donkey door dragon drum eagle earth easel echo eight elbow engine ember fabric falcon farmer feather fence fiddle finch flame flute forest fossil '
  + 'fox garden garlic gecko ginger giraffe glacier glove goat grape gravel guitar hammer harbor hazel helmet hiker honey horse hotel igloo island ivory jacket jaguar jelly jungle kayak kettle kitten '
  + 'koala ladder lagoon lamp lemon lentil lily lizard lobster lunar magnet mango maple marble market meadow melon mirror monkey mosaic motor mountain muffin napkin needle nickel noodle north nutmeg '
  + 'oasis ocean olive onion orbit orchid otter oven owl paddle panda paper parrot pasta peach peanut pebble pencil pepper piano pickle pigeon pillow pirate planet plum pocket pony potato pumpkin '
  + 'puzzle quartz quilt rabbit radio raven ribbon river robin rocket saddle salmon sandal saturn school shadow silver sister '
  + 'skate snail soccer sofa spider spoon spring squirrel stadium summer sunset table tiger toast tomato tower tractor trumpet tulip tunnel turtle velvet violin wagon walnut whale window zebra').split(' ');
export function phrase(n) { const r = crypto.getRandomValues(new Uint8Array(n || 6)); return [...r].map((b) => WORDS[b]).join(' '); }
