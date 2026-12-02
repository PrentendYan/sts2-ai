# -*- coding: utf-8 -*-
"""Play runs with the rule bot and save every non-combat decision state the engine emits (reference shapes
for bc_check_ref). Usage: python -m sts2ai.bc_collect_ref <worker_id> <n_runs> <out.jsonl.gz> [ascension] [character]
Engine: $STS2_CLI_ROOT if set, else /sts2_ai/sts2-cli-v2."""
import gzip, json, os, random, sys, time
os.environ.setdefault("STS2_CLI_ROOT", "/sts2_ai/sts2-cli-v2")
os.environ["STS2_V2_STATE"] = "1"
os.environ["STS2_COMPACT_STATE"] = "1"
from sts2ai.env import Sts2Env
from sts2ai.actions import legal_actions
from sts2ai.rulebot import rule_policy
wid, nruns, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
rng = random.Random(1000 + wid)
asc = int(sys.argv[4]) if len(sys.argv) > 4 else 0
char = sys.argv[5] if len(sys.argv) > 5 else "Ironclad"
env = Sts2Env(char, ascension=asc, timeout=60)
tag = "bcref" if char == "Ironclad" else "bcref_" + char.lower()
f = gzip.open(out, "at")
t0 = time.time(); nst = 0
for run in range(nruns):
    try:
        s = env.reset("%s_a%d_%d_%d" % (tag, asc, wid, run))
        for step in range(3000):
            d = s.get("decision")
            if s.get("type") == "error" or d == "game_over" or d is None:
                break
            acts = legal_actions(s, rng)
            if d != "combat_play":
                f.write(json.dumps({"run": "%s_a%d_%d_%d" % (tag, asc, wid, run), "state": s, "acts": acts}) + "\n"); nst += 1
            a = rule_policy(s, rng, acts) if (d == "combat_play" or rng.random() < 0.5) else rng.choice(acts)
            s = env.step(a)
    except Exception as ex:
        print("ERR", run, repr(ex)[:200], flush=True)
        env.close()
    print("RUN", run, "states", nst, "t", round(time.time() - t0), flush=True)
f.close(); env.close()
