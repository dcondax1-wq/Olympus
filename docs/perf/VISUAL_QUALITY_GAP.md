<!-- Research report 2026-12-15 (owner asked why Olympus visuals fall short). Measurements were taken in a CPU-only (SwiftShader) browser; harness in docs/perf/vq/ (node docs/perf/vq/pages.js with a local server on 127.0.0.1:8765 serving tools/web_public). -->
# Self-made brakes, not the iPhone, dull Olympus

The gap is mostly our own doing, not the iPhone's. The iPhone does set one real ceiling: a web page, including one opened from the Home Screen, gets **60 fresh pictures a second by default, even on 120 Hz Pro iPhones, and about 30 in Low Power Mode**. The creators the owner admires live under that same ceiling and still ship smooth 3D, because Safari on iPhone has run WebGPU (the newest 3D graphics system) since September 2025, and since December 14, 2026 it runs movement, fade and frosted-glass animations off the page's main work line. Olympus falls short for five reasons we control. First, the two screens he opens first (Home and Trading) have nothing moving on them at all. Second, the 3D we have is built from code instead of designed art, and most of it sits on pages the owner is redirected away from. Third, a speed "governor" draws the remaining 3D with as little as **17% of the screen's pixels** and switches off the frosted glass whenever it counts fewer than 45 pictures a second. That rule was tuned on a cloud computer with no graphics chip, where 3D runs at 2-6 pictures a second, and by its own logic Low Power Mode's 30 cap trips it on every page that uses it. Fourth, **about 275 agent branches made 2,527 site commits in 30 days**, stacking seven generations of looks on the main NQ page. Fifth, no agent has ever seen an Olympus page on a real phone's graphics chip. Closing the gap costs **$0**: three.js, GSAP, Blender and Poly Haven's art are free. My estimate is **8-11 helper-days** done in a fixed order: measure the real iPhone, retune the brakes and clean the heavy pages, give each main screen one smooth "hero moment", add one designed 3D piece where he wants "wow", and put one written art direction above every helper. The only platform limit worth the owner's time is the 60 cap, and he can lift it himself with one hidden Safari setting.

## The iPhone's ceiling is 60 smooth frames a second, and creators live under it too

A "frame" is one fresh picture on the screen. Sixty a second looks smooth, and 120 (Apple's ProMotion on Pro models) looks glassy. **Safari and Home Screen web apps hand a page 60 frames a second by default, even on 120 Hz iPhones.** The switch is a hidden Safari feature flag called "Prefer Page Rendering Updates near 60fps", and no website can turn it off ([rida.dev](https://rida.dev/blog/bypassing-ios-safari-60-fps-limit); [heise](https://www.heise.de/en/news/Safari-browsing-with-ProMotion-Initially-deactivated-on-iPhone-Mac-Co-11174983.html)). In August 2025 a WebKit engineer said that a Home Screen web app gets 60 fps with default settings. One user then reported 120 on an iOS 26 Home Screen app only after turning that flag off ([WebKit bug 294338](https://bugs.webkit.org/show_bug.cgi?id=294338)). The owner can flip it under Settings → Apps → Safari → Advanced → Feature Flags ([MacRumors](https://www.macrumors.com/how-to/enable-smoother-120hz-browsing-in-safari/)). One low-authority post says an iOS update switched it back on ([Threads](https://www.threads.com/@techwitheugene/post/DUvAva7E0Zg/if-youve-updated-to-i-os-and-safari-doesnt-feel-as-smooth-anymore-this-is)). **Low Power Mode is harsher: WebKit deliberately holds page animation to about 30 frames a second** and treats anything faster as a bug ([WebKit bug 215745](https://bugs.webkit.org/show_bug.cgi?id=215745)).

The other hard limits concern memory, not speed. iOS has refused drawing surfaces once their combined memory passes about 224-384 MB (the figure depends on device and iOS version), and it refuses any single surface larger than about 16.7 million pixels ([Apple Developer Forums](https://developer.apple.com/forums/thread/112218); [pqina](https://www.pqina.nl/blog/total-canvas-memory-use-exceeds-the-maximum-limit/); [pqina](https://pqina.nl/blog/canvas-area-exceeds-the-maximum-limit/)). It can also drop a 3D scene when the app goes to the background or memory runs short, so the page has to rebuild the scene when it comes back ([WebKit bug 300782](https://bugs.webkit.org/show_bug.cgi?id=300782)). An app opened from the Home Screen runs on the same engine as a Safari tab, and since iOS 26 every site added to the Home Screen opens as a web app ([WebKit, Safari 26.0](https://webkit.org/blog/17333/webkit-features-in-safari-26-0/)). No source shows a Home Screen app getting less graphics power than a tab.

Inside those walls the iPhone is generous, and it keeps getting more so:

- **WebGPU has shipped in Safari on iPhone since Safari 26.0 (September 2025)**, and WebKit says it "supersedes WebGL" ([WebKit](https://webkit.org/blog/17333/webkit-features-in-safari-26-0/)).
- **Safari 27.3, released December 14, 2026, now runs time-based animations of `transform` (moving, scaling, turning), `opacity` (fading), `filter` and `backdrop-filter` (the frosted-glass blur) on the phone's graphics side** ([Safari 27.3 release notes](https://developer.apple.com/documentation/safari-release-notes/safari-27_3-release-notes)). In plain words, they keep moving smoothly even while the page is busy loading data. Scroll-linked animations got the same treatment in 26.4.
- Smooth cross-page transitions have worked since Safari 18.2 ([WebKit, Safari 18.2](https://webkit.org/blog/16301/webkit-features-in-safari-18-2/)).
- Since Safari 17, a page can draw 3D from a background worker ([WebKit bug 253431](https://bugs.webkit.org/show_bug.cgi?id=253431)). One November 2026 developer report found this also gets past the 60 cap, reaching an average of 118 fps on an iPhone 18 Pro. Apple has not documented that route and could close it ([rida.dev](https://rida.dev/blog/bypassing-ios-safari-60-fps-limit)).

Current three.js practice budgets a phone scene at about **100 draw calls, 100,000 vertices, textures of 2048 px or less, and a pixel-ratio cap of 2** ([Utsubo, 2026](https://www.utsubo.com/blog/threejs-best-practices-100-tips)). That is plenty of room for one convincing hero scene.

So the platform blocks 120 Hz by default and punishes memory-hungry pages, but it does not block what the owner's reference creators make. They ship to the same iPhones under the same 60 cap. An on-screen meter that reads 60 on an iPhone 17 or 18 Pro is working as designed, not showing a fault ([rida.dev](https://rida.dev/blog/bypassing-ios-safari-60-fps-limit)).

## The two screens he opens first have nothing moving, and the 3D lives elsewhere

Renaissance Home and Trading have no drawing surface, no 3D and no animation loop. In an iPhone-14-sized browser in this container, both sat at 60 fps with zero animation callbacks and about 8 ms of work per second ([measurements, run1.jsonl](vq/run1.jsonl)). They are perfectly smooth because nothing moves. That stillness is a choice, not a limit. Between December 10 and 13 the owner picked from still design mockups: Home "design 8 'Today's timeline'" and Trading "Two bots, two words" ([STATE.md](../../STATE.md)). On the night of December 13 he asked for "the effects very clean" ([renaissance/base.css](../../tools/web_public/renaissance/base.css)). The December 15 trading skin says "No serif, no glow, no violet, no marble", with gold "as a small accent only" ([nq/summit.css](../../tools/web_public/nq/summit.css)). His references are mostly motion and depth, and these screens have nothing that competes with them.

Most of the 3D that exists is out of his reach. Since December 8, a redirect sends every folder outside a short keep-list back to Home ([gate-nav.js](../../tools/web_public/olympus/gate-nav.js)). The redirected folders hold **41 of the site's 56 files that start a 3D scene** ([our_stack scan](../../tools/web_public)). The December 3 push produced four NQ "deck" generations, each from 10 to 19 agents, with 663 site commits in one day. What survives is a preview page and 32 lab scripts (1.34 MB) that no live page links to ([nq/](../../tools/web_public/nq)). The repo's only real 3D models are 19 small Poly Haven and Kay props, plus five sky-lighting files of just 256×128 pixels. They serve only the Greek-themed worlds, which the redirect hides and the December 15 Greek ban now rules out ([env-kit.js](../../tools/web_public/olympus/env-kit.js); [assets/env/hdri](../../tools/web_public/assets/env/hdri/day.hdr)). The 3D he can still reach is the NQ "cinema" chart, the Jarvis globe and core, and the Data tab's knowledge graph, all of them generated by code. Beyond those, he gets three compressed photos of about 100 KB each, inline icons, the Inter font, and his own 7-second intro film. The film is encoded at 1080×1920, 60 fps and only **about 1.2 Mbit/s** ([renaissance/assets](../../tools/web_public/renaissance/assets/olympus-forge.mp4)). That is a thin bitrate for that size and speed, though nobody has checked it for visible blockiness on his screen.

This is where the comparison with other creators bites. Award-level web 3D looks expensive but is mostly prepared in advance. Light and shadow are pre-rendered in Blender into image textures. Fog comes from a noise picture instead of live maths. Only a couple of cheap values (time, scroll position, progress) change live ([Codrops: Forged.build](https://tympanus.net/codrops/?p=102783); [Codrops: The Sleepers](https://tympanus.net/codrops/2026/07/10/the-sleepers-creating-an-atmospheric-webgl-experience-with-lightweight-techniques/); [Codrops: Brice Deguigne](https://tympanus.net/codrops/?p=126514)). One studio baked every floor shadow into a single 2048×2048 texture so the phone never had to compute shadows live ([Codrops](https://tympanus.net/codrops/?p=63363)). The Hobbit team called the size of the drawing surface "probably the single most effective parameter" on mobile ([web.dev](https://web.dev/case-studies/hobbit)). Olympus does the reverse: particles, cities, light rays and bloom are all computed live in code, then throttled because they cost too much.

Many viral phone-UI clips are probably not live web 3D at all but pre-rendered video or vector animation. No source has measured how many, so treat this as a hypothesis. It does fit the two TikTok references ("Brain view", trading-desk edits) the owner sent on December 14 with the note that "quality has been poor". A Brain View preview built in answer is finished on a branch and waiting for his yes ([STATE.md](../../STATE.md)).

## Brakes tuned on a software renderer hold the 3D at a fraction of the screen

Since December 7, NQ, Jarvis and the other kept 3D pages have run a governor, OlyPerf, that watches the frame rate and chooses a "full", "lite" or "off" look. An iPhone screen draws 3×3 dots for every point. The governor lets 3D use a pixel ratio of at most 2 on full, which is **44% of the dots**, and 1.25 on lite, which is **17%**. The browser then stretches the result, like a 720p video on a 4K TV sitting next to razor-sharp text.

The governor's other rules:

- No more than two 3D scenes can be live on one page.
- A page drops to lite when it runs under 45 frames a second for 3 seconds.
- It returns to full only after 10 seconds at 57 or more.
- After two drops it stays on lite.
- On lite, every frosted-glass rule on the page is switched off.

All of this is in [perf.js](../../tools/web_public/olympus/perf.js). The older 3D render core also drops idle scenes to 30, 15 or 2 frames a second after 4 seconds without a touch ([OLYMPUS_PERF.md](../../docs/OLYMPUS_PERF.md)). The December 7 lag hotfix turned looping sweeps and shimmers into one-time effects ([commit 09eadee0b](../..)).

Every one of those numbers came from a machine that cannot show what an iPhone can do. This container has no graphics chip. Its browser reports its 3D renderer as **SwiftShader, Google's CPU-only stand-in** ([measurements](vq/blank.js); [Chromium docs](https://chromium.googlesource.com/chromium/src/+/798e59c5275d4131797e8ea2e96e6c6000256b58/docs/gpu/swiftshader.md)). A simple full-screen shader falls here from 60 fps at 1× resolution to **23.6 at 2× and 10.4 at 3×**. The Data tab's 3D graph runs at 4.1 fps, and the Olympus HQ city at 2-6 ([measurements, run1-3.jsonl](vq/run2.jsonl)). The repo's own notes say the 3D pages "read far slower here than on a real iPhone GPU" ([PERF_AFTER.md](../../docs/perf/PERF_AFTER.md)) and that the kit "holds software GL to LITE" ([OLYMPUS_PERF.md](../../docs/OLYMPUS_PERF.md)). Tests have to force `?oly-tier=full` to see the full look at all ([commit 5cca6f579](../..)). The preview videos sent to the owner are recorded in the same software browser ([fx_home_shots.py](../../tools/fx_home_shots.py)). Automated browsers even get a different app, because the redirect and the intro film both skip when a robot is driving ([index.html](../../tools/web_public/index.html); [gate-nav.js](../../tools/web_public/olympus/gate-nav.js)). Finally, **no Olympus page reports how it actually runs on the phone**. There is no telemetry, and the governor's own frame reading goes nowhere ([perf.js](../../tools/web_public/olympus/perf.js)).

Putting the governor's rules next to Apple's gives two findings. First, **in Low Power Mode the iPhone caps animation near 30 fps, which the governor reads as "slow" because it is under 45.** Every page that uses the governor then drops to lite and cannot climb back, since getting back needs 57. It loses its glass and most of its 3D sharpness even when the graphics chip is idle. This is an inference from the code and WebKit's documented cap, not something seen on his phone, whose model, iOS version and settings are not recorded.

Second, the belief written into the governor that frosted glass is "the classic iPhone lag" rests on thin evidence:

- The most-quoted claim that WebKit computes blur on the main processor comes from WebKit's Linux build, and the person who reported it said the page ran fine on iOS ([WebKit bug 252948](https://bugs.webkit.org/show_bug.cgi?id=252948)).
- The scroll-jank reports about frosted glass mostly concern Firefox on Android ([Mozilla bug 1732817](https://bugzilla.mozilla.org/show_bug.cgi?id=1732817)).
- Safari 27.3 now accelerates blur animations ([Safari 27.3 notes](https://developer.apple.com/documentation/safari-release-notes/safari-27_3-release-notes)).
- The repo's own "Safari" test engine is, in its own words, "a Linux build of a newer Safari engine with a software GPU" ([OLYMPUS_SAFARI.md](../../docs/OLYMPUS_SAFARI.md)). That is the very kind of build where blur is slow.

A still pane of glass over scrolling content does cost something, so the sound rule is "few, small, still glass panels", not "no glass".

To be fair to the brakes, they answered real complaints and fixed real lag. On December 7 the owner wrote "make sure it doesn't lag because mine is lagging" ([PERF_AFTER.md](../../docs/perf/PERF_AFTER.md)). The hotfix took Market Brain scrolling from 47 to 63 fps ([STATE_HISTORY.md](../../docs/STATE_HISTORY.md)). The cap of 2 on full is standard phone advice ([Utsubo](https://www.utsubo.com/blog/threejs-best-practices-100-tips)). The fault is not that brakes exist. It is that they are blunt, were set on a machine that cannot see a phone, and have never been checked against the phone.

## Hundreds of agent branches stack looks that nobody owns

The site changes faster than any single design can survive. In the last 30 days, **2,527 commits from about 275 helper branches** touched it, including 663 on December 3 and 518 on November 20. The main NQ page alone was edited 196 times under about 107 different topics ([git log](../..)). The look shifted almost weekly, sometimes several times a day:

- a violet "Olympus Night" look, then 3D "worlds";
- four NQ deck generations on December 3;
- on the morning of December 7, a 3D layer on every button, followed that afternoon by the governor;
- on the night of December 8, an "immersive" kit, with the flat Renaissance look arriving the next morning;
- on December 15, a full purge of the Greek look.

All of this is recorded in [STATE_HISTORY.md](../../docs/STATE_HISTORY.md). The same loop ran twice, around November 19-20 and again December 6-13. The owner asks for more effects, agents add them everywhere, the phone lags, brakes go on, and the owner calls the result bland or poor. An early ledger already recorded that the effects slowed pages, for example the Zenith dashboard's largest-content load going from 1.8 to 4.7 seconds ([LEDGER.md](../../research/findings/LEDGER.md)). Each time the fix was a throttle, never a better-made effect.

New looks are layered over old ones instead of replacing them, and the old weight stays:

- The NQ page loads **38 stylesheets dating from November 3 to December 15**. The newest, summit.css, is linked last and carries 133 `!important` overrides ([nq/summit.css](../../tools/web_public/nq/summit.css)).
- The Greek "Four Pillars" stylesheet still loads after the Greek ban ([urls.txt](vq/urls.txt)).
- A December 7 note logged that one rule turns NQ Home's whole 21,000-pixel page into a single permanent graphics layer. It was marked "Seen, not fixed (other helpers)" and is still there ([LEAD_WIRES.md](../../LEAD_WIRES.md); [zoomnav.css](../../tools/web_public/olympus/zoomnav.css)).

Measured here, the costs of that layering are:

| Page | What was measured |
|---|---|
| NQ | 3,008 page elements, 73 scripts, 16 CSS animations that never stop even when idle on lite, about 60 full layout recalculations a second while nothing happens. Forced to full, 738 ms of every second busy on the main work line. |
| Jarvis | 94 scripts, 27 never-ending animations, about 2.6 animation callbacks per frame, 810 ms of every second busy, one frame of 950 ms |
| Home | Prefetches 49 files (918 KB) and fetches the same base stylesheet five times |

Sources: [run2.jsonl](vq/run2.jsonl); [run1.jsonl](vq/run1.jsonl). The millisecond figures come from this container's processor, not an iPhone's, but counts of loops, files and elements carry over to the phone in direction. Every tab is a separate page that re-requests 50 to 70 files. My guess is that this is what the owner felt as "lag when I switch screens". It has not been confirmed.

Anthropic explains why unguided agents drift toward mediocre visuals. It calls the effect **"distributional convergence"**: safe design choices dominate the material models learn from, so the output defaults to Inter fonts, purple gradients and minimal animation ([Claude blog](https://claude.com/blog/improving-frontend-design-through-skills)). Olympus has worn two of those defaults: its earlier violet look, and Inter on every Renaissance page. Anthropic's own coding guide warns that Claude "tends to read a request conservatively" and that without a check, "'looks done' is all it has to go on". Its recommended check is "a browser screenshot next to the mockup" ([Claude Code best practices](https://code.claude.com/docs/en/best-practices)). The current Anthropic design skill says "Spend your boldness in one place" and "A single orchestrated moment … lands better than scattered effects" ([frontend-design SKILL.md](https://raw.githubusercontent.com/anthropics/skills/main/skills/frontend-design/SKILL.md)).

Olympus does the opposite. Ten to twenty helpers edit the same shells in a day, each adds its own effect kit (dashfx, jfx, fx10, motion3d, btn3d and more), and nobody owns the whole look or the whole frame budget. The effect kits are hand-written in old-style JavaScript, and the site has no animation library even though GSAP, the industry standard, has been **free for any website since April 30, 2025** ([GSAP licence](https://gsap.com/community/standard-license/); [Webflow](https://webflow.com/blog/gsap-becomes-free)). The tests mostly prove that pages are not blank. They hold 309 screenshot calls against 6,191 DOM checks, and no visual comparison to the chosen design exists for Olympus pages outside AETHER ([tests/](../../tests)).

### Scorecard: what is Apple's and what is ours

| Cause | Whose | What it does to the look | Free fix |
|---|---|---|---|
| Pages held to 60 fps by default, even on 120 Hz iPhones | Apple | Caps smoothness at the level most apps show | Owner's Safari flag (1 min), or an undocumented worker trick |
| Low Power Mode holds animation to ~30 fps | Apple, set by the phone | Halves smoothness and, through our governor, flattens pages | Plug in or turn it off; teach the governor (step 2) |
| Graphics-memory ceiling; 3D dropped when backgrounded | Apple | Limits how many 3D scenes a page can hold | One scene per page, rebuilt on return |
| Home and Trading have no motion | Ours (design picks and "clean" rules) | Nothing to wow | Step 4 |
| 3D is code-generated; the only real models sit in hidden Greek worlds | Ours | 3D looks homemade where it exists | Step 5 |
| Governor caps tuned on a software renderer, never checked on the phone | Ours | Soft, glass-less, demoted 3D | Steps 1-2 |
| Seven look generations stacked; never-ending animations; 21,000-px layer | Ours | Lag, heat, battery drain, mixed style | Step 3 |
| 10-20 helpers a day, no art director, no real-phone check | Ours (process) | Generic look; add-then-strip cycle | Step 6 |

## Fix plan: measure first, then retune, clean, and give each screen one designed moment

The order matters. Every brake so far was set by guesswork, so the first step is to see the real phone. Retuning and cleaning come next because they are pure gains. Cheap, safe motion comes before expensive 3D. The art-direction step runs alongside the others so the new work does not get buried under the next wave. Effort figures are my estimates. Everything listed costs $0.

| # | What to change | Whose cause | Effort (estimate) | What he will see |
|---|---|---|---|---|
| 1 | **Phone meter.** A small on-screen box on every Olympus page (opened with `?meter=1` or a long-press). It shows the real frame rate (typical and worst), the governor's tier and reason, the pixel ratio and the graphics chip name, and it labels a steady 30 as "Low Power Mode". | Ours (process) | 1 helper, ½ day. Owner: 5 min of screenshots on Home, Trading, NQ, Jarvis and Data | A box of numbers: the first true picture of his phone. Every later change is judged against it. |
| 2 | **Retune the governor for iPhone.** Treat a steady 30 or 60 as "capped, not slow" and judge by long freezes instead. Raise lite's pixel ratio from 1.25 to 1.5. Keep still glass panels on lite and strip only animated blur. Set thresholds only from step 1's numbers. | Ours (code) | 1 helper, ~1 day with tests | Sharper 3D, frosted cards that stay frosted, and NQ and Jarvis no longer falling to the flat look in Low Power Mode |
| 3 | **Clean the heavy kept pages.** Cut NQ's 38 stylesheets down to the Summit set. Remove the 21,000-px graphics layer and the Greek hero stylesheet. Stop never-ending animations nobody sees, fold Jarvis's loops into the shared one, and stop Home's duplicate prefetches. | Ours (layering) | 1-2 helper-days, screenshot-checked against today | NQ and Jarvis open faster and scroll without hitches, tab switches feel snappier, and the battery lasts longer |
| 4 | **One "hero moment" per main screen**, built only from motion the iPhone runs on its graphics side: move, fade, and blur on Safari 27.3+. For example, Home's timeline cascades in and the mountain drifts as he scrolls, and Trading's two words settle in while the live number pulses. No glow, inside the current themes. | Ours (design choice), needs his yes | ~1 helper-day per screen | Screens that move smoothly at the full 60 without lag and still look clean |
| 5 | **One designed 3D or motion hero** where he wants "wow" (Jarvis or Data). First, judge the waiting Brain View on his phone with the meter. For new art, model and bake in Blender using free Poly Haven assets, export compressed glTF, and draw it with the three.js already in the repo: one scene, 100 draw calls or fewer, pixel ratio 2 or less, one half-size bloom pass. A short high-bitrate video loop is the alternative. Re-export the intro from its original at a higher bitrate if the original exists. | Ours (missing art) | 2-4 helper-days. Owner sends references and picks | Something that looks like his TikTok references instead of "homemade" |
| 6 | **One art director for all helpers.** A written spec that every visual helper reads: color tokens, reference images, and motion rules (shared durations and easings, one hero per screen, at most one 3D scene). Add a guard test like the no-Greek one, and give one helper ownership of each screen's look and frame budget. Record previews frame by frame (the Brain View `?rec=1` method) instead of in the software browser. His meter screenshot is the final pass. | Ours (process) | ½ day to write, then ongoing | Fewer flip-flops: once a look is chosen, it stays |
| 7 | **Optional 120 Hz.** He turns off "Prefer Page Rendering Updates near 60fps" in Safari's Feature Flags. The engineering route (3D drawn from a background worker) comes only after steps 1-6, and only as an experiment. | Apple's default | Owner 1 minute. Worker route 1-2 helper-days | Motion feels glassier on a Pro iPhone, at some battery cost. Nothing changes on a non-Pro model. |

Three paid traps are not needed. Spline's free plan stamps its logo on web exports and keeps code export for paid plans from about $25 a month ([Spline pricing](https://spline.design/pricing)). Rive's free plan adds a Rive splash screen to its exported files, and removing it starts at $9 per seat a month ([Rive pricing](https://rive.app/pricing)). The paid Three.js Journey course is optional.

The free path is enough on its own:

- three.js, which is already in the repo.
- GSAP, whose licence permits any website and bans only no-code animation builders that compete with Webflow's ([GSAP licence](https://gsap.com/community/standard-license/)).
- Blender.
- Poly Haven art, released under CC0 "for absolutely any purpose" ([Poly Haven licence](https://www.polyhaven.com/license)).
- Codrops demos, which are MIT-licensed unless a demo says otherwise ([Codrops](https://tympanus.net/codrops/credits/)).

Safari's Web Inspector shows true per-frame timing ([WebKit](https://webkit.org/web-inspector/timelines-tab/)), but it needs a Mac. The owner's trading PC runs Windows (NinjaTrader), so the on-page meter in step 1 is the free route.

The owner's own part is short and needs no code:

- Check that Low Power Mode is off while he judges the screens, and that Reduce Motion and Limit Frame Rate (under Settings → Accessibility → Motion) are off. Reduce Motion alone switches every Olympus effect off.
- Send the step 1 screenshots.
- Give a yes or no on "one moving hero per screen" versus "fully calm".
- Send his TikTok references and the original intro file, if he has it.

## Conclusion

Olympus has a measurement problem before it has a graphics problem. The effects and the brakes were both built blind, on a computer that draws 3D in software at a tenth of a phone's speed. So each round of work over-built and then over-corrected, and the owner's iPhone was never the referee. The 60-frame cap he may suspect is real, but it is the same cap every creator he admires works under. What separates their work is designed art made before the code, one deliberate moment of motion per screen, and someone checking it on a real phone.

The owner's two wishes, "very clean" and "wow", are not opposites. Motion the iPhone runs on its graphics side, plus baked art, gives both. The habit that undermines both is treating more helpers and more effect layers as more quality. Visual quality scales with one owner per screen and one look checked on the real device, not with the number of agents in a wave. Two things remain unknown until the meter reports: whether his phone actually sits on the lite tier, and whether Low Power Mode is part of what he has been seeing. Expect step 2's settings to change once those numbers arrive.
