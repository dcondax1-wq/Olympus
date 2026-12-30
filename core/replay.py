"""Play one kept mistake again, in an empty home of its own, against this copy of Olympus or another one.
  python3 replay.py CASE.json [folder of the copy]   -> one line of JSON {ok, wrong: [what is not as it should be], steps: [what each step said]}
A case = {title, failure, records: [{ref, kind, data, key, client}], files: {"import/list.csv": text}, steps: [{tool, args}], expect: [...]}
  expect: {"step": 0, "ok": true} · {"kind": "lead", "count": 1, "where": {field: value}} · {"step": 0, "field": "n", "is": 3}
It runs as its own program, so his records are never touched, and without a network. Standard library only."""
import json, os, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parents[1]


def play(case, root=HERE, wait=60):
    """from the running core: the case against the copy in `root` -> {ok, wrong, steps} or {ok: None, why}"""
    if os.environ.get("OLYMPUS_PHONE"): return {"ok": None, "why": "that needs the Mac: a phone cannot start a second program"}
    root = pathlib.Path(root)
    if not (root / "core/store.py").is_file(): return {"ok": None, "why": "there is no other version on this computer"}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        f = pathlib.Path(t) / "case.json"; f.write_text(json.dumps(case), encoding="utf-8"); (pathlib.Path(t) / "home").mkdir(); env = {k: v for k, v in os.environ.items() if k not in ("OLYMPUS_HOME", "PYTHONPATH")}
        try: r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), str(f), str(root)], cwd=t, env={**env, "OLYMPUS_HOME": str(pathlib.Path(t) / "home"), "OLYMPUS_TEST": "1", "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True, text=True, timeout=wait)
        except (OSError, subprocess.TimeoutExpired) as e: return {"ok": None, "why": f"it did not come to an end ({type(e).__name__})"}
        try: return json.loads(r.stdout.strip().split("\n")[-1])
        except (ValueError, IndexError): return {"ok": None, "why": ((r.stderr or "").strip().split("\n") or ["no words"])[-1][:200] or "it said nothing"}


def main(file, root):
    sys.path[0] = str(root); import socket
    def no(*a, **k): raise OSError("no network in a replay")
    socket.create_connection = no; socket.socket.connect = no
    case = json.loads(pathlib.Path(file).read_text(encoding="utf-8")); home = pathlib.Path(os.environ["OLYMPUS_HOME"]); ids, out, wrong = {}, [], []
    from core import store, tools
    tools.load()
    def put(v): return {k: put(x) for k, x in v.items()} if isinstance(v, dict) else [put(x) for x in v] if isinstance(v, list) else ids.get(v[1:], v) if isinstance(v, str) and v.startswith("@") else v
    for p, text in (case.get("files") or {}).items():
        f = home / p
        if home.resolve() not in f.resolve().parents: raise SystemExit("a file outside its home")
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text, encoding="utf-8")
    for r in case.get("records") or []: ids[r["ref"]] = store.put(r["kind"], put(r["data"]), key=r.get("key") or r["ref"], client=r.get("client") or "", by="owner", source="replay")["id"]
    for s in case["steps"]: out.append(tools.call(s["tool"], put(s["args"]), s.get("agent") or "jarvis"))
    for e in case["expect"]:
        if "kind" in e:
            n = len([r for r in store.find(e["kind"], limit=10000) if all(str(r.get(k)).lower() == str(v).lower() for k, v in (e.get("where") or {}).items())])
            if n != e["count"]: wrong.append(f"{n} records of the kind {e['kind']} instead of {e['count']}")
        else:
            r = out[e["step"]]
            if "ok" in e and bool(r.get("ok")) != e["ok"]: wrong.append(f"step {e['step'] + 1} {'failed: ' + str(r.get('say'))[:160] if e['ok'] else 'worked, and it should have refused'}")
            if "field" in e and r.get(e["field"]) != e["is"]: wrong.append(f"step {e['step'] + 1} says {e['field']} is {r.get(e['field'])}, not {e['is']}")
    print(json.dumps({"ok": not wrong, "wrong": wrong, "steps": [str(r.get("say"))[:200] for r in out]}))


if __name__ == "__main__": main(sys.argv[1], sys.argv[2] if sys.argv[2:] else HERE)
