# -*- coding: utf-8 -*-
"""After-state features for the simulation-data scorer (sim_extract rows -> model inputs). numpy only.

An after-state = visible state + the candidate's effect, as a set of elements plus scalars:
  element (tok, typ, flag): typ 1 card / 2 relic / 3 potion / 4 option-or-marker;
  flag = 2 * f + upgraded, f 0 = in the state, 1 = added by the candidate, 2 = removed by the candidate,
  3 = card named by the candidate without a known effect (event card_select).
Effects: card reward / shop card -> card added; shop relic / potion -> added, price paid; skip / leave -> marker;
shop remove_card -> one after-state per deck card (that card removed, price paid; training uses the card actually
removed next); remove card_select -> card(s) removed; bundle -> cards added; ancient option -> the relic whose name
equals the option title (else the option's text_key as marker); event option -> its text_key as marker;
event card_select -> marker of the option chosen before + the selected cards (flag 3).
Scalars describe the after-state deck (counts by type, size, upgrades), hp, gold after price, act / floor, asc.

v1c (Featurizer(cross=True)): N_CROSS candidate x deck cross features are appended to the scalars (see _cross):
after-deck type shares, basic Strike / Defend left, the added / removed card's type, same-type count and share in the
deck before, copies already owned, added type x deck type share (3 x 3), added card cost, no-deck-card-change flag, and the run's
solver profile (row["prof"], Low / Medium / High / VeryHigh -> 0 / 1/3 / 2/3 / 1; Medium when absent).

v2 (Featurizer(v2=True)): seven kinds (KINDS7 = KINDS + map / rest). Scalars = N_SCAL + solver tier (profile value as
above, budget ms / 30000; row["prof"] / row["bud"]) + N_ROUTE route features of a map candidate (zeros otherwise) =
N_SCAL2. Map candidate -> marker O:#map_<node type> + its route features (computed by the generator from the visible act
map: longest path rows, number of paths, per node type min / max count on a path, steps to the first one, reachable
count). Rest-site option -> marker O:#rest_<option id>. Rest-site Smith card selection -> the card removed (flag 2) and
its upgraded copy added (flag 1), the after deck holds the upgraded copy. No cross features.
"""

import collections
import math
import re

import numpy as np

CHARS = ("Ironclad", "Silent", "Defect", "Regent", "Necrobinder", "Fool")
KINDS = ("card_reward", "shop", "relic", "remove", "event")
KINDS7 = KINDS + ("map", "rest")
SPECIAL = (
    "<pad>",
    "<unk_card>",
    "<unk_relic>",
    "<unk_potion>",
    "<unk_option>",
    "<unk_boss>",
)
UNK = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5}
L_MAX = 96
N_SCAL = 21
N_CROSS = 30
N_ROUTE = 26
N_SCAL2 = N_SCAL + 2 + N_ROUTE
PROFILES = ("Low", "Medium", "High", "VeryHigh")
TYPES3 = ("Attack", "Skill", "Power")
_BASIC = re.compile(r"^CARD\.(STRIKE|DEFEND)_(IRONCLAD|SILENT|DEFECT|REGENT|NECROBINDER|FOOL)$")
TARGETS = ("b1", "b2", "b3a", "win", "fr")


def prof_val(p):
    return (PROFILES.index(p) if p in PROFILES else 1) / 3.0


def route_vals(rt):
    """c["rt"] (sim_extract) -> N_ROUTE floats: rows / 17, log1p(paths) / log1p(1e6), min / 5, max / 10,
    first / 17 (unreachable -> 1.5), reach / 15 (six node types each)."""
    if not rt:
        return [0.0] * N_ROUTE
    f = lambda x: float(x) if isinstance(x, (int, float)) else 0.0
    out = [f(rt[0]) / 17.0, math.log1p(f(rt[1])) / math.log1p(1e6)]
    out += [f(x) / 5.0 for x in rt[2:8]]
    out += [f(x) / 10.0 for x in rt[8:14]]
    out += [(x / 17.0) if isinstance(x, (int, float)) else 1.5 for x in rt[14:20]]
    out += [f(x) / 15.0 for x in rt[20:26]]
    return out


def char_idx(ch):
    s = str(ch).lower()
    for i, c in enumerate(CHARS):
        if c.lower() == s:
            return i
    return 0


class Vocab:
    def __init__(self, itos=None):
        self.itos = list(itos) if itos else list(SPECIAL)
        self.stoi = {t: i for i, t in enumerate(self.itos)}

    @classmethod
    def build(cls, counter, min_count):
        return cls(
            list(SPECIAL) + sorted(t for t, n in counter.items() if n >= min_count)
        )

    def get(self, tok, typ):
        i = self.stoi.get(tok)
        return UNK[typ] if i is None else i

    def has(self, tok):
        return tok in self.stoi


def card_id(c, names):
    """[id-or-NAME:x, upg, type, cost] -> engine card id (shop cards carry only a name)."""
    cid = c[0]
    if cid and cid.startswith("NAME:"):
        nm = cid[5:]
        cid = names.get(nm) or (("CARD." + nm[:-6]) if nm.endswith(".title") else nm)
    return cid


def item_key(row, cand, names):
    """Identity of a candidate for pick-rate statistics (control b)."""
    a = cand["a"]
    if a in ("select_card_reward", "buy_card"):
        c = cand["card"]
        return a + "|" + str(card_id(c, names)) + ("+" if c[1] else "")
    if a in ("buy_relic", "buy_potion"):
        return a + "|" + str(cand.get("n"))
    if a == "choose_option":
        return "opt|" + str(cand.get("tk"))
    if a in ("select_cards", "select_bundle"):
        return (
            a
            + "|"
            + ",".join(
                sorted(
                    str(card_id(c, names)) + ("+" if c[1] else "")
                    for c in cand.get("cards") or []
                )
            )
        )
    return a


def tokens_of_row(row, names):
    """Token strings (for the vocabulary) in a row: state + all candidates."""
    out = ["C:" + str(card_id(c, names)) for c in row["deck"]]
    out += ["R:" + str(r) for r in row["rel"]]
    out += ["P:" + str(p) for p in row["pot"]]
    if row.get("boss"):
        out.append("B:" + row["boss"])
    for c in row["c"]:
        a = c["a"]
        if "card" in c:
            out.append("C:" + str(card_id(c["card"], names)))
        for x in c.get("cards") or []:
            out.append("C:" + str(card_id(x, names)))
        if a == "buy_relic":
            out.append("R:" + str(c.get("n")))
        elif a == "buy_potion":
            out.append("P:" + str(c.get("n")))
        elif a == "select_map_node":
            out.append("O:#map_" + str(c.get("t")))
        elif a == "choose_option" and "oid" in c:
            out.append("O:#rest_" + str(c.get("oid")))
        elif a == "choose_option":
            out.append("O:" + str(c.get("tk")))
            if row["k"] == "relic" and c.get("ti"):
                out.append("R:" + str(c["ti"]))
        if row.get("ptk") and a == "select_cards" and row["k"] == "event":
            out.append("O:" + str(row["ptk"]))
    out += ["O:#" + m for m in ("skip", "leave", "remove_svc", "other")]
    return out


class Featurizer:
    def __init__(self, vocab, names, cross=False, v2=False):
        self.v = vocab
        self.names = names
        self.cross = cross
        self.v2 = v2
        assert not (cross and v2)

    def _basic(self, c):
        m = _BASIC.match(str(card_id(c, self.names)))
        return m.group(1) if m else None

    def _cross(self, row, after, added, removed):
        """N_CROSS candidate x deck features (deck before = row["deck"], after = after-state deck)."""
        before = row["deck"]
        n_a = max(len(after), 1)
        ta = collections.Counter(str(c[2]) for c in after)
        tb = collections.Counter(str(c[2]) for c in before)
        n_b = max(len(before), 1)
        bas = collections.Counter(self._basic(c) for c in after)

        def onehot(cards):
            v = [0.0] * 4
            for c in cards:
                t = str(c[2])
                v[TYPES3.index(t) if t in TYPES3 else 3] += 1.0
            return v

        add1, rm1 = onehot(added), onehot(removed)
        same_n = same_s = own = cost = 0.0
        if added:
            ids_b = collections.Counter(card_id(c, self.names) for c in before)
            same_n = sum(tb[str(c[2])] for c in added) / len(added)
            same_s = same_n / n_b
            own = sum(ids_b[card_id(c, self.names)] for c in added) / len(added)
            cs = [c[3] for c in added if isinstance(c[3], (int, float)) and c[3] >= 0]
            cost = (sum(cs) / len(cs)) if cs else 0.0
        share_b = [tb[t] / n_b for t in TYPES3]
        outer = [min(add1[i], 1.0) * share_b[j] for i in range(3) for j in range(3)]
        return (
            [ta[t] / n_a for t in TYPES3]
            + [(bas["STRIKE"] + bas["DEFEND"]) / n_a, bas["STRIKE"] / 5.0, bas["DEFEND"] / 5.0]
            + add1
            + rm1
            + [same_n / 15.0, same_s, own / 3.0]
            + [float(any(self._basic(c) for c in removed))]
            + outer
            + [cost / 3.0, float(not added and not removed), prof_val(row.get("prof"))]
        )

    def _sc(self, row, deck, n_rel, n_pot, price, added=(), removed=(), route=None):
        sc = self._scalars(row, deck, n_rel, n_pot, price)
        if self.v2:
            sc = sc + [prof_val(row.get("prof")), float(row.get("bud") or 3000) / 30000.0] + route_vals(route)
        if self.cross:
            sc = sc + self._cross(row, deck, list(added), list(removed))
        return sc

    def _card_el(self, c, f):
        return (
            self.v.get("C:" + str(card_id(c, self.names)), 1),
            1,
            2 * f + int(bool(c[1])),
        )

    def base(self, row):
        """(state elements, deck card list) of the row's visible state."""
        els = [self._card_el(c, 0) for c in row["deck"]]
        els += [(self.v.get("R:" + str(r), 2), 2, 0) for r in row["rel"]]
        els += [(self.v.get("P:" + str(p), 3), 3, 0) for p in row["pot"]]
        return els

    def _scalars(self, row, deck, n_rel, n_pot, price):
        cnt = collections.Counter(str(c[2]) for c in deck)
        n = len(deck)
        costs = [c[3] for c in deck if isinstance(c[3], (int, float)) and c[3] >= 0]
        hp, mhp = float(row.get("hp") or 0), float(row.get("mhp") or 1)
        g = float(row.get("g") or 0) - price
        return [
            (row.get("a") or 0) / 10.0,
            (row.get("act") or 1) / 3.0,
            (row.get("fl") or 0) / 17.0,
            (row.get("pl") or 0) / 55.0,
            hp / max(mhp, 1.0),
            hp / 100.0,
            mhp / 100.0,
            g / 300.0,
            n / 30.0,
            cnt["Attack"] / 15.0,
            cnt["Skill"] / 15.0,
            cnt["Power"] / 8.0,
            cnt["Curse"] / 3.0,
            cnt["Status"] / 3.0,
            sum(c[1] for c in deck) / 10.0,
            (sum(costs) / len(costs)) if costs else 0.0,
            n_rel / 15.0,
            n_pot / 3.0,
            price / 200.0,
            cnt["Attack"] / max(n, 1),
            math.log1p(max(g, 0.0)) / 6.0,
        ]

    def _remove(self, deck, cards):
        deck = list(deck)
        for x in cards:
            xid = card_id(x, self.names)
            for j, c in enumerate(deck):
                if card_id(c, self.names) == xid and int(bool(c[1])) == int(bool(x[1])):
                    del deck[j]
                    break
            else:
                for j, c in enumerate(deck):
                    if card_id(c, self.names) == xid:
                        del deck[j]
                        break
        return deck

    def _assemble(self, row, deck, extra_front, rel, pot):
        els = list(extra_front)
        els += [self._card_el(c, 0) for c in deck]
        els += [(self.v.get("R:" + str(r), 2), 2, 0) for r in rel]
        els += [(self.v.get("P:" + str(p), 3), 3, 0) for p in pot]
        return els[:L_MAX]

    def after(self, row, ci, removal=None):
        """List of (elements, scalars) after-states for candidate ci (several for shop remove_card unless removal
        names the removed cards)."""
        c = row["c"][ci]
        a = c["a"]
        deck, rel, pot = row["deck"], list(row["rel"]), list(row["pot"])
        price = float(c.get("p") or 0)
        mk = lambda m: (self.v.get("O:#" + m, 4), 4, 2)
        if a in ("select_card_reward", "buy_card"):
            cd = c["card"]
            front = [self._card_el(cd, 1)]
            d2 = deck + [cd]
            return [
                (
                    self._assemble(row, d2, front, rel, pot),
                    self._sc(row, d2, len(rel), len(pot), price, added=[cd]),
                )
            ]
        if a == "buy_relic":
            front = [(self.v.get("R:" + str(c.get("n")), 2), 2, 2)]
            return [
                (
                    self._assemble(row, deck, front, rel, pot),
                    self._sc(row, deck, len(rel) + 1, len(pot), price),
                )
            ]
        if a == "buy_potion":
            front = [(self.v.get("P:" + str(c.get("n")), 3), 3, 2)]
            return [
                (
                    self._assemble(row, deck, front, rel, pot),
                    self._sc(row, deck, len(rel), len(pot) + 1, price),
                )
            ]
        if a == "skip_card_reward" or a == "skip_select":
            return [
                (
                    self._assemble(row, deck, [mk("skip")], rel, pot),
                    self._sc(row, deck, len(rel), len(pot), 0.0),
                )
            ]
        if a == "leave_room":
            return [
                (
                    self._assemble(row, deck, [mk("leave")], rel, pot),
                    self._sc(row, deck, len(rel), len(pot), 0.0),
                )
            ]
        if a == "remove_card":
            opts = [removal] if removal is not None else [[x] for x in deck]
            outs = []
            for rm in opts:
                d2 = self._remove(deck, rm)
                front = [mk("remove_svc")] + [self._card_el(x, 2) for x in rm]
                outs.append(
                    (
                        self._assemble(row, d2, front, rel, pot),
                        self._sc(row, d2, len(rel), len(pot), price, removed=rm),
                    )
                )
            return outs
        if a == "select_bundle":
            cards = c.get("cards") or []
            d2 = deck + cards
            front = [self._card_el(x, 1) for x in cards]
            return [
                (
                    self._assemble(row, d2, front, rel, pot),
                    self._sc(row, d2, len(rel), len(pot), 0.0, added=cards),
                )
            ]
        if a == "select_map_node":
            return [
                (
                    self._assemble(row, deck, [mk("map_" + str(c.get("t")))], rel, pot),
                    self._sc(row, deck, len(rel), len(pot), 0.0, route=c.get("rt")),
                )
            ]
        if a == "choose_option" and "oid" in c:
            return [
                (
                    self._assemble(row, deck, [mk("rest_" + str(c.get("oid")))], rel, pot),
                    self._sc(row, deck, len(rel), len(pot), 0.0),
                )
            ]
        if a == "select_cards":
            cards = c.get("cards") or []
            if row["k"] == "rest":
                up = [[x[0], 1, x[2], x[3]] for x in cards]
                d2 = self._remove(deck, cards) + up
                front = [self._card_el(x, 2) for x in cards] + [self._card_el(x, 1) for x in up]
                return [
                    (
                        self._assemble(row, d2, front, rel, pot),
                        self._sc(row, d2, len(rel), len(pot), 0.0, added=up, removed=cards),
                    )
                ]
            if row["k"] == "remove":
                d2 = self._remove(deck, cards)
                front = [self._card_el(x, 2) for x in cards]
                return [
                    (
                        self._assemble(row, d2, front, rel, pot),
                        self._sc(row, d2, len(rel), len(pot), 0.0, removed=cards),
                    )
                ]
            front = [(self.v.get("O:" + str(row.get("ptk")), 4), 4, 6)] + [
                self._card_el(x, 3) for x in cards
            ]
            return [
                (
                    self._assemble(row, deck, front, rel, pot),
                    self._sc(row, deck, len(rel), len(pot), 0.0),
                )
            ]
        if a == "choose_option":
            ti = c.get("ti")
            if row["k"] == "relic" and ti and self.v.has("R:" + str(ti)):
                front = [
                    (self.v.get("R:" + str(ti), 2), 2, 2),
                    (self.v.get("O:" + str(c.get("tk")), 4), 4, 2),
                ]
                return [
                    (
                        self._assemble(row, deck, front, rel, pot),
                        self._sc(row, deck, len(rel) + 1, len(pot), 0.0),
                    )
                ]
            front = [(self.v.get("O:" + str(c.get("tk")), 4), 4, 2)]
            return [
                (
                    self._assemble(row, deck, front, rel, pot),
                    self._sc(row, deck, len(rel), len(pot), 0.0),
                )
            ]
        return [
            (
                self._assemble(row, deck, [mk("other")], rel, pot),
                self._sc(row, deck, len(rel), len(pot), price),
            )
        ]

    def cats(self, row):
        boss = row.get("boss")
        return [
            char_idx(row["ch"]),
            (KINDS7 if self.v2 else KINDS).index(row["k"]) if row["k"] in (KINDS7 if self.v2 else KINDS) else 0,
            self.v.get("B:" + str(boss), 5) if boss else 0,
        ]


def pack(states, cats):
    """[(elements, scalars)] + [cats] -> arrays E (n, L, 3) int16, S (n, N_SCAL [+ N_CROSS]) float32, C (n, 3) int32."""
    n = len(states)
    E = np.zeros((n, L_MAX, 3), np.int16)
    S = np.zeros((n, len(states[0][1]) if n else N_SCAL), np.float32)
    for i, (els, sc) in enumerate(states):
        if els:
            E[i, : len(els)] = np.asarray(els, np.int16)
        S[i] = sc
    C = np.asarray(cats, np.int32).reshape(n, 3)
    return E, S, C
