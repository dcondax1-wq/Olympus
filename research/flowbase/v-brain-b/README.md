# v-brain-b: the standing figure

Open `index.html` (works from a plain folder, no network, no library). A giant figure of light stands over a city: the brain in the head, the
nervous system through the body, market data rising into both hands and the eyes, the decision leaving from the heart.

- Each of the 12 regions sits where a person's brain does the same job (time = cerebellum, memory = temporal base, risk = orbitofrontal, acting = motor strip).
- Data: `brain.json` (the captain's file). New file from the captain in one command: `bash build/fresh.sh` (fetches it and rebuilds `brain-copy.js`). Every count, word and claim on the page is read from it.
- Useful addresses: `?view=brain`, `?view=region:levels`, `?view=think:3`, `?still` (finished still picture), `?fps` (frame counter).
- Rebuild the geometry: `bash build/build.sh /tmp/work` (only needed to change the body or the nerves).

## Sources and credits
- Body: MakeHuman base mesh and shapes, CC0 1.0, a blend of male and female averages, smoothed; nobody real.
- Brain: BodyParts3D, (c) The Database Center for Life Science, CC BY 4.0, via open-anatomy-3d / A Bussola MED (CC BY 4.0). Changed: gyri merged, smoothed,
  rescaled into this head, split into 12 regions.
  Licence read in the package `abussola-med-models` 1.2.0 (npm), files `ATTRIBUTION.md` and `LICENSE-MODELS.md`; they point to
  https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html (not opened from here). The credit is on the page: Brain view and every open region.
- Nerves, city, light: made here (space colonization inside the posed body).
