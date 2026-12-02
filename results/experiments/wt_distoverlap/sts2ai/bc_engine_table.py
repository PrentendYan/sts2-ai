# -*- coding: utf-8 -*-
"""Build the id -> engine-fields lookup table used to turn community run records into decision states.

Everything the observation encoder reads about a card / relic / potion (display name, cost, type, rarity,
stats, keywords, upgraded stats) is taken from OUR engine (sts2-cli-v2, the build the policy trains on),
never guessed. Ids the engine does not know are listed as unknown.

Offline data tooling only: drives Sts2Headless directly (set_player is a test command that Sts2Env refuses on
purpose; it is used here only to read static card/relic/potion data, never in training or eval).

    python -m sts2ai.bc_engine_table --runs '/sts2_ai/data/codex/runs-*.jsonl.gz' \
        --out /sts2_ai/data/bc/engine_table.json
"""

import argparse
import glob
import gzip
import hashlib
import json
import os
import re
import subprocess

CLI_ROOT = os.environ.get("STS2_CLI_ROOT", "/sts2_ai/sts2-cli-v2")
DOTNET = os.environ.get("STS2_DOTNET", "/.dotnet/dotnet")
CHARACTERS = ["Ironclad", "Silent", "Defect", "Necrobinder", "Regent"]
ID_RE = re.compile(r"^(CARD|RELIC|POTION)\.[A-Z0-9_]+$")
MISSING_RE = re.compile(r"Model id=([A-Z]+)\.([A-Z0-9_]+) not found")
DROP_KEYS = ("description",)  # STS2_COMPACT_STATE=1 (training) strips these


class Eng:
    """Raw line-JSON pipe to one Sts2Headless process (nice 19)."""

    def __init__(self):
        env = dict(os.environ)
        env.update(
            {
                "STS2_V2_STATE": "1",
                "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
                "DOTNET_ROOT": os.path.dirname(DOTNET),
            }
        )
        env.pop(
            "STS2_COMPACT_STATE", None
        )  # keep after_upgrade (upgraded stats) in the output
        dll = os.path.join(
            CLI_ROOT,
            "src",
            "Sts2Headless",
            "bin",
            "Release",
            "net9.0",
            "Sts2Headless.dll",
        )
        self.p = subprocess.Popen(
            [DOTNET, dll],
            cwd=CLI_ROOT,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
            preexec_fn=lambda: os.nice(19),
        )
        self._read()

    def _read(self):
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("engine eof")
            if line.startswith("{"):
                return json.loads(line)

    def send(self, cmd):
        self.p.stdin.write(json.dumps(cmd) + "\n")
        self.p.stdin.flush()
        return self._read()

    def close(self):
        try:
            self.p.stdin.close()
            self.p.terminate()
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()


def collect_ids(paths):
    """All CARD./RELIC./POTION. id strings anywhere in the run files (parsed as JSON data only)."""
    ids = {"CARD": set(), "RELIC": set(), "POTION": set()}

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str) and ID_RE.match(x):
            k, e = x.split(".", 1)
            ids[k].add(e)

    for p in paths:
        with gzip.open(p, "rt") as f:
            for line in f:
                try:
                    walk(json.loads(line))
                except ValueError:
                    continue
    return {k: sorted(v) for k, v in ids.items()}


def _set_known(eng, field, entries, chunk):
    """set_player <field>=chunk; drops ids the engine reports missing. Yields (chunk_known, response)."""
    unknown = []
    for i in range(0, len(entries), chunk):
        part = list(entries[i : i + chunk])
        while part:
            r = eng.send({"cmd": "set_player", field: part})
            if r.get("type") == "ok":
                yield part, r
                break
            m = MISSING_RE.search(r.get("message") or "")
            if not m or m.group(2) not in part:
                raise RuntimeError(
                    "set_player failed: %s" % (r.get("message") or "")[:300]
                )
            unknown.append(m.group(2))
            part.remove(m.group(2))
    yield None, unknown


def _strip(d):
    return {k: v for k, v in d.items() if k not in DROP_KEYS}


def build_cards(eng, entries):
    cards, unknown = {}, []
    for part, r in _set_known(eng, "deck", entries, 100):
        if part is None:
            unknown = r
            continue
        for c in r["player"]["deck"]:
            cards[c["id"]] = _strip(c)
            au = c.get("after_upgrade")
            if au:
                cards[c["id"]]["after_upgrade"] = _strip(au)
    return cards, unknown


def card_rarities(card_ids):
    """Rarity is not in deck entries; a deck-wide card_select (Neow 'Precise Scissors' / 'New Leaf') shows it."""
    for k in range(300):
        eng = Eng()
        try:
            s = eng.send(
                {
                    "cmd": "start_run",
                    "character": "Ironclad",
                    "ascension": 0,
                    "seed": "nb%d" % k,
                }
            )
            opts = [
                o.get("text_key", "").split(".")[-1] for o in s.get("options") or []
            ]
            hit = [
                i for i, o in enumerate(opts) if o in ("PRECISE_SCISSORS", "NEW_LEAF")
            ]
            if not hit:
                continue
            r = eng.send(
                {"cmd": "set_player", "deck": [c.split(".", 1)[1] for c in card_ids]}
            )
            assert r.get("type") == "ok", r
            t = eng.send(
                {
                    "cmd": "action",
                    "action": "choose_option",
                    "args": {"option_index": hit[0]},
                }
            )
            if t.get("decision") != "card_select":
                continue
            return {c["id"]: c.get("rarity") for c in t.get("cards") or []}, "nb%d" % k
        finally:
            eng.close()
    raise RuntimeError("no deck-wide card_select found")


def build_relics(eng, entries):
    relics, unknown = {}, []
    for part, r in _set_known(eng, "relics", entries, 60):
        if part is None:
            unknown = r
            continue
        got = r["player"]["relics"]
        if len(got) != len(part):
            raise RuntimeError("relic count mismatch %d vs %d" % (len(got), len(part)))
        for e, d in zip(part, got):
            relics["RELIC." + e] = _strip(d)
    return relics, unknown


def build_potions(eng, entries):
    potions, unknown = {}, []
    for part, r in _set_known(eng, "potions", entries, 2):
        if part is None:
            unknown = r
            continue
        got = {p["index"]: p for p in r["player"]["potions"]}
        for i, e in enumerate(part):
            if i in got:
                potions["POTION." + e] = _strip(
                    {k: v for k, v in got[i].items() if k != "index"}
                )
    return potions, unknown


def build_starts(relic_by_name):
    starts = {}
    for ch in CHARACTERS:
        eng = Eng()
        try:
            for asc in range(0, 11):
                s = eng.send(
                    {
                        "cmd": "start_run",
                        "character": ch,
                        "ascension": asc,
                        "seed": "bcstart",
                    }
                )
                if s.get("type") == "error":
                    break
                p = s["player"]
                starts["%s|%d" % (ch, asc)] = {
                    "deck": [[c["id"], bool(c.get("upgraded"))] for c in p["deck"]],
                    "relics": [
                        relic_by_name.get(r["name"], "?" + r["name"])
                        for r in p["relics"]
                    ],
                    "potions": [pp["name"] for pp in p.get("potions") or []],
                    "hp": p["hp"],
                    "max_hp": p["max_hp"],
                    "gold": p["gold"],
                    "player_name": p["name"],
                }
        finally:
            eng.close()
    return starts


def loc_tables(loc_dir):
    """Names the engine derives from its localization files (same fallbacks as LocLookup.Bilingual)."""

    def load(n):
        try:
            with open(os.path.join(loc_dir, n + ".json")) as f:
                return json.load(f)
        except OSError:
            return {}

    ev, anc = load("events"), load("ancients")
    pages = {}
    for k in ev:
        m = re.match(
            r"^([A-Z0-9_]+)\.pages\.([A-Z0-9_]+)\.options\.([A-Z0-9_]+)\.title$", k
        )
        if m:
            pages.setdefault("%s|%s" % (m.group(1), m.group(2)), []).append(m.group(3))
    return {
        "event_pages": pages,
        "event_titles": {
            k[:-6]: v
            for k, v in ev.items()
            if k.endswith(".title") and k.count(".") == 1
        },
        "ancient_titles": {
            k[:-6]: v
            for k, v in anc.items()
            if k.endswith(".title") and k.count(".") == 1
        },
        "act_titles": {
            k[:-6]: v for k, v in load("acts").items() if k.endswith(".title")
        },
        "monster_names": {
            k[:-5]: v for k, v in load("monsters").items() if k.endswith(".name")
        },
        "enchantment_titles": {
            k[:-6]: v for k, v in load("enchantments").items() if k.endswith(".title")
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, help="glob of run files (ids to resolve)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    paths = sorted(glob.glob(a.runs))
    ids = collect_ids(paths)
    print("ids", {k: len(v) for k, v in ids.items()}, flush=True)
    eng = Eng()
    try:
        s = eng.send(
            {
                "cmd": "start_run",
                "character": "Ironclad",
                "ascension": 0,
                "seed": "bctable",
            }
        )
        assert s.get("type") == "decision", s
        cards, unk_c = build_cards(eng, ids["CARD"])
        relics, unk_r = build_relics(eng, ids["RELIC"])
        potions, unk_p = build_potions(eng, ids["POTION"])
    finally:
        eng.close()
    rar, rar_seed = card_rarities(sorted(cards))
    for cid, c in cards.items():
        c["rarity"] = rar.get(cid)
    relic_by_name = {}
    for rid, r in relics.items():
        relic_by_name.setdefault(r["name"], rid)
    starts = build_starts(relic_by_name)
    with open(os.path.join(CLI_ROOT, "lib", "sts2.dll"), "rb") as f:
        dll_md5 = hashlib.md5(f.read()).hexdigest()
    table = {
        "engine": {
            "cli_root": CLI_ROOT,
            "sts2_dll_md5": dll_md5,
            "rarity_seed": rar_seed,
        },
        "source_runs": [os.path.basename(p) for p in paths],
        "cards": cards,
        "relics": relics,
        "potions": potions,
        "unknown": {"CARD": unk_c, "RELIC": unk_r, "POTION": unk_p},
        "starts": starts,
        "loc": loc_tables(os.path.join(CLI_ROOT, "localization_eng")),
    }
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(table, f)
    os.replace(tmp, a.out)
    print(
        json.dumps(
            {
                "cards": len(cards),
                "relics": len(relics),
                "potions": len(potions),
                "unknown": {k: len(v) for k, v in table["unknown"].items()},
                "no_rarity": sum(1 for c in cards.values() if not c.get("rarity")),
                "starts": sorted(starts)[:3] + ["..."],
                "dll": dll_md5,
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
