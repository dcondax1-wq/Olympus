# A new opening film for Olympus: five worlds, the owner picks one (Sat 2026-12-26, night)

**His words (22:46 ET):** "I don't really like our intro when I click Olympus, so give me some very high detailed, very cool effects and previews that we could do."
He is one trader, not a coder, opens Olympus on an iPhone 16 Pro many times a day. You make ONE of five films. He sees all five next to each other tomorrow morning.

## What he does not like, what he loves
- Today's film (`tools/web_public/renaissance/assets/olympus-intro.mp4`): 22 seconds, pink haze, neon blocks, a spiky ball, a tunnel of light. Too long, too soft, looks like a game.
- He loved the five dashboard films (`olympus-intro-tab-*.mp4`, take one sheet of each): a black room, one thing, very fine detail, crisp light. Tonight he picked the sharpest, blackest,
  finest of three chart looks and called the round one before "play do" (soft, toy-like, fat shapes). So: **real material, real light, real depth, detail down to the last pixel.**
- Older rules that stand: no gold, brass, orange or amber anywhere; no purple or pink haze; black is black; nothing written on the film (no word, no number, no logo, no account); no shake,
  no pulse on a beat; no light edges or bars; no Greek things (columns, laurels, statues, serif letters).

## The film (the same clock for all five, so his song fits every one)
One unbroken shot, no cut, 10.2 seconds. The song's heaviest bar starts at **5.20 s**, the next one at 7.80 s.
- **0.0 to 5.2 build.** It starts in black with something so close and so real that he looks twice. One idea, growing. Detail he can only see on the third watch.
- **5.2 the turn.** THE effect, the moment he shows to a friend. Big, one clear movement, not a white flash.
- **7.8 the last answer** to the turn (something settles, locks, or lights up).
- **8.8 to 10.2 the last picture** stands almost still, only breathing. His Home page melts in over it: the summit's tip at **50 % of the width, 27 % of the height**; from 42 % downwards dark and
  calm, because the page's words stand there. On a wide screen (2560 x 1440) the tip is at 66 % / 30 % and the left half is dark and calm.
The summit is Olympus. `kit/mount.py` gives the shape he knows from his Home (you may make it steeper, finer or rebuild it better, but it must read as one proud peak).
Colours: black, graphite, steel, white, ice blue (`#BFE1FF` to `#5FB4FF`), at most one deep second blue. Light does the work: long strips, rims, one key light with a reason.

## The five worlds
1. **`double` Sixteen million.** One grain of light hangs in black. It splits: 2, 4, 8, 16 ... each doubling is real and seen, first slow, then faster and faster: after 24 doublings there are
   16,777,216 grains, every one drawn. It is what money does when it compounds. By about 1,000 they are a swarm turning around us, by a million a river with folds and eddies, at the turn all of
   them stream at once onto a mountain nobody saw and it stands there made of grains: every gully and ridge, with spindrift blowing off the summit. Own renderer in C++ (threads, no Blender):
   splat grains into a float picture with depth of field (near ones become large soft discs), motion streaks, exact sub-pixel positions, then a filmic curve. Exact doubling: grain i's place = sum over
   the doublings so far of eased offsets drawn from a hash of its first k bits, so grains that have not split yet are truly one point. Light grains by a real light direction on the mountain (normal,
   shadow from a height map), not all equally bright: that is the difference between dust and sculpture. This one can be rendered at full 1206 x 2622 and 60 pictures a second.
2. **`machine` The movement.** A flight through the inside of a watch as large as a cathedral: black steel plates with fine stripes and circular graining, polished bevels that catch one line of
   light, dozens of wheels with true teeth turning at their right ratios, screws with slots, blue steel, clear sapphire bearings, a hairspring that breathes. No brass, no ruby, no gold. The camera
   passes so close that teeth go by out of focus. At the turn the bridge above us swings home and locks: its outline is the summit, and a line of light runs down its polished edge. It is his machine
   that works while he sleeps. Real geometry (numpy meshes with bevels), surface detail in the material (bump, anisotropy), Cycles.
3. **`glass` The glass.** It starts as the phone's own black screen: a hair crack runs across it, light bleeds through, the crack branches like real glass, and the screen breaks INWARDS, away
   from him, into a deep black room. Hundreds of splinters turn in slow motion, edges bright and green-blue-free (ice), faces like black mirrors: in some of them one sees, small and sharp, pieces of his
   worlds (stills from the five dashboard films). Time almost stops while we move between them. At the turn time runs back and all splinters rush together, and what they build is not the screen but the
   summit, cut from black glass. Everything by formula (each splinter: path, spin, time curve), so it can run backwards. The first two seconds must feel as if the phone itself broke.
4. **`dive` The dive.** From space to the summit without a cut: the thin blue line of the air over the night side of the Earth, city lights; we fall, faster; high clouds, lightning inside a storm that
   lights it from within; through the cloud sea at the turn, and there it stands in moonlight: a real mountain, snow and rock, wind tearing snow from the ridge, stars above, the cloud sea below. It must
   look filmed, not computed. Try real height data for the real Mount Olympus (free public elevation tiles, e.g. the AWS open "elevation-tiles-prod" terrarium tiles; a refusal is a no, then our own
   mountain at 8192 with finer erosion). Own ray marcher (see `tools/films/ascent`, `tools/films/worlds`) or Cycles, your choice: look first, tool second.
5. **`pins` The wall.** A field of half a million steel needles, packed like a honeycomb, each polished at its tip. We start between them, a finger's width above the tips, almost no sharp depth: they
   breathe like something asleep. A price runs through them as a wave: the real NQ day of 2026-12-23 from `data/NQ_5m.csv`, tips lighting up as it passes. We rise. At the turn the whole field shoots up
   and IS the summit, every needle at its own height; it overshoots a hair, settles, and a ring runs outwards. Instancing in Cycles (a first test: 60,000 needles, 603 x 1311, 48 samples, 30 s a picture).

## How good is good enough
Next to the title films of Westworld, Foundation or Dune it must not look poor. Look at your picture at true pixels and ask what gives it away as computer graphics: edges without a bevel, surfaces
without wear, light without a source, everything equally sharp, everything equally bright, repetition, emptiness without intent, denoiser smear. Fix the worst one, look again. At least four rounds
before anybody else sees it. Praise nothing in your report; say what is weak.

## Order of work (New York time)
1. `bash research/design/intro-1226/kit/setup.sh ~/bl` (not needed for `double`). `kit/cy.py` holds scene, strips, metals, camera, jerk-free paths, true motion blur and a film loop that can stop and
   go on. `kit/sheet.py` puts pictures side by side (look at sheets, not at single files), `kit/check.py` finds flicker, jumps, grey blacks, light edges, warm tones.
2. **By 00:20: three stills at 1206 x 2622**: an early moment, the turn, the last picture (jpg, under 1.5 MB each) in `research/design/intro-1226/<lane>/`. Push. Send the lead ONE message
   (`send_message`, session_id `session_0157vZy9yroQd2RyVxNCbDwo`: lane, commit, what is weak, three lines). Do not wait for an answer; if one comes, it goes first.
3. The whole film tiny (180 x 391, 12 a second, few samples): sheet of 24 pictures, fix the pace and the camera until the story reads without a word.
4. **By 02:00 start the real preview**: 804 x 1748, 24 a second, 10.2 s (603 x 1311 when a picture takes longer than about 55 s; `double`: 1206 x 2622 at 60). Look at the first ten, a middle and
   the last picture before you leave it running in the background. Temporal noise is the enemy: enough samples, the same light, then `check.py`.
5. While it runs: two wide stills, 2560 x 1440 (the turn, the last picture).
6. **By 06:00 hand in**: `film.mp4` with the song's piece (`ffmpeg -ss 11.72 -i tools/web_public/renaissance/assets/olympus-intro.mp4 -t 10.2 -vn -af afade=t=in:d=0.5,afade=t=out:st=9:d=1.2 song.m4a`,
   then `SONG=song.m4a bash kit/mp4.sh`), under 25 MB, the stills, your source, `NOTES.md` (ten lines: how to render the final at 1206 x 2622 and 60 a second, seconds per picture, what is weak). Push, second
   message to the lead. A film that is not finished by then: hand in the best part of it.

## Rules
Branch `night-1226-i-<lane>` only (`git push https://github.com/dcondax1-wq/Olympus HEAD:refs/heads/night-1226-i-<lane>`); never pc, main, control; no pull request; no force. Only your own folder.
Rendered single pictures never go into git (put them in `/tmp`). Push after every step: a usage limit can stop you at any moment. **Work lean:** the owner's usage runs fast. No helpers, do not read the rest of
the repo, at most about 25 looks at pictures, short commands, long renders in the background. The repo is public: nothing private, no names, no account, no real-time price. Commit as
`git -c user.name="Claude" -c user.email="noreply@anthropic.com"` with your session's trailer lines. Free tools only. No model names in files. No question to the owner.
