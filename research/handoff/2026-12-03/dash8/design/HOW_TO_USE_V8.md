# x-design v8 "OLYMPUS BEYOND" (art director lane `design`, branch `dash8-design`)

Every v6 and v7 rule and class still holds (dash6/design/HOW_TO_USE_V6.md, dash7/design/HOW_TO_USE_V7.md). v8 upgrades the KIT, so lanes using card() / holo() / hero() / big() / tile() get everything below with no code change. Load x-design.css?v=8 + x-design.js?v=8 (plus x-icons.js and the JetBrains Mono + Space Grotesk link).

## What every panel and number gets automatically
- Holographic numerals: numbers get a thin violet/gold chromatic edge plus a glow (tiles, metrics, big). On a CHANGE, `big()`/`hero()` now ROLL the new value in (`NQX.design.roll`): only the real new glyphs, staggered 28 ms, and textContent is exact at once. First paint still decodes (block glyphs, never wrong digits).
- Animated gradient border: every rim carries a violet-gold-mint gradient ring (static; slowly turning on `live` panels) under the comet.
- Specular glass sweep: a diagonal band of light slides across the glass as the card tilts (follows NQX.motion's glare position), and runs once on `refresh()` / `scan()`.
- Grain: fine film grain on the glass (static texture).
- Premium curves: `--x-ease-expo` (reveals, rolls), `--x-ease-io`, `--x-ease-back` (springy presses). Timing durations still come from motion's tokens.

## For lanes
1. Keep using card()/holo()/hero()/tile(); don't restyle borders, shadows or numbers yourself.
2. For your own numbers: `decode(node, text)` on first show, `roll(node, text)` on change.
3. Call `c.refresh(ts)` when data lands (scan line + edge sweep + specular sweep + age chip).
4. Truth rules unchanged: real data with age chips, "—" for missing, DEMO labelled, no emoji.
- Page tilt (frame's NQX.tilt, --nq-tx/--nq-ty on <html>): every panel floats by its depth (z1 2 px, z2 4 px, z3 7 px at full tilt) and the specular band follows the phone. Lanes do nothing. Reduced motion = still.
- v8.2 hierarchy (critic): ONLY z3 (the one hero per screen) wears HUD brackets, the tick ruler and the parked comet. z2 = plain glass with a top highlight (its edge sweeps only on refresh). z1 = no border, a soft fill. The hero number is a crisp mint/red glyph with a thin violet/gold chromatic edge. Icons are duotone (closed shapes 22% violet fill, 1.75 stroke; gold when active).
- One animation per number (motion): use `.x-roll`/`roll()` (the new value appears) OR `NQX.motion.tick` (the value counts), never both on one element. The kit's big()/hero() roll by default and switch to motion's tick only with `big({odometer: true})`.
