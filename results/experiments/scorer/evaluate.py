# -*- coding: utf-8 -*-
"""Stage 4 offline evaluation on the held-out runs (markdown to stdout).

1. Win head: AUC + 10-bin calibration of V(after-state of the chosen candidate) on test rows, by character /
   kind / A10.
2. Agreement with human A10 winners (test): top-1 of the win head, of the imitation head, random, and the
   global pick rate (train split, A10 wins, per character x kind x token; "none" = skip / leave).
3. Confounding check (card rewards, A10): per card, raw win-rate gap picked vs passed, the same gap inside
   deciles of the model's state value V(s) (state-strength strata), and the model's V(s+card) - V(s).
4. Random relics (elite / treasure, val + test): per relic, observed win-rate gap vs the same character x act x
   source stratum, against the model's V(s+R) - V(s) centred the same way.
5. Examples (Ironclad + two others) and the changed-card list.

python -m sts2ai.scorer.evaluate --enc enc/ --model model/best.pt --table engine_table.json --changed changed.json
"""

import argparse
import collections
import json
import os

import numpy as np
import torch

from sts2ai.scorer.train import Data, load_model

CHARS = ("IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL")
KINDS = ("card_reward", "shop", "relic", "relic_rand", "remove", "event")
CTYPES = ("none", "card", "relic", "potion", "remove", "event")


def auc(y, p):
    y = np.asarray(y, bool)
    p = np.asarray(p, np.float64)
    if y.all() or (~y).all():
        return float("nan")
    _, inv, cnt = np.unique(p, return_inverse=True, return_counts=True)
    upper = np.cumsum(cnt)
    avg = upper - (cnt - 1) / 2.0  # average 1-based rank of each tie group
    r = avg[inv]
    n1, n0 = y.sum(), (~y).sum()
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def rankdata(x):
    o = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    r[o] = np.arange(len(x))
    return r


def spearman(a, b):
    if len(a) < 3:
        return float("nan")
    return float(np.corrcoef(rankdata(np.asarray(a)), rankdata(np.asarray(b)))[0, 1])


def score_rows(D, model, rows, bs=8192):
    """Per candidate: row, p_win, imitation logit; per row: base p."""
    out = {
        "row": [],
        "cidx": [],
        "pw": [],
        "im": [],
        "ctype": [],
        "ctok": [],
        "chosen": [],
        "price": [],
    }
    base = np.zeros(len(rows), np.float32)
    with torch.no_grad():
        for i in range(0, len(rows), bs):
            r = rows[i : i + bs]
            C, seg, idx, lc, lb = D.score(model, r)
            out["row"].append(r[seg].cpu().numpy())
            out["cidx"].append(idx.cpu().numpy())
            out["pw"].append(torch.sigmoid(lc[:, 0]).cpu().numpy())
            out["im"].append(lc[:, 1].cpu().numpy())
            for k in ("ctype", "ctok", "chosen", "price"):
                out[k].append(C[k].cpu().numpy())
            base[i : i + len(r)] = torch.sigmoid(lb[:, 0]).cpu().numpy()
    return {k: np.concatenate(v) for k, v in out.items()}, base


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--enc", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--table", required=True)
    ap.add_argument("--changed", required=True)
    ap.add_argument("--dump", default="")
    ap.add_argument("--v113", default="", help="only report on v0.113 runs of these splits (e.g. 0,1,2 for a "
                                               "model trained without v0.113) and exit")
    ap.add_argument("--pick_vgroups", default="", help="version groups for the global pick-rate baseline")
    a = ap.parse_args()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if dev == "cuda":
        torch.cuda.set_per_process_memory_fraction(6.0 / 24.0)
    itos = json.load(open(os.path.join(a.enc, "vocab.json")))
    meta = json.load(open(os.path.join(a.enc, "meta.json")))
    et = json.load(open(a.table))
    names = {}
    for sec in ("cards", "relics", "potions"):
        for k, v in et[sec].items():
            names[k] = v.get("name") or k

    def nm(ct, tok):
        if ct == 0:
            return "(skip/leave)"
        s = itos[tok]
        up = s.endswith("+")
        base = names.get(s.rstrip("+"), s.split(".", 1)[-1])
        if ct == 5:
            return "event:" + s.split(".pages.")[0] + "/" + s.rsplit(".", 1)[-1]
        pre = {4: "remove ", 3: "potion ", 2: "relic "}.get(ct, "")
        return pre + base + ("+" if up else "")

    D = Data(os.path.join(a.enc, "data.npz"), dev)
    model = load_model(a.model, dev)
    R = {k: v.cpu().numpy() for k, v in D.row.items()}
    split = R["split"]
    if a.v113:
        held = np.nonzero(np.isin(split, [int(x) for x in a.v113.split(",")]) & (R["vgroup"] == 3))[0]
    else:
        held = np.nonzero(split >= 1)[0]
    rows_t = torch.from_numpy(held).to(dev)
    C, base = score_rows(D, model, rows_t)
    bmap = np.full(D.n, np.nan, np.float32)
    bmap[held] = base
    if a.dump:
        np.savez(a.dump, base=bmap, **C)
    test = split == 2
    # ---------------- 1. AUC / calibration ----------------
    first = np.ones(len(C["row"]), bool)
    first[1:] = C["row"][1:] != C["row"][:-1]
    seg_start = np.nonzero(first)[0]
    rowid = C["row"]
    # chosen candidate per row: first chosen
    chosen_first = np.full(D.n, -1, np.int64)
    ch_pos = np.nonzero(C["chosen"])[0]
    rr = rowid[ch_pos]
    _, ui = np.unique(rr, return_index=True)
    chosen_first[rr[ui]] = ch_pos[ui]
    sel = np.nonzero(test & (chosen_first >= 0))[0]
    pw_ch = C["pw"][chosen_first[sel]]
    y = R["win"][sel]
    kind = R["kind"][sel]
    ch = R["char"][sel]
    asc = R["asc"][sel]
    print("## 4.1 win head on test rows (after-state of the chosen option)\n")
    print("| subset | rows | win% | mean pred% | AUC V(after) | AUC V(base) |")
    print("|---|---|---|---|---|---|")

    def line(name, m):
        if m.sum() < 200:
            print("| %s | %d | - | - | - | - |" % (name, m.sum()))
            return
        bs = bmap[sel][m]
        okb = ~np.isnan(bs)
        print(
            "| %s | %d | %.1f | %.1f | %.3f | %.3f |"
            % (
                name,
                m.sum(),
                100 * y[m].mean(),
                100 * pw_ch[m].mean(),
                auc(y[m], pw_ch[m]),
                auc(y[m][okb], bs[okb]) if okb.sum() > 100 else float("nan"),
            )
        )

    line("all", np.ones(len(sel), bool))
    line("A10", asc == 10)
    for c in range(6):
        line(CHARS[c], ch == c)
        line(CHARS[c] + " A10", (ch == c) & (asc == 10))
    for k in range(6):
        line(KINDS[k], kind == k)
        line(KINDS[k] + " A10", (kind == k) & (asc == 10))
    for act in (1, 2, 3):
        line("act %d A10" % act, (R["act"][sel] == act) & (asc == 10))
    print("\n### calibration (test, all rows / A10 rows; 10 bins by predicted)\n")
    print("| bin | pred% all | actual% all | n all | pred% A10 | actual% A10 | n A10 |")
    print("|---|---|---|---|---|---|---|")
    qs = np.quantile(pw_ch, np.linspace(0, 1, 11))
    b_all = np.clip(np.searchsorted(qs, pw_ch, side="right") - 1, 0, 9)
    for b in range(10):
        m = b_all == b
        m10 = m & (asc == 10)
        print(
            "| %d | %.1f | %.1f | %d | %.1f | %.1f | %d |"
            % (
                b,
                100 * pw_ch[m].mean(),
                100 * y[m].mean(),
                m.sum(),
                100 * pw_ch[m10].mean() if m10.any() else np.nan,
                100 * y[m10].mean() if m10.any() else np.nan,
                m10.sum(),
            )
        )
    # ---------------- 2. agreement ----------------
    pv = np.isin(R["vgroup"], [int(x) for x in a.pick_vgroups.split(",")]) if a.pick_vgroups else True
    tr_rows = np.nonzero((split == 0) & (R["win"] == 1) & (R["asc"] == 10) & pv)[0]
    z = np.load(os.path.join(a.enc, "data.npz"))
    off = z["off_cand"]
    ctype_all, ctok_all, chosen_all = z["ctype"], z["ctok"], z["cchosen"]
    deck_all, off_deck, rel_all, off_rel = z["deck"], z["off_deck"], z["rel"], z["off_rel"]
    offered, picked = collections.Counter(), collections.Counter()
    for r in tr_rows:
        k = R["kind"][r]
        if k not in (0, 1, 2, 4):
            continue
        for j in range(off[r], off[r + 1]):
            key = (R["char"][r], k, ctype_all[j], ctok_all[j])
            offered[key] += 1
            picked[key] += int(chosen_all[j])

    def gpr(r, j):
        key = (R["char"][r], R["kind"][r], ctype_all[j], ctok_all[j])
        n = offered.get(key, 0)
        return (picked.get(key, 0) + 0.1) / (n + 1.0)

    print("\n## 4.2 agreement with human A10 winners (test split)\n")
    print(
        "top-1 of each method counted as agreeing when it is (one of) the option(s) the human took; shop: "
        "candidates = shelf items + leave, agreeing = top-1 in the bought set (leave if nothing bought).\n"
    )
    print(
        "| char | kind | decisions | win head | imitation head | global pick rate | random |"
    )
    print("|---|---|---|---|---|---|---|")
    pos_of_row = {}
    for i, s in enumerate(seg_start):
        pos_of_row[rowid[s]] = (
            s,
            seg_start[i + 1] if i + 1 < len(seg_start) else len(rowid),
        )
    def agree_rows(rows_sel, by_char=True):
        agg2 = collections.defaultdict(lambda: np.zeros(5))
        for r in rows_sel:
            k = R["kind"][r]
            if k not in (0, 1, 2, 4) or r not in pos_of_row:
                continue
            s, e = pos_of_row[r]
            n = e - s
            if n < 2:
                continue
            chs = C["chosen"][s:e].astype(bool)
            g = np.array([gpr(r, C["cidx"][s + j]) for j in range(n)])
            v = [1, chs[np.argmax(C["pw"][s:e])], chs[np.argmax(C["im"][s:e])], chs[np.argmax(g)], chs.sum() / n]
            for key in (((R["char"][r], k),) if by_char else ()) + ((-1, k),):
                agg2[key] += v
        return agg2

    def print_agree(agg2):
        print("| char | kind | decisions | win head | imitation head | global pick rate | random |")
        print("|---|---|---|---|---|---|---|")
        for (c, k), v in sorted(agg2.items(), key=lambda x: (x[0][1], x[0][0])):
            print("| %s | %s | %d | %.1f | %.1f | %.1f | %.1f |" % (
                CHARS[c] if c >= 0 else "all", KINDS[k], v[0], *(100 * v[1:] / v[0])))

    def auc_line(name, m_rows):
        m = np.zeros(D.n, bool)
        m[m_rows] = True
        sel2 = np.nonzero(m & (chosen_first >= 0))[0]
        yy = R["win"][sel2]
        pp = C["pw"][chosen_first[sel2]]
        nruns = len(np.unique(R["run"][sel2]))
        a_ = auc(yy, pp) if len(sel2) >= 50 else float("nan")
        nwon = len(np.unique(R["run"][sel2][yy == 1]))
        print("| %s | %d | %d | %d | %.1f | %.1f | %.3f |" % (
            name, nruns, nwon, len(sel2), 100 * yy.mean() if len(yy) else np.nan,
            100 * pp.mean() if len(pp) else np.nan, a_))

    def auc_header():
        print("| subset | runs | won runs | rows | win% | mean pred% | AUC |")
        print("|---|---|---|---|---|---|---|")

    if a.v113:
        vh = held
        print("## v0.113 runs (splits %s), model %s\n" % (a.v113, a.model))
        auc_header()
        auc_line("all v0.113", vh)
        auc_line("FOOL", vh[R["char"][vh] == 5])
        auc_line("other 5 heroes", vh[R["char"][vh] != 5])
        auc_line("other 5 heroes A8-A10", vh[(R["char"][vh] != 5) & (R["asc"][vh] >= 8)])
        auc_line("FOOL A8-A10", vh[(R["char"][vh] == 5) & (R["asc"][vh] >= 8)])
        print("\nagreement with v0.113 winners (any ascension; pick-rate baseline from train A10 winners of "
              "version groups %s):\n" % (a.pick_vgroups or "all"))
        print_agree(agree_rows(vh[R["win"][vh] == 1]))
        print("\nsame, A8-A10 winners only:\n")
        print_agree(agree_rows(vh[(R["win"][vh] == 1) & (R["asc"][vh] >= 8)]))
        return
    # Fool, shown separately (few runs)
    print("\n## 4.2a FOOL separately (val + test; all FOOL runs are v0.113.0)\n")
    hv = np.nonzero(split >= 1)[0]
    auc_header()
    for nm_, m_ in (("FOOL all asc", R["char"][hv] == 5), ("FOOL A8-A10", (R["char"][hv] == 5) & (R["asc"][hv] >= 8)),
                    ("FOOL A10", (R["char"][hv] == 5) & (R["asc"][hv] == 10))):
        auc_line(nm_, hv[m_])
    print("\nFOOL agreement with FOOL winners (val + test): all ascensions / A8-A10\n")
    print_agree(agree_rows(hv[(R["char"][hv] == 5) & (R["win"][hv] == 1)], by_char=False))
    print()
    print_agree(agree_rows(hv[(R["char"][hv] == 5) & (R["win"][hv] == 1) & (R["asc"][hv] >= 8)], by_char=False))
    # changed vs unchanged cards
    print("\n## 4.2b rows offering a changed card (changed_cards.json) vs not (test split, all ascensions)\n")
    tv = np.nonzero(test)[0]
    chg_row = (R["flags"][tv] & 1).astype(bool)
    auc_header()
    auc_line("options include a changed card", tv[chg_row])
    auc_line("no changed card among options", tv[~chg_row])
    print("\nagreement with winners (test, all ascensions):\n")
    print("changed card offered:\n")
    print_agree(agree_rows(tv[chg_row & (R["win"][tv] == 1)], by_char=False))
    print("\nno changed card offered:\n")
    print_agree(agree_rows(tv[~chg_row & (R["win"][tv] == 1)], by_char=False))
    print()
    agg = collections.defaultdict(lambda: np.zeros(5))
    for r in np.nonzero(test & (R["win"] == 1) & (R["asc"] == 10))[0]:
        k = R["kind"][r]
        if k not in (0, 1, 2, 4) or r not in pos_of_row:
            continue
        s, e = pos_of_row[r]
        n = e - s
        if n < 2:
            continue
        chs = C["chosen"][s:e].astype(bool)
        a1 = chs[np.argmax(C["pw"][s:e])]
        a2 = chs[np.argmax(C["im"][s:e])]
        g = np.array([gpr(r, C["cidx"][s + j]) for j in range(n)])
        a3 = chs[np.argmax(g)]
        a4 = chs.sum() / n
        for key in ((R["char"][r], k), (-1, k)):
            agg[key] += [1, a1, a2, a3, a4]
    for (c, k), v in sorted(agg.items(), key=lambda x: (x[0][1], x[0][0])):
        print(
            "| %s | %s | %d | %.1f | %.1f | %.1f | %.1f |"
            % (CHARS[c] if c >= 0 else "all", KINDS[k], v[0], *(100 * v[1:] / v[0]))
        )
    # ---------------- 3. confounding check (card rewards, A10, held-out) ----------------
    print("\n## 4.3 confounding check: card rewards at A10 (val + test), per card\n")
    print(
        "raw = win% when picked - win% when offered and not picked; strat = same gap inside deciles of the "
        "model's V(s) (state strength), weighted by offers; model = mean V(s+card) - V(s) over offers. "
        "Cards with >= 300 held-out A10 offers.\n"
    )
    held10 = np.nonzero((split >= 1) & (R["asc"] == 10) & (R["kind"] == 0))[0]
    bq = np.nanquantile(bmap[held10], np.linspace(0, 1, 11))
    stats = collections.defaultdict(list)
    for r in held10:
        if r not in pos_of_row:
            continue
        s, e = pos_of_row[r]
        dec = int(np.clip(np.searchsorted(bq, bmap[r], side="right") - 1, 0, 9))
        for j in range(s, e):
            if C["ctype"][j] != 1:
                continue
            stats[(R["char"][r], C["ctok"][j])].append(
                (int(C["chosen"][j]), int(R["win"][r]), dec, C["pw"][j] - bmap[r])
            )
    summ = []
    for (c, tok), v in stats.items():
        if len(v) < 300:
            continue
        v = np.array(v, dtype=np.float64)
        p, w, d, dm = v[:, 0] > 0, v[:, 1], v[:, 2].astype(int), v[:, 3]
        if p.sum() < 30 or (~p).sum() < 30:
            continue
        raw = w[p].mean() - w[~p].mean()
        num = den = 0.0
        for b in range(10):
            m = d == b
            if (m & p).sum() >= 5 and (m & ~p).sum() >= 5:
                num += m.sum() * (w[m & p].mean() - w[m & ~p].mean())
                den += m.sum()
        strat = num / den if den else np.nan
        summ.append((c, tok, len(v), p.mean(), raw, strat, dm.mean()))
    print(
        "| char | cards | spearman(raw, strat) | spearman(raw, model) | spearman(strat, model) | "
        "mean raw | mean strat | mean model | share sign(raw)==sign(strat) |"
    )
    print("|---|---|---|---|---|---|---|---|---|")
    for c in range(6):
        s_ = [x for x in summ if x[0] == c and not np.isnan(x[5])]
        if len(s_) < 5:
            continue
        raw, st, md = (np.array([x[i] for x in s_]) for i in (4, 5, 6))
        print(
            "| %s | %d | %.2f | %.2f | %.2f | %+.3f | %+.3f | %+.3f | %.2f |"
            % (
                CHARS[c],
                len(s_),
                spearman(raw, st),
                spearman(raw, md),
                spearman(st, md),
                raw.mean(),
                st.mean(),
                md.mean(),
                np.mean(np.sign(raw) == np.sign(st)),
            )
        )
    for c in (0, 1, 2):
        s_ = sorted([x for x in summ if x[0] == c], key=lambda x: -x[4])
        print(
            "\n%s A10: top 8 / bottom 5 cards by raw gap (offers, pick%%, raw, strat, model; win-rate points)\n"
            % CHARS[c]
        )
        print("| card | offers | human pick% | raw | strat | model |")
        print("|---|---|---|---|---|---|")
        for x in s_[:8] + s_[-5:]:
            print(
                "| %s | %d | %.1f | %+.3f | %+.3f | %+.3f |"
                % (nm(1, x[1]), x[2], 100 * x[3], x[4], x[5], x[6])
            )
    # ---------------- 4. random relics ----------------
    print("\n## 4.4 random relics (elite / treasure rooms; val + test)\n")
    print(
        "obs = win% of runs given R - win% of the stratum (char x act x source); model = mean over those rows "
        "of [V(s+R) - V(s)] minus the stratum mean of the same quantity. Relics with >= 150 held-out rows.\n"
    )
    rr_rows = np.nonzero((split >= 1) & (R["kind"] == 3))[0]
    st_w = collections.defaultdict(list)
    st_m = collections.defaultdict(list)
    per = collections.defaultdict(list)
    for r in rr_rows:
        if r not in pos_of_row:
            continue
        s, _ = pos_of_row[r]
        key = (R["char"][r], R["act"][r], R["src"][r])
        dv = C["pw"][s] - bmap[r]
        st_w[key].append(R["win"][r])
        st_m[key].append(dv)
        per[C["ctok"][s]].append((key, R["win"][r], dv))
    mw = {k: np.mean(v) for k, v in st_w.items()}
    mm = {k: np.mean(v) for k, v in st_m.items()}
    res = []
    for tok, v in per.items():
        if len(v) < 150:
            continue
        obs = np.mean([w - mw[k] for k, w, _ in v])
        mod = np.mean([d - mm[k] for k, _, d in v])
        se = np.sqrt(np.mean([mw[k] * (1 - mw[k]) for k, _, _ in v]) / len(v))
        res.append((tok, len(v), obs, mod, se))
    if res:
        obs, mod, se = (np.array([x[i] for x in res]) for i in (2, 3, 4))
        big = np.abs(obs) > 2 * se
        print(
            "relics: %d; sign agreement all %.2f; sign agreement where |obs| > 2 SE (%d relics) %.2f; "
            "spearman(obs, model) %.2f\n"
            % (
                len(res),
                np.mean(np.sign(obs) == np.sign(mod)),
                big.sum(),
                np.mean(np.sign(obs[big]) == np.sign(mod[big]))
                if big.any()
                else np.nan,
                spearman(obs, mod),
            )
        )
        print("| relic | rows | obs gap | SE | model gap | same sign |")
        print("|---|---|---|---|---|---|")
        for x in sorted(res, key=lambda x: -x[2]):
            print(
                "| %s | %d | %+.3f | %.3f | %+.4f | %s |"
                % (
                    nm(2, x[0]),
                    x[1],
                    x[2],
                    x[4],
                    x[3],
                    "y" if np.sign(x[2]) == np.sign(x[3]) else "n",
                )
            )
    # ---------------- 5. examples ----------------
    print("\n## 4.5 examples (test split)\n")
    rng = np.random.default_rng(0)
    ps_tok = (
        itos.index("CARD.PERFECTED_STRIKE") if "CARD.PERFECTED_STRIKE" in itos else -1
    )
    picks = []
    ic10 = np.nonzero(test & (R["char"] == 0) & (R["asc"] == 10))[0]
    ps_rows = [
        r
        for r in ic10
        if R["kind"][r] == 0
        and r in pos_of_row
        and ps_tok in C["ctok"][pos_of_row[r][0] : pos_of_row[r][1]]
    ]
    picks += (
        list(rng.choice(ps_rows, min(4, len(ps_rows)), replace=False))
        if ps_rows
        else []
    )
    for c, plan in (
        (0, (0, 0, 2, 1, 4, 5, 2, 1)),
        (1, (0, 2, 1, 4, 5)),
        (2, (0, 2, 1, 4, 5)),
    ):
        pool = np.nonzero(test & (R["char"] == c) & (R["asc"] == 10))[0]
        for k in plan:
            cand = [
                r
                for r in pool[rng.permutation(len(pool))[:4000]]
                if R["kind"][r] == k
                and r in pos_of_row
                and pos_of_row[r][1] - pos_of_row[r][0] >= (1 if k == 5 else 2)
            ]
            if cand:
                picks.append(cand[0])
    for r in picks:
        s, e = pos_of_row[r]
        dk = z["deck"][z["off_deck"][r] : z["off_deck"][r + 1]]
        rl = z["rel"][z["off_rel"][r] : z["off_rel"][r + 1]]
        cn = collections.Counter(nm(1, t) for t in dk)
        print(
            "**%s A%d act %d floor %d, %s, hp %d/%d, gold %d, run %s; V(now) = %.1f%%**  "
            % (
                CHARS[R["char"][r]],
                R["asc"][r],
                R["act"][r],
                int(R["af"][r]),
                KINDS[R["kind"][r]],
                R["hp"][r],
                R["mhp"][r],
                R["g"][r],
                "won" if R["win"][r] else "lost",
                100 * bmap[r],
            )
        )
        print(
            "deck (%d): %s  "
            % (
                len(dk),
                ", ".join(
                    "%s x%d" % kv if kv[1] > 1 else kv[0] for kv in sorted(cn.items())
                ),
            )
        )
        print("relics: %s\n" % ", ".join(nm(2, t)[6:] for t in rl))
        im = C["im"][s:e]
        pim = np.exp(im - im.max())
        pim = pim / pim.sum()
        print(
            "| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |"
        )
        print("|---|---|---|---|---|---|")
        order = np.argsort(-C["pw"][s:e])
        for j in order:
            jj = s + j
            g = gpr(r, C["cidx"][jj]) if R["kind"][r] in (0, 1, 2, 4) else np.nan
            print(
                "| %s | %.1f%% | %+.1f | %s | %s | %s |"
                % (
                    nm(C["ctype"][jj], C["ctok"][jj]),
                    100 * C["pw"][jj],
                    100 * (C["pw"][jj] - bmap[r]),
                    "%.2f" % pim[j] if R["kind"][r] in (0, 1, 2, 4) else "-",
                    "%.1f" % (100 * g) if not np.isnan(g) else "-",
                    "yes" if C["chosen"][jj] else "",
                )
            )
        print()
    # ---------------- 6. changed cards ----------------
    chg = json.load(open(a.changed))
    print(
        "## 4.6 changed cards (changed_cards.json: card definition differs between that version and the "
        "engine build used for the table)\n"
    )
    vers = meta["versions"]
    for k, v in chg.items():
        print("- %s: %s" % (k, ", ".join(names.get(x, x) for x in v) or "(none)"))
    flags = R["flags"]
    print(
        "\nrows whose options include a changed card (flag cand_changed): %d of %d; rows whose deck holds one: "
        "%d. Versions in data: %s"
        % (
            int((flags & 1).astype(bool).sum()),
            D.n,
            int((flags & 2).astype(bool).sum()),
            ", ".join(vers),
        )
    )


if __name__ == "__main__":
    main()
