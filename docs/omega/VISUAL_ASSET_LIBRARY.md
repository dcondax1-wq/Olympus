# Project Omega: visual asset library

Art for the new home, Titan cockpit and department worlds. **Source:** the owner's uploads of 2026-12-07 night. The lead adds the files at
`tools/web_public/omega/art/` (they are not in this commit). Existing earlier art stays where it is: `tools/web_public/olympus/art/` (home hero, laurels, HQ city, rooms, tiles; ASCENSION art phases 1 and 2),
license notes in [../ASSETS_LICENSES.md](../ASSETS_LICENSES.md).

**Rule: no numbers baked into art.** Art holds no digits, prices, balances or text that can go stale. Every number is drawn live over the art as a label, with an as-of time.
Art audit and loading strategy: objectives `art_audit`, `art_lazy`, `art_variants` in [DEVELOPMENT_BACKLOG.md](DEVELOPMENT_BACKLOG.md).

## Formats and naming

- Portrait backgrounds (`bg-*`): **860 px and 430 px wide**, each as **webp and jpg** (jpg is the fallback for clients without webp). Name: `bg-<world>-860.webp`, `bg-<world>-430.webp`, `.jpg` the same.
- Tiles (`tile-*`): **square, 512 and 256 px**, same naming and both formats.
- Squares (`sq-*`): square, blue/teal by the owner's choice; sizes follow the tile rule (512 / 256) unless the lead says otherwise.
- Load only the first screen eagerly; everything else lazy with async decode; the 430 px file on lite or low-data. Terminal mode loads no art.

## Backgrounds (ten art worlds)

| File stem | World | Hosts | Live data drawn over it |
|---|---|---|---|
| `bg-hq` | HQ | new home hub | department doors, today's one-line state |
| `bg-gateway` | Gateway | entrance / navigation | department links |
| `bg-titan` | Titan | NQ cockpit backdrop | price strip, LIT state, levels (scrim required) |
| `bg-pantheon` | Pantheon | strategy gallery | strategy cards and state chips (STRATEGY_REGISTRY) |
| `bg-athena` | Athena | research | 40 program tiles, verdict chips |
| `bg-atlas` | Atlas | accounts and scaling | account towers |
| `bg-reactor` | Reactor | learning loop and compute | nightly run status, queue, freshness |
| `bg-prometheus` | Prometheus | brain and models | model cards, calibration badge |
| `bg-midas` | Midas | money truth | paid / spent / net / open sim (never mixed) |
| `bg-genesis` | Genesis | inventions and ideas | idea cards from the public backlog data |

## Tiles (home grid)

`tile-settings`, `tile-money`, `tile-plan`, `tile-trading`, `tile-cities`, `tile-kalshi`, `tile-brain`, `tile-jarvis`: square, 512 / 256, webp + jpg.
(Earlier equivalents exist in `tools/web_public/olympus/art/` as `tile_*.webp`.)

## Squares

`sq-poseidon` (order flow panel), `sq-terrain` (terrain / liquidity map panel), `sq-brain-dome` (brain panel), `sq-wall` (the wall of numbers panel). Blue/teal palette by the owner's choice, used as panel backdrops with a contrast scrim.

## Checklist before an asset ships

1. Source recorded (owner upload 2026-12-07 night) and a row added to `docs/ASSETS_LICENSES.md`.
2. No numbers or text in the image (human check); alt text written.
3. All four variants exist (860/430 or 512/256, webp + jpg); each under the byte budget (`tools/phone_budget.py`).
4. Text placed over it meets 4.5:1 with the scrim (objective ds_contrast).
5. Hotspot JSON committed next to the world page (objective art_hotspots).
