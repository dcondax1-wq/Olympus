// THE HOUSE AND THE PHONE BY VOICE: lights, music, warmth, scenes, do not disturb, an alarm, the way home. jarvis/anywhere-ask.js and renaissance/jarvis-voice.js ask it.
// What is real: a web page may open Apple's Shortcuts by its documented address (shortcuts://run-shortcut?name=...&input=text&text=..., Apple's Shortcuts guide) and Maps.
// It may not touch HomeKit, Focus or alarms itself, and it is not told whether the shortcut worked: so he says "Asking your phone", never "done".
// First time: one sentence on what to make, once. After that the name is enough. "When I say movie night, run Dim" is kept on this device.
//   parse(text, mem) -> { row, name, input?, href } | { teach } | { forget } | { taught } | { ask } | { no } | null          pure, tested in node
//   createHouse({ storage }) -> { hear(text) -> reply | null, made(name) }       reply = { text, say?, run?: href, name?, first?: true, ask? }
// Doors, locks and the garage are never opened from here. Nothing about trades, bots, payments or sending.
export const KEY = 'jarvis.house.v1';
const one = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 120);
const bare = (t) => one(t).toLowerCase().replace(/[’'"“”]/g, '').replace(/[^a-z0-9: ]+/g, ' ').replace(/\s+/g, ' ').trim(), title = (t) => one(t, 60).replace(/[^\w &'-]/g, '').replace(/\b[a-z]/g, (c) => c.toUpperCase());
const core = (t) => bare(t).replace(/^(?:(?:hey|ok|okay|please|jarvis|can you|could you|would you|will you|lets|its|just)\b ?)+/, '').replace(/ (?:please|jarvis|for me|now|right now)$/, '').trim();
export const link = (name, text) => 'shortcuts://run-shortcut?name=' + encodeURIComponent(name) + (text ? '&input=text&text=' + encodeURIComponent(text) : '');
const NUM = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12 }, HR = '(' + Object.keys(NUM).join('|') + '|\\d{1,2})', hr = (x) => NUM[x] || +x;
/** "half past six" -> 6:30, "seven thirty" -> 7:30, only behind at / for / to */
export const digits = (t) => t.replace(new RegExp(`\\bhalf past ${HR}\\b`), (_, h) => hr(h) + ':30').replace(new RegExp(`\\b(?:a )?quarter (past|after|to) ${HR}\\b`), (_, w, h) => (w === 'to' ? `${hr(h) - 1 || 12}:45` : hr(h) + ':15')).replace(new RegExp(`\\b(at|for|to) ${HR}(?: (fifteen|thirty|forty five))?(?= |$)`), (_, w, h, n) => `${w} ${hr(h)}${n ? ':' + { fifteen: 15, thirty: 30, 'forty five': 45 }[n] : ''}`).replace(/ (?:oclock|in the morning)$/, (x) => (/morning/.test(x) ? ' am' : ''));
const NOT = /\b(?:trade|trades|trading|bot|bots|arm|disarm|buy|sell|order|orders|contracts?|position|account|accounts|payout|pay|payment|delete|send|post|mnq|nq|start ?bot)\b/i;
const ROOM = '(?:(living room|bedroom|kitchen|office|bathroom|hallway|desk|hall|den|basement|porch|garage|dining room|room) )?', HOME = 'the action "Control Home" and pick the ', S = (name, make, input) => ({ name, make, input });
/** the one table: how he says it, the shortcut's name, what goes in it */
export const ROWS = [
  { id: 'lights', say: 'Lights off', what: 'Lights on and off, also by room', hear: [new RegExp(`^(?:turn |switch |shut |put )?(?:all )?(?:the |my )?${ROOM}(?:lights?|lamps?)(?: (?:in|of) (?:the |my )?(living room|bedroom|kitchen|office|bathroom|hallway|den|basement|dining room))? (on|off|out)$`), new RegExp('^lights? (on|off) (?:in|of) (?:the |my )?(living room|bedroom|kitchen|office|bathroom|hallway|den|basement|dining room)$'), new RegExp(`^(?:turn|switch|shut) (on|off|out) (?:all )?(?:the |my )?${ROOM}(?:lights?|lamps?)(?: (?:in|of) (?:the |my )?(living room|bedroom|kitchen|office|bathroom|hallway|den|basement|dining room))?$`), /^(lights out|lights)$/],
    to: (m, t) => { const on = /\bon\b/.test(t) || t === 'lights', r = m.slice(1).find((x) => x && !/^(?:on|off|out|lights out|lights|room)$/.test(x)); return S(`${r ? title(r) + ' ' : ''}Lights ${on ? 'On' : 'Off'}`, HOME + (r ? r + ' ' : '') + `lights, turned ${on ? 'on' : 'off'}`); } },
  { id: 'dim', say: 'Lights to 30', what: 'Lights to a level', hear: [/^(?:set |turn |put |dim )?(?:the |my )?lights?(?: down| up)? (?:to|at) (\d{1,3})(?: percent)?$/, /^(?:dim|lower) (?:the |my )?lights?$/, /^(?:the )?lights? (?:down|lower)$/], to: (m) => (m[1] && +m[1] > 100 ? null : S(m[1] ? 'Lights To' : 'Lights Dim', HOME + (m[1] ? 'lights, with the brightness set to "Shortcut Input"' : 'lights at a low brightness'), m[1])) },
  { id: 'warm', say: 'Thermostat to 70', what: 'The thermostat', hear: [/^(?:set |turn |put )?(?:the |my )?(?:thermostat|temperature|heat|heating|ac|air conditioning)(?: (?:up|down))? (?:to|at) (\d{2})(?: degrees)?$/], to: (m) => S('Set Temperature', HOME + 'thermostat, with the temperature set to "Shortcut Input"', m[1]) },
  { id: 'scene', say: 'Movie night', what: 'Scenes: movie night, bedtime, I am home, I am leaving', hear: [/^(?:start |begin )?(movie night|movie time|bedtime|time for bed|dinner time|party time|reading time|game night)(?: mode)?$/, /^(?:im|i am) (home|leaving|heading out)$/], to: (m) => { const n = { 'movie time': 'Movie Night', 'time for bed': 'Bedtime', home: 'I Am Home', leaving: 'I Am Leaving', 'heading out': 'I Am Leaving' }[m[1]] || title(m[1]); return S(n, HOME + 'scene you want'); } },
  { id: 'music', say: 'Play something calm', what: 'Music by mood, artist or playlist', hear: [/^(?:play|put on) (?:me )?(?:some |a little |a bit of )?(music|something (?:[a-z]+ ?){1,4}|(?:[a-z0-9]+ ){1,5}(?:music|playlist|songs|radio|album))$/, /^(?:play|put on) (?:me )?some ([a-z][a-z0-9 ]{2,40})$/, /^(?:play|put on) (jazz|rock|rap|hip hop|classical|lofi|lo fi|country|pop|house|techno|blues|soul|reggae|piano|my playlist)$/], to: (m) => { const w = m[1].replace(/^something (?:to )?| ?(?:music|songs)$/g, '').trim(); return w ? S('Play Music', 'the action "Find Music" with "Shortcut Input" as the words, then "Play Music"', w) : S('My Music', 'the action "Play Music" and pick the playlist you like'); } },
  { id: 'musicstop', say: 'Pause the music', what: 'Pause, or the next song', hear: [/^(pause|stop|resume|skip) (?:the |my |this )?(?:music|song|track)$/, /^(next) (?:song|track)$/], to: (m) => (/next|skip/.test(m[1]) ? S('Next Song', 'the action "Skip Forward"') : S(m[1] === 'resume' ? 'Resume Music' : 'Pause Music', `the action "Play/Pause" set to ${m[1] === 'resume' ? 'Play' : 'Pause'}`)) },
  { id: 'dnd', say: 'Do not disturb', what: 'Do Not Disturb on and off', hear: [/^(?:(?:turn on|switch on|start|put on) )?do not disturb(?: (?:on|mode))?$/, /^(?:(?:turn off|switch off|stop|end) do not disturb|do not disturb off)$/], to: (m, t) => { const off = /\boff\b|^stop|^end/.test(t); return S(`Do Not Disturb ${off ? 'Off' : 'On'}`, `the action "Set Focus" and turn Do Not Disturb ${off ? 'off' : 'on'}`); } },
  { id: 'alarm', say: 'Wake me at 7', what: 'A real iPhone alarm', hear: [/^(?:wake me(?: up)?|set (?:an? |my )?alarm|alarm) (?:at|for) (\d{1,2}(?::\d\d| \d\d)? ?(?:am|pm|a m|p m)?|noon)(?: tomorrow| in the morning)?$/], to: (m) => { const x = /^(\d{1,2})(?:[: ](\d\d))? ?(a|p)?/.exec(m[1]); if (m[1] === 'noon') return S('Set Alarm', ALARM, '12:00 PM'); const h = +x[1], n = +(x[2] || 0); if (h > 23 || n > 59 || (x[3] && (h < 1 || h > 12))) return null; return S('Set Alarm', ALARM, `${h > 12 ? h - 12 : h || 12}:${String(n).padStart(2, '0')} ${x[3] ? x[3].toUpperCase() + 'M' : h > 11 ? 'PM' : 'AM'}`); } },
  { id: 'way', say: 'Drive home', what: 'Directions home', hear: [/^(?:drive (?:me )?|navigate |directions |route )(?:to )?(?:my )?(home|work)$|^take me (home)$/], to: (m) => S('Drive ' + title(m[1] || m[2]), `the action "Show Directions" with your ${m[1] || m[2]} address, by car`) },
  { id: 'torch', say: 'Flashlight on', what: 'The flashlight', hear: [/^(?:turn |switch )?(?:on |off )?(?:the |my )?(?:flashlight|torch)(?: (?:on|off))?$/], to: (m, t) => (/\boff\b/.test(t) ? S('Flashlight Off', 'the action "Set Flashlight", turned off') : S('Flashlight On', 'the action "Set Flashlight", turned on')) },
];
const ALARM = 'the action "Create Alarm" with the time set to "Shortcut Input"';
export function parse(text, mem) {
  const M = Object.assign({ say: {} }, mem), t = digits(core(text)), raw = one(text, 200).replace(/[“”"]/g, '').replace(/[.!?]+$/, ''); let m; if (!t || t.length > 120 || /^(?:dont|do not (?!disturb)|never)\b/.test(t)) return null;
  if ((m = /^(?:hey jarvis,? |jarvis,? )?(?:when(?:ever)?|if) i say (.{3,40}?),? (?:then )?(?:you )?(run|start|ask|answer|say)(?: the shortcut| the| my)? (?!steps)(.{2,80}?)(?: shortcut)?$/i.exec(raw))) {
    const k = core(m[1]), v = one(m[3], 80), run = /run|start/i.test(m[2]); if (run && (/,| and | then /i.test(v) || v.split(' ').length > 5)) return null;
    if (NOT.test(k) || (run && NOT.test(v))) return { no: 'Words about trades, bots and money keep their own meaning. Pick another phrase.' }; if (k.length < 4 || /^(?:yes|no|stop|okay|never mind|undo|go back|next|cancel)$/.test(k)) return { no: 'I need that word for myself. Pick a phrase of two words or more.' };
    return { teach: k, [run ? 'run' : 'ask']: run ? one(m[3], 60) : v };
  }
  if ((m = /^(?:forget|unlearn|remove) (?:the phrase |what )?(.{3,40}?)(?: means| phrase)?$/.exec(t)) && M.say[m[1]]) return { forget: m[1] };
  if (/^what (?:phrases|words|have i taught|did i teach)(?: you)?(?: do you know| have i taught you)?$/.test(t)) return { taught: true };
  const L = Object.prototype.hasOwnProperty.call(M.say, t) ? M.say[t] : null; if (L) return L.ask ? { ask: L.ask } : { row: 'own', name: L.run, href: link(L.run), make: 'whatever should happen' };
  if (/^(?:unlock|open|close|lock)(?: up)? (?:the |my )?(?:front door|back door|door|doors|garage|garage door|gate|safe|house|car)$/.test(t)) return { no: 'Doors and locks stay with your hand. Use the Home app for that one.' };
  if ((m = /^(?:run|start|open|use) (?:the |my )?(?:shortcut (.{2,40})|(.{2,40}?) shortcut)$/.exec(t))) { const w = m[1] || m[2]; return NOT.test(w) ? { no: 'I do not run anything about trades, bots or money.' } : { row: 'own', name: title(w), href: link(title(w)), make: 'whatever should happen' }; }
  if ((m = /^(?:give me |get |show |show me )?(?:directions|navigate|the way|the route|drive me|take me)(?: me)? to (?:the |a |an )?(.{3,60})$/.exec(t)) && !/^(?:my )?(?:home|work)$/.test(m[1]) && /direction|navigat|way|route|drive/.test(t) && !NOT.test(m[1])) return { row: 'maps', name: 'Maps', to: m[1], href: 'https://maps.apple.com/?daddr=' + encodeURIComponent(m[1]) + '&dirflg=d' };
  for (const r of ROWS) for (const h of r.hear) if ((m = h.exec(t))) { const x = r.to(m, t); if (x) return { row: r.id, name: x.name, input: x.input, make: x.make, href: link(x.name, x.input) }; }
  return null;
}
export function createHouse(o) {
  const cfg = o || {}, box = cfg.storage, read = () => { try { const x = JSON.parse(box.getItem(KEY) || '{}'); return { made: x.made || {}, say: x.say || {} }; } catch (_) { return { made: {}, say: {} }; } }, write = (x) => { try { box.setItem(KEY, JSON.stringify(x)); return true; } catch (_) { return false; } };
  return {
    is: (text) => !!parse(text, read()), own(text) { const c = parse(text, read()); return !!c && (c.row === 'own' || !!c.ask); },
    made(name) { const x = read(); x.made[name] = 1; write(x); },
    unmade(name) { const x = read(); delete x.made[name]; write(x); },
    hear(text) {
      const x = read(), c = parse(text, x); if (!c) return null; if (c.no) return { text: c.no };
      if (c.ask) return { ask: c.ask };
      if (c.teach) { x.say[c.teach] = c.run ? { run: c.run } : { ask: c.ask }; if (Object.keys(x.say).length > 60) return { text: 'I know 60 phrases already. Forget one first.' }; return write(x) ? { text: c.run ? `Learned. "${c.teach}" runs your shortcut ${c.run}.` : `Learned. "${c.teach}" asks me: ${c.ask}.`, learned: c.teach } : { text: 'This phone does not let me keep that.' }; }
      if (c.forget) { delete x.say[c.forget]; write(x); return { text: `Forgotten: "${c.forget}".` }; }
      if (c.taught) { const L = Object.keys(x.say); return { text: L.length ? 'You taught me:\n' + L.map((k) => `${k}: ${x.say[k].run ? 'runs ' + x.say[k].run : 'asks ' + x.say[k].ask}`).join('\n') : 'Nothing yet. Say: when I say movie night, run Dim.' }; }
      if (c.row === 'maps') return { text: `Maps, to ${c.to}.`, run: c.href, name: 'Maps' };
      if (x.made[c.name]) return { text: `Asking your phone: ${c.name}${c.input ? ', ' + c.input : ''}.`, say: `${c.name}.`, run: c.href, name: c.name };
      return { text: `That needs one shortcut, made once. In the Shortcuts app tap +, add ${c.make}, and name it exactly "${c.name}". After that the words are enough.`, say: `Once, make a shortcut called ${c.name}. How is on the screen.`, first: true, name: c.name, then: c.href };
    },
  };
}
