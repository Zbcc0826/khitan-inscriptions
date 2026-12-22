"""Counterfactual substitution: keep a phrase slot fixed, change its partner."""

from collections import defaultdict

import numpy as np
from hanbench import feat
from hanc import D
from hanhold import lose
from hanlarge import bigrows
from hmap import asvec, topl, writeout
from hphrase import common, views


def run():
    out = []
    b = dict(np.load(D / "big.npz"))
    z = bigrows()
    q = {r["addr"]: i for i, r in enumerate(z)}
    zh = "".join(b["zh"].tolist())
    C = {t: i for i, t in enumerate(zh)}
    _, zz, _ = feat("S")
    # Use the query and one representative mean per OTHER printed type as substitution controls
    pairs = [
        ("1.37", "國公"),
        ("9.32", "統軍"),
        ("9.35", "副使"),
        ("9.40", "都監"),
        ("22.26", "十月"),
        ("22.27", "月十"),
    ]
    usable = defaultdict(list)
    for i, t in enumerate(z):
        if t["grade"] == "E":
            usable[t["symbol"]].append(i)
    rep = sorted(usable)
    singles = (b["ink"] + b["pt"]) @ zz.T / 2
    matrix = np.concatenate([singles, np.stack([singles[usable[t]].mean(0) for t in rep])])
    for g in ("all", "stone", "office"):
        _, _, d, hc, hh, pool = common(g)
        bank = [w for w in pool if len(w) == 2]
        h, ho = views(d, [[(v,)] for v in zh] + [[tuple(w)] for w in bank])
        n = len(zh)
        ii = np.array([[C[c] for c in w] for w in bank])
        sem = asvec(matrix, h[:n], ho[:n] > 0)
        cm = (sem @ h[:n].T).toarray()
        direct = (sem @ h[n:].T).toarray()
        for addr, ans in pairs:
            if ans not in bank:
                continue
            start = q[addr]
            truth = bank.index(ans)
            for name, M in [("by_position", cm), ("whole", direct)]:
                lhs = M[:, ii[:, 0]] if name == "by_position" else M
                rhs = M[:, ii[:, 1]] if name == "by_position" else M
                for mask in (-1, 0, 1):
                    value = (lhs[start] if mask != 0 else 0) + (rhs[start + 1] if mask != 1 else 0)
                    out.append(
                        dict(
                            scene=g,
                            addr=addr,
                            answer=ans,
                            bank=len(bank),
                            method=name,
                            masked=["full", "left", "right"][mask + 1],
                            rank=lose(value)[truth],
                            top3=topl(value, bank, 3),
                            cases=1,
                            first=int(lose(value)[truth] == 1),
                            top5=int(lose(value)[truth] <= 5),
                            equal_or_better="-",
                        )
                    )
                orig = lhs[start] + rhs[start + 1]
                rr = lose(orig)[truth]
                for pos in [0, 1]:
                    index = np.array(
                        [len(z) + i for i, t in enumerate(rep) if t != z[start + pos]["symbol"]]
                    )
                    v = (lhs[index] + rhs[start + 1]) if pos == 0 else (lhs[start] + rhs[index])
                    target = v[:, truth, None]
                    rk = (v > target).sum(1) + 1 + ((v == target).sum(1) - 1) / 2
                    out.append(
                        dict(
                            scene=g,
                            addr=addr,
                            answer=ans,
                            bank=len(bank),
                            method=name,
                            masked=["replace_left", "replace_right"][pos],
                            rank=float(np.median(rk)),
                            top3="-",
                            cases=len(rk),
                            first=int(sum(rk == 1)),
                            top5=int(sum(rk <= 5)),
                            equal_or_better=int(sum(rk <= rr)),
                        )
                    )
    writeout("term_controls.tsv", out)


if __name__ == "__main__":
    run()
