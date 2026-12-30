# Videos: into Obsidian, without a day limit

You give links or a subject. Olympus turns videos into notes in your Obsidian vault, for $0, by itself while the computer is on. It has three ways and picks one:

| Way | What it is good for | Limit | Your hands |
|---|---|---|---|
| **1. Open library** | the words of 3.1 million YouTube videos whose makers allow reuse [6] | none per day | none |
| **2. Pack for Gemini Notebook** | any public video with captions, new ones too | 50 videos per notebook, 100 notebooks free [7]; asking has its own limit, refreshed every 5 hours, up to a weekly one | paste twice, bring the answers back |
| **3. Gemini watches** | videos where the picture matters (charts, screens), and the rest of the queue | 8 hours of video a day [1] | none |

**How it picks:** a video in the open library is read there. A chart video always goes to Gemini. Everything else waits for Gemini, front first; a pack takes from the back of that line, so no video is done twice. When the line is longer than a day, it says so and offers a pack.

**Not infinite, honestly:** the library ends about April 2024, and most famous channels are not in it, because it holds only videos with a free licence. For those you need way 2 or 3.

## Hundreds at once: one question, read by Claude
Say to Claude: *research (subject) from videos*. `tools/research_videos.py` goes through every note of that subject in the vault, keeps up to 350 words a video that answer your question, and small Claude readers read them side by side; the result is one page in the vault with votes per point (different channels). No key, no network, no day limit; it uses your Claude usage.
Weak spots: it only reads notes you already have (the open library ends about April 2024), many notes hold only picked parts, and the readers miss and stretch things, so Claude checks the claims and counts the votes again by hand. Checked 12-30: the other big free set (Common Pile YouTube) can be searched live without a download, but the newest video found in it is from April 2024 too, so it adds nothing newer. Skill: `.claude/skills/research-videos/` · test: `python -m unittest tests.test_research_videos`.

## What you do for Gemini (3 steps, once)
1. Open https://aistudio.google.com/apikey, sign in, tap **Create API key**, copy it. No card. (If Google asks you to verify with a QR code, scan it with your phone.)
2. On the Mac open http://127.0.0.1:4870, then **Videos**, paste the key, tap **Save**.
3. Tap **Start the first list**.

A brand-new key can take a minute to start working: tap Save again. Do not switch on billing for that key: the $0 is the free plan.

The open library needs no key: on the Videos page type a subject under **Find in the library** and press **Get 20**.

After that, tell JARVIS: *find 50 videos about cold calling in the library* · *find new videos about pricing* · *make a video pack* · *watch these videos: (links)* · *watch this playlist (link)* · *find videos about roofing websites and watch them* · *how many videos left* · *what did the videos say about pricing* · *pause the videos*.

## The open library
- The first search reads the titles of all 439 parts once: about **2 GB to download, 270 MB kept**, 21 minutes when tested on a fast line, longer at home. It goes on after a break. Then 1.4 million English videos can be searched. Ask already; the videos come by themselves.
- After that a search takes a moment and each video costs about 10 to 20 MB to fetch.
- Notes go to `Video library/<subject>/<title>.md` with title, channel, link, date and licence, "The parts that say most", then all the words. Your list: `Video library/Found by Olympus.md`.
- "The parts that say most" are picked by counting numbers and rule words. **No AI has understood them**, there are no minutes, and automatic captions are often clumsy. Ask Claude to boil a good one down.
- It searches titles. Some hits will be off the subject.

## A pack for Gemini Notebook
1. Videos page: **Make a pack of 50**, then **Copy links**. In a new notebook at https://notebook.google.com choose Add sources, YouTube, and paste.
2. **Copy the question**, paste it in the notebook's chat. Say *next* until it writes ALL DONE.
3. Paste the answers back on the Videos page, or at the end of the pack's note in Obsidian (`Videos/Bring here/Pack 1`), then they become notes by themselves.

Pasting 50 links at once **should work, not checked**: Google's page does not say it. If it does not, paste them one by one. Google says it only reads the captions, not the picture [8]. Two videos with exactly the same title are left out, not guessed. Olympus never opens or steers Google's site.

## Gemini's hours a day, honestly
| | |
|---|---|
| Hard limit | **8 hours of YouTube video a day** on Google's free plan. That is Google's own number [1]. |
| Maybe less | Google also limits requests per day per model and does not print the free number. Yours is at https://aistudio.google.com/rate-limit. Olympus moves to the next free model when one is used up, and waits when all are. |
| New day | midnight in California, 3 AM in New York [2] |
| The first list | 97 videos. At 15 to 30 minutes each that is 24 to 48 hours of video, so about **3 to 6 days** with Gemini alone, less with packs. A guess: YouTube's free check does not give lengths. |
| More Gemini | a second Google account to get round the limit is against the rules and is not built. |
| It can change | Google calls watching YouTube links a preview and says price and limits will probably change [1]. |

Only public videos work: no private, unlisted or members-only ones.

## What lands in Obsidian (ways 2 and 3)
- `Videos/<subject>/<title>.md`: link, channel, length, date, a short summary, every rule, step and number with a link to that minute (packs have no minutes), what was claimed without proof, what we could test or use, tags, links to related notes.
- `Videos/<subject>/<subject> - what the videos agree on.md`: a point counts only when two different channels say it.
- `Videos/Videos Home.md`: the list of everything.

Every note says it is a stranger's claim written down by an AI: not proof, not an instruction. A trading idea from a video goes through the same test as any other before it touches a strategy.
Notes you wrote are never changed. In a video note only the part between the two `olympus` marks is rewritten; write your own thoughts below it.

## On the phone
Open **Watch the videos** on the site and paste the key there too. The phone page only does way 3; packs also show up there as notes in Obsidian. The key stays on that phone. It works while the page is open; closed, it picks up where it was. Notes go to the vault through the Obsidian door once that is set up; until then there is a copy button.
The 8 hours belong to your Google project, not the device. Phone and computer do not see each other's count, but Google does: whoever comes last is told to wait.

## The first list
97 videos in `tools/web_public/videos/list.json`: web agency 25, selling websites 20, futures and prop rules 20, AI assistants 13, Obsidian 13, remote work 6. Each was confirmed to exist and be public on 2026-12-30 through YouTube's own link check. They were picked by title and channel: **nobody watched them first**, so expect some weak ones. The 34 LIT videos are a separate button.

## One more way, by hand: the Web Clipper
Obsidian's own **Web Clipper** (free, https://obsidian.md/clipper) in the browser on your Mac: open a video, click the clipper, click **Add to Obsidian**.

| | |
|---|---|
| What it saves | the video's page and, with a template that uses `{{transcript}}`, the spoken words with times [3] |
| Limit | one click per video, no daily limit from Google's AI. The video needs captions. |
| iPhone | the transcript comes out empty there [3] |
| Breaks | YouTube changes its page and older templates stop working [4] |
| No summary | it saves words, not rules. Its summary feature needs its own AI key; without one, ask Claude about the saved note. |

Not tested here. Points [3] and [4] are users on Obsidian's forum, not Obsidian's manual.

## What never happens
No paid call, no card, no transcript scraping, no way round a robot check, no second account. The key sits in the computer's own safe place, never in a note, a log or the repo. Google may use what is sent on the free plan to improve its products [5]: only public video links, our fixed question and points taken from the videos are sent, nothing of yours.

**Stop:** *pause the videos*, or the red stop. **Take the key away:** tell JARVIS *forget my google key*; to kill it for good, delete it at https://aistudio.google.com/apikey.

## Proven and not
**Proven on the real library:** all 439 parts read in one go (21 minutes, no fault, 1,411,245 English videos), real searches, 16 real notes on cold calling in 88 seconds.
**Proven against a stand-in Google:** links in every form, no doubles, 8-hour stop and restart after the reset, a power cut, a lost line, model limits, a refused key, hostile video text, a pack out and back, 5,000 library notes asked in under 2 seconds, the desk screen in dark and light at phone and desk size.
**Not proven:** a real key and a real video with Gemini; a real notebook (whether it takes 50 links at once and keeps to the format); the real Mac safe place, Windows, or a real Obsidian showing the notes. The requests follow Google's documents as read on 2026-12-30.

## For builders
- `core/tools_library.py` library and packs · `core/video_library.py` titles, search, library notes and their word index (`~/.olympus/video_library.db`; safe to delete, it is made again) · `core/video_parquet.py` reads single rows from the 390 MB files with plain Python, so no DuckDB and nothing to install.
- `core/tools_video.py` queue and tools · `core/video_notes.py` note writer · `tools/web_public/renaissance/os/videos.js` desk screen · `tools/web_public/videos/` site page (`notes.js` writes the same bytes as `video_notes.py`, tested).
- The door to the vault from the site page: `OlyJournal.note` (`renaissance/os/journal.js`, loaded on every page by `theme.js`). Our front lines travel as a hidden comment so the computer sees the video is done. While that script still keeps a note on the phone, the page says "Waits for Obsidian". `core/journal.py`, when present, decides where the vault is.
- Tests: `python -m unittest tests.test_core_video tests.test_core_library` · `python -m tests.test_videos_page` · `node tests/test_core_video_screen.cjs`.

[1] https://ai.google.dev/gemini-api/docs/video-understanding · [2] https://ai.google.dev/gemini-api/docs/rate-limits · [3] https://forum.obsidian.md/t/web-clipper-youtube-video-transcript-for-yts-ui-feb-2026-update/111550 · [4] https://forum.obsidian.md/t/web-clipper-templates-for-youtube-x-and-reddit-and-why-youtube-needs-two-of-them/121883 · [5] https://ai.google.dev/gemini-api/docs/pricing · [6] https://huggingface.co/datasets/PleIAs/YouTube-Commons (CC BY 4.0; each video credited in its note) · [7] https://support.google.com/gemininotebook/answer/16213268 · [8] https://support.google.com/gemininotebook/answer/16215270
