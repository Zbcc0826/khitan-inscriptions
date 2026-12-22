"""Probe large-script sequences against frequent unpunctuated Han strings."""

import numpy as np
from hanc import D
from hanhold import lose
from hanlarge import bigrows
from hmap import asvec, normsp, topl, writeout
from hphrase import common, views

# This glossary is only for evaluating a short anchored list. The score is computed over the full pool without looking up any gloss.
# Each segment maps exactly one graph to one evaluation character following Wu et al. 2017. Additional locatives and suffixes are excluded.
BENCH = [
    ("1.37", "國公"),
    ("9.32", "統軍"),
    ("9.35", "副使"),
    ("9.40", "都監"),
    ("10.10", "大將軍"),
    ("11.1", "天雲"),
    ("22.26", "十月"),
    ("22.27", "月十"),
    ("22.26", "十月十"),
    ("23.12", "月十"),
    ("36.6", "月十"),
]


def run():
    b = dict(np.load(D / "big.npz"))
    z = bigrows()
    q = {r["addr"]: i for i, r in enumerate(z)}
    zh = "".join(b["zh"].tolist())
    C = {t: i for i, t in enumerate(zh)}
    out = []
    summary = []
    for g in ("all", "stone", "office"):
        a, zz, d, hc, hh, pool = common(g)
        assert a == zh
        n = len(zh)
        h, ho = views(d, [[(v,)] for v in zh] + [[tuple(w)] for w in pool])
        # single ensemble for the full sequence, plus rubbing only and print only
        data = [b[t] @ zz.T for t in ["ink", "pt"]]
        for view, image in [("ink", data[0]), ("print", data[1]), ("both", np.mean(data, axis=0))]:
            sem = asvec(image, h[:n], ho[:n] > 0)
            mc = (sem @ h[:n].T).toarray()
            for k in [2, 3]:
                js = [i for i, w in enumerate(pool) if len(w) == k]
                if not js:
                    continue
                bank = [pool[i] for i in js]
                ii = np.array([[C[c] for c in w] for w in bank])
                valid = [
                    i
                    for i in range(len(z) - k + 1)
                    if all(
                        t["grade"] == "E"
                        and t["line"] == z[i]["line"]
                        and t["pos"] == t["addr"].split(".")[1]
                        for t in z[i : i + k]
                    )
                ]
                s = np.asarray(valid)[:, None] + np.arange(k)

                def pos(v):
                    return sum(v[s[:, j, None], ii[:, j]] for j in range(k)) / k

                who = normsp(sum(sem[s[:, t]] for t in range(k)))
                contextual = (who @ h[n:][js].T).toarray()
                for method, score in [
                    ("shape", pos(image)),
                    ("by_position", pos(mc)),
                    ("whole", contextual),
                ]:
                    if view == "both":
                        # top 20 queries by their first match, regardless of whether we know their answers
                        for i in np.argsort(-score.max(1), kind="stable")[:20]:
                            t = valid[i]
                            he = ["A" + row["old"] for row in z[t : t + k]]
                            w = bank[score[i].argmax()]
                            summary.append(
                                dict(
                                    scene=g,
                                    k=k,
                                    method=method,
                                    addr=z[t]["addr"],
                                    A=" ".join(he),
                                    top=w,
                                    score=round(float(score[i].max()), 4),
                                    sections=len(hh[w]),
                                    first5=topl(score[i], bank),
                                )
                            )
                    for addr, w in BENCH:
                        if len(w) != k:
                            continue
                        t = q[addr]
                        r = dict(
                            scene=g,
                            view=view,
                            method=method,
                            position=addr,
                            A=" ".join("A" + i["old"] for i in z[t : t + k]),
                            answer=w,
                            sections=len(hh[w]),
                            bank=len(bank),
                        )
                        if t not in valid:
                            r.update(status="unaligned", first5="", rank="-")
                        elif w not in bank:
                            r.update(
                                status="absent", first5=topl(score[valid.index(t)], bank), rank="-"
                            )
                        else:
                            v = score[valid.index(t)]
                            r.update(
                                status="ok", first5=topl(v, bank), rank=float(lose(v)[bank.index(w)])
                            )
                        out.append(r)
    writeout("zhun_terms.tsv", out)
    writeout("zhun_scout.tsv", summary)


if __name__ == "__main__":
    run()
