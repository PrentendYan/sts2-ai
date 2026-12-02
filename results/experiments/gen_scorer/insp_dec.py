# -*- coding: utf-8 -*-
import glob, json, sys
from collections import Counter, defaultdict
O = "/pool_work/gen_solver/out/t3arm"
for arm in ("policy", "scorer_value", "scorer_imit"):
    st = defaultdict(Counter); bad = 0; nchk = 0; ex = []
    for p in glob.glob(O + "/" + arm + "/w*_decisions_0*.jsonl"):
        for l in open(p):
            d = json.loads(l)
            c = d["candidates"][d["chosen"]]
            st[d["kind"]][c.get("opt") if c["action"] != "choose_option" else "opt"] += 1
            if d["kind"] == "card_reward" and d["chosen"] != d["policy_pick"]:
                st["cr_diff"]["diff"] += 1
            if d.get("draft_by") == "scorer":
                sc = [x for x in d["scorer"] if "k" in x]
                key = "imitation" if arm == "scorer_imit" and d["kind"] != "event" else "score"
                best = max(sc, key=lambda x: x[key])["k"]
                nchk += 1; bad += best != d["chosen"]
                if d["kind"] == "event" and len(ex) < 6:
                    ex.append((d.get("event_name"), d["act"], d["floor"], d["visible"]["hp"], d["visible"]["max_hp"], [(x.get("text_key"), s.get("score")) for x, s in zip(d["candidates"], sc)], d["chosen"], d["policy_pick"]))
    print("==", arm, "argmax mismatches", bad, "/", nchk)
    for k, v in st.items():
        print("  ", k, dict(v))
    for e in ex:
        print("   ev", e)
