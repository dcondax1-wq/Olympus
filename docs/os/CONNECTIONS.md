# Connections: which account does what, and what is proven

Screen: `os/page.html?p=connections`. Code: `core/connections.py` (one table, state, saving), `core/adapters/` (how each service is read), `core/tools_accounts.py` (the tools).

## How to tell what is live
| On the screen | Means |
|---|---|
| **Live** | a real read worked in the last two days |
| **Limited** | works in part: read from a file, or something is missing, or the last proof is old |
| **Only tested** | built and tested with samples; never proven with the real account |
| **Not connected** | not set up, turned off, or not answering (the line says which) |

A sign-in alone never counts as live. States: available, needs sign-in, authorized, verified, limited, expired, disconnected, error, sample.

## Works without a sign-in
Export to Downloads, then Connections, **Look in Downloads**: calendar `.ics`, mail `.mbox` / `.eml`, contacts `.vcf`, payments `.csv`, or a `.zip` of them. Read where they lie, up to 60 MB each (a mailbox may be larger; mail from the last year). The same file twice adds nothing.
Also: weather, GitHub, Kalshi market data, the PC's status, the board, Claude Code on this computer, social drafts with an export pack.

## Google, once per account (personal, agency)
1. Signed in as that account, open `console.cloud.google.com/auth/overview/personal`, choose **Desktop app**, download the file. No card, no payment.
2. In Connections tap **Connect**, pick the same account, tick every box.
3. If a line says "Turn on the ... API", do that in the same Google project, then tap **Read now**.

"Personal" projects belong to one Google account, so each account makes its own. They have no weekly sign-out. The older web client (`google-setup.html`) is for the phone page only; a project in "Testing" would sign out every 7 days.
Asked for, all read-only: `calendar.events.readonly`, `calendar.calendarlist.readonly`, `gmail.readonly`, `drive.metadata.readonly`, `contacts.readonly`. The lasting key is in the macOS Keychain or Windows Credential Manager; the short one only in memory. The downloaded file can be deleted afterwards.

## Apple, on the Mac
Tap **Check** on Calendar, Reminders, Contacts and Notes; macOS asks once each. Said no by mistake: System Settings, Privacy & Security. Fixed read-only scripts; Notes gives titles only. A Google calendar already in Apple Calendar needs no Google sign-in for the day view.

## One thing is one record
| Thing | Recognised by |
|---|---|
| event | the calendar id every service shares, plus the original start for one date of a series |
| conversation | message ids, per mailbox; Google's thread number too |
| person | email, or phone with the same name, per address book (personal and agency never mix) |
| payment | account plus the bank's id, or date + amount + text; pending becomes settled in the same record |

A conversation has at most one open next step and one draft. His own edits always stay. "Remove me" is kept for good and blocks drafts.

## Turning one off
It pauses at once; the others go on; what it brought stays with its date. When the last part of a Google account is off, Google is told to end the access.
Reading runs hourly while Olympus is running. Asleep or closed: nothing runs, then one catch-up.

## Limits
- Nothing sends, posts, invites, pays or writes to a service. Replies, events and posts end as a draft or a file.
- First Gmail read: 30 days of the main inbox and sent mail, at most 300 each, headers and Google's preview only.
- Calendars cover 30 days back to 180 ahead. Apple stops at 4,000 events.
- Repeat rules by hour, week number or day of the year are not read; the import says which event.
- Reminders ticked off in Olympus stay open on the phone.

## Proof
- Real: weather, GitHub, Kalshi, the board (2026-12-29, build computer). In Claude the same day: Gmail answered; Google Calendar and Drive did not connect.
- Samples only: every Google and Apple adapter, sign-in, sign-out, imports, social. The Mac scripts are checked for valid code but **have not run on a Mac**; the Keychain and Credential Manager code has not run on a real one.
- `python3 -m unittest tests.test_core_accounts` · `node tests/test_core_connections.cjs`

## Rules read on the official pages, 2026-12-29
[Desktop sign-in](https://developers.google.com/identity/protocols/oauth2/native-app) · [Personal and Testing projects](https://support.google.com/cloud/answer/15549945) · [Calendar sync](https://developers.google.com/workspace/calendar/api/guides/sync) · [Gmail sync](https://developers.google.com/workspace/gmail/api/guides/sync) · [Gmail scopes](https://developers.google.com/workspace/gmail/api/auth/scopes) · [Drive scopes](https://developers.google.com/workspace/drive/api/guides/api-specific-auth) · [Contacts](https://developers.google.com/people/v1/contacts) · [Apple calendar access](https://developer.apple.com/documentation/technotes/tn3153-adopting-api-changes-for-eventkit-in-ios-macos-and-watchos) · [Windows credentials](https://learn.microsoft.com/en-us/windows/win32/api/wincred/ns-wincred-credentialw) · [Instagram posting](https://developers.facebook.com/docs/instagram-platform/content-publishing) · [LinkedIn posts](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api) · [X prices](https://docs.x.com/x-api/getting-started/pricing) · [TikTok posting](https://developers.tiktok.com/doc/content-posting-api-get-started) · [YouTube uploads](https://developers.google.com/youtube/v3/revision_history) (new apps are no longer limited to private videos) · [Weather terms](https://open-meteo.com/en/terms)
