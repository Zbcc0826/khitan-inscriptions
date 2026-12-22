"""Rank across scripts with external anchors or in pairwise tests that mask both candidates."""

import numpy as np
from hanbench import G, read, stats, unit
from hanc import ROOT
from hancontext import combine, features, load_k, scodes, texts_zh, vizscore
from scipy.stats import rankdata


def similarity(x):
    return (x @ x.T).toarray()


def lose(a):
    # Use average ranks for ties.
    return rankdata(-a, axis=-1)


def dual(a, b):
    n = len(a)
    ij = np.triu_indices(n, 1)
    # mask both potential labels before recomputing normalized similarity
    ai = ij[0]
    aj = ij[1]
    ka = a[ai].copy()
    kb = a[aj].copy()
    ha = b[ai].copy()
    hb = b[aj].copy()
    m = np.arange(len(ai))
    for arr in [ka, kb, ha, hb]:
        arr[m, ai] = 0
        arr[m, aj] = 0
    dif = unit(ha) - unit(hb)
    ans = np.zeros_like(a)
    ans[ai, aj] = (unit(ka) * dif).sum(1)
    ans[aj, ai] = -(unit(kb) * dif).sum(1)
    return ans


def wcompare(ma):
    return 1.0 + (ma < -1e-10).sum(1) + 0.5 * ((np.abs(ma) <= 1e-10).sum(1) - 1)


def paired(ka, hb, im, nr=5000):
    def results(ka, hb, im):
        a = dual(ka, hb)
        v = np.diag(im)[:, None] - im
        return np.stack([wcompare(q) for q in (a, v, (np.sign(a) + np.sign(v)))])

    obs = results(ka, hb, im)
    vals = (1 / obs).mean(1)
    rng = np.random.default_rng(119)
    k = len(im)
    total = np.ones(3)
    for _ in range(nr):
        ii = rng.permutation(k)
        val = (1 / results(ka, hb[np.ix_(ii, ii)], im[:, ii])).mean(1)
        total += val >= vals - 1.0e-10
    for label, v, s, p in zip(("context", "image", "tie-vote"), obs, vals, total):
        print(
            label,
            "n",
            k,
            "first",
            sum(v == 1),
            "<=5",
            sum(v <= 5),
            "AUC",
            round(1 - (v.mean() - 1) / (k - 1), 4),
            "rr",
            round(s, 5),
            "p",
            round(p / (nr + 1), 5),
        )
    return obs


def codefrom():
    x = read(ROOT / "data/corpus/codepoints.tsv")
    return {k["CWJ"]: k["sign"] for k in x}


bridge = """071 王
037 帝
294 南
101 弟
122 年
335 兄
146 無
115 多
178 人
196 祖
218 禮
239 地
262 事
279 時
021 妻
348 此
323 其
017 多
366 閏
081-140 月
311-168 子
311-151-290 兒
131-236 院
311-174 又
067-097 歲
189-122 在
334-345 公
319-341 家
334-262 國
052-334-361 誌
092-097 初
340-127 皆
068-334 字
021-247 女
028-335 善
162-339-033 親
251-131 奴
076-189-011 後
295-097-244 孫
334-140-144 哀
122-254 男
247-165 曰
317-245 銘
133-186 木
321-261-112-361 東
021-341 道
339-235 號
152-140 中
244-092 矢
210-262 娘
241-033-222 夫
162-067 州
334-329 君
189-290 郎"""


def bridges():
    test = set(G["S"][1])
    old = set(v for a in scodes() for v in a)
    ids = {}
    used = set()
    code = codefrom()
    for pair in bridge.splitlines():
        sign, zh = pair.split()
        v = "".join(code[l] for l in sign.split("-"))
        if v in old or zh in test or zh in used or sign == "321-261-112-361":
            continue
        if sign in ["241-033-222"]:
            continue
        ids[v] = zh
        used.add(zh)
    return ids


def ext(docs, scene="all", more=False):
    a = bridges()
    t = list(a)
    u = list(a.values())
    y = G["S"][1]
    k = len(y)
    atk, ct = features(docs, [*scodes(), *[[i] for i in t]])
    ach, cc = features(texts_zh(scene), [[i] for i in [*y, *u]])
    iq = np.where((ct[k:] >= 5) & (cc[k:] >= 5))[0]
    # this bank is disjoint, without even a single translated target word
    ka = unit(similarity(atk)[:k, k + iq])
    hb = unit(similarity(ach)[:k, k + iq])
    s = ka @ hb.T
    im = vizscore()
    print("anchors", len(iq), " ".join(u[i] for i in iq))
    stats(s, "pivots")
    stats(combine(s, im), "combo")
    if more:
        print(
            " ".join(
                ch + ">" + y[t] + "/" + str(round(r, 1))
                for ch, t, r in zip(y, s.argmax(1), lose(s).diagonal())
            )
        )
    return s


def go():
    docs = [s for n, s in load_k()]
    im = vizscore()
    y = G["S"][1]
    x = scodes()
    a, ca = features(docs, x)
    b, cb = features(texts_zh("all"), [[t] for t in y])
    ka = similarity(a)
    hb = similarity(b)
    i = np.arange(len(y))
    dense = i[(ca >= 5) & (cb >= 5)]
    nd = np.array([u for u in dense if y[u] not in "一二三四五六七八九十百千萬"])
    for keep in [i, dense, nd]:
        idx = np.ix_(keep, keep)
        o = paired(ka[idx], hb[idx], im[idx], 3000)
        print(" ".join(y[j] + str(v) for j, v in zip(keep, o[0])))
    for scene in ["all", "stone", "office"]:
        print(scene)
        ext(docs, scene, scene == "all")


if __name__ == "__main__":
    go()
