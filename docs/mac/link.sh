#!/bin/bash
# Claude asks GPT on this Mac (docs/os/LINK.md). One pasted line starts it; the same line with "remove" at the end takes it away.
# It puts everything in ~/.olympus/link: the link itself, OpenAI's own Codex program (one tested version, checked) and, if missing, uv for Python.
# The sign-in happens on chatgpt.com in the browser. It asks for no key, buys nothing and starts nothing in the background. Safe to run again.
set -u
REF="${OLY_REF:-pc}"; RAW="https://raw.githubusercontent.com/dcondax1-wq/Olympus/$REF"
BASE="$HOME/.olympus/link"; APP="$BASE/app"; CODEX="$BASE/codex"; PROJECT="$HOME/Olympus"; V="0.180.0"

say()  { printf '\n%s\n' "$*"; }
ok()   { printf '   done: %s\n' "$*"; }
stop() { printf '\nSTOPPED: %s\nNothing was deleted. Send Claude a photo of this window.\n' "$*"; exit 1; }
get()  { mkdir -p "$(dirname "$2")" && curl -fL --retry 3 --connect-timeout 20 -sS -o "$2" "$1"; }

[ "$(uname -s)" = "Darwin" ] || stop "this is for a Mac."
CLAUDE="$(command -v claude)"; for c in "$HOME/.local/bin/claude" "$HOME/.claude/local/claude"; do [ -z "$CLAUDE" ] && [ -x "$c" ] && CLAUDE="$c"; done

if [ "${1:-}" = "remove" ]; then
  [ -n "$CLAUDE" ] && [ -d "$PROJECT" ] && (cd "$PROJECT" && "$CLAUDE" mcp remove -s local olympus-gpt >/dev/null 2>&1)
  rm -rf "$BASE"; say "The GPT link is gone from this Mac. Your ChatGPT sign-in (~/.codex) and the Olympus records stay."; exit 0
fi

TMP="$(mktemp -d "${TMPDIR:-/tmp}/olympus.XXXXXX")" || stop "no room for temporary files."
trap 'rm -rf "$TMP"' EXIT
say "Claude and GPT on this Mac. About 5 minutes. You sign in to ChatGPT once, in the browser."

say "1 of 5  The link"
for f in connector/link.py connector/server.py connector/templates.json connector/pyproject.toml connector/uv.lock core/__init__.py core/store.py core/tools.py; do
  get "$RAW/$f" "$TMP/app/$f" || stop "the link did not download. Is the Mac online?"
done
mkdir -p "$APP" && cp -R "$TMP/app/." "$APP/" || stop "the link could not be saved."
UV="$(command -v uv)"; for u in "$HOME/.local/bin/uv" "$HOME/.olympus/bin/uv"; do [ -z "$UV" ] && [ -x "$u" ] && UV="$u"; done
if [ -z "$UV" ]; then
  get "https://astral.sh/uv/install.sh" "$TMP/uv.sh" && UV_INSTALL_DIR="$HOME/.olympus/bin" UV_NO_MODIFY_PATH=1 sh "$TMP/uv.sh" >/dev/null 2>&1; UV="$HOME/.olympus/bin/uv"
  [ -x "$UV" ] || stop "the Python helper (uv) did not install."
fi
"$UV" sync --quiet --frozen --project "$APP/connector" || stop "the Python parts did not install."
PY="$APP/connector/.venv/bin/python"; ok "the link is on this Mac"

say "2 of 5  OpenAI's Codex program (about 150 MB)"
if [ "$("$CODEX" --version 2>/dev/null)" != "codex-cli $V" ]; then
  arch="x64"; dir="x86_64"; want="d02fed5ece3dce52df303440474dc1a747327a5c7e490541ed13a5652902daa7"
  [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = "1" ] && { arch="arm64"; dir="aarch64"; want="d1aceda1320d5ef95be559d97745e5d3c9034989377f0840efa3bd6b3c5c0e94"; }
  get "https://registry.npmjs.org/@openai/codex/-/codex-$V-darwin-$arch.tgz" "$TMP/codex.tgz" || stop "Codex did not download."
  [ "$(shasum -a 256 "$TMP/codex.tgz" | awk '{print $1}')" = "$want" ] || stop "Codex came in damaged. Run the same line again."
  tar -xzf "$TMP/codex.tgz" -C "$TMP" "package/vendor/$dir-apple-darwin/bin/codex" && mv "$TMP/package/vendor/$dir-apple-darwin/bin/codex" "$CODEX" && chmod 755 "$CODEX" || stop "Codex could not be saved."
  [ "$("$CODEX" --version 2>/dev/null)" = "codex-cli $V" ] || stop "Codex does not start on this Mac."
fi
ok "Codex $V"

say "3 of 5  Your ChatGPT sign-in"
signed() { "$CODEX" login status 2>&1; }
case "$(signed)" in
  *"using ChatGPT"*) ;;
  *"API key"*) stop "Codex on this Mac uses a paid API key. To use your ChatGPT plan instead, paste: $CODEX logout   and then run the same line again." ;;
  *) echo "   A ChatGPT page opens in your browser. Sign in, then come back to this window."
     "$CODEX" login || stop "the ChatGPT sign-in did not finish. Run the same line again."
     case "$(signed)" in *"using ChatGPT"*) ;; *) stop "ChatGPT did not confirm the sign-in. Run the same line again." ;; esac ;;
esac
ok "signed in to ChatGPT. Questions count toward your ChatGPT plan, nothing extra is charged"

say "4 of 5  Telling Claude about it"
ref="$("$PY" -c 'import secrets; print(secrets.token_hex(5))')"
if [ -n "$CLAUDE" ]; then
  mkdir -p "$PROJECT" && cd "$PROJECT" || stop "the folder $PROJECT could not be made."
  "$CLAUDE" mcp remove -s local olympus-gpt >/dev/null 2>&1
  "$CLAUDE" mcp add -s local olympus-gpt -- "$PY" "$APP/connector/server.py" >/dev/null || stop "Claude Code did not accept the link."
  ok "Claude Code has it in the folder $PROJECT"
else
  echo "   Claude Code is not on this Mac, so Claude cannot use the link yet. GPT itself is tested next."
fi

say "5 of 5  One real question, there and back (up to 3 minutes)"
if [ -n "$CLAUDE" ]; then
  "$CLAUDE" -p "Call the olympus-gpt tool review_work once with reference \"$ref\", goal \"Flag claims the facts do not support and propose a defensible rewrite.\", draft \"We guarantee 40% more bookings in two weeks.\", facts [\"We built a booking form. No performance study exists.\"]. Then write your own corrected sentence, without the guarantee." \
    --allowedTools "mcp__olympus-gpt__review_work" --no-session-persistence </dev/null > "$TMP/claude.txt" 2>&1
  if "$PY" "$APP/connector/link.py" export | "$PY" -c 'import json,sys; sys.exit(not any(j["via"]=="mcp" and j["route"]=="codex" and j["state"]=="done" and j["result"]["reference"]==sys.argv[1] for j in json.load(sys.stdin)))' "$ref"; then
    say "IT WORKS: Claude asked GPT and the right answer came back (check word $ref)."; echo "Claude's corrected sentence:"; tail -n 12 "$TMP/claude.txt"
    say "To use it: open Terminal, paste   cd ~/Olympus && claude   and write: Ask GPT to review this: ..."; exit 0
  fi
  echo "   Claude did not get through. Its last words:"; tail -n 4 "$TMP/claude.txt"; echo "   Testing GPT without Claude."
fi
if "$PY" "$APP/connector/link.py" smoke > "$TMP/smoke.txt" 2>&1; then
  say "HALF WORKS: GPT answers on this Mac, but Claude has not asked it yet."
  [ -n "$CLAUDE" ] && echo "Next: paste   cd ~/Olympus && claude   sign in if it asks, then run the same line again." || echo "Next: install Claude Code from claude.com/claude-code, then run the same line again."
else say "NOT YET: $(tail -n 1 "$TMP/smoke.txt")"; fi
exit 1
