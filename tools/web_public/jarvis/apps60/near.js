// WHAT ONLY HIS PHONE CAN DO, IN ONE TAP (team PHONE, 2027-01-01): lights, alarm, focus, pause, flashlight ... A page cannot do these. So he first gets the nearest door: one button that opens the right app,
// or the one place to press. Building a shortcut, so that the words alone are enough, waits behind "More". Once it is made, the words run it (phone.js).
//   near(id, x, music) -> { app?, place?, text, say, more } | null       x = { name, input, text }       id = a row of ../anywhere-house.js or of ./recipes.js
const TOP = 'Swipe down from the top right corner', L = (app, text, say, place) => ({ app, text, say: say || text, ...(place ? { place } : {}) });
const SAID = (x) => { const n = String(x.name || ''); return n.slice(0, 1) + n.slice(1).toLowerCase(); }, ON = (x) => (/\boff\b/i.test(x.name) ? 'off' : 'on');
const T = {
  lights: (x) => L('home', `${SAID(x)}: one tap away, in the Home app.`, 'Home has your lights.'), dim: () => L('home', 'Your lights are one tap away, in the Home app. Slide the light there.', 'Home has your lights.'),
  warm: (x) => L('home', `The thermostat is one tap away, in the Home app${x.input ? `. Set it to ${x.input} there` : ''}.`, 'Home has the thermostat.'), scene: (x) => L('home', `${SAID(x)}: your scenes are one tap away, in the Home app.`, 'Home has your scenes.'),
  alarm: (x) => L('clock', x.input ? `Alarm, ${x.input}: not set yet. One tap opens the Clock, then the plus.` : 'Your alarms are one tap away. There: the plus.', `The Clock is ready. The plus, then ${x.input || 'the time'}.`, 'Alarms'), alarmoff: () => L('clock', 'Your alarms are one tap away. Switch it off there.', 'The Clock has your alarms.', 'Alarms'),
  timer: (x) => L('clock', `The iPhone timer is one tap away${x.input ? `. Set ${x.input} minutes there` : ''}.`, 'The Clock has the timer.', 'Timers'),
  musicstop: (x, m) => L(m, `${/next|skip/i.test(x.name) ? 'The next song' : /resume/i.test(x.name) ? 'Play' : 'Pause'} is one tap away in your music app, or on the lock screen.`, 'Your music app has it.'),
  dnd: (x) => L('settings', `${TOP}, hold Focus, and turn Do Not Disturb ${ON(x)}. The button opens Settings.`, 'Top right corner, then Focus.'), sleep: (x) => L('settings', `${TOP}, hold Focus, and turn Sleep ${ON(x)}. The button opens Settings.`, 'Top right corner, then Focus.'),
  torch: () => L('', `${TOP} and press the flashlight.`, 'Top right corner, then the flashlight.'), lowpower: (x) => L('settings', `In Settings tap Battery, then Low Power Mode ${ON(x)}.`, 'Settings, then Battery.'), battery: () => L('', 'The top right corner of your screen shows it. A page cannot read it.', 'The top right corner shows it.'),
  airplane: (x) => L('settings', `${TOP} and press the plane: ${ON(x)}. The button opens Settings.`, 'Top right corner, then the plane.'), wifi: (x) => L('settings', `${TOP} and press Wi-Fi: ${ON(x)}. The button opens Settings.`, 'Top right corner, then Wi-Fi.'),
  bluetooth: (x) => L('settings', `${TOP} and press Bluetooth: ${ON(x)}. The button opens Settings.`, 'Top right corner, then Bluetooth.'), hotspot: () => L('settings', 'In Settings tap Personal Hotspot.', 'Settings, then Personal Hotspot.'),
  brightness: () => L('', `${TOP} and slide the sun.`, 'Top right corner, then the sun.'), silent: (x) => L('', `The button on the left side does it, or ${TOP.toLowerCase()} and press the bell: silent ${ON(x)}.`, 'The button on the left side.'),
  volume: () => L('', 'The buttons on the left side change the phone. For my own voice say "talk louder".', 'The buttons on the left side.'), lock: () => L('', 'Press the button on the right side.'),
  speaker: (x, m) => L(m, `${TOP}, hold the music, and pick the speaker. The button opens your music app.`, 'Top right corner, hold the music, pick the speaker.'),
  photo: () => L('camera', 'The camera is one tap away. You press the button.', 'The camera, one tap.'), selfie: () => L('camera', 'The camera is one tap away. Turn it to your face there.', 'The camera, one tap.'),
  water: (x) => L('health', `One tap away, in Health. Add ${x.input ? x.input + ' of ' : ''}water there.`, 'Health has it.'), weight: (x) => L('health', `One tap away, in Health. Add ${x.input || 'your weight'} there.`, 'Health has it.'),
};
T['speaker-off'] = T.speaker;
export function near(id, x, music) { const k = T[id] ? id : String(id || '').replace(/-(?:on|off)$/, ''), f = T[k]; return f ? f(x || {}, music || '') : null; }
/** another team has a real door for these (a call, a text): a recipe of ours comes only after he made it */
export const THEIRS = /^(?:facetime|omw|timer)$/;
