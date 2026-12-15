# Security, testing and maintenance: night 2026-12-15 (branch night-1215-security)

Owner directive priority 9. Paper only: no live config, no `live_model*.json`, no `tools/web_public/` edits, nothing in sw.js / build_web_dashboard / apps.js.
This file is in a public repo: no secret, name, email or account id is quoted. Locations and types only.

## Summary

| What | Result |
|---|---|
| Auto-update source (it pulls code and runs it) | **FIXED**: code is taken only from the trusted repo on the release branch, checked against the remote's real URL before every fetch |
| Phone remote control (kill / flatten / stop / update) | **FIXED**: commands are read only from the trusted repo too |
| Bot server: webhook-key settings route | **FIXED**: it was exempt from the WiFi and cross-site guard by mistake |
| Bot server: DNS-rebinding reads of `/api/*` | **FIXED**: refused unless the Host is localhost, an IP, your Tailscale name, or one in LE_ALLOWED_HOSTS |
| Secrets / tokens in the current tree | None. Only obvious fakes in tests |
| Owner email in the tree or on the live site | None |
| Broker account ids | Only the known zero-padded test fakes (test_repo_secrets passes) |
| Hidden third bot on the public site | **NEEDS LEAD (patch below)**: the live root page's code still has its name 32 times |
| Repo is public (performance, fills, ledgers, history) | **NEEDS OWNER**: one step, below |
| Dependencies | pip-audit (free): 0 known vulnerabilities. Two loose lines tightened |

Tests (touched areas only): autoupdate_trust 32/32 (new), autoupdate_source 56/56, autoupdate_paths 48/48, autorun 100/100,
cross_site 31/31, remote_ctl 74/74, remote_notice 20/20, remote_remove 17/17, self_heal_pc 96/96, start_api 117/117,
listener_guard 28/28, repo_secrets 14/14. smoke 10/11: the red one is test_atlas_deep 16/17. update_from_zip 112/113 has the same
failure before this branch (tracked .jpg files are treated as local-only). Neither is in code this branch touched.

## Findings by severity

### 1. HIGH, FIXED: the PC could take code from an unexpected repo (engine/autoupdate.py)
- How it happened: `source()` reads `update_source.json`, and that file arrives with every update. It accepted ANY `https://` URL
  and any branch name. When that file is missing or broken, the PC quietly falls back to `origin/main`. On an older PC, `origin`
  can still point at the retired first GitHub account. If someone registered that old account name again, they could publish a
  fork that is a fast-forward of the PC's commit. The repo is public, so its whole history is easy to get. The PC would then
  install it and run it (pip install plus a restart).
- Fix: `TRUSTED_REPOS` / `TRUSTED_HOSTS` / `TRUSTED_BRANCHES` are now set in the code itself, not in the file that updates bring.
  `trusted_url()` accepts only `https://[user@]github.com/<trusted repo>[.git]` or a local folder. It refuses: a password or token
  in the URL, http, ssh or scp forms, look-alike hosts, `?` or `#`, and other owners or repos. `remote_trusted()` runs right before
  every fetch in `fast_forward()` (the hourly and daily auto-update, START BOT, UPDATE.bat, the phone's "update") and in `connect()`.
  When the source is not trusted, the result is "failed" with a phone alert and HEAD stays where it is. The backup branch must be
  `pc`.
- Already in place and still working: fast-forward only, a bad sha is never retried, self-tests then rollback, an import check
  before a restart, and a crash-loop rollback.
- Not added: commit signatures. Commits come from cloud sessions and are not GPG-signed. Requiring signatures would stop every
  update. Pinning the repo, fast-forward only and the self-test rollback are the practical limit without paid tooling.
- Tests: `tests/test_autoupdate_trust.py` (new, in run_area `pc`). The FakeShell in `test_autorun.py` now answers `remote get-url`.

### 2. HIGH, FIXED: the phone remote control could also read commands from the retired repo (engine/remote_ctl.py:fetch)
- `control_source()` follows the same origin fallback. Its commands include kill, flatten, stop and update, and a kill or flatten
  in the middle of a trade costs money. `fetch()` now refuses a remote, or a fallback URL, that `trusted_url()` rejects.
  Tested in test_autoupdate_trust.

### 3. MEDIUM, FIXED: POST /api/tv/hook was exempt from the cross-site and WiFi guard (engine/cross_site.py)
- `EXEMPT` listed `/api/tv/hook`, which is the SETTINGS route (rotate the key, set public_base). It answers with the webhook key.
  So any device on the home WiFi could read the TradingView webhook key and send fake alerts to the phone, and any web page could
  rotate the key. The match was also a `startswith`, so `/api/tv/hookX` got through as well.
- Fix: exactly `/api/tv/webhook` (it checks its own key in constant time). Tests are in test_cross_site.

### 4. MEDIUM, FIXED: DNS-rebinding reads of /api/* (engine/cross_site.py)
- GET was never checked. A page on a rebinding domain, open in a browser on the PC, counts as same-origin to the browser and
  reaches 127.0.0.1. It could read `/api/live/state` (account names), `/api/tv/status` (the webhook key) and similar routes.
- Fix: reads of `/api/*` now need a known Host. When X-Forwarded-Host is present, it must be known too: a rebinding page can add
  that header itself but cannot change Host. The phone through `tailscale serve` (Host 127.0.0.1 + X-Forwarded-Host *.ts.net)
  still works. Pages and pictures are unchanged. Tests are in test_cross_site.

### 5. MEDIUM, NEEDS LEAD: the hidden third bot's name ships in public page code
- The live root page (published jarvis/index.html) has its name 32 times in inline JS: labels, a lookup map and the "hidden for
  now" text. In total about 1,200 lines under `tools/web_public/` name it, in roughly 20 or more JS files plus some JSON
  (aegis fixture, archive runs, athena library, agency leads). The data JSON goes through `engine/hidden_bots.scrub_public`, but
  page code is never scrubbed, and the client hides the bot with `OLY_HIDDEN`.
- I did not edit it (the restyle team owns tools/web_public tonight). Suggested patch for the lead, after the restyle lands:
  1. In page code, replace the literal with the neutral key the data already uses (e.g. `acct3` / `C`) and have the display name
     come from data that `scrub_public` clears.
  2. Add a publish gate in `tools/gh_publish.py` after the privacy pass:
     ```python
     from engine import hidden_bots
     bad = [rel for rel, txt in text_files(out) if hidden_bots.hidden() and hidden_bots.mentions(txt)]
     if bad: print("[STOP] hidden bot named in", bad[:5]); return 2
     ```
     Turn it on only after step 1, or every publish stops. The name is also in public repo files (a root strategy file, CLAUDE.md,
     tests), so only a private repo hides it fully.

### 6. MEDIUM, NEEDS OWNER: the repo is public
- No secrets, but it holds: real fill prices and trade ledgers (`research/batch5/fills.json`,
  `research/fastentry-2026-12-02/recent_fills.json`, `research/handoff/2026-10-25/*LEDGER*.csv`, `research/aegis/litbase/lit_live_ledger.csv`;
  account numbers already removed), the full strategy and its results, the live arming phrase, the retired account's handle
  (about 30 files), and about 43k public business listings (phone + address) under `research/web_leads/` and
  `tools/web_public/agency/leads/`.
- The owner's one step (2 minutes, on a phone or computer): GitHub > the Olympus repo > Settings > General > scroll to
  "Danger Zone" > Change repository visibility > Make private > type the repo name to confirm.
- What breaks:
  - Nothing on the phone site. It is published from a separate Pages repo (`tools/gh_publish.py` pushes to the
    `<account>.github.io` repo), not from this one.
  - The PC already signs in to GitHub (Git Credential Manager, GITHUB_SIGNIN.bat), so updates, the control branch and the data
    branch keep working. Check once afterwards: run `tools/bat/GITHUB_SIGNIN.bat`. It should say [OK].
  - Cloud sessions need the repo added in claude.ai Settings > the environment > Repositories. That is STATE item 3, already on
    the owner's list.
  - Anything that reads raw.githubusercontent / api.github.com for this repo without a token stops. I found no live page doing
    that; `tools/athena_db.py` uses `gh api`, which has auth.
  - The existing GitHub Actions only run on `main` (a README), so private-repo minutes are not used.
- History is NOT rewritten (as instructed). Whatever was pushed while the repo was public stays in forks and caches. That is why
  private matters more than cleaning.

### 7. LOW, FIXED: .gitignore had no generic secret-file names
- Added: `credentials*.json`, `secrets*.json`, `oauth_token.json`, `service-account*.json`, `*_key.json`, `.netrc` / `_netrc`,
  `.npmrc`, `.pypirc`, `data/push*.json` (none of them were tracked). `tokens.json` is left out on purpose because design-token
  files use that name.

### 8. LOW, FIXED / NOTED: dependencies (requirements.txt, requirements-cloud.txt)
- pip-audit (free, PyPI advisory DB) over both files: **no known vulnerabilities**.
- `httpx` was unpinned: now `==0.29.0`. `tzdata` was unpinned: now `>=2025.2`, a floor on purpose because US DST rules must stay
  current on Windows. A requirements change makes the PC run pip on its next update. If pip fails, the update rolls back by
  itself (tested).
- Not done (noted): transitive dependencies are not hash-locked (`pip install --require-hashes`). A lock file for Windows would
  need the PC's own `pip freeze`. `yfinance` is still listed although the rules say never Yahoo (a leftover; owner/lead decision).
- GitHub Actions use first-party actions pinned by tag (@v4/@v5), with read-only permissions where set. Fine as is.

### 9. INFO: things checked and found fine
- `server.py` listens on 0.0.0.0, but `cross_site.peer_why` limits `/api/*` and every change to loopback or Tailscale addresses
  (the socket address, which a header cannot fake). Arming (`/api/live/arm`) needs the phrase, `TRADOVATE_ENV=live` and
  credentials on the PC, and sits behind the same guards. CSRF on the live-phrase path: refused when Sec-Fetch-Site is
  cross-site, when Origin differs, and for Origin null (tests pass).
- Path traversal: `live_site.resolve` (realpath containment, no dot-names), `hub_gallery` (realpath), `study_file` (exact list),
  `lab_file` / `chart_png` / `biz statement` / `money_file` / `day_file` (strict patterns or allowlists) are all fine.
  `engine/nt_socket.py` binds 127.0.0.1.
- Tokens: the only hits are test fakes. Tailscale names and IPs appear only in tests or as example values. Card numbers appear
  only in fixtures. The owner's email: 0 hits in the tree and on the live root page.
- Not done: a full-history secret scan. This clone is shallow (50 commits). The lead can run it on a full clone:
  `python -X utf8 -m tests.test_repo_secrets --history` (about 4 minutes).
