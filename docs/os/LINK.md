# Claude asks GPT (the connector)

**On the Mac, paste this one line in Terminal** (about 5 minutes; you sign in to ChatGPT once in the browser):

`bash -c "$(curl -fsSL https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/docs/mac/link.sh)"`

It ends with IT WORKS, HALF WORKS or NOT YET, and the one next step. Take it away again: `bash -c "$(curl -fsSL https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/docs/mac/link.sh)" link remove`

Then open Claude with `cd ~/Olympus && claude` and write, for example:
- *Is GPT connected?*
- *Ask GPT to review this proposal, check its points against the facts, fix the draft and show me both: ...*
- *Use the opportunity template: is this job worth taking? Budget, rules and deadline: ...*

It costs nothing extra: questions use your ChatGPT plan's Codex allowance. When that is used up it says so and stops. It never moves to paid use by itself. It cannot see your ChatGPT chats.

## How it works
Claude Code → `connector/server.py` (MCP over stdio, runs only while Claude is open) → `connector/link.py` → `codex exec` with your ChatGPT sign-in → checked JSON → Claude. JARVIS, FRIDAY and EDITH use the same `link.py` through `core/tools_gpt.py`; there each question waits for your yes, because it leaves the computer.

| Tool | Does |
|---|---|
| `connector_status` | route, installed / signed in / tried / proven end to end, limits, last success |
| `ask_gpt` | an independent answer from the facts given |
| `review_work` | checks a draft, plan or diff; names every claim no fact supports |

Request: `goal`, `facts`, `constraints`, `acceptance`, `draft`, `output`, `template` (plan, engineering, opportunity, botlog, research: `connector/templates.json`), `brief`, `job_id`, `reference`, `retry`. Evidence that points to a fact nobody gave is taken out and shown under `evidence_refused`. A wrong reference or a wrong form is thrown away.

## Limits and safety
- **GPT gets no hands.** `--sandbox read-only` alone still lets it read files, so commands, file viewing, plugins, sub-agents, web and your other MCP servers are switched off too, in an empty folder, with no keys passed on. Proven only for Codex 0.180.0, so any other version is refused. Raise `CODEX_VERSION` only after the attack holds on the new one: `OLYMPUS_REAL_CODEX=/path/to/codex python3 -m unittest tests.test_core_link.RealCodex`.
- If you have your own Codex instructions file (`~/.codex/AGENTS.md`), Codex sends it along with each question. No switch turns that off.
- Keys, emails, phones, card and account numbers and home folder names are blacked out before sending. Names of people and shops are not recognized: leave them out.
- 180 seconds, 40,000 characters, 2 questions at once, 3 calls per job. The same question twice is answered from the log. A call whose end is unknown is never sent again without `retry`.
- Off switch: the Olympus stop, or `python3 ~/.olympus/link/app/connector/link.py off` (`on` brings it back).
- Log: `gpt_job` records in `~/.olympus/core.db`: time, state, size, use, GPT's cleaned answer; never the question. `link.py export`, `link.py forget` (all) or `link.py forget <job>`. A question JARVIS asks you to approve is kept in that approval record, so you can see what you approved.

Settings by hand: `link.py brief shop < notes.txt` shares a project brief by name. The paid route (off): put a key in the Mac's Keychain as `olympus-openai`, then `link.py cap 5 gpt-6.2-sol 2 10` (cap in $, model, $ per million tokens in and out; [prices](https://developers.openai.com/api/docs/pricing), checked 2026-12-29) and `link.py route api`. The most a call can cost is held against the cap before it is sent.

By hand in Claude Code: `claude mcp add -s local olympus-gpt -- <app>/connector/.venv/bin/python <app>/connector/server.py`, after `uv sync --frozen --project <app>/connector`. Claude Desktop instead: the same two paths as `command` and `args` under `mcpServers` → `olympus-gpt` in its config file, then restart it.

## Proven or not (2026-12-29, Linux cloud computer)
| What | State |
|---|---|
| Claude Code 2.1.358 → MCP → **mock** → Claude, random reference checked | worked live |
| The same with the server registered in local scope by `claude mcp add` | worked live |
| Claude Code → MCP → the real Codex 0.180.0 | worked up to "Not signed in to ChatGPT" |
| The real Codex with exactly these switches, against a stand-in for OpenAI's server that tried 5 times to run a command or write a file | all 5 refused; with read-only alone a file was read |
| Missing sign-in, plan used up, bad answer, timeout, duplicate, cancel, restart, blackout, hostile input, spending cap | tests with a made-up `codex` / API |
| The Mac line: first run, second run, lost sign-in, removal | tests on a pretend Mac |
| **A real GPT answer** | **not yet: needs the owner's sign-in** |
| A real Mac; the paid route against OpenAI | not run |

### Transcript, shortened (mock, not GPT)
```
CLAUDE CALLS review_work {"goal": "flag unsupported claims and propose a defensible rewrite", "draft": "We guarantee 40% more bookings in two weeks.",
  "facts": ["We built a booking form. No performance study exists."], "reference": "8713fa2cb8"}
RESULT {"ok": true, "say": "MOCK, not GPT: revise, 1 problem(s).", "reference": "8713fa2cb8", "reference_ok": true, "route": "mock", "model": "mock", "verdict": "revise",
  "opinion": {"answer": "MOCK ANSWER, NOT GPT. 1 claim(s) without support.", "problems": [{"severity": "high", "what": "MOCK: not supported by any fact: We guarantee 40% ..."}]}}
CLAUDE  Reference match: yes. Real GPT or mock: mock. I rejected its fix to "add proof": no study exists, so there is no proof to add.
        Final revision: "We built a booking form. We have not yet studied its effect on bookings, so we make no promises about results."
```

Tests: `python3 -m unittest tests.test_core_link` (`uv sync --project connector` first, else the MCP and Mac parts are skipped).
Docs read before building: [Claude Code MCP](https://code.claude.com/docs/en/mcp), [Codex sign-in](https://developers.openai.com/codex/auth/), [codex exec](https://learn.chatgpt.com/docs/non-interactive-mode), [Responses API](https://developers.openai.com/api/docs/guides/text/).
