# -*- coding: utf-8 -*-
"""Per-fight summary rows for generated runs (gen_decisions --combat solver|policy). Pure helpers, no engine.

FightTracker.on_state() is fed every state the run reaches; a fight opens on the first combat_play of a
Monster / Elite / Boss room and closes when the run leaves that room (won) or ends inside it (lost unless the
run ended in victory). The solver counters on the open fight are bumped by the runner.
"""

from collections import defaultdict

COMBAT_ROOMS = ("Monster", "Elite", "Boss")
COUNTERS = (
    "decisions",
    "calls",
    "searches",
    "search_ms",
    "fail",
    "no_plan",
    "unmappable",
    "exec_err",
    "fallback",
    "time_limited",
)


def _hp(st):
    pl = st.get("player") or {}
    return pl.get("hp"), pl.get("max_hp")


class FightTracker:
    def __init__(self):
        self.fights = []
        self.cur = None
        self.boss_n = defaultdict(int)

    def on_state(self, st):
        d = st.get("decision", "")
        ctx = st.get("context") or {}
        room = ctx.get("room_type")
        key = (ctx.get("act"), ctx.get("floor"))
        inroom = d in ("combat_play", "card_select") and room in COMBAT_ROOMS
        if (
            self.cur is not None
            and (not inroom or key != self.cur["_k"])
            and d != "game_over"
        ):
            self._close(st, True)
        if d == "combat_play" and room in COMBAT_ROOMS and self.cur is None:
            if room == "Boss":
                self.boss_n[ctx.get("act")] += 1
            hp, mhp = _hp(st)
            self.cur = dict(
                _k=key,
                act=ctx.get("act"),
                floor=ctx.get("floor"),
                room=room,
                boss_idx=self.boss_n[ctx.get("act")] if room == "Boss" else 0,
                enemies=[e.get("id") or e.get("name") for e in st.get("enemies") or []][
                    :6
                ],
                hp_in=hp,
                max_hp=mhp,
            )
            self.cur.update({k: 0 for k in COUNTERS})

    def bump(self, key, n=1):
        if self.cur is not None:
            self.cur[key] += n

    def _close(self, st, win):
        c = self.cur
        c.pop("_k")
        c["hp_out"] = _hp(st)[0]
        c["win"] = win
        self.fights.append(c)
        self.cur = None

    def finish(self, st, ok, victory):
        """Run ended (st = last state). A fight still open ends with the run: won only on victory."""
        if self.cur is not None:
            self._close(st, bool(victory) if ok else None)
            self.fights[-1]["ended_run"] = True

    def summary(self):
        """Run-level boss flags and solver totals."""

        def beat(act, idx):
            return any(
                f["room"] == "Boss"
                and f["act"] == act
                and f["boss_idx"] == idx
                and f["win"]
                for f in self.fights
            )

        tot = {k: sum(f[k] for f in self.fights) for k in COUNTERS}
        return {
            "n_fights": len(self.fights),
            "beat_act1_boss": beat(1, 1),
            "beat_act2_boss": beat(2, 1),
            "beat_act3_boss1": beat(3, 1),
            "beat_act3_boss2": beat(3, 2),
            "solver": tot,
        }
