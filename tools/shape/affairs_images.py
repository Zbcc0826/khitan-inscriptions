"""Two similar printed KL signs. Hold out every instance of the queried symbol together."""

import io
import sys
from collections import defaultdict
from itertools import combinations

import numpy as np
import pymupdf as fitz
from hanadapt import altload
from hanbench import unit
from hanc import ROOT, D
from hanlarge import bigrows
from hantrain import canon, embed, load
from PIL import Image

sys.path.insert(0, str(ROOT))
from khitan.core import DATA, LOCAL, read, require, write
from khitan.sources import check_group

BASE = DATA / "studies/affairs"
OUT = LOCAL / "affairs"


def views():
    z = bigrows()
    n = len(z)
    by = defaultdict(list)
    for j, r in enumerate(z):
        if r["grade"] == "E":
            by[int(r["old"])].append(j)
    classes = sorted(by)
    require(len(classes) == 400 and sum(map(len, by.values())) == 1320, "Zhun changed")
    rows = []
    for key, alt, sym in [(1938, 1941, "E699"), (1941, 1938, "E69C")]:
        require([i for i, t in enumerate(z) if t["symbol"] == sym] == by[key], "unexpected match")
        for j in by[key]:
            rows.append((j, z[j]["addr"], key, alt))
    with fitz.open(check_group("large")["Un4631_5of5"]) as pdf:
        blocks = [x for x in pdf[1].get_text("dict")["blocks"] if x["type"] == 1]
        ex = []
        for i, key, alt, wh in [(7, 1938, 1941, (53, 44)), (10, 1941, 1938, (47, 37))]:
            a = Image.open(io.BytesIO(blocks[i]["image"])).convert("L")
            require(a.size == wh, "source image moved")
            ex.append(canon(np.asarray(a)))
            rows.append((n + len(ex) - 1, f"N4631.5:2:{i}", key, alt))
    b = np.load(D / "big.npz")
    imgs = np.load(D / "kls.npz")
    features = []
    for label, key in (("print", "pt"), ("ink", "ink")):
        x = np.concatenate([imgs[key], ex])
        features.append((label, "pixel", unit(x.astype("float64").reshape(len(x), -1))))
        for model, suffix, net in [("fonts", "", load()[1]), ("adapted", "2", altload("DX")[1])]:
            y = np.concatenate([b[key + suffix], embed(net, np.stack(ex))])
            features.append((label, model, unit(y.astype("float64"))))
    return by, classes, rows, features, n


def calculate():
    by, classes, rows, features, n = views()
    result = []
    splits = []
    peers = []
    for side, method, x in features:
        means = unit(np.stack([x[by[t]].mean(0) for t in classes]))
        for j, where, source, want in rows:
            external = j >= n
            if external and side == "print":
                continue
            # For the external citations retain all 400 type averages, including the source.
            use = [k for k, t in enumerate(classes) if external or t != source]
            pool = np.asarray(classes)[use]
            scores = means[use] @ x[j]
            ix = np.argsort(-scores, kind="stable")
            number = pool[ix].tolist()
            rank = number.index(want) + 1
            result.append(
                dict(
                    source=source,
                    at=where,
                    bank=side,
                    model=method,
                    classes=len(use),
                    desired=want,
                    rank=rank,
                    own_rank=number.index(source) + 1 if external else "-",
                    nearest=number[0],
                    best=round(float(scores[ix[0]]), 6),
                    cosine=round(float(scores[ix[rank - 1]]), 6),
                    top5=" ".join(map(str, number[:5])),
                )
            )
        # Is this pair unusual among print-matched classes? Singletons get their own stratum.
        loc = [j for c in classes for j in by[c]]
        score = x[loc] @ means.T
        nearest = {}
        cur = 0
        for k, t in enumerate(classes):
            q = score[cur : cur + len(by[t])]
            q[:, k] = -np.inf
            votes = {classes[n] for n in q.argmax(axis=1)}
            nearest[t] = next(iter(votes)) if len(votes) == 1 else None
            cur += len(by[t])
        for lower, upper in [(1, 1), (1, 2), (2, 2), (2, 7)]:
            total = both = 0
            for a, b in combinations(classes, 2):
                m, l = sorted((len(by[a]), len(by[b])))
                if m < lower or l < upper:
                    continue
                total += 1
                both += int(nearest[a] == b and nearest[b] == a)
            peers.append(
                dict(
                    bank=side,
                    model=method,
                    minimum_smaller=lower,
                    minimum_larger=upper,
                    pairs=total,
                    mutual=both,
                    target=int(nearest[1938] == 1941 and nearest[1941] == 1938),
                )
            )
        # Hold out just one crop at a time and rank the two competing labels.
        use = by[1938] + by[1941]
        f = x[use]
        require(len(f) == 9 and len(by[1938]) == 2, "membership changed")
        for pair in combinations(range(9), 2):
            choices = np.array([int(i not in pair) for i in range(9)])
            preds = []
            for i in range(9):
                sim = [unit(f[(choices == t) & (np.arange(9) != i)].mean(0)) @ f[i] for t in [0, 1]]
                preds.append(-1 if abs(sim[1] - sim[0]) < 1e-10 else int(sim[1] > sim[0]))
            a, b = [int(sum((choices == t) & (np.array(preds) == t))) for t in [0, 1]]
            splits.append(
                dict(
                    bank=side,
                    model=method,
                    assigned=" ".join(rows[i][1] for i in pair),
                    original=int(pair == (0, 1)),
                    minority=a,
                    majority=b,
                    hits=a + b,
                    balanced=round(0.5 * (a / 2 + b / 7), 6),
                    predictions=" ".join(map(str, preds)),
                )
            )
    return {"visual": result, "split": splits, "neighbors": peers}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for tag, records in calculate().items():
        dest = OUT / (tag + ".tsv")
        write(dest, records)
        print(dest.name, len(records))
        if (BASE / dest.name).exists():
            require(
                read(dest) == read(BASE / dest.name), "Check image versions and numerical differences"
            )
