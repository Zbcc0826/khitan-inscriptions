"""Do image-derived month rankings depend on the correct signs or their order?"""

from itertools import permutations

import numpy as np
from hanbench import unit
from hmap import asvec, topl, writeout
from hphrase import common, glossary, kdata, occurrence, vectoken, views


def run():
    g = "stone"
    zh, zz, a, hc, hh, pool = common(g)
    h, ho = views(a, [[(v,)] for v in zh] + [[tuple(w)] for w in pool])
    n = len(zh)
    d = glossary()
    ks = sorted(d)
    keys = sorted(set(d.values()))
    sh = vectoken(ks)
    kh = {ch: unit(sh[[i for i, t in enumerate(ks) if d[t] == ch]].mean(0)) for ch in keys}
    kd = kdata()
    occ, hit, var = occurrence(kd, mapping=d)
    components = ["十", "一", "月", "二", "三", "四", "五", "六", "八", "九"]
    combined = np.stack([kh[ch] for ch in keys] + list(sh)) @ zz.T
    table = {v: i for i, v in enumerate(keys + ks)}
    p = asvec(combined, h[:n], ho[:n] > 0)
    for ch in components[:5]:
        print(ch, topl(combined[table[ch]], zh))
    j = [i for i, w in enumerate(pool) if len(w) == 3]
    bank = [pool[i] for i in j]
    r = (p @ h[n:][j].T).toarray()

    def rr(seq):
        q = r[[table[t] for t in seq]].sum(0)
        return int(sum(q > q[bank.index("十一月")] + 1e-10) + 1), topl(q, bank, 2)

    rows = []

    def record(kind, seq):
        rank, top = rr(seq)
        rows.append(dict(kind=kind, query=" ".join(seq), bank=len(bank), rank=rank, top2=top))

    for seq in [
        "十一月",
        "十月一",
        "一十月",
        "一月十",
        "月一十",
        "月十一",
        "十一",
        "月",
        "一月",
        "十月",
        "十二月",
        "十三月",
        "十五月",
        "十六月",
    ]:
        record("gloss", seq)
        print(seq, rr(seq))
    for k in ["十一月", "年十一月", "年六月", "北院"]:
        print(k, " ".join(str(v) + "=" + str(y) for v, y in var[k].items()))
    for seq in var["十一月"]:
        record("observed", seq)
        print("actually observed", seq, rr(seq))
    writeout("month.tsv", rows)
    pairs = [(b, c, "月") for b, c in permutations(components, 2) if "月" not in (b, c)]
    ctrl = {
        0: pairs,
        1: [("十", k, "月") for k in keys if k not in "十月"],
        2: [(q, w, "月") for q, w in permutations(keys, 2) if "月" not in (q, w)],
    }
    for t, y in ctrl.items():
        arr = np.array([rr(seq)[0] for seq in y])
        print("alts", t, len(y), sum(arr == 1), sum(arr <= 5), np.median(arr))
        print(" ".join("".join(seq) for seq, rank in zip(y, arr) if rank == 1)[:120])
    # Fix the questions and their shared components, permute sign-to-vector mapping. Also within the nine numeric labels in the question list (seven is absent).
    rng = np.random.default_rng(715)
    tests = ["十一月", "年二月", "年四月", "年六月", "年十一", "月十日"]
    assert all(t in bank for t in tests)
    ids = np.array([[table[x] for x in t] for t in tests])
    results = [bank.index(t) for t in tests]
    idx = np.arange(len(tests))
    for perm in [keys, list("一二三四五六八九十")]:
        ix = np.array([table[ch] for ch in perm])
        count = 2000
        outer = []
        for i in range(0, count, 50):
            v = np.tile(np.arange(len(keys)), (50, 1))
            v[:, ix] = ix[rng.random((50, len(ix))).argsort(1)]
            if i == 0:
                v[0] = np.arange(len(keys))
            m = r[v[:, ids]].sum(2)
            truth = m[:, idx, results]
            ranks = (m > truth[:, :, None] + 1e-9).sum(2) + 1
            outer.append(ranks)
        hist = np.concatenate(outer)
        print(
            "null",
            len(perm),
            hist[0],
            sum(hist.min(1) == 1),
            count,
            sum((1 / hist).mean(1) >= (1 / hist[0]).mean()),
            np.median(hist, 0),
        )


if __name__ == "__main__":
    run()
