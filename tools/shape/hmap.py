"""Map a visual embedding into Han distributional vectors via sparse kernel regression."""

import csv
from collections import defaultdict

import numpy as np
from hanbench import G, feat, stats, unit
from hanc import D
from hancontext import features, texts_zh
from hanhold import lose
from hanlarge import LTEST, bigrows
from scipy.sparse import csr_matrix
from scipy.special import softmax


def normsp(a):
    a = a.tocsr()
    return a.multiply(1 / np.maximum(1.0e-10, np.sqrt(a.multiply(a).sum(axis=1).A1))[:, None]).tocsr()


def stoch(scores, valid, nn=16, temp=0.045):
    # No supervised fitting on Khitan. k-nearest kernel regressor from images to sparse Chinese context vectors.
    nn = min(int(np.sum(valid)), nn)
    assert nn >= 1
    r = np.where(valid[None, :], scores, -np.inf)
    ix = np.argsort(-r, axis=1, kind="stable")[:, :nn]
    weight = softmax(np.take_along_axis(r, ix, axis=1) / temp, axis=1)
    return csr_matrix((weight.ravel(), ix.ravel(), np.arange(len(scores) + 1) * nn), shape=scores.shape)


def asvec(scores, X, valid, nn=16, temp=0.045):
    return normsp(stoch(scores, valid, nn, temp) @ X)


def topl(x, labels, n=5):
    return " ".join(labels[j] for j in np.argsort(-x, kind="stable")[:n])


def writeout(name, rows):
    with (D / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def rubprobes(b, suffix=""):
    z = bigrows()
    d = defaultdict(list)
    for ident, label in LTEST.items():
        jj = [j for j, t in enumerate(z) if t["old"] == str(ident) and t["grade"] == "E"]
        if jj and label in b["zh"][b["nobs"] > 0]:
            d[label].append(unit(b["ink" + suffix][jj].mean(0)))
    return "".join(d), unit(np.array([np.mean(x, axis=0) for x in d.values()])) @ b["zhist" + suffix].T


def imgprobes():
    for sel in "SL":
        zh, zz, kk = feat(sel)
        yield sel, zh, G[sel][1], kk @ zz.T, np.ones(len(zh), dtype=bool)
    b = dict(np.load(D / "big.npz"))
    y, r = rubprobes(b)
    yield "Z", "".join(b["zh"].tolist()), y, r, b["nobs"] > 0


def run():
    tasks = list(imgprobes())
    zh = tasks[0][1]
    out = []
    scores = []
    for g in ["all", "stone", "office"]:
        x, ct = features(texts_zh(g), [[t] for t in zh])
        for k, s, y, v, obs in tasks:
            assert s == zh
            good = np.array([ct[zh.index(ch)] > 0 for ch in y])
            y = "".join(np.array(list(y))[good].tolist())
            v = v[good]
            i = np.array([zh.index(ch) for ch in y])
            view = obs & (ct > 0)
            off = view.copy()
            off[i] = False
            for mode, allowed in [("shape", view), ("image_context", view), ("bank_masked", off)]:
                m = (
                    np.where(view[None, :], v, -np.inf)
                    if mode == "shape"
                    else (asvec(v, x, allowed) @ x.T).toarray()
                )
                closed = m[:, i]
                r = lose(closed).diagonal()
                full = lose(m[:, view])
                f = full[np.arange(len(i)), np.cumsum(view)[i] - 1]
                d = stats(closed, f"{g} {k} {mode}")
                print(
                    " ",
                    sum(f == 1),
                    sum(f <= 5),
                    len(full[0]),
                    int(np.median(f)),
                    "".join(y[j] for j in np.where(r == 1)[0]),
                )
                scores.append(
                    dict(
                        task=k,
                        scene=g,
                        mode=mode,
                        **d,
                        open_n=int(view.sum()),
                        open_first=int(sum(f == 1)),
                        open_5=int(sum(f <= 5)),
                        open_median=float(np.median(f)),
                    )
                )
                for j, ch in enumerate(y):
                    out.append(
                        dict(
                            task=k,
                            scene=g,
                            mode=mode,
                            answer=ch,
                            rank=r[j],
                            first=y[np.argmax(closed[j])],
                            open_rank=f[j],
                            open_first5=topl(m[j, view], np.array(list(zh))[view]),
                        )
                    )
    writeout("hmap.tsv", out)
    writeout("hmap_statistics.tsv", scores)


if __name__ == "__main__":
    run()
