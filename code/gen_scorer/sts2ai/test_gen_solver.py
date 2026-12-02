# -*- coding: utf-8 -*-
"""Offline tests of the generator helpers (no engine): python -m sts2ai.test_gen_solver"""

import json
import os
import tempfile
from collections import Counter

from sts2ai import gen_decisions as G
from sts2ai.fight_log import FightTracker


def test_acc_seeds_refused():
    for p in ("acc", "ACC", "acc_x"):
        try:
            G.check_seed_prefix(p, 0)
        except SystemExit:
            pass
        else:
            raise AssertionError(p)
        G.check_seed_prefix(p, 1)
    for p in ("gen", "accel", "x_acc"):
        G.check_seed_prefix(p, 0)


def test_asc_mix_and_rotation():
    mix = G.parse_asc_mix("10:0.7,5:0.2,0:0.1")
    chars = ["Ironclad", "Silent", "Defect"]
    ts = [G.task_for(i, "gen", chars, mix, 0) for i in range(3000)]
    asc = Counter(t[2] for t in ts)
    assert abs(asc[10] / 3000 - 0.7) < 0.04 and abs(asc[5] / 3000 - 0.2) < 0.04, asc
    assert Counter(t[0] for t in ts) == {c: 1000 for c in chars}
    assert ts[7][1] == "gen_0000007" and ts[7][3] == "gen_0000007_Silent_A%d" % ts[7][2]
    assert ts == [
        G.task_for(i, "gen", chars, mix, 0) for i in range(3000)
    ]  # deterministic per index
    assert G.task_for(5, "gen", chars, None, 3)[2] == 3


def test_char_weights():
    cm = G.parse_char_weights("Ironclad:1,Silent:1,Defect:1,Regent:1,Necrobinder:1,Fool:2")
    ts = [G.task_for(i, "gen", ["x"], None, 0, cm) for i in range(7000)]
    c = Counter(t[0] for t in ts)
    assert abs(c["Fool"] / 7000 - 2 / 7) < 0.02 and abs(c["Silent"] / 7000 - 1 / 7) < 0.015, c
    assert ts[3][3].startswith("gen_0000003_%s_A0" % ts[3][0])


def test_event_options_all():
    from sts2ai import decision_log as DL

    st = {"decision": "event_choice", "context": {"act": 1, "floor": 5, "room_type": "Event"},
          "options": [{"index": 0, "text_key": "E.pages.A.options.X", "title": "Gain {Gold} gold"},
                      {"index": 1, "text_key": "E.pages.A.options.Y", "title": "Y", "is_locked": True},
                      {"index": 2, "text_key": "TRIAL.pages.REJECT.options.DOUBLE_DOWN", "title": "Z"}]}
    o = DL.event_options(st)
    assert [x["text_key"] for x in o] == [x["text_key"] for x in st["options"]]
    assert [x["offered"] for x in o] == [True, False, False] and o[0]["title"] == "Gain {Gold} gold"


def test_shards_and_resume():
    d = tempfile.mkdtemp()
    w = G.ShardWriter(d, 1, 2)
    for i in range(5):
        rr = {"idx": i, "run_id": "r%d" % i, "abnormal": i == 3}
        w.write(rr, [{"run_id": "r%d" % i}])
    w.close()
    names = sorted(os.listdir(d))
    assert names == [
        "w001_decisions_0000.jsonl",
        "w001_decisions_0001.jsonl",
        "w001_decisions_abnormal.jsonl",
        "w001_runs_0000.jsonl",
        "w001_runs_0001.jsonl",
        "w001_runs_abnormal.jsonl",
    ], names
    with open(os.path.join(d, "w001_runs_0001.jsonl"), "a") as f:
        f.write('{"idx": 9')  # torn line
    assert G.done_indices(d) == {0, 1, 2, 3, 4}
    w = G.ShardWriter(d, 1, 2)  # restart: new part, never appends after a torn line
    w.write({"idx": 7, "run_id": "r7", "abnormal": False}, [])
    w.close()
    assert os.path.exists(os.path.join(d, "w001_runs_0002.jsonl"))
    assert json.loads(open(os.path.join(d, "w001_runs_0002.jsonl")).read())["idx"] == 7


def _st(dec, act, floor, room, hp=50, enemies=("A",)):
    return {
        "decision": dec,
        "context": {"act": act, "floor": floor, "room_type": room},
        "player": {"hp": hp, "max_hp": 80},
        "enemies": [{"id": e} for e in enemies],
    }


def test_fight_tracker():
    ft = FightTracker()
    ft.on_state(_st("map_select", 1, 1, "Map"))
    ft.on_state(_st("combat_play", 1, 2, "Monster", 50))
    ft.bump("calls", 3)
    ft.on_state(_st("card_select", 1, 2, "Monster", 45))
    ft.on_state(_st("card_reward", 1, 2, "Monster", 40))
    ft.on_state(_st("combat_play", 1, 16, "Boss", 60, ("BOSS1",)))
    ft.on_state(_st("map_select", 2, 1, "Map", 55))
    ft.on_state(_st("combat_play", 3, 16, "Boss", 70))
    ft.on_state(_st("card_reward", 3, 16, "Boss", 30))
    ft.on_state(_st("combat_play", 3, 17, "Boss", 30))
    ft.finish(_st("game_over", 3, 17, "Boss", 0), True, False)
    f = ft.fights
    assert [x["win"] for x in f] == [True, True, True, False]
    assert (
        f[0]["hp_in"] == 50
        and f[0]["hp_out"] == 40
        and f[0]["calls"] == 3
        and f[0]["enemies"] == ["A"]
    )
    assert [x["boss_idx"] for x in f] == [0, 1, 1, 2] and f[-1].get("ended_run")
    s = ft.summary()
    assert (
        s["beat_act1_boss"]
        and not s["beat_act2_boss"]
        and s["beat_act3_boss1"]
        and not s["beat_act3_boss2"]
    )
    assert s["solver"]["calls"] == 3 and s["n_fights"] == 4


def _explorer(eps_map=0.3, eps_rest=0.5, chain=False, seed=1):
    import random

    C = G._make_actor_cls()
    x = object.__new__(C)
    x.eps_map, x.eps_rest, x.rest_chain, x.rr = eps_map, eps_rest, chain, random.Random(seed)
    return x


def test_explore_map_rest():
    sel = [{"action": "select_cards", "args": {"indices": str(i)}} for i in range(4)] + [{"action": "skip_select"}]
    x = _explorer()
    N = 20000
    hits = Counter()
    n_ex = 0
    for _ in range(N):
        e, eps, sup = x._explore_new("map", "map", [{"action": "select_map_node"}] * 3, 3)
        assert eps == 0.3 and sup == [0, 1, 2]
        if e is not None:
            n_ex += 1
            hits[e] += 1
    assert abs(n_ex / N - 0.3) < 0.015 and all(abs(hits[k] / n_ex - 1 / 3) < 0.03 for k in range(3))
    n_ex = 0
    for _ in range(N):
        e, eps, sup = x._explore_new("rest", "rest_site", [{"action": "choose_option"}] * 2, 2)
        n_ex += e is not None
    assert abs(n_ex / N - 0.5) < 0.015
    # smith card selection after a policy-chosen option: own eps, support = the cards (never skip)
    n_ex = 0
    for _ in range(N):
        e, eps, sup = x._explore_new("rest", "rest_card_select", sel, 5)
        assert sup == [0, 1, 2, 3] and eps == 0.5 and e != 4
        n_ex += e is not None
    assert abs(n_ex / N - 0.5) < 0.015
    # after an explored rest option: always a uniform card (eps 1)
    x = _explorer(chain=True)
    picks = Counter()
    for _ in range(N):
        e, eps, sup = x._explore_new("rest", "rest_card_select", sel, 5)
        assert eps == 1.0 and e in sup
        picks[e] += 1
    assert all(abs(picks[k] / N - 0.25) < 0.02 for k in range(4))
    # one candidate only: no exploration step (eps 0)
    x = _explorer()
    assert x._explore_new("rest", "rest_card_select", sel[:1] + sel[4:], 2) == (None, 0.0, [0])


def test_actor_legal_actions_drop_ancient_bypass():
    import sts2ai.ppo as P

    G._make_actor_cls()  # installs the filtered legal_actions used by every actor step
    st = {"decision": "map_select", "context": {"act": 3, "floor": 0, "room_type": "Map"},
          "choices": [{"col": 3, "row": 0, "type": "Ancient"}, {"col": 1, "row": 1, "type": "Monster"}]}
    G.ANCIENT_BLOCK["steps"] = 0
    assert P.legal_actions(st, None) == [{"action": "select_map_node", "args": {"col": 3, "row": 0}}]
    assert G.ANCIENT_BLOCK["steps"] == 1


def test_sim_extract_skips_new_kinds():
    import gzip
    import subprocess
    import sys

    rec5 = {"run_id": "r0", "char": "Ironclad", "asc": 0, "act": 1, "floor": 2, "kind": "card_reward",
            "source": "reward", "engine_decision": "card_reward", "visible": {"deck": [], "relics": []},
            "path": [], "candidates": [{"k": 0, "action": "skip_card_reward", "opt": "skip"}], "probs": [1.0],
            "chosen": 0, "explore": False}
    recm = dict(rec5, kind="map", source="map", engine_decision="map_select",
                candidates=[{"k": 0, "action": "select_map_node", "opt": "map_node", "type": "Monster"}])
    run = {"run_id": "r0", "char": "Ironclad", "asc": 0, "abnormal": False, "idx": 0}
    out = {}
    for name, recs in (("old", [rec5]), ("new", [recm, rec5, dict(recm, kind="rest")])):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "w000_runs_0000.jsonl"), "w") as f:
            f.write(json.dumps(run) + "\n")
        with open(os.path.join(d, "w000_decisions_0000.jsonl"), "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in recs))
        dest = os.path.join(d, "x")
        subprocess.run([sys.executable, "-m", "sts2ai.scorer.sim_extract", "--out_dir", d, "--set", "s",
                        "--machine", "m", "--dest", dest], check=True, capture_output=True)
        out[name] = gzip.open(dest + "_rows.jsonl.gz", "rt").read()
    assert out["old"] == out["new"] and out["old"].count("\n") == 1


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
