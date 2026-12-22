"""Within-rubbing nearest neighbors for the middle signs. Three fixed similarity measures."""

from collections import Counter
from itertools import combinations

import cv2
import numpy as np
import pymupdf as fitz
import torch
from kss_tiles import encode, parts, reader
from season_images import cut

from khitan.core import index, read, require, write
from khitan.season import BASE, OUT, V
from khitan.sources import checked, selected


def relabel(n, a, b):
    for v in combinations(range(n), a):
        for w in combinations([i for i in range(n) if i not in v], b):
            yield [0 if i in v else 1 if i in w else 2 for i in range(n)]


def unit(a):
    return a / np.maximum(1e-10, np.linalg.norm(a, axis=-1, keepdims=True))


@torch.inference_mode()
def measures(a):
    images = a.reshape(-1, 29, 29)
    net = reader()
    y = net[:-1](torch.from_numpy(images).float()[:, None] / 128 - 0.32).numpy().reshape(len(a), 3, -1)
    require(y.shape[-1] == 120, "Expected penultimate layer")
    yield "cnn", y
    yield "pixels", a.reshape(len(a), 3, -1)
    hog = cv2.HOGDescriptor((32, 32), (16, 16), (8, 8), (8, 8), 9)
    yield "hog", np.stack([hog.compute(cv2.resize(x, (32, 32))) for x in images]).reshape(len(a), 3, -1)


def neighbors(rows, data):
    out, stats = [], []
    for method, feat in measures(np.stack(data)):
        normalized = unit(unit(feat.astype(float)).reshape(len(rows), -1))
        gram = normalized @ normalized.T
        np.fill_diagonal(gram, -2)
        labels = [r[1] for r in rows]
        cols = [
            i for i, (name, sign) in enumerate(rows) if sign != "112" and name not in ("X17", "X18")
        ]
        four = [i for i, (name, sign) in enumerate(rows) if name not in ("X17", "X18")]
        require(Counter(labels[i] for i in cols) == {"254": 2, "349": 5, "107": 3}, "Update controls")
        near = []
        for i, (name, sign) in enumerate(rows):
            j = max(cols, key=lambda k: gram[i, k])
            k = max(four, key=lambda k: gram[i, k])
            if i in cols:
                near.append(cols.index(j))
            out.append(
                dict(
                    method=method,
                    id=name,
                    expected=sign,
                    role="control" if i in cols else "extra" if i in four else "target",
                    neighbor=rows[j][0],
                    pick=labels[j],
                    cos=round(float(gram[i, j]), 5),
                    neighbor4=rows[k][0],
                    pick4=labels[k],
                    cos4=round(float(gram[i, k]), 5),
                )
            )

        def correct(ls):
            return sum(ls[i] == ls[j] for i, j in enumerate(near))

        obs = correct([labels[i] for i in cols])
        dist = Counter(correct(ls) for ls in relabel(len(near), 2, 5))
        stats.append(
            dict(
                method=method,
                n=len(near),
                observed=obs,
                permutations=sum(dist.values()),
                as_good=sum(v for k, v in dist.items() if k >= obs),
                **{"score" + str(k): dist[k] for k in range(11)},
            )
        )
    return {"neighbors": out, "permutations": stats}


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    data = []
    rows = []
    with fitz.open(checked(index(selected("gather-scan"), "id")["al456"])) as doc:
        for r in read(BASE / "boxes.tsv"):
            signs = r["signs"].split("-")
            j = int(r["slot"]) - 1
            if r["ref"] == "al456" and r["page"] == "381" and signs[j] in V:
                rows.append((r["id"], signs[j]))
                data.append(encode(list(parts(cut(doc, r), len(signs)))[j]))
    for k, t in neighbors(rows, data).items():
        name = k + ".tsv"
        write(OUT / name, t)
        print(name, len(t))
        if (BASE / name).exists():
            require(read(OUT / name) == read(BASE / name), "Check " + name)


if __name__ == "__main__":
    main()
