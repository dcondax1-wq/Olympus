# Calling people from JARVIS: what each app really allows

Checked Fri 2027-01-01. Code: `tools/web_public/jarvis/calls/` (the links: `ways.js`), on a computer `core/tools_dial.py`.
No app lets a web page ring a friend without one press in that app or on the system's own question. Only on his Mac or PC can JARVIS make that press, in Discord, when he names the person.
"Opens" = the chat or the call screen with that person is in front. "Asks" = the system shows its own question and he presses Call.

| App | iPhone | Mac | PC | He saves once |
|---|---|---|---|---|
| **Discord** | Opens the chat, he presses the phone [1] | Opens the chat and presses call for him (helper on, choice made) [2] | same as Mac [2] | on a computer only his yes to the chat that opened; on the iPhone the link of the chat |
| **Phone** | Asks, then rings [3] | Asks, rings through the iPhone [4] | Phone Link opens, he presses Dial [5] | the number |
| **FaceTime** | Asks, then rings; voice only works too [6] | Asks, then rings [6] | no; a PC can only join a link [7] | number or Apple mail |
| **Messages** | Opens with the words in, he sends [8] | same | no | the number |
| **WhatsApp** | Opens the chat, he presses the phone; words can be ready [9] | same | same | the number |
| **Telegram** | Opens the chat, name at the top, Call; words can be ready [10] | same | same | name or number |
| **Signal** | Opens the chat, he presses the phone [11] | same | same | the number |
| **Instagram** | Opens the chat, he presses the phone [12] | Opens the profile, Message, phone | same as Mac | the name |
| **Snapchat** | Opens the profile, he presses the phone [13] | Opens Snapchat on the web | same as Mac | the name |
| **Messenger** | Opens the chat, he presses the phone [14] | same | same | the name |
| **Zoom** | Joins that person's room, or starts a new one [15] | same | same | the room's link |
| **Google Meet** | same as Zoom; ringing a person only inside the app [16] | same | same | the room's link |
| **Teams** | Call screen for a work mail, he confirms [17] | same | same | the work mail |

Skype closed on May 5 2025, so it is not in the list.

## Discord: the risk, in plain words
- Discord says any automation of an account can lead to suspension [18], bans self-bots [19], and its terms from Dec 15 2026 name "auto-dialing people" [20]. None of these pages mentions one key pressed for one call he asked for. That is not permission: **it is his choice**, asked once in those words. "Only open the chat" switches it off at any time.
- What JARVIS never does: log in as him, use a token, send a message, call a list, call again by himself, or ring from a mail, a page or an AI's idea.
- Discord has an official way for programs (RPC), but it needs Discord's approval [21]. Not used.

## How the right person is made sure
1. Exactly one person in his book has that name or nickname. If it is only close, he is asked.
2. On the computer the title of the open Discord window has to name that person, before the key and again right before it. Otherwise nobody is rung and he is asked.
   Somebody new is looked up in Discord's own search, and he says once whether the open chat is the right one. Two friends with the very same shown name can only be told apart by the chat's link: paste it once and it is exact.
   Discord's search gets the name only when its field has the focus, so a name never lands in a chat.
3. 911, 112, 999, 988, police and ambulance are never a person of the list: one button to the phone's own keypad, and he presses Call. 900 numbers are refused.
4. A piece of a longer sentence that was a plan, a task or a "don't" rings nobody ("call mom wed 3pm" is for the planner).
5. One sentence = one call. A second sentence while one is running is refused.

## The keys
- Start a call: `Ctrl + '` in Discord's own posts of Nov 2024 [22]; an older help page says `Ctrl + [` [23]. On the Mac it is not settled. If the key does nothing, the button "Start Voice Call" is pressed instead. "Use the other call key" changes it.
- Answer `Cmd/Ctrl + Enter`, decline `Esc`, mute `Cmd/Ctrl + Shift + M`, deafen `Cmd/Ctrl + Shift + D` [22]. There is no hang-up key: the Disconnect button is pressed.

## Not proven (only his own devices can show it)
- How each link behaves from the JARVIS icon on his home screen (most pages describe Safari).
- `discord://` links are not documented by Discord; people collected them [24]. On a computer the https link opens a browser tab [25].
- Words ready in Messages (`&body=`): Apple says the link holds only the number [8]; in practice it works [26].
- Instagram's chat link is written for business accounts [12]. Teams links for free accounts.
- support.discord.com refused to open here: [1] and [23] are from search results, not from the page itself.

## Sources
1. https://support.discord.com/hc/en-us/articles/206346498-Where-can-I-find-my-User-Server-Message-ID and https://discord.com/.well-known/apple-app-site-association
2. no official page: our own steps, `tools/web_public/jarvis/calls/steps.json`
3. https://developer.apple.com/library/archive/featuredarticles/iPhoneURLScheme_Reference/PhoneLinks/PhoneLinks.html
4. https://support.apple.com/en-us/102405
5. https://support.microsoft.com/en-us/windows/apps/make-and-receive-phone-calls-from-your-pc
6. https://developer.apple.com/library/archive/featuredarticles/iPhoneURLScheme_Reference/FacetimeLinks/FacetimeLinks.html
7. https://support.apple.com/en-us/109364
8. https://developer.apple.com/library/archive/featuredarticles/iPhoneURLScheme_Reference/SMSLinks/SMSLinks.html
9. https://faq.whatsapp.com/425247423114725/ ; a link that calls exists only for business numbers: https://developers.facebook.com/documentation/business-messaging/whatsapp/calling/call-button-messages-deep-links/ ; auto-dialing is banned: https://www.whatsapp.com/legal/terms-of-service
10. https://core.telegram.org/api/links
11. https://github.com/signalapp/Signal-Desktop/blob/main/ts/util/signalRoutes.std.ts and https://signal.org/blog/call-links/
12. https://developers.facebook.com/documentation/business-messaging/instagram-messaging/features/ig-me-links ; terms: https://www.facebook.com/help/581066165581870
13. https://help.snapchat.com/hc/en-us/articles/7012277563540 and https://help.snapchat.com/hc/en-us/articles/7121575005332
14. https://developers.facebook.com/docs/messenger-platform/discovery/m-me-links
15. https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0065180 and https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0061776
16. https://support.google.com/a/users/answer/9948896 and https://support.google.com/meet/answer/14160292
17. https://learn.microsoft.com/en-us/microsoftteams/platform/concepts/build-and-test/deep-link-workflow
18. https://discord.com/safety/360044104071-tips-against-spam-and-hacking
19. https://discord.com/guidelines
20. https://discord.com/terms
21. https://docs.discord.com/developers/topics/rpc.md
22. https://discord.com/blog/how-to-navigate-discord-using-only-your-keyboard and https://discord.com/blog/how-to-use-keyboard-shortcuts-on-discord-create-custom-keybinds
23. https://support.discord.com/hc/en-us/articles/225977308--Windows-Discord-Hotkeys
24. https://gist.github.com/ghostrider-05/8f1a0bfc27c7c4509b4ea4e8ce718af0
25. https://github.com/discord/discord-api-docs/discussions/3347
26. https://docs.sendblue.com/guides/imessage-link-button/index.md
