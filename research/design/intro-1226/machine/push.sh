#!/bin/bash
# bash push.sh "message"   commit and push this folder only
cd "$(git rev-parse --show-toplevel)" && git add research/design/intro-1226/machine && git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit -q -m "$1" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01EwJ4kTBPkggbHM8BUvBLfF" && git push -q https://github.com/dcondax1-wq/Olympus HEAD:refs/heads/night-1226-i-machine && git log --oneline | head -1
