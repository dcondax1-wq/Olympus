# Asset licences

Every downloaded asset in OLYMPUS is CC0 (public domain) and listed here (docs/NIGHT_BRIEF.md Round 5).

<!-- AUDIO:BEGIN (tools/audio_build.py writes this block) -->
## Audio (sound engine, olympus/sfx.js)

Licence checked on each source page (opengameart.org shows "License(s): CC0"; VCSL's README says CC0 1.0). Processed (trimmed, cleaned, normalised, looped, re-encoded) by tools/audio_build.py.

| asset | author | source | licence | files (tools/web_public/assets/audio/, .ogg + .m4a) |
|---|---|---|---|---|
| fantozzis footsteps grasssand stone | Fantozzi (submitted by qubodup) | https://opengameart.org/content/fantozzis-footsteps-grasssand-stone | CC0 | steps |
| different steps on wood stone leaves gravel and mud | TinyWorlds | https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud | CC0 | steps |
| 51 ui sound effects buttons switches and clicks | Kenney | https://opengameart.org/content/51-ui-sound-effects-buttons-switches-and-clicks | CC0 | ui |
| 10 book page flips | StarNinjas | https://opengameart.org/content/10-book-page-flips | CC0 | scribe, ui |
| opening and closing a map sounds | Spring Spring | https://opengameart.org/content/opening-and-closing-a-map-sounds | CC0 | scribe, ui |
| rpg sound pack | artisticdude | https://opengameart.org/content/rpg-sound-pack | CC0 | coins, gear, ui |
| fantasy accessory sfx library | Vehicle (Jan Schupke) | https://opengameart.org/content/fantasy-accessory-sfx-library | CC0 | coins, gear, ui |
| 100 cc0 metal and wood sfx | rubberduck | https://opengameart.org/content/100-cc0-metal-and-wood-sfx | CC0 | forge, gear, house |
| blacksmiths hammer | VishwaJai | https://opengameart.org/content/blacksmiths-hammer | CC0 | forge |
| sack of gold | Amarikah | https://opengameart.org/content/sack-of-gold | CC0 | coins |
| crowd shoutingspeaking ambience | StarNinjas | https://opengameart.org/content/crowd-shoutingspeaking-ambience | CC0 | arena, loop-crowd |
| applause in a large hall or church | eXpl0it3r | https://opengameart.org/content/applause-in-a-large-hall-or-church | CC0 | arena, loop-applause |
| fireplace sound loop | PagDev | https://opengameart.org/content/fireplace-sound-loop | CC0 | loop-fire |
| catching fire | themightyglider | https://opengameart.org/content/catching-fire | CC0 | house |
| windy ambient noise | Some Weirdo | https://opengameart.org/content/windy-ambient-noise | CC0 | loop-wind |
| park ambiences | Thimras | https://opengameart.org/content/park-ambiences | CC0 | loop-brook, loop-gusts |
| sea and river wave sounds | RandomMind | https://opengameart.org/content/sea-and-river-wave-sounds | CC0 | loop-sea |
| beach ocean waves | jasinski (submitted by qubodup) | https://opengameart.org/content/beach-ocean-waves | CC0 | nature |
| solo seagull sound effects | Rango Mango | https://opengameart.org/content/solo-seagull-sound-effects | CC0 | nature |
| bird chirping sounds | syncopika | https://opengameart.org/content/bird-chirping-sounds | CC0 | nature |
| amb morning sounds perfect loop | Kresiek The Furry | https://opengameart.org/content/amb-morning-sounds-perfect-loop | CC0 | loop-birds |
| crickets ambient noise loopable | Wolfgang_ | https://opengameart.org/content/crickets-ambient-noise-loopable | CC0 | loop-crickets |
| door open door close set | qubodup | https://opengameart.org/content/door-open-door-close-set | CC0 | house |
| pencil sounds | AntumDeluge | https://opengameart.org/content/pencil-sounds | CC0 | scribe |
| 20 rustles dry leaves | qubodup | https://opengameart.org/content/20-rustles-dry-leaves | CC0 | gear |
| VCSL: folk harp, anvil, hand chimes, bells, claps, frame drum, woodblock | Versilian Studios (VCSL, Versilian Community Sample Library) | https://github.com/sgossner/VCSL (README: CC0 1.0) | CC0 | arena, bells, forge, gear, harp, harp-lo, ui |
<!-- AUDIO:END -->
## 3D models and images (`tools/web_public/assets/`)

Only free assets: CC0 (public domain) art, or code under MIT. Every file under `tools/web_public/assets/` has a row here; `tests/test_people.py` checks
that every file in `assets/people/` is listed. Raw source packs are never committed, only the optimised files we use.

| Asset | Author | Source URL | Licence | Files |
|---|---|---|---|---|
| KayKit Character Pack: Adventurers 1.0 (Knight, Barbarian, Mage, Rogue, Rogue_Hooded bodies, heads, capes, helmet, round shield, mug, spellbook; 22 of its 76 animations) | Kay Lousberg (www.kaylousberg.com) | https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0 (via https://cdn.jsdelivr.net/gh/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0@main/) | CC0 1.0 (http://creativecommons.org/publicdomain/zero/1.0/), pack file `LICENSE.txt` | `tools/web_public/assets/people/cast.glb` |

## Notes
- `cast.glb` is our rebuild of the pack (`tools/people_cast_build.mjs`): the five characters' parts on one shared skeleton, the colour atlas baked into vertex
  colours with a per-vertex slot so every Olympus person gets their own Greek colours (bronze, olive, terracotta, marble, gold, ink), the IK helper bones
  dropped, meshopt + quantised (EXT_meshopt_compression, KHR_mesh_quantization). Our own faces (mouth, blink, brows), Greek accessories (laurel, hammer,
  scroll, coin pouch, lantern, owl) and the extra animations (wave, talk, nod, shrug, think, slump and the work loops) are made in code (`olympus/people-rig.js`).
- The pack's licence text (KayKit Adventurers 1.0, `LICENSE.txt`): "License: (Creative Commons Zero, CC0) http://creativecommons.org/publicdomain/zero/1.0/
  This content is free to use in personal, educational and commercial projects. Support me by using a brand resource provided in this pack or by crediting
  Kay Lousberg, www.kaylousberg.com (this is not mandatory)". We credit Kay Lousberg in the People lab and here.
- Code: three.js r160 add-ons vendored in `olympus/three-addons/` (GLTFLoader.js, SkeletonUtils.js, BufferGeometryUtils.js: MIT, three.js authors;
  meshopt_decoder.module.js: MIT, Arseny Kapoulkine). See `olympus/three-addons/LICENSE`.

## UI icons (AGORA v2 design system, olympus/agora-ui.js)

| asset | author | source | licence | files |
|---|---|---|---|---|
| AGORA line icons (68: back, chevron, temple, column, laurel, amphora, owl, lyre, wave, chart, wallet, ...) | OLYMPUS (drawn for this project, 2026-11-11) | original work, `window.AGORA.ICONS` | our own work, dedicated CC0 | `tools/web_public/olympus/agora-ui.js` (path data inline, no files) |
## Art assets and their licences

Every file under `tools/web_public/assets/` is public domain (CC0 1.0, https://creativecommons.org/publicdomain/zero/1.0/).
No credit is required; we credit the authors here anyway. Only the optimised files we use are committed (never the raw packs).
Loader: `tools/web_public/olympus/env-kit.js` (every file is optional: a scene builds with plain colours when one fails).
How they were made: textures resized to 512 px webp (albedo normalised to a mean of 0.5 with AO in alpha; normal xy + roughness;
a 256 px LITE albedo), HDRIs box-filtered to 256 x 128 RGBE, models packed with gltf-transform (weld, simplify, 256-512 px webp
textures, quantize, meshopt). The three.js loaders vendored for them (`olympus/three-addons/GLTFLoader.js`, `RGBELoader.js`,
`BufferGeometryUtils.js`, `meshopt_decoder.module.js`) are three.js r160 (MIT, see `three-addons/LICENSE`).

## Tests

`tests/test_olympus_fx.py` (section "env-kit") checks that every file under `assets/` has a row below, that each row says CC0,
and that the whole folder stays inside the size budget (<= 25 MB for the site, <= 6 MB for any one scene's first load).

## Surfaces (Poly Haven textures, CC0) -> `assets/tex/<name>_c.webp`, `<name>_n.webp`, `<name>_l.webp`

| Asset | Author | Source | Licence | Files |
|---|---|---|---|---|
| marble (Marble 01) | Rob Tuytel | https://polyhaven.com/a/marble_01 | CC0 | assets/tex/marble_c.webp, marble_n.webp, marble_l.webp |
| mosaic (Marble Mosaic Tiles) | Amal Kumar | https://polyhaven.com/a/marble_mosaic_tiles | CC0 | assets/tex/mosaic_c.webp, mosaic_n.webp, mosaic_l.webp |
| plaster (Painted Plaster Wall) | Amal Kumar | https://polyhaven.com/a/painted_plaster_wall | CC0 | assets/tex/plaster_c.webp, plaster_n.webp, plaster_l.webp |
| roof (Clay Roof Tiles 02) | Amal Kumar | https://polyhaven.com/a/clay_roof_tiles_02 | CC0 | assets/tex/roof_c.webp, roof_n.webp, roof_l.webp |
| terracotta (Terracotta Floor Tiles) | Dimitrios Savva | https://polyhaven.com/a/terracotta_floor_tiles | CC0 | assets/tex/terracotta_c.webp, terracotta_n.webp, terracotta_l.webp |
| cobble (Cobblestone Floor 01) | Rob Tuytel | https://polyhaven.com/a/cobblestone_floor_01 | CC0 | assets/tex/cobble_c.webp, cobble_n.webp, cobble_l.webp |
| paving (Seaworn Stone Tiles) | Dimitrios Savva | https://polyhaven.com/a/seaworn_stone_tiles | CC0 | assets/tex/paving_c.webp, paving_n.webp, paving_l.webp |
| ashlar (White Sandstone Blocks 02) | Rob Tuytel | https://polyhaven.com/a/white_sandstone_blocks_02 | CC0 | assets/tex/ashlar_c.webp, ashlar_n.webp, ashlar_l.webp |
| sand (Sand 01) | Rob Tuytel | https://polyhaven.com/a/sand_01 | CC0 | assets/tex/sand_c.webp, sand_n.webp, sand_l.webp |
| ground (Rock Ground) | Rob Tuytel | https://polyhaven.com/a/rock_ground | CC0 | assets/tex/ground_c.webp, ground_n.webp, ground_l.webp |
| wood (Oak Wood Planks) | Dimitrios Savva | https://polyhaven.com/a/oak_wood_planks | CC0 | assets/tex/wood_c.webp, wood_n.webp, wood_l.webp |
| cloth (Rough Linen) | colormass, Rico Cilliers | https://polyhaven.com/a/rough_linen | CC0 | assets/tex/cloth_c.webp, cloth_n.webp, cloth_l.webp |
| grass (Sparse Grass) | Amal Kumar | https://polyhaven.com/a/sparse_grass | CC0 | assets/tex/grass_c.webp, grass_n.webp, grass_l.webp |
| texture table (made here from the scans above) | OLYMPUS | tools/web_public/assets/tex/tex.json | CC0 | assets/tex/tex.json |

## Light (Poly Haven HDRIs, CC0) -> `assets/env/hdri/<time>.hdr`

| Asset | Author | Source | Licence | Files |
|---|---|---|---|---|
| golden (Qwantani Late Afternoon, pure sky) | Greg Zaal, Jarod Guest | https://polyhaven.com/a/qwantani_late_afternoon_puresky | CC0 | assets/env/hdri/golden.hdr |
| day (Kloofendal 48d Partly Cloudy, pure sky) | Greg Zaal, Jarod Guest | https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky | CC0 | assets/env/hdri/day.hdr |
| overcast (Kloofendal Overcast, pure sky) | Greg Zaal | https://polyhaven.com/a/kloofendal_overcast_puresky | CC0 | assets/env/hdri/overcast.hdr |
| dusk (Qwantani Dusk 2, pure sky) | Greg Zaal, Jarod Guest | https://polyhaven.com/a/qwantani_dusk_2_puresky | CC0 | assets/env/hdri/dusk.hdr |
| night (Qwantani Night, pure sky) | Greg Zaal, Jarod Guest | https://polyhaven.com/a/qwantani_night_puresky | CC0 | assets/env/hdri/night.hdr |

## Props (KayKit by Kay Lousberg, www.kaylousberg.com, CC0) -> `assets/env/kay_*.glb`

| Asset | Author | Source | Licence | Files |
|---|---|---|---|---|
| KayKit Dungeon Remastered 1.0 (barrels, boxes, crates, candles, chair, chests, coin stacks, kegs, shelves, stool, tables, torches, trunks, bottles, plates, sword and shield, banners, rubble) | Kay Lousberg | https://github.com/KayKit-Game-Assets/KayKit-Dungeon-Remastered-1.0 (Assets/LICENSE.txt: CC0) | CC0 | assets/env/kay_dungeon.glb |
| KayKit Medieval Hexagon Pack 1.0 (tent, barrel, crates, sack, wheelbarrow, bucket, pallet, lumber, stone, flags, weapon rack, ladder, trees, rocks) | Kay Lousberg | https://github.com/KayKit-Game-Assets/KayKit-Medieval-Hexagon-Pack-1.0 (LICENSE.txt: CC0) | CC0 | assets/env/kay_camp.glb |

## Hero models (Poly Haven, CC0) -> `assets/env/ph_*.glb`

| Asset | Author | Source | Licence | Files |
|---|---|---|---|---|
| Marble Bust 01 | Rico Cilliers | https://polyhaven.com/a/marble_bust_01 | CC0 | assets/env/ph_marble_bust_01.glb |
| Ceramic Vase 02 (amphora, tinted terracotta) | James Ray Cock | https://polyhaven.com/a/ceramic_vase_02 | CC0 | assets/env/ph_ceramic_vase_02.glb |
| Ceramic Vase 04 (jug) | James Ray Cock | https://polyhaven.com/a/ceramic_vase_04 | CC0 | assets/env/ph_ceramic_vase_04.glb |
| Brass Goblets | Tina | https://polyhaven.com/a/brass_goblets | CC0 | assets/env/ph_brass_goblets.glb |
| Pomegranate 01 | Oliver Harries | https://polyhaven.com/a/food_pomegranate_01 | CC0 | assets/env/ph_food_pomegranate_01.glb |
| Brass Vase 02 (ewer) | Rico Cilliers | https://polyhaven.com/a/brass_vase_02 | CC0 | assets/env/ph_brass_vase_02.glb |
| Clay Planter Pot | Amal Kumar | https://polyhaven.com/a/planter_pot_clay | CC0 | assets/env/ph_planter_pot_clay.glb |
| Stone Fire Pit | Sebastian Platen | https://polyhaven.com/a/stone_fire_pit | CC0 | assets/env/ph_stone_fire_pit.glb |
| Carved Wooden Plate | Jan Martens | https://polyhaven.com/a/carved_wooden_plate | CC0 | assets/env/ph_carved_wooden_plate.glb |
| Worn Wooden Bookshelf | Ulan Cabanilla | https://polyhaven.com/a/wooden_bookshelf_worn | CC0 | assets/env/ph_wooden_bookshelf_worn.glb |
| Horse Statue 01 | Rico Cilliers | https://polyhaven.com/a/horse_statue_01 | CC0 | assets/env/ph_horse_statue_01.glb |
| Lion Head | Tina | https://polyhaven.com/a/lion_head | CC0 | assets/env/ph_lion_head.glb |
| Brain shape (The giant) | BodyParts3D, (c) The Database Center for Life Science | https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html | CC BY 4.0 (changed; credit on the page) | renaissance/hubs/giant/figure.js |
| Body (The giant) | MakeHuman base mesh | https://github.com/makehumancommunity/makehuman | CC0 | renaissance/hubs/giant/figure.js |

## The second brain's anatomy (2026-12-30)
- `tools/web_public/renaissance/brain/anatomy.bin` and `anatomy-fine.bin` (the same surface with finer folds, loaded only close up): the surface of the "Colin 27 Average Brain" (MNI, 1 mm scan and brain mask, from the public TemplateFlow archive, tpl-MNIColin27), smoothed, simplified and packed by
  `tools/films/brain_model/`. The vertebra in the same file is our own sculpture.
- Notice (must appear in all copies; also in `anatomy.js`): Copyright (C) 1993-2009 Louis Collins, McConnell Brain Imaging Centre, Montreal Neurological Institute, McGill University. Permission to use, copy, modify, and
  distribute this software and its documentation for any purpose and without fee is hereby granted, provided that the above copyright notice appear in all copies. The authors and McGill University make no representations about
  the suitability of this software for any purpose. It is provided "as is" without express or implied warranty.
- Reference: Holmes CJ, Hoge R, Collins L, Woods R, Toga AW, Evans AC (1998), J Comput Assist Tomogr, doi 10.1097/00004728-199803000-00032.

## JARVIS wave one (2026-12-31)

| Asset | Author | Source | Licence | Files |
|---|---|---|---|---|
| 60-second website pictures: BarberShopChair_01, Camera_01, croissant, cakes, rubber_duck_toy, ornate_mirror_01, modern_arm_chair_01, lightbulb_01, crossfit_gym | Poly Haven | https://polyhaven.com | CC0 | jarvis/site60/img/ |
| 60-second website car (red, blue, green; treated as the Car Concept model, which our own car demo uses) | Eric Chadwick, Darmstadt Graphics Group GmbH | https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept | CC BY 4.0 (changed; credit in the foot of every made site that shows it) | jarvis/site60/img/d-*.webp |
| 60-second website tulips | own Blender render | this repo | own | jarvis/site60/img/tulips-*.webp |
| 60-second website and studio fonts (32) | see the file | Google Fonts | OFL 1.1 | jarvis/site60/f/OFL.txt |
| icons inside made websites (71 drawings, from lucide-static 1.98.0) | Lucide contributors | https://www.npmjs.com/package/lucide-static | ISC | jarvis/studio/site/icons.js |
| the reader of plain sentences: word vectors derived from sentence-transformers/all-MiniLM-L6-v2, practice sentences written for this project | sentence-transformers | https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 | Apache-2.0 | jarvis/meaning-wish.json |
| the reader of words in pictures: tesseract.js-core 7.0.0 (core.js, core.wasm), English data `@tesseract.js-data/eng` 1.0.0, 4.0.0_best_int (eng.gz) | Tesseract / naptha | https://www.npmjs.com/package/tesseract.js-core , https://www.npmjs.com/package/@tesseract.js-data/eng | Apache-2.0 (data package: MIT) | jarvis/ocr/ (LICENSE.txt) |

## The brain on this device (2027-01-01)

| Asset | Author | Source | Licence | Files |
|---|---|---|---|---|
| WebLLM 0.2.89 (`@mlc-ai/web-llm`, with web-runtime 0.28.0-dev2, web-tokenizers 0.1.6; loglevel MIT), packed into one file with esbuild, nothing changed | MLC AI | https://www.npmjs.com/package/@mlc-ai/web-llm | Apache-2.0 | jarvis/local/lib/webllm.js, LICENSE.txt |
| Qwen3 0.6B, 1.7B, 4B (4-bit, made ready for WebGPU by mlc-ai), fetched by his own browser after his tap, never kept in this repo | Qwen team, Alibaba Cloud | https://huggingface.co/Qwen/Qwen3-1.7B , https://huggingface.co/mlc-ai/Qwen3-1.7B-q4f16_1-MLC | Apache-2.0 | none here |

## The picture shelf (2027-01-02)

Pictures a made website may use (`jarvis/studio/shelf.js`). Only CC0, public domain or our own renders. Each Picography picture was taken only after its own page showed the CC0 terms (https://picography.co/terms/); all were resized, some cropped.

| Asset | Author | Source | Licence | Files |
|---|---|---|---|---|
| Pool water from above, three pictures | OLYMPUS (computed for this project, 2027-01-02: light refracted through a wavy surface) | original work | own | jarvis/studio/img/pool-1.webp, pool-2.webp, pool-3.webp |
| Top Baked Muffins | Nordwood Themes | https://picography.co/top-baked-muffins/ | CC0 | jarvis/studio/img/bakery-1.webp |
| Farm Fresh Eggs | Tim Sullivan | https://picography.co/farm-fresh-eggs/ | CC0 | jarvis/studio/img/bakery-2.webp |
| Large Vanilla Cake | Cupcake | https://picography.co/large-vanilla-cake/ | CC0 | jarvis/studio/img/bakery-3.webp |
| Scone & Cream Delight | Picography | https://picography.co/scone-delight/ | CC0 | jarvis/studio/img/bakery-6.webp |
| Barista Latte Art | Burst | https://picography.co/barista-latte-art/ | CC0 | jarvis/studio/img/cafe-1.webp |
| Cafe Counter Cup | Burst | https://picography.co/cafe-counter-cup/ | CC0 | jarvis/studio/img/cafe-2.webp |
| Coffee Cappuccino Blue Cup | Rawpixel | https://picography.co/coffee-cappuccino-blue-cup/ | CC0 | jarvis/studio/img/cafe-3.webp |
| Coffee Cup Table | Brodie Vissers | https://picography.co/coffee-cup-table/ | CC0 | jarvis/studio/img/cafe-4.webp |
| Barista Latte Art | Kristin Hardwick | https://picography.co/barista-latte-art-flat/ | CC0 | jarvis/studio/img/cafe-6.webp |
| People Mountain Silhouette | Tim Sullivan | https://picography.co/people-mountain-silhouette/ | CC0 | jarvis/studio/img/church-1.webp |
| Hands Holding Vegetables | Nordwood Themes | https://picography.co/hands-holding-vegetables/ | CC0 | jarvis/studio/img/church-2.webp |
| Holding Hands | Freestocks.org | https://picography.co/holding-hands/ | CC0 | jarvis/studio/img/church-3.webp |
| Woman Knitting | Cupcake | https://picography.co/woman-knitting/ | CC0 | jarvis/studio/img/church-4.webp |
| City Skyline | Joe deSousa | https://picography.co/city-skyline/ | CC0 | jarvis/studio/img/city-1.webp |
| Hong Kong City | Burst | https://picography.co/hong-kong-city/ | CC0 | jarvis/studio/img/city-2.webp |
| Clean White Bedroom | Burst | https://picography.co/clean-white-bedroom/ | CC0 | jarvis/studio/img/cleaner-1.webp |
| Simple Plants Vase | Burst | https://picography.co/simple-plants-vase/ | CC0 | jarvis/studio/img/cleaner-3.webp |
| Construction Blueprint | Burst | https://picography.co/construction-blueprint/ | CC0 | jarvis/studio/img/contractor-1.webp |
| Saw Blade Tool | Birch Landing Home | https://picography.co/saw-blade-tool/ | CC0 | jarvis/studio/img/contractor-2.webp |
| Children Toys Background | Birch Landing Home | https://picography.co/children-toys-background/ | CC0 | jarvis/studio/img/daycare-1.webp |
| Apple Slices Organic | Burst | https://picography.co/apple-slices-organic/ | CC0 | jarvis/studio/img/dentist-2.webp |
| Red & Green Apples | Freestocks.org | https://picography.co/red-green-apples/ | CC0 | jarvis/studio/img/dentist-4.webp |
| Vintage Car Headlight | Travis Soule | https://picography.co/vintage-car-headlight/ | CC0 | jarvis/studio/img/detailer-6.webp |
| Man Dog | Nordwood Themes | https://picography.co/man-dog/ | CC0 | jarvis/studio/img/dogs-1.webp |
| Dog Looking Out Window | Picography | https://picography.co/dog-looking-out-window/ | CC0 | jarvis/studio/img/dogs-2.webp |
| Dog Face Pet | Joe deSousa | https://picography.co/dog-face-pet/ | CC0 | jarvis/studio/img/dogs-3.webp |
| Dog Beagle Pet | Joe deSousa | https://picography.co/dog-beagle-pet/ | CC0 | jarvis/studio/img/dogs-4.webp |
| Walking Dog Beach | Humphrey Muleba | https://picography.co/walking-dog-beach/ | CC0 | jarvis/studio/img/dogs-5.webp |
| Brown Dog Animal | Kristin Hardwick | https://picography.co/brown-dog-animal/ | CC0 | jarvis/studio/img/dogs-7.webp |
| Shiba Inu - Forest Dog Walk | Picography | https://picography.co/shiba-inu-forest-dog-walk/ | CC0 | jarvis/studio/img/dogs-8.webp |
| Idea | Alex Knight | https://picography.co/idea/ | CC0 | jarvis/studio/img/electrician-1.webp |
| Plants Office | Burst | https://picography.co/plants-office/ | CC0 | jarvis/studio/img/electrician-4.webp |
| Crowd at Event | DoNotErase | https://picography.co/crowd-at-event/ | CC0 | jarvis/studio/img/event-1.webp |
| Microphone Drums Stage | Vidsplay | https://picography.co/microphone-drums-stage/ | CC0 | jarvis/studio/img/event-2.webp |
| Black & White Turntable | Alex Knight | https://picography.co/black-white-turntable/ | CC0 | jarvis/studio/img/event-3.webp |
| Fireworks | MMT | https://picography.co/fireworks/ | CC0 | jarvis/studio/img/event-4.webp |
| Sound Equipment | DoNotErase | https://picography.co/sound-equipment/ | CC0 | jarvis/studio/img/event-5.webp |
| Bokeh Colorful Lights | Vidsplay | https://picography.co/bokeh-colorful-lights/ | CC0 | jarvis/studio/img/event-6.webp |
| Tacos Plate Food | Dan Gold | https://picography.co/tacos-plate-food/ | CC0 | jarvis/studio/img/foodtruck-1.webp |
| Preparing Burger | Jakub Kapusnak | https://picography.co/preparing-burger/ | CC0 | jarvis/studio/img/foodtruck-2.webp |
| Chicken Tacos | Jakub Kapusnak | https://picography.co/chicken-tacos/ | CC0 | jarvis/studio/img/foodtruck-3.webp |
| Burger Beef Sauce | Jakub Kapusnak | https://picography.co/burger-beef-sauce/ | CC0 | jarvis/studio/img/foodtruck-4.webp |
| Summer Barbecue | Jakub Kapusnak | https://picography.co/summer-barbecue/ | CC0 | jarvis/studio/img/foodtruck-5.webp |
| Gym Interior (maker's name painted out by us) | Humphrey Muleba | https://picography.co/gym-interior/ | CC0 | jarvis/studio/img/gym-1.webp |
| Fitness Weights Background | Kristin Hardwick | https://picography.co/fitness-weights-background/ | CC0 | jarvis/studio/img/gym-2.webp |
| Climbing Rope Hands | Burst | https://picography.co/climbing-rope-hands/ | CC0 | jarvis/studio/img/gym-4.webp |
| Indoor Rock Climber | Burst | https://picography.co/indoor-rock-climber/ | CC0 | jarvis/studio/img/gym-5.webp |
| Macro Drill Bits | Travis Soule | https://picography.co/macro-drill-bits/ | CC0 | jarvis/studio/img/handyman-2.webp |
| Macro Screws | Travis Soule | https://picography.co/macro-screws/ | CC0 | jarvis/studio/img/handyman-3.webp |
| Ratchet Sockets | One Idea LLC | https://picography.co/ratchet-sockets/ | CC0 | jarvis/studio/img/handyman-4.webp |
| Workshop Wrench Background | Flat Lay Photos | https://picography.co/workshop-wrench-background/ | CC0 | jarvis/studio/img/handyman-6.webp |
| Flowers Table Couch | Tarren Bailey | https://picography.co/flowers-table-couch/ | CC0 | jarvis/studio/img/home-7.webp |
| Room Coffee Table | Brodie Vissers | https://picography.co/room-coffee-table/ | CC0 | jarvis/studio/img/home-8.webp |
| Ice Texture Window | Tim Sullivan | https://picography.co/ice-texture-window/ | CC0 | jarvis/studio/img/hvac-3.webp |
| Gas Stove Burner | Tim Sullivan | https://picography.co/gas-stove-burner/ | CC0 | jarvis/studio/img/hvac-4.webp |
| Campfire Flames | Free Nature Stock | https://picography.co/campfire-flames/ | CC0 | jarvis/studio/img/hvac-6.webp |
| Patio Furniture Deck | Tarren Bailey | https://picography.co/patio-furniture-outdoor/ | CC0 | jarvis/studio/img/landscaper-5.webp |
| Grass Dew Rain | Free Nature Stock | https://picography.co/grass-dew-rain/ | CC0 | jarvis/studio/img/landscaper-7.webp |
| Macro Flower Garden | Bernard Spragg | https://picography.co/macro-flower-garden/ | CC0 | jarvis/studio/img/landscaper-8.webp |
| Chalkboard Chalk Background | Flat Lay Photos | https://picography.co/chalkboard-chalk-background/ | CC0 | jarvis/studio/img/lessons-1.webp |
| Colorful Chalk | Stokpic | https://picography.co/colorful-chalk/ | CC0 | jarvis/studio/img/lessons-2.webp |
| Colored Pencil Background | Tim Sullivan | https://picography.co/colored-pencil-background-art/ | CC0 | jarvis/studio/img/lessons-3.webp |
| Pencils on Paper | Birch Landing Home | https://picography.co/pencils-on-paper/ | CC0 | jarvis/studio/img/lessons-4.webp |
| Stack Books Objects | Dee Worrall | https://picography.co/stack-books-objects/ | CC0 | jarvis/studio/img/lessons-5.webp |
| Playing Electric Bass Guitar | Freestocks.org | https://picography.co/playing-electric-bass-guitar/ | CC0 | jarvis/studio/img/lessons-6.webp |
| Electric Guitar | Freestocks.org | https://picography.co/electric-guitar/ | CC0 | jarvis/studio/img/lessons-7.webp |
| Industrial Machine Gears | Joe deSousa | https://picography.co/industrial-machine-gears/ | CC0 | jarvis/studio/img/mechanic-5.webp |
| Speedometer Car Dashboard | Travis Soule | https://picography.co/speedometer-car-dashboard/ | CC0 | jarvis/studio/img/mechanic-6.webp |
| Highway Road Ahead | Burst | https://picography.co/highway-road-ahead/ | CC0 | jarvis/studio/img/mover-1.webp |
| Car Road Mountains | Bernard Spragg | https://picography.co/car-road-mountains/ | CC0 | jarvis/studio/img/mover-2.webp |
| Moving boxes in a sunny room | own Blender render (tonight) | this repo | own | jarvis/studio/img/mover-3.webp |
| Scenic Mountain Lake | Bernard Spragg | https://picography.co/scenic-mountain-lake/ | CC0 | jarvis/studio/img/nature-1.webp |
| Snowy Mountains Road | Bernard Spragg | https://picography.co/snowy-mountains-road/ | CC0 | jarvis/studio/img/nature-2.webp |
| Winding Forest Road | Burst | https://picography.co/winding-forest-road/ | CC0 | jarvis/studio/img/nature-3.webp |
| Cliff Ocean Waves | Brodie Vissers | https://picography.co/cliff-ocean-waves/ | CC0 | jarvis/studio/img/nature-4.webp |
| Clear Lake & Mountains | Eberhard Grossgasteiger | https://picography.co/clear-lake-mountains/ | CC0 | jarvis/studio/img/nature-6.webp |
| Man Working at a Desk | Burst | https://picography.co/man-working-at-a-desk/ | CC0 | jarvis/studio/img/office-1.webp |
| Business Laptop & Plans | Energepic | https://picography.co/business-laptop-plans/ | CC0 | jarvis/studio/img/office-2.webp |
| Notepad & Pen on Desk | NegativeSpace | https://picography.co/notepad-pen-desk/ | CC0 | jarvis/studio/img/office-3.webp |
| Tall Building Sky | One Idea LLC | https://picography.co/tall-building-sky/ | CC0 | jarvis/studio/img/office-4.webp |
| Computer & Calculator (maker's name painted out by us) | Energepic | https://picography.co/computer-calculator/ | CC0 | jarvis/studio/img/office-5.webp |
| Color Swatches Book | Tim Sullivan | https://picography.co/color-swatches-book/ | CC0 | jarvis/studio/img/painter-2.webp |
| Paintbrush Flat Lay | Birch Landing Home | https://picography.co/paintbrush-flat-lay/ | CC0 | jarvis/studio/img/painter-3.webp |
| Paint Can Color | Sarah Pflug | https://picography.co/paint-can-color/ | CC0 | jarvis/studio/img/painter-4.webp |
| Yellow Door and Wall | Burst | https://picography.co/yellow-door-and-wall/ | CC0 | jarvis/studio/img/painter-5.webp |
| Camera Lens Photography (maker's name painted out by us) | Kristin Hardwick | https://picography.co/camera-lens-photography/ | CC0 | jarvis/studio/img/photographer-1.webp |
| Photography Equipment (maker's name painted out by us) | DoNotErase | https://picography.co/photography-equipment/ | CC0 | jarvis/studio/img/photographer-2.webp |
| Stack of Photos | MMT | https://picography.co/stack-photos-polaroid-wood-desk/ | CC0 | jarvis/studio/img/photographer-3.webp |
| Camera Film | Freestocks.org | https://picography.co/camera-film/ | CC0 | jarvis/studio/img/photographer-4.webp |
| Camera Lens Closeup | Camera Settings | https://picography.co/camera-lens-closeup/ | CC0 | jarvis/studio/img/photographer-5.webp |
| Pizza Margherita | Jakub Kapusnak | https://picography.co/pizza-margherita/ | CC0 | jarvis/studio/img/pizza-1.webp |
| Pizza Wine Dinner | Burst | https://picography.co/pizza-wine-dinner/ | CC0 | jarvis/studio/img/pizza-3.webp |
| Pasta Cooking | Burst | https://picography.co/pasta-cooking/ | CC0 | jarvis/studio/img/pizza-4.webp |
| Valves & Dials (the maker's text on the dial painted out by us) | Little Visuals | https://picography.co/valves-dials/ | CC0 | jarvis/studio/img/plumber-5.webp |
| Vacation Resort Window | Joe deSousa | https://picography.co/vacation-resort-window/ | CC0 | jarvis/studio/img/realestate-1.webp |
| Balcony Building City | Dan Gold | https://picography.co/balcony-building-city/ | CC0 | jarvis/studio/img/realestate-4.webp |
| Pouring Wine Glasses | Burst | https://picography.co/pouring-wine-glasses/ | CC0 | jarvis/studio/img/restaurant-1.webp |
| Steak Potato Restaurant | Picography | https://picography.co/steak-potato-restaurant/ | CC0 | jarvis/studio/img/restaurant-2.webp |
| Table Setting in Restaurant | Picography | https://picography.co/table-setting-in-restaurant/ | CC0 | jarvis/studio/img/restaurant-3.webp |
| Scallops Seafood Cooking | Tim Sullivan | https://picography.co/scallops-seafood-cooking/ | CC0 | jarvis/studio/img/restaurant-4.webp |
| Home-made Sushi | Jakub Kapusnak | https://picography.co/home-made-sushi/ | CC0 | jarvis/studio/img/restaurant-8.webp |
| Row Cocktails Bar | Picography | https://picography.co/row-cocktails-bar/ | CC0 | jarvis/studio/img/restaurant-9.webp |
| Roof Shingle Pattern | Bernard Spragg | https://picography.co/roof-shingle-pattern/ | CC0 | jarvis/studio/img/roofer-4.webp |
| Fashion Cosmetics Background | Sarah Pflug | https://picography.co/fashion-cosmetics-background/ | CC0 | jarvis/studio/img/salon-1.webp |
| Pink Roses Macro | Tim Sullivan | https://picography.co/pink-roses-macro/ | CC0 | jarvis/studio/img/salon-3.webp |
| Makeup Bag Cosmetic | Dee Worrall | https://picography.co/makeup-bag-cosmetic/ | CC0 | jarvis/studio/img/salon-4.webp |
| Top Purse Shoes | Nordwood Themes | https://picography.co/top-purse-shoes/ | CC0 | jarvis/studio/img/shop-1.webp |
| Wood Watch Time | Burst | https://picography.co/wood-watch-time/ | CC0 | jarvis/studio/img/shop-2.webp |
| Skateboarder Shoes Skate | Burst | https://picography.co/skateboarder-shoes-skate/ | CC0 | jarvis/studio/img/shop-3.webp |
| City Fashion Footwear | Kiki Zhang | https://picography.co/city-fashion-footwear/ | CC0 | jarvis/studio/img/shop-4.webp |
| Shoes Tie Camera Money | Markus Spiske | https://picography.co/shoes-tie-camera-money/ | CC0 | jarvis/studio/img/shop-6.webp |
| Candle Flame | Freephotos.cc | https://picography.co/candle-flame/ | CC0 | jarvis/studio/img/spa-1.webp |
| Candle Table Light | Christian Mackie | https://picography.co/candle-table-light/ | CC0 | jarvis/studio/img/spa-2.webp |
| Salt Crystals | Birch Landing Home | https://picography.co/salt-crystals/ | CC0 | jarvis/studio/img/spa-3.webp |
| Bare Feet Water | Brodie Vissers | https://picography.co/bare-feet-water/ | CC0 | jarvis/studio/img/spa-4.webp |
| Milky Way Galaxy | Free Nature Stock | https://picography.co/milky-way-galaxy/ | CC0 | jarvis/studio/img/space-4.webp |
| Moon Surface Craters | Stephen Rahn | https://picography.co/moon-surface-craters-space/ | CC0 | jarvis/studio/img/space-5.webp |
| Rocket Liftoff Sky | Space-X | https://picography.co/rocket-liftoff-sky/ | CC0 | jarvis/studio/img/space-6.webp |
| Color Ink Water | Charlie Belvin | https://picography.co/color-ink-water-abstract/ | CC0 | jarvis/studio/img/tattoo-1.webp |
| Ink Art Water | Charlie Belvin | https://picography.co/ink-art-water/ | CC0 | jarvis/studio/img/tattoo-2.webp |
| Color Ink Water | Charlie Belvin | https://picography.co/color-ink-water/ | CC0 | jarvis/studio/img/tattoo-3.webp |
| Colored Ink Water | Charlie Belvin | https://picography.co/colored-ink-water/ | CC0 | jarvis/studio/img/tattoo-4.webp |
| Laptop Keyboard Glow | One Idea LLC | https://picography.co/laptop-keyboard-glow/ | CC0 | jarvis/studio/img/tech-1.webp |
| Coding on Laptop | NegativeSpace | https://picography.co/laptop-code-notepad-mobile/ | CC0 | jarvis/studio/img/tech-2.webp |
| Code Screen | Markus Spiske | https://picography.co/code-screen/ | CC0 | jarvis/studio/img/tech-3.webp |
| Circuit Board | Travis Soule | https://picography.co/circuit-board/ | CC0 | jarvis/studio/img/tech-4.webp |
| Laptop, Mobile, Coffee & Notebook | Neonbrand | https://picography.co/mobile-device-coffee-notebook/ | CC0 | jarvis/studio/img/tech-5.webp |
| Kitten Bow Close up | Liam McKay | https://picography.co/kitten-bow-close-up/ | CC0 | jarvis/studio/img/vet-1.webp |
| Pet Cat in Garden | Pok Rie | https://picography.co/pet-cat-garden/ | CC0 | jarvis/studio/img/vet-2.webp |
| White & Black Puppy | Freestocks.org | https://picography.co/white-black-puppy/ | CC0 | jarvis/studio/img/vet-3.webp |
| Cat Nose | Gratisography | https://picography.co/cat-nose/ | CC0 | jarvis/studio/img/vet-4.webp |
| Wedding Couple on Grass at Sunset | Freestocks.org | https://picography.co/wedding-couple-on-grass-at-sunset/ | CC0 | jarvis/studio/img/wedding-1.webp |
| Rings Jewelry Wedding | Birch Landing Home | https://picography.co/rings-jewelry-wedding/ | CC0 | jarvis/studio/img/wedding-2.webp |
| Woman Holding Flowers | Nordwood Themes | https://picography.co/woman-holding-flowers/ | CC0 | jarvis/studio/img/wedding-3.webp |
| Rustic Flower Arrangement | Nordwood Themes | https://picography.co/rustic-flower-arrangement/ | CC0 | jarvis/studio/img/wedding-4.webp |
| Hand Holding Flowers | Nordwood Themes | https://picography.co/hand-holding-flowers/ | CC0 | jarvis/studio/img/wedding-5.webp |
| Yoga in Nature | Burst | https://picography.co/yoga-in-nature/ | CC0 | jarvis/studio/img/yoga-1.webp |
| Women doing Yoga by Ocean | Burst | https://picography.co/women-doing-yoga-by-ocean/ | CC0 | jarvis/studio/img/yoga-3.webp |
| Woman Yoga Outdoor | Burst | https://picography.co/woman-yoga-outdoor/ | CC0 | jarvis/studio/img/yoga-4.webp |
| NASA photo S84-27031 | NASA | https://images.nasa.gov/details/S84-27031 | public domain (NASA media guidelines; no NASA logo, no endorsement) | jarvis/studio/img/space-1.webp |
| NASA photo iss054e022823 | NASA | https://images.nasa.gov/details/iss054e022823 | public domain (NASA media guidelines; no NASA logo, no endorsement) | jarvis/studio/img/space-2.webp |
| NASA photo iss045e013851 | NASA | https://images.nasa.gov/details/iss045e013851 | public domain (NASA media guidelines; no NASA logo, no endorsement) | jarvis/studio/img/space-3.webp |
| Garage bay, our render with Poly Haven models and textures (agency/demos/garage/credits.json) | own render / Poly Haven | https://polyhaven.com | CC0 | agency/demos/garage/bay.webp |
| Water beads, made by us (agency/demos/gloss/credits.json) | own render | this repo | own | agency/demos/gloss/beads.webp |
| Barber shop, our Blender render with Poly Haven models (list: agency/demos/chair/credits.json) | own render / Poly Haven | https://polyhaven.com | CC0 | agency/demos/chair/img/dark.webp, jarvis/studio/img/barber-2.webp, agency/demos/chair/img/leather.webp, agency/demos/chair/img/steamer.webp, jarvis/studio/img/barber-5.webp |
| House and heating pictures, our Blender render (agency/demos_home/climate.py) with Poly Haven models (agency/demos/climate/credits.json) | own render / Poly Haven | https://polyhaven.com | CC0 | jarvis/studio/img/hvac-1.webp, jarvis/studio/img/hvac-2.webp, jarvis/studio/img/hvac-5.webp, jarvis/studio/img/plumber-2.webp |
| Cup of coffee on blue tiles, our Blender render (agency/demos_six/art/cup.py) | own render | this repo | own | jarvis/site60/img/cup.webp |
| Deck and garden pictures, our Blender render with Poly Haven models (agency/demos/decks/credits.json) | own render / Poly Haven | https://polyhaven.com | CC0 | jarvis/studio/img/contractor-3.webp, jarvis/studio/img/landscaper-3.webp, jarvis/studio/img/landscaper-4.webp |
| White arch of teeth, our Blender render (agency/demos_six/art/teeth.py) | own render | this repo | own | jarvis/studio/img/dentist-1.webp |
| Red hood with water, our Blender render (agency/demos_art/detailer.py) | own render | this repo | own | agency/demos/detailer/red_after.webp |
| Brake and dashboard, modelled and rendered by us (agency/demos/garage/credits.json) | own render | this repo | own | agency/demos/garage/brake-new.webp, jarvis/studio/img/mechanic-4.webp |
| autoshop_01 (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/autoshop_01 | CC0 | agency/f/kit/img/lift-w.webp |
| balcony (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/balcony | CC0 | agency/f/kit/img/tile-edge-w.webp |
| blaubeuren_church_square (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/blaubeuren_church_square | CC0 | agency/f/kit/img/snow-night-w.webp |
| brown_photostudio_01 (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/brown_photostudio_01 | CC0 | agency/f/kit/img/mirror-room-w.webp |
| brown_photostudio_02 (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/brown_photostudio_02 | CC0 | agency/f/kit/img/kitchen-w.webp, agency/f/kit/img/loft-window-w.webp |
| distribution_board (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/distribution_board | CC0 | agency/f/kit/img/old-board-w.webp |
| ladybrand_heritage_house (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/ladybrand_heritage_house | CC0 | agency/f/kit/img/house-night-w.webp |
| lebombo (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/lebombo | CC0 | agency/f/kit/img/sun-room-w.webp |
| photo_studio_loft_hall (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/photo_studio_loft_hall | CC0 | agency/f/kit/img/green-wall-w.webp |
| studio_garden (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/studio_garden | CC0 | agency/f/kit/img/garden-house-w.webp |
| symmetrical_garden_02 (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/symmetrical_garden_02 | CC0 | agency/f/kit/img/lawn-beds-w.webp |
| warm_restaurant (a crop of the 360 scene) | Poly Haven | https://polyhaven.com/a/warm_restaurant | CC0 | agency/f/kit/img/room-day-w.webp |
| Roofs and wrenches, our Blender render with Poly Haven models and textures (agency/f/kit/img/credits.json) | own render / Poly Haven | https://polyhaven.com | CC0 | agency/f/kit/img/wrench-w.webp, agency/f/kit/img/roof-storm-w.webp, agency/f/kit/img/roof-clear-p.webp |
| Bathroom and kitchen pictures, our Blender render (agency/demos_home/pipes.py) with Poly Haven models (agency/demos/pipes/credits.json) | own render / Poly Haven | https://polyhaven.com | CC0 | jarvis/studio/img/cleaner-2.webp, jarvis/studio/img/plumber-1.webp, jarvis/studio/img/plumber-3.webp |
| Dishes by lantern light, our Blender render (agency/demos_art/restaurant.py) | own render | this repo | own | agency/demos/restaurant/pizza_0.webp, agency/demos/restaurant/pasta_0.webp, agency/demos/restaurant/tiramisu_0.webp |
| croissant (rendered or cropped by us) | Poly Haven | https://polyhaven.com/a/croissant | CC0 | jarvis/studio/img/bakery-4.webp |
| crossfit_gym (rendered or cropped by us) | Poly Haven | https://polyhaven.com/a/crossfit_gym | CC0 | jarvis/site60/img/gym-w.webp |
| lightbulb_01 (rendered or cropped by us) | Poly Haven | https://polyhaven.com/a/lightbulb_01 | CC0 | jarvis/site60/img/bulb-on.webp |
| rubber_duck_toy (rendered or cropped by us) | Poly Haven | https://polyhaven.com/a/rubber_duck_toy | CC0 | jarvis/studio/img/daycare-5.webp |
| strawberry_chocolate_cake (rendered or cropped by us) | Poly Haven | https://polyhaven.com/a/strawberry_chocolate_cake | CC0 | jarvis/studio/img/bakery-5.webp |
| Picnic with a bitten apple, our Blender render with Poly Haven models (agency/demos/smile/credits.json) | own render / Poly Haven | https://polyhaven.com | CC0 | agency/demos/smile/img/low.webp |
| Roof pictures, our Blender render with Poly Haven skies and materials (agency/demos/storm/credits.json) | own render / Poly Haven | https://polyhaven.com | CC0 | jarvis/studio/img/roofer-2.webp, jarvis/studio/img/roofer-5.webp |
## JARVIS holograms in real light (2027-01-02, night 0102 FXHOLO)

| Asset | Author | Source | Licence | Files |
|---|---|---|---|---|
| Body, organs, bones, the inside of the heart and the areas of the brain (made small, smoothed, joined; the right temporal lobe is the left one mirrored; the lungs are rebuilt from the airway and vessel trees, the source has no lung surface; the credit stands in the hologram's source line) | BodyParts3D, (c) The Database Center for Life Science | https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html | CC BY 4.0 (changed) | renaissance/holo3d/body.bin, heart.bin, brain.bin, body-data.js (made with tools/make_holo_body.py) |
| Coasts, borders, countries, map subunits, states, lakes 1:50m and populated places 1:10m, read 2027-01-02 | Natural Earth | https://github.com/nvkelso/natural-earth-vector | Public domain | jarvis/places.js, renaissance/holo3d/earth-data.js (made with tools/make_holo_places.py) |
| Time zone of a place (zone.tab) | IANA tz database | https://www.iana.org/time-zones | Public domain | jarvis/places.js |
| People in each US state, 2020 census | US Census Bureau | https://www.census.gov/data/tables/2020/dec/2020-apportionment-data.html | Public domain | jarvis/places.js |
| Shapes of the molecules | own work, worked out with RDKit (BSD-3-Clause, used while building, not shipped) | https://www.rdkit.org | own | jarvis/molecules.js (made with tools/make_holo_molecules.py) |
| Engine, jet engine, planets, road, portrait of light | own work, drawn by code | none | own | renaissance/holo3d/ |
