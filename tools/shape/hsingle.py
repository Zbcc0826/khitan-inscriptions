"""Per-item ranks and baselines for the registered single-sign evaluations."""

import numpy as np
from hanadapt import altload, cr
from hanbench import G, feat, stats, unit
from hanc import D
from hancontext import combine, features, load_k, scodes, texts_zh
from hanhold import bridges, dual, lose, similarity, wcompare
from hantrain import embed, norm
from hmap import writeout


def run():
    rows = []
    summary = []
    for key in "SL":
        zh, zz, kk = feat(key)
        y = G[key][1]
        labels = G[key][0]
        n = len(y)
        v = kk @ zz.T
        idx = np.array([zh.index(t) for t in y])
        im = v[:, idx]
        opened = lose(v)
        for k, indices in [
            ("all", np.arange(n)),
            (
                "no_numerals",
                np.array([i for i, ch in enumerate(y) if ch not in "一二三四五六七八九十百千萬"]),
            ),
        ]:
            result = stats(im[np.ix_(indices, indices)], key + " " + k)
            summary.append(dict(task=key, scene=k, mode="shape", **result, anchors="-"))

        def record(mode, scene, answer, open_score=False):
            rank = lose(answer)
            for i, (a, b) in enumerate(zip(labels, y)):
                rows.append(
                    dict(
                        task=key,
                        scene=scene,
                        mode=mode,
                        number=a,
                        answer=b,
                        rank=rank[i, i],
                        first=y[answer[i].argmax()] if rank[i].min() == 1 else "-",
                        open_rank=opened[i, idx[i]] if open_score else "-",
                        open_first=zh[v[i].argmax()] if open_score else "-",
                    )
                )

        record("shape", "all", im, True)
        if key == "L":
            continue
        docs = [s for _, s in load_k()]
        anchors = bridges()
        a, ca = features(docs, [*scodes(), *[[t] for t in anchors]])
        for scene in ["all", "stone", "office"]:
            h, hc = features(texts_zh(scene), [[t] for t in [*y, *anchors.values()]])
            good = np.flatnonzero((ca[n:] >= 5) & (hc[n:] >= 5))
            ka = unit(similarity(a)[:n, n + good])
            he = unit(similarity(h)[:n, n + good])
            comp = ka @ he.T
            for mode, m in [("usage", comp), ("rank_sum", combine(comp, im))]:
                record(mode, scene, m)
                summary.append(
                    dict(task=key, scene=scene, mode=mode, **stats(m, mode), anchors=len(good))
                )
            if scene == "all":
                # Pairwise comparisons are not a common total ordering. Export separately.
                r = wcompare(dual(similarity(a)[:n, :n], similarity(h)[:n, :n]))
                writeout(
                    "pairs.tsv",
                    [
                        dict(number=labels[j], answer=t, rank_equivalent=float(r[j]))
                        for j, t in enumerate(y)
                    ],
                )
    writeout("single.tsv", rows)
    writeout("single_statistics.tsv", summary)


def historic():
    res = []
    _, net, loc, gt, img, char = cr()
    for train, test in [("D", "X"), ("X", "D")]:
        te = np.where([s[0] == test for s in loc])[0]
        tr = np.where([s[0] == train for s in loc])[0]
        new = ~np.isin(char[te], char[tr][char[tr] >= 0])
        for title, m in [("base", net), ("adapted", altload(train)[1])]:
            e = embed(m, np.concatenate(img[:, te], 0)).reshape(2, len(te), -1)
            p = e.mean(0) @ norm(m.cls.detach()).numpy().T
            # Out-of-vocabulary targets count as failures for every model.
            ok = (p.argmax(1) == char[te]) & (char[te] >= 0)
            res.append(
                dict(
                    test=test,
                    train=("-" if title == "base" else train),
                    mode=title,
                    positions=len(te),
                    correct=int(ok.sum()),
                    oov=int(sum(char[te] < 0)),
                    new_n=int(sum(new)),
                    new_correct=int(ok[new].sum()),
                )
            )
    writeout("historical.tsv", res)


if __name__ == "__main__":
    run()
    if (D / "htrainX.pt").exists():
        historic()
