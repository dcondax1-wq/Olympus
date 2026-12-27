# The 2-minute test (not run on any Mac yet)

Before he starts, Claude (tomorrow): (1) publishes `index.html` privately with the capabilities in its top comment; (2) makes one
task named exactly `Olympus Mac test` on claude.ai/code/routines: this repo, Sonnet, **no connectors**, prompt below.

His 2 minutes: open the link in the Claude app on the MacBook > Share menu > Install as app > open it > **Make it a strip** (allow)
> **Check the agent link** (allow) > type `say hello` > Send > then **Copy report** and paste it to Claude.
Then try: a full-screen app, a second screen, closing the window, Option+Shift+O.

Task prompt:

```
The fired payload block (or the extra message) holds one test job from the owner's own test page, as "job <number>: <words>".
Answer it in two sentences. Do nothing else: no files, no commits, no pushes, no messages, no other tools.
With db_write on the artifact <PAGE_SLUG> set document test/reply to {"job":"<number>","state":"done","text":"<answer>"}.
```
