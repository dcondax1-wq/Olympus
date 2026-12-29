# ZEUS Brain on your iPhone (phone only, free)

ZEUS Brain is the Obsidian vault the bots write for you: 1,300+ linked notes (every trade, why each loss lost, each day and
week, each Decide card, each lesson). Every night Claude pushes it to your **private** GitHub repo `obsidian-vault`; your
iPhone pulls it from there. No PC, no iCloud, no paid Obsidian Sync. Notes you write on the phone go back the same way and
Claude reads them.

## Set it up (once, about 10 minutes, all on the iPhone)

**a. The private repo:** `obsidian-vault` on your GitHub account (already made). Keep it Private.

**b. The token (the key the phone uses):**
1. In Safari open `github.com/settings/personal-access-tokens/new`.
2. Token name: `obsidian phone`. Expiration: 1 year (or what you like).
3. Repository access: **Only select repositories** → pick **obsidian-vault**.
4. Permissions → Repository permissions → **Contents: Read and write**.
5. **Generate token** → Copy. Type or paste it **only into Obsidian** (step c). Never into a chat, never to Claude.

**c. Obsidian on the iPhone:**
1. App Store → **Obsidian** (free) → open it.
2. **Create new vault** → name it `Olympus` → **Store in iCloud: OFF** → Create.
3. Settings (gear) → **Community plugins** → **Turn on community plugins** → **Browse** → search **Git** →
   **Install** → **Enable**.
4. Open the command palette (swipe down, or the ⋯ menu → Command palette) → **Git: Clone an existing remote repo**.
5. URL: `https://github.com/dcondax1-wq/obsidian-vault` → username: your GitHub name → password: the token from step b.
   Clone into the vault root (leave the folder empty); if it asks about the `.obsidian` folder, say the repo has one.
6. When it is done, close and reopen Obsidian → open **ZEUS Brain/ZEUS Home**. Tap the graph icon for the Graph view.

**d. Git plugin settings** (Settings → Git): **Pull on startup: ON**, **Auto commit-and-sync interval: 10** (minutes).
That's it: the brain updates by itself, and what you write is sent back every 10 minutes.

## On your MacBook (one line, 5 to 20 minutes)

1. Open **Terminal** (Command + Space, type `Terminal`, Return), paste this line, Return:

   `bash -c "$(curl -fsSL https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/docs/mac/obsidian.sh)"`
2. If Apple asks to install the command line developer tools: **Install**, then **Agree**. A GitHub page opens: sign in as `dcondax1-wq`,
   paste the code (Command + V, it is already copied), **Continue**, **Authorize**.
3. Obsidian opens by itself and asks "Do you trust the author of this vault?": click **Trust author and enable plugins** (the right button).

Your notes are then in `Olympus Notes` in your home folder and update both ways every 10 minutes while Obsidian is open. No Obsidian
account, no key to make by hand. Run the same line again any time: it carries on where it stopped and deletes nothing.
(For Claude: `docs/mac/obsidian.sh`; its real-Mac test with made-up notes is `tests/mac_harness/obsidian_lab.sh`, which runs on GitHub
for branches with `mac-notes` in the name (12-28 21:22 ET on a real Intel Mac, macOS 15.8: installs, opens, a note goes
each way within a minute at a 1-minute setting, a second run is fine; pictures on branch `lab-mac-notes-macos-15-intel`). Not covered there: his own sign-in and Apple's install window.)

## Your own notes (they reach Claude)

Write in `Inbox/` (or any folder that is not `ZEUS Brain/`). Claude never changes them. At the start of every chat Claude
sees the notes you added or changed since it last read them (the "OWNER OBSIDIAN NOTES (new)" block) and answers them.
Don't edit notes inside `ZEUS Brain/`: they are rebuilt every night.

## What to open first

| Note | What it tells you |
|---|---|
| Claude/Claude Home | what Claude did each day, open questions, what you decided |
| ZEUS Home | accounts, this week in $, the real (live + paper) trades, what the losses teach, every hub |
| ZEUS Weeks → Week ... | the weekly review: each bot's trades and $, best / worst, why the losers lost, the news |
| Days → Day ... | the daily note: what each bot did, every trade, the day's lessons, the news, the research |
| ZEUS Lessons → Lesson ... | each loss reason, recounted on every build, with examples and "would skipping pay?" |
| ZEUS Decisions → Decide ... | each Decide card with its $ a month and Claude's recommendation |
| ZEUS Markets → Scout ... / Hub ... | what Olympus learned about the market: the crawler's facts per source (Fed, yields, filings, NQ ...), each Data hub's stats |
| ZEUS Findings → Findings ... | the finder loop's log by day: what it fixed, refuted, carded or found |
| ZEUS Business → Machine ... | the money machines, more work, the agency, the decisions |
| ZEUS Dataview | live tables, only if you add the free Dataview plugin (everything else reads fine without it) |

## Optional: the PC route

The PC can also write the brain into a vault on the PC (`python tools/obsidian_sync.py --setup "<vault folder>"`,
docs/OBSIDIAN_SYNC.md). Not needed for the phone. If you use both, point the PC vault at the same `obsidian-vault` repo with
the Git plugin. Don't put the vault in iCloud on Windows: Obsidian's own help warns it can duplicate or corrupt files.

## For Claude

- **Every chat:** start with `python tools/obsidian_claude.py read` (Claude Home, the last 2 log days, his new notes); end with
  `python tools/obsidian_claude.py log "what was done" --next "..."` (also `--ask`, `--decided`) and `python tools/obsidian_claude.py state`.
  Look something up: `python tools/obsidian_claude.py ask "words"`. It writes only its own notes in `Claude/` of the PRIVATE vault.
- The parts of Olympus (Kalshi Lab, Deep Field, Data hubs, Order flow, JARVIS) are notes too: `tools/obsidian_parts.py`.
- JARVIS reads the vault itself (12-25, `tools/web_public/jarvis/vault-link.js`, `J.vault` in `chain.js`): on the computer the vault folder he
  picks once (Chrome / Edge), on the iPhone the private repo with his token (localStorage only). "What do my notes say about X", "save that to
  obsidian", "note: ...". Private: never in an AI request. Saves only append to `JARVIS/<day>.md` (folder) or `OLYMPUS/` (GitHub).
  Test: `node tests/test_jarvis_vault.mjs`.
- Push: `python tools/obsidian_push.py` (`--dry-run` first; `--repo-dir PATH` for a checkout). Runs every night in
  `tools/learn_night.py` right after the vault/ rebuild (soft, `--skip obsidian`). Repo: env `LE_OBSIDIAN_REPO`
  (default `dcondax1-wq/obsidian-vault`); the cloud needs it attached (add_repo, push access), no token in code.
  Writes only `ZEUS Brain/`, `.obsidian/` only when absent, the Inbox start note only when `Inbox/` is absent, and
  `.claude_read.json` (read marker). Never the owner's notes.
- Phone notes: `python tools/board.py read` shows them; `python tools/board.py note "..." --answers all --obsidian-answered`
  marks them read (or `python tools/obsidian_push.py --mark-read`).
- Builder: `tools/obsidian_brain.py` + `tools/obsidian_more.py` + `tools/obsidian_world.py` (deterministic, no clock; `--check` for
  stale, the public summary included). obsidian_world (day-1220-brain) adds Markets/ (Scout facts per source from
  `nq/hubs/crawler.json`, kept in `research/zeus/scout_memory.json` so nothing the crawler forgets is lost; one note per Data hub),
  Findings/ (`research/findings/LEDGER.md` by day) and Business/ (`docs/MONEY_MACHINES.md`, `business/work.json`, the agency, counts
  only), and writes the PUBLIC `tools/web_public/nq/hubs/brain_summary.json` from the same build (no $, account words, bot names,
  URLs: `obsidian_world.leaks` refuses to write one). Jarvis answers "what have we learned (about X)" / "what's in the obsidian"
  from it (`jarvis/connect.js`, intent c_brain). The cloud night (learn_night) and `tools/ship.py` rebuild both.
- Tests: `python -X utf8 -m tests.test_obsidian_push`, `tests.test_obsidian_brain` and `tests.test_obsidian_world` (area pc).
