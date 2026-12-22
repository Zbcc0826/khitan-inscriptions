"""Read fixed small-script boxes while varying the crop slightly. Candidate labels are hypotheses."""

from contextlib import ExitStack
from itertools import product

import numpy as np
import pymupdf as fitz
from kss_tiles import IDS, K, encode, eprob, idx, parts, pool, reader

from khitan.core import DATA, LOCAL, index, read, require, write
from khitan.sources import checked, selected

BASE = DATA / "studies/affairs"
OUT = LOCAL / "affairs"


def calculate():
    source = index(selected("gather-scan"), "id")
    labels = []
    images = []
    with ExitStack() as stack:
        books = {}
        for r in read(BASE / "cuts.tsv"):
            f = r["ref"]
            if f not in books:
                books[f] = stack.enter_context(fitz.open(checked(source[f])))
            pg = books[f][int(r["page"]) - 1]
            rect = list(map(float, r["box"].split(",")))
            trial = r["trial"].split("-")
            for dx, dy in product([-1, -0.5, 0, 0.5, 1], repeat=2):
                box = [v + t for v, t in zip(rect, [dx, dy] * 2, strict=True)]
                pix = pg.get_pixmap(clip=box, matrix=fitz.Matrix(6, 6), colorspace=fitz.csGRAY)
                x = 255 - np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
                for i, t in enumerate(parts(x, len(trial))):
                    labels.append(dict(id=r["id"], dx=dx, dy=dy, slot=i + 1, trial=trial[i]))
                    images.append(encode(t))
    scores = pool(eprob(reader(None), images))[:, :K]
    for r, d in zip(labels, scores, strict=True):
        order = np.argsort(-d, kind="stable")
        ranks = order.argsort() + 1
        v = r["trial"]
        yield dict(
            **r,
            rank=int(ranks[idx[v]]) if v != "?" else "",
            top=IDS[int(order[0])],
            first5=" ".join(IDS[int(i)] for i in order[:5]),
            **{
                "rank" + c: int(ranks[idx[c]])
                for c in ("174", "175", "247", "254", "341", "348", "349")
            },
        )


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    results = list(calculate())
    write(OUT / "slots.tsv", results)
    if (BASE / "slots.tsv").exists():
        require(read(OUT / "slots.tsv") == read(BASE / "slots.tsv"), "Review differences")
    print(len(results))
