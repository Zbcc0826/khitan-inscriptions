"""Closed and open image retrieval on the two fixed reference lists."""

import csv
import sys
from pathlib import Path

import numpy as np
from hanc import D, R
from hantrain import embed, load, render
from scipy.stats import rankdata

G = {
    "S": (
        "001 004,005 006 007,008 015 026,027 029,030 033,034 040 052 081 085,086 134,135 142 159 166,167 187,312 207 238 240 243 248 285,286 308 317 368,369 371 373 379".split(),
        "北白山八百一五九西記月六二知日三萬千生十天幼金撰文四方大帳",
    ),
    "L": (
        "20 41 53 65 69 72 73 81 86 87 88 101 102 106 108 109 110 116 131 132 167 177 186 187".split(),
        "龍事年大國子五名狗羊歲七牛人九馬時百蛇雞元正印全",
    ),
}


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-7)


def read(p):
    return list(csv.DictReader(Path(p).open(encoding="utf-8-sig"), delimiter="\t"))


def tablecode(corpus):
    if corpus == "S":
        return {x["kane_no"]: x["codepoints"] for x in read(R / "m_data_unicode_kane2009_index.tsv")}
    if corpus == "L":
        return {x["number"]: x["babelstone_pua"] for x in read(R / "large.tsv")}


def fontks(sel):
    return ["NotoSerifKhitanSmallScript-Regular.ttf", "BSKL.ttf"] if sel == "S" else ["bslg.ttf"]


def maincps(sel):
    return [tablecode(sel)[x].split(" ")[0] for y in G[sel][0] for x in y.split(",")]


def testcode(sel):
    cp = maincps(sel)
    return [chr(int(x, 16)) for x in cp]


def group(a, sel):
    counts = np.array([len(x.split(",")) for x in G[sel][0]])
    return unit(np.stack([sub.mean(0) for sub in np.split(a, np.cumsum(counts)[:-1])]))


def prep():
    zeta = np.load(D / "zhtrain.npz")
    zh, net = load()
    zi = zeta["images"]
    assert zh == "".join(zeta["chars"].tolist())
    zv = np.stack([embed(net, x) for x in zi])
    zv[zi.max((2, 3)) == 0] = 0
    out = dict(zv=zv, zh=np.array(list(zh)))
    for sel in "SL":
        cp = testcode(sel)
        xi = np.stack([render(R / f, cp) for f in fontks(sel)])
        missing = [i for i in range(len(cp)) if (xi[:, i].max((1, 2)) == 0).any()]
        print(sel, len(cp), "missing", missing)
        assert not missing
        out[sel + "img"] = xi
        out[sel + "emb"] = np.stack([embed(net, x) for x in xi])
    np.savez_compressed(D / "hv.npz", **out)


def stats(m, title, n=20000, indices=None):
    rng = np.random.default_rng(18121)
    k = m.shape[0]
    rs = rankdata(-m, axis=1)
    if indices is None:
        indices = np.arange(k)
    score = np.diag(rs)[indices]
    iit = len(indices)
    null = rs[indices[:, None], indices[rng.random((iit, n)).argsort(0)]]
    a = (1 / score).mean()
    q = float((1 + (np.mean(1 / null, axis=0) >= a - 1e-11).sum()) / (n + 1))
    d = dict(
        n=iit, top1=int((score <= 1).sum()), top5=int((score <= 5).sum()), mrr=round(float(a), 5), p=q
    )
    print(title, *d.values())
    return d


def measures(m, sel, label, pr=True):
    z = G[sel][1]
    assert m.shape == (len(z), len(z))
    rank = rankdata(-m, axis=1)
    stats(m, sel + label)
    nd = np.array([i for i, a in enumerate(z) if a not in "一二三四五六七八九十百千萬"])
    stats(m[np.ix_(nd, nd)], sel + label + " nonNUM")
    if pr:
        print(
            " ".join(
                ch + ">" + z[t] + "/" + str(int(r)) for ch, t, r in zip(z, m.argmax(1), rank.diagonal())
            )
        )
    return rank


def feat(sel, code=None):
    f = np.load(D / "hv.npz") if code is None else code
    zz = unit(f["zv"].mean(0))
    zh = "".join(f["zh"].tolist())
    kk = group(unit(f[sel + "emb"].mean(0)), sel)
    return zh, zz, kk


def visual(sel):
    zh, zz, kk = feat(sel)
    mc = kk @ zz.T
    z = G[sel][1]
    g = np.array([zh.index(ch) for ch in z])
    measures(mc[:, g], sel, " images")
    r2 = (mc > mc[np.arange(len(kk)), g][:, None]).sum(1) + 1
    print(
        "full",
        "MRR",
        round(float((1 / r2).mean()), 6),
        "1",
        sum(r2 == 1),
        "5",
        sum(r2 <= 5),
        "median",
        np.median(r2),
    )
    print(" ".join(ch + str(rr) + ">" + zh[t] for ch, t, rr in zip(z, mc.argmax(1), r2)))
    return mc


if __name__ == "__main__":
    if "prep" in sys.argv:
        prep()
    for sel in "SL":
        visual(sel)
