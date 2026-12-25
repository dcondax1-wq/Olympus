# v-brain-a: the giant brain that looks like a person

A full-screen picture of a calm human head and shoulders made of about 275,000 points of light, half see-through, with a real folded brain
inside. The brain's 12 parts are the 12 things we study. Every finding is a neuron (white = kept, violet = known elsewhere, pulsing blue = waiting
for data, dim violet = tested and dropped). It makes no money by itself: it shows at a glance what we may trust and what is only an idea. No trade in it pays by itself yet, and the first screen says so.

- Open `index.html` (works from a server or as a file; no network, no library). `brain.json` is the captain's file; after replacing it run `python build/data.py <KNOWLEDGE.json>`.
- Touch and move: the eyes, then the head follow the finger. Tap a part: the camera flies in, three best claims. One tap goes back.
- "Watch it think": the eyes close and one question walks through all 12 parts. Each part answers with one real claim from the
  knowledge base, word for word (ids in `build/data.py`). It ends in "Pass", because claim b-stops-02 says a swept level alone is a coin flip.
- Which part sits where follows the real brain: data = seeing (back), news = hearing (upper side), tape = touch, fills = movement, risk and mind =
  the front, clock = the small brain (timing), options = the stem (forced reflexes), memory = the lower side.

| file | what |
|---|---|
| `view.js` | the picture (plain WebGL2): points with real depth, light, soft focus, glow |
| `app.js`, `look.css` | touch, panels, the thinking walk |
| `shape.js` | the shape, made by `build/all.sh` (head.py, brain.py, pack.py) |

The head: base sculpt and morph targets of MakeHuman / MPFB2, public domain (CC0), averaged over all its face types and both sexes with our own
proportions, so it is nobody real. The brain is grown by our own code (`build/brain.py`).

Speed: the page's own code takes about 0.2 ms a frame. This machine has no graphics chip, so the 60 frames a second on an iPhone is NOT measured, only
planned for: if a phone runs slower than 51 frames a second for two seconds, the page draws fewer pixels, then fewer points.
Reduced motion: one still, finished picture; parts still open. One mirrored pair of neurons stands for one finding.
At the start the person gathers out of dust around the finished brain (3.4 s). Check: `node build/check.cjs` (taps, back, opened as a file, no errors, no outside request).
