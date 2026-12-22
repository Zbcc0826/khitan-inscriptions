"""Phrase transfer with explicit whole-span, ordered and context baselines."""

from collections import Counter, defaultdict

import numpy as np
from hanbench import G, feat, fontks, read, stats, unit
from hanc import ROOT, R
from hancontext import combine, load_k, scodes
from hanhold import bridges, lose
from hanlex import getcn
from hantrain import canon, embed, load, render
from hmap import asvec, normsp, topl, writeout
from scipy.sparse import coo_matrix


def glossary():
    d = {w: y for vs, y in zip(scodes(), G["S"][1]) for w in vs}
    return {**d, **bridges()}


def kdata():
    docs = load_k()
    hd = {r["doc"]: r["holdout"] for r in read(ROOT / "data/corpus/documents.tsv")}
    return [(hd[n], [d]) for n, d in docs]


def cdata(g):
    return [
        (f"{i}.{j}", [list(q) for q in words]) for i, j, h, s, words in getcn() if g == "all" or s == g
    ]


def occurrence(data, sizes=(2, 3, 4), mapping=None):
    occ = Counter()
    hits = defaultdict(set)
    vers = defaultdict(Counter)
    for doc, parts in data:
        for seq in parts:
            for k in sizes:
                for j in range(len(seq) - k + 1):
                    a = tuple(seq[j : j + k])
                    if None in a:
                        continue
                    if mapping:
                        if any(t not in mapping for t in a):
                            continue
                        s = "".join(mapping[t] for t in a)
                        vers[s].update([a])
                    else:
                        s = "".join(a)
                    occ[s] += 1
                    hits[s].add(doc)
    return occ, hits, vers


def blockpix(t, images):
    if len(t) == 1:
        return images[t]
    n = (len(t) + 1) // 2
    buf = np.zeros((n * 40, 80), dtype=np.uint8)
    for j, ch in enumerate(t):
        y = j // 2 * 40
        x = 20 if j == len(t) - 1 and len(t) % 2 else 40 * (j % 2)
        buf[y : y + 40, x : x + 40] = images[ch]
    return canon(buf)


def vectoken(ts):
    _, net = load()
    raw = sorted(set("".join(ts)))
    out = []
    for fn in fontks("S"):
        images = dict(zip(raw, render(R / fn, raw)))
        assert all(im.max() > 0 for im in images.values())
        inp = np.stack([blockpix(t, images) for t in ts])
        out.append(embed(net, inp))
    return unit(np.mean(out, 0))


def testkeys(vis, dicts):
    # Each Khitan spelling counts once per Chinese component, regardless of frequency.
    keys = sorted(dicts)
    arr = vectoken(keys)
    labels = sorted(set(dicts.values()))
    m = np.stack([unit(arr[[i for i, t in enumerate(keys) if dicts[t] == k]].mean(0)) for k in labels])
    return dict(zip(labels, m @ vis.T))


def views(data, targets, width=4):
    # Each target is a tuple of tokens. Count only outside the marked span.
    # Target span must not cross punctuation, edges between phrases can inform context.
    ids = {a: i for i, types in enumerate(targets) for a in types}
    lengths = sorted(set(map(len, ids)))
    counts = Counter()
    d = defaultdict(float)
    freq = Counter(t for _, p in data for seq in p for t in seq if t is not None)
    voc = {v: i for i, (v, ct) in enumerate(freq.most_common()) if ct >= 2}
    size = len(voc)
    ref = np.array([freq[v] ** 0.75 for v in voc])
    ref = np.tile(ref / (ref.sum() * 2), 2)
    for doc, parts in data:
        tokens = [q for seq in parts for q in seq]
        j = 0
        for seq in parts:
            for i, t in enumerate(seq):
                for length in lengths:
                    if len(seq) - i < length:
                        break
                    key = tuple(seq[i : i + length])
                    if key not in ids:
                        continue
                    u = ids[key]
                    counts[u] += 1
                    for dist in range(1, width + 1):
                        w = dist**-0.5
                        a = j - dist
                        b = j + length + dist - 1
                        if a >= 0 and tokens[a] in voc:
                            d[u, voc[tokens[a]]] += w
                        if b < len(tokens) and tokens[b] in voc:
                            d[u, voc[tokens[b]] + size] += w
                j += 1
    i, j = zip(*d)
    a = coo_matrix((list(d.values()), (i, j)), shape=(len(targets), 2 * size), dtype="float64")
    total = np.maximum(a.sum(axis=1).A1, 1.0e-8)
    a.data = np.sqrt(a.data / (a.data + 2.0)) * np.maximum(
        np.log(a.data / total[a.row] / ref[a.col]), 0.0
    )
    return normsp(a), np.array([counts[i] for i in range(len(targets))])


def cpgroup(dct, zh, phr):
    return [[(w,) for w, val in dct.items() if val == y] for y in zh] + [list(t) for t in phr]


def common(g="all", support=3):
    zh, zz, _ = feat("S")
    a = cdata(g)
    hc, hh, _ = occurrence(a)
    pool = sorted([w for w, cnt in hc.items() if len(hh[w]) >= support and set(w) <= set(zh)])
    return zh, zz, a, hc, hh, pool


def phrase_eval():
    kd = kdata()
    d = glossary()
    kc, kh, kv = occurrence(kd, mapping=d)
    labels = sorted(set(d.values()))
    out = []
    summary = []
    inventory = []
    zh, zz, _ = feat("S")
    hs = testkeys(zz, d)
    # Need the examples in multiple inscription families. Groups with the same holdout count once.
    example = sorted([w for w in kc if len(kh[w]) >= 3])
    print("total", len(example), sum(kc[w] for w in example))
    allkeys = sorted(set("".join(example)))
    keyidx = {t: i for i, t in enumerate(allkeys)}
    scores = np.stack([hs[t] for t in allkeys])
    # The same set of landmarks for every query. No label used in any test string belongs to the landmarks.
    anchors = sorted(set(labels) - set(allkeys))
    print("bridges", len(anchors), "".join(anchors), "keys", "".join(allkeys))
    kk, ko = views(kd, cpgroup(d, anchors, [kv[w] for w in example]))
    for g in ["all", "stone", "office"]:
        zh, zz, a, hc, hh, pool = common(g)
        print("pool", g, len(pool))
        for w in sorted(pool, key=lambda x: (-len(hh[x]), -hc[x], x)):
            inventory.append(
                dict(scene=g, term=w, n=hc[w], sections=len(hh[w]), khitan_sections=len(kh[w]))
            )
        h, ho = views(a, [[(v,)] for v in zh] + [[tuple(w)] for w in pool])
        n = len(zh)
        view = ho[:n] > 0
        ci = {v: i for i, v in enumerate(zh)}
        p = asvec(scores, h[:n], view)
        cm = (p @ h[:n].T).toarray()
        ha = np.array([ci[v] for v in anchors])
        keep = (ho[ha] >= 5) & (ko[: len(anchors)] >= 5)
        hv = unit((h[n:] @ h[ha[keep]].T).toarray())
        kenv = unit((kk[len(anchors) :] @ kk[: len(anchors)][keep].T).toarray())
        # scores across Han n-grams: position-aware, whole-string context, and K context only
        for span in (2, 3, 4):
            ix = [i for i, w in enumerate(example) if len(w) == span and w in pool]
            jy = [j for j, w in enumerate(pool) if len(w) == span]
            if not ix:
                continue
            target = [example[t] for t in ix]
            bank = [pool[t] for t in jy]
            sel = np.array([bank.index(w) for w in target])
            ri = np.arange(len(ix))
            mi = np.array([[keyidx[u] for u in w] for w in target])
            mj = np.array([[ci[u] for u in w] for w in bank])

            def ordered_score(m):
                return np.mean([m[mi[:, k, None], mj[None, :, k]] for k in range(span)], axis=0)

            visuals = ordered_score(scores)
            context = kenv[ix] @ hv[jy].T
            aggregate = normsp(sum(p[mi[:, k]] for k in range(span)))
            outside = (aggregate @ h[n:][jy].T).toarray()
            methods = {
                "shape": visuals,
                "image_context": ordered_score(cm),
                "whole": outside,
                "usage": context,
                "fusion": combine(context, ordered_score(cm)),
            }
            for name, mat in methods.items():
                closed = mat[:, sel]
                r = lose(closed).diagonal()
                f = lose(mat)[ri, sel]
                for j, w in enumerate(target):
                    out.append(
                        dict(
                            scene=g,
                            method=name,
                            K=w,
                            n=kc[w],
                            groups=len(kh[w]),
                            han_docs=len(hh[w]),
                            rank=r[j],
                            first=target[closed[j].argmax()],
                            open_rank=f[j],
                            open_first=topl(mat[j], bank, 3),
                        )
                    )
                if len(target) >= 2:
                    res = stats(closed, f"{g} {span} {name}")
                else:
                    res = dict(n=1, top1="", top5="", mrr="", p="")
                summary.append(
                    dict(
                        scene=g,
                        length=span,
                        method=name,
                        **res,
                        open_n=len(bank),
                        open_top1=int(sum(f == 1)),
                        open_top5=int(sum(f <= 5)),
                        open_median=float(np.median(f)),
                    )
                )
                print(
                    " ",
                    len(bank),
                    sum(f == 1),
                    sum(f <= 5),
                    np.median(f),
                    " ".join(w for w, k in zip(target, r) if k == 1),
                )
    writeout("phrases.tsv", out)
    writeout("phrase_statistics.tsv", summary)
    writeout("inventory.tsv", inventory)


if __name__ == "__main__":
    phrase_eval()
