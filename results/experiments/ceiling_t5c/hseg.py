# -*- coding: utf-8 -*-
"""Human A10 segment survival per hero (filter = sts2ai.rundata.filter_reason with allow_abandoned=False, six heroes).
B1 = win or reached act 2; B2 = win or reached act 3; B3a = win or act 3 has >= 2 boss floors; WIN = win.
python -I hseg.py OUT_JSON FILE...  (2 processes)"""
import collections, gzip, json, sys
from multiprocessing import Pool

CHARS = ("IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL")


def is_modded(r):
    for p in r.get("players") or []:
        for c in p.get("deck") or []:
            if isinstance(c, dict) and any(k.startswith("save_dict_") or k == "props" for k in c):
                return True
    return False


def keep(r):
    ps = r.get("players") or []
    if len(ps) != 1 or r.get("was_abandoned") or r.get("is_custom_game") or r.get("modifiers"):
        return None
    if r.get("game_mode") not in ("standard",) or is_modded(r) or not isinstance(r.get("map_point_history"), list):
        return None
    ch = (ps[0].get("character") or "").split(".", 1)[-1]
    return ch if ch in CHARS else None


def boss_n(act):
    return sum(1 for fl in act if isinstance(fl, dict) and ((fl.get("rooms") or [{}])[0] or {}).get("room_type") == "boss")


def scan(path):
    c = collections.Counter(); shapes = collections.Counter()
    with gzip.open(path, "rt") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not isinstance(r, dict):
                continue
            try:
                asc = int(r.get("ascension") or 0)
            except (TypeError, ValueError):
                continue
            ch = keep(r)
            if ch is None:
                continue
            v = str(r.get("build_id"))
            win = bool(r.get("win"))
            if asc == 10:
                mph = r["map_point_history"]
                na = len(mph)
                b3 = na >= 3 and isinstance(mph[2], list) and boss_n(mph[2]) >= 2
                key = "%s|%s" % (v, ch)
                c[key + "|n"] += 1
                c[key + "|B1"] += win or na >= 2
                c[key + "|B2"] += win or na >= 3
                c[key + "|B3a"] += win or b3
                c[key + "|WIN"] += win
                if win:
                    shapes["win_acts=%d|act3boss=%s" % (na, boss_n(mph[2]) if na >= 3 else "-")] += 1
            c["all|%s|%d|n" % (ch, asc)] += 1
    return path, dict(c), dict(shapes)


if __name__ == "__main__":
    out = {}
    with Pool(2) as pool:
        for path, c, sh in pool.imap_unordered(scan, sys.argv[2:]):
            out[path] = {"c": c, "shapes": sh}
            print("done", path, flush=True)
    json.dump(out, open(sys.argv[1], "w"))
    print("ALL_DONE", flush=True)
