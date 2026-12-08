# Lead landing 2026-12-08 ~00:00 ET: the Omega screens are merged on omega (pc). Evidence now names the landed file and its test.
# done = the item's acceptance line is covered by that test; in_progress = built, but part of the acceptance line is not measured yet (named in next).
def L(key, evidence, done, nxt=""):
    o = _by_key()[key]
    o["evidence"] = evidence
    o["status"] = "done" if done else "in_progress"
    o["next"] = "" if done else nxt

W = "tools/web_public/omega/"
L("titan_layout", W + "titan.html + tests/test_omega_trade.py (393 and 375, both modes, 0 page errors)", True)
L("world_poseidon", W + "poseidon.html + tests/test_omega_brain.py (latest day with as-of; no-data waiting state, 0 errors)", True)
L("world_reactor", W + "reactor.html + tests/test_omega_brain.py (last output per job from its own file; old flag)", True)
L("tower_geom", W + "capital.html + tests/test_omega_trade.py", False, "Add the height-ratio check (tower height vs equity progress) to tests/test_omega_trade.py")
L("world_wall", W + "wall.html + tests/test_omega_trade.py", False, "Add a grep check that wall.html holds no literal numbers, then count the tiles")
L("world_prometheus", W + "prometheus.html + tests/test_omega_brain.py", False, "Measure draw calls on tier full and confirm 3D is off on lite")
L("world_genesis", W + "genesis.html + tests/test_omega_brain.py", False, "Genesis maps the Research Hub + atomic tests today; add the INV items from backlog.json")
L("world_midas", W + "midas.html + tests/test_omega_vault.py", False, "Compare every Midas number with business/truth.html on the same money/truth.json")
L("world_athena", W + "athena.html + tests/test_omega_vault.py", False, "Compare the verdict chip counts with the registry file counts in a test")
L("world_equinox", W + "equinox.html + tests/test_omega_vault.py", False, "Check the countdowns against engine/lit.py SESSIONS at 10 sampled times across a DST change")
L("world_briefing", W + "briefing.html + tests/test_omega_vault.py", False, "Match the briefing's open items with the Board to-do list")
L("world_home", "tools/web_public/gate/omega-home.js + tests/test_omega_home.py", False, "Measure LCP on the throttled profile and the art bytes at 430 px")
L("world_gateway", W + "gateway.html + tests/test_omega_home.py", False, "Check that each world link returns 200 on the live site after the publish")
L("devcenter", W + "omega.html + tests/test_omega_home.py", False, "Time the load of backlog.json on the phone profile")
L("ds_modes", W + "kit.js (mode, setMode) + every omega page", False, "Count art requests and running animations in Terminal on each page in a browser test")
for k in ("atomic_sweep", "atomic_displace", "atomic_abstain", "atomic_expire"):
    L(k, "research/atomic/RESULTS.md (round 1, 4 periods, costs in) + tests/test_atomic.py", True)
