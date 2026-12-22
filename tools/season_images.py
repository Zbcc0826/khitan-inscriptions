"""Read both whole blocks and their critical slots. No reinterpretation of transcription labels."""

from contextlib import ExitStack
from itertools import product

import numpy as np
import pymupdf as fitz
from kss_tiles import IDS, K, encode, eprob, idx, parts, pool, reader

from khitan.core import index, read, require, write
from khitan.season import BASE, OUT, V
from khitan.sources import checked, selected


def cut(doc, r, dx=0, dy=0):
    a = [float(v) + off for v, off in zip(r["box"].split(","), [dx, dy] * 2, strict=True)]
    pic = doc[int(r["page"]) - 1].get_pixmap(matrix=fitz.Matrix(5, 5), clip=a, colorspace=fitz.csGRAY)
    plane = np.frombuffer(pic.samples, np.uint8).reshape(pic.height, pic.width)
    return plane if r["layer"] == "rubbing" else 255 - plane


def score(rows, docs, model):
    images = []
    rec = []
    for r in rows:
        target = int(r["slot"])
        ids = r["signs"].split("-")
        offsets = product((-1, -0.5, 0, 0.5, 1), repeat=2) if r["layer"] == "rubbing" else [(0, 0)]
        for dx, dy in offsets:
            plane = cut(docs[r["ref"]], r, dx, dy)
            for j, a in enumerate(parts(plane, len(ids)), 1):
                if (dx or dy) and j != target:
                    continue
                rec.append(
                    dict(id=r["id"], dx=dx, dy=dy, slot=j, expected=ids[j - 1], focus=int(j == target))
                )
                images.append(encode(a))
    for r, y in zip(rec, pool(eprob(model, images))[:, :K], strict=True):
        order = np.argsort(-y, kind="stable")
        ranks = order.argsort() + 1
        r.update(rank=int(ranks[idx[r["expected"]]]), top=IDS[int(order[0])], next=IDS[int(order[1])])
        r.update({"rank" + x: int(ranks[idx[x]]) for x in V})
        r["pick"] = min(V, key=lambda x: r["rank" + x]) if r["expected"] in V else ""
        yield r


def summary(rows, results):
    for r in rows:
        current = [t for t in results if t["id"] == r["id"] and t["focus"]]
        first = next(t for t in current if t["dx"] == t["dy"] == 0)
        yield dict(
            id=r["id"],
            sign=first["expected"],
            rank=first["rank"],
            pick=first["pick"],
            n=len(current),
            top5=sum(t["rank"] <= 5 for t in current),
            wins=sum(t["pick"] == t["expected"] for t in current) if first["pick"] else "",
            **{"n" + x: sum(t["pick"] == x for t in current) for x in V},
        )


def main():
    rows = read(BASE / "boxes.tsv")
    OUT.mkdir(exist_ok=True, parents=True)
    sources = index(selected("gather-scan"), "id")
    with ExitStack() as stack:
        docs = {
            k: stack.enter_context(fitz.open(checked(sources[k])))
            for k in sorted({r["ref"] for r in rows})
        }
        results = list(score(rows, docs, reader()))
    for name, seq in [("slots", results), ("focus", list(summary(rows, results)))]:
        path = name + ".tsv"
        write(OUT / path, seq)
        print(name, len(seq))
        if (BASE / path).exists():
            require(read(OUT / path) == read(BASE / path), "Inspect " + path)


if __name__ == "__main__":
    main()
