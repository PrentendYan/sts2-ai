# -*- coding: utf-8 -*-
"""Rule-aware combat features for obs2 (--obs_rules 1 / STS2_OBS_RULES=1): what the game rules imply about the
current combat turn, computed from the player-visible state only.

Sources (engine state, compact or not): hand cards' `damage_by_target` (per-target per-hit damage with Strength,
Weak and the target's Vulnerable already applied; `repeat` for variable hit counts), `stats` dynamic vars
(`block`, `vulnerablepower`, `weakpower`, `strengthpower`, `cards`, `energy`, `hploss`, `hitcount`), enemy hp /
block / intents / powers, player block and energy. No free-text parsing. Small id tables cover the cards whose
structured vars are named differently (Uppercut / Shockwave "power" = Vulnerable and Weak), X-cost attacks
(cost 0 in the state, hits = energy) and Dismantle (two hits only on a Vulnerable target).

Model of a turn (approximation, ordering effects ignored except "Vulnerable first"): an enemy's effective HP is
hp + block; a hand can deal to it at most the best 0/1-knapsack of attack cards within the current energy using
per-target damage x hits. The "Vulnerable first" variant plays one affordable card that applies Vulnerable to a
not-yet-Vulnerable target first (its own damage unboosted) and boosts the rest by floor(x1.5). Not modelled:
Strength gained this turn, energy / draw gained this turn, potions, enemy powers that change damage taken
(Intangible, Hard to Kill, ...), random-target attacks. The Fool: Shoot cards deal nothing when no arrow is ready
(state "fool".arrows_ready == 0); arrows retrieved or used up within the turn are not modelled.

Other characters (all from visible state; an Ironclad state only changes through the X-cost lines below):
- Turn boundary: an enemy dies before it acts when end-of-turn orb damage (Glass passive on everyone, Lightning
  passive when only one enemy is alive) and then its Poison tick (HP loss, ignores block) finish it. Its kill
  threshold is therefore max(hp + block - poison - orb damage, 0) (0 when poison >= hp), and an enemy whose
  threshold is already 0 does not count toward incoming damage. Poison applied by a card ("poisonpower") counts
  toward that threshold one-for-one in the kill search (and so in the per-enemy best-line values re[1], re[2]; not
  in the per-card damage features).
- Block need: Frost passive block (end of turn) and Osty's HP + block (Die for You: Osty absorbs unblocked attack
  damage) are subtracted.
- Orb evokes by cards: Dualcast (2x) / Multi-Cast (X x) evoke the rightmost orb (orbs[0]); channel cards evoke
  the rightmost orbs when the slots are full. Evoke damage counts when deterministic (Lightning: one enemy alive;
  Glass: all enemies; Dark: the enemy with the lowest HP), Frost evoke counts as the card's block.
- Regent: a card's star cost ("star_cost"; Stardust = all stars) is a second budget of the knapsack searches when a
  playable card has one (stars of the state); playability is the engine's can_play (already star-gated).
- X-cost cards of every character spend all energy (X_COST; adds e.g. Cascade); a card whose shown cost exceeds the
  energy is not playable even when can_play says so (X cards showing a fixed cost), as in actions.legal_actions.

All arrays are zero outside decision == "combat_play", so rows encoded before these features existed (zeros) are
exact for every other decision kind.
"""

from itertools import combinations_with_replacement

import numpy as np

from sts2ai.obs import _num

RULE_KEYS = ["ra", "re", "rg"]
F_RA = 8  # per legal action
F_RE = 16  # per token (enemy tokens: 0-7, hand-card tokens: 8-15)
N_RG = 8  # global

X_COST = frozenset({  # cost 0 in the state; spends all energy
    "WHIRLWIND", "REPEAT_SHOT", "CASCADE", "SKEWER", "MALAISE", "TEMPEST", "MULTI_CAST", "VOLLEY", "ERADICATE",
    "DIRGE", "HEAVENLY_DRILL", "BRACE",
})
STAR_X = frozenset({"STARDUST"})  # spends all stars
EVOKE_SAME = {"DUALCAST": 2, "MULTI_CAST": "x"}  # evoke the rightmost orb n times
CHANNEL = {  # orbs channelled (evoking the rightmost orb when the slots are full)
    "ZAP": 1, "BALL_LIGHTNING": 1, "COLD_SNAP": 1, "COOLHEADED": 1, "DARKNESS": 1, "FUSION": 1, "GLACIER": 2,
    "RAINBOW": 3, "CHILL": "enemies", "TEMPEST": "x", "CHAOS": "repeat",
}
POWER_VULN_WEAK = frozenset({"UPPERCUT", "SHOCKWAVE"})
VULN_MULT = 1.5


def _cid(c):
    return (c.get("id") or "").replace("CARD.", "")


def _vuln(powers):
    return any(
        p.get("name") == "Vulnerable" and _num(p.get("amount")) > 0
        for p in powers or []
    )


def _power(powers, name):
    return sum(_num(p.get("amount")) for p in powers or [] if p.get("name") == name)


def _evoked(cid, c, st, orbs, slots, energy, n_en):
    """Orbs evoked by playing this card (rightmost = orbs[0])."""
    if not orbs:
        return []
    up = 1 if c.get("upgraded") else 0
    n = EVOKE_SAME.get(cid)
    if n is not None:
        return [orbs[0]] * (energy + up if n == "x" else n)
    n = CHANNEL.get(cid)
    if n is None:
        return []
    if n == "x":
        n = energy + up
    elif n == "enemies":
        n = n_en
    elif n == "repeat":
        n = int(_num(st.get("repeat")))
    k = min(len(orbs), len(orbs) + n - slots)
    return orbs[:k] if k > 0 else []


class _Card:
    __slots__ = (
        "idx",
        "cid",
        "cost",
        "playable",
        "aoe",
        "targeted",
        "dmg",
        "hits",
        "vuln",
        "weak",
        "strength",
        "block",
        "cards",
        "energy",
        "hploss",
        "star",
        "extra",
        "pois",
        "key",
    )

    def __init__(self, c, energy, ctx=None):
        st = c.get("stats") or {}
        self.idx = c.get("index")
        self.cid = cid = _cid(c)
        cost = int(_num(c.get("cost")))
        self.cost = energy if cid in X_COST else max(cost, 0)
        # the action space (actions.legal_actions) also drops cards whose shown cost exceeds the energy
        self.playable = bool(c.get("can_play")) and self.cost <= energy and cost <= energy
        self.star = 0
        self.extra = {}  # per-target damage that Vulnerable does not boost (orb evokes)
        self.pois = 0.0
        tt = c.get("target_type")
        self.aoe = tt == "AllEnemies"
        self.targeted = tt == "AnyEnemy"
        self.dmg, self.hits = {}, {}
        hc = int(_num(st.get("hitcount")))
        for d in c.get("damage_by_target") or []:
            t = d.get("target_index")
            if t is None or d.get("damage") is None:
                continue
            self.dmg[t] = max(int(_num(d.get("damage"))), 0)
            if d.get("repeat"):
                self.hits[t] = int(_num(d.get("repeat")))
            elif cid == "DISMANTLE":
                self.hits[t] = 1
            else:
                self.hits[t] = max(hc, 1)
        if cid in POWER_VULN_WEAK:
            self.vuln = self.weak = _num(st.get("power"))
        else:
            self.vuln, self.weak = (
                _num(st.get("vulnerablepower")),
                _num(st.get("weakpower")),
            )
        self.strength = _num(st.get("strengthpower"))
        self.block = _num(st.get("block"))
        self.cards = _num(st.get("cards"))
        self.energy = _num(st.get("energy"))
        self.hploss = _num(st.get("hploss"))
        if ctx is not None:
            self.star = ctx["stars"] if cid in STAR_X else int(_num(c.get("star_cost")))
            self.pois = _num(st.get("poisonpower")) if (self.targeted or self.aoe) else 0.0
            en = ctx["en"]
            for o in _evoked(cid, c, st, ctx["orbs"], ctx["slots"], energy, len(en)):
                typ, ev = o.get("type"), max(_num(o.get("evoke")), 0.0)
                if typ == "Frost":
                    self.block += ev
                    continue
                if typ == "Glass":
                    hit = list(en)
                elif typ == "Lightning":
                    hit = list(en) if len(en) == 1 else []
                elif typ == "Dark":
                    hit = [min(en, key=lambda t: (en[t], t))] if en else []
                else:
                    hit = []
                for t in hit:
                    self.extra[t] = self.extra.get(t, 0) + int(ev)
        self.key = (
            cid,
            bool(c.get("upgraded")),
            self.cost,
            tuple(sorted(self.dmg.items())),
            tuple(sorted(self.hits.items())),
            self.vuln,
            self.star,
            tuple(sorted(self.extra.items())),
            self.pois,
        )

    def hit_total(self, t, vuln_now, vuln_made):
        """Damage this card deals to enemy t (all hits). vuln_made: t became Vulnerable this turn (boost x1.5)."""
        d = self.dmg.get(t)
        x = self.extra.get(t, 0) if self.extra else 0
        if d is None:
            return x
        h = self.hits.get(t, 1)
        if vuln_made and not vuln_now:
            d = int(d * VULN_MULT + 1e-9)
            if self.cid == "DISMANTLE":
                h = 2
        return d * h + x

    def kill_val(self, t, vuln_now, vuln_made):
        """hit_total plus Poison applied to t (it ticks before t acts; counts like damage toward the threshold)."""
        v = self.hit_total(t, vuln_now, vuln_made)
        return v + int(self.pois) if self.pois else v


def _knap(items, cap):
    """Best total value of a 0/1 subset of (cost, value) items with total cost <= cap."""
    if cap < 0:
        return -1
    best = [0] * (cap + 1)
    for cost, val in items:
        if val <= 0:
            continue
        for e in range(cap, cost - 1, -1):
            v = best[e - cost] + val
            if v > best[e]:
                best[e] = v
    return best[cap]


def _knap_s(items, cap, scap):
    """_knap with a second budget: items (cost, value, stars), total stars <= scap."""
    if cap < 0 or scap < 0:
        return -1
    best = [[0] * (scap + 1) for _ in range(cap + 1)]
    for cost, val, star in items:
        if val <= 0 or star > scap:
            continue
        for e in range(cap, cost - 1, -1):
            row, src = best[e], best[e - cost]
            for s in range(scap, star - 1, -1):
                v = src[s - star] + val
                if v > row[s]:
                    row[s] = v
    return best[cap][scap]


def _min_cost_cover_s(items, need, cap, scap):
    """_min_cost_cover with a star budget: items (cost, block, stars)."""
    if need <= 0:
        return 0
    for e in range(cap + 1):
        if _knap_s(items, e, scap) >= need:
            return e
    return cap + 1


def _min_cost_cover(items, need, cap):
    """Smallest energy e <= cap such that a 0/1 subset of (cost, block) items with cost <= e reaches `need`;
    cap + 1 if none does."""
    if need <= 0:
        return 0
    best = [0] * (cap + 1)
    for cost, val in items:
        if val <= 0:
            continue
        for e in range(cap, cost - 1, -1):
            v = best[e - cost] + val
            if v > best[e]:
                best[e] = v
    for e in range(cap + 1):
        if best[e] >= need:
            return e
    return cap + 1


JOINT_NODES = 20000  # search budget of the joint all-enemies kill check (per state)


class _Turn:
    def __init__(self, state):
        self.energy = int(_num(state.get("energy")))
        self.stars = int(_num(state.get("stars")))
        orbs = state.get("orbs") or []
        alive = [e for e in state.get("enemies") or [] if _num(e.get("hp")) > 0]
        eot = 0.0  # end-of-turn orb damage on every enemy (Glass) / on the only enemy (Lightning)
        self.frost = 0.0  # end-of-turn Frost block
        for o in orbs:
            typ, pv = o.get("type"), max(_num(o.get("passive")), 0.0)
            if typ == "Glass" or (typ == "Lightning" and len(alive) == 1):
                eot += pv
            elif typ == "Frost":
                self.frost += pv
        self.enemies = {}
        for e in alive:
            atk = 0.0
            for it in e.get("intents") or []:
                if it.get("type") == "Attack":
                    atk += _num(it.get("total_damage")) or _num(it.get("damage")) * max(
                        _num(it.get("hits")), 1.0
                    )
            hp, ehp = _num(e.get("hp")), _num(e.get("hp")) + _num(e.get("block"))
            pois = _power(e.get("powers"), "Poison")
            self.enemies[e.get("index")] = {
                "ehp": ehp,
                "v": _vuln(e.get("powers")),
                "atk": atk,
                # card damage that kills it before it acts (orb damage at end of turn, then its Poison tick)
                "kt": 0.0 if 0 < hp <= pois else max(ehp - pois - eot, 0.0),
            }
        ctx = {
            "stars": self.stars,
            "orbs": orbs,
            "slots": int(_num(state.get("orb_slots"))),
            "en": {e.get("index"): _num(e.get("hp")) for e in alive},
        }
        self.cards = [_Card(c, self.energy, ctx) for c in state.get("hand") or []]
        fool = state.get("fool")
        if fool is not None and _num(fool.get("arrows_ready")) <= 0:
            # The Fool: a Shoot card with no arrow in the bow skips its attack (ArrowCmd.ShootArrowAtTarget returns
            # before the attack), while the engine's damage_by_target still shows the card's damage.
            for c, raw in zip(self.cards, state.get("hand") or []):
                if "Shoot" in (raw.get("fool_tags") or []):
                    c.dmg, c.hits = {}, {}
                    c.key = c.key[:3] + ((), ()) + c.key[5:]
        self.play = [c for c in self.cards if c.playable]
        self.use_stars = any(c.star > 0 for c in self.play)
        self._cache = {}

    def max_dmg(self, t, cards, cap, made_v, scap=None):
        """(plain, vuln-first) best damage (+ Poison applied) to enemy t from `cards` within energy `cap` (and stars
        `scap`, only when a playable card costs stars); made_v: t already made Vulnerable this turn by an earlier
        play."""
        if scap is None:
            scap = self.stars
        ev = self.enemies[t]["v"]
        boost = made_v and not ev
        if self.use_stars:
            plain = _knap_s([(c.cost, c.kill_val(t, ev, boost), c.star) for c in cards], cap, scap)
        else:
            plain = _knap([(c.cost, c.kill_val(t, ev, boost)) for c in cards], cap)
        best = plain
        if not ev and not made_v:
            for k, v in enumerate(cards):
                if v.vuln > 0 and (v.targeted or v.aoe) and v.cost <= cap and v.star <= scap:
                    if self.use_stars:
                        rest = _knap_s([(c.cost, c.kill_val(t, ev, True), c.star)
                                        for j, c in enumerate(cards) if j != k], cap - v.cost, scap - v.star)
                    else:
                        rest = _knap([(c.cost, c.kill_val(t, ev, True))
                                      for j, c in enumerate(cards) if j != k], cap - v.cost)
                    best = max(best, v.kill_val(t, ev, False) + rest)
        return plain, best

    def joint_kill(self):
        """True / False: can one line kill every alive enemy this turn (Vulnerable-applying cards first, single
        target cards distributed over targets, all-enemy cards hit everyone); None when the search budget ran out."""
        en = self.enemies
        if len(en) <= 1:
            return None
        groups = {}
        for c in self.play:
            if c.dmg or c.vuln > 0 or c.extra or c.pois:
                groups.setdefault(c.key, []).append(c)
        glist = sorted(groups.values(), key=lambda g: (g[0].vuln <= 0, g[0].cost))
        tl = sorted(en)
        v0 = {t: e["v"] for t, e in en.items()}
        budget = [JOINT_NODES]

        def apply(c, u, hp, vm):
            hp[u] -= c.kill_val(u, v0[u], u in vm)
            if c.vuln > 0:
                vm.add(u)

        def rec(gi, energy, stars, hp, vm):
            if all(h <= 0 for h in hp.values()):
                return True
            if gi == len(glist) or budget[0] <= 0:
                return False
            budget[0] -= 1
            g = glist[gi]
            c = g[0]
            for j in range(len(g) + 1):
                if j * c.cost > energy or j * c.star > stars:
                    break
                if j and c.targeted:
                    alive = [u for u in tl if hp[u] > 0]
                    combos = combinations_with_replacement(alive, j)
                else:
                    combos = [()]
                for comb in combos:
                    h2, v2 = dict(hp), set(vm)
                    if c.targeted:
                        for u in comb:
                            apply(c, u, h2, v2)
                    elif c.aoe:
                        for _ in range(j):
                            for u in tl:
                                if h2[u] > 0:
                                    apply(c, u, h2, v2)
                    if rec(gi + 1, energy - j * c.cost, stars - j * c.star, h2, v2):
                        return True
            return False

        ok = rec(0, self.energy, self.stars, {t: e["kt"] for t, e in en.items()}, set())
        return True if ok else (None if budget[0] <= 0 else False)

    def killable_after(self, card, target):
        """Enemies that are dead or still killable (vuln-first knapsack) after playing `card` on `target`
        (card None = end the turn now)."""
        if card is None:
            return 0
        key = (card.key, target if card.targeted else None)
        if key in self._cache:
            return self._cache[key]
        cap = self.energy - card.cost
        scap = self.stars - card.star
        removed = False
        rest = []
        for c in self.play:
            if c is card and not removed:
                removed = True
                continue
            rest.append(c)
        n = 0
        for t, e in self.enemies.items():
            hit_here = card.aoe or (card.targeted and t == target)
            made_v = hit_here and card.vuln > 0 and not e["v"]
            left = e["kt"] - (card.kill_val(t, e["v"], False) if hit_here else 0)
            if left <= 0 or self.max_dmg(t, rest, cap, made_v, scap)[1] >= left:
                n += 1
        self._cache[key] = n
        return n


def encode_rules(state, acts, ref, L, A):
    """ra (A, F_RA), re (L, F_RE), rg (N_RG,). ref: obs2 builder token map (("hand", i) / ("enemy", i) -> token)."""
    ra = np.zeros((A, F_RA), dtype=np.float32)
    re = np.zeros((L, F_RE), dtype=np.float32)
    rg = np.zeros(N_RG, dtype=np.float32)
    if state.get("decision") != "combat_play":
        return {"ra": ra, "re": re, "rg": rg}
    T = _Turn(state)
    en = T.enemies
    kill = {}
    for t, e in en.items():
        plain, vf = T.max_dmg(t, T.play, T.energy, False)
        kill[t] = vf >= e["kt"]
        k = ref.get(("enemy", t))
        if k is not None:
            f = re[k]
            f[0] = e["ehp"] / 100.0
            f[1] = plain / 100.0
            f[2] = vf / 100.0
            f[3] = 1.0 if plain >= e["kt"] else 0.0
            f[4] = 1.0 if kill[t] else 0.0
            f[5] = e["atk"] / 30.0
            f[6] = 1.0 if e["v"] else 0.0
            f[7] = max(e["kt"] - vf, 0.0) / 50.0
    for c in T.cards:
        k = ref.get(("hand", c.idx))
        if k is None:
            continue
        f = re[k]
        f[8] = c.vuln / 3.0
        f[9] = c.weak / 3.0
        f[10] = c.strength / 3.0
        f[11] = c.cards / 3.0
        f[12] = c.energy / 3.0
        f[13] = 1.0 if c.aoe else 0.0
        f[14] = c.hploss / 10.0
        f[15] = max([c.hit_total(t, en[t]["v"], False) for t in en] or [0]) / 30.0
    player = state.get("player") or {}
    blk = _num(player.get("block"))
    incoming = sum(e["atk"] for e in en.values() if e["kt"] > 0)
    osty = state.get("osty") or {}
    absorb = (
        _num(osty.get("hp")) + _num(osty.get("block"))
        if osty.get("alive") and _power(osty.get("powers"), "Die for You") > 0
        else 0.0
    )
    need = max(incoming - blk - T.frost - absorb, 0.0)
    if T.use_stars:
        bitems = [(c.cost, int(c.block), c.star) for c in T.play if c.block > 0]
        mincost = _min_cost_cover_s(bitems, need, T.energy, T.stars)
        bbest = _knap_s(bitems, T.energy, T.stars)
    else:
        bitems = [(c.cost, int(c.block)) for c in T.play if c.block > 0]
        mincost = _min_cost_cover(bitems, need, T.energy)
        bbest = _knap(bitems, T.energy)
    n_kill = sum(kill.values())
    rg[0] = need / 30.0
    rg[1] = min(mincost, 4) / 3.0
    rg[2] = 1.0 if mincost <= T.energy else 0.0
    rg[3] = bbest / 30.0
    rg[4] = n_kill / 3.0
    rg[5] = n_kill / max(len(en), 1)
    rg[6] = sum(en[t]["atk"] for t in en if kill[t]) / 30.0
    joint = T.joint_kill() if n_kill == len(en) else False
    rg[7] = 1.0 if en and n_kill == len(en) and joint is not False else 0.0
    by_idx = {c.idx: c for c in T.cards}
    for j, a in enumerate(acts[:A]):
        name = a["action"]
        if name == "end_turn":
            ra[j, 4] = 0.0
            ra[j, 5] = -n_kill / 3.0
            continue
        if name != "play_card":
            continue
        args = a.get("args") or {}
        c = by_idx.get(args.get("card_index"))
        if c is None:
            continue
        t = args.get("target_index")
        f = ra[j]
        if c.targeted and t in en:
            e = en[t]
            d = c.hit_total(t, e["v"], False)
            f[0] = d / 30.0
            f[1] = 1.0 if d > 0 and d >= e["ehp"] else 0.0
            f[2] = max(e["ehp"] - d, 0.0) / 50.0
            f[3] = 1.0 if kill[t] else 0.0
            f[6] = (c.vuln / 3.0) if not e["v"] else 0.0
        elif c.aoe and en:
            ds = {u: c.hit_total(u, en[u]["v"], False) for u in en}
            f[0] = max(ds.values()) / 30.0
            f[1] = sum(1 for u in en if ds[u] > 0 and ds[u] >= en[u]["ehp"]) / 3.0
            f[2] = min(max(en[u]["ehp"] - ds[u], 0.0) for u in en) / 50.0
            f[6] = (c.vuln / 3.0) if any(not en[u]["v"] for u in en) else 0.0
        after = T.killable_after(c, t)
        f[4] = after / 3.0
        f[5] = (after - n_kill) / 3.0
        f[7] = min(c.block, need) / 30.0
    return {"ra": ra, "re": re, "rg": rg}
