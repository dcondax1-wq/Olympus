"""The stand-in voice (tests/fixtures/humming_voice.js) for the browser tests that are written in Python: hum(context) before the first page.
window.__said = every sentence the page asked JARVIS's voice for. The real voice engine is never loaded by a test."""
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))


def hum(ctx):
    js = "process.stdout.write(require('./fixtures/humming_voice.js').worker({ pace: 0.05, big: false, fail: false }))"
    body = subprocess.run(["node", "-e", js], cwd=HERE, capture_output=True, text=True, timeout=30, check=True).stdout
    ctx.add_init_script("window.__humming = true; window.__said = []; new BroadcastChannel('humming').onmessage = (e) => window.__said.push(e.data);")
    ctx.route(re.compile(r"/voices/.*\.(wasm|pdn|plx3)(\?|$)"), lambda r: r.abort())
    ctx.route(re.compile(r"/voices/lines\.json"), lambda r: r.fulfill(content_type="application/json", body="{}"))
    ctx.route(re.compile(r"/jarvis/say-worker\.js"), lambda r: r.fulfill(content_type="text/javascript", body=body))
