"""Position-weighted PPMI and contexts of whole word blocks."""

import math
import sys
from collections import Counter, defaultdict

import numpy as np
from hanbench import G, feat, tablecode
from hanc import ROOT
from hanlex import getcn
from scipy.sparse import coo_matrix
from scipy.stats import rankdata


def load_k():
    sys.path.insert(0, str(ROOT))
    from khitan.burial import normalize
    from khitan.database import load_layer
    from khitan.query import contiguous

    rows = [normalize(r) for r in load_layer("extended")]
    return [
        (part[0]["doc"], [r["token"] if r["ok"] == "1" else None for r in part])
        for part in contiguous(rows, True)
    ]


def scodes():
    cp = tablecode("S")
    return [[chr(int(cp[x], 16)) for x in groupname.split(",")] for groupname in G["S"][0]]


def texts_zh(g="all"):
    return [list("".join(words)) for vol, j, h, group, words in getcn() if g == "all" or group == g]


def features(docs, targets=None, window=4, direct=True):
    # expect one spelling per symbol, or an equivalence list
    freq = Counter(t for seq in docs for t in seq if t is not None)
    if not targets:
        targets = [[t] for t in sorted(freq)]
    ind = {t: i for i, group in enumerate(targets) for t in group}
    m = len(targets)
    used = Counter()
    d = defaultdict(float)
    ref = Counter()
    vocab = {w: i for i, (w, f) in enumerate(freq.most_common()) if f >= 2}
    total = 0.0
    for seq in docs:
        for j, x in enumerate(seq):
            if x is None:
                continue
            if x in ind:
                used[ind[x]] += 1
            for k in range(max(0, j - window), min(len(seq), j + 1 + window)):
                y = seq[k]
                if j == k or y not in vocab:
                    continue
                val = 1.0 / math.sqrt(abs(k - j))
                z = vocab[y] + (len(vocab) if direct and k < j else 0)
                total += val
                ref[z] += val
                if x in ind:
                    d[ind[x], z] += val
    i, j = zip(*d)
    mat = coo_matrix(
        (list(d.values()), (i, j)), shape=(m, len(vocab) * (1 + int(direct))), dtype="float64"
    )
    rowsum = np.maximum(1.0e-10, np.asarray(mat.sum(axis=1)).ravel())
    rs = np.array([ref[i] for i in range(mat.shape[1])], float) ** 0.75
    rs = rs / max(1.0e-10, rs.sum())
    mat.data = np.sqrt(mat.data / (mat.data + 2.0)) * np.maximum(
        np.log(mat.data / rowsum[mat.row] / rs[mat.col]), 0.0
    )
    mat = mat.tocsr()
    mag = np.sqrt(np.maximum(mat.multiply(mat).sum(axis=1).A1, 1e-9))
    mat = mat.multiply((1.0 / mag)[:, None]).tocsr()
    return mat, np.array([used[i] for i in range(m)])


def combine(a, b):
    return -rankdata(-a, axis=-1) - rankdata(-b, axis=-1)


def vizscore():
    zh, zz, kk = feat("S")
    return kk @ zz[[zh.index(ch) for ch in G["S"][1]]].T
