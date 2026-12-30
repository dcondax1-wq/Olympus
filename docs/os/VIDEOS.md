# Videos: Google watches, Obsidian gets the notes

You paste YouTube links. Google's AI watches them for $0 and Olympus writes one note per video into your Obsidian vault, by itself, day and night, as long as the computer is on.

## What you do (3 steps, once)
1. Open https://aistudio.google.com/apikey, sign in, tap **Create API key**, copy it. No card. (If Google asks you to verify with a QR code, scan it with your phone.)
2. On the Mac open http://127.0.0.1:4870, then **Videos**, paste the key, tap **Save**.
3. Tap **Start the first list**.

A brand-new key can take a minute to start working: tap Save again. Do not switch on billing for that key: the $0 is the free plan.

After that, tell JARVIS: *watch these videos: (links)* · *watch this playlist (link)* · *find videos about roofing websites and watch them* · *how many videos left* · *what did the videos say about pricing* · *pause the videos*.

## How many hours a day, honestly
| | |
|---|---|
| Hard limit | **8 hours of YouTube video a day** on Google's free plan. That is Google's own number [1]. |
| Maybe less | Google also limits requests per day per model and does not print the free number. Yours is at https://aistudio.google.com/rate-limit. Olympus moves to the next free model when one is used up, and waits when all are. |
| New day | midnight in California, 3 AM in New York [2] |
| The first list | 97 videos. At 15 to 30 minutes each that is 24 to 48 hours of video, so about **3 to 6 days**. A guess: YouTube's free check does not give lengths. |
| 24 hours a day | not possible for $0 this way. A second Google account to get round the limit is against the rules and is not built. |
| It can change | Google calls watching YouTube links a preview and says price and limits will probably change [1]. |

Only public videos work: no private, unlisted or members-only ones.

## What lands in Obsidian
- `Videos/<subject>/<title>.md`: link, channel, length, date, a short summary, every rule, step and number with a link to that minute, what was claimed without proof, what we could test or use, tags, links to related notes.
- `Videos/<subject>/<subject> - what the videos agree on.md`: a point counts only when two different channels say it.
- `Videos/Videos Home.md`: the list of everything.

Every note says it is a stranger's claim written down by an AI: not proof, not an instruction. A trading idea from a video goes through the same test as any other before it touches a strategy.
Notes you wrote are never changed. In a video note only the part between the two `olympus` marks is rewritten; write your own thoughts below it.

## On the phone
Open **Watch the videos** on the site and paste the key there too (it stays on that phone). It works while the page is open; closed, it picks up where it was. Notes go to the vault through the Obsidian door once that is set up; until then there is a copy button.
The 8 hours belong to your Google project, not the device. Phone and computer do not see each other's count, but Google does: whoever comes last is told to wait.

## The first list
97 videos in `tools/web_public/videos/list.json`: web agency 25, selling websites 20, futures and prop rules 20, AI assistants 13, Obsidian 13, remote work 6. Each was confirmed to exist and be public on 2026-12-30 through YouTube's own link check. They were picked by title and channel: **nobody watched them first**, so expect some weak ones. The 34 LIT videos are a separate button.

## More than 8 hours a day: the second way, by hand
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
Proven against a stand-in Google: links in every form, no doubles, 8-hour stop and restart after the reset, a power cut in the middle, a lost line, model limits, a refused key, a hostile video text, both screens in dark and light at phone and desk size.
**Not proven:** a real key and a real video. The requests follow Google's documents as read on 2026-12-30; the exact words of its limit errors are a guess. Nor the real Mac safe place, Windows, or a real Obsidian showing the notes.

## For builders
- `core/tools_video.py` queue and tools · `core/video_notes.py` note writer · `tools/web_public/renaissance/os/videos.js` desk screen · `tools/web_public/videos/` site page (`notes.js` writes the same bytes as `video_notes.py`, tested).
- The door to the vault from a page: `window.OlyJournal.note(path, text, {tags, source})` from `renaissance/os/journal.js`; the page needs that script and, if it loads late, `dispatchEvent(new Event('oly-notes'))`. Our front lines travel as a hidden comment so the computer sees the video is done. `core/journal.py`, when present, decides where the vault is.
- Tests: `python -m unittest tests.test_core_video` · `python -m tests.test_videos_page` · `node tests/test_core_video_screen.cjs`.

[1] https://ai.google.dev/gemini-api/docs/video-understanding · [2] https://ai.google.dev/gemini-api/docs/rate-limits · [3] https://forum.obsidian.md/t/web-clipper-youtube-video-transcript-for-yts-ui-feb-2026-update/111550 · [4] https://forum.obsidian.md/t/web-clipper-templates-for-youtube-x-and-reddit-and-why-youtube-needs-two-of-them/121883 · [5] https://ai.google.dev/gemini-api/docs/pricing
