# v-brain-b: the standing figure

Open `index.html` (works from a plain folder, no network, no library). A giant figure of light stands over a city: the brain in the head, the
nervous system through the body, market data rising into both hands and the eyes, the decision leaving from the heart.

- Each of the 12 regions sits where a person's brain does the same job (time = cerebellum, memory = temporal base, risk = orbitofrontal, acting = motor strip).
- Data: `brain.json` (the captain's file). After replacing it run `node build/copy.js` so the page also works without a server.
- Useful addresses: `?view=brain`, `?view=region:levels`, `?view=think:3`, `?still` (finished still picture), `?fps` (frame counter).
- Rebuild the geometry: `bash build/build.sh /tmp/work` (only needed to change the body or the nerves).

## Sources and credits
- Body: MakeHuman base mesh and shapes, CC0 1.0, a blend of male and female averages, smoothed; nobody real.
- Brain: BodyParts3D, (c) The Database Center for Life Science, CC BY 4.0, via open-anatomy-3d / A Bussola MED (CC BY 4.0). Changed: gyri merged, smoothed,
  rescaled into this head, split into 12 regions.
- Nerves, city, light: made here (space colonization inside the posed body).
