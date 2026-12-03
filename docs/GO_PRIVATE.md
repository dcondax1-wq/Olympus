# Make the Olympus repo private (day-privaterepo 2026-12-02)

Why: `dcondax1-wq/olympus` is **public** today, and its git history still holds private details (your name and 2 emails in old
commit authors, the 2 real MFFU account numbers, the PC's home network address: `docs/PRIVACY_FINDINGS.md` lists where, without
the values). The files on `pc` are clean; the history is not. Making the repo private hides all of it.

## What reads the repo, and what happens when it goes private

| Who reads it | How | After the flip |
|---|---|---|
| PC auto-update (hourly / 17:02 pause / START BOT / UPDATE.bat / phone "update") | `git fetch olympus pc` (engine/autoupdate.py) | needs a login: the saved token (new) or the GitHub sign-in (tools/bat/GITHUB_SIGNIN.bat) |
| PC phone remote (kill / stop / flatten ...) | `git fetch` of branch `control` every ~60 s (engine/remote_ctl.py) | same: token or sign-in |
| PC nightly data push (branches `data`, `pc-data`) | `git push` (engine/datapipe.py) | needs a **write** login: the sign-in, or a token with Contents: Read and write |
| PC heartbeat / dashboard fetch | git through the same door (engine/heartbeat.run_cmd) | the token is added only for the Olympus URLs |
| The one-time connect / GitHub sign-in | `--connect`, `--signin` | a saved token answers with no window |
| Phone site (dcondax1-wq.github.io) | published from the cloud by tools/gh_publish.py into its **own** repo; live numbers from the `nq-dashboard` repo | **no change** (it never reads Olympus) |
| Phone "Remote" page | opens github.com/dcondax1-wq/olympus/edit/control/... in the GitHub app | **no change** (you are signed in there) |
| Claude cloud sessions (helpers, ship, publish) | the Claude GitHub app on the repo | **no change** (the app has access to private repos) |
| GitHub Actions | the default branch `main` holds only a README, so no scheduled workflow runs here | **no change** (private repos get 2,000 free minutes a month anyway) |
| GitHub Pages | not on for this repo (`has_pages: false`) | **no change** |
| Code zips (UPDATE_FROM_ZIP.bat) | a local zip file, no network | **no change** (downloading a zip from github.com needs you signed in) |

How the token works (engine/gh_auth.py): it sits in ONE file outside the bot folder, `%LOCALAPPDATA%\Olympus\github_token.txt`.
Every git call the PC makes goes through one door (engine/heartbeat.run_cmd); there the token is added as a header **only for
github.com/dcondax1-wq/olympus**, in the git process's environment (never on a command line, never in .git/config, never sent to
another repo). No token = exactly the old behaviour. If GitHub refuses the token (expired, revoked, read-only on a push) the same
command runs again **without** it, so a bad token can never stop an update that worked before. The token is redacted from every
log line, phone post and status (the status only says `gh_token: set` / `none`). Needs Git for Windows 2.31 or newer (older git
ignores the token and uses the sign-in, as today).

## Your steps

**Before:** the PC must have this code first. It arrives by itself (the hourly update while flat, or START BOT). Check on the
phone that the PC's version is from 2026-12-02 or later.

### 1. On the phone: make the token (5 min)
1. github.com (signed in as **dcondax1-wq**) -> your picture -> **Settings** -> **Developer settings** -> **Personal access tokens**
   -> **Fine-grained tokens** -> **Generate new token**.
2. Name: `Olympus PC`. Expiration: **1 year** (put a reminder in your calendar 1 week before).
3. Resource owner: **dcondax1-wq**. Repository access: **Only select repositories** -> **olympus**.
4. Permissions -> Repository permissions:
   - **Contents: Read and write** (recommended: covers the update, the phone remote AND the nightly data push), or
   - **Contents: Read-only** (enough for the update + phone remote; the data push keeps using the GitHub sign-in).
   - Metadata: Read-only is added by itself. Nothing else (no Actions, no Administration, no account permissions).
5. **Generate token**, then copy it (it starts with `github_pat_`). Do not paste it in a chat, a note or an email.
   Send it to the PC the way you send passwords to yourself (e.g. type it, or a password manager).

### 2. On the PC: save it and test (1 min, safe while the bot runs)
1. Double-click **TRADE_HOME.bat** -> **M** (More tools) -> **44  GitHub token (private repo, once)**
   (or `tools\bat\GITHUB_TOKEN.bat`).
2. Paste the token (it stays hidden), press Enter. The self-test prints:
   - `[OK] update (branch pc): reads with the token`
   - `[OK] phone control (branch control): reads with the token`
   - `[OK] data / pc-data pushes: the token can push (dry run, nothing written)` (or `READ-ONLY` with a read token: fine)
   - `Without a token the repo still answers: it is PUBLIC.`
   Any `[FIX]` = stop here and tell Claude (the token is wrong or lacks Contents).

### 3. The flip (1 min, on the phone, any time)
github.com/dcondax1-wq/olympus -> **Settings** -> **General** -> bottom: **Danger Zone** -> **Change visibility** ->
**Make private** -> confirm.

### 4. Verify after (2 min)
1. PC: TRADE_HOME -> M -> 44, press **Enter** (keeps the saved token, runs the test only). Now it must say
   `does not answer: it is PRIVATE` **and** the two `[OK]` lines.
2. Phone: send the **status** command from the Remote page: a reply within ~2 minutes = the control branch still works.
3. Next hour outside trading time: the phone's PC card shows the last update check as `up_to_date` / `updated` (not
   `skipped: git fetch failed`). The health block shows `gh_token: set`; `refused Nx` there means the token is being refused.
4. A private window on the phone (not signed in): github.com/dcondax1-wq/olympus must show **404**.

### Undo
- Back to public: the same Settings -> Change visibility -> **Make public**. Nothing on the PC needs changing.
- Remove the token from the PC: `python -m engine.gh_auth --forget` (the PC goes back to its GitHub sign-in), and on github.com
  -> Fine-grained tokens -> **Delete** it. Or turn it off without deleting: set `OLYMPUS_GH_TOKEN_OFF=1`.
- The token expires or gets revoked: nothing breaks while the GitHub sign-in still works (fallback). Make a new token, run step 2. (Red team 2026-12-02: the token run never asks the sign-in, so an expired token can no longer make git erase the saved GitHub sign-in.)

## The history question
- **Private hides it.** Only you (and apps you gave access: the Claude app) can see any commit. There are 0 forks and 0 stars,
  so no public copy of the history exists on GitHub. Copies made before the flip (anyone who cloned it) cannot be called back,
  by private or by a rewrite.
- **A rewrite is optional** (git filter-repo to change old author names/emails and cut the 25 files' old lines). Costs:
  every commit id on all ~380 branches changes, so the PC's update (fast-forward only) **refuses** the new `pc` and stays on its
  old code until `--connect` runs again by hand; every open helper branch and cloud session breaks; old commits stay viewable
  by id on GitHub until GitHub Support purges its cache. Only worth it if the repo will ever be public again or shared.
  Recommendation: **private, no rewrite.**
