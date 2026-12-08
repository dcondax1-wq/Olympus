# Project Omega: design system

The look of the Omega home, the NQ cockpit (Titan), account towers and the painted worlds. This is the Omega layer; the older shared Olympus design system
(tokens `--ag-*`, kit page `olympus/kit.html`, rules in [../DESIGN_SYSTEM.md](../DESIGN_SYSTEM.md), [../OLYMPUS_DESIGN.md](../OLYMPUS_DESIGN.md), [../OLYMPUS_A11Y.md](../OLYMPUS_A11Y.md),
[../OLYMPUS_FX.md](../OLYMPUS_FX.md), [../OLYMPUS_SAFARI.md](../OLYMPUS_SAFARI.md), [../OLYMPUS_PERF.md](../OLYMPUS_PERF.md)) stays in force for every page that is not Omega.
Do not duplicate it here: reuse its kits (`olympus/perf.js` tiers, `motion3d.js`, `num3d.js`, `materials.js`, `asof.js`, `gate-nav.js`) and map tokens.
Backlog: GFX objectives `ds_*` and `hud_*` (see [DEVELOPMENT_BACKLOG.md](DEVELOPMENT_BACKLOG.md)).

## 1. Palette (tokens; never a hex in a page)

| Token | Hex | Use |
|---|---|---|
| `--om-bg` | `#07060B` | page background (near black with a violet cast) |
| `--om-bg2` | `#100C17` | raised background, panels, bottom bar |
| `--om-violet` | `#9D59EE` | primary accent, focus, selection, links |
| `--om-gold` | `#F1C14B` | key numbers, the brushed-gold material, targets |
| `--om-mint` | `#77DB89` | money up, healthy, armed |
| `--om-red` | `#F26A79` | money down, stopped, breach risk |
| `--om-text` | `#F4F1F8` | primary text |
| `--om-text2` | `#A49BAF` | secondary text, labels |

Rules: mint and red mean money direction or health only, never decoration. Gold is for the one number that matters on a screen. Every text pair must reach 4.5:1
(large text 3:1), including text over art (use a scrim). Dark only: Omega pages ignore the light looks of the Olympus theme picker (objective ds_dark_only).
Implementation: tokens go in `tools/web_public/omega/omega.css` `:root` (objective ds_tokens), mapped to `--ag-*` names where a page shares Olympus sheets.

## 2. Materials

| Material | Look | Cheap implementation | Use |
|---|---|---|---|
| Black marble | near-black stone with faint violet veins | gradient + one small tiled noise image | page and card backgrounds |
| Brushed gold | anisotropic gold sheen | conic/linear gradient on `--om-gold`, thin 1 px highlight | numbers, borders of the primary card, towers' target caps |
| Smoked glass | translucent dark pane | `rgba(16,12,23,.72)` + backdrop blur on the full tier only, solid fallback | panels over art |
| Crystal | faceted light edge | 1 px border-image or SVG filter, violet to white highlight | panel edges, active states |

Each material has a fallback that costs nothing (solid color) for the lite and off tiers of `olympus/perf.js`. Never more than two live 3D canvases on a page.

## 3. Modes

- **Immersive**: painted worlds behind live numbers, materials, motion on the full tier.
- **Terminal**: no art, no animation, dense tables and numbers only (`hud_table`). Same data, same URLs. Terminal loads no images.
- The mode is a per-viewer convenience stored in `localStorage` inside try/catch; the page must render correctly without it.

## 4. Layout and type

- **Mobile first at 393 x 852** (also check 360 x 740). 16 px side gutter, safe-area insets, primary actions in the thumb zone, no horizontal scroll.
- **Tabular numerals everywhere numbers appear** (`font-variant-numeric: tabular-nums lining-nums`) so live digits never jitter.
- Type scale: numbers are the hero (large, gold or text); labels `--om-text2`; one number per card as the lead.
- Dollars first, R second. Every number shows its as-of time and a badge saying live / replay / estimate / paper.

## 5. Components (to be built; each needs loading, empty and error states)

Number tile, gauge and room bar, sparkline, status chip (armed / in trade / stale / stopped), alert ribbon, panel frame, bottom bar (Home, Titan, Accounts, Research, More),
toast, dense table, tower, decide card. See objectives `hud_*`, `tower_*`, `ui_decide`.

## 6. Accessibility and motion

Reduced motion removes all animation; every tower and gauge has a text equivalent; focus rings in violet; touch targets at least 44 px.
Motion is for meaning (a number counting up, a tower rising to its level), never ambience on the lite tier.

## 7. Privacy

No account ids or numbers on screen or in public JSON; names only. A privacy mode that blurs money amounts for screenshots is planned (objective ui_privacy_mode).
