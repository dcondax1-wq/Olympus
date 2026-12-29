"""The client's website in the look of their draft: the same engine his phone uses (tools/web_public/agency/live/sitecore.js), run by node. Nothing is sent."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import tempfile

from agency import HERE, multisite

CLI = os.path.join(HERE, "golive", "cli.mjs")
CHECK = os.path.join(HERE, "golive", "check.cjs")


class Problem(ValueError):
    """a plain reason why the site could not be made"""


def node(what: str, job: dict) -> dict:
    if not shutil.which("node"):
        raise Problem("node is not on this computer: open the client on the phone instead (Agency, From yes to live)")
    fd, p = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(job, f, ensure_ascii=False)
        r = subprocess.run(["node", CLI, what, p], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    finally:
        os.remove(p)
    if r.returncode:
        raise Problem((r.stderr.strip().splitlines() or ["the site maker stopped"])[-1][:300])
    return json.loads(r.stdout)


def wants(raw: dict) -> bool:
    """True when this client said yes to one of our drafts (or changed something on the phone): then that look is the site."""
    return isinstance(raw.get("site"), dict) and bool(raw["site"].get("look"))


def pictures(raw: dict, folder: str) -> tuple:
    """photos (a path, or {src, alt, place}) and the logo next to the client file -> what the page needs + the bytes + notes"""
    out, blobs, notes = [], {}, []
    for i, p in enumerate((raw.get("photos") or [])[:12], 1):
        ph, _, b, n = multisite.load_images({"name": raw.get("name"), "photos": [p]}, folder)
        notes += n
        if ph:
            old = ph[0]["src"]
            src = f"img/photo-{i}{os.path.splitext(old)[1]}"
            blobs[src] = b[old]
            out.append({"src": src, "alt": ph[0]["alt"] if ph[0]["own_alt"] else "", "w": ph[0]["w"], "h": ph[0]["h"], "place": p.get("place", "") if isinstance(p, dict) else ""})
    _, logo, b, n = multisite.load_images({"name": raw.get("name"), "logo": raw.get("logo")}, folder)
    if logo:
        blobs[logo] = b[logo]
    return out, logo, blobs, notes + n


def make(raw: dict, out: str, folder: str = ".", live: bool = False, today: str = "") -> dict:
    """Write the site into `out` (made new each time). Raises Problem in plain words."""
    photos, logo, blobs, notes = pictures(raw, folder)
    if os.path.isdir(out):
        shutil.rmtree(out)
    r = node("site", {"intake": raw, "photos": photos, "logo": logo, "live": live, "today": today or dt.date.today().isoformat(), "out": os.path.abspath(out)})
    if r.get("no_look"):
        raise Problem("we have no draft look for this trade yet, so the twelve-look site maker does it")
    for f, b in blobs.items():
        p = os.path.join(out, *f.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(b)
    return {**r, "notes": notes, "dir": out}


def check(site: str, raw: dict, live: bool, shots: str = "") -> dict:
    """Open every page on a phone, a tablet and a computer. -> {bad: [...], pages, seconds, kb}"""
    r = subprocess.run(["node", CHECK, os.path.abspath(site), json.dumps({"name": raw.get("name"), "phone": "".join(c for c in str(raw.get("phone")) if c.isdigit())[-10:], "live": live, "shots": shots})],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=150)
    if r.returncode:
        raise Problem("the check did not run: " + (r.stderr.strip().splitlines() or ["no reason given"])[-1][:200])
    return json.loads(r.stdout)
