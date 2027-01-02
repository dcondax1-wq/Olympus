# JARVIS Desk on your MacBook

JARVIS as an app on the Mac: opens apps, files and pages, puts windows side by side, plays music, sees your screen when you ask. About five minutes, once. It never trades, never sends by itself, never types a password.

1. **Update Claude.** Open the Claude app on the MacBook (not the browser). Top menu: Claude > Check for Updates. You need version 6.28899.0 or newer.
2. **Open JARVIS Desk in it.** Paste this link into a chat in the Claude app and click it, or find "JARVIS Desk" among your artifacts:
   `https://claude.ai/artifact/RdNgm5FYDzCzyxifjdnZge`
3. **Install.** Click the name "JARVIS Desk" at the top (or right-click it) > **Install as app** > **Install**. Not in the menu? Look under Details.
4. **Start it and allow it.** Cmd + Space, type JARVIS Desk, Enter. Press **Allow** on each of the five questions: full access to this computer, float over other windows, keyboard shortcuts, notifications, menu bar. No question came? In JARVIS press **Settings** at the top, then **Allow** next to "On this computer".
5. **Two switches of the Mac.** Apple menu > System Settings > Privacy & Security:
   - **Accessibility**: on. Needed for windows side by side, typing and calls.
   - **Screen & System Audio Recording**: on. Needed for "look at my screen".

   The name in the list is JARVIS Desk or Claude; switch on the one you see. If neither is there, say "put Notes and Safari side by side" and "look at my screen" once, then look again. Close JARVIS and open it again after.
6. **Try it.** Press Option + Shift + Space anywhere, then say: "open Spotify, Notes and my downloads". The first time it uses Music, Notes or Calendar the Mac asks "wants to control": press OK (Allow).

## Good to know
- After every new version of JARVIS Desk, Claude asks step 4 again, once. That is normal.
- Said "Don't allow" by mistake? Open JARVIS Desk, click its name in the Mac's menu bar > **Permissions**.
- Keep it in the Dock: right-click its icon > Options > Keep in Dock.
- Take it off: Claude app > File > Apps > JARVIS Desk > Uninstall. The Mac switches you turn off yourself in System Settings.
- Say "what can you do here" for the list.

<!-- Checked 2027-01-02. Official: https://support.claude.com/en/articles/18516354-install-an-artifact-as-an-app (version, menu names, the five questions, "asks again after any update", where to change or remove). From our code: the five permissions and the keys = tools/jarvis_deep/hands/shell.js, "On this computer" = face/sheet.js, the two Mac switches = hands/mac.js, run.js, more.js. Not on the official page, so worded openly: under which name the Mac lists the app. Nobody has seen these steps on his Mac yet. -->
