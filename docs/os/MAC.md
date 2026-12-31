# JARVIS on your computers: the one line, claps, waking, files

## Start it (one paste)
**Mac**, in Terminal (about 2 minutes; the same line again = update):
`bash -c "$(curl -fsSL https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/docs/mac/olympus.sh)"`

**PC**, in PowerShell, no admin (it never touches the bot or NinjaTrader):
`irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/desk/core.ps1 | iex`

Then http://127.0.0.1:4870 opens. It starts at login and starts again if it stops. Everything is in `~/.olympus`.
Take it away (your records stay): Mac `bash -c "$(curl -fsSL https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/docs/mac/olympus.sh)" olympus remove` · PC `& ([scriptblock]::Create((irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/desk/core.ps1))) -Remove`

## Two claps: what works when
| The computer is | Two claps in the room | What else wakes it |
|---|---|---|
| **on** (Mac or PC, Olympus running, you turned claps on) | JARVIS opens full screen and says hello; a Mac also sends the wake-up to the PC | "Hey Siri" with the shortcut below |
| **Mac on, PC asleep** | the Mac hears, the PC is woken over the network | say *wake my PC* |
| **Mac on, PC shut down** | the same packet is sent, but it works only if the PC's own BIOS and network card allow it (below) | the power button |
| **Mac asleep or lid closed** | nothing: it does not hear. With the lid closed Apple cuts the microphone in hardware [1] | open it; iPhone, if the Mac answers on the network |
| **everything off** | nothing. A machine that is off cannot hear | the power button |
| **locked** | he speaks; the screen shows JARVIS after you unlock | |

**Turn it on:** tell JARVIS *listen for two claps*, press Yes, then allow the microphone (Mac: "Olympus Helper"). It is off until then. A clap sign stands in the Mac's menu bar while it listens (click it to stop); Windows shows its own microphone sign.
The button under JARVIS is the same switch: on such a computer it turns this listener on and off; elsewhere the page itself listens while it is open. *claps off* closes the microphone, and so does the red stop. The sound is measured in memory, never stored, never sent. The Mac needs Apple's free tools once: `xcode-select --install`.

**How well it hears** (measured 12-29 with `core/mac/clap.py` as shipped):
| Test | Result |
|---|---|
| Pairs built from real recorded claps, echo and noise added (848 pairs the settings were not chosen on) | 74% heard at the first try (84% on the 652 used for choosing). Not heard: clap again, a little firmer |
| 2.7 hours of 49 other sounds, back to back (doors, typing, coughs, dogs, glass, rain) | 4 false wakes: 2 mouse clicks, 1 typing, 1 fire crackle. The settings were chosen on part of these, so expect a little worse |
| 2.2 hours of single spoken words by many people, back to back, never used for choosing | 2 false wakes |
| Applause | none |
Recordings: ESC-50 and Google's mini speech commands; they are not in this repo. Not measured: music from real speakers, your room, your microphone. A false wake opens JARVIS, nothing else. Cost: under 1% of one processor core.

## "Hey JARVIS" and hands on the Mac
| Say | What happens |
|---|---|
| *listen for hey Jarvis*, then Yes | Apple's speech recognition on the Mac itself. A sound wave stands in the menu bar. Only the words after "Hey JARVIS" are used. *stop listening for hey Jarvis* ends it |
| *put Safari and Notes side by side* | both on one screen; an app that is closed is opened first |
| *put Safari on the left*, *make this window full screen*, *hide everything*, *put my windows back* | windows move or go down, never closed |
| *type see you at five in Notes*, *type what I say*, *stop typing* | your words where the cursor stands. No Return, no password field, no terminal, no money or trading window. *type what I say* ends by itself after two quiet minutes. Number words come out as figures |
| *set up my trading desk*, *set up for work* | a first arrangement; move it, say *save this workspace as trading*, and from then on yours opens. It opens screens, nothing trades |
| *lights off*, *movie night*, *lights to 30*, *run the shortcut Morning* | your own shortcut of that name (Lights Off, Movie Night, Lights To ...). The first time he says how to make it |

A yes is never taken from "Hey JARVIS": anybody in the room could say it. Tap it.
A Mac that cannot understand speech by itself says so and stays off; the sound is never sent to anybody. Code: `core/mac/word.swift` (its own small app, "Olympus Ear", so the clap app and its permissions stay as they are), `core/mac/word.py`, `core/tools_macvoice.py`.
**Not seen on a real Mac yet (12-30):** `word.swift` was never compiled, and the window and typing scripts were only checked as valid JavaScript and on a pretend Mac.

## Waking the PC over the network
1. **In the PC's BIOS** turn on *Wake on LAN* (some boards call it *Power on by PCI-E*). In Windows: Device Manager, your network card, Power Management, *Allow this device to wake the computer* and *Only allow a magic packet*.
2. The PC line above ends with *my PC address is ...*. Say that sentence to JARVIS on the Mac, once. The address stays on the Mac.
3. Use a network cable, and let the PC **sleep** instead of shutting down. Microsoft supports waking from sleep; after a normal shutdown with Fast Startup it does not, though some boards can do it by themselves [2].
On the Mac the first try may ask about the *Local Network*: allow it. JARVIS says "sent", never "it is awake": he cannot see that. The trading PC asleep means the bot is asleep too.

## From the iPhone
- **Best: "Hey Siri, wake Jarvis".** In Shortcuts make one called *Wake Jarvis* with the action *Run Script Over SSH*: host = the Mac's name with `.local`, your Mac user name, script `~/.olympus/bin/olympus say wake up jarvis`. On the Mac turn on System Settings, General, Sharing, *Remote Login* [3] for your user only, and add the shortcut's own SSH key instead of a password. Same Wi-Fi, Mac awake.
- **By sound:** Shortcuts does have a *Sound Recognition* automation (choose a sound; Sound Recognition must be on in Settings) [4], and it can run without asking [5]. Apple's page names a doorbell, a siren, a crying baby; it does not promise clapping, and its own custom sounds are meant for alarms, appliances and doorbells [6]. *Vocal Shortcuts* (Settings, Accessibility) learns a word "or another sound of your choosing" [7]; two claps may or may not be accepted. Both are untested here, so do not count on them.

## What JARVIS may touch
- **Folders:** none until you say *approve my Documents folder* and press Yes; *remove the folder Documents* takes it back. Links are followed to their real place first. Never, even inside an approved folder: hidden files, `.env`, keys, passwords, keychains, browser data, Library. The clean-up has its own list of folders.
- **Files:** reads text files, never overwrites one. **Apps:** only what is installed, and never the bot's start and stop icons. **Screen:** one picture when you ask, with the camera sound (PC: a notice), in `~/.olympus/screen`, deleted after two minutes unless you say save; missions cannot do it.
- **Project checks:** six fixed ones, each allowed by you per project and folder. They get none of your keys. No free commands.

## For Claude
`tools_mac.start(stop)` is the one background thread. The Mac gives microphone, screen and network permission to an app with a name, so `core/mac/ears.py` builds `Olympus Helper.app` from `helper.swift` on the Mac; a changed source means a new build and new questions from macOS, so change it rarely. A picture for the brain: tool `screen_look` -> `path`, then `screen_forget`.
The ready-made tarball of this repo holds the whole 2 GB, so `core/mac/fetch.py` loads only `core/ connector/ friday/ agency/os/ docs/os/` and what their `NEEDS.txt` lists name, one fixed version, each file checked. **New code that reads another file: add that file to the NEEDS.txt next to it** (`tests/test_core_install.py` builds an installed copy and says what is missing). Those files are as fresh as the last update; pages come from the live site. Real-machine test: `.github/workflows/mac-core-test.yml` (push to `night-1229-os-mac*`). `docs/mac/desk_find.sh` looks for the source of the installed Olympus Desk app and prints only paths and versions.

## Proven, and what only your own Mac or PC can prove (12-29)
| | A real Mac (macOS 15) and a real Windows, rented test machines | Still to see on yours |
|---|---|---|
| The one line | installs, updates, starts again after a kill, removal keeps the records; all tools load; a simulation, tasks with a time, today, FRIDAY's, EDITH's and the morning report work | start at your next login |
| Numbers | processor, memory, disk, time since start | battery (the test machines have none) |
| Apps and screen | 87 apps found on the Mac, 157 on Windows, one opened; Windows took a real picture; the Mac asks for permission first and says so | the Mac's picture after your Yes |
| Claps | the Mac helper builds, is signed, starts and leaves; no microphone is said plainly | your room, your microphone, macOS's question |
| Waking the PC | the packet leaves a Windows machine; the test Mac had no route for it | your PC really waking (BIOS and network card, above) |
| iPhone | nothing: only Apple's pages were read | the Shortcut on your phone |

[1] https://support.apple.com/guide/security/hardware-microphone-disconnect-secbbd20b00b/web · [2] https://learn.microsoft.com/en-us/troubleshoot/windows-client/setup-upgrade-and-drivers/wake-on-lan-feature · [3] https://support.apple.com/guide/mac-help/allow-a-remote-computer-to-access-your-mac-mchlp1066/mac · [4] https://support.apple.com/en-au/guide/shortcuts/apd932ff833f/ios · [5] https://support.apple.com/guide/shortcuts/apdfbdbd7123/ios · [6] https://support.apple.com/guide/iphone/iphf2dc33312/ios · [7] https://support.apple.com/guide/iphone/use-vocal-shortcuts-iph7f242ea2c/ios
The *Run Script Over SSH* action itself: no Apple page found, taken from general knowledge.
